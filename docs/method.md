# Method notes

## Definitions

For each sample there are two results in the same unit: a screening result `s` and a reference result `r`. `AL` is the action level.

- A sample **exceeds** when `r >= AL`.
- For a cut-off `c`, a sample is **flagged** when `s >= c`.

| | flagged (`s >= c`) | not flagged (`s < c`) |
|---|---|---|
| exceeds (`r >= AL`) | true positive (TP) | false negative (FN) |
| does not exceed | false positive (FP) | true negative (TN) |

- Sensitivity = TP / (TP + FN)
- False-negative rate = FN / (TP + FN)
- Specificity = TN / (TN + FP)
- False-positive rate = FP / (TN + FP)

The false negative is the error that matters for safety: a lot that exceeds the action level and is released because the screen read low.

## Three classes

Two cut-offs, `lower <= upper`, give three classes:

| Screening result | Class |
|---|---|
| `s < lower` | below action level |
| `lower <= s < upper` | near action level |
| `s >= upper` | likely exceedance |

Samples in the second and third classes go to the reference method.

### Lower cut-off

Candidates are the distinct screening values in the data, in increasing order. The lower cut-off is the highest candidate `c` for which every candidate up to and including `c` satisfies the false-negative target:

- `criterion = point`: the observed false-negative rate at `c` is no more than `max_fnr`.
- `criterion = upper-bound`: the exact one-sided upper confidence bound of the false-negative rate at `c` is no more than `max_fnr`.

The search stops at the first candidate that fails, so the cut-off never jumps past a region where the target is not met. If even the smallest candidate fails, no sample is classed as below the action level and the summary says so.

### Upper cut-off

The upper cut-off is the lowest candidate `c` at which the false-positive rate is no more than `max_fpr`. If that value is below the lower cut-off, it is raised to the lower cut-off and the middle class is empty.

## Confidence intervals

- **Clopper-Pearson (exact)** two-sided interval for a proportion `k/n`: the bounds solve `P(X >= k | p_lower) = alpha/2` and `P(X <= k | p_upper) = alpha/2` for a binomial `X`. They are found by bisection on the binomial distribution function.
- **One-sided upper bound**: solves `P(X <= k | p) = alpha`.
- **Wilson score interval**: the usual closed form with the normal quantile for the chosen confidence.

## How many exceeding samples are needed

If `n` exceeding samples are tested and none is missed, the one-sided upper bound of the false-negative rate is `1 - alpha^(1/n)`. To show a rate of no more than `p` the study needs

```
n >= ln(alpha) / ln(1 - p)
```

For `p = 0.05` and 95% confidence that is 59 exceeding samples, all caught. One miss requires more. `screenval samplesize` returns this number.

## Agreement

- Mean bias: mean of `s - r`.
- Limits of agreement: mean bias plus or minus 1.96 standard deviations of `s - r` (Bland and Altman).
- Mean recovery: mean of `100 * s / r` over samples with `r > 0`.
- Slope and intercept: ordinary least squares of `s` on `r`. This assumes the reference result has negligible error compared with the screening result.

## References

1. Clopper, C. J., and Pearson, E. S. (1934). The use of confidence or fiducial limits illustrated in the case of the binomial. *Biometrika*, 26, 404-413.
2. Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association*, 22, 209-212.
3. Bland, J. M., and Altman, D. G. (1986). Statistical methods for assessing agreement between two methods of clinical measurement. *The Lancet*, 327, 307-310.
4. U.S. Food and Drug Administration, Foods Program. *Guidelines for the Validation of Chemical Methods in Food, Feed, Cosmetics, and Veterinary Products*, 3rd edition, October 2019. This tool is not part of, and has not been reviewed under, those guidelines; they are cited as the document a user's validation protocol would normally follow.

## Sample size

`samplesize` returns the smallest number n of truly exceeding samples such that, with k of them missed by the screen, the one-sided exact upper confidence bound of the false-negative rate does not exceed the limit:

    upper bound(k, n) = the value p solving  Σ_{i=0..k} C(n, i) p^i (1 − p)^(n − i) = 1 − confidence

For k = 0 this has the closed form n = ceil( ln(1 − confidence) / ln(1 − limit) ), which gives 59 for a limit of 5% at 95% confidence. For a limit of 5% at 95% confidence the numbers are 59, 93, 124, 153, 181 and 208 for k = 0 to 5.
