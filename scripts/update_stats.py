#!/usr/bin/env python3
"""Generate transparent dark & light dot-matrix GitHub stats SVGs from live GraphQL data."""

from __future__ import annotations

import json
import math
import os
import sys
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"

MARKUP_LANGS = {"HTML", "CSS", "SCSS", "Less", "Makefile", "TeX", "Dockerfile"}

FONT_5X7 = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "%": ["11001", "11010", "00100", "00100", "01011", "10011", "00000"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["000", "000", "000", "000", "000", "000", "000"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
}

QUERY = """
{
  viewer {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
          }
        }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name }
          }
        }
      }
    }
  }
}
"""


def fetch_stats(token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "statickzz-profile-stats",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if "errors" in payload:
        raise RuntimeError(f"GraphQL error: {payload['errors']}")
    return payload["data"]["viewer"]


def dot_text(text: str, x0: float, y0: float, step: float, r: float, fill: str) -> str:
    out: list[str] = []
    cx = x0
    for ch in text.upper():
        grid = FONT_5X7.get(ch, FONT_5X7[" "])
        w = len(grid[0])
        for row_i, row in enumerate(grid):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    out.append(
                        f'<circle cx="{cx + col_i * step:.1f}" cy="{y0 + row_i * step:.1f}" '
                        f'r="{r:.2f}" fill="{fill}"/>'
                    )
        cx += (w + 1.4) * step
    return "".join(out)


def dot_sparkline(
    x0: float,
    y0: float,
    weekly_counts: list[int],
    max_h: int,
    step: float,
    r: float,
    color_on: str,
    color_off: str,
) -> str:
    # Keep last 52 weeks and scale cleanly with sqrt so sprints & moderate weeks both read well.
    vals = weekly_counts[-52:]
    if len(vals) < 52:
        vals = [0] * (52 - len(vals)) + vals
    peak = max(vals) or 1
    out: list[str] = []
    for c, count in enumerate(vals):
        if count <= 0:
            h = 0
        else:
            h = max(1, min(max_h, round(math.sqrt(count / peak) * max_h)))
        for rw in range(max_h):
            is_on = (max_h - 1 - rw) < h
            fill = color_on if is_on else color_off
            out.append(
                f'<circle cx="{x0 + c * step:.1f}" cy="{y0 + rw * step:.1f}" '
                f'r="{r:.2f}" fill="{fill}"/>'
            )
    return "".join(out)


def dot_bar(
    x0: float,
    y0: float,
    cols: int,
    rows: int,
    active_cols: int,
    step: float,
    r: float,
    color_on: str,
    color_off: str,
) -> str:
    out: list[str] = []
    for c in range(cols):
        fill = color_on if c < active_cols else color_off
        for rw in range(rows):
            out.append(
                f'<circle cx="{x0 + c * step:.1f}" cy="{y0 + rw * step:.1f}" '
                f'r="{r:.2f}" fill="{fill}"/>'
            )
    return "".join(out)


def compute_languages(repos: list[dict]) -> list[tuple[str, int]]:
    by_lang: Counter[str] = Counter()
    for repo in repos:
        for edge in repo.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            if name in MARKUP_LANGS:
                continue
            key = "TS / JS" if name in {"TypeScript", "JavaScript"} else name
            by_lang[key] += edge["size"]

    total = sum(by_lang.values()) or 1
    top = by_lang.most_common(2)
    result: list[tuple[str, int]] = []
    used_pct = 0
    for name, size in top:
        pct = round(size * 100 / total)
        result.append((name, pct))
        used_pct += pct
    other_pct = max(0, 100 - used_pct)
    if other_pct > 0:
        result.append(("OTHER", other_pct))
    return result or [("PYTHON", 100)]


def render_svg(
    total_contribs: int,
    repo_count: int,
    weekly_counts: list[int],
    langs: list[tuple[str, int]],
    dark: bool,
) -> str:
    fg = "#e6edf3" if dark else "#1f2328"
    muted = "#8b949e" if dark else "#57606a"
    faint = "#6e7681" if dark else "#6e7781"
    divider = "#21262d" if dark else "#d8dee4"
    accent = "#f59e72" if dark else "#d97343"
    dot_off = "#1b212a" if dark else "#eaeef2"

    top_lang, top_pct = langs[0]
    secondary = langs[1:3]
    total_str = f"{total_contribs:,}"
    # Shift repo subtitle right if the number has 4+ digits
    sub_x = 148 if len(total_str) <= 3 else (188 if len(total_str) == 4 else 224)

    sec_rows = []
    for idx, (lname, lpct) in enumerate(secondary):
        y = 64 + idx * 24
        val_fill = fg if idx == 0 else muted
        sec_rows.append(
            f'<text x="646" y="{y}" fill="{muted}" '
            f'font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="11.5">{lname.upper()}</text>'
            f'<text x="832" y="{y}" text-anchor="end" fill="{val_fill}" '
            f'font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="11.5">{lpct}%</text>'
        )

    active_cols = max(1, min(52, round(52 * top_pct / 100)))

    return f"""<svg viewBox="0 0 840 156" width="100%" xmlns="http://www.w3.org/2000/svg">
  <g>
    {dot_text("CONTRIBUTIONS", 8, 12, step=2.6, r=0.95, fill=muted)}
    <text x="392" y="22" text-anchor="end" fill="{faint}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="10.5">LAST 12M &#183; INCL. PRIVATE</text>

    {dot_text(total_str, 8, 46, step=6.2, r=2.2, fill=fg)}
    <text x="{sub_x}" y="84" fill="{muted}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="11.5">{repo_count} repos &#183; private first</text>

    {dot_sparkline(8, 108, weekly_counts, max_h=6, step=7.4, r=1.8, color_on=accent, color_off=dot_off)}
  </g>

  <line x1="420" y1="8" x2="420" y2="148" stroke="{divider}" stroke-width="1"/>

  <g>
    {dot_text("LANGUAGES", 448, 12, step=2.6, r=0.95, fill=muted)}
    <text x="832" y="22" text-anchor="end" fill="{faint}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="10.5">ACROSS {repo_count} REPOS</text>

    {dot_text(top_lang, 448, 42, step=3.2, r=1.15, fill=muted)}
    {dot_text(f"{top_pct}%", 448, 72, step=5.6, r=2.0, fill=fg)}

    {"".join(sec_rows)}

    {dot_bar(448, 126, cols=52, rows=3, active_cols=active_cols, step=7.4, r=1.9, color_on=accent, color_off=dot_off)}
  </g>
</svg>
"""


def main() -> int:
    token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not token:
        print("No PROFILE_TOKEN configured; skipping update to preserve private stats.")
        return 0

    viewer = fetch_stats(token)
    cal = viewer["contributionsCollection"]["contributionCalendar"]
    total_contribs = int(cal["totalContributions"])
    weekly_counts = [
        sum(int(d["contributionCount"]) for d in week["contributionDays"])
        for week in cal["weeks"]
    ]
    repo_block = viewer["repositories"]
    repo_count = int(repo_block["totalCount"])
    langs = compute_languages(repo_block["nodes"])

    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "stats-dark.svg").write_text(
        render_svg(total_contribs, repo_count, weekly_counts, langs, dark=True),
        encoding="utf-8",
    )
    (ASSETS / "stats-light.svg").write_text(
        render_svg(total_contribs, repo_count, weekly_counts, langs, dark=False),
        encoding="utf-8",
    )
    print(f"Updated stats SVGs: {total_contribs} contribs, {repo_count} repos, langs={langs}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
