"""The AgentMeter dashboard.

Run it with:  python -m streamlit run dashboard.py

The page follows the questions a visitor has, in this order:
1. I have an idea. Which agent should build it, how accurate is it, and what does it cost?
2. I know my workload. What will I pay every month?
3. The details: the models, the tests and how we measured.
"""
from base64 import b64encode
from html import escape

import plotly.graph_objects as go
import streamlit as st

from advisor import AdvisorError, make_plan
from metrics import (HERE, RESULTS, comparable_runs, likely_accuracy, load_config, load_runs,
                     make_insight, plan_costs, recommend, summarise)

# Colours that colour-blind people can also tell apart. Each agent keeps its own.
AGENT_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600",
                "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
API_COLOR, HUMAN_COLOR = "#2f63d8", "#e08a00"
BLUES = ["#d6e3fb", "#93b4f2", "#5686e6", "#2f63d8", "#1b3a80"]
INK, GRID, PAGE = "#16233f", "#d8e0ee", "#f3f6fb"
LEVELS = ["easy", "medium", "hard"]

# Example teams: (tasks a month, developer cost per hour in ₹)
EXAMPLES = {"Freelancer": (30, 500), "Startup": (200, 800), "Big company": (2000, 1500)}

# Example ideas for the planner
IDEAS = {
    "Food delivery": "An app where home cooks sell lunch boxes to nearby offices, with weekly "
                     "subscriptions and online payment.",
    "Clinic bookings": "A website where patients book, move and cancel doctor appointments, and "
                       "get reminders. The clinic sees a calendar for every doctor.",
    "Shared expenses": "An app for flatmates to split rent and bills, see who owes what, and "
                       "settle up every month.",
}

# Which of the 7 bars light up for each digit:  a=top, then clockwise, g=middle
BARS = {"a": "6,2 28,2 24,7 10,7", "b": "30,4 30,25 25,22 25,9", "c": "30,29 30,50 25,45 25,32",
        "d": "6,52 28,52 24,47 10,47", "e": "4,29 4,50 9,45 9,32", "f": "4,4 4,25 9,22 9,9",
        "g": "6,27 10,24 24,24 28,27 24,30 10,30"}
DIGITS = {"0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg", "5": "acdfg",
          "6": "acdefg", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
FRAMES = 18  # pictures in the animation of a running meter
RACE_SECONDS = 8  # how long the race at the top of the page takes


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


def running(old, new):
    """The numbers a meter shows on its way from the old amount to the new one."""
    if old == new:
        return []
    steps = []
    for i in range(FRAMES):
        value = old + (new - old) * (1 - (1 - i / FRAMES) ** 3)  # fast first, then slower
        steps.append((i * 50, 50, f"{round(value) if new >= 10 else round(value, 2):,}"))
    return steps


def meter_display(steps, text, cells):
    """A fare meter display. It shows every step (start ms, length ms, number), then the text."""
    frames = "".join(f'<g class="frame" style="animation-delay:{start:.0f}ms;'
                     f'animation-duration:{length:.0f}ms">{digit_shapes(number, cells)}</g>'
                     for start, length, number in steps)
    ghosts = "".join(f'<polygon transform="translate({cell * 40})" points="{points}"/>'
                     for cell in range(cells) for points in BARS.values())
    wait = round(steps[-1][0] + steps[-1][1]) if steps else 0
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cells * 40} 60" fill="#ffb938">
<style>
.frame {{ visibility: hidden; animation: show 1ms; }}
.final {{ animation: hide {wait}ms; }}
@keyframes show {{ from, to {{ visibility: visible; }} }}
@keyframes hide {{ from, to {{ visibility: hidden; }} }}
@media (prefers-reduced-motion: reduce) {{ .frame, .final {{ animation: none; }} }}
</style>
<g fill="#2a2a33">{ghosts}</g>{frames}<g class="final">{digit_shapes(text, cells)}</g></svg>"""
    # Streamlit removes drawings from a page, but it does allow them as an image.
    image = b64encode(svg.encode()).decode()
    return f'<img alt="{text}" src="data:image/svg+xml;base64,{image}">'


def accuracy_range(row):
    low, high = likely_accuracy(row["passed"], row["runs"])
    return f"{low:.0f}% to {high:.0f}%"


def duration(minutes):
    return f"{minutes:.0f} minute{'' if round(minutes) == 1 else 's'}" if minutes < 90 else f"{minutes / 60:.1f} hours"


def html_table(header, rows):
    """A simple table. The first column holds the row names."""
    def line(cells, tag):
        return "".join(f"<{tag}>{escape(str(cell))}</{tag}>" for cell in cells)
    body = "".join(f"<tr><th>{escape(row[0])}</th>{line(row[1:], 'td')}</tr>" for row in rows)
    return (f'<div class="scroll"><table class="facts"><thead><tr>{line(header, "th")}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def meter(row, results, cells, is_best):
    """One fare meter: the monthly cost, what it consists of, and a lamp for every run."""
    cost = row["true_cost_per_task"] * per_month
    shown = st.session_state.setdefault("shown", {})  # what each meter showed before
    display = meter_display(running(shown.get(row["agent"], 0), cost), monthly(cost)[1:], cells)
    fresh = "" if row["agent"] in shown else " fresh"  # lamps light up on the first visit only
    shown[row["agent"]] = cost
    flag = '<span class="flag">Best fare</span>' if is_best else ""
    lamps = "".join(f'<i class="{"" if passed else "fail"}" style="animation-delay:{i * 25}ms"></i>'
                    for i, passed in enumerate(results))
    st.html(f"""
<div class="meter">
  <div class="top"><span class="agent">{escape(row['agent'])}</span>{flag}</div>
  <div class="window">{display}<span>rupees<br>a month</span></div>
  <div class="parts">
    <span>Accuracy <b>{row['success_rate']:.0f}%</b></span>
    <span>AI price <b>{monthly(row['avg_api_cost'] * per_month)}</b></span>
    <span>Your team fixing failures <b>{monthly(row['human_per_task'] * per_month)}</b></span>
    <span>Time per task <b>{row['avg_time_sec']:.0f} seconds</b></span>
  </div>
  <div class="lamps{fresh}" style="grid-template-rows: repeat({attempts}, auto)" aria-hidden="true">{lamps}</div>
  <small>{row['passed']} of {row['runs']} tries passed. One column is one task, one lamp is one
  try. On many more tasks like these, expect {accuracy_range(row)}.</small>
</div>""")


def race(runs, order):
    """Replay our real results: every agent does all tasks in a row, sped up to a few seconds."""
    lanes = {}
    for agent in order:
        tasks = runs[runs["agent"] == agent].groupby("task_id").agg(
            seconds=("wall_time_sec", "mean"), cost=("cost_inr", "mean"), passed=("success", "all"))
        lanes[agent] = tasks.assign(end=tasks["seconds"].cumsum(), total=tasks["cost"].cumsum())
    longest = max(lane["end"].iloc[-1] for lane in lanes.values())
    speed = RACE_SECONDS / longest

    html = ""
    for agent, lane in lanes.items():
        finish = lane["end"].iloc[-1]
        ends = [0] + [end * speed * 1000 for end in lane["end"]]
        costs = ["0.00"] + [f"{total:.2f}" for total in lane["total"]]
        steps = [(ends[i], ends[i + 1] - ends[i], costs[i]) for i in range(len(lane))]
        dots = "".join(
            f'<i class="{"" if task.passed else "fail"}" style="left:max(14px, {task.end / longest * 100:.1f}%);'
            f'animation-delay:{task.end * speed:.2f}s"></i>' for task in lane.itertuples())
        html += f"""
<div class="lane">
  <div class="name">{escape(agent)}</div>
  <div class="fare"><span>₹</span>{meter_display(steps, costs[-1], 4)}</div>
  <div class="track">
    <b style="width:{finish / longest * 100:.1f}%;animation-duration:{finish * speed:.2f}s"></b>{dots}
  </div>
  <div class="done" style="animation-delay:{finish * speed:.2f}s">Finished in
    {int(finish // 60)} min {int(finish % 60)} s</div>
</div>"""
    count = len(next(iter(lanes.values())))
    cheap = min(lanes, key=lambda name: lanes[name]["total"].iloc[-1])
    fast = min(lanes, key=lambda name: lanes[name]["end"].iloc[-1])
    times = lanes[fast]["total"].iloc[-1] / lanes[cheap]["total"].iloc[-1]
    result = (f"{escape(cheap)} was both faster and cheaper." if cheap == fast else
              f"{escape(fast)} was faster, but its AI price was {times:.0f} times higher.")
    return f"""<div class="race">{html}
  <p class="result" style="animation-delay:{RACE_SECONDS}s">{result}</p>
  <p class="note">A replay of our real tests, sped up {1 / speed:.0f} times. Every dot is one of {count} tasks
  finished. A red ring is a task that failed at least once.</p></div>"""


def pros_and_cons(agent, overall, runs):
    """Good points, weak points and a tip for one agent, all worked out from our results."""
    me, others = overall.loc[agent], overall.drop(agent)
    good, bad, pick = [], [], []
    if others.empty:
        return good, bad, pick
    cheapest, fastest = others["avg_api_cost"].idxmin(), others["avg_time_sec"].idxmin()
    price, best_price = me["avg_api_cost"], others.loc[cheapest, "avg_api_cost"]
    time, best_time = me["avg_time_sec"], others.loc[fastest, "avg_time_sec"]

    if price < best_price:
        good.append(f"Lowest AI price: {rupees(price)} a task. {cheapest} costs "
                    f"{best_price / price:.0f} times more.")
        pick.append("you want the lowest bill or have many tasks")
    else:
        bad.append(f"Higher AI price: {rupees(price)} a task, {price / best_price:.0f} times more "
                   f"than {cheapest}.")
    failed = runs[(runs["agent"] == agent) & ~runs["success"].astype(bool)]
    if failed.empty:
        good.append(f"Passed all {me['runs']:.0f} test runs, hard tasks included.")
    else:
        where = ", ".join(task_title(task) for task in failed["task_id"].unique())
        good.append(f"Passed {me['passed']:.0f} of {me['runs']:.0f} test runs.")
        bad.append(f"Failed {len(failed)} of {me['runs']:.0f} test runs, on: {where}.")
    if time < best_time:
        good.append(f"Fastest: {time:.0f} seconds a task, against {best_time:.0f} for {fastest}.")
        pick.append("someone is waiting for every answer and speed matters more than price")
    else:
        bad.append(f"Slower: {time:.0f} seconds a task, against {best_time:.0f} for {fastest}.")
    return good, bad, pick


def pros_and_cons_for(agent, plan, costs, runs):
    """The same for one idea: its own cost, its hard parts and the tests most like it."""
    costs = costs.set_index("agent")
    me, others = costs.loc[agent], costs.drop(agent)
    good, bad, pick = [], [], []
    if others.empty:
        return good, bad, pick
    mine = runs[runs["agent"] == agent]
    cheapest, fastest = others["ai_price"].idxmin(), others["minutes"].idxmin()
    price, other_price = me["ai_price"], others.loc[cheapest, "ai_price"]
    cheaper = price < other_price
    (good if cheaper else bad).append(
        f"The AI work for this build costs about {monthly(price)}, against "
        f"{monthly(other_price)} with {cheapest}.")
    if cheaper:
        pick.append("you want to keep your first version cheap")

    passed_tests = []
    for test in dict.fromkeys(part["similar"] for part in plan["parts"] if part.get("similar")):
        tries = mine.loc[mine["task_id"] == test, "success"].astype(bool)
        if len(tries) and tries.all():
            passed_tests.append(task_title(test))
        elif len(tries):
            parts = " and ".join(p["name"] for p in plan["parts"] if p.get("similar") == test)
            bad.append(f"Failed {(~tries).sum()} of {len(tries)} tries at {task_title(test)}, our "
                       f"closest test to: {parts}.")
    if passed_tests:
        good.append(f"Passed every try at our tests most like your idea: {', '.join(passed_tests)}.")

    hard_parts = [part for part in plan["parts"] if part["level"] == "hard"]
    known = ", ".join(part["name"] for part in hard_parts if part.get("similar"))
    unknown = ", ".join(part["name"] for part in hard_parts if not part.get("similar"))
    hard = mine.loc[mine["difficulty"] == "hard", "success"].astype(bool)
    if known and len(hard) and hard.all():
        good.append(f"Passed all {len(hard)} hard test runs, a good sign for: {known}.")
    elif known and len(hard):
        bad.append(f"Failed {(~hard).sum()} of {len(hard)} hard test runs, so have a person check: "
                   f"{known}.")
    if unknown:
        bad.append(f"Not proven on your hardest parts: {unknown}. We have no similar test.")

    gap = round(others.loc[fastest, "minutes"]) - round(me["minutes"])  # as shown above
    if gap > 0:
        good.append(f"Done about {duration(gap)} sooner than {fastest}.")
        if not cheaper:
            extra = monthly(round(price) - round(other_price))
            pick.append(f"saving about {duration(gap)} is worth {extra} more")
    elif gap < 0:
        bad.append(f"Takes about {duration(-gap)} longer than {fastest}.")
    return good, bad, pick


def pros_cards(agents, points_for):
    """Pros and cons side by side. points_for(agent) gives good points, weak points and tips."""
    cards = ""
    for agent in agents:
        good, bad, pick = points_for(agent)
        lists = "".join(
            f"<h3>{title}</h3><ul class='{kind}'>"
            f"{''.join(f'<li>{escape(point)}</li>' for point in points)}</ul>"
            for title, kind, points in (("Pros", "good", good), ("Cons", "bad", bad)) if points)
        tip = f"<p><b>Pick it if</b> {escape(' or '.join(pick))}.</p>" if pick else ""
        cards += f'<div class="option"><span class="agent">{escape(agent)}</span>{lists}{tip}</div>'
    return f'<div class="options proscons">{cards}</div>'


def use_idea():
    """Put the chosen example in the text box."""
    if st.session_state.idea_example:
        st.session_state.idea = IDEAS[st.session_state.idea_example]


def show_plan(plan, levels, overall, runs, rate, is_new):
    """The answer for a founder: which agent, how accurate, how much, and what gets built."""
    if not plan["parts"]:
        st.warning(plan["summary"] or plan["watch_out"] or "Please describe your idea.")
        return
    costs = plan_costs(plan["parts"], levels)
    best = costs.loc[costs["true_cost"].idxmin()]
    with st.container(key="plan"):
        st.html(f"""<h2 class="verdict">Build it with {escape(best['agent'])}</h2>
<p class="lead">{escape(plan['summary'])} We estimate <b>{best['tasks']} small coding tasks</b> for
a first version. In our tests, {escape(best['agent'])} got
<b>{best['accuracy']:.0f}%</b> right at these difficulty levels.</p>""")
        untested = [p for p in plan["parts"] if not p.get("similar")]
        if sum(p["tasks"] for p in untested) >= best["tasks"] / 2:
            st.warning("Most of this idea is unlike anything we tested, so treat the accuracy and "
                       "cost below as a rough guess.")
        cards = ""
        for _, row in costs.iterrows():
            low, high = likely_accuracy(*overall.loc[row["agent"], ["passed", "runs"]])
            flag = '<span class="flag">Best fit</span>' if row["agent"] == best["agent"] else ""
            cards += f"""
<div class="option">
  <div class="top"><span class="agent">{escape(row['agent'])}</span>{flag}</div>
  <div class="score"><b>{row['accuracy']:.0f}%</b> accuracy at your difficulty</div>
  <div class="bar"><b style="width:{row['accuracy']:.1f}%"></b>
    <i style="left:{low:.1f}%;width:{high - low:.1f}%"></i></div>
  <p>Likely {low:.0f}% to {high:.0f}% with more tasks (striped)</p>
  <dl><div><dt>AI price</dt><dd>{monthly(row['ai_price'])}</dd></div>
    <div><dt>With fixing its mistakes</dt><dd>{monthly(row['true_cost'])}</dd></div>
    <div><dt>AI working time</dt><dd>{duration(row['minutes'])}</dd></div></dl>
</div>"""
        fresh = " fresh" if is_new else ""  # the plan builds itself up once, not on every click
        st.html(f'<div class="options{fresh}">{cards}</div>')
        st.markdown("##### Pros and cons for your idea")
        st.html(pros_cards(costs["agent"],
                           lambda agent: pros_and_cons_for(agent, plan, costs, runs)))
        right, left = st.columns([3, 2], gap="large")
        with left:
            if plan["watch_out"]:
                st.markdown("##### Have a person check this")
                st.html(f"<p class='lead'>{escape(plan['watch_out'])}</p>")
        with right:
            st.markdown("##### What has to be built")
            st.html(f"<div class='parts-list{fresh}'>" + "".join(
                f"<div class='part' style='animation-delay:{.3 + i * .12:.2f}s'><b>{escape(p['name'])}</b><span>{p['tasks']} {p['level']} "
                f"task{'s' if p['tasks'] > 1 else ''}</span><p>{escape(p['why'])} <i>"
                f"{'Closest test: ' + task_title(p['similar']) if p.get('similar') else 'No similar test'}"
                "</i></p></div>"
                for i, p in enumerate(plan["parts"])) + "</div>")
        st.caption(f"The list of parts is an AI's guess. Accuracy, price and time come from our "
                   f"tests on small Python tasks, with a developer at ₹{rate:,} per hour. Design, "
                   "hosting, testing the whole product and talking to customers are not included.")
        lines = [f"# {plan['summary']}", "", f"Suggested AI: {best['agent']}", ""]
        lines += [f"- {p['name']}: {p['tasks']} {p['level']} tasks. {p['why']}"
                  for p in plan["parts"]]
        lines += ["", f"Check carefully: {plan['watch_out']}", ""]
        lines += [f"{row['agent']}: {row['accuracy']:.0f}% accuracy, {monthly(row['ai_price'])} AI "
                  f"price, {monthly(row['true_cost'])} with fixes" for _, row in costs.iterrows()]
        lines += ["", "Estimates by AgentMeter, based on small test tasks."]
        st.download_button("Download this plan", "\n".join(lines), "build-plan.md", "text/markdown")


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

st.html(f"""
<div class="roof">
  <div>
    <div class="brand">AgentMeter</div>
    <h1 class="headline">Which AI should build your idea?</h1>
    <p class="intro">Describe what you want to build. You get the right AI coding agent, how
    accurate it is, and what it really costs, based on tests we ran ourselves.</p>
  </div>
  {race(all_runs, order)}
</div>""")

# ---------- 1. I have an idea ----------

with st.container(key="idea_box"):
    st.subheader("What are you building?")
    st.pills("Try an example", list(IDEAS), key="idea_example", on_change=use_idea)
    with st.form("planner", border=False):
        idea = st.text_area("Your idea, in your own words", key="idea", max_chars=2000, height=100,
                            placeholder="Who is it for, and what should they be able to do?")
        asked = st.form_submit_button("Plan my build", type="primary")
    st.caption("Your text is sent to Claude, an AI by Anthropic, to make the plan.")
plan_area = st.container()  # filled in below, when the developer cost is known

# ---------- 2. I know my workload ----------

st.html('<h2 class="section">Already coding with AI? Check your monthly bill</h2>')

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

by_level = summarise(all_runs, rate, attempts, by=("agent", "difficulty"))
overall = summarise(all_runs, rate, attempts).set_index("agent").loc[order]
overall["passed"] = (overall["success_rate"] * overall["runs"] / 100).round().astype(int)
with plan_area:
    if asked and not idea.strip():
        st.warning("Write a sentence about your idea first, or pick an example.")
    elif asked:
        try:
            with st.spinner("Splitting your idea into tasks..."):
                st.session_state.plan = make_plan(idea)
        except AdvisorError as problem:
            st.session_state.pop("plan", None)
            st.error(str(problem))
    if "plan" in st.session_state:
        show_plan(st.session_state.plan, by_level, overall, all_runs, rate, is_new=asked)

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

# ---------- Pros and cons ----------

if not st.session_state.get("plan", {}).get("parts"):  # a plan has its own pros and cons
    st.html('<h2 class="section">Pros and cons of each AI</h2>')
    st.html(pros_cards(order, lambda agent: pros_and_cons(agent, overall, all_runs)))
    st.caption("These are general. Describe your idea at the top to see the pros and cons for "
               "what you are building.")

# ---------- The details, for those who want them ----------

compare, models, tested, trust = st.tabs(["Compare agents", "Meet the models",
                                          "What they were tested on", "How we measured"])

with models:
    st.markdown("Everything here is measured by us, except the list prices.")
    prices = {names[a["name"]]: a for a in config["agents"]}
    strong = {name: [] for name in order}
    for column, better, words in (("avg_api_cost", "min", "lowest price"),
                                  ("avg_time_sec", "min", "fastest"),
                                  ("success_rate", "max", "most tests passed")):
        strong[getattr(overall[column], f"idx{better}")()].append(words)
    level_rate = by_level.pivot(index="difficulty", columns="agent", values="success_rate")
    rows = [["Strong points"] + [", ".join(strong[n]).capitalize() or "-" for n in order],
            ["Accuracy in our tests"] + [f"{overall.loc[n, 'success_rate']:.0f}%" for n in order],
            ["Likely accuracy with more tasks"] + [accuracy_range(overall.loc[n]) for n in order]]
    rows += [[f"Accuracy on {d} tasks"] + [f"{level_rate.loc[d, n]:.0f}%" for n in order]
             for d in LEVELS if d in level_rate.index]
    rows += [["Time per task"] + [f"{overall.loc[n, 'avg_time_sec']:.0f} seconds" for n in order],
             ["AI price per task"] + [rupees(overall.loc[n, "avg_api_cost"]) for n in order],
             ["List price, 1 million tokens in"] + [f"${prices[n]['price_input']:.2f}" for n in order],
             ["List price, 1 million tokens out"]
             + [f"${prices[n]['price_output']:.2f}" for n in order]]
    st.html(html_table([""] + order, rows))
    st.caption("A token is a small piece of text, roughly three quarters of an English word. "
               "Likely accuracy is a range, because a small test can be lucky. Large or "
               "unusual projects can be harder than our test tasks.")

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
                marker=dict(size=18, color=colors[row["agent"]], line=dict(width=2, color=PAGE)),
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
