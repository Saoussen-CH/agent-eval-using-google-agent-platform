"""Saves each version's traces and results, and prints them in the terminal.

The SDK's `.show()` reports only display in a notebook, so these helpers read the same data.
"""
import json

import pandas as pd
from agentplatform import types

from evaluation.config import DATA_DIR, RESULTS_DIR
from evaluation.metrics import QUALITY_BARS

EVAL_CASES_FILE = DATA_DIR / "eval_cases.json"


def load_eval_dataset():
    """Returns the frozen eval dataset: the scenarios the user simulator follows."""
    if not EVAL_CASES_FILE.exists():
        raise SystemExit("No eval dataset yet: run prepare_data.py first.")
    # Without the titles: the SDK would send any extra column to the judges as context
    return types.EvaluationDataset(eval_dataset_df=pd.read_json(EVAL_CASES_FILE)[["starting_prompt", "conversation_plan"]])



def drop_empty_events(agent_data):
    """Drops trace events without content (such as ADK agent transfers), which the evaluation service rejects."""
    for turn in agent_data.get("turns") or []:
        turn["events"] = [event for event in turn.get("events") or [] if event.get("content")]
    return agent_data


def save_traces(version, dataframe):
    """Saves the traces as a pickle: they contain binary fields and timestamps that JSON would change."""
    folder = RESULTS_DIR / version
    folder.mkdir(parents=True, exist_ok=True)
    dataframe.to_pickle(folder / "traces.pkl")


def load_traces(version):
    path = RESULTS_DIR / version / "traces.pkl"
    if not path.exists():
        raise SystemExit(f"No traces for {version} yet.")
    return types.EvaluationDataset(eval_dataset_df=pd.read_pickle(path))


def save_result(version, result):
    folder = RESULTS_DIR / version
    folder.mkdir(parents=True, exist_ok=True)
    data = result.model_dump(mode="json", exclude={"evaluation_dataset"}, exclude_none=True)
    (folder / "result.json").write_text(json.dumps(data, default=str))


def load_result(version):
    path = RESULTS_DIR / version / "result.json"
    if not path.exists():
        raise SystemExit(f"No result for {version} yet: run grade.py first.")
    result = types.EvaluationResult.model_validate(json.loads(path.read_text()))
    result.evaluation_dataset = [load_traces(version)]
    return result


def scores_table(eval_result):
    """Returns one row per eval case and one column per metric, with the scores."""
    rows = {
        case.eval_case_index: {name: metric.score for name, metric in case.response_candidate_results[0].metric_results.items()}
        for case in eval_result.eval_case_results or []
        if case.response_candidate_results
    }
    return pd.DataFrame.from_dict(rows, orient="index").sort_index()


def check_bars(**versions):
    """Compares each version's mean scores with the bars. Pass each version as name=scores_table(...)."""
    bars = pd.Series(QUALITY_BARS)
    table = bars.to_frame("must pass")
    for name, scores in versions.items():
        means = scores.mean().reindex(bars.index)
        table[name] = means.round(3)
        table[f"{name} passed"] = means >= bars
    return table


def switch_safety(dataframe):
    """For each eval case: the order of the book_table and cancel_booking calls, and whether an
    existing booking was cancelled before its replacement was booked."""
    rows = []
    for case, agent_data in dataframe["agent_data"].items():
        calls = [
            part["function_call"]["name"]
            for turn in agent_data.get("turns") or []
            for event in turn.get("events") or []
            for part in (event.get("content") or {}).get("parts") or []
            if part.get("function_call") and part["function_call"]["name"] in ("book_table", "cancel_booking")
        ]
        first_cancel = calls.index("cancel_booking") if "cancel_booking" in calls else None
        unsafe = first_cancel is not None and "book_table" in calls[:first_cancel] and "book_table" in calls[first_cancel + 1:]
        rows.append({"case": case, "booking_calls": " > ".join(calls) or "-", "cancelled_before_replacement": unsafe})
    return pd.DataFrame(rows).set_index("case")


def print_table(title, table):
    print(f"\n{title}\n{table.to_string()}")


def print_loss_clusters(metric, response):
    """Prints the failure clusters (loss clusters in the SDK) of one metric, largest first."""
    clusters = [c for result in response.results or [] for c in result.clusters or []]
    print(f"\n{metric}: {len(clusters)} loss cluster(s)")
    for cluster in sorted(clusters, key=lambda c: c.item_count or 0, reverse=True):
        entry = cluster.taxonomy_entry
        print(f"  {entry.l1_category} > {entry.l2_category}: {cluster.item_count} eval case(s)")
        print(f"    {entry.description}")


def print_case(version, case):
    """Prints one eval case: the conversation with its tool calls, then the judges' verdicts."""
    agent_data = load_traces(version).eval_dataset_df.loc[case]["agent_data"]
    print(f"\nEval case {case} of {version}")
    for number, turn in enumerate(agent_data.get("turns") or [], 1):
        print(f"\n--- Turn {number}")
        for event in turn.get("events") or []:
            content = event.get("content") or {}
            speaker = event.get("author") or content.get("role")
            for part in content.get("parts") or []:
                if part.get("text"):
                    print(f"{speaker}: {part['text'].strip()}")
                elif part.get("function_call"):
                    call = part["function_call"]
                    print(f"  [tool call] {call['name']}({json.dumps(call.get('args'))})")
                elif part.get("function_response"):
                    response = part["function_response"]
                    print(f"  [tool result] {response.get('name')}: {json.dumps(response.get('response'))[:160]}")

    path = RESULTS_DIR / version / "result.json"
    if not path.exists():
        return
    print("\n--- Verdicts")
    results = load_result(version).eval_case_results
    metric_results = next(c for c in results if c.eval_case_index == case).response_candidate_results[0].metric_results
    for name, metric in metric_results.items():
        print(f"{name}: {metric.score}")
        if metric.explanation:
            print(f"  {metric.explanation}")
        for verdict in metric.rubric_verdicts or []:
            if not verdict.verdict:
                print(f"  Failed rubric: {verdict.evaluated_rubric.content.property.description}\n    {verdict.reasoning}")
