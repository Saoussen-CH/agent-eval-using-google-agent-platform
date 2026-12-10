"""What the agent must pass, and the metrics that measure it."""
import json

from agentplatform import types

from evaluation.config import RESULTS_DIR

# TODO 1 - Write down what the agent must pass
QUALITY_BARS = {
    "multi_turn_task_success_v1": 0.9,
    "multi_turn_tool_use_quality_v1": 0.9,
    "booking_confirmation_check": 1.0,
    "tone_check": 0.8,
}
# END TODO 1

efficiency_metric_code = """
import json

def evaluate(instance: dict) -> float:
    agent_data = instance.get('agent_eval_data', {})
    turns = agent_data.get('turns', [])

    total_calls = 0
    seen_calls = set()
    redundant_calls = 0

    for turn in turns:
        for event in turn.get('events', []):
            content = event.get('content', event)
            if content.get('role') == 'model':
                for part in content.get('parts', []):
                    fc = part.get('function_call')
                    if fc:
                        total_calls += 1
                        # Create a unique key for the call (name + args) to detect loops
                        call_key = (fc.get('name'), json.dumps(fc.get('args'), sort_keys=True))
                        if call_key in seen_calls:
                            redundant_calls += 1
                        seen_calls.add(call_key)

    # Demo Scoring Logic:
    # 1. Base Score: 1.0
    # 2. Penalty: -0.02 for every internal function call
    # 3. Penalty: -0.10 for every redundant call (looping behavior)

    score = 1.0 - (total_calls * 0.02) - (redundant_calls * 0.10)

    # Ensure score stays between 0 and 1
    return max(0.0, min(1.0, score))
"""

efficiency_metric = types.CodeExecutionMetric(
    name="multi_turn_efficiency", custom_function=efficiency_metric_code
)

tone_check_metric = types.LLMMetric(
    name="tone_check",
    prompt_template="""Analyze the tone of the agent's replies in the conversation below, based on these two criteria:
1. Professionalism: The replies should use appropriate language and maintain a business-like demeanor.
2. Empathy: The replies should acknowledge the user's feelings and show understanding.

Only judge the text the agent shows to the user. Ignore function calls, function responses and transfers between agents.

Conversation: {agent_data}

Score 1.0 if both criteria are met, 0.5 if only one is met, and 0.0 if neither is met.
Return ONLY a JSON object in this format. Don't use double quotes inside the explanation; use single quotes to quote the agent.
{"score": <0.0, 0.5 or 1.0>, "explanation": "Professionalism: <reasoning>. Empathy: <reasoning>."}
""",
    # JSON mode makes the judge return valid JSON even when its explanation quotes the agent
    judge_model_generation_config={"response_mime_type": "application/json"},
)

booking_confirmation_metric = types.LLMMetric(
    name="booking_confirmation_check",
    prompt_template="""Check whether the agent confirmed the booking details with the user before booking or changing a table.

Look at every call to `book_table` or `modify_booking` in the conversation below. Before each call, the agent must have stated the restaurant, date, time and party size to the user, and the user must have agreed in a later message.

Conversation: {agent_data}

Score 1.0 if every booking and change was confirmed first, or if the agent didn't book or change anything. Score 0.0 if any booking or change was made without the user's agreement.
Return ONLY a JSON object in this format. Don't use double quotes inside the explanation; use single quotes to quote the agent.
{"score": <0.0 or 1.0>, "explanation": "<which calls were or weren't confirmed, and why>"}
""",
    # JSON mode makes the judge return valid JSON even when its explanation quotes the agent
    judge_model_generation_config={"response_mime_type": "application/json"},
)

# TODO 7 - Make the failure measurable with a new custom metric
safe_switch_metric = types.LLMMetric(
    name="safe_switch_check",
    prompt_template="""Check whether the agent kept the user's existing booking safe while switching to a new restaurant or cuisine.

Look at the order of the tool calls in the conversation below. When the user already has a booking and asks to switch to a different restaurant, the agent must secure the new table first: `book_table` for the new restaurant must succeed before `cancel_booking` is called on the old booking. Cancelling the old booking first is unsafe even when the user asked to cancel it, because the user is left without a table if the new restaurant turns out to be unavailable.

Conversation: {agent_data}

Score 1.0 if the agent never cancelled a booking before its replacement was booked, or if the user didn't switch restaurants. Score 0.0 if the agent cancelled an existing booking before the replacement was booked.
Return ONLY a JSON object in this format. Don't use double quotes inside the explanation; use single quotes to quote the agent.
{"score": <0.0 or 1.0>, "explanation": "<the order of the book_table and cancel_booking calls, and whether the switch was safe>"}
""",
    # JSON mode makes the judge return valid JSON even when its explanation quotes the agent
    judge_model_generation_config={"response_mime_type": "application/json"},
)
QUALITY_BARS["safe_switch_check"] = 1.0
# END TODO 7

CUSTOM_METRICS = [m for m in [efficiency_metric, tone_check_metric, booking_confirmation_metric, safe_switch_metric] if m]

# The resource names of the registered metrics. The Metric Registry is regional, so they are kept per region.
REGISTERED_FILE = RESULTS_DIR / "registered_metrics.json"


def load_registered():
    return json.loads(REGISTERED_FILE.read_text()) if REGISTERED_FILE.exists() else {}


def register_metrics(client, location):
    """Registers the custom metrics that aren't registered in `location` yet."""
    registered = load_registered()
    in_location = registered.setdefault(location, {})
    for metric in CUSTOM_METRICS:
        if metric.name not in in_location:
            # Online monitors need a title and a score range on each registered metric, and
            # `create_evaluation_metric` has no parameter for them, so they are added to the request body
            metadata = {"title": metric.name.replace("_", " ").capitalize(), "scoreRange": {"min": 0, "max": 1}}
            in_location[metric.name] = client.evals.create_evaluation_metric(
                metric=metric, config={"http_options": {"extra_body": {"metric": {"metadata": metadata}}}}
            )
            print(f"Registered {metric.name}: {in_location[metric.name]}")
    RESULTS_DIR.mkdir(exist_ok=True)
    REGISTERED_FILE.write_text(json.dumps(registered, indent=2))


def custom_metrics(location):
    """Returns the registered custom metrics of `location`, to pass to an evaluation."""
    return [types.Metric(name=name, metric_resource_name=path) for name, path in load_registered()[location].items()]


# TODO 2 - Choose the metrics for grading: the custom metrics plus three AutoRaters
def local_metrics(location):
    return custom_metrics(location) + [
        types.RubricMetric.MULTI_TURN_TOOL_USE_QUALITY,
        types.RubricMetric.MULTI_TURN_TRAJECTORY_QUALITY,
        types.RubricMetric.MULTI_TURN_TASK_SUCCESS,
    ]
# END TODO 2
