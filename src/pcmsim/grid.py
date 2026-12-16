"""Rectilinear 2D finite-volume grid with a material map.

Cells are indexed [j, i] with j along y (bottom to top) and i along x.
The model is a cross-section with a finite `depth` (m) out of plane, so
powers are in W and volumes in m^3.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .materials import CellProps, Material


@dataclass
class Layer:
    material: Material
    thickness: float  # m
    cells: int


@dataclass
class Grid:
    x_edges: np.ndarray
    y_edges: np.ndarray
    depth: float
    materials: list[Material] = field(default_factory=list)
    mat_id: np.ndarray | None = None  # (ny, nx) ints into materials

    def __post_init__(self):
        self.x_edges = np.asarray(self.x_edges, float)
        self.y_edges = np.asarray(self.y_edges, float)
        if self.mat_id is None:
            self.mat_id = np.zeros((self.ny, self.nx), dtype=int)

    @property
    def nx(self) -> int:
        return len(self.x_edges) - 1

    @property
    def ny(self) -> int:
        return len(self.y_edges) - 1

    @property
    def n(self) -> int:
        return self.nx * self.ny

    @property
    def dx(self) -> np.ndarray:
        return np.diff(self.x_edges)

    @property
    def dy(self) -> np.ndarray:
        return np.diff(self.y_edges)

    @property
    def xc(self) -> np.ndarray:
        return 0.5 * (self.x_edges[1:] + self.x_edges[:-1])

    @property
    def yc(self) -> np.ndarray:
        return 0.5 * (self.y_edges[1:] + self.y_edges[:-1])

    @property
    def width(self) -> float:
        return self.x_edges[-1] - self.x_edges[0]

    @property
    def height(self) -> float:
        return self.y_edges[-1] - self.y_edges[0]

    @property
    def volume(self) -> np.ndarray:
        return self.dy[:, None] * self.dx[None, :] * self.depth

    def material_index(self, m: Material) -> int:
        for idx, existing in enumerate(self.materials):
            if existing == m:
                return idx
        self.materials.append(m)
        return len(self.materials) - 1

    def paint(self, m: Material, x0=-np.inf, x1=np.inf, y0=-np.inf, y1=np.inf) -> None:
        """Assign material m to every cell whose centre lies in [x0, x1] x [y0, y1]."""
        idx = self.material_index(m)
        sel = ((self.yc[:, None] >= y0) & (self.yc[:, None] <= y1)
               & (self.xc[None, :] >= x0) & (self.xc[None, :] <= x1))
        self.mat_id[sel] = idx

    def props(self) -> CellProps:
        return CellProps(self.materials, self.mat_id)

    def cells_of(self, m: Material) -> np.ndarray:
        """Boolean (ny, nx) mask of cells made of material m."""
        return self.mat_id == self.materials.index(m)

    def locate(self, x: float, y: float) -> tuple[int, int]:
        """(j, i) of the cell containing point (x, y)."""
        i = int(np.clip(np.searchsorted(self.x_edges, x) - 1, 0, self.nx - 1))
        j = int(np.clip(np.searchsorted(self.y_edges, y) - 1, 0, self.ny - 1))
        return j, i


def stack_grid(width: float, nx: int, layers: list[Layer], depth: float) -> Grid:
    """Horizontal layers stacked bottom (y = 0) to top, uniform cells within each layer."""
    y_edges = [0.0]
    for layer in layers:
        y_edges.extend(y_edges[-1] + layer.thickness * np.arange(1, layer.cells + 1) / layer.cells)
    g = Grid(np.linspace(0.0, width, nx + 1), np.array(y_edges), depth)
    y = 0.0
    for layer in layers:
        g.paint(layer.material, y0=y, y1=y + layer.thickness)
        y += layer.thickness
    return g
