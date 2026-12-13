#!/usr/bin/env python3
"""Generate assets/top-langs.svg from the owner's public repositories.

Uses only the Python standard library. Runs in GitHub Actions with the
workflow's GITHUB_TOKEN (public data only) and can also run locally
without a token, subject to GitHub's unauthenticated rate limit.
"""

import json
import os
import sys
import urllib.request
from collections import Counter
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_USERNAME", "Schubijaner")
OUTPUT = os.path.join(os.path.dirname(__file__), "..", "assets", "top-langs.svg")

COLORS = {
    "Python": "#3572A5",
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "Java": "#b07219",
    "HTML": "#e34c26",
    "CSS": "#663399",
    "Shell": "#89e051",
    "Jupyter Notebook": "#DA5B0B",
    "Dockerfile": "#384d54",
    "Vue": "#41b883",
    "Go": "#00ADD8",
    "Rust": "#dea584",
    "C++": "#f34b7d",
    "C": "#555555",
}
FALLBACK = ["#58a6ff", "#bc8cff", "#3fb950", "#d29922", "#f778ba", "#79c0ff"]


def api_get(url):
    request = urllib.request.Request(url)
    request.add_header("Accept", "application/vnd.github+json")
    request.add_header("X-GitHub-Api-Version", "2022-11-28")
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def collect_languages():
    totals = Counter()
    page = 1
    while True:
        repos = api_get(
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?type=owner&per_page=100&page={page}"
        )
        if not repos:
            break
        for repo in repos:
            if repo.get("fork") or repo.get("private"):
                continue
            languages = api_get(repo["languages_url"])
            totals.update(languages)
        page += 1
    return totals


def render(totals):
    top = totals.most_common(6)
    total = sum(totals.values()) or 1
    row_height = 46
    height = 118 + row_height * len(top) + 44
    rows = []
    for index, (language, count) in enumerate(top):
        pct = count / total * 100
        y = 86 + index * row_height
        bar_width = max(14, round(560 * pct / 100))
        color = COLORS.get(language, FALLBACK[index % len(FALLBACK)])
        rows.append(
            f'  <text class="lang" x="36" y="{y}">{escape(language)}</text>\n'
            f'  <rect class="track" x="190" y="{y - 16}" width="560" height="18" rx="9"/>\n'
            f'  <rect x="190" y="{y - 16}" width="{bar_width}" height="18" rx="9" fill="{color}"/>\n'
            f'  <text class="pct" x="766" y="{y - 1}">{pct:.1f}%</text>'
        )
    note_y = 86 + len(top) * row_height + 12
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="{height}" viewBox="0 0 900 {height}" role="img" aria-labelledby="title desc">
  <title id="title">Top languages</title>
  <desc id="desc">Programming languages across public repositories, updated automatically.</desc>
  <style>
    text {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace; }}
    .prompt {{ fill: #3fb950; font-size: 17px; font-weight: 700; }}
    .cmd {{ fill: #e6edf3; font-size: 17px; }}
    .lang {{ fill: #e6edf3; font-size: 16px; }}
    .pct {{ fill: #8b949e; font-size: 15px; }}
    .track {{ fill: #21262d; }}
    .note {{ fill: #6e7681; font-size: 13px; }}
  </style>
  <rect x="1" y="1" width="898" height="{height - 2}" rx="14" fill="#0d1117" stroke="#30363d" stroke-width="1.5"/>
  <circle cx="28" cy="26" r="6" fill="#f85149"/>
  <circle cx="50" cy="26" r="6" fill="#d29922"/>
  <circle cx="72" cy="26" r="6" fill="#3fb950"/>
  <text x="96" y="32"><tspan class="prompt">lukas@github:~$</tspan><tspan class="cmd"> github --top-languages</tspan></text>

{chr(10).join(rows)}

  <text class="note" x="36" y="{note_y}">Share of code across public repositories · auto-updated daily by GitHub Actions</text>
  <text class="note" x="36" y="{note_y + 22}">No external stats widget — this card is generated inside this repository.</text>
</svg>
"""


def main():
    totals = collect_languages()
    if not totals:
        print("No language data found; leaving existing card unchanged.", file=sys.stderr)
        return 1
    with open(os.path.normpath(OUTPUT), "w", encoding="utf-8") as handle:
        handle.write(render(totals))
    print(f"Wrote {OUTPUT} from {sum(totals.values())} bytes of code.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
