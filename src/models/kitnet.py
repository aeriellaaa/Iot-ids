"""A4: Kitsune-style online detector (KitNET), numpy only.

How it works (same idea as Kitsune, Mirsky et al. NDSS 2018):
  1. Feature-map phase: watch some traffic and group correlated features together.
  2. Training phase: each group gets a tiny autoencoder that learns to reproduce
     'normal' feature values. A small output autoencoder learns the pattern of the
     group errors.
  3. Execute phase: anomaly score = reconstruction error of the output autoencoder,
     compared with what it was during normal traffic (z-score). Normal-looking
     windows keep training the model online; flagged ones do not (no poisoning).
Tiny networks + float32 keep memory and CPU low, which is the point for IoT edge boxes."""
from collections import deque
import numpy as np
from .base import Detector


def _sigmoid(a):
    return 1.0 / (1.0 + np.exp(-np.clip(a, -30, 30)))


class Autoencoder:
    """One hidden layer, tied weights, sigmoid units, trained online by SGD."""

    def __init__(self, n_visible, hidden_ratio=0.75, lr=0.1, rng=None):
        n_h = max(1, int(np.ceil(n_visible * hidden_ratio)))
        rng = rng or np.random.default_rng(0)
        a = 1.0 / n_visible
        self.W = rng.uniform(-a, a, (n_h, n_visible)).astype(np.float32)
        self.hb = np.zeros(n_h, np.float32)
        self.vb = np.zeros(n_visible, np.float32)
        self.lr = lr

    def _fwd(self, x):
        y = _sigmoid(self.W @ x + self.hb)
        return y, _sigmoid(y @ self.W + self.vb)

    def rmse(self, x):
        _, z = self._fwd(x)
        return float(np.sqrt(np.mean((z - x) ** 2)))

    def train(self, x):
        y, z = self._fwd(x)
        dz = (z - x) * z * (1 - z)
        dy = (self.W @ dz) * y * (1 - y)
        self.W -= self.lr * (np.outer(y, dz) + np.outer(dy, x))
        self.hb -= self.lr * dy
        self.vb -= self.lr * dz
        return float(np.sqrt(np.mean((z - x) ** 2)))

    def n_params(self):
        return self.W.size + self.hb.size + self.vb.size


def group_features(X, max_group):
    """Greedy grouping: put strongly correlated features in the same autoencoder."""
    n = X.shape[1]
    with np.errstate(all="ignore"):
        dist = 1 - np.abs(np.nan_to_num(np.corrcoef(X.T)))
    left, groups = list(range(n)), []
    while left:
        i = left.pop(0)
        g = [i]
        for j in sorted(left, key=lambda j: dist[i, j])[: max_group - 1]:
            g.append(j)
            left.remove(j)
        groups.append(g)
    return groups


class KitNET(Detector):
    def __init__(self, n_features, max_group=3, fm_grace=30, ad_grace=150,
                 threshold=6.0, lr=0.1, hidden_ratio=0.75, seed=0):
        self.n_features, self.max_group = n_features, max_group
        self.fm_grace, self.ad_grace = fm_grace, ad_grace
        self.threshold, self.lr, self.hidden_ratio = threshold, lr, hidden_ratio
        self.rng = np.random.default_rng(seed)
        self.phase = "fm"
        self._fm_buf = []
        self.lo = self.hi = None
        self.groups, self.aes, self.out = [], [], None
        self._ad_count = 0
        self._calib = deque(maxlen=max(20, ad_grace // 3))
        self.n = self.mu = self.m2 = 0.0

    # ---- helpers -------------------------------------------------------
    @staticmethod
    def _prep(x):
        return np.log1p(np.maximum(x, 0)).astype(np.float32)   # tame heavy-tailed features

    def _norm(self, v):
        span = np.maximum(self.hi - self.lo, 0.05)
        return ((v - self.lo) / span).astype(np.float32)

    def _pass(self, v, train):
        x = self._norm(v)
        errs = np.empty(len(self.groups), np.float32)
        for k, g in enumerate(self.groups):
            errs[k] = self.aes[k].train(x[g]) if train else self.aes[k].rmse(x[g])
        return self.out.train(errs) if train else self.out.rmse(errs)

    def _build(self):
        X = np.array(self._fm_buf)
        self.lo, self.hi = X.min(0), X.max(0)
        self.groups = group_features(X, self.max_group)
        self.aes = [Autoencoder(len(g), self.hidden_ratio, self.lr, self.rng) for g in self.groups]
        self.out = Autoencoder(len(self.groups), self.hidden_ratio, self.lr, self.rng)
        for v in self._fm_buf:                 # replay the feature-map samples as training data
            self._calib.append(self._pass(v, True))
        self._fm_buf = []
        self.phase = "ad"

    def _finish_training(self):
        c = np.array(self._calib)
        self.mu, self.n = float(c.mean()), len(c)
        self.m2 = float(c.var() * len(c))
        self.phase = "run"

    def _sd(self):
        sd = (self.m2 / max(self.n - 1, 1)) ** 0.5
        return max(sd, 0.05 * self.mu, 1e-4)

    # ---- Detector API -------------------------------------------------
    def score(self, x):
        return self._pass(self._prep(x), False)

    def predict(self, x):
        v = self._prep(x)
        if self.phase == "fm":
            self._fm_buf.append(v)
            if len(self._fm_buf) >= self.fm_grace:
                self._build()
            return "normal", 1.0
        if self.phase == "ad":
            self._calib.append(self._pass(v, True))
            self._ad_count += 1
            if self._ad_count >= self.ad_grace:
                self._finish_training()
            return "normal", 1.0
        s = self._pass(v, False)
        z = (s - self.mu) / self._sd()
        if z >= self.threshold:
            return "anomaly", float(min(1.0, z / (2 * self.threshold)))
        self._pass(v, True)                    # keep adapting on normal-looking traffic
        self.n += 1                            # running mean/var of normal scores (Welford)
        d = s - self.mu
        self.mu += d / self.n
        self.m2 += d * (s - self.mu)
        return "normal", float(min(1.0, max(0.0, 1.0 - z / self.threshold)))

    # ---- size accounting (for constrained-device checks) ----------------
    def n_params(self):
        if self.out is None:
            return 0
        return sum(a.n_params() for a in self.aes) + self.out.n_params()

    def size_bytes(self, bits=32):
        return self.n_params() * bits // 8

    def save(self, path, bits=16):
        """Export weights (float16 halves the size; use for edge deployment)."""
        dt = {32: np.float32, 16: np.float16}[bits]
        arrs = {}
        for k, a in enumerate(self.aes + [self.out]):
            arrs[f"W{k}"], arrs[f"hb{k}"], arrs[f"vb{k}"] = a.W.astype(dt), a.hb.astype(dt), a.vb.astype(dt)
        np.savez(path, groups=np.array([len(g) for g in self.groups]), lo=self.lo, hi=self.hi,
                 mu=self.mu, sd=self._sd(), **arrs)
