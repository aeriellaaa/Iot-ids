"""Turn a REAL Pi benchmark into the cpu_factor used by the emulator.
python scripts/calibrate.py --ref results/laptop.json --device results/pi4.json"""
import argparse, json

ap = argparse.ArgumentParser()
ap.add_argument("--ref", required=True, help="benchmark JSON from the dev machine")
ap.add_argument("--device", required=True, help="benchmark JSON from the real device")
a = ap.parse_args()
r, d = json.load(open(a.ref)), json.load(open(a.device))
f = d["pps_median"] / r["pps_median"]
name = d["machine"].get("board") or d["machine"]["cpu"]
print(f"Reference: {r['pps_median']:,.0f} pkt/s | Device ({name}): {d['pps_median']:,.0f} pkt/s")
print(f"Measured cpu_factor = {f:.3f}")
print(f"Latency p95: {r['latency_ms_p95']:.3f} ms -> {d['latency_ms_p95']:.3f} ms ({d['latency_ms_p95']/r['latency_ms_p95']:.1f}x slower)")
print("\nPut this in src/edge/profiles.py for the matching profile:  cpu_factor=%.3f" % f)
