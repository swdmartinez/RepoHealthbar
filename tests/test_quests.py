from repohealthbar.github_client import RepoStats
from repohealthbar.quests import generate_achievements, generate_quests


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
        has_license=True,
        has_ci=True,
        has_readme=True,
        readme_size_bytes=1000,
    )
    defaults.update(overrides)
    return RepoStats(**defaults)


def test_healthy_repo_gets_no_quests():
    stats = _stats()
    assert generate_quests(stats) == []


def test_dead_repo_gets_critical_revive_quest():
    stats = _stats(days_since_last_push=200)
    quests = generate_quests(stats)
    titles = [q.title for q in quests]
    assert "Revive the Repo" in titles
    revive = next(q for q in quests if q.title == "Revive the Repo")
    assert revive.severity == "critical"


def test_moderately_stale_repo_gets_warning_not_critical():
    stats = _stats(days_since_last_push=45)
    quests = generate_quests(stats)
    titles = [q.title for q in quests]
    assert "Rekindle the Flame" in titles
    assert "Revive the Repo" not in titles


def test_large_stale_issue_backlog_triggers_critical_quest():
    stats = _stats(open_issue_ages_days=[100] * 15)
    quests = generate_quests(stats)
    critical = [q for q in quests if q.severity == "critical"]
    assert any("Stale Issue Horde" in q.title for q in critical)


def test_small_stale_issue_backlog_triggers_warning_quest():
    stats = _stats(open_issue_ages_days=[100, 90, 70])
    quests = generate_quests(stats)
    assert any(q.title == "Clear the Stale Issues" and q.severity == "warning" for q in quests)


def test_large_stale_pr_backlog_triggers_critical_quest():
    stats = _stats(open_pr_ages_days=[20] * 6)
    quests = generate_quests(stats)
    assert any("PR Backlog" in q.title and q.severity == "critical" for q in quests)


def test_single_contributor_triggers_ally_quest():
    stats = _stats(contributor_count=1)
    quests = generate_quests(stats)
    assert any(q.title == "Summon More Allies" for q in quests)


def test_zero_contributors_also_triggers_ally_quest():
    stats = _stats(contributor_count=0)
    quests = generate_quests(stats)
    assert any(q.title == "Summon More Allies" for q in quests)


def test_fresh_issues_and_prs_dont_trigger_quests():
    stats = _stats(open_issue_ages_days=[1, 2, 3], open_pr_ages_days=[1, 2])
    quests = generate_quests(stats)
    assert quests == []


def test_large_total_issue_count_triggers_issue_flood_even_if_fresh():
    stats = _stats(open_issue_ages_days=[1] * 60)  # all fresh, but 60 of them
    quests = generate_quests(stats)
    assert any(q.title == "Tame the Issue Flood" for q in quests)


def test_small_total_issue_count_does_not_trigger_issue_flood():
    stats = _stats(open_issue_ages_days=[1] * 10)
    quests = generate_quests(stats)
    assert not any(q.title == "Tame the Issue Flood" for q in quests)


def test_large_total_pr_count_triggers_pr_pileup():
    stats = _stats(open_pr_ages_days=[1] * 25)  # all fresh, but 25 of them
    quests = generate_quests(stats)
    assert any(q.title == "Clear the PR Pile-up" for q in quests)


def test_review_bottleneck_triggers_when_prs_far_outnumber_contributors():
    stats = _stats(open_pr_ages_days=[1] * 15, contributor_count=2)
    quests = generate_quests(stats)
    assert any(q.title == "The Review Bottleneck" for q in quests)


def test_review_bottleneck_does_not_trigger_with_healthy_ratio():
    stats = _stats(open_pr_ages_days=[1, 2, 3], contributor_count=10)
    quests = generate_quests(stats)
    assert not any(q.title == "The Review Bottleneck" for q in quests)


def test_review_bottleneck_does_not_trigger_below_minimum_pr_count():
    # Ratio is technically bad (5 PRs, 1 contributor) but below the floor of 5 total.
    stats = _stats(open_pr_ages_days=[1, 2, 3, 4], contributor_count=1)
    quests = generate_quests(stats)
    assert not any(q.title == "The Review Bottleneck" for q in quests)


def test_fully_equipped_repo_gets_no_license_ci_readme_quests():
    stats = _stats()  # has_license/has_ci/has_readme all True by default
    quests = generate_quests(stats)
    titles = [q.title for q in quests]
    assert "The Unlicensed Realm" not in titles
    assert "No Guardian at the Gate" not in titles
    assert "The Empty Scroll" not in titles


def test_no_license_triggers_unlicensed_quest():
    stats = _stats(has_license=False)
    quests = generate_quests(stats)
    quest = next(q for q in quests if q.title == "The Unlicensed Realm")
    assert quest.severity == "minor"


def test_no_ci_triggers_guardian_quest():
    stats = _stats(has_ci=False)
    quests = generate_quests(stats)
    quest = next(q for q in quests if q.title == "No Guardian at the Gate")
    assert quest.severity == "warning"


def test_no_readme_triggers_empty_scroll_quest():
    stats = _stats(has_readme=False)
    quests = generate_quests(stats)
    assert any(q.title == "The Empty Scroll" for q in quests)


def test_thin_readme_triggers_flesh_out_quest_not_empty_scroll():
    stats = _stats(has_readme=True, readme_size_bytes=50)
    quests = generate_quests(stats)
    titles = [q.title for q in quests]
    assert "Flesh Out the Scroll" in titles
    assert "The Empty Scroll" not in titles


def test_substantial_readme_triggers_neither_readme_quest():
    stats = _stats(has_readme=True, readme_size_bytes=5000)
    quests = generate_quests(stats)
    titles = [q.title for q in quests]
    assert "Flesh Out the Scroll" not in titles
    assert "The Empty Scroll" not in titles


def test_fully_equipped_achievement_earned_with_all_present():
    stats = _stats(has_license=True, has_ci=True, has_readme=True, readme_size_bytes=1000)
    achievements = generate_achievements(stats)
    fully_equipped = next(a for a in achievements if a.title == "🏆 Fully Equipped")
    assert fully_equipped.earned is True


def test_fully_equipped_achievement_locked_if_missing_ci():
    stats = _stats(has_license=True, has_ci=False, has_readme=True, readme_size_bytes=1000)
    achievements = generate_achievements(stats)
    fully_equipped = next(a for a in achievements if a.title == "🏆 Fully Equipped")
    assert fully_equipped.earned is False


def test_fully_equipped_achievement_locked_if_readme_too_thin():
    stats = _stats(has_license=True, has_ci=True, has_readme=True, readme_size_bytes=10)
    achievements = generate_achievements(stats)
    fully_equipped = next(a for a in achievements if a.title == "🏆 Fully Equipped")
    assert fully_equipped.earned is False


def test_speed_demon_earned_for_very_recent_push():
    stats = _stats(days_since_last_push=0.5)
    achievements = generate_achievements(stats)
    speed_demon = next(a for a in achievements if a.title == "🏆 Speed Demon")
    assert speed_demon.earned is True


def test_speed_demon_locked_for_older_push():
    stats = _stats(days_since_last_push=5)
    achievements = generate_achievements(stats)
    speed_demon = next(a for a in achievements if a.title == "🏆 Speed Demon")
    assert speed_demon.earned is False
    assert speed_demon.locked_hint  # locked achievements still carry a hint


def test_full_party_earned_for_many_contributors():
    stats = _stats(contributor_count=15)
    achievements = generate_achievements(stats)
    full_party = next(a for a in achievements if a.title == "🏆 Full Party")
    assert full_party.earned is True


def test_crowd_favorite_earned_for_high_stars():
    stats = _stats(stars=5000)
    achievements = generate_achievements(stats)
    crowd_favorite = next(a for a in achievements if a.title == "🏆 Crowd Favorite")
    assert crowd_favorite.earned is True


def test_clean_slate_earned_when_no_stale_items():
    stats = _stats(open_issue_ages_days=[1, 2], open_pr_ages_days=[1])
    achievements = generate_achievements(stats)
    clean_slate = next(a for a in achievements if a.title == "🏆 Clean Slate")
    assert clean_slate.earned is True


def test_clean_slate_locked_with_stale_items():
    stats = _stats(open_issue_ages_days=[100])
    achievements = generate_achievements(stats)
    clean_slate = next(a for a in achievements if a.title == "🏆 Clean Slate")
    assert clean_slate.earned is False


def test_unhealthy_repo_still_returns_all_five_achievements_all_locked():
    stats = _stats(
        days_since_last_push=200,
        contributor_count=0,
        stars=0,
        open_issue_ages_days=[100] * 5,
        has_license=False,
        has_ci=False,
        has_readme=False,
        readme_size_bytes=0,
    )
    achievements = generate_achievements(stats)
    assert len(achievements) == 5
    assert all(a.earned is False for a in achievements)


def test_fully_earned_repo_has_all_five_achievements_earned():
    stats = _stats(
        days_since_last_push=0.1,
        contributor_count=20,
        stars=10000,
        open_issue_ages_days=[1],
        open_pr_ages_days=[1],
        has_license=True,
        has_ci=True,
        has_readme=True,
        readme_size_bytes=1000,
    )
    achievements = generate_achievements(stats)
    assert len(achievements) == 5
    assert all(a.earned is True for a in achievements)
