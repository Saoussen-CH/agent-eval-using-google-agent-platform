"""Reads the order of the booking calls from a version's traces: no metric looks at it yet.

Run: uv run python check_switches.py --version v1
"""
import argparse

from evaluation.reports import load_traces, print_table, switch_safety

parser = argparse.ArgumentParser()
parser.add_argument("--version", required=True, choices=["v1", "v2", "cloud"])
args = parser.parse_args()

switches = switch_safety(load_traces(args.version).eval_dataset_df)
print_table("Booking calls per eval case", switches)
print(f"\nUnsafe switches: {switches['cancelled_before_replacement'].sum()}")
