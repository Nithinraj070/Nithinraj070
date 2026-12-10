#!/usr/bin/env python3
"""Generates live GitHub stats & animated contribution heatmap SVGs for Nithinraj070."""

import json
import os
import urllib.request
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
    top_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:4]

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
        "weeks": weeks,
        "total_contribs": total_contribs,
        "active_days": active_days,
    }


def render_stats(data: dict) -> str:
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lang_colors = {
        "Go": "#00ADD8",
        "Python": "#3572A5",
        "Dart": "#00B4AB",
        "Java": "#b07219",
        "TypeScript": "#3178c6",
        "JavaScript": "#f1e05a",
    }

    lang_rows = []
    y = 74
    for idx, (name, pct) in enumerate(data["top_langs"]):
        color = lang_colors.get(name, "#58a6ff")
        bar_w = max(10, int(pct * 3.1))
        delay = f"{idx * 0.25:.2f}s"
        lang_rows.append(f"""
    <circle cx="536" cy="{y - 4}" r="4" fill="{color}"/>
    <text x="548" y="{y}" class="mono-label">{escape(name)}</text>
    <text x="960" y="{y}" text-anchor="end" class="mono-dim">{pct}%</text>
    <rect x="532" y="{y + 7}" width="428" height="6" rx="3" fill="#161b22"/>
    <rect x="532" y="{y + 7}" width="{bar_w}" height="6" rx="3" fill="{color}" opacity="0.92">
      <animate attributeName="width" values="0;{bar_w};{bar_w};0" keyTimes="0;0.25;0.88;1" dur="6s" begin="{delay}" repeatCount="indefinite"/>
    </rect>""")
        y += 32

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 206" width="100%" height="206">
  <style>
    .kicker {{ font-family: "SFMono-Regular", Consolas, monospace; font-size: 11px; fill: #6e7681; letter-spacing: 1.4px; }}
    .big-num {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; font-size: 28px; font-weight: 700; fill: #f0f6fc; letter-spacing: -0.5px; }}
    .mono-label {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; font-size: 12.5px; font-weight: 500; fill: #e6edf3; }}
    .mono-dim {{ font-family: "SFMono-Regular", Consolas, monospace; font-size: 11px; fill: #6e7681; }}
    .bar-grow {{ transform-box: fill-box; transform-origin: left center; animation: growBar 5s ease-in-out infinite alternate; }}
    @keyframes growBar {{ 0% {{ transform: scaleX(0.88); opacity: 0.78; }} 100% {{ transform: scaleX(1); opacity: 1; }} }}
  </style>

  <rect x="1" y="1" width="998" height="204" rx="12" fill="#0d1117" stroke="#21262d" stroke-width="1"/>
  <line x1="490" y1="24" x2="490" y2="182" stroke="#21262d" stroke-width="1"/>

  <!-- Left: 2x2 Stat Tiles -->
  <text x="36" y="34" class="kicker">GITHUB SNAPSHOT</text>

  <rect x="36" y="50" width="200" height="62" rx="8" fill="#161b22" stroke="#21262d" stroke-width="1"/>
  <text x="54" y="80" class="big-num">{data['total_contribs']}</text>
  <text x="54" y="99" class="kicker">CONTRIBUTIONS</text>

  <rect x="252" y="50" width="200" height="62" rx="8" fill="#161b22" stroke="#21262d" stroke-width="1"/>
  <text x="270" y="80" class="big-num">{data['active_days']}</text>
  <text x="270" y="99" class="kicker">ACTIVE DAYS</text>

  <rect x="36" y="124" width="200" height="62" rx="8" fill="#161b22" stroke="#21262d" stroke-width="1"/>
  <text x="54" y="154" class="big-num">{data['repos']}</text>
  <text x="54" y="173" class="kicker">PUBLIC REPOS</text>

  <rect x="252" y="124" width="200" height="62" rx="8" fill="#161b22" stroke="#21262d" stroke-width="1"/>
  <text x="270" y="154" class="big-num">{data['followers']}</text>
  <text x="270" y="173" class="kicker">FOLLOWERS</text>

  <!-- Right: Language Breakdown -->
  <text x="532" y="34" class="kicker">LANGUAGE MIX</text>
  <text x="960" y="34" text-anchor="end" class="mono-dim">{escape(now_str)}</text>
  {''.join(lang_rows)}
</svg>
"""


def render_heatmap(data: dict) -> str:
    weeks = data.get("weeks", [])[-52:]
    level_colors = {
        "NONE": "#161b22",
        "FIRST_QUARTILE": "#0a3069",
        "SECOND_QUARTILE": "#1f6feb",
        "THIRD_QUARTILE": "#388bfd",
        "FOURTH_QUARTILE": "#58a6ff",
    }
    cells = []
    month_labels = []
    seen_months = set()

    start_x = 58
    start_y = 60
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
                    m_name = datetime.strptime(ym, "%Y-%m").strftime("%b")
                    month_labels.append(f'<text x="{x}" y="48" class="mono-dim">{m_name}</text>')
        for di, day in enumerate(days):
            y = start_y + di * step
            lvl = day.get("contributionLevel", "NONE")
            color = level_colors.get(lvl, "#161b22")
            if lvl != "NONE":
                delay = f"{(wi / 52.0) * 5.0:.2f}s"
                cells.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="3" fill="{color}"><animate attributeName="opacity" values="0.4;1;0.4;0.4" keyTimes="0;0.12;0.28;1" dur="5s" begin="{delay}" repeatCount="indefinite"/></rect>')
            else:
                cells.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="3" fill="{color}"/>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 206" width="100%" height="206">
  <defs>
    <linearGradient id="scanBeam" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#58a6ff" stop-opacity="0"/>
      <stop offset="50%" stop-color="#58a6ff" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#58a6ff" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="gridClip">
      <rect x="54" y="56" width="890" height="124" rx="4"/>
    </clipPath>
  </defs>

  <style>
    .kicker {{ font-family: "SFMono-Regular", Consolas, monospace; font-size: 11px; fill: #6e7681; letter-spacing: 1.4px; }}
    .mono-dim {{ font-family: "SFMono-Regular", Consolas, monospace; font-size: 10.5px; fill: #6e7681; }}
    .mono-val {{ font-family: "SFMono-Regular", Consolas, monospace; font-size: 11.5px; fill: #e6edf3; }}
    .active-cell {{ animation: cellWave 7s ease-in-out infinite; }}
    @keyframes cellWave {{
      0%, 100% {{ opacity: 0.72; }}
      10% {{ opacity: 1; }}
      24% {{ opacity: 0.72; }}
    }}
    .scanner {{
      animation: sweepX 7s linear infinite;
    }}
    @keyframes sweepX {{
      0% {{ transform: translateX(-140px); }}
      100% {{ transform: translateX(960px); }}
    }}
  </style>

  <rect x="1" y="1" width="998" height="204" rx="12" fill="#0d1117" stroke="#21262d" stroke-width="1"/>

  <text x="36" y="28" class="kicker">CONTRIBUTION TELEMETRY</text>
  <text x="960" y="28" text-anchor="end" class="mono-val">{data['total_contribs']} contributions · {data['active_days']} active days</text>

  <text x="24" y="85" class="mono-dim">Mon</text>
  <text x="24" y="119" class="mono-dim">Wed</text>
  <text x="24" y="153" class="mono-dim">Fri</text>

  {''.join(month_labels)}
  {''.join(cells)}

  <!-- Animated Radar Sweep across the heatmap -->
  <g clip-path="url(#gridClip)">
    <rect x="-120" y="56" width="120" height="124" fill="url(#scanBeam)">
      <animateTransform attributeName="transform" type="translate" from="0 0" to="1120 0" dur="5s" repeatCount="indefinite"/>
    </rect>
    <line x1="-2" y1="56" x2="-2" y2="180" stroke="#79c0ff" stroke-opacity="0.45" stroke-width="1.5">
      <animateTransform attributeName="transform" type="translate" from="0 0" to="1120 0" dur="5s" repeatCount="indefinite"/>
    </line>
  </g>

  <text x="836" y="191" class="mono-dim">Less</text>
  <rect x="870" y="182" width="11" height="11" rx="2.5" fill="#161b22"/>
  <rect x="885" y="182" width="11" height="11" rx="2.5" fill="#0a3069"/>
  <rect x="900" y="182" width="11" height="11" rx="2.5" fill="#1f6feb"/>
  <rect x="915" y="182" width="11" height="11" rx="2.5" fill="#388bfd"/>
  <rect x="930" y="182" width="11" height="11" rx="2.5" fill="#58a6ff"/>
  <text x="948" y="191" class="mono-dim">More</text>
</svg>
"""


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    data = fetch_data()
    with open(os.path.join(OUT_DIR, "stats-ledger.svg"), "w", encoding="utf-8") as f:
        f.write(render_stats(data))
    if data["weeks"]:
        with open(os.path.join(OUT_DIR, "heatmap.svg"), "w", encoding="utf-8") as f:
            f.write(render_heatmap(data))
    print("Generated stats-ledger.svg and animated heatmap.svg")


if __name__ == "__main__":
    main()
