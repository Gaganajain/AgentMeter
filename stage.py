"""The animated entrance: rings of screens, and a round room with a person standing inside.

Everything on the screens is real: our test tasks, prices, times and results. It is only HTML;
the movement is in look.css.
"""
from base64 import b64encode
from html import escape

# The person, seen from behind. The legs take a few steps, then stand still.
PERSON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 320">
<style>
.l, .r { transform-box: fill-box; transform-origin: top; animation: step .5s ease-in-out 4 alternate; }
.r { animation-delay: -.5s; }
@keyframes step { from { transform: scaleY(.9); } to { transform: scaleY(1); } }
@media (prefers-reduced-motion: reduce) { .l, .r { animation: none; } }
</style>
<defs>
<linearGradient id="coat" x1="0" x2="1"><stop offset="0" stop-color="#ffb938"/>
<stop offset=".12" stop-color="#2b3a60"/><stop offset=".5" stop-color="#131c33"/>
<stop offset=".88" stop-color="#2b3a60"/><stop offset="1" stop-color="#8fb5ff"/></linearGradient>
<linearGradient id="leg" x1="0" x2="1"><stop offset="0" stop-color="#3a4a74"/>
<stop offset=".4" stop-color="#0c1220"/><stop offset="1" stop-color="#2b3a60"/></linearGradient>
</defs>
<path class="l" fill="url(#leg)" d="M38 168 L60 168 L58 240 L55 304 Q55 312 46 312 L36 312 Q33 306 40 300 L38 240 Z"/>
<path class="r" fill="url(#leg)" d="M60 168 L82 168 L82 240 L80 300 Q87 306 84 312 L74 312 Q65 312 65 304 L62 240 Z"/>
<path fill="url(#coat)" d="M50 52 L70 52 Q74 60 88 64 Q97 67 99 80 L106 140 L104 172 Q100 180 95 172 L94 142
 L88 104 L87 182 Q60 190 33 182 L32 104 L26 142 L25 172 Q20 180 16 172 L14 140 L21 80 Q23 67 32 64 Q46 60 50 52 Z"/>
<path fill="#c98f6b" d="M52 40 H68 V56 Q60 62 52 56 Z"/>
<path fill="#1b1512" d="M60 8 Q79 8 79 28 Q79 46 69 49 Q60 52 51 49 Q41 46 41 28 Q41 8 60 8 Z"/>
</svg>"""


def screens(runs, title_of):
    """What the screens show: (kind, big text, small text), one list entry per screen."""
    content = []
    for task, group in runs.groupby("task_id"):
        for agent, tries in group.groupby("agent"):
            name = agent.replace("Claude ", "")
            content += [("dark", title_of(task), f"{int(tries['success'].sum())} of {len(tries)} passed"),
                        ("code", "", ""),
                        ("blue", f"₹{tries['cost_inr'].mean():.2f}", name),
                        ("light", f"{tries['wall_time_sec'].mean():.0f} sec", title_of(task)),
                        ("amber", name, title_of(task))]
    return content


def panes(content, count, skip):
    """count screens spread around a circle."""
    html = ""
    for i in range(count):
        kind, big, small = content[(i * 7 + skip) % len(content)]
        html += (f'<div class="pane {kind}" style="--a:{i * 360 / count:.2f}deg">'
                 f"<b>{escape(big)}</b><span>{escape(small)}</span></div>")
    return html


def rings(content, extra=""):
    circles = "".join(f'<div class="ring r{n}">{panes(content, 13, n * 3)}</div>' for n in (1, 2, 3))
    return f'<div class="rings {extra}" aria-hidden="true">{circles}</div>'


def entrance(content):
    return f"""<div class="stage">{rings(content)}
  <div class="center"><h1>Which AI should build your idea?</h1></div></div>"""


def room(content, task_count):
    rows = "".join(f'<div class="row w{n}">{panes(content, 13, n * 6)}</div>' for n in (1, 2, 3))
    person = b64encode(PERSON.encode()).decode()
    return f"""<div class="stage">
  <div class="room" aria-hidden="true"><div class="wall">{rows}</div></div>
  <div class="floor" aria-hidden="true"></div>
  <img class="person" alt="" src="data:image/svg+xml;base64,{person}">
  {rings(content, "fly")}
  <div class="say left"><h2>AI can write your software.</h2>
    <p>But which AI? They differ in price, speed and mistakes.</p></div>
  <div class="say right"><h2>We put them to the test.</h2>
    <p>The same {task_count} tasks for each AI, every answer checked, the real cost added up.</p></div>
</div>"""
