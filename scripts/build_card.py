#!/usr/bin/env python3
"""Redraw the profile card (assets/card-dark.svg, assets/card-light.svg).

Numbers come from public GitHub data: contributions in the past year and
the language mix of public, non-fork repositories. Standard library only.

    GH_TOKEN=... GH_LOGIN=sj03090309 python3 scripts/build_card.py
"""
import json
import os
import urllib.request

LOGIN = os.environ.get("GH_LOGIN", "sj03090309")
TOKEN = os.environ["GH_TOKEN"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
THEMES = {
    "dark": dict(bg="#0B1019", edge="#222C3B", text="#D6DEEB", key="#7CC4FF", dim="#7D8A9E",
                 prompt="#7EE787", amber="#F5B84A"),
    "light": dict(bg="#F6F8FA", edge="#D1D9E0", text="#1F2328", key="#0550AE", dim="#59636E",
                  prompt="#1A7F37", amber="#9A6700"),
}
GLYPH = {"S": [".###.", "#...#", "#....", ".###.", "....#", "#...#", ".###."],
         "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."]}
# The lines you edit by hand. "GitHub" is filled in from live data.
INFO = [("Role", "First-year software student", "text"),
        ("Building", "ContextOS, AI Dev Team", "text"),
        ("Shipped", "Moarc, I-CARE, CodeShow", "text"),
        ("Stack", "TypeScript, Swift, Python, Go, Dart", "text"),
        ("Tools", "Claude Code, Codex, MCP", "text"),
        ("Rule", "Local-first. Measure before claiming.", "text"),
        ("Status", "Measuring ContextOS token savings. Not proven yet.", "amber")]
RENAME = {"PLpgSQL": "SQL"}
MAX_LANGS = 7

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    contributionsCollection { contributionCalendar { totalContributions } }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      nodes { languages(first: 20, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } }
    }
  }
}
"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "User-Agent": "profile-card"})
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors") or not body.get("data", {}).get("user"):
        raise SystemExit(f"GitHub API error: {body.get('errors') or body}")
    user = body["data"]["user"]
    sizes, colors = {}, {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = RENAME.get(edge["node"]["name"], edge["node"]["name"])
            sizes[name] = sizes.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or "#8B949E"
    ranked = sorted(sizes.items(), key=lambda kv: -kv[1])
    top = [(n, colors[n], s) for n, s in ranked[:MAX_LANGS]]
    rest = sum(s for _, s in ranked[MAX_LANGS:])
    if rest:
        top.append(("Other", "#8B949E", rest))
    if not top:
        raise SystemExit("No language data returned; keeping the existing card.")
    return dict(total=user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
                since=user["createdAt"][:4], langs=top)


def text(x, y, s, size, fill, weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}">{s}</text>'


def reveal(delay, inner):
    """Show `inner` after `delay` seconds. Without SMIL support it is simply visible."""
    return f'<g><set attributeName="opacity" to="0" begin="0s" dur="{delay:.2f}s"/>{inner}</g>'


def card(c, data):
    langs, total_size = data["langs"], sum(s for _, _, s in data["langs"])
    info = INFO + [("GitHub", f"{data['total']:,} contributions in the past year", "text")]
    p = [f'<rect x="0.5" y="0.5" width="839" height="413" rx="12" fill="{c["bg"]}" stroke="{c["edge"]}"/>',
         f'<text x="40" y="44" font-size="13"><tspan fill="{c["prompt"]}" font-weight="700">$</tspan>'
         f'<tspan fill="{c["text"]}" dx="8">fetch {LOGIN}</tspan></text>']
    cell, ox, oy = 17, 40, 82
    mono = []
    for li, ch in enumerate("SJ"):
        for r, row in enumerate(GLYPH[ch]):
            for col, v in enumerate(row):
                if v == "#":
                    mono.append(f'<rect x="{ox + li * 6 * cell + col * cell}" y="{oy + r * cell}" '
                                f'width="{cell - 2}" height="{cell - 2}" rx="2" fill="{c["key"]}"/>')
    mono.append(text(40, 236, "Sangjun Choi", 13, c["text"], 700))
    mono.append(text(40, 256, f"on GitHub since {data['since']}", 12, c["dim"]))
    p.append(reveal(0.35, "".join(mono)))
    x0 = 268
    p.append(reveal(0.35,
                    f'<text x="{x0}" y="94" font-size="14" font-weight="700"><tspan fill="{c["key"]}">sangjun</tspan>'
                    f'<tspan fill="{c["dim"]}">@</tspan><tspan fill="{c["key"]}">github</tspan></text>'
                    f'<line x1="{x0}" y1="106" x2="{x0 + 118}" y2="106" stroke="{c["dim"]}" stroke-dasharray="5 3"/>'))
    for i, (k, v, col) in enumerate(info):
        y = 132 + i * 24
        p.append(reveal(0.5 + i * 0.11, text(x0, y, k, 13, c["key"], 700) + text(x0 + 92, y, v, 13, c[col])))
    # language bar across the full width
    bar, cx, gap = [], 40.0, 2
    usable = 760 - gap * (len(langs) - 1)
    for _, color, size in langs:
        w = usable * size / total_size
        bar.append(f'<rect x="{cx:.1f}" y="322" width="{w:.1f}" height="10" rx="2" fill="{color}"/>')
        cx += w + gap
    legend, used = "", 0
    for name, color, size in langs:
        if name == "Other":
            continue
        label = f" {name} {round(size * 100 / total_size)}%   "
        if used + len(label) + 1 > 104:      # keep the legend inside the card
            break
        used += len(label) + 1
        legend += f'<tspan fill="{color}">■</tspan><tspan fill="{c["dim"]}">{label}</tspan>'
    p.append(reveal(1.5, "".join(bar) + f'<text x="40" y="352" font-size="11" xml:space="preserve">{legend}</text>'))
    p.append(reveal(1.75,
                    f'<text x="40" y="388" font-size="13"><tspan fill="{c["prompt"]}" font-weight="700">$</tspan>'
                    f'<tspan fill="{c["text"]}" dx="8">_<animate attributeName="fill-opacity" values="1;0" '
                    f'calcMode="discrete" dur="1.1s" repeatCount="indefinite"/></tspan></text>'))
    label = f"sangjun@github, {info[0][1].lower()} building {info[1][1]}. {info[-1][1]}."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 414" width="840" height="414" '
            f'font-family="{MONO}" role="img" aria-label="{label}">\n' + "\n".join(p) + "\n</svg>\n")


def main():
    data = fetch()
    for name, colors in THEMES.items():
        path = os.path.join(ROOT, "assets", f"card-{name}.svg")
        with open(path, "w", encoding="utf-8") as f:
            f.write(card(colors, data))
    langs = ", ".join(f"{n} {round(s * 100 / sum(x[2] for x in data['langs']))}%" for n, _, s in data["langs"])
    print(f"contributions: {data['total']:,}\nlanguages: {langs}")


if __name__ == "__main__":
    main()
