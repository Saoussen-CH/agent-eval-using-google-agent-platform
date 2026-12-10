"""Deletes the deployed agent, which keeps running until you delete it.

Run: uv run python cleanup.py
"""
import os

from flywheel.config import ae_client, save_env

agent_resource_name = os.environ.get("AGENT_RESOURCE_NAME")
if not agent_resource_name:
    raise SystemExit("No deployed agent in .env: nothing to delete.")

ae_client.runtimes.delete(name=agent_resource_name, force=True)
save_env(AGENT_RESOURCE_NAME="")
print(f"Deleted {agent_resource_name}")
