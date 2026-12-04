"""Small-sample statistics for the benchmark (docs/research/BENCHMARK_STRATEGY.md §4).

* Rates get Wilson intervals: the normal (Wald) interval undercovers at these sizes
  (Brown, Cai & DasGupta 2001; Bowyer et al. 2025).
* Questions of one document are correlated, so comparisons are made on per-document values:
  a t interval with G-1 degrees of freedom and a cluster bootstrap over documents
  (Miller 2024; Cameron & Miller 2015).
* Agreement with human labels is reported as percent agreement, Cohen's kappa, Gwet's AC1 and,
  for defect detection, TPR and TNR: kappa alone collapses when defects are rare.
* A judged rate can be corrected for the judge's errors (Rogan & Gladen 1978).
"""

import math
from collections import Counter
from collections.abc import Hashable, Sequence

import numpy as np

Z95 = 1.959963984540054
_Z_POWER80 = 0.8416212335729143
# Two-sided 95 % critical values of Student's t for 1 to 30 degrees of freedom.
_T95 = (
    12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
    2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086,
    2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042,
)  # fmt: skip


def wilson(successes: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval of a proportion; ``(0, 1)`` when ``n`` is 0."""
    if n == 0:
        return 0.0, 1.0
    p = successes / n
    denominator = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denominator
    half = z / denominator * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, centre - half), min(1.0, centre + half)


def t_critical(df: int) -> float:
    """Two-sided 95 % critical value of Student's t; the normal value beyond 30 df."""
    if df < 1:
        return math.inf
    return _T95[df - 1] if df <= len(_T95) else Z95


def mean_ci(values: Sequence[float]) -> tuple[float, float, float]:
    """Mean and 95 % t interval over independent units (here, documents)."""
    n = len(values)
    if n == 0:
        return math.nan, math.nan, math.nan
    mean = float(np.mean(values))
    if n == 1:
        return mean, -math.inf, math.inf
    half = t_critical(n - 1) * float(np.std(values, ddof=1)) / math.sqrt(n)
    return mean, mean - half, mean + half


def bootstrap_ci(
    values: Sequence[float], *, resamples: int = 10_000, seed: int = 0
) -> tuple[float, float]:
    """Percentile 95 % interval of the mean, resampling the units (documents) with replacement."""
    if not values:
        return math.nan, math.nan
    data = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = data[rng.integers(0, len(data), size=(resamples, len(data)))].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return float(low), float(high)


def mde(p: float, n: int, *, design_effect: float = 1.0, correlation: float = 0.0) -> float:
    """Smallest change of a rate ``p`` detectable between two runs of ``n`` items each
    (two-sided 5 %, power 80 %), inflated by clustering and reduced by pairing."""
    if n == 0:
        return math.inf
    variance = 2 * p * (1 - p) * (1 - correlation) * design_effect / n
    return (Z95 + _Z_POWER80) * math.sqrt(variance)


def percent_agreement(a: Sequence[Hashable], b: Sequence[Hashable]) -> float:
    _same_length(a, b)
    return sum(x == y for x, y in zip(a, b, strict=True)) / len(a) if a else math.nan


def cohen_kappa(a: Sequence[Hashable], b: Sequence[Hashable]) -> float:
    """Cohen's kappa for two raters; NaN when chance agreement is total."""
    _same_length(a, b)
    if not a:
        return math.nan
    n = len(a)
    observed = percent_agreement(a, b)
    count_a, count_b = Counter(a), Counter(b)
    expected = sum(count_a[k] * count_b[k] for k in set(count_a) | set(count_b)) / (n * n)
    return math.nan if expected == 1 else (observed - expected) / (1 - expected)


def gwet_ac1(a: Sequence[Hashable], b: Sequence[Hashable]) -> float:
    """Gwet's AC1 for two raters: chance agreement from the mean category shares."""
    _same_length(a, b)
    if not a:
        return math.nan
    categories = set(a) | set(b)
    q = len(categories)
    if q < 2:
        return 1.0
    n = len(a)
    shares = {k: (a.count(k) + b.count(k)) / (2 * n) for k in categories}
    expected = sum(pi * (1 - pi) for pi in shares.values()) / (q - 1)
    observed = percent_agreement(a, b)
    return (observed - expected) / (1 - expected)


def detection_rates(truth: Sequence[bool], flagged: Sequence[bool]) -> tuple[float, float]:
    """``(TPR, TNR)``: share of true defects flagged, share of sound items passed."""
    _same_length(truth, flagged)
    positives = [f for t, f in zip(truth, flagged, strict=True) if t]
    negatives = [f for t, f in zip(truth, flagged, strict=True) if not t]
    tpr = sum(positives) / len(positives) if positives else math.nan
    tnr = sum(not f for f in negatives) / len(negatives) if negatives else math.nan
    return tpr, tnr


def rogan_gladen(observed: float, tpr: float, tnr: float) -> float:
    """True prevalence from an imperfect detector's rate, clipped to [0, 1]."""
    denominator = tpr + tnr - 1
    if denominator <= 0:
        return math.nan
    return min(1.0, max(0.0, (observed + tnr - 1) / denominator))


def _same_length(a: Sequence[object], b: Sequence[object]) -> None:
    if len(a) != len(b):
        raise ValueError("both sequences need the same length")
