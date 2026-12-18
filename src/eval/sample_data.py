"""Make a labeled feature table from synthetic traffic, in the same format Aanchal's real data must use."""
import pandas as pd
from src.capture.replay import synthetic
from src.common.schema import feature_names, load_yaml
from src.features.extractor import WindowExtractor


def synthetic_windows_df(seed=0):
    ext = WindowExtractor(load_yaml("features.yaml")["window_seconds"])
    rows = []

    def add(rec):
        d = dict(zip(feature_names(), rec.x))
        d["label"] = "syn_flood" if rec.is_attack else "benign"
        rows.append(d)

    for p in synthetic(seed=seed):
        for rec in ext.feed(p):
            add(rec)
    for rec in ext.flush_all():
        add(rec)
    return pd.DataFrame(rows)
