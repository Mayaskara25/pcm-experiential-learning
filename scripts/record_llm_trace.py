"""Record a real GPU power/temperature trace while a local LLM runs in bursts.

    python scripts/record_llm_trace.py [--schedule 60:0,30:1,30:0,...] [--out data/traces/llm_bursts.csv]

Starts a CUDA llama.cpp server on the dGPU with a small local GGUF model (no download), then follows an
ON/OFF schedule: during ON it keeps the GPU busy with back-to-back long-prompt completions (prompt
processing is compute-bound, so it heats the die more than token generation). nvidia-smi logs
timestamp, power, utilisation, temperature and SM clock every 100 ms to a CSV that
pcmsim.workloads.load_nvidia_smi reads. The schedule is written alongside as <out>.schedule.json.
Needs AC power: on battery the driver caps this GTX 1650 at 10 W.
"""
import argparse
import json
import os
import signal
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = Path.home() / "projects/webgpu-performance/third_party/llama.cpp/build/bin/llama-server"
# the CUDA build links libnccl.so.2, which is only present inside a pip venv on this machine
NCCL = Path.home() / "projects/mobileActions/research/.venv/lib/python3.11/site-packages/nvidia/nccl/lib"
MODEL = Path.home() / "projects/webgpu-performance/models/qwen2.5-0.5b-instruct-q4_k_m.gguf"
PORT = 8077
# seconds:state; idle baseline, short bursts, medium bursts, one long burst to near steady state, cool-down
DEFAULT = "60:0,10:1,20:0,10:1,20:0,10:1,40:0,30:1,30:0,30:1,30:0,60:1,60:0,240:1,240:0"
PROMPT = "Explain, step by step, how heat moves from a GPU die to the coolant in a cold plate. " * 40


def on_ac() -> bool:
    for p in Path("/sys/class/power_supply").glob("A*/online"):
        return p.read_text().strip() == "1"
    return True


def wait_server(timeout=120):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2) as r:
                if r.status == 200:
                    return
        except OSError:
            time.sleep(1)
    raise RuntimeError("llama-server did not become ready")


def busy(stop: threading.Event):
    body = json.dumps({"prompt": PROMPT, "n_predict": 64, "cache_prompt": False}).encode()
    while not stop.is_set():
        req = urllib.request.Request(f"http://127.0.0.1:{PORT}/completion", body,
                                     {"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req, timeout=60).read()
        except OSError:
            time.sleep(0.2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schedule", default=DEFAULT)
    ap.add_argument("--out", default=str(ROOT / "data/traces/llm_bursts.csv"))
    ap.add_argument("--workers", type=int, default=2, help="parallel request streams during ON")
    ap.add_argument("--allow-battery", action="store_true")
    a = ap.parse_args()
    if not on_ac() and not a.allow_battery:
        raise SystemExit("on battery: the GPU is capped at 10 W; plug in or pass --allow-battery")
    sched = [(float(d), int(s)) for d, s in (x.split(":") for x in a.schedule.split(","))]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    srv = subprocess.Popen([str(SERVER), "-m", str(MODEL), "-ngl", "99", "-c", "4096", "-b", "2048", "-ub", "512",
                            "--parallel", str(a.workers), "--port", str(PORT), "--host", "127.0.0.1"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           env={**os.environ, "LD_LIBRARY_PATH": f"{SERVER.parent}:{NCCL}"})
    log = None
    try:
        wait_server()
        time.sleep(20)  # let the load transient settle before logging
        log = subprocess.Popen(["nvidia-smi", "--query-gpu=timestamp,power.draw,utilization.gpu,temperature.gpu,clocks.sm",
                                "--format=csv,nounits", "-lms", "100"], stdout=open(out, "w"))
        events, t0 = [], time.time()
        for dur, state in sched:
            events.append(dict(t=time.time() - t0, state=state))
            print(f"{time.time() - t0:7.1f} s  {'ON ' if state else 'off'} for {dur:g} s", flush=True)
            if state:
                stop = threading.Event()
                th = [threading.Thread(target=busy, args=(stop,)) for _ in range(a.workers)]
                for t in th:
                    t.start()
                time.sleep(dur)
                stop.set()
                for t in th:
                    t.join()
            else:
                time.sleep(dur)
        events.append(dict(t=time.time() - t0, state=-1))
        Path(str(out) + ".schedule.json").write_text(json.dumps(dict(schedule=a.schedule, events=events,
                                                                      model=MODEL.name, workers=a.workers)))
    finally:
        if log:
            log.send_signal(signal.SIGINT)
            log.wait()
        srv.terminate()
        srv.wait()
    print("wrote", out)


if __name__ == "__main__":
    main()
