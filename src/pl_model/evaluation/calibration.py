"""Post-hoc temperature scaling calibration fitted on strictly earlier validation data."""

from __future__ import annotations

from typing import Sequence

import numpy as np
from scipy.optimize import minimize_scalar

from phase3_baseline import EPSILON, OUTCOMES


def _probs_to_logits(probs: np.ndarray) -> np.ndarray:
    clipped = np.clip(probs, EPSILON, 1.0)
    return np.log(clipped)


def apply_temperature(
    probabilities: Sequence[tuple[float, float, float]] | np.ndarray,
    temperature: float,
) -> list[tuple[float, float, float]]:
    """Apply temperature scaling to H/D/A probability triplets."""
    if temperature <= 0:
        raise ValueError(f"Temperature must be positive, got {temperature}")
    probs = np.asarray(probabilities, dtype=np.float64)
    scaled_logits = _probs_to_logits(probs) / float(temperature)
    scaled_logits -= scaled_logits.max(axis=1, keepdims=True)
    exp_logits = np.exp(scaled_logits)
    normed = exp_logits / exp_logits.sum(axis=1, keepdims=True)
    return [(float(r[0]), float(r[1]), float(r[2])) for r in normed]


def fit_temperature(
    probabilities: Sequence[tuple[float, float, float]] | np.ndarray,
    results: Sequence[str],
) -> float:
    """Fit scalar temperature > 0 minimizing multiclass log loss."""
    if len(probabilities) != len(results):
        raise ValueError("Length mismatch in fit_temperature")
    if not results:
        return 1.0

    probs = np.asarray(probabilities, dtype=np.float64)
    logits = _probs_to_logits(probs)
    y_idx = np.array([OUTCOMES.index(r) for r in results], dtype=np.int64)
    row_idx = np.arange(len(results))

    def _nll(temp: float) -> float:
        scaled = logits / temp
        scaled -= scaled.max(axis=1, keepdims=True)
        log_sum_exp = np.log(np.exp(scaled).sum(axis=1))
        chosen = scaled[row_idx, y_idx]
        return float(np.mean(log_sum_exp - chosen))

    res = minimize_scalar(_nll, bounds=(0.05, 10.0), method="bounded")
    if not res.success:
        return 1.0
    return float(res.x)
