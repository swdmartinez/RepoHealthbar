"""Generate a shareable status badge, in the style of shields.io badges."""

from __future__ import annotations

from urllib.parse import quote

BADGE_COLORS = {
    "Fledgling": "c0392b",
    "Adventurer": "e67e22",
    "Hero": "27ae60",
    "Legendary": "8e44ad",
}


def build_badge_url(level: str, score: int) -> str:
    """Build a shields.io static badge URL for the given level/score."""
    message = quote(f"{level} {score}/100")
    color = BADGE_COLORS.get(level, "808080")
    return f"https://img.shields.io/static/v1?label=repohealthbar&message={message}&color={color}"


def build_badge_markdown(owner: str, name: str, level: str, score: int, app_url: str = "") -> str:
    """Build a markdown snippet embedding the badge, ready to paste into a README.

    If `app_url` (the deployed repohealthbar app's URL) is given, the badge links
    back to a live re-check of this repo. Otherwise it links to the repo
    itself.
    """
    badge_url = build_badge_url(level, score)
    link_target = (
        f"{app_url.rstrip('/')}/?owner={owner}&repo={name}"
        if app_url
        else f"https://github.com/{owner}/{name}"
    )
    return f"[![repohealthbar]({badge_url})]({link_target})"
