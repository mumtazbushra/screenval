"""Core statistics for comparing a screening method with a reference method.

Everything here uses only the Python standard library so the package can be
installed in a laboratory without a scientific Python stack.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Sequence


# --------------------------------------------------------------------------- binomial
def _binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k) for X ~ Binomial(n, p)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    total = 0.0
    for i in range(k + 1):
        total += math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i))
    return min(1.0, total)


def _solve(f, lo: float, hi: float, tol: float = 1e-10) -> float:
    """Root of a monotone function on [lo, hi] by bisection."""
    flo = f(lo)
    for _ in range(200):
        mid = (lo + hi) / 2.0
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
        if hi - lo < tol:
            break
    return (lo + hi) / 2.0


def clopper_pearson(k: int, n: int, confidence: float = 0.95) -> tuple[float, float]:
    """Exact two-sided Clopper-Pearson interval for a proportion k/n."""
    _check_counts(k, n)
    if n == 0:
        return (0.0, 1.0)
    alpha = 1.0 - confidence
    lower = 0.0 if k == 0 else _solve(lambda p: (1.0 - _binom_cdf(k - 1, n, p)) - alpha / 2.0, 0.0, 1.0)
    upper = 1.0 if k == n else _solve(lambda p: _binom_cdf(k, n, p) - alpha / 2.0, 0.0, 1.0)
    return (lower, upper)


def upper_bound(k: int, n: int, confidence: float = 0.95) -> float:
    """Exact one-sided upper confidence bound for a proportion k/n."""
    _check_counts(k, n)
    if n == 0 or k == n:
        return 1.0
    alpha = 1.0 - confidence
    return _solve(lambda p: _binom_cdf(k, n, p) - alpha, 0.0, 1.0)


def wilson(k: int, n: int, confidence: float = 0.95) -> tuple[float, float]:
    """Wilson score interval for a proportion k/n."""
    _check_counts(k, n)
    if n == 0:
        return (0.0, 1.0)
    z = _z(confidence)
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def _z(confidence: float) -> float:
    """Two-sided normal quantile, by bisection on the error function."""
    target = 0.5 + confidence / 2.0
    return _solve(lambda x: 0.5 * (1.0 + math.erf(x / math.sqrt(2.0))) - target, 0.0, 10.0)


def _check_counts(k: int, n: int) -> None:
    if n < 0 or k < 0 or k > n:
        raise ValueError(f"invalid counts: k={k}, n={n}")


def min_positives_for_zero_misses(max_fnr: float, confidence: float = 0.95) -> int:
    """Smallest number of truly exceeding samples that must all be caught
    (zero false negatives) to show, at the given one-sided confidence, that the
    false-negative rate does not exceed ``max_fnr``.

    With n samples and zero misses the upper bound is 1 - (1 - confidence)**(1/n).
    """
    if not 0.0 < max_fnr < 1.0:
        raise ValueError("max_fnr must be between 0 and 1")
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence must be between 0 and 1")
    return math.ceil(math.log(1.0 - confidence) / math.log(1.0 - max_fnr))


def min_positives(max_fnr: float, confidence: float = 0.95, misses: int = 0) -> int:
    """Smallest number of truly exceeding samples n such that, if no more than
    ``misses`` of them are missed by the screen, the one-sided upper confidence
    bound of the false-negative rate does not exceed ``max_fnr``.

    With ``misses`` = 0 this equals :func:`min_positives_for_zero_misses`.
    """
    if misses < 0:
        raise ValueError("misses must not be negative")
    if misses == 0:
        return min_positives_for_zero_misses(max_fnr, confidence)
    if not 0.0 < max_fnr < 1.0:
        raise ValueError("max_fnr must be between 0 and 1")
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence must be between 0 and 1")
    # the bound falls as n grows: double to bracket, then bisect
    lo, hi = misses, max(2 * misses, 2)
    while upper_bound(misses, hi, confidence) > max_fnr:
        lo, hi = hi, hi * 2
        if hi > 10_000_000:
            raise ValueError("the target cannot be reached with a practical number of samples")
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if upper_bound(misses, mid, confidence) > max_fnr:
            lo = mid
        else:
            hi = mid
    return hi


# --------------------------------------------------------------------------- 2 x 2 table
@dataclass(frozen=True)
class Confusion:
    """Counts for 'screening flags the sample' against 'reference exceeds the action level'."""

    tp: int  # exceeds, flagged
    fn: int  # exceeds, not flagged  (the dangerous error)
    fp: int  # does not exceed, flagged
    tn: int  # does not exceed, not flagged

    @property
    def positives(self) -> int:
        return self.tp + self.fn

    @property
    def negatives(self) -> int:
        return self.fp + self.tn

    @property
    def sensitivity(self) -> float:
        return self.tp / self.positives if self.positives else float("nan")

    @property
    def specificity(self) -> float:
        return self.tn / self.negatives if self.negatives else float("nan")

    @property
    def false_negative_rate(self) -> float:
        return self.fn / self.positives if self.positives else float("nan")

    @property
    def false_positive_rate(self) -> float:
        return self.fp / self.negatives if self.negatives else float("nan")


def confusion(screening: Sequence[float], reference: Sequence[float], action_level: float, cutoff: float) -> Confusion:
    """2 x 2 table. A sample *exceeds* when reference >= action_level and is
    *flagged* when screening >= cutoff."""
    if len(screening) != len(reference):
        raise ValueError("screening and reference must have the same length")
    tp = fn = fp = tn = 0
    for s, r in zip(screening, reference):
        exceeds = r >= action_level
        flagged = s >= cutoff
        if exceeds and flagged:
            tp += 1
        elif exceeds:
            fn += 1
        elif flagged:
            fp += 1
        else:
            tn += 1
    return Confusion(tp, fn, fp, tn)


# --------------------------------------------------------------------------- agreement
@dataclass(frozen=True)
class Agreement:
    n: int
    mean_bias: float          # mean of (screening - reference)
    sd_difference: float
    loa_lower: float          # Bland-Altman 95 % limits of agreement
    loa_upper: float
    mean_recovery_pct: float  # mean of 100 * screening / reference, reference > 0
    slope: float              # ordinary least squares, screening on reference
    intercept: float
    r: float                  # Pearson correlation


def agreement(screening: Sequence[float], reference: Sequence[float]) -> Agreement:
    """Summary of how closely screening results follow reference results."""
    n = len(screening)
    if n != len(reference):
        raise ValueError("screening and reference must have the same length")
    if n < 3:
        raise ValueError("at least three paired results are needed")
    diffs = [s - r for s, r in zip(screening, reference)]
    mean_bias = _mean(diffs)
    sd = _sd(diffs)
    recov = [100.0 * s / r for s, r in zip(screening, reference) if r > 0]
    mx, my = _mean(reference), _mean(screening)
    sxx = sum((x - mx) ** 2 for x in reference)
    syy = sum((y - my) ** 2 for y in screening)
    sxy = sum((x - mx) * (y - my) for x, y in zip(reference, screening))
    slope = sxy / sxx if sxx else float("nan")
    intercept = my - slope * mx if sxx else float("nan")
    r = sxy / math.sqrt(sxx * syy) if sxx and syy else float("nan")
    return Agreement(
        n=n,
        mean_bias=mean_bias,
        sd_difference=sd,
        loa_lower=mean_bias - 1.96 * sd,
        loa_upper=mean_bias + 1.96 * sd,
        mean_recovery_pct=_mean(recov) if recov else float("nan"),
        slope=slope,
        intercept=intercept,
        r=r,
    )


def _mean(xs: Iterable[float]) -> float:
    xs = list(xs)
    return sum(xs) / len(xs)


def _sd(xs: Sequence[float]) -> float:
    m = _mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
