"""The AgentMeter dashboard.

Run it with:  python -m streamlit run dashboard.py

The page follows the questions a visitor has, in this order:
1. Which agent should I use, and what will it cost me?
2. How do the agents compare?
3. What were they tested on?
4. Can I trust these numbers?
"""
from base64 import b64encode
from html import escape

import plotly.graph_objects as go
import streamlit as st

from metrics import (HERE, RESULTS, comparable_runs, load_config, load_runs,
                     make_insight, recommend, summarise)

# Colours that colour-blind people can also tell apart. Each agent keeps its own.
AGENT_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600",
                "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
API_COLOR, HUMAN_COLOR = "#0b7a4b", "#d98e00"
GREENS = ["#d5eedf", "#93cfae", "#45a577", "#0b7a4b", "#084a2f"]
INK, GRID = "#14231b", "#d3ded5"
LEVELS = ["easy", "medium", "hard"]

# Example teams: (tasks a month, developer cost per hour in ₹)
EXAMPLES = {"Freelancer": (30, 500), "Startup": (200, 800), "Big company": (2000, 1500)}

# Which of the 7 bars light up for each digit:  a=top, then clockwise, g=middle
BARS = {"a": "6,2 28,2 24,7 10,7", "b": "30,4 30,25 25,22 25,9", "c": "30,29 30,50 25,45 25,32",
        "d": "6,52 28,52 24,47 10,47", "e": "4,29 4,50 9,45 9,32", "f": "4,4 4,25 9,22 9,9",
        "g": "6,27 10,24 24,24 28,27 24,30 10,30"}
DIGITS = {"0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg", "5": "acdfg",
          "6": "acdefg", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
FRAMES = 18  # pictures in the animation of a running meter


def rupees(amount):
    """Small amounts need paise, large amounts do not."""
    return f"₹{amount:,.2f}" if amount < 100 else f"₹{amount:,.0f}"


def monthly(amount):
    """Monthly costs are estimates, so round them to whole rupees from ₹10 up."""
    return f"₹{amount:,.0f}" if amount >= 10 or amount == 0 else f"₹{amount:,.2f}"


def task_title(task_id):
    """task_04_mini_spreadsheet -> Mini spreadsheet"""
    title = task_id.split("_", 2)[2].replace("_", " ")
    return title.capitalize().replace("Lru", "LRU")


def digit_shapes(text, cells):
    """The lit bars for one number, lined up on the right of the display."""
    shapes, cell = "", cells - sum(char.isdigit() for char in text)
    for char in text:
        x = cell * 40
        if char.isdigit():
            shapes += "".join(f'<polygon transform="translate({x})" points="{BARS[bar]}"/>'
                              for bar in DIGITS[char])
            cell += 1
        else:  # a comma or a point sits in the gap before the next digit
            tail = f"{x - 4},58 " if char == "," else ""
            shapes += f'<polygon points="{x - 7},47 {x - 2},47 {x - 2},52 {tail}{x - 7},52"/>'
    return shapes


def meter_display(old, new, cells):
    """A fare meter display that runs from the old amount to the new one."""
    text = monthly(new)[1:]
    frames = ""
    if old != new:
        for i in range(FRAMES):
            value = old + (new - old) * (1 - (1 - i / FRAMES) ** 3)  # fast first, then slower
            value = round(value) if new >= 10 else round(value, 2)
            frames += (f'<g class="frame" style="animation-delay:{i * 50}ms">'
                       f"{digit_shapes(f'{value:,}', cells)}</g>")
    ghosts = "".join(f'<polygon transform="translate({cell * 40})" points="{points}"/>'
                     for cell in range(cells) for points in BARS.values())
    wait = FRAMES * 50 if frames else 0
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cells * 40} 60" fill="#ff5a36">
<style>
.frame {{ visibility: hidden; animation: show 50ms; }}
.final {{ animation: hide {wait}ms; }}
@keyframes show {{ from, to {{ visibility: visible; }} }}
@keyframes hide {{ from, to {{ visibility: hidden; }} }}
@media (prefers-reduced-motion: reduce) {{ .frame, .final {{ animation: none; }} }}
</style>
<g fill="#33130d">{ghosts}</g>{frames}<g class="final">{digit_shapes(text, cells)}</g></svg>"""
    # Streamlit removes drawings from a page, but it does allow them as an image.
    image = b64encode(svg.encode()).decode()
    return f'<img alt="{text}" src="data:image/svg+xml;base64,{image}">'


def meter(row, results, cells, is_best):
    """One fare meter: the monthly cost, what it consists of, and a lamp for every run."""
    cost = row["true_cost_per_task"] * per_month
    shown = st.session_state.setdefault("shown", {})  # what each meter showed before
    display = meter_display(shown.get(row["agent"], 0), cost, cells)
    shown[row["agent"]] = cost
    flag = '<span class="flag">Best fare</span>' if is_best else ""
    lamps = "".join("<i></i>" if passed else '<i class="fail"></i>' for passed in results)
    st.html(f"""
<div class="meter">
  <div class="top"><span class="agent">{escape(row['agent'])}</span>{flag}</div>
  <div class="window">{display}<span>rupees<br>a month</span></div>
  <div class="parts">
    <span>AI price <b>{monthly(row['avg_api_cost'] * per_month)}</b></span>
    <span>Your team fixing failures <b>{monthly(row['human_per_task'] * per_month)}</b></span>
    <span>Time per task <b>{row['avg_time_sec']:.0f} seconds</b></span>
  </div>
  <div class="lamps" style="grid-template-rows: repeat({attempts}, auto)" aria-hidden="true">{lamps}</div>
  <small>{row['passed']} of {row['runs']} test runs passed. One column is one task, one lamp
  is one try.</small>
</div>""")


def use_example():
    """Fill in the numbers of the chosen example team."""
    if st.session_state.example:
        st.session_state.per_month, st.session_state.rate = EXAMPLES[st.session_state.example]


def forget_example():
    st.session_state.example = None


def show(figure, height):
    """Give every chart the same look."""
    figure.update_layout(height=height, margin=dict(l=10, r=10, t=50, b=10),
                         plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                         font=dict(color=INK, size=15, family="Mukta, sans-serif"),
                         legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0,
                                     traceorder="normal"))
    figure.update_xaxes(gridcolor=GRID, zeroline=False, automargin=True,
                        title_standoff=12, fixedrange=True)
    figure.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True,
                        title_standoff=12, fixedrange=True)
    st.plotly_chart(figure, theme=None, config={"displayModeBar": False})


# ---------- Load the data ----------

st.set_page_config(page_title="AgentMeter", page_icon="🛺", layout="wide")
st.html(HERE / "look.css")
st.html("""
<div class="roof">
  <div class="brand">AgentMeter</div>
  <h1 class="headline">What will an AI coder really cost you?</h1>
  <p class="intro">We gave AI coding agents the same tasks and tested every answer. When one
  failed, we added the cost of a person fixing it. That is the real fare.</p>
</div>""")

if not RESULTS.exists():
    st.info("No results yet. Run `python runner.py` first.")
    st.stop()
config = load_config()
all_runs = load_runs()
if all_runs.empty:
    st.info("There are no finished runs yet.")
    st.stop()

# Show full names. Keep the order of config.yaml, so colours never change.
names = {a["name"]: a.get("label", a["name"]) for a in config["agents"]}
colors = {label: AGENT_COLORS[i % 8] for i, label in enumerate(names.values())}
all_runs = all_runs[all_runs["agent"].isin(names)]
all_runs["agent"] = all_runs["agent"].map(names)
all_runs, notes = comparable_runs(all_runs)
order = [label for label in names.values() if label in set(all_runs["agent"])]
attempts = config["attempts_per_task"]

# ---------- 1. Which agent should I use? ----------

st.session_state.setdefault("per_month", 100)
st.session_state.setdefault("rate", config["developer_hourly_rate_inr"])
left, right = st.columns([5, 7], gap="large")

with left.container(key="questions"):
    st.subheader("Your work")
    st.pills("Start from an example", list(EXAMPLES), key="example", on_change=use_example)
    options = ["Any"] + [d.capitalize() for d in LEVELS if d in set(all_runs["difficulty"])]
    level = st.segmented_control("How hard are your coding tasks?", options,
                                 default="Any") or "Any"
    per_month = st.number_input("How many tasks a month?", min_value=1, step=10,
                                key="per_month", on_change=forget_example)
    rate = st.slider("What does an hour of a developer's time cost you? (₹)", 0, 3000, step=50,
                     key="rate", on_change=forget_example,
                     help="When an agent fails, a person has to fix the work. "
                          "This sets the price of that time.")
    budget = st.number_input("Most you would pay an AI per task (₹, optional)", min_value=0.0,
                             value=None, step=1.0, placeholder="No limit",
                             help="Counts only what the AI company charges you.")

runs = all_runs if level == "Any" else all_runs[all_runs["difficulty"] == level.lower()]
table = summarise(runs, rate, attempts).set_index("agent").loc[order].reset_index()
table["passed"] = (table["success_rate"] * table["runs"] / 100).round().astype(int)
table["human_per_task"] = table["human_fix_cost"] / table["runs"]

choice, reason = recommend(table, float("inf") if budget is None else budget)
if choice:
    best = table.set_index("agent").loc[choice]
    verdict = f"Use {choice}"
    reason = (f"Expect to pay about <b>{monthly(best['true_cost_per_task'] * per_month)} a month"
              f"</b> for {per_month:,} tasks, fixes included.")
    others = table[(table["agent"] != choice)
                   & (table["true_cost_per_task"] > best["true_cost_per_task"])]
    if len(others):
        other = others.loc[others["true_cost_per_task"].idxmin()]
        saved = (other["true_cost_per_task"] - best["true_cost_per_task"]) * per_month
        reason += f" That is about {monthly(saved)} less than {escape(other['agent'])}."
else:
    verdict = "Nothing fits that budget"

with right.container(key="answer"):
    st.html(f'<div class="verdict-box"><h2 class="verdict">{escape(verdict)}</h2>'
            f"<p>{reason}</p></div>")
    old = list(st.session_state.get("shown", {}).values())
    amounts = old + list(table["true_cost_per_task"] * per_month)
    cells = max(5, *(sum(char.isdigit() for char in monthly(a)) for a in amounts))
    for _, row in table.iterrows():
        meter(row, runs[runs["agent"] == row["agent"]].sort_values("task_id")["success"],
              cells=cells, is_best=row["agent"] == choice)
    failures = table["runs"] - table["passed"]
    gap = int(failures.max() - failures.min())
    if 0 < gap <= 2:
        st.caption(f"The agents are only {gap} failed run{'s' if gap > 1 else ''} apart, which "
                   "can be luck. The AI price is measured. The cost of your team's time is a "
                   "rough estimate.")

# ---------- The details, for those who want them ----------

compare, tested, trust = st.tabs(["Compare agents", "What they were tested on",
                                  "How we measured"])

with compare:
    st.markdown(f"**{make_insight(table)}**")

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("##### What one task really costs")
        figure = go.Figure()
        for name, values, color in (("AI price", table["avg_api_cost"], API_COLOR),
                                    ("Your team fixing failures", table["human_per_task"],
                                     HUMAN_COLOR)):
            figure.add_bar(y=table["agent"], x=values, name=name, width=0.5, orientation="h",
                           marker=dict(color=color, line=dict(width=0)),
                           hovertemplate=f"<b>%{{y}}</b><br>{name}: ₹%{{x:,.2f}} per task"
                                         "<extra></extra>")
        figure.add_scatter(y=table["agent"], x=table["true_cost_per_task"], mode="text",
                           text=[f" {rupees(v)}" for v in table["true_cost_per_task"]],
                           textposition="middle right", showlegend=False, hoverinfo="skip")
        figure.update_layout(barmode="stack")
        figure.update_yaxes(autorange="reversed", showgrid=False)
        figure.update_xaxes(title="₹ per task", nticks=6,
                            range=[0, max(table["true_cost_per_task"].max() * 1.25, 0.01)])
        show(figure, 340)

    with right:
        st.markdown("##### Does a higher price buy better results?")
        figure = go.Figure()
        for _, row in table.iterrows():
            figure.add_scatter(
                x=[row["avg_api_cost"]], y=[row["success_rate"]], name=row["agent"],
                mode="markers+text", text=[row["agent"]], textposition="bottom center",
                marker=dict(size=18, color=colors[row["agent"]], line=dict(width=2, color="#f1f6f1")),
                hovertemplate=f"<b>{row['agent']}</b><br>₹%{{x:.2f}} per task<br>"
                              "%{y:.0f}% passed<extra></extra>")
        widest = table["avg_api_cost"].max()
        figure.update_xaxes(title="AI price per task (₹)", nticks=6,
                            range=[-widest * 0.25, widest * 1.3], tick0=0)
        figure.update_yaxes(title="Test runs passed (%)", range=[0, 108])
        figure.update_layout(showlegend=False)
        show(figure, 340)
        st.caption("Top left is best: cheap and successful.")

    st.markdown("##### All numbers")
    number = st.column_config.NumberColumn
    st.dataframe(
        table.sort_values("true_cost_per_task"), hide_index=True,
        column_order=["agent", "true_cost_per_task", "success_rate", "avg_api_cost",
                      "cost_per_success", "avg_time_sec", "consistency", "wasted_spend"],
        column_config={
            "agent": st.column_config.TextColumn("Agent", pinned=True),
            "true_cost_per_task": number("True cost", format="₹%.2f",
                                         help="AI price plus your team's fixing time, per task."),
            "success_rate": number("Passed", format="%.0f%%",
                                   help="Share of test runs that passed every hidden test."),
            "avg_api_cost": number("AI price", format="₹%.2f",
                                   help="What the AI company charges per task."),
            "cost_per_success": number("AI price per success", format="₹%.2f",
                                       help="Total AI price divided by the runs that passed."),
            "avg_time_sec": number("Time", format="%.0f s", help="Average time per task."),
            "consistency": number("Consistency", format="%.0f%%",
                                  help="Share of tasks that passed on every try."),
            "wasted_spend": number("Wasted", format="₹%.2f",
                                   help="AI money spent on runs that failed, in total."),
        })

with tested:
    level_of = all_runs.drop_duplicates("task_id").set_index("task_id")["difficulty"]
    tasks = sorted(level_of.index, key=lambda t: (LEVELS.index(level_of[t]), t))

    st.markdown("##### Read a task")
    task = st.selectbox("Pick a task to see what the agents were asked to do", tasks,
                        format_func=lambda t: f"{task_title(t)} ({level_of[t]})")
    with st.container(border=True, height=320):
        text = (HERE / "tasks" / task / "task.md").read_text(encoding="utf-8")
        st.markdown("####" + text if text.startswith("# ") else text)  # smaller title

    st.markdown(f"##### Who solved what (out of {attempts} tries)")
    grid = all_runs.pivot_table(index="task_id", columns="agent", values="success",
                                aggfunc=["sum", "count"])
    passed, done = grid["sum"].loc[tasks, order], grid["count"].loc[tasks, order]
    figure = go.Figure(go.Heatmap(
        z=(passed / done * 100).values, x=order,
        y=[f"{task_title(t)} ({level_of[t]})" for t in tasks],
        zmin=0, zmax=100, colorscale=GREENS, xgap=2, ygap=2, showscale=False,
        text=[[f"{int(p)} of {int(d)}" for p, d in zip(*pair)]
              for pair in zip(passed.values, done.values)],
        texttemplate="%{text}",
        hovertemplate="<b>%{x}</b><br>%{y}<br>%{text} runs passed<extra></extra>"))
    figure.update_yaxes(autorange="reversed", showgrid=False)
    figure.update_xaxes(side="top", showgrid=False)
    show(figure, 90 + 34 * len(tasks))
    st.caption("This table always shows all tasks. Darker means more tries passed.")

with trust:
    st.markdown(f"""
1. **Same exam for everyone.** Each agent got the same {len(tasks)} small Python tasks, the
   same instructions and the same limits.
2. **{attempts} tries per task.** An AI can give a different answer each time, so one try
   says little.
3. **Hidden tests decide.** The agent never sees them. One failed test means the run failed.
4. **Failures cost money.** We add the time a person needs to repair a failed run.

> **True cost per task = (AI price + cost of fixing failures) ÷ number of runs**

##### Keep in mind
- **Repair times are our estimates**, from 10 minutes for an easy task to 60 for a hard one.
- This is a **small test**: {len(all_runs)} runs on small Python tasks. Your own code may
  give other results.
- Monthly costs assume that your tasks are like ours.
- AI prices are the tokens used × list price, at ₹{config['usd_to_inr']} per US dollar.
""")
    for note in notes:
        st.markdown(f"- {note}")
