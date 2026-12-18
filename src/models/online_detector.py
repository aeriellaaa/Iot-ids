"""A4 (starter): online anomaly detector. Keeps running mean/variance per feature
(Welford) and scores each window by its largest z-score. It only learns from windows
it considers normal, so an attack does not poison the baseline.
Replace/extend with the Kitsune-style autoencoder ensemble later."""
import numpy as np
from .base import Detector

class OnlineZScoreDetector(Detector):
    def __init__(self, n_features: int, warmup: int = 100, threshold: float = 6.0):
        self.n = 0
        self.mean = np.zeros(n_features)
        self.m2 = np.zeros(n_features)
        self.warmup = warmup
        self.threshold = threshold

    def partial_fit(self, x):
        self.n += 1
        d = x - self.mean
        self.mean += d / self.n
        self.m2 += d * (x - self.mean)

    def score(self, x) -> float:
        if self.n < 2:
            return 0.0
        std = np.sqrt(self.m2 / (self.n - 1)) + 1e-6
        return float(np.max(np.abs(x - self.mean) / std))

    def predict(self, x):
        if self.n < self.warmup:           # still learning the baseline
            self.partial_fit(x)
            return "normal", 1.0
        s = self.score(x)
        if s >= self.threshold:
            return "anomaly", float(min(1.0, s / (2 * self.threshold)))
        self.partial_fit(x)                # adapt to slow changes in normal traffic
        return "normal", float(max(0.0, 1.0 - s / self.threshold))
