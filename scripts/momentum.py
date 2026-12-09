#!/usr/bin/env python3
"""Render assets/momentum.svg: contribution totals and streaks in Space Grotesk.

Glyphs come from scripts/glyphs.json (Space Grotesk outlines at em=100), so the
card needs no font to be installed wherever it is viewed.
"""
import json, os, sys, urllib.request
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = json.load(open(os.path.join(ROOT, "scripts", "glyphs.json")))

BG, RING, ACCENT = "#0E0A06", "#D9A040", "#E8A33D"
BIG, LABEL, SUB, DIV = "#F7EADA", "#EADCC6", "#8A7D6B", "#3A2A14"


def measure(text, size, w="r"):
    f = G[w]
    return sum(f[c][0] for c in text if c in f) * size / 100.0


def draw(text, size, x, y, fill, w="r", anchor="middle"):
    f = G[w]
    if anchor == "middle":
        x -= measure(text, size, w) / 2.0
    s, cur, out = size / 100.0, x, []
    for c in text:
        if c not in f:
            continue
        adv, d = f[c]
        if d.strip():
            out.append(f'<path transform="translate({cur:.1f},{y}) scale({s:.4f})" fill="{fill}" d="{d}"/>')
        cur += adv * s
    return "".join(out)


def fetch(token, login, start_year):
    days = {}
    for yr in range(start_year, date.today().year + 1):
        q = ("query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){contributionsCollection(from:$f,to:$t)"
             "{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}")
        body = json.dumps({"query": q, "variables": {
            "u": login, "f": f"{yr}-01-01T00:00:00Z", "t": f"{yr}-12-31T23:59:59Z"}}).encode()
        req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
            "Authorization": f"bearer {token}", "Content-Type": "application/json",
            "User-Agent": "momentum-card"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
        if "errors" in data:
            raise SystemExit("GraphQL error: " + json.dumps(data["errors"])[:400])
        weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        for wk in weeks:
            for d in wk["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
    return days


def stats(days):
    if not days:
        return 0, (None, None, 0), (None, None, 0)
    keys = sorted(days)
    total = sum(days.values())
    active = [k for k in keys if days[k] > 0]
    first = active[0] if active else keys[0]

    best = cur = (None, None, 0)
    run_start = None
    prev = None
    for k in keys:
        if days[k] > 0:
            if run_start is None:
                run_start = k
            length = (date.fromisoformat(k) - date.fromisoformat(run_start)).days + 1
            if length > best[2]:
                best = (run_start, k, length)
            prev = k
        else:
            run_start = None
    today = date.today().isoformat()
    yday = (date.today() - timedelta(days=1)).isoformat()
    end = today if days.get(today, 0) > 0 else (yday if days.get(yday, 0) > 0 else None)
    if end:
        s = date.fromisoformat(end)
        while days.get((s - timedelta(days=1)).isoformat(), 0) > 0:
            s -= timedelta(days=1)
        cur = (s.isoformat(), end, (date.fromisoformat(end) - s).days + 1)
    return total, (first, None, 0), cur if end else (None, None, 0), best


def fmt(d):
    return date.fromisoformat(d).strftime("%b %-d") if d else ""


def render(total, first, cur, best):
    W, H, M, R = 980, 380, 490, 653
    L = 327
    cx = [163, 490, 817]
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"'
         f' aria-label="{total} total contributions, current streak {cur[2]} days, longest streak {best[2]} days">'
         f'<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>'
         f'<line x1="{L}" y1="62" x2="{L}" y2="318" stroke="{DIV}" stroke-width="1.5"/>'
         f'<line x1="{R}" y1="62" x2="{R}" y2="318" stroke="{DIV}" stroke-width="1.5"/>']
    p.append(draw(f"{total:,}", 62, cx[0], 172, BIG, "b"))
    p.append(draw("Total Contributions", 23, cx[0], 228, LABEL))
    p.append(draw(f"{fmt(first)} - Present", 19, cx[0], 286, SUB))
    p.append(f'<circle cx="{cx[1]}" cy="150" r="70" fill="none" stroke="{RING}" stroke-width="5.5"'
             f' stroke-dasharray="366 74" stroke-dashoffset="-38" transform="rotate(-90 {cx[1]} 150)"/>')
    p.append(f'<path transform="translate({cx[1]},62)" fill="{RING}"'
             ' d="M0,-15 Q2,-2 15,0 Q2,2 0,15 Q-2,2 -15,0 Q-2,-2 0,-15 Z"/>')
    p.append(draw(str(cur[2]), 54, cx[1], 170, "#FFFFFF", "b"))
    p.append(draw("Current Streak", 23, cx[1], 250, ACCENT, "b"))
    p.append(draw(f"{fmt(cur[0])} - {fmt(cur[1])}" if cur[2] else "—", 19, cx[1], 300, SUB))
    p.append(draw(str(best[2]), 62, cx[2], 172, BIG, "b"))
    p.append(draw("Longest Streak", 23, cx[2], 228, LABEL))
    p.append(draw(f"{fmt(best[0])} - {fmt(best[1])}" if best[2] else "—", 19, cx[2], 286, SUB))
    p.append("</svg>")
    return "".join(p)


if __name__ == "__main__":
    if "--demo" in sys.argv:
        total, first, cur, best = 421, "2024-03-24", ("2026-12-08", "2026-12-09", 2), ("2026-08-07", "2026-08-12", 6)
    else:
        tok = os.environ["GH_TOKEN"]
        login = os.environ.get("GH_LOGIN", "teohweibin")
        days = fetch(tok, login, int(os.environ.get("START_YEAR", "2024")))
        total, (first, _, _), cur, best = stats(days)
    out = os.path.join(ROOT, "assets", "momentum.svg")
    svg = render(total, first, cur, best)
    old = open(out).read() if os.path.exists(out) else ""
    if svg == old:
        print("unchanged")
        sys.exit(0)
    open(out, "w").write(svg)
    print(f"updated: total={total} current={cur[2]} longest={best[2]}")

    # GitHub's camo proxy caches by URL, so bump the version marker in the
    # README whenever the card actually changes.
    import re
    rp = os.path.join(ROOT, "README.md")
    if os.path.exists(rp):
        txt = open(rp).read()
        stamp = date.today().strftime("%Y%m%d")
        new = re.sub(r"(assets/momentum\.svg)(\?v=[0-9]+)?", r"\1?v=" + stamp, txt)
        if new != txt:
            open(rp, "w").write(new)
            print("README cache marker ->", stamp)
