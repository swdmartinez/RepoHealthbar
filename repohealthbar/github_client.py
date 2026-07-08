"""Fetch the raw metrics needed to score a repo's health.

Uses the public GitHub REST API. Works unauthenticated (60 requests/hour
per IP), or with a personal access token passed in for a much higher limit
(5000/hour) — pass one via `token` if you're hitting rate limits.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import requests

API_BASE = "https://api.github.com"
TIMEOUT_SECONDS = 10


class GitHubClientError(RuntimeError):
    """Raised for any GitHub API failure: not found, rate limited, network error."""


@dataclass
class RepoStats:
    owner: str
    name: str
    stars: int
    forks: int
    days_since_last_push: float
    open_issue_ages_days: list[float] = field(default_factory=list)
    open_pr_ages_days: list[float] = field(default_factory=list)
    contributor_count: int = 0
    recent_commit_count: int = 0  # commits in the last 30 days
    has_license: bool = False
    has_ci: bool = False
    has_readme: bool = False
    readme_size_bytes: int = 0


def _get(url: str, token: str | None, params: dict | None = None) -> requests.Response:
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = requests.get(url, headers=headers, params=params, timeout=TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        raise GitHubClientError(f"Couldn't reach GitHub: {exc}") from exc

    if response.status_code == 404:
        raise GitHubClientError("Repo not found. Check the owner/name and that it's public.")
    if response.status_code == 403 and "rate limit" in response.text.lower():
        raise GitHubClientError(
            "GitHub API rate limit hit. Unauthenticated requests are capped at "
            "60/hour — add a personal access token to raise that to 5000/hour."
        )
    if not response.ok:
        raise GitHubClientError(f"GitHub API error ({response.status_code}): {response.text[:200]}")

    return response


def _parse_iso(timestamp: str) -> datetime:
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00"))


def _age_in_days(timestamp: str, now: datetime) -> float:
    return (now - _parse_iso(timestamp)).total_seconds() / 86400


def _exists(url: str, token: str | None) -> tuple[bool, dict | None]:
    """Check whether a GitHub path exists.

    Unlike `_get`, a 404 here just means "not present" and returns (False,
    None) rather than raising — this is for optional-file checks (README,
    CI config) where absence is a normal, expected outcome, not an error.
    Other failures (rate limit, network, etc.) still raise normally.
    """
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = requests.get(url, headers=headers, timeout=TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        raise GitHubClientError(f"Couldn't reach GitHub: {exc}") from exc

    if response.status_code == 404:
        return False, None
    if response.status_code == 403 and "rate limit" in response.text.lower():
        raise GitHubClientError(
            "GitHub API rate limit hit. Unauthenticated requests are capped at "
            "60/hour — add a personal access token to raise that to 5000/hour."
        )
    if not response.ok:
        raise GitHubClientError(f"GitHub API error ({response.status_code}): {response.text[:200]}")

    return True, response.json()


def _paginate(url: str, token: str | None, params: dict, max_pages: int = 5) -> list[dict]:
    """Fetch up to max_pages of results (100 per page) from a list endpoint."""
    items: list[dict] = []
    page = 1
    params = {**params, "per_page": 100}
    while page <= max_pages:
        response = _get(url, token, params={**params, "page": page})
        batch = response.json()
        if not batch:
            break
        items.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return items


def fetch_repo_stats(owner: str, name: str, token: str | None = None) -> RepoStats:
    """Fetch and assemble everything needed to score a repo's health."""
    now = datetime.now(timezone.utc)

    repo_info = _get(f"{API_BASE}/repos/{owner}/{name}", token).json()
    days_since_last_push = _age_in_days(repo_info["pushed_at"], now)

    # The issues endpoint includes PRs too; filter them out to get true issues.
    raw_issues = _paginate(
        f"{API_BASE}/repos/{owner}/{name}/issues", token, {"state": "open"}
    )
    open_issue_ages = [
        _age_in_days(item["created_at"], now) for item in raw_issues if "pull_request" not in item
    ]

    raw_prs = _paginate(f"{API_BASE}/repos/{owner}/{name}/pulls", token, {"state": "open"})
    open_pr_ages = [_age_in_days(item["created_at"], now) for item in raw_prs]

    contributors = _paginate(f"{API_BASE}/repos/{owner}/{name}/contributors", token, {}, max_pages=3)

    since = (now - timedelta(days=30)).isoformat()
    recent_commits = _paginate(
        f"{API_BASE}/repos/{owner}/{name}/commits", token, {"since": since}, max_pages=3
    )

    # repo_info already includes license info (null if none) with no extra call.
    has_license = repo_info.get("license") is not None

    has_ci, _ = _exists(f"{API_BASE}/repos/{owner}/{name}/contents/.github/workflows", token)

    has_readme, readme_info = _exists(f"{API_BASE}/repos/{owner}/{name}/readme", token)
    readme_size = readme_info.get("size", 0) if readme_info else 0

    return RepoStats(
        owner=owner,
        name=name,
        stars=repo_info.get("stargazers_count", 0),
        forks=repo_info.get("forks_count", 0),
        days_since_last_push=days_since_last_push,
        open_issue_ages_days=open_issue_ages,
        open_pr_ages_days=open_pr_ages,
        contributor_count=len(contributors),
        recent_commit_count=len(recent_commits),
        has_license=has_license,
        has_ci=has_ci,
        has_readme=has_readme,
        readme_size_bytes=readme_size,
    )
