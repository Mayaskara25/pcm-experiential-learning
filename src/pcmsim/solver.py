"""Implicit 2D enthalpy solver with energy-balance logging.

Finite volumes, cell-centred, backward Euler in time. The nonlinearity of
H(T) is handled with the Voller-Swaminathan linearisation: each iteration
solves for T with H ~ H_k + C_k (T - T_k), then updates H and resets
T = T(H). Conductivity is lagged one iteration (it depends on liquid fraction).

Supercooling: each cell carries a `nucleated` flag. A fully liquid cell of a
material with T_supercool > 0 is un-nucleated and follows the liquid branch
extended below T_l (no latent release) until its temperature falls below
T_s - T_supercool; it then nucleates and returns to the normal H(T) curve
(recalescence). It becomes un-nucleated again once fully liquid. The flag is
updated between steps; only the H <-> T map changes, so energy is conserved.

Energy balance per step: V (H_new - H_old) summed over cells equals
(heat in - heat out) * dt. The residual is logged every step.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu

from .grid import Grid

SIDES = ("bottom", "top", "left", "right")


@dataclass
class Boundary:
    """Thermal condition on (part of) one side. Unset parts of a side are adiabatic.

    kind: "robin" (h, T_inf) or "dirichlet" (T). `span` limits it to a
    coordinate range along the side (x for bottom/top, y for left/right).
    """
    side: str
    kind: str
    h: float = 0.0
    T: float = 0.0
    span: tuple[float, float] | None = None

    def __post_init__(self):
        if self.side not in SIDES:
            raise ValueError(f"side must be one of {SIDES}")
        if self.kind not in ("robin", "dirichlet"):
            raise ValueError("kind must be 'robin' or 'dirichlet'")


@dataclass
class HeatSource:
    """Surface heat input of total power power(t) (W) over a span of one side."""
    power: Callable[[float], float]
    side: str = "bottom"
    span: tuple[float, float] | None = None


@dataclass
class StepInfo:
    iterations: int
    converged: bool
    residual: float  # J, energy-balance error of this step
    energy_in: float  # J
    energy_out: float  # J


def _edge_cells(grid: Grid, side: str):
    """Flat cell indices along a side, face areas, half-cell distances and coordinates."""
    nx, ny = grid.nx, grid.ny
    if side in ("bottom", "top"):
        j = 0 if side == "bottom" else ny - 1
        idx = j * nx + np.arange(nx)
        return idx, grid.dx * grid.depth, np.full(nx, grid.dy[j] / 2), grid.xc, grid.dx
    i = 0 if side == "left" else nx - 1
    idx = np.arange(ny) * nx + i
    return idx, grid.dy * grid.depth, np.full(ny, grid.dx[i] / 2), grid.yc, grid.dy


def _span_weights(coord, size, span):
    """Fraction of each edge face inside span (1 everywhere if span is None)."""
    if span is None:
        return np.ones_like(coord)
    lo, hi = coord - size / 2, coord + size / 2
    return np.clip((np.minimum(hi, span[1]) - np.maximum(lo, span[0])) / size, 0.0, 1.0)


class Model:
    """A grid, its boundary conditions and heat sources, plus the current state."""

    def __init__(self, grid: Grid, boundaries: list[Boundary], sources: list[HeatSource],
                 T0: float, tol: float = 1e-6, max_iter: int = 60,
                 contact: dict[tuple[str, str], float] | None = None):
        """contact: {(material name, material name): R_c in K m^2/W}, a thermal contact resistance added on
        every internal face between cells of those two materials (order of the pair does not matter)."""
        self.grid = grid
        self.contact = dict(contact or {})
        self.props = grid.props()
        self.boundaries = boundaries
        self.sources = sources
        self.tol = tol
        self.max_iter = max_iter
        self.V = grid.volume.ravel()
        self.t = 0.0
        self.H = self.props.H_from_T(np.full(grid.n, float(T0)))
        self.T = self.props.T_from_H(self.H)
        p = self.props
        self._can_supercool = p.is_pcm & (p.T_supercool > 0)
        self.nucleated = ~(self._can_supercool & (self.H >= p.H_l))
        self._build_index()
        self._build_boundaries()
        self._build_sources()

    # --- setup ---------------------------------------------------------------

    def _build_index(self):
        nx, ny = self.grid.nx, self.grid.ny
        ids = np.arange(self.grid.n).reshape(ny, nx)
        self._xa, self._xb = ids[:, :-1].ravel(), ids[:, 1:].ravel()
        self._ya, self._yb = ids[:-1, :].ravel(), ids[1:, :].ravel()
        n = self.grid.n
        a = np.concatenate([self._xa, self._ya])
        b = np.concatenate([self._xb, self._yb])
        self._rows = np.concatenate([np.arange(n), a, b])
        self._cols = np.concatenate([np.arange(n), b, a])
        dx, dy, depth = self.grid.dx, self.grid.dy, self.grid.depth
        # x-faces: area dy*depth, half-distances dx/2 on each side
        self._x_area = np.broadcast_to((dy * depth)[:, None], (ny, nx - 1)).ravel()
        self._x_da = np.broadcast_to(dx[None, :-1] / 2, (ny, nx - 1)).ravel()
        self._x_db = np.broadcast_to(dx[None, 1:] / 2, (ny, nx - 1)).ravel()
        self._y_area = np.broadcast_to((dx * depth)[None, :], (ny - 1, nx)).ravel()
        self._y_da = np.broadcast_to(dy[:-1, None] / 2, (ny - 1, nx)).ravel()
        self._y_db = np.broadcast_to(dy[1:, None] / 2, (ny - 1, nx)).ravel()
        # contact resistance per face (K m^2/W), zero unless the face joins a listed material pair
        names = [m.name for m in self.grid.materials]
        rc = np.zeros((len(names), len(names)))
        for (a, b), r in self.contact.items():
            if a not in names or b not in names:
                raise ValueError(f"contact pair {(a, b)} not in grid materials {names}")
            rc[names.index(a), names.index(b)] = rc[names.index(b), names.index(a)] = r
        mid = self.grid.mat_id.ravel()
        self._x_rc = rc[mid[self._xa], mid[self._xb]]
        self._y_rc = rc[mid[self._ya], mid[self._yb]]

    def _build_boundaries(self):
        """Per boundary face: cell index, area-weighted 'h' (inf for Dirichlet), T_b, half distance."""
        cells, area, half, hval, Tb, xn = [], [], [], [], [], []
        for b in self.boundaries:
            idx, a, d, coord, size = _edge_cells(self.grid, b.side)
            w = _span_weights(coord, size, b.span)
            keep = w > 0
            cells.append(idx[keep])
            area.append((a * w)[keep])
            half.append(d[keep])
            hval.append(np.full(keep.sum(), np.inf if b.kind == "dirichlet" else b.h))
            Tb.append(np.full(keep.sum(), b.T))
            xn.append(np.full(keep.sum(), b.side in ("left", "right")))
        cat = (lambda xs: np.concatenate(xs)) if cells else (lambda xs: np.zeros(0))
        self._b_cell = cat(cells).astype(int)
        self._b_area, self._b_half = cat(area), cat(half)
        self._b_h, self._b_T = cat(hval), cat(Tb)
        self._b_xnormal = cat(xn).astype(bool)  # left/right faces conduct with kx

    def _build_sources(self):
        self._src = []
        for s in self.sources:
            idx, a, _, coord, size = _edge_cells(self.grid, s.side)
            w = a * _span_weights(coord, size, s.span)
            self._src.append((idx, w / w.sum(), s.power))

    def set_boundary_T(self, values) -> None:
        """Set the ambient temperature of the Robin boundary faces (deg C).

        A scalar applies to every Robin face (Dirichlet faces keep their value);
        an array must have one entry per boundary face, in construction order.
        """
        if np.ndim(values) == 0:
            self._b_T = np.where(np.isinf(self._b_h), self._b_T, float(values))
        else:
            values = np.asarray(values, float)
            if values.shape != self._b_T.shape:
                raise ValueError("need one temperature per boundary face")
            self._b_T = values.copy()

    # --- per-iteration assembly ------------------------------------------------

    def _conductances(self, ky, kx=None):
        """Face conductances (W/K); kx defaults to ky (isotropic)."""
        kx = ky if kx is None else kx
        gx = self._x_area / (self._x_da / kx[self._xa] + self._x_db / kx[self._xb] + self._x_rc)
        gy = self._y_area / (self._y_da / ky[self._ya] + self._y_db / ky[self._yb] + self._y_rc)
        kb = np.where(self._b_xnormal, kx[self._b_cell], ky[self._b_cell])
        r = self._b_half / kb
        with np.errstate(divide="ignore"):
            gb = self._b_area / (r + np.where(np.isinf(self._b_h), 0.0, 1.0 / self._b_h))
        return np.concatenate([gx, gy]), gb

    @property
    def supercooled(self) -> np.ndarray:
        """Mask of cells that are liquid below T_l on the metastable branch."""
        return ~self.nucleated & (self.T < self.props.T_l)

    def _sc(self):
        """Branch flag for the property maps; None keeps the plain curve."""
        return None if not self._can_supercool.any() else ~self.nucleated

    def _update_nucleation(self):
        """Flip flags from the end-of-previous-step state and remap T on the new branch."""
        if not self._can_supercool.any():
            return
        p = self.props
        melted = self._can_supercool & (self.H >= p.H_l)
        trigger = ~self.nucleated & (self.T < p.T_s - p.T_supercool)
        nucleated = (self.nucleated | trigger) & ~melted
        if (nucleated != self.nucleated).any():
            self.nucleated = nucleated
            self.T = p.T_from_H(self.H, self._sc())

    def source_power(self, t: float) -> np.ndarray:
        q = np.zeros(self.grid.n)
        for idx, frac, power in self._src:
            np.add.at(q, idx, frac * power(t))
        return q

    # --- time stepping ---------------------------------------------------------

    def step(self, dt: float, power_time: float | None = None) -> StepInfo:
        """Advance by dt. Source power is evaluated at power_time (default: mid-step)."""
        n = self.grid.n
        t_eval = self.t + dt / 2 if power_time is None else power_time
        Q = self.source_power(t_eval)
        self._update_nucleation()
        sc = self._sc()
        H_old = self.H
        H, T = H_old.copy(), self.T.copy()
        bc = self._b_cell
        converged = False
        for it in range(1, self.max_iter + 1):
            kx, ky = self.props.conductivity_xy(self.props.liquid_fraction(H, sc))
            g, gb = self._conductances(ky, kx)
            C = self.props.capacity(H, sc)
            diag = self.V * C / dt
            diag = diag + np.bincount(np.concatenate([self._xa, self._ya]), g, n) \
                + np.bincount(np.concatenate([self._xb, self._yb]), g, n) \
                + np.bincount(bc, gb, n)
            A = sp.csc_matrix((np.concatenate([diag, -g, -g]), (self._rows, self._cols)), shape=(n, n))
            rhs = self.V * (C * T - (H - H_old)) / dt + Q + np.bincount(bc, gb * self._b_T, n)
            T_lin = splu(A).solve(rhs)
            H = H + C * (T_lin - T)
            T_new = self.props.T_from_H(H, sc)
            change = np.max(np.abs(T_lin - T))
            T = T_new
            if change < self.tol:
                converged = True
                break
        if not converged:
            warnings.warn(f"t={self.t:.4g}s: enthalpy iteration not converged (last change {change:.2e} K)")

        e_in = Q.sum() * dt
        e_out = np.sum(gb * (T[bc] - self._b_T)) * dt
        stored = np.sum(self.V * (H - H_old))
        self.H, self.T = H, T
        self.t += dt
        return StepInfo(it, converged, stored - (e_in - e_out), e_in, e_out)

    # --- convenience -------------------------------------------------------------

    def field(self, values: np.ndarray | None = None) -> np.ndarray:
        """Reshape a flat cell array (default: temperature) to (ny, nx)."""
        return (self.T if values is None else values).reshape(self.grid.ny, self.grid.nx)

    def liquid_fraction(self) -> np.ndarray:
        return self.props.liquid_fraction(self.H, self._sc())

    def stored_energy(self) -> float:
        return float(np.sum(self.V * self.H))

    def boundary_heat_out(self) -> float:
        """Current heat leaving through Robin/Dirichlet boundaries (W)."""
        kx, ky = self.props.conductivity_xy(self.liquid_fraction())
        _, gb = self._conductances(ky, kx)
        return float(np.sum(gb * (self.T[self._b_cell] - self._b_T)))


@dataclass
class Result:
    t: np.ndarray
    power: np.ndarray
    probes: dict[str, np.ndarray]
    T_max: np.ndarray
    melt_fraction: np.ndarray  # volume-weighted liquid fraction over PCM cells
    residual: np.ndarray  # J per step
    energy_in: np.ndarray  # cumulative J
    iterations: np.ndarray
    snapshots: dict[float, dict[str, np.ndarray]] = field(default_factory=dict)

    @property
    def relative_residual(self) -> float:
        """Sum of |step residuals| over total energy input."""
        return float(np.sum(np.abs(self.residual)) / max(self.energy_in[-1], 1e-300))


def run(model: Model, t_end: float, dt: float, breakpoints: Callable[[float, float], list] | None = None,
        probes: dict[str, tuple[float, float]] | None = None,
        snapshot_times: list[float] | None = None) -> Result:
    """Integrate to t_end with step dt, never stepping across a workload breakpoint.

    breakpoints(t0, t1) returns times in (t0, t1) where the power jumps;
    snapshot_times are also hit exactly.
    """
    probes = probes or {}
    probe_idx = {name: np.ravel_multi_index(model.grid.locate(*xy), (model.grid.ny, model.grid.nx))
                 for name, xy in probes.items()}
    pcm = model.props.is_pcm
    v_pcm = model.V[pcm].sum()
    snaps = sorted(snapshot_times or [])
    stops = set(snaps)

    rec = {k: [] for k in ("t", "P", "Tmax", "fl", "res", "ein", "it")}
    rec_probe = {name: [] for name in probes}
    out_snaps: dict[float, dict[str, np.ndarray]] = {}

    def record(P, res, ein, it):
        rec["t"].append(model.t)
        rec["P"].append(P)
        rec["Tmax"].append(model.T.max())
        fl = model.liquid_fraction()
        rec["fl"].append(float((model.V[pcm] * fl[pcm]).sum() / v_pcm) if v_pcm > 0 else 0.0)
        rec["res"].append(res)
        rec["ein"].append(ein)
        rec["it"].append(it)
        for name, idx in probe_idx.items():
            rec_probe[name].append(model.T[idx])

    def snap():
        out_snaps[round(model.t, 9)] = {"T": model.field().copy(),
                                        "fl": model.field(model.liquid_fraction()).copy()}

    record(model.source_power(model.t).sum(), 0.0, 0.0, 0)
    if 0.0 in stops:
        snap()
    e_cum = 0.0
    eps = 1e-12 * max(t_end, 1.0)
    while model.t < t_end - eps:
        t1 = min(model.t + dt, t_end)
        cuts = [s for s in snaps if model.t + eps < s < t1 - eps]
        if breakpoints is not None:
            cuts += [b for b in breakpoints(model.t, t1) if model.t + eps < b < t1 - eps]
        if cuts:
            t1 = min(cuts)
        h = t1 - model.t
        P = model.source_power(model.t + h / 2).sum()
        info = model.step(h)
        e_cum += info.energy_in
        record(P, info.residual, e_cum, info.iterations)
        if any(abs(model.t - s) <= eps for s in stops):
            snap()

    return Result(
        t=np.array(rec["t"]), power=np.array(rec["P"]),
        probes={k: np.array(v) for k, v in rec_probe.items()},
        T_max=np.array(rec["Tmax"]), melt_fraction=np.array(rec["fl"]),
        residual=np.array(rec["res"]), energy_in=np.array(rec["ein"]),
        iterations=np.array(rec["it"]), snapshots=out_snaps,
    )
