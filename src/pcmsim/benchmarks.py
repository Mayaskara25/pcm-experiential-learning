"""Benchmark cases from the literature, set up exactly as published.

singh2021: Singh, Rangarajan, Choobineh, Sammakia, IEEE TCPMT 11(11) 2021,
doi:10.1109/TCPMT.2021.3108054. 1D effective medium of n-eicosane + copper
(parallel k model) under intermittent pulses. See data/benchmarks/singh2021/README.md.
"""
import numpy as np

from .grid import Layer, stack_grid
from .materials import Material, composite, solid
from .solver import Boundary, HeatSource, Model

EICOSANE = Material("n-eicosane (Singh 2021)", rho=769, cp_s=2460, cp_l=2460, k_s=0.15, k_l=0.15,
                    L=247.3e3, T_s=36.5, T_l=37.5)
COPPER = solid("copper (Singh 2021)", 8960, 350, 387.6)
WIDTH, AREA, H_TOP, T_INIT, T_INF = 25e-3, 25e-3 * 25e-3, 10.0, 27.0, 27.0
ENERGY = {2.5: 125.0, 5.0: 250.0, 10.0: 500.0}  # J per pulse, Table III
T_OFF = {2.5: 2000.0, 5.0: 4000.0, 10.0: 8000.0}  # s, Table IV


def singh2021_medium(phi_pcm: float) -> Material:
    if phi_pcm == 0.0:
        return COPPER
    return composite(EICOSANE, COPPER, 1.0 - phi_pcm, k_model="parallel")


def singh2021_peaks(height_mm, phi_pcm, t_on, off_fraction=1.0, cycles=10, cell=0.025e-3):
    h = height_mm * 1e-3
    grid = stack_grid(WIDTH, 1, [Layer(singh2021_medium(phi_pcm), h, int(round(h / cell)))], depth=WIDTH)
    power = ENERGY[height_mm] / t_on
    state = {"P": 0.0}
    model = Model(grid, [Boundary("top", "robin", h=H_TOP, T=T_INF)],
                  [HeatSource(lambda t: state["P"], "bottom")], T0=T_INIT)
    k0 = grid.props().k_s[0]
    half = cell / 2
    t_off = off_fraction * T_OFF[height_mm]
    peaks = []
    for _ in range(cycles):
        state["P"] = power
        peak = -np.inf
        for _ in range(200):
            model.step(t_on / 200)
            # base (heated face) temperature from the bottom cell centre
            peak = max(peak, model.T[0] + power / AREA * half / k0)
        state["P"] = 0.0
        for dt in np.full(400, t_off / 400):
            model.step(dt)
        peaks.append(peak)
    return peaks


# --- Oelkers et al. 2026: measured thermal impedance of a skived-Cu / hexadecane composite ----------------
# Zenodo doi:10.5281/zenodo.23852372 (dataset, git-ignored), rig and geometry from ITherm 2025
# doi:10.1109/ITherm55376.2025.11235688; see docs/data-extraction-round4.md section 1 and docs/validation.md.
import csv as _csv
from dataclasses import replace as _replace
from pathlib import Path as _Path

from .materials import load_library as _load_library

OELKERS_DIR = _Path(__file__).resolve().parents[2] / "data" / "benchmarks" / "oelkers2026" / "TCPMT_Zth_data"
OELKERS_FOOTPRINT = 644.9e-6  # m^2 (25.38 x 25.41 mm)
OELKERS_HALF_PITCH = 0.146e-3  # m, half of fin pitch 0.292 mm
OELKERS_CU_FRACTION = 0.375  # copper fraction of the fin layer (measured)
OELKERS_T_BASE, OELKERS_T_FIN = 2.13e-3, 1.85e-3  # m
OELKERS_T_EPOXY = 50e-6  # m, assumed bond-line thickness (the resistance R1 is fitted, not this)
OELKERS_EPOXY_RHOCP = 2.5e6  # J/m3K, assumed
# Pyrolytic graphite TIM (Panasonic PGS): thickness and k are assumptions; its through-plane resistance is
# small next to the fitted R2, but its in-plane k spreads heat from fin tips and gaps to the cold plate.
OELKERS_T_PGS, OELKERS_K_PGS_IN, OELKERS_K_PGS_THROUGH = 100e-6, 700.0, 5.0
OELKERS_DT_COLD_RISE = 1.22  # K at 27.42 W, measured cold-side rise
OELKERS_P_FULL = 27.424  # W
OELKERS_T_END = 3500.0  # s


def oelkers2026_materials(k_s=None, cp_s=None):
    """(hexadecane, copper) from the library. Solid-hexadecane k and cp are NOT in the paper:
    by default they equal the liquid values; pass k_s / cp_s (W/mK, J/kgK) to override."""
    lib = _load_library()
    hexa = lib["hexadecane"]
    hexa = _replace(hexa, k_s=hexa.k_l if k_s is None else k_s, cp_s=hexa.cp_l if cp_s is None else cp_s)
    return hexa, lib["copper_c11000"]


def oelkers2026_fill(hexa: Material, fill: float) -> Material:
    """Gap material when only a fraction `fill` of the gap volume holds hexadecane, the rest void/air.

    Effective medium: heat capacity and latent heat scale with fill (rho scaled, cp and L per kg kept);
    k is the parallel mix with air (0.026 W/mK). Voids, incomplete wetting and fin-PCM contact loss are
    lumped into this one parameter; it is fitted, not measured (the paper gives no fill mass).
    """
    if not 0.0 < fill <= 1.0:
        raise ValueError("fill must be in (0, 1]")
    if fill == 1.0:
        return hexa
    k_air = 0.026
    return _replace(hexa, name=f"{hexa.name} (fill {fill:.2f})", rho=hexa.rho * fill,
                    k_s=fill * hexa.k_s + (1 - fill) * k_air, k_l=fill * hexa.k_l + (1 - fill) * k_air)


def oelkers2026_model(R1, R2, Tf, P, hexa=None, nx=16, ny=(2, 16, 16), fill=1.0, film=0.0, c_app=0.0, r_c=0.0):
    """Half unit cell of the skived fin array as a 2D Model; returns (model, grid, power_per_cell, flux).

    Assumptions: fins are uniform plates (1D in the fin direction), so one half pitch x depth slice
    represents the footprint; symmetry sides are adiabatic; the fin half-thickness is snapped to
    nx*0.375 cells so the copper fraction is exact. Stack from the heater face (y=0): silver-epoxy bond
    (thin layer, k = t/R1, small heat capacity), copper base, fin layer (copper fin at x=0, hexadecane
    gap beside it), then a Robin face with h = 1/R2 (graphite TIM + cold plate, per footprint area)
    to the constant cold-side temperature Tf, applied above a graphite-sheet layer (anisotropic k) that
    spreads heat laterally across fin tips and gaps. R1, R2 in K m^2/W. Initial state uniform at Tf, power step P.
    fill: hexadecane fraction of the gap volume (oelkers2026_fill). film: thickness (m) of a hexadecane film
    between fin tips and the graphite sheet (the paper notes the PCM also acts as the cold-side TIM); both fitted.
    c_app: lumped heat capacity (J/K) of the apparatus on the heater side (heater, rubber spacer, housing), added to
    the epoxy layer; Oelkers et al. IJHMT 2026 (doi:10.1016/j.ijheatmasstransfer.2026.128493) fitted 3 J/K.
    r_c: fin-PCM contact resistance (K m^2/W) on every copper-hexadecane face (fin sides and gap floor); fitted.
    """
    hexa_full = hexa or oelkers2026_materials()[0]
    hexa = oelkers2026_fill(hexa_full, fill)
    cu = oelkers2026_materials()[1]
    rhocp = OELKERS_EPOXY_RHOCP + c_app / (OELKERS_FOOTPRINT * OELKERS_T_EPOXY)
    epoxy = Material("silver epoxy (effective)", rho=rhocp / 1000.0, cp_s=1000.0, cp_l=1000.0,
                     k_s=OELKERS_T_EPOXY / R1, k_l=OELKERS_T_EPOXY / R1)
    pgs = Material("pyrolytic graphite sheet (assumed)", rho=1500.0, cp_s=800.0, cp_l=800.0,
                   k_s=OELKERS_K_PGS_THROUGH, k_l=OELKERS_K_PGS_THROUGH,
                   kx_factor=OELKERS_K_PGS_IN / OELKERS_K_PGS_THROUGH)
    n_fin = OELKERS_CU_FRACTION * nx
    if abs(n_fin - round(n_fin)) > 1e-9:
        raise ValueError("nx must make nx*0.375 an integer (multiple of 8)")
    depth = 25.4e-3
    grid = stack_grid(OELKERS_HALF_PITCH, nx, [Layer(epoxy, OELKERS_T_EPOXY, ny[0]), Layer(cu, OELKERS_T_BASE, ny[1]),
                                               Layer(hexa, OELKERS_T_FIN, ny[2])]
                      + ([Layer(hexa_full, film, max(1, ny[0]))] if film > 0 else [])
                      + [Layer(pgs, OELKERS_T_PGS, max(1, ny[0]))], depth)
    y0 = OELKERS_T_EPOXY + OELKERS_T_BASE
    grid.paint(cu, x0=0.0, x1=OELKERS_CU_FRACTION * OELKERS_HALF_PITCH * (1 + 1e-9), y0=y0, y1=y0 + OELKERS_T_FIN)
    flux = P / OELKERS_FOOTPRINT
    p_cell = flux * OELKERS_HALF_PITCH * depth
    model = Model(grid, [Boundary("top", "robin", h=1.0 / R2, T=Tf)],
                  [HeatSource(lambda t: p_cell, "bottom")], T0=Tf,
                  contact={(cu.name, hexa.name): r_c} if r_c > 0 else None)
    return model, grid, p_cell, flux


def oelkers2026_zth(R1, R2, Tf, P=OELKERS_P_FULL, hexa=None, nx=16, ny=(2, 16, 16), n_steps=400, fill=1.0, film=0.0,
                    c_app=0.0, r_c=0.0, t_first=0.01, t_end=OELKERS_T_END, rising_T0=False, tau_T0=0.0):
    """Zth(t) = (T_heater_face - Tf)/P over a power step; returns (t, Zth) at the step ends.

    Log-spaced backward-Euler steps from t_first to t_end (first step 0 -> t_first). The heater-face
    temperature is the mean bottom-cell temperature plus flux * half-cell / k. If rising_T0, the cold
    side relaxes (time constant tau_T0 s, 0 = quasi-static, lagged one step) to Tf + 1.22 K * Q_out/27.42 W,
    a crude model of the measured cold-plate rise; Zth stays referenced to Tf, as in the dataset (T_h,0).
    """
    model, grid, p_cell, flux = oelkers2026_model(R1, R2, Tf, P, hexa, nx, ny, fill, film, c_app, r_c)
    k0 = grid.props().k_s[0]
    corr = flux * grid.dy[0] / 2 / k0
    edges = np.concatenate([[0.0], np.geomspace(t_first, t_end, n_steps)])
    z = np.empty(n_steps)
    scale = OELKERS_FOOTPRINT / (OELKERS_HALF_PITCH * grid.depth)
    T_cold = Tf
    for i in range(n_steps):
        dt = edges[i + 1] - edges[i]
        if rising_T0:
            target = Tf + OELKERS_DT_COLD_RISE * model.boundary_heat_out() * scale / OELKERS_P_FULL
            T_cold = target if tau_T0 <= 0 else target + (T_cold - target) * np.exp(-dt / tau_T0)
            model.set_boundary_T(T_cold)
        model.step(dt)
        z[i] = (model.T[:grid.nx].mean() + corr - Tf) / P
    return edges[1:], z


def oelkers2026_conditions():
    """Rows of conditions.csv as dicts (numbers converted)."""
    with open(OELKERS_DIR / "conditions.csv", newline="") as f:
        rows = list(_csv.DictReader(f))
    for r in rows:
        for k in ("Tf_label_C", "Tf_measured_C", "q_label_W_per_cm2", "q_W_per_cm2", "power_W"):
            r[k] = float(r[k])
    return rows


def oelkers2026_load(rel_path, n=300, t_min=0.05):
    """Measured (t, Zth) from a dataset csv: mean in each of n log-spaced bins (0.05 s to the end),
    at the bin centres; empty early bins are dropped. Centres are identical across files."""
    a = np.loadtxt(OELKERS_DIR / rel_path, delimiter=",", skiprows=1)
    t, z = a[:, 0], a[:, 1]
    edges = np.geomspace(t_min, 3500.06, n + 1)
    idx = np.digitize(t, edges) - 1
    ok = (idx >= 0) & (idx < n)
    cnt = np.bincount(idx[ok], minlength=n)
    zs = np.bincount(idx[ok], weights=z[ok], minlength=n)
    keep = cnt > 0
    centres = np.sqrt(edges[:-1] * edges[1:])  # same grid for every file
    return centres[keep], zs[keep] / cnt[keep]
