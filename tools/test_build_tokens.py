"""Tests of tools/build_tokens.py: the stylesheet in the repo is the generated one, and odd input goes red.

    uv run --with pytest python -m pytest -q tools/test_build_tokens.py
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_tokens

BASE: dict[str, Any] = json.loads(build_tokens.SOURCE.read_text(encoding="utf-8"))


def color(t: dict[str, Any], name: str) -> dict[str, Any]:
    return next(c for c in t["color"]["tokens"] if c["name"] == name)


def test_t01_tokens_css_in_the_repo_is_generated_from_tokens_json() -> None:
    assert build_tokens.main(["--check"]) == 0


def test_t02_names_the_components_use_are_there() -> None:
    css = build_tokens.build(BASE)
    for var in ("--canvas: #ececef;", "--violet: #5b4fd6;", "--focus: var(--violet);", "--neutral: var(--ink-2);",
                "--font-sans:", "--font-mono:", "--space-4: 16px;", "--radius-md: 12px;", "--shadow-card:",
                "--control-h: 42px;", "--sidebar-w: 248px;", "--text-body-size: 14px;", "--text-page-title-tracking:"):
        assert var in css, var


def test_t03_a_reference_to_an_unknown_colour_is_refused() -> None:
    t = copy.deepcopy(BASE)
    color(t, "focus")["value"]["light"] = "{nope}"
    with pytest.raises(ValueError, match="unknown colour"):
        build_tokens.build(t)


@pytest.mark.parametrize("bad", ["#fff; } body { display: none", "red /* x */", "<script>"])
def test_t04_a_value_that_would_break_the_stylesheet_is_refused(bad: str) -> None:
    t = copy.deepcopy(BASE)
    color(t, "canvas")["value"]["light"] = bad
    with pytest.raises(ValueError, match="break the stylesheet"):
        build_tokens.build(t)


def test_t05_a_token_name_must_be_lowercase_kebab() -> None:
    t = copy.deepcopy(BASE)
    t["spacing"]["tokens"][0]["name"] = "Space One"
    with pytest.raises(ValueError, match="lowercase-kebab"):
        build_tokens.build(t)


def test_t06_check_fails_when_the_stylesheet_was_edited_by_hand(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "tokens.css"
    target.write_text(build_tokens.build(BASE).replace("#ececef", "#000000"), encoding="utf-8")
    monkeypatch.setattr(build_tokens, "TARGET", target)
    assert build_tokens.main(["--check"]) == 1


def _luminance(hex_color: str) -> float:
    rgb = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(a: str, b: str) -> float:
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _resolve(name: str) -> str:
    value = color(BASE, name)["value"]["light"]
    ref = build_tokens.REF.match(value)
    return _resolve(ref.group(1)) if ref else value


@pytest.mark.parametrize(("text", "background"), [
    ("muted", "canvas"), ("muted", "nav-active"), ("muted", "card"), ("ink-2", "frame"), ("violet-ink", "violet-soft"),
    ("ok", "ok-bg"), ("progress", "progress-bg"), ("waiting", "waiting-bg"), ("problem", "problem-bg"),
    ("neutral", "neutral-bg"), ("card", "ink"),
])
def test_t07_text_tokens_keep_wcag_aa_contrast_on_their_backgrounds(text: str, background: str) -> None:
    assert _contrast(_resolve(text), _resolve(background)) >= 4.5, (text, background)
