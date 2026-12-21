"""A5: end-to-end loop: packets -> features -> detect -> decide -> respond, with latency timing.
Run:  python -m src.pipeline.run                (synthetic traffic)
      python -m src.pipeline.run --pcap x.pcap  (replay a capture)"""
import argparse, time
import numpy as np
from src.common.schema import load_yaml, feature_names
from src.capture.replay import synthetic, read_pcap
from src.features.extractor import WindowExtractor
from src.models.online_detector import OnlineZScoreDetector
from src.models.kitnet import KitNET
from src.response.engine import ResponseEngine

def build_detector(name, cfg):
    n = len(feature_names())
    if name == "kitnet":
        return KitNET(n, threshold=cfg["threshold"], **cfg["kitnet"])
    if name == "sklearn":
        from src.models.sklearn_detector import SklearnDetector
        return SklearnDetector(cfg["sklearn"]["model_path"])
    if name == "zscore":
        return OnlineZScoreDetector(n, cfg["warmup_windows"], cfg["threshold"])
    raise ValueError(f"unknown detector {name}")

def run(source, cfg=None, verbose=True, detector=None, return_model=False):
    cfg = cfg or load_yaml("pipeline.yaml")
    feats = load_yaml("features.yaml")
    ext = WindowExtractor(feats["window_seconds"])
    det = build_detector(detector or cfg["detector"], cfg)
    eng = ResponseEngine.from_config(cfg["response"])
    lat, tp, fp, fn, tn, dropped = [], 0, 0, 0, 0, 0

    def handle(rec):
        nonlocal tp, fp, fn, tn
        t = time.perf_counter()
        label, conf = det.predict(rec.x)
        action = eng.apply(rec.src, eng.decide(label, conf), rec.window_end)
        lat.append((time.perf_counter() - t) * 1000)
        if rec.is_attack is not None:
            pred = label != "normal"
            tp += pred and rec.is_attack; fp += pred and not rec.is_attack
            fn += (not pred) and rec.is_attack; tn += (not pred) and not rec.is_attack
        if verbose and action != "none":
            print(f"[t={rec.window_end:6.1f}s] {rec.src:12s} {label:8s} conf={conf:.2f} -> {action}")

    for pkt in source:
        if eng.is_blocked(pkt.src, pkt.ts):        # blocked sources are dropped before analysis
            dropped += 1
            continue
        for rec in ext.feed(pkt):
            handle(rec)
    for rec in ext.flush_all():
        handle(rec)

    lat = np.array(lat)
    res = {"windows": len(lat), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "dropped_packets": dropped,
           "latency_ms_p50": float(np.percentile(lat, 50)), "latency_ms_p95": float(np.percentile(lat, 95))}
    if verbose:
        print("\nSummary:", res)
        mode = "DRY RUN, not executed" if cfg["response"]["dry_run"] else "EXECUTED"
        print(f"\nnftables commands ({mode}):")
        for c in eng.backend.commands:
            print("  " + c)
    return (res, det) if return_model else res

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pcap")
    ap.add_argument("--detector", default=None, help="kitnet | zscore")
    a = ap.parse_args()
    run(read_pcap(a.pcap) if a.pcap else synthetic(), detector=a.detector)
