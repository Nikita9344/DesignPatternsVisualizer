"""Guards on how source material is credited and what is shipped.

refactoring.guru's content usage policy permits citing text with a hyperlink to
the specific page, and allows up to 10 of their illustrations with the same
credit. This project cites no prose verbatim and ships none of their
illustrations at all; these tests keep it that way.
"""

from __future__ import annotations

import re
from pathlib import Path

from app.schemas import Pattern

APP_DIR = Path(__file__).resolve().parent.parent / "app"
ASSET_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")


def source_files() -> list[Path]:
    return [
        path
        for path in APP_DIR.rglob("*")
        if path.is_file() and path.suffix in {".py", ".html", ".css", ".js"}
    ]


def test_no_third_party_illustrations_are_embedded() -> None:
    """Every reference to the site must be a page link, never an asset pull."""
    pattern = re.compile(r"https?://[^\s\"'()]*refactoring\.guru[^\s\"'()]*")
    offenders = []
    for path in source_files():
        for match in pattern.finditer(path.read_text()):
            url = match.group(0)
            if url.lower().endswith(ASSET_SUFFIXES):
                offenders.append(f"{path.relative_to(APP_DIR)}: {url}")
    assert not offenders, "embedded third-party artwork:\n" + "\n".join(offenders)


def test_no_image_assets_are_bundled() -> None:
    """The flowchart is drawn in CSS, so the app needs no image files at all."""
    bundled = [
        path.relative_to(APP_DIR)
        for path in (APP_DIR / "static").rglob("*")
        if path.is_file() and path.suffix in ASSET_SUFFIXES
    ]
    assert not bundled, f"unexpected image assets: {bundled}"


def test_page_renders_an_attribution_link() -> None:
    template = (APP_DIR / "templates" / "index.html").read_text()
    assert 'id="reference-link"' in template
    assert 'id="further-reading"' in template

    app_js = (APP_DIR / "static" / "js" / "app.js").read_text()
    assert "referenceLink.href = pattern.reference_url" in app_js


def test_every_pattern_credits_both_a_link_and_the_literature(
    patterns: list[Pattern],
) -> None:
    for pattern in patterns:
        assert pattern.reference_url.startswith("https://"), pattern.id
        assert pattern.further_reading, pattern.id


def test_example_links_stay_under_the_cited_source(patterns: list[Pattern]) -> None:
    for pattern in patterns:
        if pattern.example_url:
            assert pattern.example_url.startswith("https://"), pattern.id
            assert pattern.example_url.startswith(pattern.reference_url), pattern.id


def test_a_mismatched_example_link_is_rejected() -> None:
    import pytest
    from pydantic import ValidationError

    from tests.test_schemas import make_pattern

    with pytest.raises(ValidationError, match="must sit under"):
        make_pattern(
            reference_url="https://example.invalid/a",
            example_url="https://elsewhere.invalid/b",
        )
