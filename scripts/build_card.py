#!/usr/bin/env python3
"""Redraw the profile eclipse (assets/eclipse.svg, assets/eclipse-narrow.svg).

Every day of the past year is one step around the sun, clockwise from the top.
Days with contributions become rays; busier days reach further. The counts come
from the public contribution calendar, so the drawing matches what visitors see
on the profile. Standard library only, no token needed.

    GH_LOGIN=sj03090309 python3 scripts/build_card.py
"""
import math
import os
import re
import urllib.request

LOGIN = os.environ.get("GH_LOGIN", "sj03090309")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = ("-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif")

# The lines you edit by hand.
NAME = "Sangjun Choi"
ROLE = "First-year software student"
LINES = ["I build small tools, and run them", "before I call them done."]
NOTE = "Each ray is an active day from my past year on GitHub."
LABEL = f"{NAME}, {ROLE.lower()}. A solar eclipse whose rays are the active days of the past year on GitHub."

INK, SOFT, MUTE = "#E8EAF0", "#B4BAC8", "#858C9C"
# Each text entry is (y, font size). "narrow" is served to phones.
LAYOUTS = {
    "eclipse": dict(w=840, h=400, cx=606, cy=200, r=88, x=48, moon=(150, 60),
                    name=(186, 44), role=(218, 16), lines=[(250, 14), (270, 14)], note=(362, 12.5)),
    "eclipse-narrow": dict(w=420, h=592, cx=210, cy=196, r=84, x=32, moon=(50, 145),
                           name=(432, 42), role=(464, 18), lines=[(497, 16), (519, 16)], note=(563, 13.5)),
}


def fetch():
    """Return the past year's daily counts, oldest first."""
    req = urllib.request.Request(f"https://github.com/users/{LOGIN}/contributions",
                                 headers={"User-Agent": "profile-card", "Accept-Language": "en"})
    with urllib.request.urlopen(req, timeout=30) as res:
        page = res.read().decode("utf-8")
    dates = {}
    for cell in re.findall(r"<td\b[^>]*\bdata-date=[^>]*>", page):
        dates[re.search(r'\bid="([^"]+)"', cell)[1]] = re.search(r'data-date="([^"]+)"', cell)[1]
    counts = {}
    for key, tip in re.findall(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>([^<]*)<', page):
        found = re.match(r"\s*(No|[\d,]+) contributions?\b", tip)
        if key in dates and found:
            counts[dates[key]] = 0 if found[1] == "No" else int(found[1].replace(",", ""))
    total = re.search(r"([\d,]+)\s+contributions?\s+in the last year", page)
    # Stop before drawing anything wrong if GitHub changes the page. The old card stays.
    if not total or len(counts) < 360 or len(counts) != len(dates):
        raise SystemExit(f"Could not read the calendar ({len(counts)} of {len(dates)} days); keeping the existing card.")
    if sum(counts.values()) != int(total[1].replace(",", "")):
        raise SystemExit(f"Daily counts add up to {sum(counts.values())}, the page says {total[1]}; "
                         "keeping the existing card.")
    return [counts[day] for day in sorted(counts)]


def text(x, pos, s, fill, extra=""):
    return f'<text x="{x}" y="{pos[0]}" font-size="{pos[1]}" fill="{fill}"{extra}>{s}</text>'


# The still picture is the finished eclipse. Everything that moves sits inside the
# media query, so people who ask their device for less motion get the still one.
# {dx}/{dy}: where the moon starts, relative to the sun. Rays start hidden behind it.
STYLE = """
@media (prefers-reduced-motion: no-preference) {{
  .moon {{ animation: cross 2.4s cubic-bezier(.35,.1,.25,1) both }}
  .corona {{ animation: appear 1.6s 1.9s both, breathe 8s 3.5s ease-in-out infinite }}
  .rim {{ animation: appear .8s 1.9s both }}
  .glint {{ animation: flash 1.5s 1.75s ease-out both }}
  .ray {{ transform-origin: {cx}px {cy}px; animation: grow .9s var(--t) cubic-bezier(.2,.7,.2,1) both,
          pass 14s var(--p) ease-in-out infinite }}
}}
@keyframes cross {{ from {{ transform: translate({dx}px,{dy}px) }} }}
@keyframes appear {{ from {{ opacity: 0 }} }}
@keyframes breathe {{ 50% {{ opacity: .7 }} }}
@keyframes flash {{ 0% {{ opacity: 0 }} 30% {{ opacity: 1 }} 100% {{ opacity: 0 }} }}
@keyframes grow {{ from {{ transform: scale(.5) }} }}
@keyframes pass {{ 6% {{ stroke-opacity: 1; stroke-width: 1.7 }} 16% {{ stroke-opacity: var(--o); stroke-width: 1.3 }} }}
"""


def card(days, o):
    w, h, cx, cy, r = o["w"], o["h"], o["cx"], o["cy"], o["r"]
    peak = max(max(days), 1)
    first = next((i for i, n in enumerate(days) if n), 0)
    rays, ticks = [], []
    for i, n in enumerate(days):
        turn = 2 * math.pi * i / len(days) - math.pi / 2
        c, s = math.cos(turn), math.sin(turn)
        inner = r + 5

        def line(length):
            outer = inner + length
            return f"M{cx + c * inner:.1f} {cy + s * inner:.1f}L{cx + c * outer:.1f} {cy + s * outer:.1f}"

        ticks.append(line(2))  # every day gets a tick, so the ring stays whole
        if n:
            start = 2.3 + 2 * (i - first) / (len(days) - first)  # rays grow in date order
            sweep = 5.2 + 12 * (i - first) / (len(days) - first)  # then a light keeps passing over them
            shine = f"{0.45 + 0.55 * min(1, n / 40):.2f}"
            rays.append(f'<path class="ray" d="{line(8 + 78 * math.sqrt(n / peak))}" '
                        f'stroke-opacity="{shine}" style="--t:{start:.2f}s;--p:{sweep:.2f}s;--o:{shine}"/>')
    dx, dy = o["moon"]
    # The last sliver of sun is on the side the moon travels towards.
    far = math.hypot(dx, dy)
    gx, gy = cx - r * dx / far, cy - r * dy / far
    body = [
        f"<style>{STYLE.format(dx=dx, dy=dy, cx=cx, cy=cy)}</style>",
        '<defs><radialGradient id="glow"><stop offset=".44" stop-color="#B9C7E6" stop-opacity=".42"/>'
        '<stop offset=".62" stop-color="#7F92C0" stop-opacity=".13"/>'
        '<stop offset="1" stop-color="#7F92C0" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="spark"><stop offset="0" stop-color="#FFF"/><stop offset=".12" stop-color="#F3F6FF" stop-opacity=".9"/>'
        '<stop offset=".35" stop-color="#B9C7E6" stop-opacity=".25"/><stop offset="1" stop-color="#B9C7E6" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="frame"><rect width="{w}" height="{h}" rx="14"/></clipPath>'
        f'<clipPath id="sun"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath></defs>',
        f'<rect width="{w}" height="{h}" rx="14" fill="#090B10"/>',
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="13.5" fill="none" stroke="#FFF" stroke-opacity=".07"/>',
        f'<g clip-path="url(#frame)"><circle class="corona" cx="{cx}" cy="{cy}" r="{r * 2.27:.0f}" fill="url(#glow)"/></g>',
        f'<g fill="none" stroke="#E6EDFF" stroke-width="1.3" stroke-linecap="round">'
        f'<path class="rim" d="{"".join(ticks)}" stroke-opacity=".28"/>',
        *rays, "</g>",
        f'<circle cx="{cx}" cy="{cy}" r="{r - 0.5}" fill="#DDE5F7"/>',
        f'<g clip-path="url(#sun)"><circle class="moon" cx="{cx}" cy="{cy}" r="{r + 1}" fill="#07080C"/></g>',
        f'<circle class="rim" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#F3F6FF" stroke-opacity=".85" stroke-width="1.2"/>',
        f'<circle class="glint" cx="{gx:.1f}" cy="{gy:.1f}" r="46" fill="url(#spark)" opacity="0"/>',
        text(o["x"], o["name"], NAME, INK, ' font-weight="600" letter-spacing="-1.2"'),
        text(o["x"], o["role"], ROLE, SOFT),
        *(text(o["x"], pos, line, MUTE) for pos, line in zip(o["lines"], LINES)),
        text(o["x"], o["note"], NOTE, MUTE),
    ]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'font-family="{FONT}" role="img" aria-label="{LABEL}">\n' + "\n".join(body) + "\n</svg>\n")


def main():
    days = fetch()
    for name, layout in LAYOUTS.items():
        with open(os.path.join(ROOT, "assets", f"{name}.svg"), "w", encoding="utf-8") as f:
            f.write(card(days, layout))
    print(f"days: {len(days)}\nactive days: {sum(n > 0 for n in days)}\ncontributions: {sum(days):,}")


if __name__ == "__main__":
    main()
