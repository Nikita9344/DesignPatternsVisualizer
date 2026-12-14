"""The light/dark themes: parity, wiring, and readable contrast.

These parse the real stylesheet, so a colour edited in either theme is checked
against the same rules the reader will actually see.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.schemas import StepRole

APP_DIR = Path(__file__).resolve().parent.parent / "app"
CSS = (APP_DIR / "static" / "css" / "styles.css").read_text()
TEMPLATE = (APP_DIR / "templates" / "index.html").read_text()

# Layout tokens that legitimately have no dark override.
THEME_INDEPENDENT = {"--radius", "--mono", "--page", "--nav-h"}

WCAG_AA_TEXT = 4.5


def block(selector: str) -> str:
    """Body of the first rule whose selector is exactly ``selector``."""
    start = CSS.index(selector + " {")
    return CSS[CSS.index("{", start) + 1 : CSS.index("\n}", start)]


def tokens(body: str) -> dict[str, str]:
    return dict(re.findall(r"(--[\w-]+):\s*([^;]+);", body))


LIGHT = tokens(block(":root"))
DARK = tokens(block(':root[data-theme="dark"]'))
THEMES = {"light": LIGHT, "dark": {**LIGHT, **DARK}}


def luminance(hex_colour: str) -> float:
    value = hex_colour.lstrip("#")
    channels = [int(value[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(foreground: str, background: str) -> float:
    lighter, darker = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def test_dark_theme_overrides_every_colour_token() -> None:
    colour_tokens = {name for name in LIGHT if name not in THEME_INDEPENDENT}
    missing = sorted(colour_tokens - set(DARK))
    assert not missing, f"tokens with no dark value: {missing}"


def test_dark_theme_defines_nothing_unknown() -> None:
    assert not (set(DARK) - set(LIGHT)), "dark block introduces tokens light lacks"


def test_every_role_has_fill_and_line_in_both_themes() -> None:
    for theme, values in THEMES.items():
        for role in StepRole:
            for part in ("fill", "line", "ink"):
                assert f"--role-{role.value}-{part}" in values, (theme, role, part)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_body_text_is_readable(theme: str) -> None:
    values = THEMES[theme]
    for text in ("--ink", "--ink-soft", "--link"):
        for surface in ("--bg", "--surface"):
            ratio = contrast(values[text], values[surface])
            assert ratio >= WCAG_AA_TEXT, f"{theme}: {text} on {surface} is {ratio:.2f}"


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_text_is_readable_on_every_role_colour(theme: str) -> None:
    values = THEMES[theme]
    for role in StepRole:
        fill = values[f"--role-{role.value}-fill"]
        for text in ("--ink", "--ink-soft"):
            ratio = contrast(values[text], fill)
            assert ratio >= WCAG_AA_TEXT, f"{theme}: {text} on {role.value} is {ratio:.2f}"


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_syntax_colours_are_readable_on_the_code_background(theme: str) -> None:
    values = THEMES[theme]
    for token in ("--tok-key", "--tok-str", "--tok-com", "--tok-typ", "--ink"):
        ratio = contrast(values[token], values["--surface-sunken"])
        assert ratio >= WCAG_AA_TEXT, f"{theme}: {token} on code background is {ratio:.2f}"


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_code_is_readable_on_the_highlight_tint(theme: str) -> None:
    """Highlighted lines sit on a role colour, not the plain code background."""
    values = THEMES[theme]
    for role in StepRole:
        fill = values[f"--role-{role.value}-fill"]
        for token in ("--tok-key", "--tok-str", "--tok-com", "--tok-typ", "--ink"):
            ratio = contrast(values[token], fill)
            assert ratio >= WCAG_AA_TEXT, f"{theme}: {token} on {role.value} is {ratio:.2f}"


def test_no_hardcoded_colours_outside_the_theme_blocks() -> None:
    outside = CSS
    for selector in (":root", ':root[data-theme="dark"]'):
        outside = outside.replace(block(selector), "")
    leaks = re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)", outside)
    assert not leaks, f"colours that would ignore the theme: {leaks}"


def test_theme_is_set_before_first_paint() -> None:
    script = TEMPLATE.index("data-theme")
    stylesheet = TEMPLATE.index("styles.css")
    assert script < stylesheet, "theme bootstrap must run before the stylesheet loads"


def test_switch_is_an_accessible_switch() -> None:
    assert 'id="theme-toggle"' in TEMPLATE
    assert 'role="switch"' in TEMPLATE
    assert "aria-checked=" in TEMPLATE


WCAG_NON_TEXT = 3.0


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_strokes_for_new_things_beat_context_strokes(theme: str) -> None:
    """What a step just added must always read stronger than what was already there.

    New edges, messages and rings use the role ink; older ones use --ink-context.
    Both must be visible as graphics (WCAG 1.4.11, 3:1), and every role ink must
    be clearly stronger than the context grey, in both themes.
    """
    values = THEMES[theme]
    surfaces = ("--surface", "--surface-sunken", "--lane-bg")
    context = min(contrast(values["--ink-context"], values[s]) for s in surfaces)
    assert context >= WCAG_NON_TEXT, f"{theme}: context strokes at {context:.2f}"
    for role in StepRole:
        ink = min(contrast(values[f"--role-{role.value}-ink"], values[s]) for s in surfaces)
        assert ink >= WCAG_AA_TEXT, f"{theme}: {role.value} ink at {ink:.2f}"
        assert ink > context + 1, f"{theme}: {role.value} ink barely beats context"
