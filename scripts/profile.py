"""Run from the repository root. Add --fetch to refresh configured services."""
import argparse
import base64
import json
import re
import textwrap
from datetime import datetime, timezone
from functools import lru_cache
from html import escape
from math import cos, isqrt, pi
from pathlib import Path
from struct import unpack
from urllib.parse import quote

from collect import refresh

ASSETS = Path("assets")
SOURCE = ASSETS / "source"
DASH = "—"
SCREEN = "#1e1e1e"
INK = "#eef3ee"
MUTED = "#9fb3a5"
GREEN = "#72df83"
AMBER = "#ffb84d"
RED = "#ff736e"
EDGE = "#7b847e"
RULE = "#939c95"
NET = ["#1f2a22", "#264d33", "#28653b", "#2c7d45", "#3fa75b", "#58c971", "#8df09c"]
# Every panel is drawn twice. The compact drawing is served to screens up to 600 px wide.
WIDE, COMPACT = 860, 370
CARD, CARD_COMPACT = 420, 210
CARD_HEIGHT = {CARD: 396, CARD_COMPACT: 292}

STYLE = """
text{font-family:'JetBrains Mono',monospace;font-variant-ligatures:none;fill:#eef3ee;font-weight:400}
text.bold{font-weight:600}text.window{font-family:Inter,sans-serif;font-weight:600}
.cursor{animation:blink 1s ease-in-out infinite}
.ride{animation:ride .4s both}
.brief{animation:hold 1s}
.flame{transform-box:fill-box;transform-origin:center bottom;animation:burn 1.35s ease-in-out infinite alternate}
.cover{opacity:1;transform:scaleX(0);transform-box:fill-box;transform-origin:right;animation:uncover .4s steps(25,start) both}
.arrive{animation:arrive .5s ease-out both}
.draw{animation:draw 1.3s cubic-bezier(.3,.7,.2,1) .3s both}
@keyframes blink{50%{opacity:.12}}
@keyframes ride{from{transform:translateX(var(--from))}}
@keyframes hold{0%,96%{opacity:1}to{opacity:0}}
@keyframes burn{to{transform:scale(.94,1.08) rotate(3deg)}}
@keyframes uncover{from{transform:scaleX(1)}to{transform:scaleX(0)}}
@keyframes arrive{from{opacity:0;transform:translateY(5px)}}
@keyframes draw{from{stroke-dashoffset:100}}
@media(prefers-reduced-motion:reduce){.cover{display:none}.flame,.cursor,.ride,.brief,.arrive,.draw{animation:none}}
"""


# --- drawing primitives -------------------------------------------------------------------

def advance(size):
    """JetBrains Mono sets every glyph on a 0.6 em advance."""
    return size * .6


def txt(x, y, value, size=15, color=None, anchor="start", limit=None, cls=""):
    value = str(value)
    if limit and len(value) > limit:
        value = value[:limit-1].rstrip() + "…"
    attrs = f' class="{cls}"' if cls else ""
    attrs += f' text-anchor="{anchor}"' if anchor != "start" else ""
    attrs += f' style="fill:{color}"' if color else ""
    return f'<text x="{x:g}" y="{y:g}" font-size="{size:g}"{attrs}>{escape(value)}</text>'


@lru_cache(maxsize=None)
def png(name):
    data = (SOURCE / (name + ".png")).read_bytes()
    return unpack(">II", data[16:24]), base64.b64encode(data).decode()


def picture(name, x, y, w, h, cls=""):
    role = f' class="{cls}"' if cls else ""
    return f'<image{role} x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" xlink:href="data:image/png;base64,{png(name)[1]}"/>'


def cover(x, y, w, h, delay, duration, steps):
    return (f'<rect class="cover" opacity="0" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{SCREEN}" '
            f'style="animation-delay:{delay:.2f}s;animation-duration:{duration:.2f}s;animation-timing-function:steps({steps},start)"/>')


def typed(x, y, value, size=15, delay=0, duration=.4, color=None, limit=None, cls=""):
    """Text revealed one character at a time, left to right.

    The steps jump at their start. Chrome can skip the closing frame of an animation inside an SVG image,
    which would leave the last character covered if the final step only landed at the very end.
    """
    shown = min(len(str(value)), limit or 999)
    return (txt(x, y, value, size, color, limit=limit, cls=cls) +
            cover(x-1, y-size, shown*advance(size)+3, size*1.36, delay, duration, max(1, shown)))


def block(x, y, size=15, cls="cursor"):
    return f'<rect class="{cls}" x="{x:g}" y="{y-size*.86:g}" width="{advance(size):.1f}" height="{size*1.1:.1f}" fill="#dae9dc"/>'


def arrive(body, delay):
    return f'<g class="arrive" style="animation-delay:{delay:.2f}s">{body}</g>'


def prompt(x, y, command="", size=15, delay=.35, stay=True):
    """The shell prompt. The block cursor rides along while the command is typed."""
    lead = "Kri311@github ~ % "
    start = x + len(lead)*advance(size)
    body = txt(x, y, lead.rstrip(), size, MUTED)
    if not command:
        return body + block(start, y, size)
    length = len(command)*advance(size)
    spent = len(command)*.07
    body += typed(start, y, command, size, delay, spent)
    motion = f"--from:-{length:.1f}px;animation-delay:{delay:.2f}s;animation-duration:{spent:.2f}s;animation-timing-function:steps({len(command)},start)"
    tail = block(start+length+3, y, size)
    if not stay:
        tail = f'<g class="brief" opacity="0">{tail}</g>'
    return body + f'<g class="ride" style="{motion}">{tail}</g>'


@lru_cache(maxsize=None)
def face(family, weight):
    stem = family.replace(" ", "") + ("-SemiBold" if weight == 600 else "-Regular")
    encoded = base64.b64encode((SOURCE / "fonts" / (stem + ".woff")).read_bytes()).decode()
    return f"@font-face{{font-family:'{family}';font-weight:{weight};src:url(data:font/woff;base64,{encoded}) format('woff')}}"


def save(name, w, h, title, body, top=True, bottom=True):
    """Write one panel. A panel without a top or bottom edge continues into its neighbour."""
    y = 1 if top else -40
    end = h-1 if bottom else h+40
    fonts = face("JetBrains Mono", 400) + face("JetBrains Mono", 600)
    if 'class="window"' in body:
        fonts += face("Inter", 600)
    frame = f'<rect x="1" y="{y}" width="{w-2}" height="{end-y}" rx="12" fill="{SCREEN}" stroke="{EDGE}"/>'
    (ASSETS / (name + ".svg")).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title><style>{fonts}{STYLE}</style>{frame}{body}</svg>\n')


def chrome(w):
    small = w == COMPACT
    h, r, gap = (34, 5, 17) if small else (44, 6.5, 22)
    lights = "".join(f'<circle cx="{(18 if small else 24)+i*gap}" cy="{h/2:g}" r="{r}" fill="{c}"/>'
                     for i, c in enumerate(["#ff605c", "#ffbd44", "#00ca4e"]))
    return (f'<path d="M1.5 {h}V13A11.5 11.5 0 0 1 13 1.5H{w-13}A11.5 11.5 0 0 1 {w-1.5} 13V{h}Z" fill="#282b28"/>'
            f'<path d="M1 {h}H{w-1}" stroke="#4c554e"/>' + lights +
            txt(w/2, h/2+(4.5 if small else 5.5), "Kri311@svk . Alacritty", 12.5 if small else 15, anchor="middle", cls="window"))


# --- full-width windows -------------------------------------------------------------------

def hand(x, y, width, delay, duration):
    """Adam's hand as live text, typed row by row."""
    rows = (SOURCE / "hand.txt").read_text().rstrip("\n").split("\n")
    step = width / max(map(len, rows))
    size, pitch = step/.6, step*2
    body = f'<g xml:space="preserve" font-size="{size:.3f}">'
    for i, row in enumerate(rows):
        lead = len(row) - len(row.lstrip())
        body += f'<text x="{x+lead*step:.1f}" y="{y+(i+.8)*pitch:.1f}" style="fill:#8fe49b;white-space:pre">{escape(row.strip())}</text>'
    body += "</g>"
    each = duration/len(rows)
    for i, row in enumerate(rows):
        body += cover(x-1, y+i*pitch-.4, len(row)*step+3, pitch+.8, delay+i*each, each*3, 18)
    return body


def terminal(cfg, now):
    minutes = int((now-datetime.fromisoformat(cfg["uptime_start"])).total_seconds()//60)
    days, minutes = divmod(minutes, 1440)
    hours, minutes = divmod(minutes, 60)
    facts = [("Host", "Amrita Vishwa Vidyapeetham"), ("Locale", "Coimbatore"),
             ("Kernel", "B.Tech in AI & Data Science"), ("Workspace", "Nitro ANV15-51 (V1.60)"),
             ("Environment", "Xubuntu Linux"), ("Shell", "Zsh × Alacritty"),
             ("Uptime", f"{days:,} days, {hours} hours, {minutes} mins"), ("Focus", "NLP · Reinforcement Learning"),
             ("System_State", "Evolving"), ("Mindset", "Think. Learn. Adapt.")]
    for w in (WIDE, COMPACT):
        small = w == COMPACT
        x, y, size, pitch = (20, 276, 12.5, 21) if small else (438, 122, 15.5, 23)
        body = chrome(w) + prompt(20 if small else 24, 62 if small else 78, "whoami", 13 if small else 15.5, stay=False)
        body += hand(20, 82, 330, 1, 2.4) if small else hand(24, 148, 386, 1, 2.6)
        name = "Kri311@srikrishna"
        body += typed(x, y, name, size, 1, .3, GREEN, cls="bold")
        rule = len(name)*advance(size)
        body += f'<path d="M{x} {y+pitch*.42:.1f}h{rule:.1f}" stroke="{EDGE}"/>' + cover(x-1, y+pitch*.42-2, rule+2, 4, 1.25, .25, 17)
        column = x + 13.5*advance(size)
        for i, (key, value) in enumerate(facts):
            yy = y + (i+1.25)*pitch
            start = 1.4+i*.29
            body += typed(x, yy, key, size, start, .12, GREEN) + typed(column, yy, value, size, start+.1, .25)
        foot = y + (len(facts)+1.4)*pitch
        side = 14 if small else 18
        body += arrive("".join(f'<rect x="{x+i*(side+4)}" y="{foot-side*.7:.1f}" width="{side}" height="{side}" rx="3" fill="{c}"/>'
                               for i, c in enumerate(NET[1:])), 4.3)
        end = foot + (40 if small else 34)
        body += arrive(prompt(20 if small else 24, end, size=13 if small else 15.5), 4.5)
        save("terminal"+"-compact"*small, w, round(end+24), "whoami · Kri311", body)


def projects():
    entries = [
        ("meiporul", "Meiporul", "FastAPI · Next.js",
         "A multilingual news pipeline that clusters English and Tamil coverage into events using E5 embeddings and "
         "DBSCAN, with NER, topic tagging and grounded bilingual summaries, served through FastAPI and Next.js."),
        ("achilles", "Achilles-Search", "C17 · Windows",
         "A native Windows desktop file search engine in pure C17. It builds an in-memory index of your files and "
         "returns results instantly as you type, with no dependencies."),
        ("chess", "Quantum-chess-engine", "Python · Qiskit",
         "A Python project that pairs a classical chess engine with Qiskit circuit simulation, using Grover search to "
         "pick among the best-scoring moves on 8×8 and gate-level coordinate and measurement circuits on 3×3 and 2×2 boards."),
        ("vacuum", "ros2-vacuum-robot-simulation", "ROS 2 · Gazebo",
         "A ROS 2 Humble simulation of an autonomous vacuum cleaning robot in Gazebo Fortress that avoids obstacles "
         "using LiDAR data and tracks its path in RViz.")]
    for w in (WIDE, COMPACT):
        small = w == COMPACT
        suffix = "-compact"*small
        edge = 20 if small else 24
        trunk = edge + 5
        x = edge + (22 if small else 32)
        line = f'stroke="{RULE}" stroke-width="1.2" fill="none"'
        top = 90 if small else 112
        head = chrome(w) + prompt(edge, 62 if small else 78, "cat .projects", 13 if small else 15.5)
        head += txt(edge, top, "Featured projects", 14.5 if small else 17, cls="bold")
        head += f'<path d="M{trunk} {top+12}V{top+40}" {line}/>'
        save("projects"+suffix, w, top+18, "Featured projects", head, bottom=False)
        for i, (slug, title, tools, copy) in enumerate(entries):
            last = i == len(entries)-1
            size, pitch, y = (12.5, 19, 24) if small else (15, 23, 28)
            lines = textwrap.wrap(copy, int((w-edge-x)/advance(size)), break_on_hyphens=False)
            first = y + (40 if small else 27)
            height = first + (len(lines)-1)*pitch + (28 if last else 16)
            bend = y-5
            tree = f"M{trunk} -2V{bend-6}q0 6 6 6H{x-8}" + ("" if last else f"M{trunk} {bend-8}V{height+2}")
            body = f'<path d="{tree}" {line}/>'
            copyset = txt(x, y, title, 14.5 if small else 17, GREEN, cls="bold")
            arrow = w-edge-10
            copyset += f'<path d="M{arrow} {y}l9 -9m-7.5 0h7.5v7.5" stroke="{GREEN}" stroke-width="1.6" fill="none"/>'
            copyset += txt(x, y+19, tools, 11.5, MUTED) if small else txt(arrow-14, y, tools, 13, MUTED, "end")
            for j, row in enumerate(lines):
                copyset += txt(x, first+j*pitch, row, size, "#d3ddd5")
            save(f"project-{slug}{suffix}", w, height, title, body+arrive(copyset, .9+i*.15), top=False, bottom=last)


def stack():
    # Every shelf holds five entries, so the tiles form a full grid that ends on the window's right margin.
    shelves = {"Languages": "Python C Java Bash CUDA", "Backend": "FastAPI Node PostgreSQL Redis Spark",
               "Frontend": "Next React JavaScript HTML CSS", "AI/ML": "PyTorch HuggingFace sklearn OpenCV NumPy",
               "Miscellaneous": "Qiskit ROS CMake GitHubActions Git"}
    names = {"Node": "Node.js", "Spark": "Apache Spark", "Next": "Next.js", "HuggingFace": "Hugging Face",
             "sklearn": "scikit-learn", "ROS": "ROS 2", "GitHubActions": "GitHub Actions"}
    for w in (WIDE, COMPACT):
        small = w == COMPACT
        edge, left, gap, high, art = (20, 20, 5, 72, 30) if small else (24, 188, 12, 84, 38)
        wide = (w-edge-left-4*gap)/5
        body = chrome(w) + prompt(edge, 62 if small else 78, "cat .techstack", 13 if small else 15.5)
        top, row = (86, high+30) if small else (102, high+gap)
        for i, (label, items) in enumerate(shelves.items()):
            y = top + i*row
            body += txt(edge, y+6, label, 12.5, GREEN) if small else txt(edge, y+high/2+5, label, 15.5, GREEN)
            y += 15 if small else 0
            for j, item in enumerate(items.split()):
                x = left + j*(wide+gap)
                middle = x + wide/2
                (pw, ph), _ = png(item)
                # Equal optical size: marks share one area, and none may outgrow the art box.
                scale = min(art*1.3/pw, art*1.08/ph, art/(pw*ph)**.5)
                iw, ih = pw*scale, ph*scale
                cell = f'<rect x="{x:.1f}" y="{y}" width="{wide:.1f}" height="{high}" rx="{9 if small else 12}" fill="#272b28" stroke="#3b443d"/>'
                cell += picture(item, round(middle-iw/2, 1), round(y+(24 if small else 33)-ih/2, 1), round(iw, 1), round(ih, 1))
                name = names.get(item, item)
                if small:
                    lines = ["scikit-", "learn"] if item == "sklearn" else name.split(" ") if len(name) > 10 else [name]
                    for k, line in enumerate(lines):
                        cell += txt(round(middle, 1), y+(59 if len(lines) == 1 else 54+k*10.5), line, 9, "#c3cfc6", "middle")
                else:
                    cell += txt(round(middle, 1), y+high-12, name, 12, "#c3cfc6", "middle")
                body += arrive(cell, 1.2+i*.12+j*.05)
        end = top + 4*row + high + (15 if small else 0)
        save("stack"+"-compact"*small, w, end+(20 if small else 24), "Technology stack", body)


def dividers():
    for w, card, suffix, stroke in ((WIDE, CARD, "", 1.5), (COMPACT, CARD_COMPACT, "-compact", 1.2)):
        def rule(name, width, height, path):
            (ASSETS / (name + suffix + ".svg")).write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height}" viewBox="0 0 {width:g} {height}">'
                f'<path d="{path}" stroke="{RULE}" stroke-width="{stroke}" fill="none"/></svg>\n')
        # An inline image shorter than the 24 px text line would leave a gap, so every rule is drawn taller than that.
        gutter = 34 if w == WIDE else 28
        rule("divider", w, 28, f"M0 14H{w}")
        # The cards fill 49% of the column on each side of a 2% gutter, so the rules cross at its centre.
        rule("divider-cross", w, gutter, f"M0 {gutter//2}H{w}M{w/2:g} 0V{gutter}")
        width = round(card*2/49, 3)
        rule("divider-vertical", width, CARD_HEIGHT[card], f"M{width/2:g} 0V{CARD_HEIGHT[card]}")


# --- activity cards -----------------------------------------------------------------------

def layout(w):
    """Margin, heading size, body size and note size of a card."""
    return (22, 18, 15, 12) if w == CARD else (13, 14, 11.5, 9.5)


def heading(w, name, y=None):
    pad, big, _, _ = layout(w)
    return txt(pad, y or (36 if w == CARD else 27), name, big, GREEN, cls="bold")


def stamp(w, checked):
    pad, _, _, note = layout(w)
    if not checked:
        return ""
    form = "synced %d %b %Y · %H:%M UTC" if w == CARD else "%d %b %Y · %H:%M UTC"
    return txt(pad, CARD_HEIGHT[w]-(20 if w == CARD else 14), datetime.fromtimestamp(checked, timezone.utc).strftime(form), note, MUTED)


def surface(weeks, box, note):
    """The rolling year as a net over real calendar days, with one peak for each busy day."""
    x0, y0, along, depth, rise = box
    counts = {(i, (datetime.fromisoformat(d).weekday()+1) % 7): v for i, w in enumerate(weeks) for d, v in w}
    top = max(counts.values(), default=0)
    last = max(1, len(weeks)-1)
    fine = 2
    size = "" if note < 11 else "wide"

    def height(i, j):
        # Cosine easing between neighbouring days keeps every daily count exact at its own knot.
        a, b = int(i), int(j)
        s, t = (1-cos(pi*(i-a)))/2, (1-cos(pi*(j-b)))/2
        at = lambda p, q: counts.get((p, q), 0)
        value = (at(a, b)*(1-s)+at(a+1, b)*s)*(1-t) + (at(a, b+1)*(1-s)+at(a+1, b+1)*s)*t
        return (value/top)**.72 if top else 0

    def point(i, j, z=0):
        return x0+i/last*along[0]+j/6*depth[0], y0+i/last*along[1]+j/6*depth[1]-z*rise

    def path(*points):
        return "M"+"L".join(f"{x:.1f} {y:.1f}" for x, y in points)

    axis = f'stroke="{INK}" stroke-width="{1 if size else .8}" fill="none" stroke-linecap="round"'
    body = f'<path d="{path(point(0, 0, 1.12), point(0, 0))}" {axis}/>'
    # Back to front, so nearer slopes hide what stands behind them.
    for i in reversed(range(last)):
        groups = {}
        strip = ""
        for a in reversed(range(fine)):
            for b in range(6*fine):
                corners = [(i+(a+p)/fine, (b+q)/fine) for p, q in ((0, 0), (1, 0), (1, 1), (0, 1))]
                zs = [height(*c) for c in corners]
                level = min(len(NET)-1, int(max(zs)*(len(NET)-1)+.999)) if max(zs) else 0
                shape = path(*(point(*c, z) for c, z in zip(corners, zs)))+"Z"
                if groups.get("level") == level:
                    groups["d"] += shape
                else:
                    strip += flush(groups)
                    groups = {"level": level, "d": shape}
        strip += flush(groups)
        body += f'<g class="arrive" style="animation-delay:{.3+i*.028:.2f}s">{strip}</g>'
    months, seen = f'<path d="{path(point(0, 0), point(0, 6), point(last, 6))}" {axis}/>', None
    for i, week in enumerate(weeks[:-2]):
        first = datetime.fromisoformat(week[0][0])
        if first.month == seen:
            continue
        shown = seen is not None and first.month % (2 if size else 3) == 1
        seen = first.month
        x, y = point(i, 6)
        months += f'<path d="M{x:.1f} {y:.1f}l1.5 4" {axis}/>'
        if shown:
            months += txt(round(x+3, 1), round(y+note+3, 1), first.strftime("%b"), note-1, MUTED)
    for j, day in ((0, "Sun"), (3, "Wed")):
        x, y = point(0, j)
        months += f'<path d="M{x:.1f} {y:.1f}l-4 1.5" {axis}/>'
        if size:
            months += txt(round(x-6, 1), round(y+7, 1), day, note-1, MUTED, "end")
    x, y = point(0, 0, 1)
    months += f'<path d="M{x-4:.1f} {y:.1f}h4" {axis}/>' + txt(round(x+5, 1), round(y+1, 1), f"{top} max", note-1, MUTED)
    if size:
        x, y = point(last, 6)
        months += txt(round(x+6, 1), round(y+4, 1), "x", note, INK) + txt(round(x0-3, 1), round(y0-1.12*rise-7, 1), "z", note, INK)
        x, y = point(0, 6)
        months += txt(round(x-6, 1), round(y+8, 1), "y", note, INK, "end")
    return body+months


def flush(group):
    if not group:
        return ""
    level = group["level"]
    fill = "#1b211d" if not level else NET[max(0, level-2)]
    return f'<path d="{group["d"]}" fill="{fill}" stroke="{NET[max(1, level)]}" stroke-width=".6" stroke-linejoin="round"/>'


def ago(moment, now):
    hours = max(0, int((now-datetime.fromisoformat(moment.replace("Z", "+00:00"))).total_seconds()//3600))
    if hours >= 48:
        return f"{hours//24} days ago"
    return f"{hours} hr{'s'*(hours != 1)} ago" if hours else "just now"


def contributions(g, cfg, now):
    for w in (CARD, CARD_COMPACT):
        wide = w == CARD
        pad, _, size, note = layout(w)
        total = f"{g['total']:,}" if "total" in g else DASH
        body = heading(w, ".contributions")
        y = 63 if wide else 45
        body += txt(pad, y, "Total contributions" if wide else "Past year", size, MUTED)
        body += txt(w-pad, y, total, size, anchor="end", cls="bold")
        if g.get("weeks"):
            body += surface(g["weeks"], (58, 206, (262, -40), (62, 62), 92) if wide else (18, 146, (146, -22), (28, 34), 66), note)
        else:
            body += txt(w/2, 180 if wide else 130, "awaiting first sync", size, MUTED, "middle")
        if g.get("commit"):
            y = 322 if wide else 226
            repo = g["repo"].removeprefix(cfg["github"]+"/")
            line = f"{repo} · {g['commits']:,} commits" if wide else repo
            body += txt(pad, y, "Latest commit"+(" · "+ago(g["commit"], now) if wide else ""), size, MUTED)
            line = line if len(line) <= (40 if wide else 24) else line[:39 if wide else 23]+"…"
            y += 25 if wide else 16
            body += txt(pad, y, line, size, GREEN, cls="bold")
            end = pad+len(line)*advance(size)
            body += f'<path d="M{pad} {y+4.5}H{end:.1f}" stroke="{GREEN}" stroke-width="1"/>'
            if wide:
                body += block(end+5, y, size)
            else:
                body += txt(pad, y+16, f"{g['commits']:,} commits · {ago(g['commit'], now).removesuffix(' ago')}", size-1, INK)
        save("contributions"+"-compact"*(not wide), w, CARD_HEIGHT[w], "GitHub contribution calendar", body+stamp(w, g.get("checked")))


def problems(state, s):
    entries = []
    for name in ("leetcode", "neetcode"):
        v = state.get(name, {})
        supplied = s.get(name, {})
        if supplied and supplied.get("checked", 0) >= int(v.get("submitted", 0)):
            v = supplied
        entries.append((name, v))
    for w in (CARD, CARD_COMPACT):
        wide = w == CARD
        pad, _, size, note = layout(w)
        pitch, half = (31, 184) if wide else (21, 131)
        column = pad+15*advance(size) if wide else pad
        chars = int((w-pad-column)/advance(size))
        body, clock = "", .1
        for i, (name, v) in enumerate(entries):
            top = (36 if wide else 27)+i*half
            body += heading(w, "."+name, top)
            y = top+(27 if wide else 20)-pitch
            rows = []
            if v.get("problem"):
                rows.append(("Last problem", v["problem"]))
            if v.get("status"):
                rows.append(("Status", " · ".join(filter(None, (v["status"], v.get("difficulty"))))))
            if v.get("attempts") is not None:
                rows.append(("Submissions", str(v["attempts"]) + ("" if wide else " submissions")))
            streak = v.get("longest", v.get("year_streak"))
            if streak is not None:
                kind = "Longest streak" if "longest" in v else "Year streak"
                rows.append((kind, f"{streak} day{'s'*(streak != 1)}" + ("" if wide else " · "+kind.split()[0].lower())))
            if not rows:
                y += pitch
                notice = f"cat: .{name}: awaiting first sync" if wide else "awaiting first sync"
                body += typed(pad, y, notice, size, clock, .5, MUTED)
                end = pad+len(notice)*advance(size)
            for key, value in rows:
                y += pitch
                indent = 0
                if wide:
                    body += txt(pad, y, key, size, MUTED)
                if key == "Status":
                    word = v["status"].lower()
                    color = GREEN if word in ("accepted", "success", "successful", "solved", "completed") else AMBER if word in ("pending", "submitted") else RED
                    indent = 16 if wide else 13
                    body += f'<circle cx="{column+(5 if wide else 4)}" cy="{y-size*.34:.1f}" r="{5 if wide else 4}" fill="{color}"/>'
                if "streak" in key:
                    indent = 20 if wide else 15
                    side = 17 if wide else 13
                    body += picture("fire", column-1, round(y-side*.88, 1), round(side*.78, 1), side, "flame")
                body += typed(round(column+indent, 1), y, value, size, clock, .26, limit=chars-(2 if indent else 0))
                end = column+indent+min(len(value), chars-(2 if indent else 0))*advance(size)
                clock += .26
        split = half+(4 if wide else 5)
        body += f'<path d="M{pad} {split}H{w-pad}" stroke="#4c554e" stroke-dasharray="3 5"/>'
        body += arrive(block(end+5, y, size), 2.2)
        checked = max((v.get("checked", 0) for _, v in entries), default=0)
        save("problems"+"-compact"*(not wide), w, CARD_HEIGHT[w], "Coding activity", body+stamp(w, checked))


def ring(w, title, share, lines):
    """A streak or record inside a ring that draws itself once. The arc length shows the share."""
    wide = w == CARD
    cx, cy, r, stroke = (w/2, 259, 82, 13) if wide else (w/2, 185, 56, 9)
    circle = f'cx="{cx:g}" cy="{cy}" r="{r}" fill="none" stroke-width="{stroke}"'
    body = txt(cx, cy-r-(26 if wide else 18), title, 16 if wide else 11.5, anchor="middle")
    body += f'<circle {circle} stroke="#26392b"/>'
    body += (f'<circle class="draw" {circle} stroke="#2bb440" pathLength="100" stroke-dasharray="{share if share < 100 else 101:.2f} 100" '
             f'transform="rotate(-90 {cx:g} {cy})"/>')
    crowded = len(lines) > 2
    side = (38 if crowded else 44) if wide else (26 if crowded else 30)
    body += picture("fire", round(cx-side*.385, 1), cy-r+(15 if wide else 10), round(side*.77, 1), side, "flame")
    y = cy+((8 if crowded else 20) if wide else (6 if crowded else 13))
    for size, line in lines:
        size = size if wide else size*.68
        reach = max(abs(y-cy), abs(y-size*.75-cy))
        chord = 2*(max(0, (r-stroke/2)**2-reach**2))**.5 - (12 if wide else 8)
        body += txt(cx, round(y, 1), line, round(size, 1), anchor="middle", limit=int(chord/advance(size)), cls="bold" if line == lines[0][1] else "")
        y += 22 if wide else 15
    return body


def duolingo(state, s):
    duo = {**state.get("duolingo", {}), **s.get("duolingo", {})}
    courses = sorted(duo.get("courses", []), key=lambda c: c.get("xp") or 0, reverse=True)[:2]
    for w in (CARD, CARD_COMPACT):
        wide = w == CARD
        pad, _, size, note = layout(w)
        body = heading(w, ".duolingo")
        for i, c in enumerate(courses):
            y = (63 if wide else 47)+i*(25 if wide else 18)
            name = c["name"].split(" (")[0]
            x = pad
            if (SOURCE / f"flag-{name.lower()}.png").exists():
                (pw, ph), _ = png("flag-"+name.lower())
                fw = 20 if wide else 15
                body += picture("flag-"+name.lower(), pad, round(y-size*.36-fw*ph/pw/2, 1), fw, round(fw*ph/pw, 1))
                x += fw+(8 if wide else 5)
            score = f"Score {c['score']}" if c.get("score") is not None else f"{c['xp']:,} XP" if c.get("xp") is not None else DASH
            body += txt(x, y, name, size, limit=22 if wide else 11) + txt(w-pad, y, score, size, anchor="end", cls="bold")
        if not courses:
            body += txt(pad, 63 if wide else 47, "awaiting first sync", size, MUTED)
        streak = duo.get("streak")
        body += ring(w, "Current streak", 100 if streak else 0, [(32, DASH if streak is None else f"{streak:,}"), (15, "day gone" if streak == 1 else "days gone")])
        save("duolingo"+"-compact"*(not wide), w, CARD_HEIGHT[w], "Duolingo courses and streak", body+stamp(w, duo.get("checked")))


def tongue(language):
    return language[:1].upper()+language[1:].replace("_", " ")


def monkeytype(state, s, cfg, now):
    xp = state.get("monkey_profile", {}).get("xp")
    m = state.get("monkey_result", {})
    extra = s.get("monkeytype", {})
    level = extra.get("level", (isqrt(392*xp+22801)-53)//98 if xp is not None else None)
    last, best = m.get("latest", {}), m.get("best", {})
    for w in (CARD, CARD_COMPACT):
        wide = w == CARD
        pad, _, size, note = layout(w)
        body = heading(w, ".monkeytype")
        if 0 <= now.timestamp()-extra.get("seen", 0) <= 300:
            online = extra.get("online") is True
            body += txt(w-pad, 35 if wide else 26, ("Online" if online else "Offline") if wide else "", 13, anchor="end")
            body += f'<circle cx="{w-pad-(62 if online else 70) if wide else w-pad-5}" cy="{31 if wide else 22}" r="{5 if wide else 4}" fill="{GREEN if online else RED}"/>'
        y = 63 if wide else 47
        body += txt(pad, y, cfg["monkeytype"], size)
        if level is not None:
            label = f"{level}"
            pw = len(label)*advance(size-1)+(12 if wide else 9)
            x = pad+(len(cfg["monkeytype"])+1)*advance(size)
            body += f'<rect x="{x:.1f}" y="{y-size*.92:.1f}" width="{pw:.1f}" height="{size*1.26:.1f}" rx="{size*.3:.1f}" fill="#1f7d38"/>'
            body += txt(round(x+pw/2, 1), y-.3, label, size-1, "#ffffff", "middle", cls="bold")
        if last:
            speed = f"{last['wpm']:g} wpm · {last['acc']:g}%"
            style = f"{tongue(last['language'])} · {last['mode']} {last['mode2']}"
            if wide:
                body += txt(pad, y+25, "Latest", size, MUTED) + txt(w-pad, y+25, speed, size, anchor="end", cls="bold")
                body += txt(w-pad, y+45, style, 12.5, MUTED, "end", limit=44)
            else:
                body += txt(pad, y+18, speed, size, cls="bold")
        body += ring(w, "Best observed test", best.get("acc", 0), [(20, f"{best['wpm']:g} wpm"), (15, f"{best['acc']:g}% acc."), (14, tongue(best["language"]))] if best else [(20, DASH)])
        save("monkeytype"+"-compact"*(not wide), w, CARD_HEIGHT[w], "Monkeytype activity", body+stamp(w, m.get("checked")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    cfg, state, s = (json.loads(Path("data", key+".json").read_text()) for key in ("config", "state", "supplement"))
    now = datetime.now(timezone.utc)
    if args.fetch:
        refresh(cfg, state, now)
    g = state.get("github", {})
    terminal(cfg, now)
    projects()
    stack()
    dividers()
    contributions(g, cfg, now)
    problems(state, s)
    duolingo(state, s)
    monkeytype(state, s, cfg, now)
    profile = Path("Kri311.md").read_text()
    if g.get("branch"):
        url = "https://github.com/"+quote(g["repo"])+"/commits/"+quote(g["branch"], safe="")+"/"
        profile = profile.replace("https://github.com/Kri311?tab=overview", url)
    Path("README.md").write_text(profile)
    if args.fetch:
        Path("data/state.json").write_text(json.dumps(state, indent=2, ensure_ascii=False)+"\n")


if __name__ == "__main__":
    main()
