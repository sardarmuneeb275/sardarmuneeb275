#!/usr/bin/env python3
"""Auto-update the profile README from the GitHub API.

Rewrites two marked sections in README.md:
  <!-- AUTO:LATEST:START --> ... <!-- AUTO:LATEST:END -->
      Table of the most recently updated public project repositories.
  <!-- AUTO:STATS:START --> ... <!-- AUTO:STATS:END -->
      One line with public repository / star / follower counts.

Run by .github/workflows/update-profile.yml once a day. It uses only the
Python standard library, so there is nothing to install. In GitHub Actions
the GITHUB_TOKEN environment variable raises the API rate limit; locally it
also works without a token.
"""

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

USERNAME = "sardarmuneeb275"
README = Path(__file__).resolve().parent.parent / "README.md"

# Repositories that should never appear in "Latest Activity":
# this profile repo itself, the portfolio site, test/internship-task repos.
EXCLUDE = {
    "sardar-muneeb",
    "sardarmuneeb275",
    "sardarmuneeb275.github.io",
    "test-repo",
    "MuneebKhan",
    "OIBSIP",
    "-nextgenlearners-week1-data-cleaning",
    "foreignhire-task1-python-notebook-setup",
}

MAX_ROWS = 5


def api_get(path: str):
    """GET a GitHub API path and return the parsed JSON."""
    request = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={"Accept": "application/vnd.github+json",
                 "User-Agent": f"{USERNAME}-profile-readme-bot"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def latest_table(repos: list) -> str:
    """Markdown table of the most recently updated project repositories."""
    projects = [r for r in repos
                if not r["fork"] and not r["archived"]
                and r["name"] not in EXCLUDE]
    projects.sort(key=lambda r: r["pushed_at"], reverse=True)

    lines = ["| Repository | Language | ⭐ | Last updated |",
             "|---|---|---|---|"]
    for repo in projects[:MAX_ROWS]:
        language = repo["language"] or "—"
        updated = repo["pushed_at"][:10]  # YYYY-MM-DD
        lines.append(
            f"| [{repo['name']}]({repo['html_url']}) "
            f"| {language} | {repo['stargazers_count']} | {updated} |"
        )
    return "\n".join(lines)


def stats_line(user: dict, repos: list) -> str:
    total_stars = sum(r["stargazers_count"] for r in repos)
    return (
        f"<sub>📦 {user['public_repos']} public repositories · "
        f"⭐ {total_stars} total stars · "
        f"👥 {user['followers']} followers · "
        f"🤖 This section updates itself daily via GitHub Actions</sub>"
    )


def replace_section(text: str, marker: str, new_body: str) -> str:
    pattern = re.compile(
        rf"(<!-- AUTO:{marker}:START -->).*?(<!-- AUTO:{marker}:END -->)",
        re.DOTALL,
    )
    if not pattern.search(text):
        raise SystemExit(f"Marker AUTO:{marker} not found in README.md")
    return pattern.sub(rf"\1\n{new_body}\n\2", text)


def main() -> int:
    user = api_get(f"/users/{USERNAME}")
    repos = api_get(f"/users/{USERNAME}/repos?per_page=100&type=owner")

    text = README.read_text(encoding="utf-8")
    updated = replace_section(text, "LATEST", latest_table(repos))
    updated = replace_section(updated, "STATS", stats_line(user, repos))

    if updated == text:
        print("README already up to date.")
        return 0
    README.write_text(updated, encoding="utf-8")
    print("README updated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
