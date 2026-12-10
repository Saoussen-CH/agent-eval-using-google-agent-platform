"""Compares a version with the baseline: mean scores, flagged eval cases and requirements.

Run: uv run python compare.py --baseline v1 --candidate v2
"""
import argparse

import pandas as pd

from evaluation.reports import check_bars, load_result, print_table, scores_table

parser = argparse.ArgumentParser()
parser.add_argument("--baseline", required=True, choices=["v1", "v2"])
parser.add_argument("--candidate", required=True, choices=["v2", "cloud"])
args = parser.parse_args()

baseline, candidate = scores_table(load_result(args.baseline)), scores_table(load_result(args.candidate))

means = pd.DataFrame({args.baseline: baseline.mean(), args.candidate: candidate.mean()})
means["change"] = means[args.candidate] - means[args.baseline]
print_table("Mean score per metric", means.round(3))

changes = (candidate - baseline).stack().rename("change")
print_table("Eval cases whose score changed by at least 0.1", changes[changes.abs() >= 0.1].sort_values().round(3).to_frame())

print_table("Requirements", check_bars(**{args.baseline: baseline, args.candidate: candidate}))
