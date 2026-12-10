"""Online monitoring: creates an online monitor for the deployed agent, or prints its state and scores.

Run: uv run python monitor.py           (creates the monitor)
     uv run python monitor.py --scores  (prints the monitor's state and the scores it wrote to Cloud Monitoring)
"""
import argparse
import os
from evaluation.cloud import create_online_monitor, get_online_monitor, monitor_scores
from evaluation.config import AGENT_RUNTIME_LOCATION, PROJECT_ID, save_env
from evaluation.metrics import QUALITY_BARS, load_registered
from evaluation.reports import print_table

parser = argparse.ArgumentParser()
parser.add_argument("--scores", action="store_true", help="Print the monitor's state and scores")
args = parser.parse_args()

agent_resource_name = os.environ.get("AGENT_RESOURCE_NAME")
monitor_name = os.environ.get("MONITOR_RESOURCE_NAME")

if not args.scores:
    if not agent_resource_name:
        raise SystemExit("No deployed agent yet: run deploy.py first.")
    if monitor_name:
        raise SystemExit(f"The agent already has an online monitor: {monitor_name}")
    # The metrics with a bar: what the agent must pass in production too. The custom ones are the
    # metrics registered in the Agent Runtime region, the others are predefined.
    registered = load_registered().get(AGENT_RUNTIME_LOCATION, {})
    metric_sources = [
        {"metricResourceName": registered[name]} if name in registered
        else {"metric": {"predefinedMetricSpec": {"metricSpecName": name}}}
        for name in QUALITY_BARS
    ]
    monitor_name = create_online_monitor(agent_resource_name, metric_sources)
    save_env(MONITOR_RESOURCE_NAME=monitor_name)
    print(f"Created the online monitor {monitor_name}")
    print(f"It grades the agent's conversations with: {', '.join(QUALITY_BARS)}")
else:
    if not monitor_name:
        raise SystemExit("No online monitor yet: run monitor.py first.")
    monitor = get_online_monitor(monitor_name)
    print(f"Online monitor: {monitor_name}\nState: {monitor.get('state')}")
    for detail in monitor.get("stateDetails", []):
        print(f"  {detail.get('message')}")
    print_table("Production scores in the last 24 hours", monitor_scores(monitor_name.split("/")[-1]))
