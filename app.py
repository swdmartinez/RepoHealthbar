"""repohealthbar: an RPG-style health check for a GitHub repo."""

import streamlit as st

from repohealthbar.badge import build_badge_markdown, build_badge_url
from repohealthbar.github_client import GitHubClientError, fetch_repo_stats
from repohealthbar.quests import generate_achievements, generate_quests
from repohealthbar.scoring import compute_health, level_progress

st.set_page_config(page_title="RepoHealthbar", page_icon="❤️", layout="centered")

LEVEL_COLORS = {
    "Fledgling": "#c0392b",
    "Adventurer": "#e67e22",
    "Hero": "#27ae60",
    "Legendary": "#8e44ad",
}

SEVERITY_STYLE = {
    "critical": ("🔴", "#c0392b"),
    "warning": ("🟠", "#e67e22"),
    "minor": ("🟡", "#f1c40f"),
}

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap');
    .rq-title { font-family: 'Press Start 2P', monospace; font-size: 22px; margin-bottom: 4px; }
    .rq-level { font-family: 'Press Start 2P', monospace; font-size: 13px; }
    .rq-hpbar-bg {
        background: #2b2b2b; border-radius: 8px; padding: 4px; border: 3px solid #111;
    }
    .rq-hpbar-fill {
        height: 26px; border-radius: 5px;
        transition: width 0.6s ease-in-out;
    }
    .rq-hp-label {
        font-family: 'Press Start 2P', monospace; font-size: 12px; color: white;
        text-align: center; margin-top: -22px; text-shadow: 1px 1px 2px black;
    }
    .rq-quest-card {
        border: 2px solid #444; border-radius: 8px; padding: 12px 16px; margin-bottom: 10px;
        background: #1e1e1e;
    }
    .rq-quest-title { font-weight: 700; font-size: 15px; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="rq-title">❤️ RepoHealthbar</div>', unsafe_allow_html=True)
st.caption("Point it at a public GitHub repo. Get back a health bar, a level, and a quest log.")

with st.sidebar:
    st.subheader("Optional: GitHub token")
    st.write(
        "Unauthenticated requests are capped at 60/hour by GitHub. Add a "
        "personal access token to raise that to 5000/hour."
    )
    github_token = st.text_input(
        "GitHub personal access token",
        type="password",
        placeholder="ghp_...",
        help="Never stored or logged — used only for this session's requests.",
    )
    st.caption(
        "[Create a token](https://github.com/settings/tokens) "
        "with no scopes selected (public repo read access only needs 'no scope')."
    )

    st.divider()
    # The app has no way to know its own public URL on its own — Streamlit
    # doesn't expose that. Set it once via secrets at deploy time (see
    # README) rather than typing it in every session. Falls back to a
    # manual field only if it hasn't been configured that way.
    try:
        deployed_app_url = st.secrets.get("APP_URL", "")
    except Exception:
        deployed_app_url = ""

    if not deployed_app_url:
        st.subheader("Optional: your deployed app URL")
        st.write(
            "Set this once via Streamlit secrets (see README) so it's permanent. "
            "Or enter it here for just this session — it links the badge back "
            "to a live re-check instead of just GitHub."
        )
        deployed_app_url = st.text_input(
            "Deployed app URL", placeholder="https://your-app.streamlit.app"
        )

col1, col2 = st.columns(2)
owner = col1.text_input("Repo owner", value=st.query_params.get("owner", ""), placeholder="e.g. torvalds")
repo_name = col2.text_input("Repo name", value=st.query_params.get("repo", ""), placeholder="e.g. linux")

check_clicked = st.button("⚔️ Check Repo Health", type="primary", use_container_width=True)

auto_check = (
    "result" not in st.session_state
    and st.query_params.get("owner")
    and st.query_params.get("repo")
)

if check_clicked or auto_check:
    if not owner.strip() or not repo_name.strip():
        st.error("Enter both a repo owner and a repo name.")
    else:
        with st.spinner("Scouting the repo..."):
            try:
                stats = fetch_repo_stats(owner.strip(), repo_name.strip(), token=github_token or None)
                health = compute_health(stats)
                quests = generate_quests(stats)
                achievements = generate_achievements(stats)
                st.session_state["result"] = (stats, health, quests, achievements)
            except GitHubClientError as exc:
                st.error(str(exc))

if "result" in st.session_state:
    stats, health, quests, achievements = st.session_state["result"]
    level_color = LEVEL_COLORS[health.level]

    st.divider()
    st.markdown(f"### {stats.owner}/{stats.name}")
    st.markdown(
        f'<div class="rq-level" style="color:{level_color}">LEVEL: {health.level.upper()}</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="rq-hpbar-bg">
            <div class="rq-hpbar-fill" style="width:{health.score}%; background:{level_color};"></div>
        </div>
        <div class="rq-hp-label">HP {health.score} / 100</div>
        """,
        unsafe_allow_html=True,
    )

    progress = level_progress(health.score)
    if progress.next_level:
        xp_fraction = progress.points_into_level / progress.points_needed_for_level
        st.markdown(
            f"""
            <div class="rq-hpbar-bg" style="margin-top:6px;">
                <div class="rq-hpbar-fill" style="width:{xp_fraction * 100:.0f}%; background:#3498db; height:14px;"></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption(f"{progress.points_to_next} points to {progress.next_level}")
    else:
        st.caption("Max level reached — Legendary.")

    st.write("")
    stat_cols = st.columns(4)
    stat_cols[0].metric("⭐ Stars", stats.stars)
    stat_cols[1].metric("🍴 Forks", stats.forks)
    stat_cols[2].metric("🧑‍🤝‍🧑 Contributors", stats.contributor_count)
    stat_cols[3].metric("📅 Days since push", int(stats.days_since_last_push))

    equip_cols = st.columns(3)
    equip_cols[0].metric("📜 License", "Yes" if stats.has_license else "No")
    equip_cols[1].metric("⚙️ CI", "Yes" if stats.has_ci else "No")
    equip_cols[2].metric("📖 README", "Yes" if stats.has_readme else "No")

    with st.expander("Stat breakdown (how the HP score was calculated)"):
        st.write(f"- Recency: {health.recency_points} / 30")
        st.write(f"- Issue backlog: {health.issue_points} / 25")
        st.write(f"- PR backlog: {health.pr_points} / 25")
        st.write(f"- Contributor bus factor: {health.contributor_points} / 20")

    st.divider()
    st.subheader("📜 Quest Log")
    if not quests:
        st.success("No active quests — this repo is in great shape!")
    else:
        for quest in quests:
            icon, color = SEVERITY_STYLE[quest.severity]
            st.markdown(
                f"""
                <div class="rq-quest-card" style="border-left: 5px solid {color};">
                    <div class="rq-quest-title">{icon} {quest.title}</div>
                    <div>{quest.description}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    if achievements:
        st.divider()
        st.subheader("🏅 Achievements")
        earned_count = sum(1 for a in achievements if a.earned)
        st.caption(f"{earned_count} / {len(achievements)} unlocked")
        for achievement in achievements:
            if achievement.earned:
                st.markdown(
                    f"""
                    <div class="rq-quest-card" style="border-left: 5px solid #f1c40f;">
                        <div class="rq-quest-title">{achievement.title}</div>
                        <div>{achievement.description}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                locked_title = achievement.title.replace("🏆", "🔒")
                st.markdown(
                    f"""
                    <div class="rq-quest-card" style="border-left: 5px solid #444; opacity: 0.45;">
                        <div class="rq-quest-title">{locked_title}</div>
                        <div><em>{achievement.locked_hint}</em></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.divider()
    st.subheader("🎖️ Share this repo's status")
    badge_url = build_badge_url(health.level, health.score)
    badge_markdown = build_badge_markdown(
        stats.owner, stats.name, health.level, health.score, app_url=deployed_app_url
    )
    st.image(badge_url)
    st.code(badge_markdown, language="markdown")
    st.caption("Paste this into the repo's own README to show off its live status.")
