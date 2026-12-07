"""Reading paired-result files."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

REQUIRED = ("sample_id", "matrix", "analyte", "screening_ppb", "reference_ppb")


@dataclass(frozen=True)
class Pair:
    sample_id: str
    matrix: str
    analyte: str
    screening: float
    reference: float


def read_pairs(path: str | Path) -> list[Pair]:
    """Read a CSV with the columns sample_id, matrix, analyte, screening_ppb, reference_ppb.

    Lines starting with '#' are treated as comments. Both results must be in the
    same unit (micrograms per kilogram, i.e. parts per billion) and must be numeric:
    a result reported as "not detected" has to be entered as a number chosen by the
    laboratory (for example half the limit of detection) and described in its protocol.
    """
    path = Path(path)
    with path.open(newline="", encoding="utf-8-sig") as fh:
        rows = [line for line in fh if line.strip() and not line.lstrip().startswith("#")]
    reader = csv.DictReader(rows)
    missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
    if missing:
        raise ValueError(f"{path.name}: missing column(s): {', '.join(missing)}")
    pairs: list[Pair] = []
    for n, row in enumerate(reader, start=2):
        try:
            s = float(row["screening_ppb"])
            r = float(row["reference_ppb"])
        except (TypeError, ValueError):
            raise ValueError(f"{path.name}, data row {n - 1}: screening_ppb and reference_ppb must be numbers") from None
        if s < 0 or r < 0:
            raise ValueError(f"{path.name}, data row {n - 1}: concentrations cannot be negative")
        pairs.append(Pair(row["sample_id"].strip(), row["matrix"].strip(), row["analyte"].strip(), s, r))
    if not pairs:
        raise ValueError(f"{path.name}: no data rows")
    return pairs


def select(pairs: list[Pair], analyte: str | None = None, matrix: str | None = None) -> list[Pair]:
    out = pairs
    if analyte:
        out = [p for p in out if p.analyte.lower() == analyte.lower()]
    if matrix:
        out = [p for p in out if p.matrix.lower() == matrix.lower()]
    return out
