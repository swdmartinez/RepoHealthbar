"""Turn raw repo stats into an RPG-style health score, level, and breakdown."""

from __future__ import annotations

from dataclasses import dataclass

from .github_client import RepoStats

# Point budgets per category — chosen so no single factor can tank the score
# alone, but a repo that's bad on every axis bottoms out hard.
MAX_RECENCY_POINTS = 30
MAX_ISSUE_POINTS = 25
MAX_PR_POINTS = 25
MAX_CONTRIBUTOR_POINTS = 20

STALE_ISSUE_THRESHOLD_DAYS = 60
STALE_PR_THRESHOLD_DAYS = 14
DEAD_REPO_THRESHOLD_DAYS = 180

# Single source of truth for level bands, used both for the level name and
# for the XP-progress-within-level calculation below.
LEVEL_BANDS = [
    ("Fledgling", 0, 40),
    ("Adventurer", 41, 70),
    ("Hero", 71, 90),
    ("Legendary", 91, 100),
]


@dataclass(frozen=True)
class HealthResult:
    score: int  # 0-100
    level: str
    recency_points: int
    issue_points: int
    pr_points: int
    contributor_points: int


@dataclass(frozen=True)
class LevelProgress:
    level: str
    band_min: int
    band_max: int
    points_into_level: int
    points_needed_for_level: int
    next_level: str | None
    points_to_next: int


def _recency_score(days_since_last_push: float) -> int:
    if days_since_last_push <= 7:
        return MAX_RECENCY_POINTS
    if days_since_last_push >= DEAD_REPO_THRESHOLD_DAYS:
        return 0
    # Linear falloff between 7 and 180 days.
    fraction_remaining = 1 - (days_since_last_push - 7) / (DEAD_REPO_THRESHOLD_DAYS - 7)
    return round(MAX_RECENCY_POINTS * fraction_remaining)


def _issue_score(open_issue_ages_days: list[float]) -> int:
    if not open_issue_ages_days:
        return MAX_ISSUE_POINTS
    stale_fraction = sum(1 for age in open_issue_ages_days if age > STALE_ISSUE_THRESHOLD_DAYS) / len(
        open_issue_ages_days
    )
    return round(MAX_ISSUE_POINTS * (1 - stale_fraction))


def _pr_score(open_pr_ages_days: list[float]) -> int:
    if not open_pr_ages_days:
        return MAX_PR_POINTS
    stale_fraction = sum(1 for age in open_pr_ages_days if age > STALE_PR_THRESHOLD_DAYS) / len(
        open_pr_ages_days
    )
    return round(MAX_PR_POINTS * (1 - stale_fraction))


def _contributor_score(contributor_count: int) -> int:
    # Diminishing returns: 1 contributor is risky (bus factor of one), 5+ is
    # comfortably healthy. Caps at MAX_CONTRIBUTOR_POINTS.
    if contributor_count <= 0:
        return 0
    return min(MAX_CONTRIBUTOR_POINTS, round(MAX_CONTRIBUTOR_POINTS * contributor_count / 5))


def _level_for_score(score: int) -> str:
    for name, band_min, band_max in LEVEL_BANDS:
        if band_min <= score <= band_max:
            return name
    return "Legendary" if score > LEVEL_BANDS[-1][2] else "Fledgling"


def level_progress(score: int) -> LevelProgress:
    """Break a score down into progress within its current level band.

    Powers the XP bar: e.g. HP 55 as an Adventurer (band 41-70) is 14 points
    into a 30-point band, with 16 points to Hero.
    """
    for i, (name, band_min, band_max) in enumerate(LEVEL_BANDS):
        if band_min <= score <= band_max:
            points_into_level = score - band_min
            points_needed = band_max - band_min + 1
            if i + 1 < len(LEVEL_BANDS):
                next_level = LEVEL_BANDS[i + 1][0]
                next_band_min = LEVEL_BANDS[i + 1][1]
                points_to_next = next_band_min - score
            else:
                next_level = None
                points_to_next = 0
            return LevelProgress(
                level=name,
                band_min=band_min,
                band_max=band_max,
                points_into_level=points_into_level,
                points_needed_for_level=points_needed,
                next_level=next_level,
                points_to_next=points_to_next,
            )
    # Bands cover 0-100 inclusive so this shouldn't trigger; fail safe anyway.
    return LevelProgress("Fledgling", 0, 40, score, 41, "Adventurer", max(0, 41 - score))


def compute_health(stats: RepoStats) -> HealthResult:
    recency_points = _recency_score(stats.days_since_last_push)
    issue_points = _issue_score(stats.open_issue_ages_days)
    pr_points = _pr_score(stats.open_pr_ages_days)
    contributor_points = _contributor_score(stats.contributor_count)

    score = recency_points + issue_points + pr_points + contributor_points

    return HealthResult(
        score=score,
        level=_level_for_score(score),
        recency_points=recency_points,
        issue_points=issue_points,
        pr_points=pr_points,
        contributor_points=contributor_points,
    )
