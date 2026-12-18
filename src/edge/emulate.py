"""A8: software emulation of constrained devices.
  1. Runs the real pipeline, measures host speed + peak memory.
  2. Scales to the chosen device profile and says whether it would keep up and fit.
  3. For MCU-class profiles (ESP32) checks whether the model could fit in SRAM.
For REAL enforced limits, run the same command inside Docker (see --print-docker).
Usage: python -m src.edge.emulate --profile rpi_zero2w --target-pps 500"""
import argparse, os, time, tracemalloc
import psutil
import numpy as np
from src.capture.replay import synthetic
from src.pipeline.run import run
from src.edge.profiles import PROFILES, docker_cmd

def esp32_check(model_params, p, devices=20):
    usable = p["usable_kb"] * 1024
    print(f"\nMCU feasibility ({p['desc']}), usable RAM budget {p['usable_kb']} KB:")
    print(f"  model parameters: {model_params:,}")
    ok_any = False
    for bits, name in [(32, "float32"), (16, "float16"), (8, "int8")]:
        b = model_params * bits // 8
        fits = b <= usable * 0.5          # keep half of RAM for stack, packet buffers, network stack
        ok_any |= fits
        print(f"  weights as {name:8s}: {b/1024:6.1f} KB  -> {'fits' if fits else 'too big'} (<=50% of usable RAM)")
    per_src = 48                          # streaming extractor: counters/sums per source, no packet lists
    print(f"  per-source extractor state ~{per_src} B (streaming counters) -> {usable//4//per_src} sources in 25% of RAM")
    print("  note: needs a C/MicroPython re-implementation; this is a size check, not a run.")
    return ok_any

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="rpi4", choices=PROFILES)
    ap.add_argument("--target-pps", type=float, default=1000, help="packets/s the device must sustain")
    ap.add_argument("--detector", default="kitnet")
    ap.add_argument("--print-docker", action="store_true")
    ap.add_argument("--no-limits", action="store_true", help="(used inside Docker, where limits are real)")
    a = ap.parse_args()
    p = PROFILES[a.profile]
    print(f"Profile: {a.profile} - {p['desc']}")
    if a.print_docker:
        print("Docker command:", docker_cmd(a.profile) or "n/a for this profile")
        return

    pkts = list(synthetic(duration=60, n_devices=10))
    tracemalloc.start()
    t = time.perf_counter()
    r = run(iter(pkts), verbose=False, detector=a.detector, return_model=True)
    dt = time.perf_counter() - t
    _, peak = tracemalloc.get_traced_memory()
    res, model = r
    host_pps = len(pkts) / dt
    print(f"\nHost measurement: {len(pkts):,} packets in {dt:.2f}s = {host_pps:,.0f} pkt/s")
    print(f"Window decision latency p50/p95: {res['latency_ms_p50']:.3f} / {res['latency_ms_p95']:.3f} ms")
    rss = psutil.Process(os.getpid()).memory_info().rss / 1e6
    print(f"Peak Python allocations: {peak/1e6:.1f} MB | whole process RSS: {rss:.0f} MB | model: {model.n_params():,} params "
          f"({model.size_bytes(32)/1024:.1f} KB float32, {model.size_bytes(16)/1024:.1f} KB float16)")
    print(f"Detection on synthetic data: tp={res['tp']} fp={res['fp']} fn={res['fn']}")

    if p["cpu_factor"]:
        est_pps = host_pps * p["cpu_factor"]
        est_p95 = res["latency_ms_p95"] / p["cpu_factor"]
        ram_ok = p["ram_mb"] is None or rss < p["ram_mb"] * 0.5
        print(f"\nEstimated on {a.profile} (cpu_factor={p['cpu_factor']}, rough): "
              f"{est_pps:,.0f} pkt/s, p95 window latency ~{est_p95:.2f} ms")
        print(f"  keeps up with {a.target_pps:,.0f} pkt/s: {'YES' if est_pps >= a.target_pps else 'NO'}")
        print(f"  fits RAM ({p['ram_mb']} MB, process RSS <=50%): {'YES' if ram_ok else 'NO'}")
    else:
        esp32_check(model.n_params(), p)

if __name__ == "__main__":
    main()
