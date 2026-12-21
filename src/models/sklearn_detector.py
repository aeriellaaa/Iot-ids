"""Plug-in for Aanchal's trained scikit-learn model (Random Forest etc.).
Contract: the model was trained on a table with EXACTLY the 7 columns of configs/features.yaml (that order, raw values,
no scaling or log), labels are strings ('benign' for normal, attack names otherwise), saved with joblib.dump(model, path).
It may also be a dict {"model": model, ...}. Works in the pipeline (--detector sklearn) and in src.eval.evaluate."""
import numpy as np
from .base import Detector
from src.common.schema import feature_names

NORMAL_LABELS = {"benign", "normal", "0", "benigntraffic"}


class SklearnDetector(Detector):
    def __init__(self, path: str, normal_labels=NORMAL_LABELS):
        import joblib
        obj = joblib.load(path)
        self.model = obj["model"] if isinstance(obj, dict) else obj
        self.names = feature_names()
        self.normal = {str(s).lower() for s in normal_labels}
        n_in = getattr(self.model, "n_features_in_", len(self.names))
        if n_in != len(self.names):
            raise ValueError(f"Model expects {n_in} features but the pipeline produces {len(self.names)} "
                             f"({self.names}). Retrain on the 7-feature table from scripts/pcap_to_table.py.")
        self._use_names = hasattr(self.model, "feature_names_in_")

    def predict(self, x):
        if self._use_names:
            import pandas as pd
            row = pd.DataFrame([np.asarray(x, float)], columns=self.names)
        else:
            row = np.asarray(x, float).reshape(1, -1)
        label = str(self.model.predict(row)[0])
        conf = float(self.model.predict_proba(row).max()) if hasattr(self.model, "predict_proba") else 1.0
        return ("normal" if label.lower() in self.normal else label), conf
