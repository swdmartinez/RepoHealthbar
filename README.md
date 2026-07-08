# RepoHealthbar ❤️

An RPG-style health check for a GitHub repo. Point it at any public repo and
get back a health bar, a level (Fledgling → Adventurer → Hero → Legendary),
and a quest log of concrete, actionable fixes when something's unhealthy.

## Why this exists

Repo health dashboards tend to be a wall of numbers nobody looks at twice.
Turning the same numbers into a health bar and a quest log doesn't change
what's being measured — it changes whether people actually act on it. "12
stale issues" is a stat. "Vanquish the Stale Issue Horde" is a quest someone
might actually pick up.

## What it measures

Health (0-100) is built from four real metrics, no vibes involved:

| Category | Points | What it checks |
|---|---|---|
| Recency | 30 | Days since the last push — fresher is healthier |
| Issue backlog | 25 | What fraction of open issues have sat untouched 60+ days |
| PR backlog | 25 | What fraction of open PRs have waited 14+ days for review |
| Contributor bus factor | 20 | More contributors (up to 5) means less risk if one person leaves |

Levels, each with an XP bar showing progress toward the next one:
- **91-100** — Legendary
- **71-90** — Hero
- **41-70** — Adventurer
- **0-40** — Fledgling

## Quests

When a metric crosses an unhealthy threshold, it shows up as a quest instead
of a buried stat:

- **Revive the Repo** — no commits in 180+ days
- **Rekindle the Flame** — no commits in 30+ days (warning tier)
- **Vanquish the Stale Issue Horde** — 10+ issues untouched for 60+ days
- **Clear the Stale Issues** — 3-9 issues untouched for 60+ days
- **Storm the PR Backlog** — 5+ PRs waiting 14+ days for review
- **Review the Waiting PRs** — 1-4 PRs waiting 14+ days
- **Tame the Issue Flood** — 50+ open issues total, regardless of age
- **Clear the PR Pile-up** — 20+ open PRs total, regardless of age
- **The Review Bottleneck** — open PR count is 3x+ the contributor count (reviews can't keep pace)
- **Summon More Allies** — one contributor or fewer on record
- **The Unlicensed Realm** — no license file detected
- **No Guardian at the Gate** — no CI workflows found under `.github/workflows`
- **The Empty Scroll** — no README found
- **Flesh Out the Scroll** — README exists but is under 200 bytes

A healthy repo just shows an empty quest log — that's the win state.

## Achievements

The flip side of quests — badges for what a repo is doing well. All five
always show up, greyed out and locked until earned, so there's a visible
sense of progress toward the ones you haven't hit yet:

- 🏆 **Speed Demon** — pushed within the last day
- 🏆 **Full Party** — 10+ contributors
- 🏆 **Crowd Favorite** — 1,000+ stars
- 🏆 **Clean Slate** — no stale issues or PRs
- 🏆 **Fully Equipped** — has a license, CI, and a substantial README, all at once

## Share this repo's status

Every check generates a shareable status badge — a shields.io-style image
plus a ready-to-paste markdown snippet — that can go straight into the
*actual* repo's own README. If the app knows its own deployed URL, the badge
links back to a live re-check of that repo instead of just linking to GitHub.

Streamlit apps can't detect their own public URL automatically, so this is
set once via a secret rather than typed in every session:

**Locally:**
```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# edit .streamlit/secrets.toml and set APP_URL to wherever you deploy this
```

**On Streamlit Community Cloud:** open your app's *Settings → Secrets* in
the dashboard and paste in:
```toml
APP_URL = "https://your-app-name.streamlit.app"
```

If it's never set, the app just falls back to a manual sidebar field for
that session — nothing breaks, it's just not permanent.

## Install and run

```bash
git clone https://github.com/<your-username>/repohealthbar.git
cd repohealthbar
pip install -r requirements.txt
streamlit run app.py
```

Enter any public repo's owner and name (e.g. owner `torvalds`, repo `linux`)
and hit Check Repo Health.

### Rate limits

This uses GitHub's public REST API. Each check makes roughly 6-10 requests
(repo info, issues, PRs, contributors, recent commits, plus CI and README
existence checks — more if any list is heavily paginated). Unauthenticated
requests are capped at 60/hour per IP address, which covers a handful of
checks but can run out fast. Add a
[personal access token](https://github.com/settings/tokens) in the sidebar
(no scopes needed for public repos) to raise that to 5,000/hour. It's used
only for that session's requests — never stored or logged.

## Development

```bash
pip install -r requirements-dev.txt
pytest
```

All GitHub API calls are mocked in tests, so the suite runs with no network
access and no rate-limit risk. The scoring and quest logic
(`repohealthbar/scoring.py`, `repohealthbar/quests.py`) are pure functions over a
`RepoStats` object, tested independently of both the API client and the UI.

## Ideas for extending this

- A file-churn heatmap (which files change most often — a common bug hotspot),
  using the commits API's per-file stats
- Track a repo's score over time and show HP trending up or down
- A "party" view comparing several repos side by side

## License

MIT — see `LICENSE`.
