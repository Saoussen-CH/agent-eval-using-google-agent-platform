"""Step 4 · Conduct analysis: groups a version's failed rubrics into failure clusters.

Run: uv run python analyze_failures.py --version v1
"""
import argparse

from agentplatform import types

from evaluation.config import client
from evaluation.reports import load_result, print_loss_clusters

parser = argparse.ArgumentParser()
parser.add_argument("--version", required=True, choices=["v1", "v2", "cloud"])
args = parser.parse_args()

result = load_result(args.version)

for metric in [types.RubricMetric.MULTI_TURN_TOOL_USE_QUALITY, types.RubricMetric.MULTI_TURN_TASK_SUCCESS]:
    # TODO 6 - Generate the failure clusters of this metric
    clusters = client.evals.generate_loss_clusters(eval_result=result, metric=metric)
    # END TODO 6
    print_loss_clusters(metric.name, clusters)
