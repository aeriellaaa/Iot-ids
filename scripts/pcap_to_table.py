"""Turn a PCAP into rows of the labeled feature table (7 features + label), one row per source IP per 1-second window.
Every window from one PCAP gets the same label, so run it once per PCAP:
  python scripts/pcap_to_table.py --pcap data\\benign.pcap  --label benign         --out data\\table.csv
  python scripts/pcap_to_table.py --pcap data\\syn.pcap     --label DDoS-SYN_Flood --out data\\table.csv --append
Put the benign PCAP FIRST: the detector learns normal from the first ~200 benign rows.
Then score:  python -m src.eval.evaluate data\\table.csv"""
import argparse, csv, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.capture.replay import read_pcap
from src.common.schema import feature_names, load_yaml
from src.features.extractor import WindowExtractor

ap = argparse.ArgumentParser()
ap.add_argument("--pcap", required=True)
ap.add_argument("--label", required=True, help="'benign' for normal traffic, else the attack name")
ap.add_argument("--out", required=True)
ap.add_argument("--append", action="store_true", help="add rows to an existing table")
ap.add_argument("--max-packets", type=int, default=0, help="stop after N packets (0 = all)")
a = ap.parse_args()

names = feature_names()
ext = WindowExtractor(load_yaml("features.yaml")["window_seconds"])
out = Path(a.out)
out.parent.mkdir(parents=True, exist_ok=True)
new_file = not (a.append and out.exists())
rows = pk = 0
with open(out, "a" if a.append else "w", newline="") as f:
    w = csv.writer(f)
    if new_file:
        w.writerow(names + ["label", "src", "window_end"])

    def emit(recs):
        global rows
        for r in recs:
            w.writerow([f"{v:.6g}" for v in r.x] + [a.label, r.src, f"{r.window_end:.3f}"])
            rows += 1

    for p in read_pcap(a.pcap):
        emit(ext.feed(p))
        pk += 1
        if pk % 1_000_000 == 0:
            print(f"  {pk:,} packets, {rows:,} rows...")
        if a.max_packets and pk >= a.max_packets:
            break
    emit(ext.flush_all())
print(f"{a.pcap}: {pk:,} packets -> {rows:,} rows labeled '{a.label}' in {out}")
