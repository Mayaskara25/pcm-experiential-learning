"""Parameter sweeps for the PCM-vs-copper map, run in parallel across CPU cores.

Usage:
    python -m pcmsim.sweep configs/n1_map_example.yaml

The YAML has `stack` (GPUStack fields), `buffer`, `workload` and `sweep`
sections; every key under `sweep` is a list, and the full product is run.
Results go to a CSV (one row per point) under results/.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import yaml

from .cases import Buffer, GPUStack
from .materials import composite, load_library
from .study import compare_with_copper
from .workloads import SquareWave

ROOT = Path(__file__).resolve().parents[2]


def make_buffer(spec: dict) -> Buffer:
    """Buffer from a dict: material, optional filler/phi/k_model/knockdown, T_m, kind, thickness, metal_fraction."""
    lib = load_library()
    m = lib[spec["material"]]
    if spec.get("T_m") is not None:
        m = m.with_melting_point(float(spec["T_m"]))
    if spec.get("filler") and float(spec.get("phi", 0)) > 0:
        m = composite(m, lib[spec["filler"]], float(spec["phi"]), spec.get("k_model", "maxwell_eucken"),
                      float(spec.get("knockdown", 1.0)))
    return Buffer(spec.get("kind", "finned"), float(spec["thickness"]), m,
                  metal_fraction=float(spec.get("metal_fraction", 0.0)))


def _point(args):
    stack_kw, buffer_spec, wave_kw, run_kw = args
    stack = GPUStack(**stack_kw)
    buf = make_buffer(buffer_spec)
    wave = SquareWave(**wave_kw)
    out = compare_with_copper(stack, buf, wave, **run_kw)
    row = {**{f"stack.{k}": v for k, v in stack_kw.items()},
           **{f"buffer.{k}": v for k, v in buffer_spec.items()},
           **{f"wave.{k}": v for k, v in wave_kw.items()}}
    for name in ("buffer", "cu_volume", "cu_mass", "none"):
        for key in ("peak", "trough", "cycles", "converged", "melt_max", "melt_min", "swing"):
            row[f"{name}.{key}"] = out[name][key]
    for key in ("dT_cu_volume", "dT_cu_mass", "dT_none"):
        row[key] = out[key]
    return row


def expand(cfg: dict) -> list[tuple]:
    """Cartesian product of the `sweep` lists; keys are section.field (e.g. wave.period)."""
    axes = cfg.get("sweep", {})
    names = list(axes)
    points = []
    for combo in itertools.product(*(axes[n] for n in names)):
        sections = {"stack": dict(cfg.get("stack", {})), "buffer": dict(cfg["buffer"]),
                    "wave": dict(cfg["workload"]), "run": dict(cfg.get("run", {}))}
        for name, value in zip(names, combo):
            sec, key = name.split(".", 1)
            sections[sec][key] = value
        points.append((sections["stack"], sections["buffer"], sections["wave"], sections["run"]))
    return points


def run_sweep(cfg: dict, out_path: Path, workers: int | None = None) -> list[dict]:
    points = expand(cfg)
    workers = workers or max(1, (os.cpu_count() or 2) - 1)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=workers) as pool, open(out_path, "w", newline="") as f:
        writer = None
        for i, row in enumerate(pool.map(_point, points), 1):
            if writer is None:
                writer = csv.DictWriter(f, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            f.flush()
            rows.append(row)
            print(f"[{i}/{len(points)}] {time.time() - t0:.0f}s", flush=True)
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("config")
    p.add_argument("-o", "--out", help="CSV path (default results/<config name>.csv)")
    p.add_argument("-j", "--workers", type=int)
    a = p.parse_args(argv)
    cfg = yaml.safe_load(open(a.config))
    out = Path(a.out) if a.out else ROOT / "results" / (Path(a.config).stem + ".csv")
    run_sweep(cfg, out, a.workers)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
