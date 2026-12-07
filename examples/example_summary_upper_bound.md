# Screening validation summary: SYNTHETIC example, lead, action level 10 ppb, stricter criterion

- Paired results: **300**
- Action level: **10 ppb**
- Targets: false-negative rate no more than 5.0%, false-positive rate no more than 5.0% (criterion: upper-bound)

## Decision cut-offs

| Screening result | Class | Action |
|---|---|---|
| below 7.91 ppb | below action level | no confirmation triggered by this result |
| 7.91 to below 9.2 ppb | near action level | confirm by the reference method |
| 9.2 ppb or above | likely exceedance | confirm by the reference method |

## Error rates

| Measure | Value | 95% interval |
|---|---|---|
| False-negative rate at the lower cut-off (0 missed of 68 exceeding) | 0.0% | exact 0.0% to 5.3%; Wilson 0.0% to 5.3% |
| One-sided upper bound of the false-negative rate | 4.3% | |
| Sensitivity at the lower cut-off | 100.0% | |
| Specificity at the lower cut-off | 90.5% | |
| False-positive rate at the upper cut-off (11 flagged of 232 not exceeding) | 4.7% | exact 2.4% to 8.3% |

## Samples by class

| Class | Exceed the action level | Do not exceed |
|---|---|---|
| below action level | 0 | 210 |
| near action level | 5 | 11 |
| likely exceedance | 63 | 11 |

## Agreement with the reference method

- Mean bias (screening minus reference): 0.141 ppb
- 95% limits of agreement: -3.02 to 3.3 ppb
- Mean recovery: 103.7%
- Regression of screening on reference: slope 1.018, intercept 0.0181 ppb, r = 0.975

## By matrix

| Matrix | Samples | Exceeding | Missed at the lower cut-off |
|---|---|---|---|
| apple juice | 100 | 27 | 0 |
| fruit puree | 100 | 16 | 0 |
| pouch | 100 | 25 | 0 |

---
This summary describes the data supplied. It is not a validation report and it does not make a screening method fit for regulatory use. Results near or above the action level must be confirmed by the reference method.
