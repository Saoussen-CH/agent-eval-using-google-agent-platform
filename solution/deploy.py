"""Ship & Monitor: deploys v2 to Agent Runtime, and saves its resource name in .env.

Run: uv run python deploy.py
"""
from evaluation.cloud import deploy_adk_agent
from evaluation.config import save_env
from restaurant_agent.agent import build_restaurant_agent

print("Deploying the agent to Agent Runtime. This can take up to 10 minutes.", flush=True)
agent_engine = deploy_adk_agent(build_restaurant_agent("v2"))
save_env(AGENT_RESOURCE_NAME=agent_engine.api_resource.name)
print(f"Deployed: {agent_engine.api_resource.name}")
