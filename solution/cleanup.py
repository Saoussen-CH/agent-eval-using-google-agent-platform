"""Deletes the online monitor and the deployed agent, which keep running until you delete them.

Run: uv run python cleanup.py
"""
import os

from evaluation.cloud import delete_online_monitor
from evaluation.config import ae_client, save_env

monitor_name = os.environ.get("MONITOR_RESOURCE_NAME")
if monitor_name:
    delete_online_monitor(monitor_name)
    save_env(MONITOR_RESOURCE_NAME="")
    print(f"Deleted {monitor_name}")

agent_resource_name = os.environ.get("AGENT_RESOURCE_NAME")
if not agent_resource_name:
    raise SystemExit("No deployed agent in .env: nothing to delete.")

ae_client.runtimes.delete(name=agent_resource_name, force=True)
save_env(AGENT_RESOURCE_NAME="")
print(f"Deleted {agent_resource_name}")
