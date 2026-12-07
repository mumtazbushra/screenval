import io
import json
import math
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from screenval import (BELOW, LIKELY, NEAR, agreement, classify, clopper_pearson, confusion, derive_cutoffs,  # noqa: E402
                       min_positives_for_zero_misses, upper_bound, wilson)
from screenval.cli import main  # noqa: E402
from screenval.io import read_pairs  # noqa: E402
from screenval.synth import make_pairs, to_csv  # noqa: E402


class Intervals(unittest.TestCase):
    def test_clopper_pearson_known_values(self):
        # Published exact 95 % intervals.
        lo, hi = clopper_pearson(0, 10)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.3085, places=3)
        lo, hi = clopper_pearson(5, 10)
        self.assertAlmostEqual(lo, 0.1871, places=3)
        self.assertAlmostEqual(hi, 0.8129, places=3)
        lo, hi = clopper_pearson(10, 10)
        self.assertAlmostEqual(lo, 0.6915, places=3)
        self.assertEqual(hi, 1.0)

    def test_wilson_known_value(self):
        lo, hi = wilson(5, 10)
        self.assertAlmostEqual(lo, 0.2366, places=3)
        self.assertAlmostEqual(hi, 0.7634, places=3)

    def test_upper_bound_zero_events_matches_closed_form(self):
        for n in (10, 59, 300):
            self.assertAlmostEqual(upper_bound(0, n), 1 - 0.05 ** (1 / n), places=6)

    def test_rule_of_59(self):
        self.assertEqual(min_positives_for_zero_misses(0.05, 0.95), 59)
        self.assertLessEqual(upper_bound(0, 59), 0.05)
        self.assertGreater(upper_bound(0, 58), 0.05)

    def test_sample_size_with_allowed_misses(self):
        from screenval import min_positives
        self.assertEqual(min_positives(0.05, 0.95, 0), 59)
        self.assertEqual(min_positives(0.05, 0.95, 1), 93)
        self.assertEqual(min_positives(0.05, 0.95, 2), 124)
        for k in (1, 2, 5):
            n = min_positives(0.05, 0.95, k)
            self.assertLessEqual(upper_bound(k, n), 0.05)
            self.assertGreater(upper_bound(k, n - 1), 0.05)
        self.assertGreater(min_positives(0.01, 0.95, 0), min_positives(0.05, 0.95, 0))
        with self.assertRaises(ValueError):
            min_positives(0.05, 0.95, -1)

    def test_samplesize_table_command(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["samplesize", "--table"]), 0)
            self.assertEqual(main(["samplesize", "--misses", "1"]), 0)
        self.assertIn("| 0 | 59 |", out.getvalue())
        self.assertIn("| 1 | 93 |", out.getvalue())
        self.assertTrue(out.getvalue().strip().endswith("93"))

    def test_bad_counts(self):
        with self.assertRaises(ValueError):
            clopper_pearson(3, 2)


class Table(unittest.TestCase):
    def test_confusion(self):
        scr = [2, 12, 8, 15, 9]
        ref = [3, 11, 12, 9, 4]
        t = confusion(scr, ref, action_level=10, cutoff=10)
        self.assertEqual((t.tp, t.fn, t.fp, t.tn), (1, 1, 1, 2))
        self.assertAlmostEqual(t.false_negative_rate, 0.5)
        self.assertAlmostEqual(t.specificity, 2 / 3)

    def test_agreement_perfect(self):
        a = agreement([1, 2, 3, 4], [1, 2, 3, 4])
        self.assertAlmostEqual(a.mean_bias, 0)
        self.assertAlmostEqual(a.slope, 1)
        self.assertAlmostEqual(a.r, 1)
        self.assertAlmostEqual(a.mean_recovery_pct, 100)


class Cut(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(classify(3, 7, 12), BELOW)
        self.assertEqual(classify(7, 7, 12), NEAR)
        self.assertEqual(classify(12, 7, 12), LIKELY)
        with self.assertRaises(ValueError):
            classify(1, 5, 4)

    def test_separable_data(self):
        ref = [2, 4, 6, 8, 12, 14, 16, 18]
        scr = [2.2, 3.9, 6.3, 7.8, 12.5, 13.6, 16.2, 18.4]
        c = derive_cutoffs(scr, ref, action_level=10, max_fnr=0.0, max_fpr=0.0)
        self.assertEqual(c.lower_table.fn, 0)
        self.assertEqual(c.upper_table.fp, 0)
        self.assertEqual(c.lower, 12.5)          # highest cut-off with no exceeding sample released
        self.assertEqual(c.upper, 12.5)
        self.assertTrue(c.met_fnr_target)

    def test_lower_cutoff_never_releases_more_than_target(self):
        pairs = make_pairs(n=400, seed=7)
        scr, ref = [p.screening for p in pairs], [p.reference for p in pairs]
        for crit in ("point", "upper-bound"):
            c = derive_cutoffs(scr, ref, 10.0, max_fnr=0.05, criterion=crit)
            self.assertLessEqual(c.lower, c.upper)
            if crit == "point":
                self.assertLessEqual(c.lower_table.false_negative_rate, 0.05)
            elif c.met_fnr_target:
                self.assertLessEqual(upper_bound(c.lower_table.fn, c.lower_table.positives), 0.05)
        strict = derive_cutoffs(scr, ref, 10.0, criterion="upper-bound")
        loose = derive_cutoffs(scr, ref, 10.0, criterion="point")
        self.assertLessEqual(strict.lower, loose.lower)   # the stricter test cannot allow a higher cut-off

    def test_needs_both_groups(self):
        with self.assertRaises(ValueError):
            derive_cutoffs([1, 2, 3], [1, 2, 3], action_level=10)
        with self.assertRaises(ValueError):
            derive_cutoffs([11, 12, 13], [11, 12, 13], action_level=10)


class Files(unittest.TestCase):
    def test_roundtrip_and_cli(self):
        with tempfile.TemporaryDirectory() as d:
            csv_path = os.path.join(d, "pairs.csv")
            with open(csv_path, "w", encoding="utf-8") as fh:
                fh.write(to_csv(make_pairs(n=200, seed=3)))
            self.assertEqual(len(read_pairs(csv_path)), 200)
            out, js = os.path.join(d, "r.md"), os.path.join(d, "r.json")
            self.assertEqual(main(["validate", csv_path, "--action-level", "10", "--out", out, "--json", js]), 0)
            with open(out, encoding="utf-8") as fh:
                self.assertIn("Decision cut-offs", fh.read())
            with open(js, encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertEqual(data["n_pairs"], 200)
            self.assertLessEqual(data["cutoffs_ppb"]["lower"], data["cutoffs_ppb"]["upper"])
            self.assertFalse(math.isnan(data["at_lower_cutoff"]["false_negative_rate"]))

    def test_cli_errors_are_reported(self):
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "bad.csv")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write("sample_id,matrix,analyte,screening_ppb\nA,puree,Pb,3\n")
            err = io.StringIO()
            with redirect_stderr(err):
                self.assertEqual(main(["validate", bad, "--action-level", "10"]), 2)
            self.assertIn("missing column", err.getvalue())

    def test_small_commands(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["samplesize"])
            main(["classify", "8", "--lower", "7", "--upper", "12"])
        self.assertEqual(buf.getvalue().split("\n")[:2], ["59", NEAR])


if __name__ == "__main__":
    unittest.main()
