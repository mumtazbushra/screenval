"""Decision cut-offs that place a screening result in one of three classes.

    result <  lower cut-off            -> "below action level"
    lower <= result < upper cut-off    -> "near action level"   (send for confirmation)
    result >= upper cut-off            -> "likely exceedance"   (send for confirmation)

The lower cut-off controls the dangerous error: a sample that truly exceeds the
action level but is released as "below". The upper cut-off only controls how
many acceptable samples are labelled "likely exceedance".
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .stats import Confusion, clopper_pearson, confusion, upper_bound

BELOW = "below action level"
NEAR = "near action level"
LIKELY = "likely exceedance"


@dataclass(frozen=True)
class Cutoffs:
    action_level: float
    lower: float
    upper: float
    max_fnr: float
    max_fpr: float
    criterion: str            # "point" or "upper-bound"
    confidence: float
    met_fnr_target: bool      # False when no cut-off could meet the target on these data
    lower_table: Confusion    # flagged = screening >= lower
    upper_table: Confusion    # flagged = screening >= upper

    def classify(self, screening_value: float) -> str:
        return classify(screening_value, self.lower, self.upper)


def classify(screening_value: float, lower: float, upper: float) -> str:
    if lower > upper:
        raise ValueError("lower cut-off cannot be above the upper cut-off")
    if screening_value < lower:
        return BELOW
    if screening_value < upper:
        return NEAR
    return LIKELY


def derive_cutoffs(
    screening: Sequence[float],
    reference: Sequence[float],
    action_level: float,
    max_fnr: float = 0.05,
    max_fpr: float = 0.05,
    criterion: str = "point",
    confidence: float = 0.95,
) -> Cutoffs:
    """Choose the two cut-offs from paired results.

    lower: the highest screening value c such that the false-negative rate of the
           rule "release when screening < c" stays within ``max_fnr``.
           criterion="point" uses the observed rate; criterion="upper-bound" uses
           the exact one-sided upper confidence bound, which is the stricter test.
    upper: the lowest screening value c such that no more than ``max_fpr`` of the
           samples that do NOT exceed the action level have screening >= c.
    """
    if criterion not in ("point", "upper-bound"):
        raise ValueError("criterion must be 'point' or 'upper-bound'")
    if len(screening) != len(reference) or not screening:
        raise ValueError("screening and reference must be non-empty and of equal length")
    if not any(r >= action_level for r in reference):
        raise ValueError("no sample exceeds the action level by the reference method; a lower cut-off cannot be derived")
    if not any(r < action_level for r in reference):
        raise ValueError("every sample exceeds the action level by the reference method; an upper cut-off cannot be derived")

    candidates = sorted(set(screening))
    above_all = candidates[-1] + abs(candidates[-1]) * 1e-9 + 1e-9

    def fnr_ok(table: Confusion) -> bool:
        if criterion == "point":
            return table.false_negative_rate <= max_fnr
        return upper_bound(table.fn, table.positives, confidence) <= max_fnr

    # A cut-off at the smallest screening value releases nothing, so it has no false negatives.
    lower = candidates[0]
    met = fnr_ok(confusion(screening, reference, action_level, lower))
    for c in candidates:
        if fnr_ok(confusion(screening, reference, action_level, c)):
            lower = c
        else:
            break

    upper = above_all
    for c in candidates + [above_all]:
        if confusion(screening, reference, action_level, c).false_positive_rate <= max_fpr:
            upper = c
            break
    if upper < lower:
        upper = lower

    return Cutoffs(
        action_level=action_level,
        lower=lower,
        upper=upper,
        max_fnr=max_fnr,
        max_fpr=max_fpr,
        criterion=criterion,
        confidence=confidence,
        met_fnr_target=met,
        lower_table=confusion(screening, reference, action_level, lower),
        upper_table=confusion(screening, reference, action_level, upper),
    )


def class_counts(screening: Sequence[float], reference: Sequence[float], cutoffs: Cutoffs) -> dict:
    """How many samples fall in each class, split by whether they truly exceed."""
    out = {name: {"exceeds": 0, "does_not_exceed": 0} for name in (BELOW, NEAR, LIKELY)}
    for s, r in zip(screening, reference):
        key = "exceeds" if r >= cutoffs.action_level else "does_not_exceed"
        out[cutoffs.classify(s)][key] += 1
    return out


def fnr_interval(cutoffs: Cutoffs) -> tuple[float, float]:
    t = cutoffs.lower_table
    return clopper_pearson(t.fn, t.positives, cutoffs.confidence)
