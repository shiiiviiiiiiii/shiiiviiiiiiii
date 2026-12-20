"""Draw the contribution graph as two animated SVGs, one per GitHub theme.

Usage: GH_TOKEN=... python3 scripts/graph.py <login> <output folder>
"""
import datetime
import json
import os
import pathlib
import sys
import urllib.request

THEMES = {
    "light": {"text": "#59636e", "cells": ["#ebedf0", "#fbd0e1", "#f9a8c9", "#ee6fa3", "#c93a78"]},
    "dark": {"text": "#9198a1", "cells": ["#1c222b", "#5c2a42", "#97436a", "#d76a9a", "#f9a8c9"]},
}
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays {
    date weekday contributionCount contributionLevel } } } } } }"""
STEP, SIZE, LEFT, TOP = 15, 12, 34, 24


def fetch(login):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "User-Agent": "profile-graph"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        sys.exit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def draw(calendar, theme):
    weeks, total = calendar["weeks"], calendar["totalContributions"]
    width, height = LEFT + len(weeks) * STEP, TOP + 7 * STEP + 26
    label = f"{total} contribution{'' if total == 1 else 's'} in the last year"
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{label}">',
        "<style>"
        f"text{{font:11px -apple-system,'Segoe UI',Helvetica,Arial,sans-serif;fill:{theme['text']}}}"
        "rect{transform-box:fill-box;transform-origin:center}"
        ".c{animation:pop .5s ease-out both}"
        ".on{animation:pop .5s ease-out both,glow 4s ease-in-out 2s infinite}"
        "@keyframes pop{from{opacity:0;transform:scale(0)}}"
        "@keyframes glow{50%{transform:scale(1.2)}}"
        "@media (prefers-reduced-motion:reduce){.c,.on{animation:none}}"
        "</style>",
    ]
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="0" y="{TOP + row * STEP + 10}">{name}</text>')
    month, last_x = None, -100
    for column, week in enumerate(weeks):
        x = LEFT + column * STEP
        first = datetime.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != month:
            month = first.month
            if x - last_x >= 2 * STEP and x < width - 24:
                out.append(f'<text x="{x}" y="14">{first:%b}</text>')
                last_x = x
        for day in week["contributionDays"]:
            row, level = day["weekday"], LEVELS.index(day["contributionLevel"])
            delay = (column + row) * 0.025
            style = f"animation-delay:{delay:.2f}s" + (f",{2 + (column * 7 + row) % 9 * 0.4:.1f}s" if level else "")
            out.append(
                f'<rect class="{"on" if level else "c"}" x="{x}" y="{TOP + row * STEP}" width="{SIZE}" '
                f'height="{SIZE}" rx="3" fill="{theme["cells"][level]}" style="{style}"/>'
            )
    out.append(f'<text x="{LEFT}" y="{height - 6}">{label}</text></svg>')
    return "\n".join(out)


if __name__ == "__main__":
    login, folder = sys.argv[1], pathlib.Path(sys.argv[2])
    calendar = fetch(login)
    folder.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        (folder / f"graph-{name}.svg").write_text(draw(calendar, theme), encoding="utf-8")
