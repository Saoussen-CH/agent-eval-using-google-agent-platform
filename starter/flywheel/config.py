"""Settings from .env, and the Agent Platform SDK clients."""
import os
from pathlib import Path

from agentplatform import Client
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

PROJECT_ID = os.environ["GOOGLE_CLOUD_PROJECT"]
LOCATION = os.environ["GOOGLE_CLOUD_LOCATION"]
AGENT_RUNTIME_LOCATION = os.environ["AGENT_RUNTIME_LOCATION"]
BUCKET = os.environ["BUCKET"].rstrip("/")
MODEL_NAME = os.environ["MODEL_NAME"]
EVAL_CASE_COUNT = int(os.environ["EVAL_CASE_COUNT"])
EVAL_DATE = os.environ["EVAL_DATE"]
CLOUD_INFERENCE_PARALLELISM = int(os.environ["CLOUD_INFERENCE_PARALLELISM"])
OPTIMIZER_MAX_METRIC_CALLS = int(os.environ["OPTIMIZER_MAX_METRIC_CALLS"])

DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = BASE_DIR / "results"

# Requests that get no response (for example after a dropped connection) time out after 5 minutes
REQUEST_TIMEOUT_MS = 300_000

# Judge calls, scenario generation, metric registration and loss analysis also retry
# timeouts, connection errors and 408/429/5xx responses, with exponential backoff
client = Client(
    project=PROJECT_ID,
    location=LOCATION,
    http_options={
        "timeout": REQUEST_TIMEOUT_MS,
        "retry_options": {"attempts": 3, "initial_delay": 2, "max_delay": 60},
    },
)

# Regional client for deployment and cloud evaluation runs. No automatic retries here:
# retrying a request that creates an evaluation run could create a duplicate.
ae_client = Client(
    project=PROJECT_ID,
    location=AGENT_RUNTIME_LOCATION,
    http_options={"timeout": REQUEST_TIMEOUT_MS},
)


def save_env(**values):
    """Updates or adds key=value lines in .env."""
    env_file = BASE_DIR / ".env"
    lines = env_file.read_text().splitlines() if env_file.exists() else []
    for key, value in values.items():
        lines = [line for line in lines if not line.startswith(f"{key}=")] + [f"{key}={value}"]
    env_file.write_text("\n".join(lines) + "\n")
