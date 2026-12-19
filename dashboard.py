"""The AgentMeter dashboard.

Run it with:  python -m streamlit run dashboard.py

The page follows the questions a visitor has, in this order:
1. Which agent should I use, and what will it cost me?
2. How do the agents compare?
3. What were they tested on?
4. Can I trust these numbers?
"""
import plotly.graph_objects as go
import streamlit as st

from metrics import (HERE, RESULTS, comparable_runs, load_config, load_runs,
                     make_insight, recommend, summarise)

# Colours that colour-blind people can also tell apart. Each agent keeps its own.
AGENT_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600",
                "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
API_COLOR, HUMAN_COLOR = "#6a4ce2", "#f2a600"
BLUES = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
INK, GRID = "#191919", "#e6e6e6"
LEVELS = ["easy", "medium", "hard"]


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


def show(figure, height):
    """Give every chart the same plain look."""
    figure.update_layout(height=height, margin=dict(l=10, r=10, t=50, b=10),
                         plot_bgcolor="white", paper_bgcolor="white",
                         font=dict(color=INK, size=14),
                         legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0,
                                     traceorder="normal"))
    figure.update_xaxes(gridcolor=GRID, zeroline=False, automargin=True,
                        title_standoff=12, fixedrange=True)
    figure.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True,
                        title_standoff=12, fixedrange=True)
    st.plotly_chart(figure, theme=None, config={"displayModeBar": False})


# ---------- Load the data ----------

st.set_page_config(page_title="AgentMeter", page_icon="⏱️", layout="centered")
st.title("AgentMeter")
st.markdown("Find the AI coding agent that gets your work done for the least money, "
            "**including the time your team spends fixing its mistakes**.")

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

st.subheader("Tell us about your work")
left, right = st.columns(2, gap="medium")
options = ["Any"] + [d.capitalize() for d in LEVELS if d in set(all_runs["difficulty"])]
level = left.segmented_control("How hard are your coding tasks?", options,
                               default="Any") or "Any"
per_month = right.number_input("How many tasks a month?", min_value=1, value=100, step=10)
rate = left.slider("What does an hour of a developer's time cost you? (₹)", 0, 3000,
                   config["developer_hourly_rate_inr"], step=50,
                   help="When an agent fails, a person has to fix the work. "
                        "This sets the price of that time.")
budget = right.number_input("Most you would pay an AI per task (₹, optional)",
                            min_value=0.0, value=None, step=1.0, placeholder="No limit",
                            help="Counts only what the AI company charges you.")

runs = all_runs if level == "Any" else all_runs[all_runs["difficulty"] == level.lower()]
table = summarise(runs, rate, attempts).set_index("agent").loc[order].reset_index()
table["passed"] = (table["success_rate"] * table["runs"] / 100).round().astype(int)
table["human_per_task"] = table["human_fix_cost"] / table["runs"]

choice, reason = recommend(table, float("inf") if budget is None else budget)
if choice:
    best = table.set_index("agent").loc[choice]
    text = (f"### Use {choice}\nExpect to pay about "
            f"**{monthly(best['true_cost_per_task'] * per_month)} a month** for "
            f"{per_month:,} tasks, fixes included.")
    others = table[(table["agent"] != choice)
                   & (table["true_cost_per_task"] > best["true_cost_per_task"])]
    if len(others):
        other = others.loc[others["true_cost_per_task"].idxmin()]
        saved = (other["true_cost_per_task"] - best["true_cost_per_task"]) * per_month
        text += f" That is about {monthly(saved)} less than {other['agent']}."
    st.success(text)
else:
    st.warning(reason)

for start in range(0, len(table), 3):
    for column, (_, row) in zip(st.columns(min(len(table), 3)),
                                table.iloc[start:start + 3].iterrows()):
        with column.container(border=True):
            st.metric(row["agent"], f"{monthly(row['true_cost_per_task'] * per_month)} / month")
            st.markdown(
                f"- **{row['passed']} of {row['runs']}** test runs passed\n"
                f"- **{row['avg_time_sec']:.0f} seconds** per task\n"
                f"- {monthly(row['avg_api_cost'] * per_month)} to the AI company\n"
                f"- {monthly(row['human_per_task'] * per_month)} of your team's time")

failures = table["runs"] - table["passed"]
gap = int(failures.max() - failures.min())
if 0 < gap <= 2:
    st.caption(f"⚠️ The agents are only {gap} failed run{'s' if gap > 1 else ''} apart, which "
               "can be luck. The AI price is measured. The cost of your team's time is a "
               "rough estimate.")

# ---------- The details, for those who want them ----------

compare, tested, trust = st.tabs(["Compare agents", "What they were tested on",
                                  "How we measured"])

with compare:
    st.markdown(f"**{make_insight(table)}**")

    st.markdown("##### What one task really costs")
    figure = go.Figure()
    for name, values, color in (("AI price", table["avg_api_cost"], API_COLOR),
                                ("Your team fixing failures", table["human_per_task"],
                                 HUMAN_COLOR)):
        figure.add_bar(y=table["agent"], x=values, name=name, width=0.5, orientation="h",
                       marker=dict(color=color, line=dict(width=2, color="white")),
                       hovertemplate=f"<b>%{{y}}</b><br>{name}: ₹%{{x:,.2f}} per task"
                                     "<extra></extra>")
    figure.add_scatter(y=table["agent"], x=table["true_cost_per_task"], mode="text",
                       text=[f" {rupees(v)}" for v in table["true_cost_per_task"]],
                       textposition="middle right", showlegend=False, hoverinfo="skip")
    figure.update_layout(barmode="stack")
    figure.update_yaxes(autorange="reversed", showgrid=False)
    figure.update_xaxes(title="₹ per task", nticks=6,
                        range=[0, max(table["true_cost_per_task"].max() * 1.25, 0.01)])
    show(figure, 150 + 60 * len(table))

    st.markdown("##### Does a higher price buy better results?")
    figure = go.Figure()
    for _, row in table.iterrows():
        figure.add_scatter(
            x=[row["avg_api_cost"]], y=[row["success_rate"]], name=row["agent"],
            mode="markers+text", text=[row["agent"]], textposition="bottom center",
            marker=dict(size=18, color=colors[row["agent"]], line=dict(width=2, color="white")),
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
        zmin=0, zmax=100, colorscale=BLUES, xgap=2, ygap=2, showscale=False,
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
