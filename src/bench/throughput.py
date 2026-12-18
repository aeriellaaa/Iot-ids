"""A7: how fast and how big is the pipeline on THIS machine? Run it on the laptop, then on a real Pi.
  python -m src.bench.throughput --out results/laptop.json
  python -m src.bench.throughput --out results/pi4.json     (on the Pi)
Then:  python scripts/calibrate.py --ref results/laptop.json --device results/pi4.json"""
import argparse, json, os, platform, statistics, time, tracemalloc
import psutil
from src.capture.replay import synthetic
from src.pipeline.run import run


def machine_info():
    info = {"machine": platform.machine(), "system": platform.system(), "python": platform.python_version(),
            "cpu_count": os.cpu_count(), "ram_mb": round(psutil.virtual_memory().total / 1e6),
            "cpu": platform.processor()}
    info["profile"] = os.environ.get("IDS_PROFILE")      # set by scripts/run_constrained.py
    info["limits"] = os.environ.get("IDS_LIMITS")
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.lower().startswith(("model name", "hardware")):
                    info["cpu"] = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    try:
        with open("/proc/device-tree/model") as f:
            info["board"] = f.read().strip("\x00\n ")
    except OSError:
        pass
    return info


def measure(runs=3, detector="kitnet"):
    pkts = list(synthetic(duration=60, n_devices=10))      # pre-generated: we time only the pipeline
    pps = []
    res = model = None
    for _ in range(runs):
        t = time.perf_counter()
        res, model = run(iter(pkts), verbose=False, detector=detector, return_model=True)
        pps.append(len(pkts) / (time.perf_counter() - t))
    tracemalloc.start()
    run(iter(pkts), verbose=False, detector=detector)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {
        "detector": detector, "packets": len(pkts), "runs": runs,
        "pps_median": statistics.median(pps), "pps_all": pps,
        "latency_ms_p50": res["latency_ms_p50"], "latency_ms_p95": res["latency_ms_p95"],
        "peak_python_mb": peak / 1e6, "rss_mb": psutil.Process(os.getpid()).memory_info().rss / 1e6,
        "model_params": model.n_params() if hasattr(model, "n_params") else None,
        "model_kb_fp32": model.size_bytes(32) / 1024 if hasattr(model, "size_bytes") else None,
        "model_kb_fp16": model.size_bytes(16) / 1024 if hasattr(model, "size_bytes") else None,
        "detection": {k: res[k] for k in ("tp", "fp", "fn", "tn")},
        "machine": machine_info(),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--detector", default="kitnet")
    ap.add_argument("--out", default=None, help="save results as JSON, e.g. results/pi4.json")
    a = ap.parse_args()
    r = measure(a.runs, a.detector)
    m = r["machine"]
    print(f"Machine: {m.get('board') or m['cpu']} | {m['machine']} | {m['cpu_count']} cores | {m['ram_mb']} MB RAM | Python {m['python']}")
    print(f"Throughput (median of {a.runs}): {r['pps_median']:,.0f} packets/s")
    print(f"Window decision latency p50/p95: {r['latency_ms_p50']:.3f} / {r['latency_ms_p95']:.3f} ms")
    print(f"Memory: process RSS {r['rss_mb']:.0f} MB, Python allocations peak {r['peak_python_mb']:.1f} MB")
    if r["model_params"]:
        print(f"Model: {r['model_params']:,} params ({r['model_kb_fp32']:.2f} KB fp32, {r['model_kb_fp16']:.2f} KB fp16)")
    if a.out:
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        with open(a.out, "w") as f:
            json.dump(r, f, indent=2)
        print("Saved", a.out)
