import numpy as np


def binary_metrics(truth, pred):
    truth, pred = np.asarray(truth, bool), np.asarray(pred, bool)
    tp = int((truth & pred).sum()); fp = int((~truth & pred).sum())
    fn = int((truth & ~pred).sum()); tn = int((~truth & ~pred).sum())
    div = lambda a, b: a / b if b else 0.0
    prec, rec = div(tp, tp + fp), div(tp, tp + fn)
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "accuracy": div(tp + tn, len(truth)), "precision": prec, "recall": rec,
            "f1": div(2 * prec * rec, prec + rec), "false_positive_rate": div(fp, fp + tn)}


def per_class_recall(labels, pred, benign):
    """For each attack type: how many of its windows were flagged."""
    labels, pred = np.asarray(labels), np.asarray(pred, bool)
    out = {}
    for c in sorted(set(labels) - {benign}):
        m = labels == c
        out[c] = {"count": int(m.sum()), "detected": int(pred[m].sum()), "recall": float(pred[m].mean())}
    return out
