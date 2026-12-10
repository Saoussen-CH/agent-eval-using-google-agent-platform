"""Step 1 · Define eval cases: generates the eval cases once and freezes them in data/eval_cases.json.

Run: uv run python prepare_data.py
"""
import json
from itertools import zip_longest

import pandas as pd
from agentplatform import types

from evaluation.config import DATA_DIR, EVAL_CASE_COUNT, MODEL_NAME, client
from evaluation.reports import EVAL_CASES_FILE
from restaurant_agent.agent import RESTAURANT_ENVIRONMENT_DATA, build_restaurant_agent, today

BATCH_SIZE = 5

if EVAL_CASES_FILE.exists():
    raise SystemExit(f"{EVAL_CASES_FILE.name} already exists. Replacing it makes older results incomparable: delete it first if you mean to.")

cuisines_by_city = {}
for restaurant in json.loads(RESTAURANT_ENVIRONMENT_DATA):
    cuisines_by_city.setdefault(restaurant["city"], set()).add(restaurant["cuisine"])
cuisines_text = "; ".join(f"{city}: {', '.join(sorted(c))}" for city, c in cuisines_by_city.items())

# One opening request per eval case, taking the cities in turn: the same request twice tests the same thing twice
requests_by_city = [[f"{cuisine} in {city}" for cuisine in sorted(cuisines)] for city, cuisines in cuisines_by_city.items()]
requests = [request for turn in zip_longest(*requests_by_city) for request in turn if request]
openings = [requests[case % len(requests)] for case in range(EVAL_CASE_COUNT)]

# The service generates scenarios in batches, and batches with the same instruction repeat each other:
# each batch gets its own opening requests
agent_info = types.evals.AgentInfo.load_from_agent(agent=build_restaurant_agent())
batches = []
for start in range(0, EVAL_CASE_COUNT, BATCH_SIZE):
    batch_openings = openings[start:start + BATCH_SIZE]
    # TODO 3 - Generate the eval cases from the agent's instructions and tools
    generated = client.evals.generate_conversation_scenarios(
        agent_info=agent_info,
        config={
            "model_name": MODEL_NAME,
            "count": len(batch_openings),
            "generation_instruction": (
                "Generate scenarios where the user books a restaurant table and then changes their plans. Mix three kinds of change: "
                "a different time, a different party size, and switching to a different restaurant or cuisine. "
                f"Start one scenario with each of these requests: {'; '.join(batch_openings)}. Every request must be possible: "
                f"only ask for these cities and cuisines ({cuisines_text}), within each restaurant's opening hours and maximum party size. "
                "If the requested time is fully booked, the user accepts one of the alternatives the agent offers."
            ),
            # The same date as the agent, so "tomorrow" means the same day to the simulated user and the agent
            "environment_context": f"Today is {today()}. I am located in San Francisco. Available cuisines by city: {cuisines_text}. Some times are fully booked.",
            # The restaurants that exist, so eval cases only ask for what the agent can find
            "environment_data": RESTAURANT_ENVIRONMENT_DATA,
        },
    )
    # END TODO 3
    # The eval cases also have a short title, which the dataframe leaves out
    titles = [case.user_scenario.test_case_title for case in generated.eval_cases]
    batches.append(generated.eval_dataset_df.assign(test_case_title=titles))

eval_cases = pd.concat(batches, ignore_index=True)[["test_case_title", "starting_prompt", "conversation_plan"]]
DATA_DIR.mkdir(exist_ok=True)
eval_cases.to_json(EVAL_CASES_FILE, orient="records", indent=2)
print(f"Generated {len(eval_cases)} eval cases and froze them in data/{EVAL_CASES_FILE.name}\n")
for case, row in eval_cases.iterrows():
    print(f"{case}: {row['test_case_title']}\n   {row['starting_prompt'][:90]}")


def opening_request(prompt):
    """The city and cuisine a starting prompt asks for: the first of each it names."""
    def first(names):
        found = [(prompt.find(name), name) for name in names if name in prompt]
        return min(found)[1] if found else None
    city = first(cuisines_by_city)
    return city, first(cuisines_by_city.get(city, []))


# Two eval cases with the same opening request test the same thing twice, and count twice in every mean
cases_by_request = {}
for case, row in eval_cases.iterrows():
    cases_by_request.setdefault(opening_request(row["starting_prompt"]), []).append(case)
duplicates = {request: cases for request, cases in cases_by_request.items() if len(cases) > 1}
for (city, cuisine), cases in duplicates.items():
    print(f"\nWarning: eval cases {', '.join(map(str, cases))} start with the same request ({cuisine}, {city}).")
if duplicates:
    print(f"For more variety, delete data/{EVAL_CASES_FILE.name} and run prepare_data.py again.")
