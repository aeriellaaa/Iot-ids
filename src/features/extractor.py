"""A3: turn a packet stream into per-source feature vectors, one per time window.
Feature order MUST match configs/features.yaml."""
from dataclasses import dataclass
from collections import defaultdict
import numpy as np
from src.capture.replay import Packet

@dataclass
class WindowRecord:
    window_end: float
    src: str
    x: np.ndarray
    is_attack: bool | None

class WindowExtractor:
    def __init__(self, window: float = 1.0):
        self.window = window
        self._t0 = None
        self._buf: dict[str, list[Packet]] = defaultdict(list)

    def feed(self, pkt: Packet) -> list[WindowRecord]:
        """Add a packet; returns finished windows (empty list most of the time)."""
        out = []
        if self._t0 is None:
            self._t0 = pkt.ts
        while pkt.ts >= self._t0 + self.window:
            out.extend(self._flush(self._t0 + self.window))
            self._t0 += self.window
        self._buf[pkt.src].append(pkt)
        return out

    def flush_all(self) -> list[WindowRecord]:
        return self._flush((self._t0 or 0) + self.window)

    def _flush(self, end: float) -> list[WindowRecord]:
        recs = []
        for src, pk in self._buf.items():
            if not pk:
                continue
            sizes = np.array([p.size for p in pk], dtype=float)
            ts = np.array([p.ts for p in pk])
            iat = np.diff(ts).mean() if len(ts) > 1 else self.window
            x = np.array([
                len(pk) / self.window,
                sizes.mean(),
                sizes.std(),
                iat,
                len({p.dst for p in pk}),
                len({p.dport for p in pk}),
                sum(p.syn for p in pk) / len(pk),
            ])
            truth = None if pk[0].is_attack is None else any(p.is_attack for p in pk)
            recs.append(WindowRecord(end, src, x, truth))
        self._buf = defaultdict(list)
        return recs
