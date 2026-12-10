"""Step 3 · Compute metrics: scores a version's saved traces, and checks them against the bars.

Run: uv run python grade.py --version v1
"""
import argparse

from evaluation.config import BUCKET, LOCATION, client
from evaluation.metrics import local_metrics
from evaluation.reports import check_bars, load_traces, print_table, save_result, scores_table

parser = argparse.ArgumentParser()
parser.add_argument("--version", required=True, choices=["v1", "v2"])
args = parser.parse_args()

traces = load_traces(args.version)

# TODO 5 - Grade the traces with the metrics
result = client.evals.evaluate(
    dataset=traces,
    metrics=local_metrics(LOCATION),
    config={"evaluation_service_qps": 5.0, "dest": f"{BUCKET}/results/{args.version}"},
)
# END TODO 5

save_result(args.version, result)
scores = scores_table(result)
print_table("Scores per eval case", scores.T.round(2))
print_table("Requirements", check_bars(**{args.version: scores}))
