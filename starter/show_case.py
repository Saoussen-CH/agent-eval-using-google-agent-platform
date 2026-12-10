"""Prints one eval case: the conversation with its tool calls, then the judges' verdicts.

Run: uv run python show_case.py --version v1 --case 2
"""
import argparse

from evaluation.reports import print_case

parser = argparse.ArgumentParser()
parser.add_argument("--version", required=True, choices=["v1", "v2", "cloud"])
parser.add_argument("--case", required=True, type=int)
args = parser.parse_args()

print_case(args.version, args.case)
