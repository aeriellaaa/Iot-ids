"""Shared model interface. Aanchal's trained models and Akshata's online detector
both follow this, so the pipeline can swap them freely."""
from abc import ABC, abstractmethod
import numpy as np

class Detector(ABC):
    @abstractmethod
    def predict(self, x: np.ndarray) -> tuple[str, float]:
        """Return (label, confidence in [0,1]). Labels: 'normal', 'anomaly', or an attack name."""

    def partial_fit(self, x: np.ndarray) -> None:
        """Optional: learn from one sample online."""
        raise NotImplementedError
