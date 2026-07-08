from repohealthbar.github_client import RepoStats
from repohealthbar.scoring import compute_health, level_progress


def _stats(**overrides) -> RepoStats:
    defaults = dict(
        owner="test",
        name="repo",
        stars=0,
        forks=0,
        days_since_last_push=1,
        open_issue_ages_days=[],
        open_pr_ages_days=[],
        contributor_count=5,
        recent_commit_count=10,
    )
    defaults.update(overrides)
    return RepoStats(**defaults)


def test_perfectly_healthy_repo_scores_near_100():
    stats = _stats(days_since_last_push=1, contributor_count=10)
    health = compute_health(stats)
    assert health.score == 100
    assert health.level == "Legendary"


def test_dead_repo_scores_zero_recency_points():
    stats = _stats(days_since_last_push=200)
    health = compute_health(stats)
    assert health.recency_points == 0


def test_recently_pushed_repo_gets_full_recency_points():
    stats = _stats(days_since_last_push=2)
    health = compute_health(stats)
    assert health.recency_points == 30


def test_all_stale_issues_zeroes_issue_points():
    stats = _stats(open_issue_ages_days=[100, 200, 300])
    health = compute_health(stats)
    assert health.issue_points == 0


def test_no_open_issues_gives_full_issue_points():
    stats = _stats(open_issue_ages_days=[])
    health = compute_health(stats)
    assert health.issue_points == 25


def test_mixed_fresh_and_stale_issues_gives_partial_credit():
    stats = _stats(open_issue_ages_days=[5, 100])  # one fresh, one stale
    health = compute_health(stats)
    assert 0 < health.issue_points < 25


def test_single_contributor_gets_low_contributor_score():
    stats = _stats(contributor_count=1)
    health = compute_health(stats)
    assert health.contributor_points < 20


def test_five_or_more_contributors_gets_full_contributor_score():
    stats = _stats(contributor_count=5)
    health = compute_health(stats)
    assert health.contributor_points == 20

    stats_more = _stats(contributor_count=50)
    health_more = compute_health(stats_more)
    assert health_more.contributor_points == 20  # caps, doesn't exceed max


def test_zero_contributors_scores_zero_not_negative():
    stats = _stats(contributor_count=0)
    health = compute_health(stats)
    assert health.contributor_points == 0


def test_level_bands():
    assert compute_health(_stats(days_since_last_push=1, contributor_count=10)).level == "Legendary"
    assert compute_health(_stats(days_since_last_push=60, contributor_count=3)).level in (
        "Adventurer",
        "Hero",
    )
    assert compute_health(
        _stats(days_since_last_push=200, contributor_count=0, open_issue_ages_days=[100] * 10)
    ).level == "Fledgling"


def test_level_progress_mid_fledgling_band():
    progress = level_progress(20)
    assert progress.level == "Fledgling"
    assert progress.next_level == "Adventurer"
    assert progress.points_to_next == 21  # 41 - 20


def test_level_progress_mid_adventurer_band():
    progress = level_progress(55)
    assert progress.level == "Adventurer"
    assert progress.points_into_level == 14  # 55 - 41
    assert progress.next_level == "Hero"
    assert progress.points_to_next == 16  # 71 - 55


def test_level_progress_mid_hero_band():
    progress = level_progress(80)
    assert progress.level == "Hero"
    assert progress.next_level == "Legendary"
    assert progress.points_to_next == 11  # 91 - 80


def test_level_progress_at_legendary_has_no_next_level():
    progress = level_progress(95)
    assert progress.level == "Legendary"
    assert progress.next_level is None
    assert progress.points_to_next == 0


def test_level_progress_at_exact_band_boundary():
    progress = level_progress(41)  # exactly the start of Adventurer
    assert progress.level == "Adventurer"
    assert progress.points_into_level == 0


def test_level_progress_at_zero():
    progress = level_progress(0)
    assert progress.level == "Fledgling"
    assert progress.points_into_level == 0
    assert progress.points_to_next == 41


def test_level_progress_at_perfect_100():
    progress = level_progress(100)
    assert progress.level == "Legendary"
    assert progress.next_level is None
