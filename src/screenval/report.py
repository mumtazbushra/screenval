"""Builds the validation summary as a dictionary and as Markdown."""
from __future__ import annotations

from collections import defaultdict

from .io import Pair
from .stats import agreement, clopper_pearson, min_positives_for_zero_misses, upper_bound, wilson
from .thresholds import BELOW, LIKELY, NEAR, class_counts, derive_cutoffs


def summarise(pairs: list[Pair], action_level: float, max_fnr: float = 0.05, max_fpr: float = 0.05,
              criterion: str = "point", confidence: float = 0.95, title: str = "") -> dict:
    s = [p.screening for p in pairs]
    r = [p.reference for p in pairs]
    cut = derive_cutoffs(s, r, action_level, max_fnr, max_fpr, criterion, confidence)
    low, up = cut.lower_table, cut.upper_table
    agr = agreement(s, r)
    needed = min_positives_for_zero_misses(max_fnr, confidence)

    by_matrix = defaultdict(lambda: {"n": 0, "exceeding": 0, "false_negatives": 0})
    for p in pairs:
        m = by_matrix[p.matrix]
        m["n"] += 1
        if p.reference >= action_level:
            m["exceeding"] += 1
            if p.screening < cut.lower:
                m["false_negatives"] += 1

    warnings = []
    if not cut.met_fnr_target:
        warnings.append("No cut-off met the false-negative target on these data. The lower cut-off was set at the "
                        "smallest screening value, so no sample is classed as below the action level.")
    if low.positives < needed:
        warnings.append(f"Only {low.positives} samples exceed the action level by the reference method. At least {needed} "
                        f"exceeding samples, all caught, are needed to show with {confidence:.0%} confidence that the "
                        f"false-negative rate is no more than {max_fnr:.0%}.")
    if upper_bound(low.fn, low.positives, confidence) > max_fnr:
        warnings.append("The upper confidence bound of the false-negative rate is above the target. The observed rate "
                        "meets the target, but the data do not yet demonstrate it.")

    return {
        "title": title,
        "n_pairs": len(pairs),
        "action_level_ppb": action_level,
        "settings": {"max_false_negative_rate": max_fnr, "max_false_positive_rate": max_fpr,
                     "criterion": criterion, "confidence": confidence},
        "cutoffs_ppb": {"lower": cut.lower, "upper": cut.upper},
        "at_lower_cutoff": {
            "exceeding_samples": low.positives, "caught": low.tp, "missed": low.fn,
            "sensitivity": low.sensitivity, "false_negative_rate": low.false_negative_rate,
            "fnr_exact_interval": clopper_pearson(low.fn, low.positives, confidence),
            "fnr_wilson_interval": wilson(low.fn, low.positives, confidence),
            "fnr_one_sided_upper_bound": upper_bound(low.fn, low.positives, confidence),
            "specificity": low.specificity,
        },
        "at_upper_cutoff": {
            "non_exceeding_samples": up.negatives, "flagged": up.fp,
            "false_positive_rate": up.false_positive_rate,
            "fpr_exact_interval": clopper_pearson(up.fp, up.negatives, confidence),
            "sensitivity": up.sensitivity,
        },
        "classes": class_counts(s, r, cut),
        "agreement": {
            "mean_bias_ppb": agr.mean_bias, "sd_difference_ppb": agr.sd_difference,
            "limits_of_agreement_ppb": (agr.loa_lower, agr.loa_upper),
            "mean_recovery_pct": agr.mean_recovery_pct,
            "slope": agr.slope, "intercept_ppb": agr.intercept, "pearson_r": agr.r,
        },
        "by_matrix": dict(by_matrix),
        "exceeding_samples_needed_for_zero_miss_demonstration": needed,
        "warnings": warnings,
    }


def _pct(x: float) -> str:
    return "n/a" if x != x else f"{100 * x:.1f}%"


def _rng(t) -> str:
    return f"{_pct(t[0])} to {_pct(t[1])}"


def to_markdown(d: dict) -> str:
    st, lo, up, ag = d["settings"], d["at_lower_cutoff"], d["at_upper_cutoff"], d["agreement"]
    conf = f"{st['confidence']:.0%}"
    out = [f"# Screening validation summary{': ' + d['title'] if d['title'] else ''}", ""]
    out += [f"- Paired results: **{d['n_pairs']}**",
            f"- Action level: **{d['action_level_ppb']:g} ppb**",
            f"- Targets: false-negative rate no more than {_pct(st['max_false_negative_rate'])}, "
            f"false-positive rate no more than {_pct(st['max_false_positive_rate'])} (criterion: {st['criterion']})", ""]
    out += ["## Decision cut-offs", "",
            "| Screening result | Class | Action |", "|---|---|---|",
            f"| below {d['cutoffs_ppb']['lower']:.3g} ppb | {BELOW} | no confirmation triggered by this result |",
            f"| {d['cutoffs_ppb']['lower']:.3g} to below {d['cutoffs_ppb']['upper']:.3g} ppb | {NEAR} | confirm by the reference method |",
            f"| {d['cutoffs_ppb']['upper']:.3g} ppb or above | {LIKELY} | confirm by the reference method |", ""]
    out += ["## Error rates", "",
            f"| Measure | Value | {conf} interval |", "|---|---|---|",
            f"| False-negative rate at the lower cut-off ({lo['missed']} missed of {lo['exceeding_samples']} exceeding) | "
            f"{_pct(lo['false_negative_rate'])} | exact {_rng(lo['fnr_exact_interval'])}; Wilson {_rng(lo['fnr_wilson_interval'])} |",
            f"| One-sided upper bound of the false-negative rate | {_pct(lo['fnr_one_sided_upper_bound'])} | |",
            f"| Sensitivity at the lower cut-off | {_pct(lo['sensitivity'])} | |",
            f"| Specificity at the lower cut-off | {_pct(lo['specificity'])} | |",
            f"| False-positive rate at the upper cut-off ({up['flagged']} flagged of {up['non_exceeding_samples']} not exceeding) | "
            f"{_pct(up['false_positive_rate'])} | exact {_rng(up['fpr_exact_interval'])} |", ""]
    out += ["## Samples by class", "", "| Class | Exceed the action level | Do not exceed |", "|---|---|---|"]
    for name in (BELOW, NEAR, LIKELY):
        c = d["classes"][name]
        out.append(f"| {name} | {c['exceeds']} | {c['does_not_exceed']} |")
    out += ["", "## Agreement with the reference method", "",
            f"- Mean bias (screening minus reference): {ag['mean_bias_ppb']:.3g} ppb",
            f"- 95% limits of agreement: {ag['limits_of_agreement_ppb'][0]:.3g} to {ag['limits_of_agreement_ppb'][1]:.3g} ppb",
            f"- Mean recovery: {ag['mean_recovery_pct']:.1f}%",
            f"- Regression of screening on reference: slope {ag['slope']:.3f}, intercept {ag['intercept_ppb']:.3g} ppb, r = {ag['pearson_r']:.3f}", ""]
    out += ["## By matrix", "", "| Matrix | Samples | Exceeding | Missed at the lower cut-off |", "|---|---|---|---|"]
    for m, v in sorted(d["by_matrix"].items()):
        out.append(f"| {m} | {v['n']} | {v['exceeding']} | {v['false_negatives']} |")
    out += [""]
    if d["warnings"]:
        out += ["## Warnings", ""] + [f"- {w}" for w in d["warnings"]] + [""]
    out += ["---", "This summary describes the data supplied. It is not a validation report and it does not make a "
            "screening method fit for regulatory use. Results near or above the action level must be confirmed by the "
            "reference method."]
    return "\n".join(out) + "\n"
