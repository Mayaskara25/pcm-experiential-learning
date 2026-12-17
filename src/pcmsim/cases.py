"""GPU package stack: die, TIM, buffer layer (PCM, copper or none), lid, cold plate.

The 2D domain is a symmetric half unit cell of a finned buffer layer: a
copper fin of half-width metal_fraction * pitch / 2 at x = 0 and PCM beside
it, with adiabatic (symmetry) sides. Heating is uniform over the die, so
this cell repeats across the die. The cold plate is an effective h to the
coolant on top of the lid.

Default dimensions are assumptions for a large data-center GPU, not data
for any specific product. Change them per study and state them.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

from .grid import Layer, stack_grid
from .materials import Material, load_library, solid
from .solver import Boundary, HeatSource, Model, Result, run

_LIB = load_library()
COPPER = _LIB["copper"]
SILICON = _LIB["silicon"]


@dataclass
class Buffer:
    """Layer between TIM and lid.

    kind: "none" (no layer), "solid" (one material) or "finned" (metal fins + PCM).
    """
    kind: str = "none"
    thickness: float = 0.0
    material: Material | None = None  # PCM/composite for "finned", the solid for "solid"
    metal_fraction: float = 0.0  # fin volume fraction for "finned"
    fin_material: Material = COPPER

    def __post_init__(self):
        if self.kind not in ("none", "solid", "finned"):
            raise ValueError("kind must be none, solid or finned")
        if self.kind != "none" and (self.material is None or self.thickness <= 0):
            raise ValueError("solid and finned buffers need a material and a thickness")

    @property
    def mass_per_area(self) -> float:
        if self.kind == "none":
            return 0.0
        if self.kind == "solid":
            return self.material.rho * self.thickness
        f = self.metal_fraction
        return (f * self.fin_material.rho + (1 - f) * self.material.rho) * self.thickness

    @property
    def label(self) -> str:
        if self.kind == "none":
            return "no buffer"
        if self.kind == "solid":
            return f"{self.material.name} {self.thickness * 1e3:.2g} mm"
        return f"{self.material.name} + {self.metal_fraction:.0%} {self.fin_material.name} fins, {self.thickness * 1e3:.2g} mm"


def copper_equal_volume(b: Buffer) -> Buffer:
    return Buffer("solid", b.thickness, COPPER)


def copper_equal_mass(b: Buffer) -> Buffer:
    return Buffer("solid", b.mass_per_area / COPPER.rho, COPPER)


@dataclass
class GPUStack:
    die_area: float = 800e-6  # m^2 (about 28 x 28 mm)
    t_die: float = 0.75e-3
    t_tim: float = 50e-6
    t_lid: float = 1.0e-3
    tim: Material = field(default_factory=lambda: _LIB["tim_grease"])
    h_eff: float = 5e4  # W/m^2K, cold plate to coolant per die area (R about 0.025 K/W at 800 mm^2)
    T_coolant: float = 35.0
    pitch: float = 2e-3  # fin pitch (only matters for finned buffers)
    nx: int = 10
    cells_die: int = 4
    cells_tim: int = 1
    cells_buffer: int = 16
    cells_lid: int = 3

    def with_(self, **kw) -> GPUStack:
        return replace(self, **kw)


class GPUCase:
    """A built model plus the conversion from GPU watts to model watts."""

    def __init__(self, stack: GPUStack, buffer: Buffer, T0: float | None = None):
        self.stack, self.buffer = stack, buffer
        width = stack.pitch / 2
        layers = [Layer(SILICON, stack.t_die, stack.cells_die), Layer(stack.tim, stack.t_tim, stack.cells_tim)]
        y_buf = stack.t_die + stack.t_tim
        if buffer.kind != "none":
            fill = buffer.material
            layers.append(Layer(fill, buffer.thickness, stack.cells_buffer))
        layers.append(Layer(COPPER, stack.t_lid, stack.cells_lid))
        nx = 1 if buffer.kind != "finned" else stack.nx
        self.grid = stack_grid(width, nx, layers, depth=1.0)
        if buffer.kind == "finned" and buffer.metal_fraction > 0:
            fin_w = buffer.metal_fraction * width
            # snap the fin edge to the nearest cell edge so the metal fraction is exact on the grid
            edge = self.grid.x_edges[np.argmin(np.abs(self.grid.x_edges - fin_w))]
            if edge == 0.0:
                edge = self.grid.x_edges[1]
            self.grid.paint(buffer.fin_material, x0=0.0, x1=edge,
                            y0=y_buf, y1=y_buf + buffer.thickness)
        self.power_scale = width * self.grid.depth / stack.die_area
        self._workload = None
        self.model = Model(self.grid, [Boundary("top", "robin", h=stack.h_eff, T=stack.T_coolant)],
                           [HeatSource(self._power, "bottom")],
                           T0=stack.T_coolant if T0 is None else T0)

    def set_workload(self, workload) -> None:
        """Set the GPU power profile (W, as a function of model time) used by model steps."""
        self._workload = workload

    def _power(self, t: float) -> float:
        return 0.0 if self._workload is None else self._workload(t) * self.power_scale

    @property
    def junction(self) -> tuple[float, float]:
        """Probe point: centre of the bottom die cell above the fin (x = 0)."""
        return (self.grid.xc[0], self.grid.yc[0])

    def run(self, workload, t_end: float, dt: float, snapshot_times=None) -> Result:
        """Run from the current state for t_end seconds of workload (GPU watts)."""
        self._workload = workload
        offset = self.model.t
        shifted = _Shifted(workload, offset)
        self._workload = shifted
        return run(self.model, offset + t_end, dt, breakpoints=shifted.breakpoints,
                   probes={"junction": self.junction}, snapshot_times=snapshot_times)

    def set_steady(self, P: float) -> None:
        """Jump to the steady state at constant GPU power P (large implicit steps)."""
        self._workload = lambda t: P
        for _ in range(60):
            T_prev = self.model.T.copy()
            self.model.step(1e4)
            if np.max(np.abs(self.model.T - T_prev)) < 1e-6:
                break
        self.model.t = 0.0


class _Shifted:
    """Workload seen with its time origin at `offset` (so repeated runs continue the profile)."""

    def __init__(self, w, offset):
        self.w, self.offset = w, offset

    def __call__(self, t):
        return self.w(t - self.offset)

    def breakpoints(self, t0, t1):
        bp = getattr(self.w, "breakpoints", None)
        if bp is None:
            return []
        return [b + self.offset for b in bp(t0 - self.offset, t1 - self.offset)]
