"""Tests of tools/build_components.py: components.css in the repo is the built one, and what the suite's look forbids
goes red (a colour written out, a selector outside dis-*, a pair below WCAG AA, a mark or an icon that could run
something, a font file that is not the listed one).

    uv run --with pytest python -m pytest -q tools/test_build_components.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_components as bc

TOKENS = bc.Tokens.load()
SOURCES = bc.read_sources()
EXAMPLE = (bc.ROOT / "design" / "components.html").read_text(encoding="utf-8")
MARK = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">{}</svg>'
ICON = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round">{}</svg>'
)


def build(css: str) -> str:
    return bc.build({"part": css}, TOKENS)


def all_rules() -> list[bc.Rule]:
    return [r for name, text in SOURCES.items() for r in bc.parse(text, name)]


def test_c01_components_css_in_the_repo_is_built_and_the_marks_icons_and_fonts_pass() -> None:
    assert bc.main(["--check"]) == 0


def test_c02_check_fails_when_the_stylesheet_was_edited_by_hand(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "components.css"
    target.write_text(bc.build(SOURCES, TOKENS).replace("var(--ink)", "var(--muted)", 1), encoding="utf-8")
    monkeypatch.setattr(bc, "TARGET", target)
    assert bc.main(["--check"]) == 1


def test_c03_the_built_stylesheet_holds_no_colour_and_fetches_nothing() -> None:
    css = re.sub(r"/\*.*?\*/", "", bc.TARGET.read_text(encoding="utf-8"), flags=re.S)
    assert not bc.HEX.search(css)
    assert not bc.COLOUR_FUNCTION.search(css)
    assert "url(" not in css and "@import" not in css and "@font-face" not in css
    assert set(bc.VAR.findall(css)) <= TOKENS.names


@pytest.mark.parametrize("value", [
    "#5b4fd6", "#FFF", "rgb(17 17 20)", "rgba(17,17,20,.5)", "hsl(240 5% 96%)", "oklch(60% .2 280)", "white",
    "rebeccapurple", "color-mix(in srgb, #fff 60%, transparent)", "color-mix(in srgb, red, var(--ink))",
])  # fmt: skip
def test_c04_a_colour_written_out_is_refused(value: str) -> None:
    with pytest.raises(ValueError, match="writes a colour out"):
        build(f"/* @surface card */ .dis-x {{ background: {value}; }}")


def test_c05_a_colour_made_of_tokens_is_accepted() -> None:
    css = build(".dis-x { box-shadow: 0 1px 2px color-mix(in srgb, var(--ink) 6%, transparent); border: 1px solid transparent; fill: currentColor; flex: none; }")
    assert "color-mix(in srgb, var(--ink) 6%, transparent)" in css


@pytest.mark.parametrize(("css", "why"), [
    (".dis-x { color: var(--brand); }", "not a token"),
    (".dis-x { margin: var(--space-4, 16px); }", "one token and no fallback"),
    (".dis-x { --ink: var(--muted); }", "no custom property"),
    (".dis-x { font-size: 15px; }", "font-size is a --text-"),
    (".dis-x { font-family: Arial; }", "font-family is a --font-"),
    (".dis-x { font: 600 14px Inter; }", "font shorthand"),
    (".dis-x { border-radius: 10px; }", "border-radius is a --radius-"),
    (".dis-x { box-shadow: 0 0 4px; }", "box-shadow is a --shadow-"),
    (".dis-x { background: url(x.png); }", "url"),
])  # fmt: skip
def test_c06_a_value_outside_the_tokens_is_refused(css: str, why: str) -> None:
    with pytest.raises(ValueError, match=why):
        build(css)


@pytest.mark.parametrize("selector", ["button", "html, .dis-x", ".card", ".dis-x .muted", "a:hover", "*"])
def test_c07_a_selector_outside_dis_classes_is_refused(selector: str) -> None:
    with pytest.raises(ValueError, match="dis-"):
        build(f"{selector} {{ margin: 0; }}")


@pytest.mark.parametrize("css", [
    '@import "x.css"; .dis-x { margin: 0; }',
    "@font-face { font-family: X; }",
    "@supports (display: grid) { .dis-x { margin: 0; } }",
    ".dis-x { margin: 0;",
    ".dis-x { margin: 0; } }",
    ".dis-x { margin 0; }",
    "/* open .dis-x { margin: 0; }",
])  # fmt: skip
def test_c08_only_plain_rules_and_media_blocks_are_read(css: str) -> None:
    with pytest.raises(ValueError):
        build(css)


def test_c09_a_media_block_is_read_through_and_checked() -> None:
    assert "@media" in build("@media (max-width: 1023px) { .dis-x { margin: 0; } }")
    with pytest.raises(ValueError, match="dis-"):
        build("@media (max-width: 1023px) { .x { margin: 0; } }")


def test_c10_text_below_wcag_aa_on_its_own_background_is_refused() -> None:
    with pytest.raises(ValueError, match="below WCAG AA"):
        build(".dis-x { background: var(--card); color: var(--mark-grey); }")


def test_c11_a_state_background_is_checked_against_the_text_of_its_class() -> None:
    with pytest.raises(ValueError, match=r"--muted on --neutral-dot.*below WCAG AA"):
        build("/* @surface card */ .dis-x { color: var(--muted); } .dis-x:hover { background: var(--neutral-dot); }")
    # The modifier's own colour wins over the class's.
    build(".dis-x { background: var(--card); color: var(--ink); } .dis-x--on { background: var(--ink); color: var(--card); } .dis-x--on:hover { background: var(--ink-2); }")
    with pytest.raises(ValueError, match="--ink on --ink-2"):
        build(".dis-x { background: var(--card); color: var(--ink); } .dis-x--on:hover { background: var(--ink-2); }")


def test_c12_text_without_a_background_needs_a_surface_and_is_checked_on_each() -> None:
    with pytest.raises(ValueError, match="@surface"):
        build(".dis-x { color: var(--muted); }")
    with pytest.raises(ValueError, match="not a colour token"):
        build("/* @surface paper */ .dis-x { color: var(--muted); }")
    with pytest.raises(ValueError, match="--muted on --neutral-dot"):
        build("/* @surface card neutral-dot */ .dis-x { color: var(--muted); }")
    assert "dis-x" in build("/* @surface card */ .dis-x { /* @decorative */ color: var(--mark-grey); }")


def test_c13_the_pairs_of_the_real_stylesheet_are_the_ones_the_design_names() -> None:
    found = {p.key() for p in bc.pairs(all_rules(), TOKENS)}
    for pair in [
        ("ok", "ok-bg"), ("progress", "progress-bg"), ("waiting", "waiting-bg"), ("problem", "problem-bg"),
        ("neutral", "neutral-bg"), ("card", "ink"), ("card", "problem"), ("violet-ink", "violet-soft"),
        ("muted", "canvas"), ("muted", "card"), ("muted", "nav-active"), ("ink", "nav-active"), ("ink", "violet-soft"),
        ("ink", "avatar-1"), ("problem", "card"),
    ]:  # fmt: skip
        assert pair in found, pair
    for text, background in found:
        assert bc.contrast(TOKENS.colours[text], TOKENS.colours[background]) >= bc.AA, (text, background)
    # Only the breadcrumb separator is taken out as decoration.
    assert [r.selector for r in all_rules() if bc.DECORATIVE in r.declarations] == [".dis-crumbs__sep"]


def _classes(pattern: str, text: str) -> set[str]:
    return set(re.findall(pattern, text))


def test_c14_the_example_page_uses_every_class_and_only_classes_that_exist() -> None:
    css = re.sub(r"/\*.*?\*/", "", bc.TARGET.read_text(encoding="utf-8"), flags=re.S)
    defined = _classes(r"\.((?:dis|is)-[a-z0-9_-]+)", css)
    used = {c for attr in re.findall(r'class="([^"]*)"', EXAMPLE) for c in attr.split()}
    assert used - defined == set(), "the example uses classes components.css does not define"
    assert defined - used == set(), "components.css defines classes the example does not show"


def test_c15_the_example_page_follows_the_rules_of_the_look() -> None:
    assert "<script" not in EXAMPLE and " style=" not in EXAMPLE and "<style" not in EXAMPLE
    assert not re.search(r"\son[a-z]+=", EXAMPLE)
    # One black button on a screen.
    assert len(re.findall(r'class="[^"]*\bdis-btn--primary\b', EXAMPLE)) == 1
    # A state is always an icon and a word.
    pills = re.findall(r'<span class="dis-pill dis-pill--[a-z]+">(.*?)</span></span>', EXAMPLE)
    assert len(pills) >= 5
    for pill in pills:
        assert pill.startswith("<svg ") and re.search(r"<span>[A-Z][a-z ]+$", pill), pill
    # Every mark the page shows is in design/marks/.
    shown = set(re.findall(r'src="marks/([a-z-]+)\.svg"', EXAMPLE))
    assert shown and shown <= bc.MARK_NAMES


def test_c16_the_marks_are_the_expected_set_in_the_family_colours() -> None:
    assert bc.check_marks(TOKENS) == len(bc.MARK_NAMES) == 15


@pytest.mark.parametrize(("body", "why"), [
    ('<script>alert(1)</script>', "<script> is not allowed"),
    ('<a href="https://example.com"><path d="M0 0"/></a>', "<a> is not allowed"),
    ('<path d="M0 0" onclick="x()"/>', "attribute 'onclick'"),
    ('<path d="M0 0" style="fill:red"/>', "attribute 'style'"),
    ('<path d="M0 0" fill="#ff0000"/>', "not a colour of the mark family"),
    ('<path d="M0 0" stroke="url(#g)"/>', "not a colour of the mark family"),
    ('<image href="x.png"/>', "<image> is not allowed"),
    ('<path d="M0 0">text</path>', "no text"),
    ('<path d="M0 0"', "not well-formed"),
    ('<!-- x --><path d="M0 0"/>', "no doctype"),
])  # fmt: skip
def test_c17_a_mark_that_is_more_than_shapes_in_family_colours_is_refused(body: str, why: str) -> None:
    with pytest.raises(ValueError, match=re.escape(why)):
        bc.check_mark("x", MARK.format(body), TOKENS)


def test_c18_a_mark_needs_the_svg_root_with_a_view_box_and_its_extra_colour_is_its_own() -> None:
    bc.check_mark("x", MARK.format('<path d="M0 0" fill="none" stroke="#5B4FD6"/>'), TOKENS)
    with pytest.raises(ValueError, match="the root is"):
        bc.check_mark("x", '<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0"/></svg>', TOKENS)
    with pytest.raises(ValueError, match="the root is"):
        bc.check_mark("x", '<svg viewBox="0 0 64 64"><path d="M0 0"/></svg>', TOKENS)
    extra = MARK.format('<path d="M0 0" stroke="#7a3fe0"/>')
    bc.check_mark("di-knowledge", extra, TOKENS)
    with pytest.raises(ValueError, match="mark family"):
        bc.check_mark("di-release", extra, TOKENS)


def test_c19_a_missing_or_unexpected_file_in_marks_is_refused(tmp_path: Path) -> None:
    for name in bc.MARK_NAMES - {"suite"}:
        (tmp_path / f"{name}.svg").write_text(MARK.format('<path d="M0 0"/>'), encoding="utf-8")
    with pytest.raises(ValueError, match=r"missing \['suite'\]"):
        bc.check_marks(TOKENS, tmp_path)
    (tmp_path / "suite.svg").write_text(MARK.format('<path d="M0 0"/>'), encoding="utf-8")
    assert bc.check_marks(TOKENS, tmp_path) == 15
    (tmp_path / "logo.png").write_bytes(b"x")
    with pytest.raises(ValueError, match=r"unexpected \['logo.png'\]"):
        bc.check_marks(TOKENS, tmp_path)


def test_c20_the_parts_are_exactly_the_listed_ones(tmp_path: Path) -> None:
    (tmp_path / "base.css").write_text(".dis-x { margin: 0; }", encoding="utf-8")
    with pytest.raises(ValueError, match="expected"):
        bc.read_sources(tmp_path)


def test_c21_the_icons_are_the_expected_set() -> None:
    assert bc.check_icons() == len(bc.ICON_NAMES) == 9
    # The five states of dis-pill each have their icon.
    assert {"ok", "progress", "waiting", "problem", "neutral"} <= bc.ICON_NAMES


@pytest.mark.parametrize(("text", "why"), [
    (ICON.format('<script>alert(1)</script>'), "<script> is not allowed"),
    (ICON.format('<a href="https://example.com"><path d="M0 0"/></a>'), "<a> is not allowed"),
    (ICON.format('<g><path d="M0 0"/></g>'), "<g> is not allowed"),
    (ICON.format('<path d="M0 0" fill="#ff0000"/>'), "attribute 'fill'"),
    (ICON.format('<path d="M0 0" stroke="red"/>'), "attribute 'stroke'"),
    (ICON.format('<path d="M0 0" style="stroke:red"/>'), "attribute 'style'"),
    (ICON.format('<circle cx="1" cy="1" r="1" onclick="x()"/>'), "attribute 'onclick'"),
    (ICON.format('<path d="M0 0">text</path>'), "no text"),
    (ICON.format(""), "no shape"),
    (ICON.format('<!-- x --><path d="M0 0"/>'), "no doctype"),
    (ICON.format('<path d="M0 0"'), "not well-formed"),
    (ICON.format('<path d="M0 0"/>').replace('stroke="currentColor"', 'stroke="#111114"'), "the root is"),
    (ICON.format('<path d="M0 0"/>').replace('stroke-width="2"', 'stroke-width="1.5"'), "the root is"),
    (ICON.format('<path d="M0 0"/>').replace("<svg ", '<svg width="24" '), "the root is"),
    (ICON.format('<path d="M0 0"/>').replace(' xmlns="http://www.w3.org/2000/svg"', ""), "the root is"),
])  # fmt: skip
def test_c22_an_icon_that_is_more_than_plain_shapes_under_the_fixed_root_is_refused(text: str, why: str) -> None:
    with pytest.raises(ValueError, match=re.escape(why)):
        bc.check_icon("x", text)


def test_c23_a_missing_or_unexpected_file_in_icons_is_refused(tmp_path: Path) -> None:
    for name in bc.ICON_NAMES - {"ok"}:
        (tmp_path / f"{name}.svg").write_text(ICON.format('<path d="M0 0"/>'), encoding="utf-8")
    with pytest.raises(ValueError, match=r"missing \['ok'\]"):
        bc.check_icons(tmp_path)
    (tmp_path / "ok.svg").write_text(ICON.format('<rect x="1" y="1" width="2" height="2" rx="1"/>'), encoding="utf-8")
    assert bc.check_icons(tmp_path) == 9
    (tmp_path / "home.svg").write_text(ICON.format('<path d="M0 0"/>'), encoding="utf-8")
    with pytest.raises(ValueError, match=r"unexpected \['home'\]"):
        bc.check_icons(tmp_path)


def test_c24_the_example_page_shows_the_icons_as_the_files_have_them() -> None:
    shapes = {name: bc.icon_shapes((bc.ICONS / f"{name}.svg").read_text(encoding="utf-8")) for name in bc.ICON_NAMES}
    inline = re.findall(r"<svg ([^>]*)>(.*?)</svg>", EXAMPLE)
    assert inline
    root = " ".join(f'{k}="{v}"' for k, v in bc.ICON_ROOT.items())
    for attrs, _ in inline:
        # An inline icon is the files' root with a size, hidden from a screen reader (the word beside it speaks).
        assert re.fullmatch(rf'width="(\d+)" height="\1" {re.escape(root)} aria-hidden="true"', attrs), attrs
    bodies = [body for _, body in inline]
    for name, body in shapes.items():
        assert body in bodies, f"the example does not show icons/{name}.svg"
    # A pill of a state carries the icon of that state.
    pills = re.findall(r'<span class="dis-pill dis-pill--([a-z]+)"><svg [^>]*>(.*?)</svg>', EXAMPLE)
    assert {state for state, _ in pills} == {"ok", "progress", "waiting", "problem", "neutral"}
    for state, body in pills:
        assert body == shapes[state], state
    assert re.search(r'class="dis-ai__label"><svg [^>]*>' + re.escape(shapes["spark"]), EXAMPLE)
    assert re.search(r'class="[^"]*\bdis-menu-button"[^>]*><svg [^>]*>' + re.escape(shapes["menu"]), EXAMPLE)


def test_c25_the_fonts_are_the_listed_files_byte_for_byte(tmp_path: Path) -> None:
    assert bc.check_fonts() == 2
    for name in bc.FONT_FILES:
        (tmp_path / name).write_bytes((bc.FONTS / name).read_bytes())
    assert bc.check_fonts(tmp_path) == 2
    latin = tmp_path / "inter-latin.woff2"
    original = latin.read_bytes()
    latin.write_bytes(original + b"\0")
    with pytest.raises(ValueError, match="inter-latin.woff2: not the file FONT_FILES names"):
        bc.check_fonts(tmp_path)
    latin.write_bytes(b"<svg/>")
    with pytest.raises(ValueError, match="not a woff2 file"):
        bc.check_fonts(tmp_path)
    latin.write_bytes(original)
    (tmp_path / "OFL.txt").unlink()
    with pytest.raises(ValueError, match=r"missing \['OFL.txt'\]"):
        bc.check_fonts(tmp_path)
    (tmp_path / "OFL.txt").write_bytes((bc.FONTS / "OFL.txt").read_bytes())
    (tmp_path / "geist.woff2").write_bytes(b"wOF2")
    with pytest.raises(ValueError, match=r"unexpected \['geist.woff2'\]"):
        bc.check_fonts(tmp_path)


def test_c26_the_licence_is_inter_s_open_font_licence() -> None:
    licence = (bc.FONTS / "OFL.txt").read_text(encoding="utf-8")
    assert "The Inter Project Authors" in licence and "SIL Open Font License, Version 1.1" in licence


def test_c27_the_menu_button_shows_only_where_the_menu_folds() -> None:
    """The label carries dis-iconbtn and dis-menu-button: outside @media the rule that wins its display hides it."""
    css = re.sub(r"/\*.*?\*/", "", bc.TARGET.read_text(encoding="utf-8"), flags=re.S)
    media = re.compile(r"@media[^{]*\{((?:[^{}]*\{[^{}]*\})*)\s*\}")
    on = {"dis-iconbtn", "dis-menu-button"}

    def display(rules: list[bc.Rule]) -> str:
        found = [
            (r.selector.count("."), i, r.declarations["display"])
            for i, r in enumerate(rules)
            if "display" in r.declarations and re.fullmatch(r"(\.[a-z0-9_-]+)+", r.selector) and set(r.selector[1:].split(".")) <= on
        ]
        return max(found)[2]

    wide = bc.parse(media.sub("", css))
    assert display(wide) == "none"
    folded = [r for block in media.findall(css) for r in bc.parse(block)]
    assert display(wide + folded) == "flex"
