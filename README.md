# AgentMeter

**[Watch the demo video](https://drive.google.com/drive/folders/1enHIsaBMipPFmm7a3GAclaqcR4aItu9N?usp=sharing)** | **[Open the live app](https://agentmeter-gagana.streamlit.app)**

**What does it really cost to get a coding task done?**

A cheap AI model looks like a bargain per API call. But when it fails, a person has
to fix the work, and that costs far more than any API call. AgentMeter runs several
coding agents on the same tasks, checks their code with hidden tests, and works out
the **true cost per task**: API cost plus the cost of fixing failures.

Built for the hackathon track "Cost per task for coding agents".

![The AgentMeter dashboard](docs/dashboard.jpg)
![The room where a visitor learns what AgentMeter does](docs/room.jpg)

The site asks one question per screen: your idea, your answer, pros and cons, and the build plan.
Every chart and table is on the "test data" screen at the end.

## For founders: which AI should build your idea?

Describe your idea in the dashboard. Claude Haiku splits it into small coding tasks, and AgentMeter
shows which agent fits, how accurate it was, what the build would cost, and the pros and cons of
each agent for that idea. Every part is matched to our closest test, or marked as untested.
**The AI only guesses the list of tasks and the closest tests. Accuracy, price and time come from our own test runs.**

![The answer for an example idea](docs/plan.jpg)

## Results

<!-- results:start -->
Measured on 19 December 2026: 13 tasks, three tries each, so 39 runs per agent.

| | Claude Haiku 5.5 | Claude Sonnet 5.5 |
|---|---|---|
| Success rate | 100% | 97% |
| API cost per run | ₹0.41 | ₹4.13 |
| Average time per run | 28 s | 21 s |
| **True cost per task** | **₹0.41** | **₹24.64** |

**Sonnet cost 10× more per run, and that did not pay off on these tasks.** Haiku solved
everything. Sonnet was faster, but failed one of its 39 runs.

Be careful with the ₹24.64: ₹20.51 of it comes from that single failed run, priced at our
estimate of 60 repair minutes. One failure in 39 can be luck, so we do not claim that Haiku
is more reliable. The 10× difference in API cost does not depend on that estimate.
<!-- results:end -->

## How it works

1. **13 coding tasks** in Python: 4 easy, 5 medium and 4 hard. Each has an
   instruction, starter code and hidden tests.
2. **One simple agent loop**, the same for every model. The agent can read files, write
   files, run Python or pytest, and say it is done. It gets 15 steps and 5 minutes.
3. **The runner** gives each agent three tries at every task, each in a fresh folder.
   When the agent is finished, the hidden tests decide if the code works.
4. **The metrics** combine tokens, money, time, success and human repair time.
5. **The dashboard** shows the results and recommends an agent.

Code written by the AI runs in a Docker container without internet, without API keys
and without access to the rest of the computer.

## How to run it

You need Windows, Python 3.10 (64-bit) and Docker Desktop. Run these in PowerShell:

```powershell
# 1. Install
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Add your API keys
Copy-Item .env.example .env
notepad .env

# 3. Check everything (free)
.\.venv\Scripts\python.exe check_setup.py
.\.venv\Scripts\python.exe check_tasks.py

# 4. Watch one agent work on one task
.\.venv\Scripts\python.exe try_agent.py --agent haiku --task 1

# 5. Run the experiment: a small part first, then everything
.\.venv\Scripts\python.exe runner.py --agents haiku --tasks 1-2
.\.venv\Scripts\python.exe runner.py

# 6. See the results
.\.venv\Scripts\python.exe metrics.py
.\.venv\Scripts\python.exe -m streamlit run dashboard.py
```

If the runner stops half way, run the same command again. It skips finished runs.
Models, prices, limits and the hourly rate are all in `config.yaml`.

### Put the dashboard online

On [Streamlit Community Cloud](https://share.streamlit.io), create an app from this repo with branch
`main` and file `dashboard.py`. In the advanced settings, add this secret:

```
ANTHROPIC_API_KEY = "your key"
```

Visitors can make 100 new plans a day in total (`PLANS_A_DAY` in `dashboard.py`), about ₹10 of
credit. Running the tests themselves still needs Docker on your own computer.

## The metrics

| Metric | Meaning |
|---|---|
| Success rate | Share of runs that pass all hidden tests |
| API cost per success | Total API cost ÷ number of successful runs |
| Wasted API spend | API cost of the runs that failed |
| Human fix cost | Estimated repair minutes of failed runs × hourly rate (default ₹800) |
| **True cost per task** | (API cost + human fix cost) ÷ number of runs |
| Consistency | Share of tasks that passed on every try |
| Likely accuracy | The range the real success rate is probably in (95% Wilson interval) |

API cost is what OpenRouter charged. For models called directly at Anthropic, it is the
number of tokens × the price in `config.yaml`.

## Keeping it fair

- Every agent gets the same loop, instructions and limits.
- The agents never see the hidden tests. The tests enter the folder after the agent stops.
- `check_tasks.py` proves that each task can be solved: our own solution passes all
  hidden tests, and the starter code does not.
- Runs that break for technical reasons, such as an API outage, are not counted.
- Agents that did not finish all runs are left out of the comparison.

## Limits

- **Human fix times are our estimates**, from 10 to 60 minutes per task. They have a big
  effect on the true cost. Use the slider in the dashboard to see how the hourly rate
  changes the ranking.
- 13 small Python tasks with three tries each is a small sample. Small differences
  between agents can be luck.
- We wrote the tasks and tests ourselves, with the help of an AI model.
- The results are about these models in our simple loop. The same models can do better
  or worse in other tools.
- Six runs happen at the same time, so run times include some waiting.
- Only Claude Haiku 5.5 and Claude Sonnet 5.5 are tested. The AIs marked "not tested" show an
  estimated cost: their list price times the tokens our tested agents used.
- A build plan is a rough estimate. Real products also need design, hosting and testing, and
  their parts can be harder than our small tasks. The text of an idea is sent to Anthropic.
- If a run hits the 5-minute limit, the cost of its last unfinished request is not counted.

## Files

| File | What it does |
|---|---|
| `tasks/`, `solutions/` | The tasks, and our own solutions |
| `agent.py` | The agent loop |
| `sandbox.py`, `Dockerfile` | Runs code safely in Docker |
| `hidden_tests.py` | Runs the hidden tests and counts passes |
| `runner.py` | Runs the experiment and writes `results/results.csv` |
| `metrics.py`, `test_metrics.py` | The calculations, and tests for them |
| `advisor.py` | Splits an idea into tasks, with one Claude call (about ₹0.10) |
| `stage.py` | The animated entrance: the rings of screens and the room |
| `dashboard.py`, `look.css` | The Streamlit dashboard and its styling |
| `check_setup.py`, `check_tasks.py`, `try_agent.py` | Small helper scripts |
