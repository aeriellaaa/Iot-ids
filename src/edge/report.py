"""Measure once on this machine, then write a results table for every device profile.
python -m src.edge.report [--target-pps 500]   ->  docs/emulator_results.md"""
import argparse, datetime
from src.bench.throughput import measure
from src.edge.profiles import PROFILES


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target-pps", type=float, default=500)
    ap.add_argument("--out", default="docs/emulator_results.md")
    a = ap.parse_args()
    r = measure()
    m = r["machine"]
    L = [f"# Emulator results", "",
         f"Measured on: {m.get('board') or m['cpu']} ({m['machine']}, {m['cpu_count']} cores, {m['ram_mb']} MB RAM, Python {m['python']}), {datetime.date.today()}.", "",
         f"Host measurement: {r['pps_median']:,.0f} packets/s, window latency p50/p95 {r['latency_ms_p50']:.3f}/{r['latency_ms_p95']:.3f} ms, "
         f"process RSS {r['rss_mb']:.0f} MB, model {r['model_params']:,} params ({r['model_kb_fp16']:.2f} KB as float16).", "",
         f"Device rows are ESTIMATES: host numbers scaled by each profile's `cpu_factor` (a rough guess until calibrated on real hardware). "
         f"Target load: {a.target_pps:,.0f} packets/s.", "",
         "| Profile | Est. packets/s | Est. p95 latency (ms) | RAM (MB) | Fits RAM (RSS <= 50%) | Keeps up |",
         "|---|---|---|---|---|---|"]
    for name, p in PROFILES.items():
        if not p["cpu_factor"]:
            continue
        pps = r["pps_median"] * p["cpu_factor"]
        lat = r["latency_ms_p95"] / p["cpu_factor"]
        ram = p["ram_mb"]
        fits = "n/a" if ram is None else ("yes" if r["rss_mb"] < ram * 0.5 else "no")
        L.append(f"| {name} | {pps:,.0f} | {lat:.2f} | {ram or 'host'} | {fits} | {'yes' if pps >= a.target_pps else 'no'} |")
    e = PROFILES["esp32"]
    usable = e["usable_kb"] * 1024
    L += ["", f"## ESP32-class feasibility (size check only, not a run)", "",
          f"Usable RAM budget {e['usable_kb']} KB; weights must stay under 50% of it. Needs a C/MicroPython port.", "",
          "| Weights format | Size (KB) | Fits |", "|---|---|---|"]
    for bits, nm in ((32, "float32"), (16, "float16"), (8, "int8")):
        kb = r["model_params"] * bits / 8 / 1024
        L.append(f"| {nm} | {kb:.2f} | {'yes' if kb * 1024 <= usable * 0.5 else 'no'} |")
    open(a.out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    print("\nSaved", a.out)


if __name__ == "__main__":
    main()
