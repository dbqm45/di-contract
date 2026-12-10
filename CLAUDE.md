# CLAUDE.md

This repository is the shared contract of Delivery Intelligence Suite (see `README.md`). It holds data, not code:
JSON schemas, examples and fixtures in `contract/`, and check scripts in `tools/` (`check_contract.py`, `check_suite.py` for `suite.yaml`).

- Edit schemas only here; never in a consumer's pinned copy.
- Any change to `contract/` other than `contract/README.md` needs a new version in `contract/contract.json`
  (SemVer; in 0.x a backward-incompatible change raises the second number), a line in the history at the top of
  `contract/README.md`, and updated examples (event examples carry the current `contract_version`).
- Run `uv run --with 'jsonschema>=4.23' python tools/check_contract.py` before committing; CI runs the same.
- `suite.yaml` (outside `contract/`, no contract version needed) says which product versions and contract pins form
  a suite release; check it with `uv run --with 'pyyaml>=6' python tools/check_suite.py` (`--live` compares with the
  product repositories) and keep it in step after a product release or a pin change.
- `design/` holds the suite's look (outside `contract/`, no contract version). `tokens.css` is generated from
  `tokens.json` by `uv run python tools/build_tokens.py`, and `components.css` (the shared `dis-*` classes) from
  `design/components/*.css` by `uv run python tools/build_components.py`, which also checks `design/marks/*.svg`,
  `design/icons/*.svg` and `design/fonts/` (by SHA-256, `FONT_FILES`); neither stylesheet is edited by hand, and CI
  runs both with `--check`. In `design/components/` use only tokens (no colour written out) and only `dis-*`
  selectors, and show every new class in `design/components.html`. An icon is plain shapes under the one fixed root
  (`ICON_ROOT`), listed in `ICON_NAMES` and shown in `design/components.html` exactly as its file has it.
- Never move or delete a `contract-v*` tag; `contract-release.yml` creates them on `main`.
- Commits and pull request titles: Conventional Commits in English, imperative, no trailing period, at most 72
  characters. Work on a branch and open a pull request to `main`.
- `contract/README.md` and `contract/decision-record.md` are in Polish, like the rest of the suite's design documents.
