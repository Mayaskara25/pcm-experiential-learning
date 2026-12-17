"""Material properties, enthalpy relations and filler mixing models.

Enthalpy H is volumetric (J/m^3), referenced to zero at the solidus T_s.
Between T_s and T_l the latent heat is released linearly, so the liquid
fraction is H / H_l, where H_l is the enthalpy at the liquidus.
Non-PCM solids have L = 0 and cp_s = cp_l, so H is linear in T.

Supercooling: a fully liquid cell of a material with T_supercool > 0 can stay
liquid below T_l. Such a cell (flag `sc`) sits on the liquid branch extended
downward, H = H_l + C_l (T - T_l), with no latent release, until the solver
nucleates it and it returns to the normal curve (H is conserved).
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "materials"
_MUSHY_MIN = 1e-6  # K; keeps the mushy-zone slope finite for L = 0 materials


@dataclass(frozen=True)
class Material:
    name: str
    rho: float  # kg/m^3, one value for both phases (no expansion)
    cp_s: float  # J/(kg K)
    cp_l: float
    k_s: float  # W/(m K); through-plane (y) value when kx_factor != 1
    k_l: float
    L: float = 0.0  # J/kg
    T_s: float = 0.0  # solidus, deg C
    T_l: float = 0.0  # liquidus, deg C
    T_supercool: float = 0.0  # K below T_s before freezing starts (see CellProps `sc`)
    status: str = ""
    source: str = ""
    kx_factor: float = 1.0  # k_x / k_y, applied to solid and liquid; 1 = isotropic

    @property
    def is_pcm(self) -> bool:
        return self.L > 0.0

    @property
    def T_m(self) -> float:
        return 0.5 * (self.T_s + self.T_l)

    @property
    def latent_per_volume(self) -> float:
        return self.rho * self.L

    def with_melting_point(self, T_m: float) -> Material:
        """Same material with the melting range shifted to centre on T_m (for M1 sweeps)."""
        half = 0.5 * (self.T_l - self.T_s)
        return replace(self, name=f"{self.name}@{T_m:g}C", T_s=T_m - half, T_l=T_m + half)


def solid(name: str, rho: float, cp: float, k: float, source: str = "") -> Material:
    return Material(name, rho, cp, cp, k, k, source=source)


def load_library(path: Path | None = None) -> dict[str, Material]:
    """Read data/materials/properties.csv into a name -> Material dict."""
    path = path or DATA_DIR / "properties.csv"
    lib = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            nums = {k: float(row[k]) for k in
                    ("rho", "cp_s", "cp_l", "k_s", "k_l", "L", "T_s", "T_l", "T_supercool")}
            if row.get("kx_factor"):  # optional column, default isotropic
                nums["kx_factor"] = float(row["kx_factor"])
            lib[row["name"]] = Material(name=row["name"], status=row["status"],
                                        source=row["source"], **nums)
    return lib


# --- filler mixing -----------------------------------------------------------

def k_parallel(km, kf, phi):
    return (1 - phi) * km + phi * kf


def k_series(km, kf, phi):
    return 1.0 / ((1 - phi) / km + phi / kf)


def k_maxwell_eucken(km, kf, phi):
    """Dispersed filler in a continuous matrix (equals the Hashin-Shtrikman lower bound when kf > km)."""
    return km * (kf + 2 * km + 2 * phi * (kf - km)) / (kf + 2 * km - phi * (kf - km))


def k_hs_upper(km, kf, phi):
    """Hashin-Shtrikman upper bound: Maxwell-Eucken with the filler as the continuous phase."""
    return k_maxwell_eucken(kf, km, 1 - phi)


K_MODELS = {
    "parallel": k_parallel,
    "series": k_series,
    "maxwell_eucken": k_maxwell_eucken,
    "hs_upper": k_hs_upper,
}


def effective_k(km: float, kf: float, phi: float, model: str = "maxwell_eucken",
                knockdown: float = 1.0) -> float:
    """Effective conductivity of a two-phase mix.

    knockdown in (0, 1] scales the enhancement over the matrix, a crude
    stand-in for filler-matrix interface resistance.
    """
    if model not in K_MODELS:
        raise ValueError(f"unknown k model {model!r}; choose from {sorted(K_MODELS)}")
    k = K_MODELS[model](km, kf, phi)
    return km + knockdown * (k - km)


def composite(pcm: Material, filler: Material, phi: float, k_model: str = "maxwell_eucken",
              knockdown: float = 1.0, name: str | None = None) -> Material:
    """PCM + filler at volume fraction phi.

    Density by volume, cp by mass, latent heat L(phi) = L0 (1 - w) with w the
    filler mass fraction. Solid and liquid conductivities are mixed separately.
    """
    if not 0.0 <= phi < 1.0:
        raise ValueError("phi must be in [0, 1)")
    rho = (1 - phi) * pcm.rho + phi * filler.rho
    w = phi * filler.rho / rho
    return Material(
        name=name or f"{pcm.name}+{phi:.0%} {filler.name} ({k_model})",
        rho=rho,
        cp_s=(1 - w) * pcm.cp_s + w * filler.cp_s,
        cp_l=(1 - w) * pcm.cp_l + w * filler.cp_l,
        k_s=effective_k(pcm.k_s, filler.k_s, phi, k_model, knockdown),
        k_l=effective_k(pcm.k_l, filler.k_l, phi, k_model, knockdown),
        L=pcm.L * (1 - w),
        T_s=pcm.T_s,
        T_l=pcm.T_l,
        T_supercool=pcm.T_supercool,
        status=pcm.status,
        source=f"composite of {pcm.name} and {filler.name}",
    )


def aligned_fibre_composite(matrix: Material, fibre: Material, phi: float, axis: str = "y",
                            k_fibre_axial: float | None = None,
                            k_fibre_transverse: float | None = None,
                            transverse_model: str = "maxwell_eucken",
                            name: str | None = None) -> Material:
    """Matrix + unidirectionally aligned fibres at volume fraction phi (anisotropic k).

    Along the fibre axis the parallel (rule of mixtures) model applies with
    k_fibre_axial; across it the chosen model is used with k_fibre_transverse.
    These are the standard unidirectional-composite bound pair. Fibre k
    defaults to the fibre material's k_s. axis="y" is through-plane (vertical)
    fibres, "x" is in-plane. Density, cp and latent heat follow `composite`.
    """
    if axis not in ("x", "y"):
        raise ValueError("axis must be 'x' or 'y'")
    if not 0.0 <= phi < 1.0:
        raise ValueError("phi must be in [0, 1)")
    ka = fibre.k_s if k_fibre_axial is None else k_fibre_axial
    kt = fibre.k_s if k_fibre_transverse is None else k_fibre_transverse
    base = composite(matrix, fibre, phi, k_model="parallel",
                     name=name or f"{matrix.name}+{phi:.0%} {fibre.name} fibres ({axis})")

    def pair(km):
        return effective_k(km, ka, phi, "parallel"), effective_k(km, kt, phi, transverse_model)

    (ax_s, tr_s), (ax_l, tr_l) = pair(matrix.k_s), pair(matrix.k_l)
    # solver convention: k_s, k_l are the y values, kx_factor = k_x / k_y
    ky_s, ky_l, kx_s = (ax_s, ax_l, tr_s) if axis == "y" else (tr_s, tr_l, ax_s)
    # one ratio serves both phases; it is taken from the solid, so the liquid
    # k_x is exact only when the solid and liquid ratios agree
    return replace(base, k_s=ky_s, k_l=ky_l, kx_factor=kx_s / ky_s,
                   source=f"aligned-fibre composite of {matrix.name} and {fibre.name}")


# --- per-cell property arrays and enthalpy relations ---------------------------

class CellProps:
    """Material properties broadcast onto cells, with vectorised H <-> T maps."""

    def __init__(self, materials: list[Material], mat_id: np.ndarray):
        mat_id = np.asarray(mat_id).ravel()

        def col(attr):
            return np.array([getattr(m, attr) for m in materials], dtype=float)[mat_id]

        self.rho, self.cp_s, self.cp_l = col("rho"), col("cp_s"), col("cp_l")
        self.k_s, self.k_l, self.L = col("k_s"), col("k_l"), col("L")
        self.kx_factor = col("kx_factor")
        self.T_s, self.T_l = col("T_s"), col("T_l")
        self.T_supercool = col("T_supercool")
        self.is_pcm = self.L > 0
        dT = np.maximum(self.T_l - self.T_s, _MUSHY_MIN)
        cp_m = 0.5 * (self.cp_s + self.cp_l)
        self._C_s = self.rho * self.cp_s
        self._C_m = self.rho * (cp_m + self.L / dT)
        self._C_l = self.rho * self.cp_l
        self.H_l = self._C_m * dT  # enthalpy at the liquidus

    def H_from_T(self, T):
        T = np.broadcast_to(T, self.rho.shape)
        x = T - self.T_s
        return np.where(x < 0, self._C_s * x,
                        np.where(T <= self.T_l, self._C_m * x,
                                 self.H_l + self._C_l * (T - self.T_l)))

    def T_from_H(self, H, sc=None):
        """Temperature at enthalpy H; cells with sc=True use the extended liquid branch."""
        T = np.where(H < 0, self.T_s + H / self._C_s,
                     np.where(H <= self.H_l, self.T_s + H / self._C_m,
                              self.T_l + (H - self.H_l) / self._C_l))
        if sc is None:
            return T
        return np.where(sc, self.T_l + (H - self.H_l) / self._C_l, T)

    def capacity(self, H, sc=None):
        """dH/dT (J/m^3K) at enthalpy H; the mushy branch includes the latent slope."""
        C = np.where(H < 0, self._C_s, np.where(H <= self.H_l, self._C_m, self._C_l))
        return C if sc is None else np.where(sc, self._C_l, C)

    def liquid_fraction(self, H, sc=None):
        fl = np.where(self.is_pcm, np.clip(H / self.H_l, 0.0, 1.0), 0.0)
        return fl if sc is None else np.where(sc, 1.0, fl)

    def conductivity(self, fl):
        return self.k_s + fl * (self.k_l - self.k_s)

    def conductivity_xy(self, fl):
        """(kx, ky) arrays; ky is the through-plane value, kx = kx_factor * ky."""
        ky = self.conductivity(fl)
        return self.kx_factor * ky, ky
