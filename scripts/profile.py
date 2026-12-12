"""Run from the repository root. Add --fetch to refresh configured services."""
import argparse
import base64
import json
import textwrap
from functools import lru_cache
from math import isqrt
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from urllib.parse import quote

from collect import refresh

ASSETS = Path("assets")
DASH = "—"
GREEN = "#72df83"
MUTED = "#adc1b2"
STYLE = """
text{font-family:'JetBrains Mono',monospace;fill:#eef3ee;font-weight:400}
text.accent{font-weight:600}text.window{font-family:Inter,sans-serif;font-weight:600}
.cursor{animation:blink 1s ease-in-out infinite}
.flame{transform-box:fill-box;transform-origin:center bottom;animation:burn 1.35s ease-in-out infinite alternate}
.cover{opacity:1;transform:scaleX(0);transform-box:fill-box;transform-origin:right;animation:uncover .4s steps(25,end) both}
.arrive{animation:appear .6s ease both}
@keyframes blink{50%{opacity:.12}} @keyframes burn{to{transform:scale(.94,1.08) rotate(3deg)}}
@keyframes uncover{from{transform:scaleX(1)}to{transform:scaleX(0)}} @keyframes appear{from{opacity:0}to{opacity:1}}
@media(prefers-reduced-motion:reduce){.cover{display:none}.flame,.cursor,.arrive{animation:none}}
"""


def txt(x, y, value, size=16, color=None, anchor="start", limit=None, cls=None):
    value = str(value)
    if limit and len(value) > limit:
        value = value[:limit-1] + "…"
    fill = f' style="fill:{color}"' if color else ""
    role = cls or ("accent" if color == GREEN else "")
    return f'<text class="{role}" x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}"{fill}>{escape(value)}</text>'


def picture(name, x, y, w, h, cls=""):
    encoded = base64.b64encode((ASSETS / "source" / (name + ".png")).read_bytes()).decode()
    return f'<image class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" xlink:href="data:image/png;base64,{encoded}"/>'


def cover(x, y, w, delay, height=22):
    return f'<rect class="cover" opacity="0" x="{x}" y="{y}" width="{w}" height="{height}" fill="#1e1e1e" style="animation-delay:{delay:.2f}s"/>'


def cursor(x, y):
    return f'<rect class="cursor" x="{x}" y="{y}" width="8" height="15" fill="#dae9dc"/>'


@lru_cache(maxsize=None)
def face(family, weight):
    stem = family.replace(" ", "") + ("-SemiBold" if weight == 600 else "-Regular")
    data = (ASSETS / "source" / "fonts" / (stem + ".woff")).read_bytes()
    encoded = base64.b64encode(data).decode()
    return f"@font-face{{font-family:'{family}';font-weight:{weight};src:url(data:font/woff;base64,{encoded}) format('woff')}}"


def card(name, w, h, title, body):
    fonts = face("JetBrains Mono", 400) + face("JetBrains Mono", 600)
    if name in ("terminal", "stack"):
        fonts += face("Inter", 600)
    (ASSETS / (name + ".svg")).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title><style>{fonts}{STYLE}</style><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="#1e1e1e" stroke="#7b847e"/>{body}</svg>\n')


def chrome():
    return ('<path d="M1 43H859" stroke="#69726c"/>' +
            ''.join(f'<circle cx="{22+i*22}" cy="22" r="6.5" fill="{c}"/>' for i,c in enumerate(["#ff605c","#ffbd44","#00ca4e"])) +
            txt(430, 28, "Kri311@svk . Alacritty", 16, anchor="middle", cls="window"))


def terminal(cfg, now):
    minutes = int((now-datetime.fromisoformat(cfg["uptime_start"])).total_seconds()//60)
    days, minutes = divmod(minutes, 1440)
    hours, minutes = divmod(minutes, 60)
    rows = ["Kri311@srikrishna", "────────────────────", "Host: Amrita Vishwa Vidyapeetham",
            "Locale: Coimbatore", "Kernel: B.Tech in AI & Data Science", "Workspace: Nitro ANV15-51 (V1.60)",
            "Environment: Xubuntu Linux", "Shell: Zsh × Alacritty", f"Uptime: {days:,}d {hours}h {minutes}m",
            "Focus: NLP · Reinforcement Learning", "System_State: Evolving", "Mindset: Think. Learn. Adapt."]
    body = chrome()+txt(22,76,"Kri311@github ~ %",16,MUTED)+txt(200,76,"whoami")+cover(199,56,62,.35)
    body += picture("hand",16,118,336,210)
    for band in range(12):
        body += cover(16,118+band*18,336,1+band*.18,18)
    for i,row in enumerate(rows):
        y = 103+i*20
        body += txt(365,y,row,16,GREEN if i==0 else None)+cover(365,y-16,len(row)*9.65+3,1+i*.29,20)
    body += '<g class="arrive" style="animation-delay:4.55s">'+txt(22,368,"Kri311@github ~ %",16,MUTED)+cursor(198,354)+'</g>'
    card("terminal",860,390,"whoami · Kri311",body)


def stack():
    rows = {"Languages":"Java Python C","Backend":"Node Spark Hadoop Flask","Frontend":"CSS HTML JavaScript",
            "AI/ML":"PyTorch TensorFlow sklearn","Miscellaneous":"AWS Kafka Azure Arch Cassandra Git"}
    body = chrome()+txt(22,77,"Kri311@github ~ %  cat .techstack",17)+cursor(372,63)
    for row,(label,items) in enumerate(rows.items()):
        y = 95+row*59
        body += txt(24,y+29,label,17)
        for col,item in enumerate(items.split()):
            x = 212+col*96
            if item in ("Flask","Kafka","AWS"):
                body += f'<rect x="{x-3}" y="{y-3}" width="46" height="46" rx="7" fill="#cbd5cb"/>'
            body += picture(item,x,y,40,40)
    card("stack",860,394,"Technology stack",body)


def project_assets():
    projects = [
        ("meiporul", "Meiporul", [
            "Groups English and Tamil news into events with E5 embeddings and DBSCAN.",
            "FastAPI and Next.js serve entity tags, topics and grounded bilingual summaries."]),
        ("achilles", "Achilles-Search", [
            "A Windows desktop file search engine written in C17. Its in-memory index",
            "returns results as you type, with zero dependencies."]),
        ("chess", "Quantum-chess-engine", [
            "Pairs classical chess evaluation with Qiskit. It uses Grover search on 8×8 boards",
            "and coordinate and measurement circuits on 3×3 and 2×2 boards."]),
        ("vacuum", "ros2-vacuum-robot-simulation", [
            "Simulates an autonomous vacuum in Gazebo Fortress with ROS 2 Humble.",
            "LiDAR guides obstacle avoidance, and RViz displays the robot’s path."])
    ]
    fonts = face("Inter", 400) + face("Inter", 600)
    style = fonts + "text{font-family:Inter,sans-serif;fill:#eef3ee}.body{fill:#bec8c2}"
    for slug, title, lines in projects:
        first = slug == "meiporul"
        for width in (860, 370):
            compact = width == 370
            copy = textwrap.wrap(" ".join(lines), width=39) if compact else lines
            top = 61 if first else 12
            margin = 16 if compact else 24
            height = top + 45 + len(copy)*23
            body = f'<text x="{margin}" y="36" font-size="25" font-weight="600">Featured projects</text>' if first else ""
            body += f'<text x="{margin}" y="{top+18}" font-size="{18 if compact else 20}" font-weight="600">{escape(title)}</text>'
            body += f'<path d="M{width-34} {top+18}l10 -10m-8 0h8v8" stroke="#9fc3aa" stroke-width="1.5" fill="none"/>'
            for i, line in enumerate(copy):
                body += f'<text class="body" x="{margin}" y="{top+45+23*i}" font-size="{16 if compact else 17}">{escape(line)}</text>'
            svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><title>{escape(title)}</title><style>{style}</style><rect width="{width}" height="{height}" fill="#1e1e1e"/>{body}</svg>'
            suffix = "-compact" if compact else ""
            (ASSETS / f"project-{slug}{suffix}.svg").write_text(svg+"\n")


def stamp(checked):
    return datetime.fromtimestamp(checked,timezone.utc).strftime("%d %b %Y · %H:%M UTC") if checked else "Awaiting first sync"


def terrain(g):
    weeks = g.get("weeks", [])
    counts = {(i,(datetime.fromisoformat(d).weekday()+1)%7):v for i,w in enumerate(weeks) for d,v in w}
    maximum = max(counts.values(),default=0)
    length=max(2,len(weeks))
    def point(i,j,height):
        return f"{48+i*280/(length-1)+j*10:.1f},{211-i*42/(length-1)+j*5-height*84/max(1,maximum):.1f}"
    # The faint net fixes the zero plane. Each brighter strand follows the daily counts.
    floor = []
    for i in range(0,length,2):
        floor.append(f"M{point(i,0,0)} L{point(i,6,0)}")
    for j in range(7):
        floor.append(f"M{point(0,j,0)} L{point(length-1,j,0)}")
    body = f'<path d="{" ".join(floor)}" fill="none" stroke="#48865c" stroke-width=".8"/>'
    strands = []
    for j in range(7):
        for i in range(length):
            if (i,j) not in counts:
                continue
            origin = point(i,j,counts[i,j])
            for neighbor in ((i+1,j),(i,j+1)):
                if neighbor in counts:
                    strands.append(f"M{origin} L{point(*neighbor,counts[neighbor])}")
    body += f'<path d="{" ".join(strands)}" fill="none" stroke="#64d97c" stroke-width="1" stroke-linecap="round" stroke-linejoin="round"/>'
    body+='<path d="M47 209V105 M47 209l60 31 283 -43" stroke="white" fill="none"/>'
    body+=txt(19,102,"z · count",12)+txt(39,248,"y · day",12)+txt(313,219,"x · week",12)
    if not weeks:
        body+=txt(196,170,"Calendar awaiting sync",16,MUTED,"middle")
    return body


def contributions(g,now):
    body=txt(20,33,".contributions",20,GREEN)+txt(20,65,f"Rolling year · {g.get('total',DASH)} contributions")+terrain(g)
    repo=g.get("repo","Latest commit awaiting sync")
    body+=txt(20,284,repo,16,GREEN,limit=40)
    if g.get("commit"):
        age=max(0,int((now-datetime.fromisoformat(g["commit"].replace("Z","+00:00"))).total_seconds()/3600))
        body+=txt(20,312,f"{age//24 if age>=48 else age}{'d' if age>=48 else 'h'} ago · {g['commits']} branch commits",15)
    body+=txt(20,367,stamp(g.get("checked")),13,MUTED)
    card("contributions",420,388,"GitHub contribution calendar",body)


def problems(state,s):
    body=''
    for i,name in enumerate(["leetcode","neetcode"]):
        v=state.get(name,{})
        supplied=s.get(name,{})
        if supplied and supplied.get("checked",0) >= int(v.get("submitted",0)):
            v=supplied
        y=30+i*186
        body+=txt(20,y,"."+name,20,GREEN)
        rows=[v.get("problem","Awaiting activity"),v.get("difficulty",DASH)+" · "+v.get("status",DASH),
              "Submissions for problem · "+str(v.get("attempts",DASH)),
              ("Longest streak" if "longest" in v else "Year streak")+" · "+str(v.get("longest",v.get("year_streak",DASH)))+" days"]
        for j,line in enumerate(rows):
            yy=y+32+j*26
            if j==1 and v.get("status"):
                status=str(v["status"]).lower()
                color="#72df83" if status in ("accepted","success","successful","solved","completed") else "#ffb84d" if status in ("pending","submitted") else "#ff736e"
                body+=f'<circle cx="27" cy="{yy-5}" r="5" fill="{color}"/>'
                body+=txt(40,yy,line,16,limit=36)
            else:
                body+=txt(20,yy,line,16,limit=38)
            body+=cover(20,yy-17,min(378,len(line)*9.8+4),.1+(i*4+j)*.27)
        body+=picture("fire",340,y+91,22,24,"flame")
        body+=txt(20,y+150,stamp(v.get("checked")),13,MUTED)
    card("problems",420,388,"Coding activity",body+cursor(390,351))


def ring(title,lines):
    body=txt(210,143,title,19,anchor="middle")+'<circle cx="210" cy="252" r="91" fill="#171b18" stroke="#2bb440" stroke-width="15"/>'
    body+=picture("fire",188,174,44,50,"flame")
    for i,line in enumerate(lines):
        body+=txt(210,253+i*23,line,18,anchor="middle",limit=16)
    return body


def services(state,s,cfg,now):
    duo={**state.get("duolingo",{}),**s.get("duolingo",{})}
    body=txt(20,33,".duolingo",20,GREEN)
    for i,c in enumerate(duo.get("courses",[])[:3]):
        metric=f"Score {c['score']}" if c.get("score") is not None else f"{c.get('xp',DASH)} XP"
        body+=txt(20,64+i*22,f"{c['name']} · {metric}",16,limit=38)
    if not duo.get("courses"):
        body+=txt(20,69,"Course scores awaiting sync",16,MUTED)
    body+=ring("Current streak",[str(duo.get("streak",DASH)),"days"])+txt(20,367,stamp(duo.get("checked")),13,MUTED)
    card("duolingo",420,388,"Duolingo courses and streak",body)
    p=state.get("monkey_profile",{})
    m=state.get("monkey_result",{})
    extra=s.get("monkeytype",{})
    presence="Presence unknown"
    if 0<=now.timestamp()-extra.get("seen",0)<=300:
        presence="Online" if extra.get("online") is True else "Offline"
    body=txt(20,33,".monkeytype",20,GREEN)+txt(400,33,presence,14,MUTED,"end")
    xp=p.get("xp")
    level="Level "+str(extra.get("level",(isqrt(392*xp+22801)-53)//98 if xp is not None else DASH))
    body+=txt(20,62,f"{cfg['monkeytype']} · {level}",16,limit=38)
    last=m.get("latest",{})
    body+=txt(20,88,f"Latest · {last.get('wpm',DASH)} wpm · {last.get('acc',DASH)}%")
    body+=txt(20,112,f"{last.get('language',DASH)} · {last.get('mode',DASH)} {last.get('mode2','')}",15,MUTED,limit=38)
    best=m.get("best",{})
    body+=ring("Best observed test",[f"{best.get('wpm',DASH)} wpm",f"{best.get('acc',DASH)}% acc.",best.get("language",DASH)])
    card("monkeytype",420,388,"Monkeytype activity",body+txt(20,367,stamp(m.get("checked")),13,MUTED))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch",action="store_true")
    args=parser.parse_args()
    cfg,state,s=(json.loads(Path("data",key+".json").read_text()) for key in ("config","state","supplement"))
    now=datetime.now(timezone.utc)
    if args.fetch:
        refresh(cfg,state,now)
    terminal(cfg,now)
    stack()
    project_assets()
    g=state.get("github",{})
    contributions(g,now)
    problems(state,s)
    services(state,s,cfg,now)
    profile=Path("Kri311.md").read_text()
    if g.get("branch"):
        url="https://github.com/"+quote(g["repo"])+"/commits/"+quote(g["branch"],safe="")+"/"
        profile=profile.replace("https://github.com/Kri311?tab=overview",url)
    Path("README.md").write_text(profile)
    if args.fetch:
        Path("data/state.json").write_text(json.dumps(state,indent=2,ensure_ascii=False)+"\n")


if __name__=="__main__":
    main()
