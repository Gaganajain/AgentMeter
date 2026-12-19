# AgentMeter

**What does it really cost to get a coding task done?**

A cheap AI model looks like a bargain per API call. But when it fails, a person has
to fix the work, and that costs far more than any API call. AgentMeter runs several
coding agents on the same tasks, checks their code with hidden tests, and works out
the **true cost per task**: API cost plus the cost of fixing failures.

Built for the hackathon track "Cost per task for coding agents".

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

## The metrics

| Metric | Meaning |
|---|---|
| Success rate | Share of runs that pass all hidden tests |
| API cost per success | Total API cost ÷ number of successful runs |
| Wasted API spend | API cost of the runs that failed |
| Human fix cost | Estimated repair minutes of failed runs × hourly rate (default ₹800) |
| **True cost per task** | (API cost + human fix cost) ÷ number of runs |
| Consistency | Share of tasks that passed on every try |

API cost is what OpenRouter charged. For models called directly at Anthropic, it is the
number of tokens × the price in `config.yaml`.

## Keeping it fair

- Every agent gets the same loop, instructions and limits.
- The agents never see the hidden tests. The tests enter the folder after the agent stops.
- `check_tasks.py` proves that each task can be solved: our own solution passes all
  hidden tests, and the starter code does not.
- Runs that break for technical reasons, such as an API outage, are not counted.
- The dashboard names no winner until all agents have done the same runs.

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
| `dashboard.py` | The Streamlit dashboard |
| `check_setup.py`, `check_tasks.py`, `try_agent.py` | Small helper scripts |
