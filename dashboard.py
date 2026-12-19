"""The AgentMeter dashboard.

Run it with:  python -m streamlit run dashboard.py
"""
import plotly.graph_objects as go
import streamlit as st

from metrics import (RESULTS, comparable_runs, load_config, load_runs,
                     make_insight, recommend, summarise)

# Colours that colour-blind people can also tell apart. Each agent keeps its own.
AGENT_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600",
                "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
API_COLOR, HUMAN_COLOR = "#6a4ce2", "#f2a600"
BLUES = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
INK, GRID = "#191919", "#e6e6e6"


def show(figure, height):
    """Give every chart the same plain look."""
    figure.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10),
                         plot_bgcolor="white", paper_bgcolor="white",
                         font=dict(color=INK, size=14),
                         legend=dict(orientation="h", y=1.12, x=0, traceorder="normal"))
    figure.update_xaxes(gridcolor=GRID, zeroline=False, automargin=True, title_standoff=12)
    figure.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True, title_standoff=12)
    st.plotly_chart(figure, theme=None, config={"displayModeBar": False})


# ---------- Load the data ----------

st.set_page_config(page_title="AgentMeter", page_icon="⏱️", layout="wide")
st.title("AgentMeter")
st.caption("What does it really cost to get a coding task done?")

if not RESULTS.exists():
    st.info("No results yet. Run `python runner.py` first.")
    st.stop()
config = load_config()
runs = load_runs()
if runs.empty:
    st.info("There are no finished runs yet.")
    st.stop()

with st.sidebar:
    st.header("Settings")
    rate = st.slider("Developer cost (₹ per hour)", 0, 3000,
                     config["developer_hourly_rate_inr"], step=50,
                     help="Used for the time a person needs to fix a failed task.")
    st.caption("Move this to see how the ranking changes when human time is "
               "cheaper or more expensive.")

# Always the same agent order as config.yaml, so colours never change.
order = [a["name"] for a in config["agents"] if a["name"] in set(runs["agent"])]
runs, notes = comparable_runs(runs[runs["agent"].isin(order)])
order = [name for name in order if name in set(runs["agent"])]
attempts = config["attempts_per_task"]
table = summarise(runs, rate, attempts).set_index("agent").loc[order].reset_index()
colors = {a["name"]: AGENT_COLORS[i % 8] for i, a in enumerate(config["agents"])}

# ---------- Headline and cards ----------

st.success(f"**{make_insight(table)}**", icon="💡")
for note in notes:
    st.caption(f"Note: {note}")

best = table.loc[table["true_cost_per_task"].idxmin()]
fastest = table.loc[table["avg_time_sec"].idxmin()]
reliable = table.sort_values(["success_rate", "consistency", "true_cost_per_task"],
                             ascending=[False, False, True]).iloc[0]
cards = st.columns(4)
cards[0].metric("Best value", best["agent"], border=True,
                help="Lowest true cost per task: API cost plus human fix cost.")
cards[0].caption(f"₹{best['true_cost_per_task']:,.2f} true cost per task")
if table["cost_per_success"].notna().any():
    cheapest = table.loc[table["cost_per_success"].idxmin()]
    cards[1].metric("Cheapest per success", cheapest["agent"], border=True,
                    help="API cost only, divided by the number of successful runs.")
    cards[1].caption(f"₹{cheapest['cost_per_success']:,.2f} API cost per success")
cards[2].metric("Most reliable", reliable["agent"], border=True,
                help="Highest success rate.")
cards[2].caption(f"{reliable['success_rate']:.0f}% of runs passed")
cards[3].metric("Fastest", fastest["agent"], border=True, help="Shortest average run.")
cards[3].caption(f"{fastest['avg_time_sec']:.0f} seconds per run")

# ---------- Which agent should I use? ----------

st.subheader("Which agent should I use?")
left, right = st.columns([1, 2], gap="large")
levels = [d for d in ("easy", "medium", "hard") if d in set(runs["difficulty"])]
difficulty = left.selectbox("How hard is your task?", levels, index=len(levels) - 1)
budget = left.number_input("API budget per task (₹)", min_value=0.0, value=20.0, step=1.0)
choice, reason = recommend(
    summarise(runs[runs["difficulty"] == difficulty], rate, attempts), budget)
if choice:
    right.success(f"### Use {choice}\n{reason}")
else:
    right.warning(reason)

# ---------- Leaderboard ----------

st.subheader("Leaderboard")
money = st.column_config.NumberColumn
st.dataframe(
    table.sort_values("true_cost_per_task"), hide_index=True,
    column_order=["agent", "true_cost_per_task", "success_rate", "avg_api_cost",
                  "cost_per_success", "avg_time_sec", "consistency", "human_fix_cost",
                  "wasted_spend", "runs"],
    column_config={
        "agent": "Agent",
        "runs": "Runs",
        "success_rate": money("Success rate", format="%.0f%%"),
        "avg_api_cost": money("API cost per run", format="₹%.2f"),
        "avg_time_sec": money("Time per run", format="%.0f s"),
        "cost_per_success": money("API cost per success", format="₹%.2f"),
        "wasted_spend": money("Wasted API spend", format="₹%.2f",
                              help="API money spent on runs that failed."),
        "human_fix_cost": money("Human fix cost", format="₹%.0f",
                                help="Estimated cost of a person fixing all failed runs."),
        "true_cost_per_task": money("True cost per task", format="₹%.2f",
                                    help="(API cost + human fix cost) ÷ number of runs."),
        "consistency": money("Consistency", format="%.0f%%",
                             help="Share of tasks that passed on every attempt."),
    })
st.caption("Click a column name to sort.")

# ---------- Charts ----------

left, right = st.columns(2, gap="large")
with left:
    st.subheader("Price against success")
    figure = go.Figure()
    for _, row in table.iterrows():
        figure.add_scatter(
            x=[row["avg_api_cost"]], y=[row["success_rate"]], name=row["agent"],
            mode="markers+text", text=[row["agent"]], textposition="bottom center",
            marker=dict(size=18, color=colors[row["agent"]], line=dict(width=2, color="white")),
            hovertemplate=f"<b>{row['agent']}</b><br>₹%{{x:.2f}} per run<br>"
                          "%{y:.0f}% passed<extra></extra>")
    figure.update_xaxes(title="API cost per run (₹)", rangemode="tozero",
                        range=[0, table["avg_api_cost"].max() * 1.15])
    figure.update_yaxes(title="Success rate (%)", range=[0, 108])
    figure.update_layout(showlegend=False)
    show(figure, 380)
    st.caption("Top left is best: cheap and successful.")

with right:
    st.subheader("Where the money goes")
    per_run_human = table["human_fix_cost"] / table["runs"]
    figure = go.Figure()
    for name, values, color in (("API cost", table["avg_api_cost"], API_COLOR),
                                ("Human fix cost", per_run_human, HUMAN_COLOR)):
        figure.add_bar(x=table["agent"], y=values, name=name, width=0.45,
                       marker=dict(color=color, line=dict(width=2, color="white")),
                       hovertemplate=f"<b>%{{x}}</b><br>{name}: ₹%{{y:,.2f}} per task"
                                     "<extra></extra>")
    figure.add_scatter(x=table["agent"], y=table["true_cost_per_task"], mode="text",
                       text=[f"₹{v:,.2f}" for v in table["true_cost_per_task"]],
                       textposition="top center", showlegend=False, hoverinfo="skip")
    figure.update_layout(barmode="stack")
    figure.update_yaxes(title="₹ per task", rangemode="tozero",
                        range=[0, max(table["true_cost_per_task"].max() * 1.15, 0.01)])
    show(figure, 380)
    st.caption("Average per task. The number on top is the true cost.")

st.subheader("Which tasks did each agent solve?")
passed = runs.pivot_table(index="task_id", columns="agent", values="success", aggfunc="sum")
done = runs.pivot_table(index="task_id", columns="agent", values="success", aggfunc="count")
level = runs.drop_duplicates("task_id").set_index("task_id")["difficulty"]
tasks = sorted(passed.index, key=lambda t: (["easy", "medium", "hard"].index(level[t]), t))
passed, done = passed.loc[tasks, order], done.loc[tasks, order]
labels = [f"{t.split('_', 2)[2].replace('_', ' ')} ({level[t]})" for t in tasks]
rates = passed / done * 100
figure = go.Figure(go.Heatmap(
    z=rates.values, x=order, y=labels, zmin=0, zmax=100, colorscale=BLUES, xgap=2, ygap=2,
    text=[[f"{int(p)} of {int(d)}" if d == d else "" for p, d in zip(*pair)]
          for pair in zip(passed.values, done.values)],
    texttemplate="%{text}", colorbar=dict(title="Passed", ticksuffix="%"),
    hovertemplate="<b>%{x}</b><br>%{y}<br>%{text} runs passed<extra></extra>"))
figure.update_yaxes(autorange="reversed", showgrid=False)
figure.update_xaxes(side="top", showgrid=False)
show(figure, 90 + 34 * len(tasks))

st.caption(
    f"Based on {len(runs)} runs of {runs['task_id'].nunique()} small Python tasks. "
    "Human fix times are estimates. API cost is from OpenRouter's bill, or tokens × list price for Claude models.")
