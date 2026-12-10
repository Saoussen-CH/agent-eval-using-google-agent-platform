"""Step 2 · Run inference: runs a version of the agent against the frozen eval dataset.

Run: uv run python generate_traces.py --version v1
"""
import argparse

from evaluation.config import MODEL_NAME, client
from evaluation.reports import drop_empty_events, load_eval_dataset, save_traces
from restaurant_agent.agent import build_restaurant_agent

parser = argparse.ArgumentParser()
parser.add_argument("--version", required=True, choices=["v1", "v2"])
args = parser.parse_args()

eval_dataset = load_eval_dataset()
agent = build_restaurant_agent(args.version)

# TODO 4 - Run the agent against the eval cases with the user simulator
traces = client.evals.run_inference(
    agent=agent,
    src=eval_dataset,
    config={"user_simulator_config": {"model_name": MODEL_NAME, "max_turn": 6}},
)
# END TODO 4

traces.eval_dataset_df["agent_data"] = traces.eval_dataset_df["agent_data"].apply(drop_empty_events)
save_traces(args.version, traces.eval_dataset_df)
print(f"Saved {len(traces.eval_dataset_df)} traces to results/{args.version}/traces.pkl")
