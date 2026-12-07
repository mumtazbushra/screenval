"""Command line interface:  python -m screenval <command>"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .io import read_pairs, select
from .report import summarise, to_markdown
from .stats import min_positives
from .synth import make_pairs, to_csv
from .thresholds import classify


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="screenval", description="Compare a screening method with a reference method at an action level.")
    p.add_argument("--version", action="version", version=f"screenval {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    v = sub.add_parser("validate", help="summarise paired results and derive decision cut-offs")
    v.add_argument("csv", help="paired results: sample_id, matrix, analyte, screening_ppb, reference_ppb")
    v.add_argument("--action-level", type=float, required=True, help="action level in ppb")
    v.add_argument("--analyte", help="use only rows for this analyte")
    v.add_argument("--matrix", help="use only rows for this matrix")
    v.add_argument("--max-fnr", type=float, default=0.05, help="highest acceptable false-negative rate (default 0.05)")
    v.add_argument("--max-fpr", type=float, default=0.05, help="highest acceptable false-positive rate (default 0.05)")
    v.add_argument("--criterion", choices=("point", "upper-bound"), default="point",
                   help="judge the false-negative target on the observed rate or on its upper confidence bound")
    v.add_argument("--confidence", type=float, default=0.95)
    v.add_argument("--title", default="")
    v.add_argument("--out", help="write the Markdown summary to this file")
    v.add_argument("--json", dest="json_out", help="write the full result as JSON to this file")

    c = sub.add_parser("classify", help="class of one screening result for given cut-offs")
    c.add_argument("value", type=float)
    c.add_argument("--lower", type=float, required=True)
    c.add_argument("--upper", type=float, required=True)

    n = sub.add_parser("samplesize", help="exceeding samples needed to demonstrate a false-negative limit")
    n.add_argument("--max-fnr", type=float, default=0.05)
    n.add_argument("--confidence", type=float, default=0.95)
    n.add_argument("--misses", type=int, default=0, help="number of missed exceeding samples the plan allows (default 0)")
    n.add_argument("--table", action="store_true", help="print the number needed for 0 to 5 misses")

    s = sub.add_parser("synth", help="write a SYNTHETIC example file (not real measurements)")
    s.add_argument("out")
    s.add_argument("--n", type=int, default=300)
    s.add_argument("--action-level", type=float, default=10.0)
    s.add_argument("--analyte", default="Pb")
    s.add_argument("--seed", type=int, default=1)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            pairs = select(read_pairs(args.csv), args.analyte, args.matrix)
            if not pairs:
                raise ValueError("no rows match the analyte/matrix filter")
            result = summarise(pairs, args.action_level, args.max_fnr, args.max_fpr, args.criterion, args.confidence, args.title)
            md = to_markdown(result)
            if args.out:
                Path(args.out).write_text(md, encoding="utf-8")
            else:
                sys.stdout.write(md)
            if args.json_out:
                Path(args.json_out).write_text(json.dumps(result, indent=2), encoding="utf-8")
        elif args.command == "classify":
            print(classify(args.value, args.lower, args.upper))
        elif args.command == "samplesize":
            if args.table:
                print("| Misses allowed | Exceeding samples needed |\n|---|---|")
                for k in range(6):
                    print(f"| {k} | {min_positives(args.max_fnr, args.confidence, k)} |")
            else:
                print(min_positives(args.max_fnr, args.confidence, args.misses))
        elif args.command == "synth":
            Path(args.out).write_text(to_csv(make_pairs(args.n, args.action_level, args.analyte, args.seed)), encoding="utf-8")
            print(f"wrote {args.n} SYNTHETIC pairs to {args.out}")
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
