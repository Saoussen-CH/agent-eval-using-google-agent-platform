"""Deployment and cloud evaluation runs. The SDK has no call for these steps, or doesn't retry them."""
import time
from importlib.metadata import version

import httpx
import pandas as pd
from agentplatform import types
from agentplatform.frameworks import AdkApp
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps import App
from google.genai import errors

from flywheel.config import AGENT_RUNTIME_LOCATION, BUCKET, EVAL_DATE, LOCATION, MODEL_NAME, ae_client


def retry_on_disconnect(call, attempts=5, delay_seconds=15):
    """Repeats `call()` when the connection drops or the server returns a 5xx error.

    The SDK's own retries don't cover a dropped connection ("Server disconnected without
    sending a response"), which can happen during a long evaluation run.
    """
    for attempt in range(1, attempts + 1):
        try:
            return call()
        except (httpx.TransportError, errors.ServerError) as e:
            if attempt == attempts:
                raise
            print(f"{type(e).__name__} ({e}) Retrying in {delay_seconds} seconds...")
            time.sleep(delay_seconds)


def wait_for_run(evaluation_run):
    """Waits for a cloud evaluation run and returns it with its results."""

    def get_run(**kwargs):
        return retry_on_disconnect(lambda: ae_client.evals.get_evaluation_run(name=evaluation_run.name, **kwargs))

    start_time = time.time()
    current_run = get_run()
    while current_run.state not in ["SUCCEEDED", "FAILED", "CANCELLED"]:
        print(f"{current_run.state} after {int(time.time() - start_time)} seconds", flush=True)
        time.sleep(60)
        current_run = get_run()
    print(f"Evaluation run finished in {int(time.time() - start_time)} seconds: {current_run.state}", flush=True)
    return get_run(include_evaluation_items=True)


def deploy_adk_agent(agent):
    """Deploys an ADK agent to Agent Runtime."""
    # Context caching reuses the system instruction and tools across turns. Gemini only
    # caches prompts above a minimum size, so short conversations are sent uncached.
    app = AdkApp(app=App(name=agent.name, root_agent=agent, context_cache_config=ContextCacheConfig()))

    return ae_client.runtimes.create(
        agent=app,
        config={
            "display_name": agent.name,
            "staging_bucket": BUCKET,
            # The agent's code is a local package, so it's uploaded with the agent
            "extra_packages": ["restaurant_agent"],
            # Pin the versions used here so the agent loads cleanly remotely
            "requirements": [
                f"google-cloud-aiplatform[adk,agent_engines]=={version('google-cloud-aiplatform')}",
                f"google-adk=={version('google-adk')}",
                f"pydantic=={version('pydantic')}",
                f"cloudpickle=={version('cloudpickle')}",
            ],
            "env_vars": {
                "GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY": "true",
                # `MODEL_NAME` is served from `global`, not the Agent Runtime region
                "GOOGLE_CLOUD_LOCATION": LOCATION,
                "MODEL_NAME": MODEL_NAME,
                "EVAL_DATE": EVAL_DATE,
            },
        },
    )


def run_cloud_evaluation(dataset, max_attempts=3, retry_delay_seconds=60, parallelism=None, **run_kwargs):
    """Runs a cloud evaluation run and retries the eval cases that failed.

    Items can fail when the evaluation service hits a rate limit (429) while querying
    the deployed agent, or on a transient judge model error. After each run, only the
    eval cases without results are evaluated again, after a pause that lets the
    per-minute quota reset. Returns the merged results of all attempts.

    Args:
        parallelism: Optional. How many eval cases the service runs against the deployed agent at
            the same time. Lower values keep the run under the "Query Reasoning Engine requests
            per minute" quota.
    """
    # Lets the service use `global` models (such as the judge model) that aren't served in the
    # Agent Runtime region
    config = {"allow_cross_region_model": True}
    if parallelism:
        # The service supports `parallelism` for the inference step, but `create_evaluation_run`
        # has no parameter for it, so it is added to the request body
        agent_name = run_kwargs["agent_info"].name
        config["http_options"] = {"extra_body": {"inferenceConfigs": {agent_name: {"parallelism": parallelism}}}}

    experiment_name = f"{run_kwargs['agent_info'].name} {time.strftime('%Y-%m-%d %H:%M')}"
    pending_df = dataset.eval_dataset_df.reset_index(drop=True)
    case_results, scored_rows, metadata = [], [], None

    for attempt in range(1, max_attempts + 1):
        print(f"Attempt {attempt}: evaluating {len(pending_df)} eval case(s)", flush=True)
        # The console's agent evaluation pages need two labels on the experiment, which the SDK
        # doesn't add: the agent ID lists it, and the evaluation set name (added below) shows its
        # results. They only show an experiment's latest run, so each attempt gets its own experiment.
        labels = {"vertex-ai-evaluation-agent-engine-id": run_kwargs["agent"].split("/")[-1]}
        experiment = ae_client.evals.create_evaluation_experiment(
            display_name=f"{experiment_name} attempt {attempt}", labels=labels
        )
        # If the connection drops after the service received the request, this can start a
        # second identical run: harmless, the first one is simply not used
        eval_run = retry_on_disconnect(
            lambda: ae_client.evals.create_evaluation_run(
                dataset=types.EvaluationDataset(eval_dataset_df=pending_df),
                evaluation_experiment=experiment.name,
                config=config,
                **run_kwargs,
            )
        )
        # The evaluation set only exists once the run is created
        labels["vertex-ai-evaluation-set-name"] = eval_run.data_source.evaluation_set
        ae_client.evals.update_evaluation_experiment(
            name=experiment.name, config={"labels": labels, "update_mask": "labels"}
        )
        result = wait_for_run(eval_run).evaluation_item_results

        scored_df = result.evaluation_dataset[0].eval_dataset_df if result else None
        print(f"Attempt {attempt}: {0 if scored_df is None else len(scored_df)} of {len(pending_df)} eval case(s) scored", flush=True)
        if scored_df is not None and len(scored_df):
            metadata = metadata or result.metadata
            case_results += result.eval_case_results
            scored_rows.append(scored_df)
            scored_prompts = set(scored_df["starting_prompt"].str.strip())
            pending_df = pending_df[
                ~pending_df["starting_prompt"].str.strip().isin(scored_prompts)
            ].reset_index(drop=True)

        if pending_df.empty:
            break
        if attempt < max_attempts:
            print(f"{len(pending_df)} eval case(s) failed. Retrying in {retry_delay_seconds} seconds...", flush=True)
            time.sleep(retry_delay_seconds)

    if not pending_df.empty:
        print(f"{len(pending_df)} eval case(s) still failed after {max_attempts} attempts.")
    if not scored_rows:
        raise RuntimeError("No eval case could be evaluated. Check the evaluation run errors above.")

    # The service returns the eval cases in any order: number them as in the eval dataset, so that
    # eval case N is the same conversation in the local and the cloud results
    case_numbers = {prompt.strip(): case for case, prompt in dataset.eval_dataset_df["starting_prompt"].items()}
    merged_df = pd.concat(scored_rows, ignore_index=True)
    merged_df.index = [case_numbers[prompt.strip()] for prompt in merged_df["starting_prompt"]]
    for case_result, case in zip(case_results, merged_df.index):
        case_result.eval_case_index = case
    merged_df = merged_df.sort_index()
    candidate = metadata.candidate_names[0] if metadata and metadata.candidate_names else None
    return types.EvaluationResult(
        eval_case_results=case_results,
        evaluation_dataset=[types.EvaluationDataset(eval_dataset_df=merged_df, candidate_name=candidate)],
        metadata=metadata,
    )
