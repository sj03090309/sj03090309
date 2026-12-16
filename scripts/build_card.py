#!/usr/bin/env python3
"""Redraw the profile timeline (assets/timeline.svg, assets/timeline-narrow.svg).

It picks the public projects I work on most and draws one lane each: a line of
light for every day with a commit. Only public, non-fork repositories are read.
The same drawings are copied to docs/ for the interactive page. Standard
library only; GH_TOKEN is optional and only raises the API rate limit.

    GH_LOGIN=sj03090309 python3 scripts/build_card.py
"""
import datetime as dt
import html
import json
import os
import urllib.request

LOGIN = os.environ.get("GH_LOGIN", "sj03090309")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
KST = dt.timezone(dt.timedelta(hours=9))

# The lines you edit by hand.
NAME = "Sangjun Choi"
ROLE = "First-year software student"
LINES = ["I build small tools, and run them", "before I call them done."]
# Nicer names for some repositories. Others show their repository name and description.
LABELS = {"ContextOS": ("ContextOS", "leaner context for AI coding"),
          "AI_team": ("AI Dev Team", "task queue in, git commits out"),
          "ERPproject": ("Moarc", "delivery records as proof"),
          "yeongwonthon-icare": ("I-CARE", "family app from a hackathon"),
          "codeshow-ai-app": ("CodeShow", "step through code as it runs"),
          "schedulemg": ("Daily Brief", "my day on one screen")}
HIDE = set()          # repository names that should never appear
LANES = 4             # how many projects to show
MONTHS = 6            # how far back the timeline goes
RECENT = 90           # "frequent" means: most days with commits in this many days
MIN_DAYS = 2          # a single busy day is not "frequent"

INK, SOFT, MUTE, RAY = "#E8EAF0", "#B4BAC8", "#858C9C", "#E6EDFF"


def api(path):
    headers = {"User-Agent": "profile-card", "Accept": "application/vnd.github+json"}
    if os.environ.get("GH_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GH_TOKEN']}"
    items, page = [], 1
    while True:
        url = f"https://api.github.com{path}{'&' if '?' in path else '?'}per_page=100&page={page}"
        # Any error stops the run, so the last good drawing stays.
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as res:
            batch = json.load(res)
        items += batch
        if len(batch) < 100:
            return items
        page += 1


def window(today):
    month = today.year * 12 + today.month - 1 - (MONTHS - 1)
    return dt.date(month // 12, month % 12 + 1, 1)


def fetch(today):
    """Return the chosen projects, most frequent first."""
    start = window(today)
    since = dt.datetime.combine(start, dt.time(), KST).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    found = []
    for repo in api(f"/users/{LOGIN}/repos?type=owner"):
        name = repo["name"]
        if repo["private"] or repo["fork"] or name == LOGIN or name in HIDE or repo["pushed_at"] < since:
            continue
        days = {}
        for commit in api(f"/repos/{LOGIN}/{name}/commits?author={LOGIN}&since={since}"):
            stamp = commit["commit"]["author"]["date"].replace("Z", "+00:00")
            day = dt.datetime.fromisoformat(stamp).astimezone(KST).date()
            if start <= day <= today:
                days[day] = days.get(day, 0) + 1
        recent = sum((today - day).days < RECENT for day in days)
        if recent >= MIN_DAYS:
            label, about = LABELS.get(name, (name, repo["description"] or repo["language"] or ""))
            found.append(dict(label=label, about=about if len(about) <= 30 else about[:29].rstrip() + "…",
                              url=repo["html_url"], days=days, rank=(recent, sum(days.values()))))
    if not found:
        raise SystemExit("No active public project found; keeping the existing card.")
    return sorted(found, key=lambda p: p["rank"], reverse=True)[:LANES]


STYLE = """
@media (prefers-reduced-motion: no-preference) {{
  .ray {{ animation: grow .9s var(--t) cubic-bezier(.2,.7,.2,1) both, pass 10s var(--p) ease-in-out infinite }}
  .halo {{ animation: appear 1.4s var(--t) both, breathe 7s var(--p) ease-in-out infinite }}
  .beam {{ animation: sweep 10s 4.5s linear infinite }}
  .pulse {{ animation: pulse 2.4s ease-out infinite }}
}}
.pulse {{ transform-box: fill-box; transform-origin: center; opacity: 0 }}
@keyframes grow {{ from {{ transform: scaleY(0); opacity: 0 }} }}
@keyframes appear {{ from {{ opacity: 0 }} }}
@keyframes breathe {{ 50% {{ opacity: .55 }} }}
@keyframes sweep {{ from {{ transform: translateX(0); opacity: 1 }} to {{ transform: translateX({span}px); opacity: 1 }} }}
@keyframes pass {{ 5% {{ stroke: #fff; stroke-width: calc(var(--w) * 1.35) }} 16% {{ stroke: #E6EDFF; stroke-width: var(--w) }} }}
@keyframes pulse {{ from {{ transform: scale(1); opacity: .7 }} to {{ transform: scale(4); opacity: 0 }} }}
"""


def text(x, y, s, size, fill, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{extra}>'
            f'{html.escape(str(s))}</text>')


def card(projects, today, narrow):
    start = window(today)
    span = max((today - start).days, 1)
    w, pad = (420, 32) if narrow else (840, 40)
    x0, x1 = (32, 388) if narrow else (232, 744)
    top, lane = (176, 106) if narrow else (122, 78)
    bottom = top + lane * len(projects)
    h = bottom + (90 if narrow else 58)
    width = 1.5 if narrow else 2.2
    peak = max(max(p["days"].values()) for p in projects)

    def x_of(day):
        return x0 + (day - start).days / span * (x1 - x0)

    def timing(x):
        q = (x - x0) / (x1 - x0)
        return f"--t:{0.3 + 3 * q:.2f}s;--p:{4.0 + 10 * q:.2f}s"  # the beam reaches x at --p + .5s

    bold = ' font-weight="600"'
    body = [text(pad, 58, NAME, 32 if narrow else 34, INK, extra=bold + ' letter-spacing="-0.8"'),
            text(pad, 84, ROLE, 15, SOFT)]
    if narrow:
        body += [text(pad, 112 + 20 * i, line, 14, MUTE) for i, line in enumerate(LINES)]
    else:
        body += [text(800, 58 + 22 * i, line, 14, MUTE, "end") for i, line in enumerate(LINES)]
    month = start
    while month <= today:
        x = x_of(month)
        body.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{bottom - 8}" stroke="#FFF" stroke-opacity=".045"/>')
        if x1 - x > 14:
            body.append(text(f"{x:.1f}", bottom + 14, f"{month:%b}", 12, MUTE))
        month = (month.replace(day=28) + dt.timedelta(days=4)).replace(day=1)

    halos, lanes = [], []
    for i, p in enumerate(projects):
        base = top + lane * i + (84 if narrow else 56)
        days, total = p["days"], sum(p["days"].values())
        lanes.append(f'<g class="lane" data-name="{html.escape(p["label"])}" data-url="{html.escape(p["url"])}" '
                     f'data-base="{base}" data-total="{total}">')
        if narrow:
            lanes += [text(x0, base - 62, p["label"], 15, INK, extra=bold), text(x0, base - 46, p["about"], 12, MUTE),
                      text(x1, base - 62, f"{total} commits", 12, SOFT, "end", ' class="count"')]
        else:
            lanes += [text(pad, base - 15, p["label"], 16, INK, extra=bold), text(pad, base + 3, p["about"], 12, MUTE),
                      text(800, base - 2, total, 16, SOFT, "end", ' class="count"')]
        lanes.append(f'<line x1="{x0}" y1="{base}" x2="{x1}" y2="{base}" stroke="url(#horizon)"/>')
        weeks = {}
        for day, n in days.items():
            weeks.setdefault((day - start).days // 7, []).append((day, n))
        for _, items in sorted(weeks.items()):
            amount = sum(n for _, n in items)
            cx = sum(x_of(d) * n for d, n in items) / amount
            power = min(1, (amount / 45) ** .5)
            halos.append(f'<ellipse class="halo" cx="{cx:.1f}" cy="{base}" rx="{(16 if narrow else 24) + 14 * power:.1f}" '
                         f'ry="{18 + 34 * power:.1f}" fill="url(#pool)" style="{timing(cx)}"/>')
        for day, n in sorted(days.items()):
            x = x_of(day)
            tall = 4 + (36 if narrow else 44) * (n / peak) ** .5
            shine = .55 + .45 * min(1, n / 12)
            lanes.append(
                f'<g class="ray" data-day="{(day - start).days}" data-n="{n}" data-h="{tall:.1f}" stroke="{RAY}" '
                f'stroke-width="{width}" stroke-linecap="round" style="transform-origin:0 {base}px;--w:{width}px;{timing(x)}">'
                f'<line x1="{x:.1f}" y1="{base}" x2="{x:.1f}" y2="{base - tall:.1f}" stroke-opacity="{shine:.2f}"/>'
                f'<line x1="{x:.1f}" y1="{base + 3}" x2="{x:.1f}" y2="{base + 3 + tall * .22:.1f}" '
                f'stroke-opacity="{shine * .22:.2f}"/></g>')
        lanes.append(f'<circle class="pulse" cx="{x1}" cy="{base}" r="2.5" fill="{RAY}"/>'
                     f'<circle cx="{x1}" cy="{base}" r="2.5" fill="{RAY}"/></g>')
    foot = bottom + 42
    if narrow:
        body += [text(pad, foot, "Each line of light is a day I committed", 12.5, MUTE),
                 text(pad, foot + 18, "in my public repos. Tap to explore.", 12.5, MUTE)]
    else:
        body.append(text(pad, foot - 4, "Each line of light is a day I committed in my public repositories. "
                                        "Click to explore.", 12.5, MUTE))
    defs = ('<radialGradient id="pool"><stop offset="0" stop-color="#8FA3D8" stop-opacity=".26"/>'
            '<stop offset=".55" stop-color="#7F92C0" stop-opacity=".08"/>'
            '<stop offset="1" stop-color="#7F92C0" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="horizon" gradientUnits="userSpaceOnUse" x1="{x0}" y1="0" x2="{x1}" y2="0">'
            '<stop offset="0" stop-color="#B9C7E6" stop-opacity=".06"/><stop offset=".5" stop-color="#B9C7E6" stop-opacity=".22"/>'
            '<stop offset="1" stop-color="#B9C7E6" stop-opacity=".1"/></linearGradient>')
    mid = (top + bottom - 8) / 2
    beam = (f'<ellipse class="beam" cx="{x0 - 20}" cy="{mid}" rx="44" ry="{(bottom - top) / 2 + 10}" '
            'fill="url(#pool)" opacity="0"/>')
    about = ", ".join(p["label"] for p in projects)
    label = html.escape(f"{NAME}. A timeline of the days with commits in {about}.")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FONT}" '
            f'role="img" aria-label="{label}" data-start="{start}" data-span="{span}" data-x0="{x0}" data-x1="{x1}">\n'
            f'<style>{STYLE.format(span=x1 - x0 + 40)}</style><defs>{defs}</defs>'
            f'<rect width="{w}" height="{h}" rx="14" fill="#090B10"/>'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="13.5" fill="none" stroke="#FFF" stroke-opacity=".07"/>\n'
            + "\n".join(body + halos + [beam] + lanes) + "\n</svg>\n")


def main():
    today = dt.datetime.now(KST).date()
    projects = fetch(today)
    for name, narrow in (("timeline", False), ("timeline-narrow", True)):
        drawing = card(projects, today, narrow)
        for folder in ("assets", "docs"):
            os.makedirs(os.path.join(ROOT, folder), exist_ok=True)
            with open(os.path.join(ROOT, folder, f"{name}.svg"), "w", encoding="utf-8") as f:
                f.write(drawing)
    for p in projects:
        print(f"{p['label']}: {p['rank'][0]} days in the last {RECENT}, {p['rank'][1]} commits in the window")


if __name__ == "__main__":
    main()
