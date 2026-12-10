"""Test case evaluation of the deployed agent: steps 2 and 3 in the cloud.

Run: uv run python cloud_evaluate.py
"""
import os

from agentplatform import types

from evaluation.cloud import run_cloud_evaluation
from evaluation.config import AGENT_RUNTIME_LOCATION, BUCKET, CLOUD_INFERENCE_PARALLELISM
from evaluation.metrics import custom_metrics
from evaluation.reports import check_bars, load_eval_dataset, print_table, save_result, save_traces, scores_table
from restaurant_agent.agent import build_restaurant_agent

agent_resource_name = os.environ.get("AGENT_RESOURCE_NAME")
if not agent_resource_name:
    raise SystemExit("No deployed agent yet: run deploy.py first.")

# TODO 9 - Run a cloud evaluation of the deployed agent
result = run_cloud_evaluation(
    load_eval_dataset(),
    agent=agent_resource_name,
    agent_info=types.evals.AgentInfo.load_from_agent(agent=build_restaurant_agent("v2")),
    metrics=["multi_turn_tool_use_quality", "multi_turn_trajectory_quality", "multi_turn_task_success"] + custom_metrics(AGENT_RUNTIME_LOCATION),
    dest=f"{BUCKET}/eval-runs",
    user_simulator_config={"max_turn": 6},
    parallelism=CLOUD_INFERENCE_PARALLELISM,
)
# END TODO 9

save_traces("cloud", result.evaluation_dataset[0].eval_dataset_df)
save_result("cloud", result)
scores = scores_table(result)
print_table("Scores per eval case", scores.T.round(2))
print_table("Requirements", check_bars(deployed=scores))
