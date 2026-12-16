"""Matplotlib figures: temperature/melt maps, histories and the PCM-vs-copper map."""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from .grid import Grid
from .solver import Result


def plot_field(grid: Grid, T: np.ndarray, fl: np.ndarray | None = None, ax=None, mm: bool = True,
               title: str = "Temperature"):
    """Temperature map (turbo) with the melt front (liquid fraction 0.5) as a white line."""
    ax = ax or plt.gca()
    s = 1e3 if mm else 1.0
    T = T.reshape(grid.ny, grid.nx)
    xe, ye = grid.x_edges * s, grid.y_edges * s
    if grid.nx == 1:  # widen 1D columns so they are visible
        xe = np.array([0.0, 0.2 * (ye[-1] - ye[0])])
    mesh = ax.pcolormesh(xe, ye, T, cmap="turbo", shading="flat")
    plt.colorbar(mesh, ax=ax, label="T (°C)")
    if fl is not None and grid.nx > 1:
        fl = fl.reshape(grid.ny, grid.nx)
        if fl.min() < 0.5 < fl.max():
            ax.contour(grid.xc * s, grid.yc * s, fl, levels=[0.5], colors="white", linewidths=1.5)
    ax.set_xlabel("x (mm)" if mm else "x (m)")
    ax.set_ylabel("y (mm)" if mm else "y (m)")
    slender = grid.height > 5 * grid.width
    ax.set_aspect("auto" if grid.nx == 1 or slender else "equal")
    ax.set_title(title)
    return ax


def plot_history(res: Result, axes=None, label: str | None = None):
    """Junction peak temperature, melt fraction and per-step energy residual vs time."""
    if axes is None:
        _, axes = plt.subplots(3, 1, sharex=True, figsize=(7, 7))
    axes[0].plot(res.t, res.T_max, label=label)
    axes[0].set_ylabel("T_max (°C)")
    axes[1].plot(res.t, res.melt_fraction, label=label)
    axes[1].set_ylabel("melt fraction")
    axes[2].semilogy(res.t[1:], np.abs(res.residual[1:]) + 1e-300, label=label)
    axes[2].set_ylabel("|residual| (J)")
    axes[2].set_xlabel("t (s)")
    return axes


def plot_dT_map(periods, duties, dT, ax=None, title="ΔT_peak vs equal-volume copper (K)"):
    """Contour map over burst period (log x) and duty cycle, with the ΔT = 0 line.

    dT has shape (len(duties), len(periods)); negative means PCM wins.
    """
    ax = ax or plt.gca()
    dT = np.asarray(dT, float)
    lim = np.nanmax(np.abs(dT)) or 1.0
    cs = ax.contourf(periods, duties, dT, levels=21, cmap="RdBu_r", vmin=-lim, vmax=lim)
    plt.colorbar(cs, ax=ax, label="ΔT (K)")
    if np.nanmin(dT) < 0 < np.nanmax(dT):
        ax.contour(periods, duties, dT, levels=[0.0], colors="k", linewidths=2)
    ax.set_xscale("log")
    ax.set_xlabel("burst period (s)")
    ax.set_ylabel("duty cycle")
    ax.set_title(title)
    return ax
