# screenval

A small, dependency-free Python package with two tools for one question: **how well does a low-cost screening measurement agree with the reference method at a regulatory action level, and where should the decision cut-offs be?**

1. **`samplesize`** plans the study: how many truly exceeding samples are needed to demonstrate a false-negative limit.
2. **`validate`** analyses the paired results: decision cut-offs, false-negative rate and agreement with the reference method.

It was written for toxic elements (lead, cadmium, arsenic) in processed fruit products, where the reference method is ICP-MS and the screening method is a cheaper technique such as graphite-furnace atomic absorption. Nothing in the code is specific to those analytes or instruments.

> **Status: software only.** screenval analyses paired results that you supply. It is not a validated analytical method, it has not been reviewed or endorsed by the U.S. Food and Drug Administration or any other body, and the example data in this repository are synthetic. A screening result near or above an action level must be confirmed by the reference method.

## What `validate` does

Given paired results for the same samples (one screening value and one reference value each) and an action level, screenval reports:

- **Two decision cut-offs** that sort a screening result into three classes: *below action level*, *near action level*, and *likely exceedance*.
- **The false-negative rate** at the lower cut-off, with exact (Clopper-Pearson) and Wilson confidence intervals and a one-sided upper bound. A false negative is a sample that truly exceeds the action level but would have been released by the screen.
- **Sensitivity, specificity and the false-positive rate.**
- **Agreement** between the two methods: mean bias, 95% limits of agreement, mean recovery, regression slope and intercept.
- **A breakdown by matrix**, so a problem in one product type is visible.
- **Warnings** when the data are too few to demonstrate the target, for example when fewer than 59 exceeding samples are available to show a false-negative rate of no more than 5% with 95% confidence.

## Install

Python 3.9 or later. No other packages are required.

```
pip install .
```

Or run it without installing, from the repository folder:

```
set PYTHONPATH=src        (Windows)
export PYTHONPATH=src     (macOS, Linux)
python -m screenval --help
```

## Use

Prepare a CSV file with these columns (lines starting with `#` are ignored):

```
sample_id,matrix,analyte,screening_ppb,reference_ppb
S0001,fruit puree,Pb,4.8,5.1
S0002,apple juice,Pb,11.9,12.4
```

Then:

```
python -m screenval validate my_pairs.csv --action-level 10 --analyte Pb --out summary.md --json summary.json
```

Options:

| Option | Meaning | Default |
|---|---|---|
| `--action-level` | action level in ppb (required) | |
| `--max-fnr` | highest acceptable false-negative rate | 0.05 |
| `--max-fpr` | highest acceptable false-positive rate | 0.05 |
| `--criterion` | `point` judges the false-negative target on the observed rate; `upper-bound` judges it on the one-sided upper confidence bound, which is stricter | `point` |
| `--confidence` | confidence level for intervals | 0.95 |
| `--analyte`, `--matrix` | use only matching rows | all rows |

## Planning the study: `samplesize`

Before any sample is measured, decide how many samples that truly exceed the action level the study must contain. `samplesize` gives the smallest number that can demonstrate the false-negative limit at the chosen confidence, for a stated number of misses:

```
python -m screenval samplesize --max-fnr 0.05 --confidence 0.95              # -> 59  (no miss allowed)
python -m screenval samplesize --max-fnr 0.05 --confidence 0.95 --misses 1   # -> 93  (one miss allowed)
python -m screenval samplesize --max-fnr 0.05 --table                        # 0 to 5 misses
```

The number is the smallest n for which the one-sided exact (Clopper-Pearson) upper bound of the false-negative rate, with that many misses among n exceeding samples, is within the limit. A study planned for zero misses fails if a single exceeding sample is missed; planning for one or two misses costs more samples and is more robust.

Other commands:

```
python -m screenval classify 8.2 --lower 7.9 --upper 9.2            # -> near action level
python -m screenval synth demo.csv --n 300 --action-level 10        # writes SYNTHETIC pairs
```

The same functions are available in Python:

```python
from screenval import derive_cutoffs

cut = derive_cutoffs(screening, reference, action_level=10, max_fnr=0.05, criterion="upper-bound")
print(cut.lower, cut.upper, cut.classify(8.2))
```

## Example

`examples/synthetic_pb_fruit_products.csv` holds 300 **synthetic** pairs. `examples/example_summary_point.md` and `examples/example_summary_upper_bound.md` are the summaries screenval produces from that file under the two criteria. They show the output format only; they describe no real product and no real method.

## How the cut-offs are chosen

See [docs/method.md](docs/method.md) for the definitions and formulas. In short:

- The **lower cut-off** is the highest screening value at which the rule "release when the screening result is below the cut-off" still keeps the false-negative rate within the target.
- The **upper cut-off** is the lowest screening value at which no more than the target share of acceptable samples is labelled "likely exceedance".

Fix the targets and the criterion in your validation protocol **before** you look at the data. Choosing them afterwards makes the reported error rates optimistic.

## Limits you should know about

- Cut-offs derived from one data set are optimistic for that data set. Check them on samples that were not used to derive them.
- The tool treats the reference result as the truth. Uncertainty in the reference measurement is not modelled.
- Results below the limit of detection must be entered as numbers. State in your protocol how you did that.
- A cut-off is valid only for the matrices, concentration range, instrument and procedure represented in the data.

## Tests

```
python -m unittest discover -s tests
```

## Citing

See [CITATION.cff](CITATION.cff).

## Licence

MIT. See [LICENSE](LICENSE).

## Acknowledgement

The code was written with the help of an AI coding assistant. The author reviewed it and is responsible for its content.
