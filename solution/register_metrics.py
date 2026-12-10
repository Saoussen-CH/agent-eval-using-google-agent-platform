"""Registers the custom metrics in the Metric Registry, in the region of the evaluation.

Run: uv run python register_metrics.py          (for local evaluations)
     uv run python register_metrics.py --cloud  (for cloud evaluation runs)
"""
import argparse

from evaluation.config import AGENT_RUNTIME_LOCATION, LOCATION, ae_client, client
from evaluation.metrics import register_metrics

parser = argparse.ArgumentParser()
parser.add_argument("--cloud", action="store_true", help="Register in the Agent Runtime region")
args = parser.parse_args()

if args.cloud:
    register_metrics(ae_client, AGENT_RUNTIME_LOCATION)
else:
    register_metrics(client, LOCATION)
print("Custom metrics are registered.")
