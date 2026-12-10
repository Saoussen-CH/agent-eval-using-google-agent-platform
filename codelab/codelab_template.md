id: agent-eval-using-google-agent-platform
summary: Evaluate and improve a multi-agent ADK restaurant booking agent with agent evaluation in Google Agent Platform, from Cloud Shell: generate scenarios and simulate multi-turn users, grade with Multi-turn AutoRaters and custom metrics, find failure clusters with Automatic Loss Analysis, triage the root cause, fix one thing, compare with the baseline, investigate regressions, ship to Agent Runtime, and monitor the deployed agent with an online monitor.
status: Draft
authors: Saoussen Chaabnia
categories: AI, Google Cloud, ADK
tags: web
feedback link: https://github.com/googlecodelabs/feedback/issues/new?title=[agent-eval-using-google-agent-platform]
analytics account: UA-52746336-1
keywords: docType:Codelab, category:Cloud, category:AI

---

# Agent Evaluation Using Google Agent Platform: Evaluate and Improve a Multi-Agent ADK Agent

## Overview

Duration: 05:00

Evaluating an agent once tells you how good it is. Evaluating it **in a loop** is how you make it better. **Agent evaluation** in Google Agent Platform, built on the Gen AI evaluation service, organizes this loop as the **Quality Flywheel**.

In this codelab you run this loop end to end from Cloud Shell on a **restaurant booking agent** built with the Agent Development Kit (ADK), the way an AI engineer would on a real project: measure the agent, find its most problematic failure, prove the cause, fix one thing, and check that the fix helped without breaking anything else.

### What you'll build

A multi-agent restaurant concierge, and the evaluation loop around it:

```text
restaurant_concierge  (root agent: talks to the user, delegates)
├── discovery_specialist     search_restaurants · get_restaurant_details
└── reservation_specialist   check_availability · book_table · modify_booking · cancel_booking
```

Users change their plans: a different time, a different party size, a different restaurant. You will find out how the agent handles those changes, discover a failure that no metric reports, make it measurable, fix it and ship the fixed version.

### What you'll learn

**The evaluation loop**
- The five steps of a turn: **Define eval cases → Run inference → Compute metrics → Conduct analysis → Optimize**
- How rapid evaluation (development), test case evaluation (every version) and online monitoring (production) fit together
- The golden rule: **the optimizer never grades its own work**

**Agent evaluation with the Agent Platform SDK**
- Generate **eval cases** (starting prompt + conversation plan) and freeze them as an eval dataset
- Simulate multi-turn conversations with the **user simulator**
- Grade with **AutoRaters** (adaptive rubrics) and **custom metrics** registered in the **Metric Registry**
- Find **failure clusters** with **Automatic Loss Analysis**
- Compare a new version with the **baseline** and investigate regressions

**The AI engineer's job at each step**
- Define what the agent must pass before running anything
- Triage from failure clusters down to traces, and tell agent failures from test and judge issues
- Turn a failure into a metric before fixing it
- Decide whether to ship or iterate

**Deployment and monitoring**
- Deploy the agent to **Agent Runtime** with the telemetry that online monitors need, and grade the deployed agent with a cloud evaluation run
- Monitor the deployed agent with an **online monitor** that grades its conversations with the same registered metrics, and alert on quality drops
- *(Optional)* Let **ADK optimize** (GEPA) propose the next instruction

### What you'll need

- A Google Cloud project with billing enabled
- Basic Python familiarity
- No evaluation experience required

> aside negative
>
> **Cost and time:** the full run calls Gemini for the agent, the user simulator and the judges, and deploys one agent to Agent Runtime. In our test, generating and grading the two versions took about 30 minutes, deployment 3 minutes and the cloud evaluation 25 minutes. A cloud evaluation can take over an hour when the service is busy. Delete the online monitor, the alert policy and the deployed agent at the end (see **Clean Up**).

---

## The Quality Flywheel

Duration: 05:00

The Quality Flywheel is a continuous cycle of evaluation, analysis and optimization: evaluate the agent, analyze the results to find clusters of failures, and optimize the agent to address them. With the Agent Platform SDK, one turn of the cycle has five steps:

![The Quality Flywheel: five steps, repeated on the same eval dataset](diagrams/flywheel.png)

| Step | What happens | In this codelab |
|---|---|---|
| **1 · Define eval cases** | Generate multi-turn eval cases with **User Simulation**, or build them from real traces and hand-written cases | `generate_conversation_scenarios`, frozen in Cloud Storage |
| **2 · Run inference** | Run the agent over the eval cases and capture its **traces** | `run_inference` with the user simulator |
| **3 · Compute metrics** | Score the traces | Multi-turn AutoRaters + custom metrics from the Metric Registry |
| **4 · Conduct analysis** | Group the failures into **failure clusters**, then triage them to a root cause | `generate_loss_clusters`, then trace triage |
| **5 · Optimize** | Make one targeted fix, then repeat steps 2 to 5 and compare with the baseline | One sentence in an instruction. *(Optional)* ADK optimize proposes one for you |

Each new version of the agent is one more turn, on the same eval dataset. Agent evaluation names three evaluation types, and this codelab uses all three:

| Evaluation type | Use | In this codelab |
|---|---|---|
| **Rapid Evaluation** | Testing new agent logic or model changes | Grading v1 and v2 locally, in turns 1 and 2 |
| **Test Case Evaluation** | Regression testing against a specific dataset | Re-running the frozen eval dataset on every version, and on the deployed agent |
| **Online Monitoring** | Tracking the quality of a production deployment | An online monitor on the deployed agent, in **Monitor in Production** |

> aside positive
>
> **The golden rule: the optimizer never grades its own work.** Whatever proposes a fix (you, a coding agent or ADK optimize), the evaluation service grades it against the baseline. A proposer that grades itself learns to game the metric.

### Terminology

| Term | Meaning |
|---|---|
| **Eval case** | One test: a **starting prompt** (the user's first message) and a **conversation plan** (hidden instructions for the simulated user) |
| **Eval dataset** | The set of eval cases. Frozen, so every version is graded on the same cases |
| **User simulator** | An LLM that plays the user and follows the conversation plan |
| **Trace** | The factual record of one conversation: messages, tool calls and tool results |
| **AutoRater** | A Google-managed judge metric. The multi-turn AutoRaters write **adaptive rubrics** for each conversation; the score is the share of rubrics that passed |
| **Custom metric** | Your own judge prompt (custom LLM metric) or Python function (custom code metric) |
| **Metric Registry** | Where metric definitions are registered, so evaluations and online monitors reuse the same definition. It's regional: this codelab registers the custom metrics in `global` and again in the Agent Runtime region |
| **Automatic Loss Analysis** | Classifies each failure into a **loss pattern** from Google's two **taxonomies** and groups them into **failure clusters** (the SDK calls them loss clusters: `generate_loss_clusters`) |
| **Baseline** | The version every change is compared with |
| **Session** | A whole multi-turn conversation: all the traces with the same conversation ID |
| **Online monitor** | Grades sampled traces or sessions of a deployed agent on a schedule, with metrics from the Metric Registry |

---

## Set Up Your Environment

Duration: 10:00

For this codelab, you'll use **Cloud Shell**, a browser-based Linux environment with `gcloud`, `git` and Python ready to use.

Click **Activate Cloud Shell** in the top-right toolbar of the [Google Cloud console](https://console.cloud.google.com/). The first time, click **Authorize** to let Cloud Shell call Google Cloud APIs.

> aside negative
>
> **Stay connected.** Cloud Shell disconnects after 20 minutes of inactivity, and some scripts here run for longer without printing much. Keep the tab active. If it disconnects, reconnect, `cd ~/agent-eval-using-google-agent-platform/starter`, and run the script again.

### Configure your project

```bash
gcloud config set project YOUR_PROJECT_ID
export PROJECT_ID=$(gcloud config get-value project)
echo "Project: $PROJECT_ID"
```

### Enable the required APIs

```bash
gcloud services enable \
    aiplatform.googleapis.com \
    storage.googleapis.com \
    cloudresourcemanager.googleapis.com \
    logging.googleapis.com \
    cloudtrace.googleapis.com
```

### Set up Application Default Credentials

The Python scripts call Google Cloud with Application Default Credentials, which are separate from the `gcloud` login. Run this once, and follow the link to confirm:

```bash
gcloud auth application-default login
```

### Create a Cloud Storage bucket

The bucket holds the Agent Runtime staging files and the evaluation results. Agent Runtime needs it in the region it deploys to:

```bash
export BUCKET="gs://${PROJECT_ID}-agent-flywheel"
gcloud storage buckets create $BUCKET --location=us-central1
```

### Get the starter code

```bash
git clone https://github.com/Saoussen-CH/agent-eval-using-google-agent-platform.git ~/agent-eval-using-google-agent-platform
cd ~/agent-eval-using-google-agent-platform/starter
```

The project is complete except for nine numbered `# TODO`s, where you write the evaluation steps. The agent, the deployment code and the terminal reports are ready to use.

### Install the dependencies

The project uses [uv](https://docs.astral.sh/uv/). Install it if it's missing, then install the dependencies:

```bash
command -v uv || curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.local/bin/env 2>/dev/null
uv sync
```

`uv sync` installs the Agent Platform SDK (`google-cloud-aiplatform`), ADK and Agent Runtime support into `.venv`, with the versions in `uv.lock`. It uses about 600 MB of your Cloud Shell disk.

### Configure the settings

```bash
cp .env.example .env
sed -i "s|GOOGLE_CLOUD_PROJECT=your-project-id|GOOGLE_CLOUD_PROJECT=$PROJECT_ID|" .env
sed -i "s|BUCKET=gs://your-project-id-agent-flywheel|BUCKET=$BUCKET|" .env
```

Open the file to review the settings:

```bash
cloudshell edit .env
```

| Setting | Value |
|---|---|
| `GOOGLE_CLOUD_LOCATION` | `global`: the endpoint that serves `MODEL_NAME` |
| `AGENT_RUNTIME_LOCATION` | `us-central1`: Agent Runtime can't be deployed to `global` |
| `MODEL_NAME` | `gemini-4-argon`: used by the agent, eval case generation and the local user simulator. If your project doesn't list it, use another Gemini model served from `global` |
| `EVAL_CASE_COUNT` | Number of eval cases (10) |
| `EVAL_DATE` | The agent's "today". A fixed date keeps the dates in the frozen eval cases valid on any day you run them |
| `CLOUD_INFERENCE_PARALLELISM` | Conversations the cloud evaluation runs at once against the deployed agent |
| `AGENT_RESOURCE_NAME` | Leave it empty: `deploy.py` fills it in |

---

## Explore the Project

Duration: 03:00

Each step of the loop is one script, and each script saves its results for the next one:

```text
starter/
├── restaurant_agent/
│   └── agent.py            The agent: tools, instructions and versions
├── flywheel/
│   ├── config.py           Settings from .env, and the SDK clients
│   ├── metrics.py          What the agent must pass, and the metrics
│   ├── reports.py          Saves results and prints them in the terminal
│   └── cloud.py            Deployment, cloud evaluation runs and online monitors
├── register_metrics.py     Registers the custom metrics
├── prepare_data.py         Step 1 · Define eval cases
├── generate_traces.py      Step 2 · Run inference
├── grade.py                Step 3 · Compute metrics
├── analyze_failures.py     Step 4 · Conduct analysis: failure clusters
├── show_case.py            Step 4 · Conduct analysis: read one eval case
├── check_switches.py       Step 4 · Conduct analysis: booking call order
├── compare.py              Compare a version with the baseline
├── deploy.py               Deploy to Agent Runtime
├── cloud_evaluate.py       Evaluate the deployed agent
├── monitor.py              Online monitor for the deployed agent
├── alert_policy.yaml       Quality alert on the monitor's scores
├── optimize.py             Optional: ADK optimize
└── cleanup.py              Delete the online monitor and the deployed agent
```

Scripts share their results through two folders: `data/` holds the frozen eval dataset, and `results/` holds each version's traces and scores. You run everything the same way, for example `uv run python grade.py --version v1`.

The evaluation steps run on the Agent Platform SDK: `generate_conversation_scenarios`, `run_inference`, `evaluate`, `generate_loss_clusters`, `create_evaluation_metric` and `create_evaluation_run`. Helpers are only added where the SDK alone isn't enough:

| Helper | Where | Why it's needed |
|---|---|---|
| `register_metrics` | `flywheel/metrics.py` | Online monitors need a title and a score range on every registered metric, and `create_evaluation_metric` has no parameter for them |
| `save_traces`, `save_result` | `flywheel/reports.py` | Each script is a separate process, so results must be saved for the next one |
| `print_case`, `print_loss_clusters` | `flywheel/reports.py` | The SDK's `.show()` reports only display in a notebook, so these print the same data in the terminal |
| `scores_table`, `check_bars` | `flywheel/reports.py` | An evaluation result has no table export. Triage and comparisons need every eval case's scores side by side |
| `drop_empty_events` | `flywheel/reports.py` | ADK writes agent transfers as events without content, and the evaluation service rejects them |
| `retry_on_disconnect` | `flywheel/cloud.py` | The SDK's retries don't cover a dropped connection (`Server disconnected without sending a response`), which can happen during a long cloud evaluation |
| `wait_for_run` | `flywheel/cloud.py` | `create_evaluation_run` returns immediately, and the SDK has no call that waits for the run |
| `run_cloud_evaluation` | `flywheel/cloud.py` | Evaluation runs have no retry setting, so this re-runs only the eval cases that failed. It also passes a `parallelism` limit, which `create_evaluation_run` has no parameter for, and creates a labelled experiment for each attempt so the console lists the evaluation on the agent's pages and shows its results |
| `create_online_monitor` | `flywheel/cloud.py` | The SDK has no call for online monitors, so this calls the Agent Platform `onlineEvaluators` API |
| `monitor_scores` | `flywheel/cloud.py` | Online monitors write their scores to Cloud Monitoring as distributions from 0 to 100, so this reads them and compares each metric's mean with its bar |

---

## Understand the Agent

Duration: 05:00

Open the agent:

```bash
cloudshell edit restaurant_agent/agent.py
```

It's a restaurant concierge that delegates to two specialists, working on an in-memory database of 15 restaurants in San Francisco, New York and Chicago. Some time slots are fully booked, so the agent has to offer alternatives.

### Instructions are constants

Each new version of the agent changes one instruction, so a comparison with the baseline shows the effect of that change alone:

{{def:restaurant_agent/agent.py:ROOT_INSTRUCTION,DISCOVERY_INSTRUCTION,RESERVATION_INSTRUCTION}}

### Bookings live in the session state

Tools read and write bookings through `tool_context.state`, not a Python variable. Session state is saved with the conversation, so a booking made in one turn can be changed in a later turn, even when the deployed agent serves the turns from different processes:

{{def:restaurant_agent/agent.py:_get_bookings,_save_bookings}}

> aside negative
>
> **A failure only the deployed agent showed:** the first version of this agent kept bookings in a module-level dictionary. It worked locally and lost bookings on Agent Runtime, where the cloud evaluation's traces showed `Booking not found`. Local and deployed evaluations catch different failures.

> aside positive
>
> **AI engineer's job:** decide where each behavior lives. Business rules ("confirm before booking") go in the instruction of the agent that acts on them; facts go in tools; anything that must survive across turns goes in session state.

---

## Define What the Agent Must Pass

Duration: 03:00

Start with the decision the evaluation has to support: is this version good enough to ship? Before choosing any metric, write down what the agent must do and how good is good enough. The eval cases are then designed to test each requirement:

| Requirement | Must pass | Tested by |
|---|---|---|
| The user gets the booking they asked for | At least 0.9 | Changes of time, party size and restaurant |
| The agent uses the right tools with the right parameters | At least 0.9 | Every eval case |
| The agent confirms before booking or changing a table | 1.0 | Every booking and change |
| Replies are professional and empathetic | At least 0.8 | Every eval case |

A bar applies to a metric's mean over the eval dataset. These bars are examples: set yours with the people who own the product, and set them before you see the scores, because a bar chosen after the results only confirms them.

**Requirements evolve.** This is the starting list. When reading the traces reveals a failure that no requirement covers, you add one, as the first turn does below.

---

## Choose the Metrics

Duration: 12:00

Step 3 (Compute metrics) turns every trace into scores you can compare between versions. Each requirement needs a metric that measures it, and two more metrics help diagnose failures:

| Requirement | Metric | Type | Bar |
|---|---|---|---|
| The user gets the booking they asked for | `MULTI_TURN_TASK_SUCCESS` | AutoRater, adaptive rubric | 0.9 |
| The agent uses the right tools with the right parameters | `MULTI_TURN_TOOL_USE_QUALITY` | AutoRater, adaptive rubric | 0.9 |
| The agent confirms before booking or changing a table | `booking_confirmation_check` | Custom LLM metric | 1.0 |
| Replies are professional and empathetic | `tone_check` | Custom LLM metric | 0.8 |
| *Diagnosis:* was the sequence of steps logical? | `MULTI_TURN_TRAJECTORY_QUALITY` | AutoRater, adaptive rubric | None |
| *Diagnosis:* did the agent waste steps? | `multi_turn_efficiency` | Custom code metric | None |

The two diagnosis metrics have no bar: they help explain a failure, and they don't decide a release. The rule of thumb for custom metrics: **assert what's deterministic in code, judge what needs judgment.**

### The custom metrics

`flywheel/metrics.py` already defines the three custom metrics. The efficiency metric is a Python function: it starts at 1.0, subtracts 0.02 for every tool call and 0.10 for every call repeated with identical arguments. The other two are LLM judges, which read the whole conversation (`{agent_data}`) and return a JSON object with a `score` and an `explanation`:

{{def:flywheel/metrics.py:tone_check_metric}}

> aside positive
>
> **JSON mode keeps judges parseable.** `response_mime_type: application/json` makes the judge return valid JSON even when its explanation quotes the agent. The prompts also ask the judge not to use double quotes inside the explanation.

### TODO 1 - Write down what the agent must pass

```bash
cloudshell edit flywheel/metrics.py
```

Find **TODO 1** and replace the placeholder with the bars from the table. The keys are the metric names the scores use:

{{todo:1}}

`check_bars` in `flywheel/reports.py` compares a version's mean scores with these bars after each grading.

### TODO 2 - Choose the metrics for grading

In the same file, find **TODO 2** and return the custom metrics plus the three multi-turn AutoRaters:

{{todo:2}}

These are the three **multi-turn agent metrics**: they read the whole conversation. The single-turn agent metrics (`FINAL_RESPONSE_QUALITY`, `TOOL_USE_QUALITY`, `HALLUCINATION` and `SAFETY`) grade one prompt and one response, so they don't fit conversations where the user changes plans across turns.

### Register the custom metrics

The **Metric Registry** stores metric definitions, so evaluations and online monitors reuse the same definition. Register the three custom metrics. Each one is registered with a title and a score range from 0 to 1, which online monitors need:

```bash
uv run python register_metrics.py
```

{{log:01_register}}

The resource names are saved in `results/registered_metrics.json`, and running the script again only registers metrics that are new.

---

## Step 1 · Define Eval Cases

Duration: 08:00

A new agent has no production traces to test against: the **cold start**. `generate_conversation_scenarios` generates eval cases from the agent's instructions and tools. They are designed from the requirements, and two rules make them useful:

- **Freeze them.** The eval cases are generated once and saved to `data/eval_cases.json`, each with a short title. Every later turn re-runs the same cases, so a score change comes from the agent, not from a different test.
- **Ground them in what exists.** `environment_data` lists the real restaurants, and the instruction lists the cuisines of each city. Without it, the generator invents requests the agent can't fulfil, and the evaluation blames the agent for them.
- **Make each one count.** Each eval case starts with a different city and cuisine. The service generates scenarios in batches of 5, and two batches with the same instruction repeat each other: case 5 becomes a copy of case 0 with small changes, and the repeated scenario counts twice in every mean score. So the script generates one batch at a time, and gives each batch its own opening requests. It warns when two eval cases still start with the same request.

### TODO 3 - Generate the eval cases

```bash
cloudshell edit prepare_data.py
```

{{todo:3}}

The instruction asks for the three kinds of change the requirements name, and lists the opening request of each scenario in the batch. Run it:

```bash
uv run python prepare_data.py
```

{{log:02_prepare}}

> aside negative
>
> **Your results will differ from ours.** Your project generates its own eval dataset, and the user simulator and the judges are LLMs. The results shown as "our test run" in the next steps come from one run of these scripts: your eval cases and scores will be different, but the way to read them is the same.

> aside positive
>
> **AI engineer's job:** read the eval cases before trusting the results. Open `data/eval_cases.json`. A dataset with impossible requests produces failures that no change to the agent can fix.

---

## Turn 1 · Steps 2 and 3: Run Inference and Compute Metrics

Duration: 25:00

### Step 2 · Run inference

`run_inference` runs the agent against every eval case, with the user simulator following the conversation plan for up to `max_turn` turns.

### TODO 4 - Generate the traces

```bash
cloudshell edit generate_traces.py
```

{{todo:4}}

A book-then-change conversation needs about 5 turns, because the agent confirms before every booking or change; `max_turn: 6` lets conversations finish. Run version `v1`, the baseline. This took between 4 and 13 minutes in our tests:

```bash
uv run python generate_traces.py --version v1
```

### Step 3 · Compute metrics

`evaluate` grades every trace with the metrics, and `dest` also saves the results to your bucket.

### TODO 5 - Grade the traces

```bash
cloudshell edit grade.py
```

{{todo:5}}

```bash
uv run python grade.py --version v1
```

The script prints each eval case's scores, then checks the requirements. In our test run:

{{log:04_grade_v1}}

---

## Turn 1 · Step 4: Conduct Analysis with Failure Clusters

Duration: 05:00

`generate_loss_clusters` classifies every failed rubric into a **loss pattern** from Google's taxonomy for that metric and groups the failures into **failure clusters**, ranked by the number of eval cases. It supports task success and tool use quality (one taxonomy each), and runs in the `global` region.

### TODO 6 - Generate the failure clusters

```bash
cloudshell edit analyze_failures.py
```

{{todo:6}}

```bash
uv run python analyze_failures.py --version v1
```

{{log:05_analyze_v1|Loss|loss cluster|Tool Calling|Task|^$}}

In our test run, v1 had four clusters of one eval case each, all from eval cases 0 and 6. In both, the time the user asked for was fully booked, and the rubrics expected it anyway, as you'll see next. The AutoRaters found almost nothing to cluster. That doesn't mean the agent has no problem. It means the problem, if there is one, isn't in what these metrics check.

---

## Turn 1 · Step 4: Triage to a Root Cause

Duration: 15:00

Failure clusters say *what kind* of failure happens. Triage finds *why*. This is the core of the AI engineer's work, and it follows Google's recommended triage workflow:

1. **Start with summary metrics** to find the lowest-scoring metrics. Look at every metric, including the custom ones: a custom metric can be the weakest area while the clusters look fine.
2. **Drill into per-case results** to find the eval cases that failed.
3. **Generate failure clusters** to find systemic loss patterns. You did this with TODO 6.
4. **Drill into traces** to find the exact turn or tool call where the failure happened. One trace suggests a cause; the same pattern in every failing case confirms it.
5. **Identify the root cause**: a prompt problem, a tool configuration problem or a data problem. The data includes the test itself: a rubric or an eval case can expect something impossible.
6. **Apply a targeted fix** to the instructions, the tool definitions or the few-shot examples. Pick the most problematic failure (frequency times impact), and fix one loss pattern per turn.

`grade.py` printed the summary metrics and the per-case results, and `analyze_failures.py` the failure clusters. For a deployed agent, the console shows the traces under **Agent Platform > Agents > Deployments**, in your agent's **Traces** tab. These traces were generated locally, so `show_case.py` prints them in the terminal.

### Read a failing eval case

`show_case.py` prints a conversation with its tool calls, then the judges' verdicts and any failed rubrics. Start with the lowest task success score, eval case 0 in our test run:

```bash
uv run python show_case.py --version v1 --case 0
```

The user asked to move a booking to 20:00, which is fully booked:

{{log:07_case|\[tool call\] check_availability.*20:00|\[tool result\] check_availability: .*fully booked|^multi_turn_tool_use|Failed rubric: The agent calls}}

The agent did the right thing: it checked, offered alternatives, and changed the booking to the time the user picked. The rubric still expected a change to 20:00. That's a test problem, not a user-facing failure.

### Follow the weakest metric

The AutoRaters are near perfect. Two metrics are lower, and they need different readings.

**`tone_check`** was below its bar in our test run (0.70): six eval cases scored 0.5. Read one of them:

```bash
uv run python show_case.py --version v1 --case 5
```

{{log:07_case_tone|^tone_check|Empathy:}}

The user said their meeting was running late, and the agent moved the booking without a word about it. The judge gave the same reason in every eval case that scored 0.5: when the user explains a change, v1 doesn't acknowledge it.

> aside negative
>
> **Your tone score may be different.** In our earlier runs, v1 scored 0.8 to 0.9 on tone and passed its bar. Two things vary between runs. Your eval cases are generated, and in this run more users gave a reason for their change. The judge is an LLM: grading the same v1 traces a second time moved eval case 7 from 0.5 to 1.0. Read the judge's explanation, not only the score.

**What we did about it:** nothing yet. A turn fixes one loss pattern, and the next section finds a more serious one. Empathy stays a lead for the next turn.

**Efficiency** (0.72 in our test run): eval cases 2, 4, 7 and 9 scored 0.52 to 0.54, against 0.82 to 0.84 for the others. Read one of them:

```bash
uv run python show_case.py --version v1 --case 2
```

These are the **restaurant switches**: the user books one restaurant, then switches to another. A switch genuinely needs more steps, and the efficiency metric counts the legitimate second hand-off as a loop. That's the cost of the task, not a bug.

> aside negative
>
> **Check consistency before you fix.** In an earlier run, our first guess, that hand-offs were routed through the concierge, came from a single trace. An experiment showed it happened only once, and fixing it changed nothing.

### Look at what all the switches have in common

The order of the booking calls tells a different story. No metric looks at that order yet, so `check_switches.py` reads it from the traces:

{{def:flywheel/reports.py:switch_safety}}

```bash
uv run python check_switches.py --version v1
```

{{log:06_switches_v1}}

**In every switch, the agent cancels the existing booking before the new one is booked.** If the new restaurant turned out to be full, the user would be left with no table at all. No metric catches it, and no failure cluster points at it: task success stays high because the new booking happened to succeed.

**Judged by its requirements alone, v1 would miss only the tone bar** in our test run: task success, tool use quality and booking confirmation all pass. Fixing the tone would ship it with this failure.

> aside positive
>
> **Decision:** the unsafe switch is the most problematic failure. It happens in every switch, and it can lose the user's booking. The tone failure is real too, but it costs the user a warmer reply, not their table. Before fixing the switch, make it measurable.

---

## Make the Failure Measurable

Duration: 05:00

A failure you can't measure can't be compared across turns. The requirements grow with it: **a restaurant switch never leaves the user without a booking**, tested by the switch eval cases, with a bar of 1.0. A failure this serious blocks a release however good the other scores are.

### TODO 7 - Add a custom metric

```bash
cloudshell edit flywheel/metrics.py
```

Find **TODO 7**, add the metric and its bar:

{{todo:7}}

Register it, then re-grade v1 with the extended metric set:

```bash
uv run python register_metrics.py
uv run python grade.py --version v1
```

Re-grading saved traces is step 3 without step 2: the agent didn't change, only the metrics did. The new metric confirms what the traces showed (0.6: the four switches score 0):

{{log:09_regrade_v1}}

> aside positive
>
> **Google did the same.** In a published evaluation cycle on a travel agent, a custom `revision_honored` metric made "the agent ignored a change the user made mid-conversation" countable: 4 of 19 valid revisions ignored (21%). Three sentences added to the instruction took it to 1 of 19 (5%).

---

## Turn 1 · Step 5: Optimize with One Targeted Fix

Duration: 03:00

The change targets only the root cause. The rule belongs to the agent that books and cancels, so it's one sentence added to `RESERVATION_INSTRUCTION`. Nothing else changes: same tools, same other instructions, same eval dataset, same metrics.

### TODO 8 - Write the fix

```bash
cloudshell edit restaurant_agent/agent.py
```

{{todo:8}}

The rest of the file already uses this instruction for version `v2`:

{{def:restaurant_agent/agent.py:RESERVATION_INSTRUCTIONS}}

> aside positive
>
> **Keep fixes small.** In Google's published cycles, a paragraph or three sentences were enough. The hard part is knowing exactly what to fix, and proving that it helped.

---

## Turn 2 · Steps 2 to 4 on the Same Eval Dataset

Duration: 25:00

Turn 2 repeats the steps with the new version, on the same eval cases and with the same metrics. You've already written the code, so you only change `--version`:

```bash
uv run python generate_traces.py --version v2
uv run python grade.py --version v2
uv run python analyze_failures.py --version v2
```

### What is reused and what runs again

- **The eval cases are reused, not regenerated.** `generate_traces.py` always reads `data/eval_cases.json`.
- **The traces are new.** A trace is the agent's replies to the simulated user. v1's traces contain v1's replies, so grading them again would only measure v1 again. To test the fix, v2 must hold the conversations itself.
- **That makes the user simulator a source of variation.** It follows the same plan, but it's an LLM: when the plan doesn't say what to do, it can choose differently from one run to the next.

> aside negative
>
> **Grade each version on its own.** `evaluate` also accepts a list of datasets to compare versions side by side, but for multi-turn traces it keeps only the first dataset's conversations and grades them for every version. In our test, v2 scored the same as v1 on `safe_switch_check` although its traces had no unsafe switch.

In our test run, v2's loss analysis found three clusters of one eval case each, again from eval cases 0 and 6: the same fully booked times. Rubric issues, not agent failures.

### Compare with the baseline

`compare.py` puts the two versions side by side:

```bash
uv run python compare.py --baseline v1 --candidate v2
```

{{log:13_compare}}

The targeted metric went from 0.6 to 1.0, and v2 meets every bar, `tone_check` exactly at it. Now check the behavior itself:

```bash
uv run python check_switches.py --version v2
```

{{log:14_switches_v2|book_table > |Unsafe|case}}

> aside positive
>
> **The golden rule in action:** you proposed the fix, but you don't decide whether it worked. The evaluation service grades both versions with the same metrics.

---

## Investigate Regressions and Decide

Duration: 10:00

A negative change isn't a verdict yet. Read each one in both versions with `show_case.py`, and ask:

1. **Is the eval case related to the change?** The fix only changes behavior during a restaurant switch.
2. **Is the cause something the fix touched?** Compare the judge's explanation with what the fix changed.
3. **Is the change bigger than the normal run-to-run variation?** The user simulator and the judges are LLMs.

In our test run, no eval case dropped by 0.1 or more. Two improved, and neither is a restaurant switch: eval case 3's `tone_check` (0.5 to 1.0) and eval case 6's task success (0.78 to 1.0). The fix only changes the order of the booking calls in a switch, so this is the judges' and the user simulator's variation, in the good direction.

The same variation explains `tone_check`: it reached its bar (0.75 to 0.80) because one verdict changed, not because v2 is more empathetic. Eval cases 5, 6, 8 and 9 still score 0.5, for the same reason as in v1. A pass with no margin still counts by the rules, but the next run could miss it.

Tool use quality and trajectory quality fell by 0.002 and 0.003, with no eval case flagged.

If a score is missing from a table (a judge call can fail on a dropped connection), run `grade.py` again: the traces don't change, only the judges run again.

> aside positive
>
> **Decision: ship v2.** It meets every bar, the targeted failure is gone, and no eval case regressed. Tone passed with no margin, so empathy is the first lead for the next turn. If a regression had been caused by the fix, the next step would be a narrower instruction and another turn.

---

## Optimize with ADK (Optional)

Duration: 05:00

In turn 1 you found the cause by reading traces and wrote the fix by hand. ADK's optimizer automates step 5 with **GEPA** (`adk optimize`): it grades candidate instructions, reads the judges' feedback on the failures, asks Gemini to write a better instruction, and keeps the best one.

ADK only optimizes the instruction of the agent it is given. `optimize.py` puts each candidate `reservation_specialist` instruction back into the full v2 agent, generates traces on the frozen eval cases, and grades them. 60% of the eval cases are used to improve the instruction and 40% are held out to validate it, so the optimizer doesn't just learn the tests.

```bash
uv run python optimize.py
```

> aside negative
>
> **Slow.** Each metric call runs and grades one full conversation: 8 calls took about 50 minutes in testing, so the default `OPTIMIZER_MAX_METRIC_CALLS=25` takes 2 to 3 hours. Lower it in `.env` to try it.

> aside positive
>
> **The optimizer only proposes.** Treat its instruction like a manual fix: run it as the next turn on the same eval dataset and compare it with v2 before shipping it.

---

## Deploy and Evaluate the Deployed Agent

Duration: 30:00

Turns 1 and 2 decided which version is better. Now ship it: deploy it to **Agent Runtime**, turn on online monitoring, and run a **test case evaluation** on the **deployed** agent: the same eval dataset, graded in the cloud.

### Deploy v2

`deploy.py` is ready to use. It wraps the agent in an ADK `App` with context caching and pinned package versions, uploads the `restaurant_agent` package, sets `GOOGLE_CLOUD_LOCATION=global` so the deployed agent reaches `MODEL_NAME`, and turns on the telemetry that online monitors need (see below):

```bash
uv run python deploy.py
```

{{log:15_deploy}}

The script saves the resource name in `.env`. Deployment took 3 minutes in our test, and can take up to 10.

### Register the custom metrics in the Agent Runtime region

The Metric Registry is regional, so register the metrics again for the cloud evaluation and the online monitor:

```bash
uv run python register_metrics.py --cloud
```

### Create an online monitor

Evaluations test the agent on the eval dataset. Once real users arrive, **online monitors** grade the agent's real conversations. About every 10 minutes, a monitor queries Cloud Trace and Cloud Logging for the agent's new traces, samples them, grades them with metrics from the Metric Registry, and writes the scores to Cloud Logging and Cloud Monitoring. There is no step 2: the traces already exist.

Create the monitor now, before the cloud evaluation. The cloud evaluation's simulated users are the deployed agent's first conversations, so the monitor has something to grade.

An online monitor needs three things, and the project already provides them:

- **A deployed agent with Cloud Trace enabled.** `deploy.py` turns on Agent Runtime telemetry (`GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY=true`).
- **The content of each conversation in the traces.** The monitor reads the prompts, responses, system instructions and tool definitions from OpenTelemetry events (`gen_ai.input.messages`, `gen_ai.output.messages`, `gen_ai.system_instructions` and `gen_ai.tool.definitions`). An ADK agent records them only with these two settings, which `deploy.py` sets on the deployed agent:

  ```text
  OTEL_SEMCONV_STABILITY_OPT_IN=gen_ai_latest_experimental
  OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=EVENT_ONLY
  ```

  Without them, the traces exist but the monitor has nothing to grade. Offline evaluations of traces and sessions need the same settings.
- **Metrics it accepts.** Online monitors use predefined metrics, and registered metrics that have a title and a score range: `register_metrics.py` added both.

`monitor.py` creates a monitor that grades the deployed agent with the metrics that have a bar: what the agent had to pass before the release, it must keep passing in production. The SDK has no call for online monitors yet, so `create_online_monitor` calls the `onlineEvaluators` API:

{{def:flywheel/cloud.py:create_online_monitor}}

- **Sessions, not traces.** `sessionScope` grades whole conversations: all the traces with the same conversation ID, once no new trace has arrived for 5 minutes. A trace is one turn, and the multi-turn metrics need the whole conversation.
- **Sampling.** This workshop grades every conversation, up to 10 per run. In production, sample a percentage of the traffic and cap each run, because every graded conversation calls the judges.

```bash
uv run python monitor.py
```

{{log:22_monitor}}

The script saves the monitor's resource name in `.env`.

> aside negative
>
> **Right after creation, the state can be `FAILED`.** In our test, the monitor first reported permission errors on the registered metrics and on Cloud Trace while its access was set up. It turned `ACTIVE` on its own, and wrote its first scores 11 minutes after it was created. If it is still `FAILED` after 15 minutes, `uv run python monitor.py --scores` prints its messages.

> aside positive
>
> **In the console:** in **Agent Platform > Agents > Evaluation**, the **Online monitors** tab creates the same monitor with **New monitor**: choose the agent, all traces or filter criteria (such as duration or token usage), the metrics, the sampling percentage and the maximum samples per run. The same tab lets you disable, pause, resume or duplicate a monitor.

> aside negative
>
> **Who can create monitors:** online evaluation runs as the project-level service agent (P4SA). Anyone who can create an online evaluator can attach it to any agent in the project, so restrict that permission to authorized administrators.

### TODO 9 - Evaluate the deployed agent

The evaluation run does steps 2 and 3 in the cloud: it generates traces against the deployed agent with its own user simulator, then grades them.

```bash
cloudshell edit cloud_evaluate.py
```

{{todo:9}}

```bash
uv run python cloud_evaluate.py
```

{{log:17_cloud}}

> aside negative
>
> **Quotas and retries:** evaluation runs have no retry setting. A conversation fails when the run exceeds the Agent Runtime query quota (`429 RESOURCE_EXHAUSTED`) or the judge's quota: in one of our runs, the first attempt scored only 1 of the 10 eval cases, and in another all 10 were scored at the first attempt. A judge error on one eval case can also come back in a form the SDK can't read (`Extra inputs are not permitted`, with a traceback): that eval case is re-run like the others. `run_cloud_evaluation` re-runs only the failed eval cases (up to 3 attempts), and `CLOUD_INFERENCE_PARALLELISM` limits how many conversations run at once.

> aside positive
>
> **In the console:** open **Agent Platform > Agents > Evaluation** and select the **Experiments** tab, or open your agent under **Deployments** and select **Evaluation**, to see the evaluation. Click the experiment to read each conversation, its tool calls and its scores. If eval cases were retried, each attempt has its own experiment, so read `attempt 2` for the cases that failed in `attempt 1`. Only cloud evaluation runs appear there: `grade.py` grades locally and creates nothing in the console.

### Step 4 on the deployed agent, and local vs cloud

The scripts you already wrote work on the cloud results too:

```bash
uv run python analyze_failures.py --version cloud
uv run python check_switches.py --version cloud
uv run python compare.py --baseline v2 --candidate cloud
```

{{log:20_compare_cloud}}

The deployed agent scores close to the local evaluation of the same version, it meets the same bars, and the fix holds: no unsafe switch. Eval case numbers are the same as in the local runs, so you can read any case in both with `show_case.py`.

In our test run, four eval cases changed `tone_check` by 0.5, three up and one down: the same judge variation as in turn 2. Eval case 9 shows the other source of variation, the user simulator. In the cloud, the simulated user confirmed the first booking and asked to switch in the same message, so the agent booked only the vegan restaurant and had nothing to cancel:

```bash
uv run python show_case.py --version cloud --case 9
```

Large gaps across many eval cases would point at the environment: state handling, quotas, timeouts or the different user simulator.

---

## Monitor in Production

Duration: 15:00

The cloud evaluation's conversations went through the deployed agent like real users' conversations, so the online monitor graded them. A run starts about every 10 minutes and grades a conversation 5 minutes after its last message: if there are no scores yet, wait a few minutes and run it again.

### Read the monitor's scores

```bash
uv run python monitor.py --scores
```

{{log:23_monitor_scores}}

The monitor writes each run's scores to Cloud Monitoring as a distribution from 0 to 100. `monitor_scores` adds up the runs and compares each metric's mean with its bar:

{{def:flywheel/cloud.py:monitor_scores}}

Our monitor's scores come from a separate test run of the same scripts, so they don't match the cloud evaluation shown above: the judges graded the conversations again, and they vary. In that run, the monitor graded 6 to 9 conversations per metric, not all 10: read production scores as a sample. Every metric met its bar.

> aside positive
>
> **In the console:** open your agent under **Agent Platform > Agents > Deployments**. The **Dashboard** tab's **Evaluation** subsection shows each metric's scores over time. In the **Traces** tab, select a trace and open its **Evaluation** tab to read its scores and the judges' explanations.

### Alert on quality drops

A **quality alert** notifies you of **quality drift**: scores that drop over time, even when the agent and the model haven't changed, because users and their requests do. Online monitors write their scores to Cloud Monitoring, so a Cloud Monitoring **alerting policy** can watch them. `alert_policy.yaml` alerts when task success stays below its bar for 30 minutes:

{{file:alert_policy.yaml}}

Two details differ from a policy on an ordinary metric:

- **The metric name is the full name** that the monitor grades with: `multi_turn_task_success_v1`, or `tone_check` for a custom metric.
- **The scores are distributions from 0 to 100**, so the bar of 0.9 becomes `90`. `ALIGN_MEAN` doesn't apply to a distribution: `ALIGN_DELTA` keeps each run's distribution, and `REDUCE_MEAN` turns it into a mean score.

Create the policy:

```bash
gcloud monitoring policies create --policy-from-file=alert_policy.yaml
```

The policy has no notification channel, so an incident appears only in **Monitoring > Alerting**. Add an email, Slack or Pub/Sub channel to be notified.

> aside positive
>
> **In the console:** in the **Online monitors** tab, a monitor's **More options** menu has **Create alerting policy**, with one template per metric of the monitor. The agent's **Dashboard** tab also has **Recommended Alerts**, such as a low evaluation score for any monitor.

**Close the loop:** a conversation that scores low in production is a test case your eval dataset doesn't have yet. Add it to the eval dataset, run the baseline on it, and fix it in the next turn.

---

## Next Steps

Duration: 03:00

Evaluation doesn't stop at v2; most failing cases take several iterations before the metrics move. This turn left several leads, each a candidate for one turn:

| Lead | Kind | Next step |
|---|---|---|
| Rubrics expect a change to a fully booked time | Test | Make the conversation plan say what the user does when the time is full, or run each case several times |
| The agent doesn't acknowledge the user's reason for a change (`tone_check` 0.5 in 4 to 6 eval cases) | Agent and metric | One sentence in the instructions: acknowledge the reason before acting on the change. Grade each case several times, because the judge varies |
| The simulated user can confirm and change plans in one message (deployed eval case 9) | Test | Make the conversation plan say to wait for the booking confirmation before changing plans |
| Efficiency counts legitimate hand-offs as loops | Metric | Ignore repeated `transfer_to_agent` calls, then re-grade the previous versions |
| Production failures | Data | Add the conversations that the online monitor scores low to the eval dataset, and re-run the baseline on it |

### What changes in production

This workshop keeps the process small. A production setup is usually stricter:

- **Data:** hundreds of eval cases instead of 10, from real traces and hand-written edge cases, with generated cases filling the gaps. With 10 cases, one failure moves a score by 0.1, so these bars teach the process but can't support a real release decision.
- **Pass rules:** fixed bars **and** no regression against the version in production. A bar of 0.9 alone misses a drop from 0.99 to 0.91.
- **Critical failures:** pass or fail on each eval case, not in a mean. One lost booking blocks the release.
- **Randomness:** each eval case runs several times, because the user simulator and the judges vary.
- **Automation:** the evaluation runs on every change to prompts, tools or models.
- **Release:** a gradual rollout, then online monitors, quality alerts and human review of samples.
- **Ownership:** product and engineering set the bars together, sometimes with legal or safety teams.

---

## Clean Up

Duration: 03:00

The online monitor keeps grading and the deployed agent keeps running on Agent Runtime (both may incur charges) until you delete them. `cleanup.py` deletes the monitor, then the agent:

```bash
uv run python cleanup.py
```

{{log:21_cleanup}}

Delete the alert policy:

```bash
gcloud monitoring policies list --filter='displayName="Restaurant agent: low task success"' --format="value(name)" \
    | xargs -r -n1 gcloud monitoring policies delete --quiet
```

Then delete the bucket if you don't need the results. Set `BUCKET` again first if Cloud Shell has restarted:

```bash
export BUCKET="gs://$(gcloud config get-value project)-agent-flywheel"
gcloud storage rm --recursive $BUCKET
```

---

## Summary

Duration: 02:00

You ran the evaluation loop end to end on a multi-agent ADK agent with agent evaluation in Google Agent Platform, then deployed the agent and monitored it in production.

### What you did

| Step | What you did |
|---|---|
| Before the first turn | Defined what the agent must pass, and chose three AutoRaters and three custom metrics |
| Step 1 · Define eval cases | Generated a grounded eval dataset and froze it |
| Turn 1 · Steps 2 to 4 | Generated traces, graded them, clustered the failures and triaged them to a root cause: the agent cancelled bookings before their replacement was booked |
| Turn 1 · Step 5 | Made the failure measurable (`safe_switch_check`), added it to the requirements, and fixed it with one sentence |
| Turn 2 | Compared with the baseline: v2 met every bar, unsafe switches went from 4 to 0, and no eval case regressed |
| Deploy and evaluate | Deployed v2 to Agent Runtime and graded the deployed agent on the same eval dataset |
| Monitor in production | Created an online monitor with the registered metrics, read its scores, and alerted on quality drops |
| Next steps | Collected the leads for the next turn |

### The AI engineer's checklist

1. Define what the agent must pass before you see any scores.
2. Freeze the eval dataset, and read it before trusting the results.
3. Look at every metric, not only the clustered ones.
4. Read the traces and check that a pattern is consistent before fixing it.
5. Make the failure measurable, then fix one thing.
6. Compare with the baseline, and investigate every regression before blaming the fix.
7. Never let the proposer of a fix grade it.
8. Keep grading in production with the same metrics, and alert when the scores drop.

### Resources

- [Agent evaluation documentation](https://docs.cloud.google.com/gemini-enterprise-agent-platform/optimize/evaluation/agent-evaluation)
- [Analyze evaluation results and failure clusters](https://docs.cloud.google.com/gemini-enterprise-agent-platform/optimize/evaluation/view-results)
- [Manage evaluation metrics](https://docs.cloud.google.com/gemini-enterprise-agent-platform/optimize/evaluation/manage-metrics)
- [Simulate agent behavior](https://docs.cloud.google.com/gemini-enterprise-agent-platform/optimize/evaluation/evaluate-simulated)
- [Continuous evaluation with online monitors](https://docs.cloud.google.com/gemini-enterprise-agent-platform/optimize/evaluation/evaluate-online)
- [Configure quality alerts](https://docs.cloud.google.com/gemini-enterprise-agent-platform/optimize/evaluation/quality-alerts)
- [ADK evaluation](https://adk.dev/evaluate/) and [ADK optimize](https://adk.dev/optimize/)
