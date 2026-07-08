"""Generate quests from repo stats — concrete, actionable, tied to real numbers."""

from __future__ import annotations

from dataclasses import dataclass

from .github_client import RepoStats
from .scoring import (
    DEAD_REPO_THRESHOLD_DAYS,
    STALE_ISSUE_THRESHOLD_DAYS,
    STALE_PR_THRESHOLD_DAYS,
)


ISSUE_FLOOD_THRESHOLD = 50
PR_PILEUP_THRESHOLD = 20
REVIEW_BOTTLENECK_RATIO = 3  # open PRs per contributor before it's a bottleneck

FULL_PARTY_CONTRIBUTORS = 10
CROWD_FAVORITE_STARS = 1000
SPEED_DEMON_DAYS = 1
THIN_README_BYTES = 200  # below this, a README barely counts as documentation


@dataclass(frozen=True)
class Quest:
    title: str
    description: str
    severity: str  # "critical" | "warning" | "minor"


@dataclass(frozen=True)
class Achievement:
    title: str
    description: str  # shown when earned
    locked_hint: str  # shown when not yet earned
    earned: bool


def generate_quests(stats: RepoStats) -> list[Quest]:
    quests: list[Quest] = []

    if stats.days_since_last_push >= DEAD_REPO_THRESHOLD_DAYS:
        quests.append(
            Quest(
                title="Revive the Repo",
                description=(
                    f"No commits in {int(stats.days_since_last_push)} days. "
                    "Push something, even small, to bring this repo back from the dead."
                ),
                severity="critical",
            )
        )
    elif stats.days_since_last_push >= 30:
        quests.append(
            Quest(
                title="Rekindle the Flame",
                description=(
                    f"It's been {int(stats.days_since_last_push)} days since the last commit. "
                    "A little activity keeps the repo from going stale."
                ),
                severity="warning",
            )
        )

    stale_issues = [a for a in stats.open_issue_ages_days if a > STALE_ISSUE_THRESHOLD_DAYS]
    if len(stale_issues) >= 10:
        quests.append(
            Quest(
                title="Vanquish the Stale Issue Horde",
                description=(
                    f"{len(stale_issues)} open issues haven't been touched in "
                    f"{STALE_ISSUE_THRESHOLD_DAYS}+ days. Triage, close, or claim them."
                ),
                severity="critical",
            )
        )
    elif len(stale_issues) >= 3:
        quests.append(
            Quest(
                title="Clear the Stale Issues",
                description=(
                    f"{len(stale_issues)} open issues are older than "
                    f"{STALE_ISSUE_THRESHOLD_DAYS} days. Worth a triage pass."
                ),
                severity="warning",
            )
        )

    stale_prs = [a for a in stats.open_pr_ages_days if a > STALE_PR_THRESHOLD_DAYS]
    if len(stale_prs) >= 5:
        quests.append(
            Quest(
                title="Storm the PR Backlog",
                description=(
                    f"{len(stale_prs)} pull requests have been waiting "
                    f"{STALE_PR_THRESHOLD_DAYS}+ days for review. Review, merge, or close them."
                ),
                severity="critical",
            )
        )
    elif len(stale_prs) >= 1:
        quests.append(
            Quest(
                title="Review the Waiting PRs",
                description=(
                    f"{len(stale_prs)} pull request(s) have been open "
                    f"{STALE_PR_THRESHOLD_DAYS}+ days. Give them a look."
                ),
                severity="minor",
            )
        )

    total_open_issues = len(stats.open_issue_ages_days)
    if total_open_issues >= ISSUE_FLOOD_THRESHOLD:
        quests.append(
            Quest(
                title="Tame the Issue Flood",
                description=(
                    f"{total_open_issues} open issues total, regardless of age. "
                    "Even a fast triage pass would help — an overwhelming backlog "
                    "discourages new contributors from engaging at all."
                ),
                severity="warning",
            )
        )

    total_open_prs = len(stats.open_pr_ages_days)
    if total_open_prs >= PR_PILEUP_THRESHOLD:
        quests.append(
            Quest(
                title="Clear the PR Pile-up",
                description=(
                    f"{total_open_prs} pull requests open at once. Worth a pass to "
                    "merge or close what's stalled before it grows further."
                ),
                severity="warning",
            )
        )

    if (
        stats.contributor_count > 0
        and total_open_prs >= stats.contributor_count * REVIEW_BOTTLENECK_RATIO
        and total_open_prs >= 5
    ):
        quests.append(
            Quest(
                title="The Review Bottleneck",
                description=(
                    f"{total_open_prs} open PRs against only {stats.contributor_count} "
                    "known contributor(s) — reviews likely can't keep pace with submissions. "
                    "Consider adding reviewers or a review rotation."
                ),
                severity="warning",
            )
        )

    if not stats.has_license:
        quests.append(
            Quest(
                title="The Unlicensed Realm",
                description=(
                    "No license file detected. Without one, others can't clearly "
                    "tell how (or whether) they're allowed to use this code."
                ),
                severity="minor",
            )
        )

    if not stats.has_ci:
        quests.append(
            Quest(
                title="No Guardian at the Gate",
                description=(
                    "No CI workflows found under .github/workflows. Automated checks "
                    "on every PR catch regressions before a human has to."
                ),
                severity="warning",
            )
        )

    if not stats.has_readme:
        quests.append(
            Quest(
                title="The Empty Scroll",
                description=(
                    "No README found. This is usually the first thing anyone sees — "
                    "worth having even a short one."
                ),
                severity="warning",
            )
        )
    elif stats.readme_size_bytes < THIN_README_BYTES:
        quests.append(
            Quest(
                title="Flesh Out the Scroll",
                description=(
                    f"The README is only {stats.readme_size_bytes} bytes. Worth expanding "
                    "with what the project does and how to get started."
                ),
                severity="minor",
            )
        )

    if stats.contributor_count <= 1:
        quests.append(
            Quest(
                title="Summon More Allies",
                description=(
                    "Only one contributor on record. A bus factor of one is risky — "
                    "consider inviting others to contribute."
                ),
                severity="warning",
            )
        )

    return quests


def generate_achievements(stats: RepoStats) -> list[Achievement]:
    """All possible achievement badges, each flagged earned or locked.

    Always returns the full set (not just earned ones) so the UI can show
    locked badges greyed out — that's what gives a sense of progress toward
    the ones not yet unlocked.
    """
    speed_demon_earned = stats.days_since_last_push <= SPEED_DEMON_DAYS
    full_party_earned = stats.contributor_count >= FULL_PARTY_CONTRIBUTORS
    crowd_favorite_earned = stats.stars >= CROWD_FAVORITE_STARS

    stale_issues = [a for a in stats.open_issue_ages_days if a > STALE_ISSUE_THRESHOLD_DAYS]
    stale_prs = [a for a in stats.open_pr_ages_days if a > STALE_PR_THRESHOLD_DAYS]
    clean_slate_earned = not stale_issues and not stale_prs

    fully_equipped_earned = (
        stats.has_license and stats.has_ci and stats.has_readme
        and stats.readme_size_bytes >= THIN_README_BYTES
    )

    return [
        Achievement(
            title="🏆 Speed Demon",
            description="Pushed within the last day. Actively maintained.",
            locked_hint=f"Push within the last {SPEED_DEMON_DAYS} day to unlock.",
            earned=speed_demon_earned,
        ),
        Achievement(
            title="🏆 Full Party",
            description=f"{stats.contributor_count} contributors on record. Healthy bus factor.",
            locked_hint=f"Reach {FULL_PARTY_CONTRIBUTORS}+ contributors to unlock.",
            earned=full_party_earned,
        ),
        Achievement(
            title="🏆 Crowd Favorite",
            description=f"{stats.stars:,} stars. This one's found its audience.",
            locked_hint=f"Reach {CROWD_FAVORITE_STARS:,}+ stars to unlock.",
            earned=crowd_favorite_earned,
        ),
        Achievement(
            title="🏆 Clean Slate",
            description="No stale issues or PRs. The backlog is under control.",
            locked_hint="Clear all issues/PRs older than their stale thresholds to unlock.",
            earned=clean_slate_earned,
        ),
        Achievement(
            title="🏆 Fully Equipped",
            description="Has a license, CI, and a real README. Built to last.",
            locked_hint="Add a license, a CI workflow, and a substantial README to unlock.",
            earned=fully_equipped_earned,
        ),
    ]
