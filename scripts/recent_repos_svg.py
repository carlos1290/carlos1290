#!/usr/bin/env python3
"""Genera una tarjeta SVG con repositorios propios recientemente actualizados."""

from __future__ import annotations

import html
import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

USERNAME = os.environ.get("GITHUB_USERNAME") or os.environ.get("GITHUB_REPOSITORY_OWNER") or "carlos1290"
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or os.environ.get("PAT") or ""
OUTPUT = Path(os.environ.get("RECENT_REPOS_OUTPUT", "profile/recent-repos.svg"))
LIMIT = int(os.environ.get("RECENT_REPOS_LIMIT", "4"))
WIDTH = 467
ITEM_HEIGHT = 52
BODY_TOP = 55


def truncate(text: str, max_length: int) -> str:
    """Acorta texto preservando espacios y agregando elipsis."""
    clean = " ".join((text or "").split())
    if len(clean) <= max_length:
        return clean
    return clean[: max_length - 1].rstrip() + "…"


def esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def parse_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def relative_time_es(value: str | None) -> str:
    """Devuelve una fecha relativa simple en español."""
    if not value:
        return "actualizado"

    then = parse_datetime(value)
    now = datetime.now(timezone.utc)
    seconds = max(0, int((now - then).total_seconds()))
    minutes = seconds // 60
    hours = minutes // 60
    days = hours // 24

    if seconds < 60:
        return "hace un momento"
    if minutes == 1:
        return "hace 1 min"
    if minutes < 60:
        return f"hace {minutes} min"
    if hours == 1:
        return "hace 1 h"
    if hours < 24:
        return f"hace {hours} h"
    if days == 1:
        return "hace 1 día"
    if days < 30:
        return f"hace {days} días"
    months = days // 30
    if months == 1:
        return "hace 1 mes"
    if months < 12:
        return f"hace {months} meses"
    years = days // 365
    if years == 1:
        return "hace 1 año"
    return f"hace {years} años"


def fetch_repositories(username: str) -> list[dict[str, Any]]:
    query = "sort=pushed&direction=desc&per_page=30&type=owner"
    url = f"https://api.github.com/users/{username}/repos?{query}"
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "carlos1290-profile-readme",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    if TOKEN:
        request.add_header("Authorization", f"Bearer {TOKEN}")

    with urllib.request.urlopen(request, timeout=20) as response:
        payload = json.load(response)

    if not isinstance(payload, list):
        raise RuntimeError("GitHub API no devolvió una lista de repositorios")

    repos = [
        repo
        for repo in payload
        if isinstance(repo, dict)
        and repo.get("fork") is False
        and repo.get("archived") is False
        and repo.get("private") is False
        and repo.get("name") != username
    ]
    repos.sort(key=lambda repo: repo.get("pushed_at") or "", reverse=True)
    return repos[:LIMIT]


def render_svg(repos: list[dict[str, Any]]) -> str:
    item_count = max(1, len(repos))
    height = BODY_TOP + item_count * ITEM_HEIGHT + 20
    title = "Actividad reciente"

    if repos:
        accessible_description = ", ".join(truncate(str(repo.get("name") or ""), 50) for repo in repos)
        items = []
        for index, repo in enumerate(repos):
            name = truncate(str(repo.get("name") or "repositorio"), 44)
            description = truncate(str(repo.get("description") or "Sin descripción"), 62)
            language = truncate(str(repo.get("language") or "Sin lenguaje"), 28)
            pushed_at = str(repo.get("pushed_at") or "")
            meta = f"{language} · {relative_time_es(pushed_at)}"
            offset = index * ITEM_HEIGHT
            items.append(
                f"""
      <g transform="translate(0, {offset})">
        <rect class="dot" x="0" y="4" width="5" height="5" rx="1.5" />
        <text class="repo" x="15" y="10">{esc(name)}</text>
        <text class="meta" x="15" y="25">{esc(truncate(meta, 58))}</text>
        <text class="desc" x="15" y="40">{esc(description)}</text>
      </g>"""
            )
        body = "\n".join(items)
    else:
        accessible_description = "No hay repositorios recientes para mostrar."
        body = """
      <text class="desc" x="0" y="15">No hay repositorios recientes para mostrar.</text>"""

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg
  width="{WIDTH}"
  height="{height}"
  viewBox="0 0 {WIDTH} {height}"
  fill="none"
  xmlns="http://www.w3.org/2000/svg"
  role="img"
  aria-labelledby="titleId descId"
>
  <title id="titleId">{esc(title)}</title>
  <desc id="descId">{esc(accessible_description)}</desc>
  <style>
    .card-bg {{
      fill: #FFFFFF;
      stroke: #e4e2e2;
      stroke-opacity: 0;
    }}
    .header {{
      font: 600 18px 'Segoe UI', Ubuntu, Sans-Serif;
      fill: #007A3D;
    }}
    .repo {{
      font: 600 14px 'Segoe UI', Ubuntu, Sans-Serif;
      fill: #1F2328;
    }}
    .meta {{
      font: 400 11px 'Segoe UI', Ubuntu, Sans-Serif;
      fill: #007A3D;
    }}
    .desc {{
      font: 400 11px 'Segoe UI', Ubuntu, Sans-Serif;
      fill: #1F2328;
    }}
    .dot {{
      fill: #007A3D;
    }}

    @media (prefers-color-scheme: dark) {{
      .card-bg {{ fill: #0D1117; stroke: #e4e2e2; }}
      .header {{ fill: #00FF7F; }}
      .repo {{ fill: #C9D1D9; }}
      .meta {{ fill: #00FF7F; }}
      .desc {{ fill: #C9D1D9; }}
      .dot {{ fill: #00FF7F; }}
    }}
  </style>

  <rect
    class="card-bg"
    x="0.5"
    y="0.5"
    rx="4.5"
    height="99%"
    width="{WIDTH - 1}"
  />

  <g transform="translate(25, 35)">
    <text class="header" x="0" y="0">{esc(title)}</text>
  </g>

  <g transform="translate(25, {BODY_TOP})">
    {body}
  </g>
</svg>
"""


def main() -> None:
    repos = fetch_repositories(USERNAME)
    svg = render_svg(repos)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
