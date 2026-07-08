from urllib.parse import unquote

from repohealthbar.badge import build_badge_markdown, build_badge_url


def test_badge_url_contains_encoded_level_and_score():
    url = build_badge_url("Hero", 82)
    assert "img.shields.io/static/v1" in url
    assert unquote(url.split("message=")[1].split("&")[0]) == "Hero 82/100"


def test_badge_url_uses_correct_color_per_level():
    assert "27ae60" in build_badge_url("Hero", 82)
    assert "8e44ad" in build_badge_url("Legendary", 95)
    assert "c0392b" in build_badge_url("Fledgling", 20)
    assert "e67e22" in build_badge_url("Adventurer", 55)


def test_badge_markdown_links_to_github_repo_when_no_app_url():
    md = build_badge_markdown("torvalds", "linux", "Legendary", 98)
    assert "https://github.com/torvalds/linux" in md
    assert md.startswith("[![repohealthbar](")


def test_badge_markdown_links_to_app_url_with_query_params_when_given():
    md = build_badge_markdown(
        "torvalds", "linux", "Legendary", 98, app_url="https://myapp.streamlit.app"
    )
    assert "https://myapp.streamlit.app/?owner=torvalds&repo=linux" in md


def test_badge_markdown_strips_trailing_slash_from_app_url():
    md = build_badge_markdown(
        "torvalds", "linux", "Legendary", 98, app_url="https://myapp.streamlit.app/"
    )
    assert "streamlit.app/?owner=torvalds" in md
    assert "streamlit.app//?owner" not in md
