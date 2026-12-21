"""Score the detector on a LABELED feature table (the hand-off format from Aanchal).
Table = CSV or Parquet with the 7 feature columns from configs/features.yaml plus a label column
('benign' for normal, anything else = attack type). Rows should be in time order.
How it is scored: the first N benign rows teach the detector what normal looks like (warm-up,
not scored), then every remaining row is scored in order while the detector keeps adapting.
This is ANOMALY detection (attack vs normal); per-attack-type results show which attacks it misses.
  python -m src.eval.evaluate data\\sample_labeled.csv --out results\\eval_sample.json
  python -m src.eval.evaluate data\\test_table.csv --detector sklearn --model models\\baseline.joblib
Score on a HELD-OUT table (different files than the training table), never on the data a model was trained on."""
import argparse, json, os, time
import numpy as np
from src.common.schema import feature_names, load_yaml
from src.pipeline.run import build_detector
from src.eval.metrics import binary_metrics, per_class_recall


def load_table(path):
    import pandas as pd
    return pd.read_parquet(path) if path.endswith(".parquet") else pd.read_csv(path)


def evaluate(df, label_col="label", benign="benign", detector="kitnet", cfg=None):
    cfg = cfg or load_yaml("pipeline.yaml")
    names = feature_names()
    missing = [c for c in names + [label_col] if c not in df.columns]
    if missing:
        raise ValueError(f"Table is missing columns: {missing}. Expected {names} + '{label_col}'.")
    X, y = df[names].to_numpy(float), df[label_col].astype(str).to_numpy()
    det = build_detector(detector, cfg)
    if detector == "sklearn":
        need = 0                                    # supervised model: trained already, no warm-up
    else:
        need = cfg["kitnet"]["fm_grace"] + cfg["kitnet"]["ad_grace"] if detector == "kitnet" else cfg["warmup_windows"]
    benign_idx = np.where(y == benign)[0]
    if need and len(benign_idx) < need + 20:
        raise ValueError(f"Need at least {need + 20} '{benign}' rows (found {len(benign_idx)}).")
    warm = benign_idx[:need]
    for i in warm:
        det.predict(X[i])
    keep = np.ones(len(y), bool)
    keep[warm] = False
    idx = np.where(keep)[0]
    pred, lat = [], []
    for i in idx:
        t = time.perf_counter()
        label, _ = det.predict(X[i])
        lat.append((time.perf_counter() - t) * 1000)
        pred.append(label != "normal")
    truth = y[idx] != benign
    res = binary_metrics(truth, pred)
    res.update(rows_scored=len(idx), warmup_rows=int(need), latency_ms_p50=float(np.percentile(lat, 50)),
               latency_ms_p95=float(np.percentile(lat, 95)), per_attack_class=per_class_recall(y[idx], pred, benign),
               detector=detector)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("table")
    ap.add_argument("--label-col", default="label")
    ap.add_argument("--benign-label", default="benign")
    ap.add_argument("--detector", default="kitnet", help="kitnet | zscore | sklearn")
    ap.add_argument("--model", help="path to a joblib model (for --detector sklearn)")
    ap.add_argument("--out")
    a = ap.parse_args()
    cfg = load_yaml("pipeline.yaml")
    if a.model:
        cfg["sklearn"] = {"model_path": a.model}
    r = evaluate(load_table(a.table), a.label_col, a.benign_label, a.detector, cfg)
    print(f"Scored {r['rows_scored']:,} rows (after {r['warmup_rows']} warm-up) with {r['detector']}")
    print(f"  accuracy {r['accuracy']:.4f} | precision {r['precision']:.4f} | recall {r['recall']:.4f} | "
          f"F1 {r['f1']:.4f} | false-positive rate {r['false_positive_rate']:.4f}")
    print(f"  confusion: TP={r['tp']} FP={r['fp']} FN={r['fn']} TN={r['tn']}")
    print(f"  latency p50/p95: {r['latency_ms_p50']:.3f} / {r['latency_ms_p95']:.3f} ms per row")
    print("  per attack type (detected / total):")
    for c, v in r["per_attack_class"].items():
        print(f"    {c:25s} {v['detected']:>7,} / {v['count']:<7,} recall {v['recall']:.3f}")
    if a.out:
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        json.dump(r, open(a.out, "w"), indent=2)
        print("Saved", a.out)


if __name__ == "__main__":
    main()
