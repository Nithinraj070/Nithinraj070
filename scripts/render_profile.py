#!/usr/bin/env python3
"""Generates live GitHub stats & contribution heatmap SVGs for Nithinraj070."""

import json
import os
import urllib.request
import urllib.error
from datetime import datetime, timezone
from html import escape

USERNAME = os.environ.get("GITHUB_USERNAME", "Nithinraj070")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

EXCLUDE_REPOS = {
    "arrow-escape-privacy-policy",
    "gamemetrics-privacy-policy",
    "idk___111",
    "GamVAULT",
    "Nithinraj070",
}
EXCLUDE_LANGS = {"HTML", "CSS"}


def gh_request(url: str, query: str | None = None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Nithinraj070-profile-renderer",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps({"query": query}).encode("utf-8") if query else None
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_data():
    user = gh_request(f"https://api.github.com/users/{USERNAME}")
    repos = gh_request(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")

    total_stars = sum(r.get("stargazers_count", 0) for r in repos if not r.get("fork"))
    public_repos = user.get("public_repos", len(repos))
    followers = user.get("followers", 0)

    # Language bytes across non-excluded public repos
    lang_bytes: dict[str, int] = {}
    for r in repos:
        name = r.get("name", "")
        if r.get("fork") or name in EXCLUDE_REPOS:
            continue
        try:
            langs = gh_request(r["languages_url"])
            for k, v in langs.items():
                if k not in EXCLUDE_LANGS:
                    lang_bytes[k] = lang_bytes.get(k, 0) + v
        except Exception:
            pass

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:5]

    # Recent pushes sorted by pushed_at
    recent = [
        r for r in repos
        if not r.get("fork") and r.get("name") != USERNAME
    ]
    recent.sort(key=lambda r: r.get("pushed_at", ""), reverse=True)
    recent = recent[:5]

    # Contribution calendar via GraphQL (requires token)
    weeks = []
    total_contribs = 0
    active_days = 0
    if TOKEN:
        gql = f"""
        query {{
          user(login: "{USERNAME}") {{
            contributionsCollection {{
              contributionCalendar {{
                totalContributions
                weeks {{
                  contributionDays {{
                    date
                    contributionCount
                    contributionLevel
                  }}
                }}
              }}
            }}
          }}
        }}
        """
        try:
            res = gh_request("https://api.github.com/graphql", gql)
            cal = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
            total_contribs = cal.get("totalContributions", 0)
            weeks = cal.get("weeks", [])
            for w in weeks:
                for d in w.get("contributionDays", []):
                    if d.get("contributionCount", 0) > 0:
                        active_days += 1
        except Exception:
            pass

    return {
        "stars": total_stars,
        "repos": public_repos,
        "followers": followers,
        "top_langs": [(k, round(v * 100 / total_bytes)) for k, v in top_langs],
        "recent": recent,
        "weeks": weeks,
        "total_contribs": total_contribs,
        "active_days": active_days,
    }


def render_ledger(data: dict) -> str:
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lang_rows = []
    y = 132
    for name, pct in data["top_langs"]:
        bar_w = max(8, int(pct * 2.5))
        lang_rows.append(f"""
    <text x="36" y="{y}" class="mono-label">{escape(name.lower())}</text>
    <rect x="130" y="{y - 8}" width="250" height="5" rx="2.5" fill="#161b22"/>
    <rect x="130" y="{y - 8}" width="{bar_w}" height="5" rx="2.5" fill="#58a6ff"/>
    <text x="415" y="{y}" text-anchor="end" class="mono-dim">{pct}%</text>""")
        y += 24

    push_rows = []
    py = 78
    for r in data["recent"]:
        name = r.get("name", "")
        lang = r.get("language") or "text"
        pushed = (r.get("pushed_at") or "")[:10]
        dt_fmt = pushed[5:].replace("-", ".") if len(pushed) >= 10 else pushed
        desc = (r.get("description") or "No description").strip()
        if len(desc) > 46:
            desc = desc[:43] + "..."
        push_rows.append(f"""
    <text x="530" y="{py}" class="mono-accent">{escape(dt_fmt)}</text>
    <text x="582" y="{py}" class="item-title">{escape(name)}</text>
    <text x="964" y="{py}" text-anchor="end" class="mono-dim">{escape(lang.lower())}</text>
    <text x="582" y="{py + 15}" class="item-desc">{escape(desc)}</text>""")
        py += 36

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 264" width="100%" height="264">
  <style>
    .kicker {{ font-family: "SFMono-Regular", Consolas, monospace; font-size: 11px; fill: #6e7681; letter-spacing: 1.5px; }}
    .big-num {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; font-size: 32px; font-weight: 700; fill: #f0f6fc; letter-spacing: -0.5px; }}
    .mono-label {{ font-family: "SFMono-Regular", Consolas, monospace; font-size: 12px; fill: #c9d1d9; }}
    .mono-dim {{ font-family: "SFMono-Regular", Consolas, monospace; font-size: 11.5px; fill: #6e7681; }}
    .mono-accent {{ font-family: "SFMono-Regular", Consolas, monospace; font-size: 11.5px; fill: #58a6ff; }}
    .item-title {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; font-size: 13.5px; font-weight: 600; fill: #f0f6fc; }}
    .item-desc {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; font-size: 11.5px; fill: #8b949e; }}
  </style>

  <!-- Outer Container -->
  <rect x="1" y="1" width="998" height="262" rx="12" fill="#0d1117" stroke="#21262d" stroke-width="1"/>
  <line x1="485" y1="22" x2="485" y2="242" stroke="#21262d" stroke-width="1"/>

  <!-- Left Panel: Numbers & Languages -->
  <text x="36" y="34" class="kicker">OVERVIEW</text>
  <text x="415" y="34" text-anchor="end" class="mono-dim">public github</text>

  <text x="36" y="74" class="big-num">{data['stars']}</text>
  <text x="36" y="92" class="kicker">STARS</text>

  <text x="165" y="74" class="big-num">{data['repos']}</text>
  <text x="165" y="92" class="kicker">REPOS</text>

  <text x="295" y="74" class="big-num">{data['followers']}</text>
  <text x="295" y="92" class="kicker">FOLLOWERS</text>

  <text x="36" y="114" class="kicker">LANGUAGES BY BYTES</text>
  {''.join(lang_rows)}

  <!-- Right Panel: Recent Pushes -->
  <text x="530" y="34" class="kicker">RECENT PUSHES</text>
  <text x="964" y="34" text-anchor="end" class="mono-dim">updated {escape(now_str)}</text>
  {''.join(push_rows)}
</svg>
"""


def render_heatmap(data: dict) -> str:
    weeks = data.get("weeks", [])
    level_colors = {
        "NONE": "#161b22",
        "FIRST_QUARTILE": "#0e4429",
        "SECOND_QUARTILE": "#006d32",
        "THIRD_QUARTILE": "#26a641",
        "FOURTH_QUARTILE": "#39d353",
    }
    cells = []
    month_labels = []
    seen_months = set()

    # Show up to last 52 weeks
    weeks = weeks[-52:]
    start_x = 58
    start_y = 58
    step = 17
    size = 13

    for wi, week in enumerate(weeks):
        x = start_x + wi * step
        days = week.get("contributionDays", [])
        if days:
            dt = days[0].get("date", "")
            if len(dt) >= 7:
                ym = dt[:7]
                if ym not in seen_months:
                    seen_months.add(ym)
                    m_name = datetime.strptime(ym, "%Y-%m").strftime("%b").lower()
                    month_labels.append(f'<text x="{x}" y="46" class="mono-dim">{m_name}</text>')
        for di, day in enumerate(days):
            y = start_y + di * step
            lvl = day.get("contributionLevel", "NONE")
            color = level_colors.get(lvl, "#161b22")
            cells.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="2.5" fill="{color}"/>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 198" width="100%" height="198">
  <style>
    .kicker {{ font-family: "SFMono-Regular", Consolas, monospace; font-size: 11px; fill: #6e7681; letter-spacing: 1.5px; }}
    .mono-dim {{ font-family: "SFMono-Regular", Consolas, monospace; font-size: 10.5px; fill: #6e7681; }}
    .mono-val {{ font-family: "SFMono-Regular", Consolas, monospace; font-size: 11.5px; fill: #c9d1d9; }}
  </style>

  <rect x="1" y="1" width="998" height="196" rx="12" fill="#0d1117" stroke="#21262d" stroke-width="1"/>

  <text x="36" y="28" class="kicker">CONTRIBUTION GRAPH</text>
  <text x="964" y="28" text-anchor="end" class="mono-val">{data['total_contribs']} contributions · {data['active_days']} active days</text>

  <text x="24" y="83" class="mono-dim">mon</text>
  <text x="24" y="117" class="mono-dim">wed</text>
  <text x="24" y="151" class="mono-dim">fri</text>

  {''.join(month_labels)}
  {''.join(cells)}

  <text x="840" y="184" class="mono-dim">less</text>
  <rect x="872" y="175" width="11" height="11" rx="2" fill="#161b22"/>
  <rect x="887" y="175" width="11" height="11" rx="2" fill="#0e4429"/>
  <rect x="902" y="175" width="11" height="11" rx="2" fill="#006d32"/>
  <rect x="917" y="175" width="11" height="11" rx="2" fill="#26a641"/>
  <rect x="932" y="175" width="11" height="11" rx="2" fill="#39d353"/>
  <text x="950" y="184" class="mono-dim">more</text>
</svg>
"""


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    data = fetch_data()
    with open(os.path.join(OUT_DIR, "stats-ledger.svg"), "w", encoding="utf-8") as f:
        f.write(render_ledger(data))
    if data["weeks"]:
        with open(os.path.join(OUT_DIR, "heatmap.svg"), "w", encoding="utf-8") as f:
            f.write(render_heatmap(data))
    print("Generated stats-ledger.svg and heatmap.svg")


if __name__ == "__main__":
    main()
