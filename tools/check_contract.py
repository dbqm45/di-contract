"""Checks the contract in contract/: run in CI on every pull request and before a release tag.

    uv run --with 'jsonschema>=4.23' python tools/check_contract.py

What it checks (ported from pdi tests/test_contract.py, where the contract lived until 0.14.0):
  1. every *.schema.json is a valid JSON Schema 2020-12;
  2. contract.json has a SemVer version, the shared key pattern and the default prefixes;
  3. every schema except the event schema has an example, and every event type has an example;
  4. every example passes its schema; the story-shape fixtures pass theirs;
  5. every event example, the decision example and the Decision Record example in decision-record.md carry the
     current contract_version, and every schema title ends with it ("… 0.16.0)");
  6. the origin field (0.16.0) has the same shape in the decision and in decision.recorded, with the apps of the
     event source enum; every suite app other than pdi is a value of the decision's source.kind (0.17.0);
  7. applies_to (0.22.0) is the same in the decision and in decision.recorded, and the reference path matcher
     below gives the expected result for every case in fixtures/applies-to/cases.json;
  8. a decision's status is only recorded or superseded (0.23.0: reverted removed — undoing a decision is a new
     decision that supersedes it, decision-record.md §7);
  9. the problem and the triage recommendation have the same rejection reasons and the same no_code object, required
     with rejection_reason no_code (0.24.0, DV7);
 10. the service catalog (0.33.0, AN4): service names are unique, depends_on names only services of the same
     catalog and never the service itself, and a service name has the shape of applies_to.components;
 11. the applications list (0.38.0, W5): each app once, and the schema refuses an e-mail, a link with a query,
     credentials or plain http outside localhost;
 12. the AI inventory (0.39.0, AN15): system ids are unique, services named in runs_in are in the service catalog
     (for the example, the example catalog), and the schema refuses a system in pilot or production without a risk
     class or with a prohibited one, an agent without agent_id and an e-mail;
 13. the agent audit record (0.39.0, AN15): the example carries the current contract_version, and the schema refuses
     an agent without an owner and any content field (a prompt, a command, a file's content);
 14. the model connection (0.40.0, AN14, DS5): at most one check per model, a check's model is the default or the fast
     one, and the schema refuses a key or any other secret, an address with credentials, a query, plain http outside
     localhost or /v1 at the end, a protocol outside openai and anthropic, a failed check or listing without a reason
     and an e-mail; the samples of $defs.listing, $defs.check_request and $defs.status pass;
 15. the incident (0.41.0, AN2, DO7): the record and the payloads of incident.opened and incident.resolved share their
     fields and definitions, incident.resolved carries every field of incident.opened, the external sender monitor
     (not a suite app, so outside origin.app and source.kind) sends only incident events, and the schemas refuse a
     resolved incident without resolved_at, an open one with it, an e-mail, a monitor without its tool, a deployment
     without a version or ref, a link with credentials or plain http and an unknown severity;
 16. the protected decision types (0.42.0): autonomy.protected_types in contract.json is the list autonomy.schema.json
     holds at level 3, and each protected type is in autonomy.decision_types with protected: true and level 3.
 17. the organization of an event (0.44.0): optional, an envelope with an organization alias passes and one without it
     still does, an alias of the shape the identity service gives (like the incident's organization), and the
     envelope refuses an empty one, capitals, an e-mail or a domain in its place.
 18. the story's findings from issue comments (0.46.0, AN12): the reference comment filter below, driven by
     fixtures/comment-noise/rules.json, gives the expected result for every case in cases.json (the same rules tf's
     intake and DI Definition apply), and the story schema refuses a finding nobody accepted, an author's e-mail, an
     unknown kind, a comment number 0 or without #, and a criterion from a comment without its number.
 19. a known flaky failure in tests.completed (0.47.0, DV8): failures[].flaky is optional and only a boolean; the
     example carries a flaky failure and one without the field, an event without any flaky field still passes, and
     the schema refuses a string or a number in its place and any other new field on a failure.
 20. the gate policy (0.48.0, DV2 part 2): the reference verdict below (gate_policy_verdict) gives the expected result
     for every case in fixtures/gate-policy/cases.json and keeps every must_stay_human example of the example policy
     with a person; the policy's gates are contract.json gate_policy.gates, its risk shape is gate.requested's, rule ids
     are unique, and the schema refuses another gate, the level high, an active rule without its activating decision, a
     rule without must_stay_human or a veto window; gate.decided.policy appears only with outcome approved, and a
     decision with authority policy (decision and decision.recorded) is an automation at level 2 with its rule, the
     policy version and the end of the veto window.
Exit code: 0 — consistent, 1 — a problem (each one listed). Prints nothing from the files beyond names and paths.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

CONTRACT = Path(__file__).resolve().parents[1] / "contract"
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
KEY_PATTERN = "^[A-Z][A-Z0-9]+-[0-9]+$"
# Senders of events that are not suite apps (0.41.0): no origin.app, no decision source.kind.
EXTERNAL_SOURCES = {"monitor"}
PREFIXES = {"problem": "PRB", "change": "CHG", "task": "TSK", "decision": "DEC"}
FIXTURES = {
    "fixtures/story-shape/stories.json": "fixtures/story-shape/stories.schema.json",
    "fixtures/story-shape/expected.json": "fixtures/story-shape/expected.schema.json",
    "fixtures/comment-noise/rules.json": "fixtures/comment-noise/rules.schema.json",
    "fixtures/comment-noise/cases.json": "fixtures/comment-noise/cases.schema.json",
}


def load(rel: str | Path) -> Any:
    return json.loads((CONTRACT / rel).read_text(encoding="utf-8"))


def schema_for(example: Path) -> str:
    """The schema file of an example: event-*.json → event, release-plan*.json → release-plan, else by name."""
    if example.stem.startswith("event-"):
        return "event.schema.json"
    if example.stem.startswith("release-plan"):
        return "release-plan.schema.json"
    return f"{example.stem}.schema.json"


def problems_in(rel_schema: str, data: Any, where: str) -> list[str]:
    validator = Draft202012Validator(load(rel_schema), format_checker=Draft202012Validator.FORMAT_CHECKER)
    found = sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))
    return [f"{where}: {'.'.join(map(str, e.absolute_path)) or '(root)'}: {e.validator}" for e in found]


def check() -> list[str]:
    problems: list[str] = []
    schemas = sorted(p.name for p in CONTRACT.glob("*.schema.json"))
    for name in schemas:
        try:
            Draft202012Validator.check_schema(load(name))
        except Exception as e:  # noqa: BLE001 — any reason makes the schema unusable
            problems.append(f"{name}: not a valid JSON Schema 2020-12 ({type(e).__name__})")

    settings = load("contract.json")
    version = settings.get("version", "")
    if not SEMVER.match(str(version)):
        problems.append(f"contract.json: version is not X.Y.Z ({version!r})")
    if settings.get("key_pattern") != KEY_PATTERN:
        problems.append("contract.json: key_pattern is not the shared key pattern")
    if settings.get("prefixes") != PREFIXES:
        problems.append("contract.json: prefixes differ from the defaults PRB, CHG, TSK, DEC")

    examples = sorted((CONTRACT / "examples").glob("*.json"))
    covered = {schema_for(p) for p in examples if not p.stem.startswith("event-")}
    for name in sorted(set(schemas) - {"event.schema.json"} - covered):
        problems.append(f"{name}: no example in examples/")
    event_types = load("event.schema.json")["properties"]["type"]["enum"]
    stems = {p.stem for p in examples}
    for t in event_types:
        if f"event-{t}" not in stems:
            problems.append(f"event type {t}: no example examples/event-{t}.json")

    for p in examples:
        rel_schema = schema_for(p)
        if not (CONTRACT / rel_schema).exists():
            problems.append(f"examples/{p.name}: no schema {rel_schema}")
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        problems += problems_in(rel_schema, data, f"examples/{p.name}")
        if p.stem.startswith("event-") and data.get("contract_version") != version:
            problems.append(f"examples/{p.name}: contract_version is not {version}")
    if load("examples/decision.json").get("contract_version") != version:
        problems.append(f"examples/decision.json: contract_version is not {version}")
    for name in schemas:
        if not str(load(name).get("title", "")).endswith(f" {version})"):
            problems.append(f"{name}: the title does not end with the current version ({version})")
    spec = (CONTRACT / "decision-record.md").read_text(encoding="utf-8")
    found = re.findall(r"^contract_version: (\S+)$", spec, flags=re.M)
    if found != [version]:
        problems.append(f"decision-record.md: the example's contract_version is {found or 'missing'}, not {version}")
    problems += origin_problems()
    problems += reversibility_problems()
    problems += applies_to_problems()
    problems += no_code_problems()
    problems += catalog_problems()
    problems += operating_model_check()
    problems += channels_settings_check()
    problems += applications_check()
    problems += inventory_check()
    problems += audit_check(version)
    problems += permissions_check(version)
    problems += model_connection_check()
    problems += event_organization_check()
    problems += incident_check()
    problems += protected_types_check()
    problems += comment_noise_check()
    problems += story_findings_check()
    problems += flaky_check()
    problems += gate_policy_check(version)
    problems += gate_decided_policy_check()
    problems += policy_authority_check()
    status = load("decision.schema.json")["properties"]["status"].get("enum")
    if status != ["recorded", "superseded"]:
        problems.append(f"decision.schema.json: status is {status}, expected recorded and superseded (0.23.0)")
    for rel, rel_schema in FIXTURES.items():
        problems += problems_in(rel_schema, load(rel), rel)
    return problems


def origin_problems() -> list[str]:
    """Pole pochodzenia (`origin`, od 0.16.0): ten sam kształt w decyzji i w `decision.recorded`, aplikacje jak w `source`."""
    decision = load("decision.schema.json")["properties"].get("origin")
    event = load("event.schema.json")
    recorded = event["$defs"]["decision_recorded"]["properties"].get("origin")
    if decision is None or recorded is None:
        return ["origin: missing in decision.schema.json or in decision.recorded"]
    problems = []
    if decision != recorded:
        problems.append("origin: decision.schema.json and decision.recorded differ")
    apps = [a for a in event["properties"]["source"]["enum"] if a not in EXTERNAL_SOURCES]
    if decision.get("properties", {}).get("app", {}).get("enum") != apps:
        problems.append("origin.app: the apps differ from the event source enum")
    kinds = load("decision.schema.json")["properties"]["source"]["properties"]["kind"]["enum"]
    missing = [a for a in apps if a != "pdi" and a not in kinds]
    if missing:
        problems.append(f"decision source.kind: no value for suite apps {', '.join(missing)} (0.17.0)")
    return problems


def reversibility_problems() -> list[str]:
    """Odwracalność i decyzja tymczasowa (0.19.0, N2): to samo w decyzji, w `decision.recorded` i w pytaniach
    (`gate.requested`, `decision.proposed`); decyzja tymczasowa nigdy nie jest `one_way`."""
    decision = load("decision.schema.json")
    defs = load("event.schema.json")["$defs"]
    problems = []
    rev = decision["properties"].get("reversibility")
    if rev is None or "provisional" not in decision["properties"]:
        return ["reversibility: missing in decision.schema.json (0.19.0)"]
    if defs["decision_recorded"]["properties"].get("reversibility") != rev:
        problems.append("reversibility: decision.schema.json and decision.recorded differ")
    if defs["decision_recorded"]["properties"].get("provisional") != decision["properties"]["provisional"]:
        problems.append("provisional: decision.schema.json and decision.recorded differ")
    for name in ("gate_requested", "decision_proposed"):
        fields = defs[name]["properties"]
        if fields.get("reversibility") != rev or not {"closes_at", "default_option", "asked"} <= set(fields):
            problems.append(f"{name}: reversibility, closes_at, default_option or asked missing or different (0.19.0)")
    sample = load("examples/decision.json")
    bad = {**sample, "provisional": True, "reversibility": "one_way"}
    if not problems_in("decision.schema.json", bad, "provisional one_way"):
        problems.append("decision.schema.json: accepts a provisional one_way decision")
    good = {**sample, "provisional": True, "reversibility": "local"}
    problems += problems_in("decision.schema.json", good, "provisional local decision")
    return problems


def _segment(pattern: str) -> re.Pattern[str]:
    """One path segment of an `applies_to` pattern: `*` — any characters but `/`, `?` — one character."""
    return re.compile("".join("[^/]*" if c == "*" else "[^/]" if c == "?" else re.escape(c) for c in pattern) + r"\Z")


def applies_to_match(pattern: str, path: str) -> bool:
    """Reference matcher of `applies_to.paths` (decision-record.md §4a): anchored at the repository root, `**` as a
    whole segment is zero or more segments, and a pattern matching a directory covers every file under it."""
    pat = pattern.split("/")
    parts = path.replace("\\", "/").removeprefix("./").split("/")

    def go(i: int, j: int) -> bool:
        if i == len(pat):
            return True  # the rest of the path lies under the matched directory
        if pat[i] == "**":
            return any(go(i + 1, k) for k in range(j, len(parts) + 1))
        return j < len(parts) and bool(_segment(pat[i]).match(parts[j])) and go(i + 1, j + 1)

    return go(0, 0)


def applies_to_problems() -> list[str]:
    """`applies_to` (0.22.0): the same in the decision and in `decision.recorded`; the fixture cases match as stated;
    the patterns of the cases are valid in the schema and the invalid ones are rejected."""
    decision = load("decision.schema.json")["properties"].get("applies_to")
    recorded = load("event.schema.json")["$defs"]["decision_recorded"]["properties"].get("applies_to")
    if decision is None:
        return ["applies_to: missing in decision.schema.json (0.22.0)"]
    problems = []
    if recorded != decision:
        problems.append("applies_to: decision.schema.json and decision.recorded differ")
    if not (CONTRACT / "fixtures/applies-to/cases.json").exists():
        return [*problems, "fixtures/applies-to/cases.json: missing (0.22.0)"]
    fixture = load("fixtures/applies-to/cases.json")
    sample = load("examples/decision.json")
    for case in fixture["cases"]:
        got = applies_to_match(case["pattern"], case["path"])
        if got != case["match"]:
            problems.append(f"applies-to case {case['pattern']!r} ~ {case['path']!r}: {got}, expected {case['match']}")
    for pattern in sorted({c["pattern"] for c in fixture["cases"]}):
        problems += problems_in("decision.schema.json", {**sample, "applies_to": {"paths": [pattern]}}, pattern)
    for pattern in fixture["invalid_patterns"]:
        if not problems_in("decision.schema.json", {**sample, "applies_to": {"paths": [pattern]}}, pattern):
            problems.append(f"decision.schema.json: accepts the invalid applies_to pattern {pattern!r}")
    if not problems_in("decision.schema.json", {**sample, "applies_to": {}}, "empty applies_to"):
        problems.append("decision.schema.json: accepts an empty applies_to")
    return problems


def no_code_problems() -> list[str]:
    """DV7 (0.24.0): `no_code` — a problem solved without development — the same in the problem and the triage
    recommendation, and required with `rejection_reason: no_code`."""
    problem, rec = load("problem.schema.json"), load("triage-recommendation.schema.json")
    reasons = [s["properties"]["rejection_reason"]["enum"] for s in (problem, rec)]
    out = []
    if "no_code" not in reasons[0] or reasons[0] != reasons[1]:
        out.append(f"rejection_reason: no_code missing or the reasons differ ({reasons[0]} / {reasons[1]}) (0.24.0)")
    shapes = [s["properties"].get("no_code") for s in (problem, rec)]
    if shapes[0] is None or shapes[0] != shapes[1]:
        return [*out, "no_code: missing or different in problem.schema.json and triage-recommendation.schema.json"]
    sample = load("examples/triage-recommendation.json")
    base = {**{k: v for k, v in sample.items() if k not in ("executor", "brief")}, "recommended_status": "rejected",
            "tf_state": "wontfix", "rejection_reason": "no_code"}
    if not problems_in("triage-recommendation.schema.json", base, "no_code without the object"):
        out.append("triage-recommendation.schema.json: accepts rejection_reason no_code without no_code")
    good = {**base, "no_code": {"kind": "configuration", "how": "Set the tariff for a charger group in Settings."}}
    out += problems_in("triage-recommendation.schema.json", good, "no_code recommendation")
    return out


def catalog_reference_problems(catalog: dict[str, Any], where: str) -> list[str]:
    """Reference check of a service catalog beyond its schema (0.33.0, AN4): names unique, each `depends_on` names a
    service of the same catalog and never the service itself. Apps reading a catalog run the same rules."""
    names = [s.get("name") for s in catalog.get("services", [])]
    out = [f"{where}: service {n!r} listed more than once" for n in sorted({n for n in names if names.count(n) > 1})]
    known = set(names)
    for service in catalog.get("services", []):
        for dep in service.get("depends_on", []):
            if dep == service.get("name"):
                out.append(f"{where}: service {dep!r} depends on itself")
            elif dep not in known:
                out.append(f"{where}: service {service.get('name')!r} depends on {dep!r}, which is not in the catalog")
    return out


def catalog_problems() -> list[str]:
    """Service catalog (0.33.0, AN4): the example passes the reference rules, a service name is a component name of
    `applies_to`, and the rules and the schema reject the broken variants (unknown or own dependency, duplicate name,
    an e-mail on a person)."""
    schema = load("service-catalog.schema.json")
    component = load("decision.schema.json")["properties"]["applies_to"]["properties"]["components"]["items"]
    out = []
    if schema["$defs"]["name"]["pattern"] != component["pattern"]:
        out.append("service-catalog.schema.json: the service name pattern differs from applies_to.components")
    sample = load("examples/service-catalog.json")
    out += catalog_reference_problems(sample, "examples/service-catalog.json")
    first = sample["services"][0]
    broken = {
        "unknown dependency": [{**first, "depends_on": ["no-such-service"]}],
        "own dependency": [{**first, "depends_on": [first["name"]]}],
        "duplicate name": [first, first],
    }
    for label, services in broken.items():
        if not catalog_reference_problems({**sample, "services": services}, label):
            out.append(f"catalog_reference_problems: accepts a catalog with {label}")
    with_email = {**sample, "services": [{**first, "owner": {**first["owner"], "email": "anna@example.com"}}]}
    if not problems_in("service-catalog.schema.json", with_email, "owner with e-mail"):
        out.append("service-catalog.schema.json: accepts an e-mail on a person (DI3)")
    return out


def operating_model_problems(model: dict[str, Any], where: str) -> list[str]:
    """Operating model (0.36.0, N1, AC3) beyond its schema: in each rule the deputy (own or the default one) is not
    the decider of that rule (own or the default one). DI Decision and the suite console run the same rule."""
    out = []
    rules = [("(default)", model), *((f"types.{t}", own) for t, own in (model.get("types") or {}).items())]
    for label, own in rules:
        decider = own.get("decider") or model.get("decider") or {}
        deputy = own["deputy"] if "deputy" in own else model.get("deputy")
        if deputy and deputy.get("id") == decider.get("id"):
            out.append(f"{where}: {label}: the deputy is the decider")
    return out


def operating_model_check() -> list[str]:
    """The example passes the rule; the rule and the schema reject the broken variants (deputy = decider, an e-mail on
    a person); a sample answer and update of the suite console pass `$defs.state` and `$defs.update`."""
    sample = load("examples/operating-model.json")
    out = operating_model_problems(sample, "examples/operating-model.json")
    same = {**sample, "types": {"gate.b1": {"deputy": sample["decider"]}}}
    if not operating_model_problems(same, "deputy = decider"):
        out.append("operating_model_problems: accepts a deputy who is the decider")
    with_email = {**sample, "decider": {**sample["decider"], "email": "ola@example.com"}}
    if not problems_in("operating-model.schema.json", with_email, "decider with e-mail"):
        out.append("operating-model.schema.json: accepts an e-mail on a person (DI3)")
    schema = load("operating-model.schema.json")
    state = {"organization": "ck-global", "model": sample, "editable": True, "types": ["gate.b3"],
             "history": [{"at": sample["updated_at"], "by": sample["decider"]["name"], "what": "default rule"}]}
    update = {"model": sample, "base": sample["updated_at"], "by": sample["decider"], "what": "default rule"}
    for name, data in (("state", state), ("update", update)):
        sub = {**schema, "$ref": f"#/$defs/{name}"}
        errors = list(Draft202012Validator(sub).iter_errors(data))
        if errors:
            out.append(f"operating-model.schema.json: $defs.{name} rejects the sample: {errors[0].message}")
    return out


def channels_settings_check() -> list[str]:
    """The schema rejects the broken variants (an e-mail on the approver, hour 24, a private channel id); a sample
    answer and update of the suite console pass `$defs.state` and `$defs.update` (0.37.0, AC4), and the Slack install
    request and answer pass `$defs.install_request` and `$defs.install`, but not an install URL off Slack (0.43.0)."""
    sample = load("examples/channels-settings.json")
    out: list[str] = []
    broken = {
        "approver with e-mail": {**sample, "approver": {**sample["approver"], "email": "ola@example.com"}},
        "hour 24": {**sample, "quiet_hours": {**sample["quiet_hours"], "until": 24}},
        "private channel": {**sample, "watch": ["G0123ABCD"]},
    }
    for where, data in broken.items():
        if not problems_in("channels-settings.schema.json", data, where):
            out.append(f"channels-settings.schema.json: accepts {where}")
    schema = load("channels-settings.schema.json")
    settings = {k: v for k, v in sample.items() if k != "updated_at"}
    state = {"organization": "ck-global", "settings": {**sample, "approver": None}, "managed": ["approver"],
             "editable": True, "slack": {"state": "connected", "team": "CK Global", "missing_scopes": []},
             "history": [{"at": sample["updated_at"], "by": sample["approver"]["name"], "what": "quiet hours"}]}
    update = {"settings": settings, "base": sample["updated_at"], "by": sample["approver"], "what": "quiet hours"}
    console_slack = {"state": "connected", "team": "Globex", "missing_scopes": [], "source": "console",
                     "connected_at": sample["updated_at"], "connected_by": sample["approver"]}
    request = {"by": sample["approver"]}
    install = {"organization": "globex", "expires_at": sample["updated_at"],
               "install_url": "https://slack.com/oauth/v2/authorize?client_id=1.2&scope=commands&state=x"}
    samples = (("state", state), ("state", {**state, "slack": console_slack}), ("update", update),
               ("install_request", request), ("install", install))
    for name, data in samples:
        sub = {**schema, "$ref": f"#/$defs/{name}"}
        errors = list(Draft202012Validator(sub).iter_errors(data))
        if errors:
            out.append(f"channels-settings.schema.json: $defs.{name} rejects the sample: {errors[0].message}")
    for where, name, data in (("an install URL elsewhere than Slack", "install",
                                {**install, "install_url": "https://evil.example.com/oauth/v2/authorize?x"}),
                               ("a source other than env or console", "state",
                                {**state, "slack": {**console_slack, "source": "file"}}),
                               ("an e-mail on who connects", "install_request",
                                {"by": {**sample["approver"], "email": "ola@example.com"}})):
        if not list(Draft202012Validator({**schema, "$ref": f"#/$defs/{name}"}).iter_errors(data)):
            out.append(f"channels-settings.schema.json: $defs.{name} accepts {where}")
    return out


def applications_problems(answer: dict[str, Any], where: str) -> list[str]:
    """An application appears once in the list (the switcher draws one tile per app)."""
    seen: set[str] = set()
    out: list[str] = []
    for app in answer.get("applications", []):
        if app["app"] in seen:
            out.append(f"{where}: {app['app']} is listed twice")
        seen.add(app["app"])
    return out


def applications_check() -> list[str]:
    """The sample lists each app once, and the schema rejects the broken variants: an e-mail, a link with a query,
    with credentials or on plain http outside localhost (0.38.0, the app switcher, W5); http on localhost passes."""
    sample = load("examples/applications.json")
    out = applications_problems(sample, "examples/applications.json")
    twice = {**sample, "applications": [*sample["applications"], sample["applications"][0]]}
    if not applications_problems(twice, "twice"):
        out.append("check_contract.py: an app listed twice is not caught")
    first = sample["applications"][0]
    broken = {
        "an e-mail": {**first, "email": "ola@example.com"},
        "a link with a query": {**first, "url": "https://identity.example.com/admin?next=x"},
        "a link with credentials": {**first, "url": "https://ola:secret@identity.example.com/admin"},
        "plain http": {**first, "url": "http://identity.example.com/admin"},
        "a script link": {**first, "url": "javascript:alert(1)"},
    }
    for where, app in broken.items():
        if not problems_in("applications.schema.json", {**sample, "applications": [app]}, where):
            out.append(f"applications.schema.json: accepts {where}")
    local = {**sample, "applications": [{**first, "url": "http://localhost:8080/admin"}]}
    out += problems_in("applications.schema.json", local, "http on localhost")
    return out


def inventory_problems(inventory: dict[str, Any], services: set[str] | None, where: str) -> list[str]:
    """System ids are unique; with the organization's service names given, runs_in.services names only those."""
    seen: set[str] = set()
    out: list[str] = []
    for system in inventory.get("systems", []):
        if system["id"] in seen:
            out.append(f"{where}: {system['id']} is listed twice")
        seen.add(system["id"])
        for name in system.get("runs_in", {}).get("services", []):
            if services is not None and name not in services:
                out.append(f"{where}: {system['id']} runs in {name}, which is not in the service catalog")
    return out


def inventory_check() -> list[str]:
    """The sample is consistent with the sample catalog, and the schema refuses the broken variants (0.39.0, AN15)."""
    sample = load("examples/ai-inventory.json")
    services = {s["name"] for s in load("examples/service-catalog.json")["services"]}
    out = inventory_problems(sample, services, "examples/ai-inventory.json")
    first = sample["systems"][0]
    if not inventory_problems({**sample, "systems": [first, first]}, services, "twice"):
        out.append("check_contract.py: a system listed twice is not caught")
    unknown = {**first, "runs_in": {"services": ["no-such-service"]}}
    if not inventory_problems({**sample, "systems": [unknown]}, services, "unknown"):
        out.append("check_contract.py: a service outside the catalog is not caught")
    broken = {
        "a system in production without a risk class": {**first, "risk": {"class": "unclassified"}},
        "a prohibited system in a pilot": {**first, "status": "pilot", "risk": {"class": "prohibited"}},
        "an agent without agent_id": {**first, "kind": "agent"},
        "an owner's e-mail": {**first, "owner": {"name": "Anna", "email": "anna@example.com"}},
    }
    for where, system in broken.items():
        if not problems_in("ai-inventory.schema.json", {**sample, "systems": [system]}, where):
            out.append(f"ai-inventory.schema.json: accepts {where}")
    planned = {**first, "status": "planned", "risk": {"class": "unclassified"}}
    out += problems_in("ai-inventory.schema.json", {**sample, "systems": [planned]}, "an unclassified planned system")
    return out


def audit_check(version: str) -> list[str]:
    """The sample carries the current version; the record has no place for content (0.39.0, AN15)."""
    sample = load("examples/agent-audit-event.json")
    out = [] if sample.get("contract_version") == version else [f"examples/agent-audit-event.json: contract_version is not {version}"]
    agent = {k: v for k, v in sample["agent"].items() if k != "owner"}
    broken = {
        "an agent without an owner": {**sample, "agent": agent},
        "a prompt": {**sample, "prompt": "..."},
        "a command": {**sample, "action": {**sample["action"], "command": "rm -rf build"}},
        "a file's content": {**sample, "action": {**sample["action"], "target": {**sample["action"]["target"], "content": "..."}}},
    }
    for where, record in broken.items():
        if not problems_in("agent-audit-event.schema.json", record, where):
            out.append(f"agent-audit-event.schema.json: accepts {where}")
    return out


def permissions_problems(matrix: dict[str, Any], where: str) -> list[str]:
    """Agent names are unique without case, so one agent has one row and `*` appears at most once."""
    seen: set[str] = set()
    out: list[str] = []
    for row in matrix.get("agents", []):
        name = str(row["agent"]).lower()
        if name in seen:
            out.append(f"{where}: agent {row['agent']} has more than one row")
        seen.add(name)
    return out


def permissions_check(version: str) -> list[str]:
    """The sample carries the current version and the audit vocabulary; the schema refuses the broken variants (0.45.0, AN16)."""
    sample = load("examples/agent-permissions.json")
    out = permissions_problems(sample, "examples/agent-permissions.json")
    if sample.get("contract_version") != version:
        out.append(f"examples/agent-permissions.json: contract_version is not {version}")
    schema = load("agent-permissions.schema.json")
    audit = load("agent-audit-event.schema.json")
    levels = schema["$defs"]["level"]["enum"]
    if levels != ["none", *audit["properties"]["action"]["properties"]["kind"]["enum"]]:
        out.append("agent-permissions.schema.json: the levels are not none plus the audit's action.kind, in order")
    star, named = sample["agents"][0], sample["agents"][1]
    if not permissions_problems({**sample, "agents": [named, {**named, "agent": named["agent"].upper()}]}, "twice"):
        out.append("check_contract.py: an agent with two rows is not caught")
    if not permissions_problems({**sample, "agents": [star, star]}, "two stars"):
        out.append("check_contract.py: two `*` rows are not caught")
    broken = {
        "an unknown level": {**sample, "agents": [{**named, "systems": {"repo": "admin"}}]},
        "a system name with capitals": {**sample, "agents": [{**named, "systems": {"GitHub": "read"}}]},
        "an owner on the `*` row": {**sample, "agents": [{**star, "owner": named["owner"]}]},
        "an owner's e-mail": {**sample, "agents": [{**named, "owner": {"name": "Marek", "email": "marek@example.com"}}]},
        "a row without systems": {**sample, "agents": [{"agent": named["agent"]}]},
        "an agent name with a space": {**sample, "agents": [{**named, "agent": "kuba backend"}]},
        "no updated_by": {k: v for k, v in sample.items() if k != "updated_by"},
        "an unknown field": {**sample, "default": "read"},
    }
    for where, matrix in broken.items():
        if not problems_in("agent-permissions.schema.json", matrix, where):
            out.append(f"agent-permissions.schema.json: accepts {where}")
    out += problems_in("agent-permissions.schema.json", {**sample, "agents": []}, "an empty matrix")
    plugin = {**named, "agent": "brand-voice:content-generation", "systems": {}}
    out += problems_in("agent-permissions.schema.json", {**sample, "agents": [plugin]}, "a plugin subagent without entries")
    return out


def model_connection_problems(connection: dict[str, Any], where: str) -> list[str]:
    """A check is about the default or the fast model, and there is at most one per model."""
    chosen = {connection.get("default_model"), connection.get("fast_model")} - {None}
    seen: set[str] = set()
    out: list[str] = []
    for check in connection.get("checks", []):
        if check["model"] in seen:
            out.append(f"{where}: {check['model']} is checked twice")
        if check["model"] not in chosen:
            out.append(f"{where}: a check of {check['model']}, which is neither the default nor the fast model")
        seen.add(check["model"])
    return out


def model_connection_check() -> list[str]:
    """The sample is consistent, and the schema refuses a secret and the broken variants (0.40.0, AN14, DS5)."""
    sample = load("examples/model-connection.json")
    out = model_connection_problems(sample, "examples/model-connection.json")
    first = sample["checks"][0]
    if not model_connection_problems({**sample, "checks": [first, first]}, "twice"):
        out.append("check_contract.py: a model checked twice is not caught")
    if not model_connection_problems({**sample, "checks": [{**first, "model": "other-model"}]}, "other"):
        out.append("check_contract.py: a check of a model that is not chosen is not caught")
    passed = {k: v for k, v in first.items() if k != "by"}
    broken = {
        "an API key": {**sample, "api_key": "sk-test"},
        "a key in the listing": {**sample, "listing": {**sample["listing"], "key": "sk-test"}},
        "a token header": {**sample, "headers": {"Authorization": "Bearer x"}},
        "an address with credentials": {**sample, "base_url": "https://ola:secret@llm.example.com"},
        "an address with a query": {**sample, "base_url": "https://llm.example.com?key=x"},
        "an address with /v1": {**sample, "base_url": "https://llm.example.com/v1"},
        "plain http": {**sample, "base_url": "http://llm.example.com"},
        "a chosen protocol": {**sample, "protocol": "gemini"},
        "a failed check without a reason": {**sample, "checks": [{**passed, "outcome": "failed"}]},
        "a passed check with a reason": {**sample, "checks": [{**passed, "reason": "timeout"}]},
        "a failed listing with models": {**sample, "listing": {**sample["listing"], "outcome": "failed", "reason": "timeout"}},
        "an answer's text": {**sample, "checks": [{**passed, "answer": "..."}]},
        "an e-mail": {**sample, "updated_by": {**sample["updated_by"], "email": "ola@example.com"}},
        "a model id with a space": {**sample, "default_model": "claude opus"},
    }
    for where, data in broken.items():
        if not problems_in("model-connection.schema.json", data, where):
            out.append(f"model-connection.schema.json: accepts {where}")
    fresh = {**sample, "auth": "suite_token", "protocol": None, "default_model": None, "fast_model": None}
    for key in ("listing", "checks"):
        fresh.pop(key)
    out += problems_in("model-connection.schema.json", fresh, "a connection before the first listing")
    out += problems_in("model-connection.schema.json", {**sample, "base_url": "http://localhost:4000/gateway"}, "http on localhost")
    schema = load("model-connection.schema.json")
    samples = {
        "listing": {"at": sample["updated_at"], "outcome": "failed", "reason": "unauthorized", "protocol": None, "models": []},
        "check_request": {"model": sample["default_model"], "by": sample["updated_by"]},
        "status": {"app": "di-channels", "source": "env", "ai": "off", "reason": "no_key", "key": "missing"},
    }
    for name, data in samples.items():
        sub = {**schema, "$ref": f"#/$defs/{name}"}
        errors = list(Draft202012Validator(sub).iter_errors(data))
        if errors:
            out.append(f"model-connection.schema.json: $defs.{name} rejects the sample: {errors[0].message}")
    return out


def _without_refs(props: dict[str, Any]) -> dict[str, Any]:
    """Field definitions with $ref paths cut to their last segment, so the record and the event compare equal."""
    return {k: ({"$ref": v["$ref"].rsplit("/", 1)[-1]} if "$ref" in v else v) for k, v in props.items()}


def incident_check() -> list[str]:
    """Record and events agree, monitor sends only incidents, and broken variants are refused (0.41.0, AN2, DO7)."""
    out: list[str] = []
    record = load("incident.schema.json")
    event = load("event.schema.json")
    opened = event["$defs"]["incident_opened"]["properties"]
    resolved = event["$defs"]["incident_resolved"]["properties"]
    shared = {k: v for k, v in opened.items() if k != "incident"}
    rec = _without_refs(record["properties"])
    for name, definition in _without_refs(shared).items():
        if rec.get(name) != definition:
            out.append(f"incident: {name} differs between incident.schema.json and incident.opened")
    if record["$defs"] != event["$defs"]["incident_parts"]:
        out.append("incident: $defs differ between incident.schema.json and event.schema.json incident_parts")
    missing = sorted(set(opened) - set(resolved))
    if missing:
        out.append(f"incident.resolved: lacks the fields of incident.opened: {', '.join(missing)}")
    for name in ("resolved_at", "response", "report"):
        if _without_refs(resolved).get(name) != rec.get(name):
            out.append(f"incident: {name} differs between incident.schema.json and incident.resolved")

    sample = load("examples/incident.json")
    opened_event = load("examples/event-incident.opened.json")
    payload = opened_event["payload"]
    broken = {
        "a resolved incident without resolved_at": {k: v for k, v in sample.items() if k != "resolved_at"},
        "an open incident with resolved_at": {**sample, "status": "open"},
        "an e-mail": {**sample, "detected_by": {"kind": "person", "name": "Ola", "email": "ola@example.com"}},
        "a monitor without its tool": {**sample, "detected_by": {"kind": "monitor"}},
        "a deployment without a version or ref": {**sample, "deployment": {"service": "document-processing"}},
        "a link with credentials": {**sample, "url": "https://ola:secret@alerts.example.com/a/1"},
        "plain http": {**sample, "url": "http://alerts.example.com/a/1"},
        "an unknown severity": {**sample, "severity": "critical"},
        "alert content": {**sample, "alert": "stack trace ..."},
    }
    for where, data in broken.items():
        if not problems_in("incident.schema.json", data, where):
            out.append(f"incident.schema.json: accepts {where}")
    events = {
        "a monitor sending another event type": {**opened_event, "type": "metric.breached",
            "payload": {"metric": "uptime", "value": 1, "threshold": 2}},
        "incident.resolved without resolved_at": {**opened_event, "type": "incident.resolved"},
        "incident.opened without source_id": {**opened_event, "payload": {k: v for k, v in payload.items() if k != "source_id"}},
    }
    for where, data in events.items():
        if not problems_in("event.schema.json", data, where):
            out.append(f"event.schema.json: accepts {where}")
    person = {**payload, "detected_by": {"kind": "person", "name": "Ola", "id": "f3a1"}}
    person.pop("deployment")
    out += problems_in("event.schema.json", {**opened_event, "source": "pdi", "payload": person}, "an incident opened by a person in pdi")
    return out


def event_organization_check() -> list[str]:
    """The envelope's optional organization (0.44.0): same alias shape as the incident's, not required, and refused
    when it is not an alias."""
    out: list[str] = []
    event = load("event.schema.json")
    field = event["properties"].get("organization")
    if field is None:
        return ["event.schema.json: no optional organization in the envelope (0.44.0)"]
    if "organization" in event.get("required", []):
        out.append("event.schema.json: organization is required, but older senders send none (0.44.0)")
    if field.get("pattern") != load("incident.schema.json")["properties"]["organization"]["pattern"]:
        out.append("event.schema.json: organization has another pattern than the incident's alias")
    sample = load("examples/event-problem.reported.json")
    out += problems_in("event.schema.json", {**sample, "organization": "globex"}, "an event of organization globex")
    for bad in ("", "Globex", "ops@globex.example", "globex.example", "-globex"):
        if not problems_in("event.schema.json", {**sample, "organization": bad}, bad):
            out.append(f"event.schema.json: accepts {bad!r} as an organization")
    return out


def protected_types_check() -> list[str]:
    """contract.json and autonomy.schema.json name the same protected types, each in the catalog (0.42.0)."""
    out: list[str] = []
    autonomy = load("contract.json")["autonomy"]
    protected = autonomy["protected_types"]
    held = _walk_allof(load("autonomy.schema.json"))
    if [sorted(enum) for enum in held] != [sorted(protected)]:
        out.append("autonomy.schema.json: the types held at level 3 are not contract.json autonomy.protected_types")
    catalog = {t["decision_type"]: t for t in autonomy["decision_types"]}
    for name in protected:
        entry = catalog.get(name)
        if entry is None or entry.get("protected") is not True or entry.get("default_level") != 3:
            out.append(f"contract.json: protected type {name} is not in decision_types with protected: true, level 3")
    return out


def filter_comments(raw: list[dict[str, Any]], rules: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """The reference noise filter (0.46.0, AN12): kept comments [{n, author, date, body}] and the dropped ones by reason.

    n is the comment's place at the source, counted before dropping. A bot is flagged by the tracker or named like one;
    quoted lines (`>`) go, and so does everything from the first signature line; an empty remainder is `empty`; one line
    of at most status_max_chars matching status_line is `status`; at most ack_max_words words (runs of letters, digits
    or _), all in ack_words, is `ack`; past max_comments kept comments the rest is `limit`.
    """
    flags = re.IGNORECASE if rules["case_insensitive"] else 0
    bot, status, signature = (re.compile(rules[k], flags) for k in ("bot_author", "status_line", "signature"))
    ack = set(rules["ack_words"])

    def clean(body: str) -> str:
        out = []
        for line in str(body or "").replace("\r\n", "\n").splitlines():
            if signature.match(line.strip()):
                break
            if not line.lstrip().startswith(rules["quote_prefix"]):
                out.append(line.rstrip())
        return "\n".join(out).strip()

    def reason(comment: dict[str, Any], kept: int) -> str | None:
        if comment.get("bot") or bot.search(str(comment.get("author") or "").strip()):
            return "bot"
        text = clean(comment.get("body") or "")
        if not text:
            return "empty"
        if len([ln for ln in text.splitlines() if ln.strip()]) == 1 and len(text) <= rules["status_max_chars"] and status.match(text):
            return "status"
        words = re.findall(r"\w+", text.lower())
        if len(words) <= rules["ack_max_words"] and all(w in ack for w in words):
            return "ack"
        return "limit" if kept >= rules["max_comments"] else None

    kept: list[dict[str, Any]] = []
    dropped: dict[str, int] = {}
    for n, comment in enumerate(raw, 1):
        why = reason(comment, len(kept))
        if why:
            dropped[why] = dropped.get(why, 0) + 1
            continue
        body, limit = clean(comment.get("body") or ""), rules["max_comment_chars"]
        if len(body) > limit:
            body = body[:limit].rstrip() + rules["cut_marker"].replace("{max}", str(limit))
        author = " ".join(str(comment.get("author") or "?").replace("·", "-").replace("#", "").split())
        kept.append({"n": n, "author": author[: rules["author_max_chars"]] or "?", "date": str(comment.get("date") or "")[:10], "body": body})
    return kept, dropped


def comment_noise_check() -> list[str]:
    """Every case of fixtures/comment-noise gives its expected kept comments and dropped counts (0.46.0, AN12)."""
    rules = load("fixtures/comment-noise/rules.json")
    out = []
    for case in load("fixtures/comment-noise/cases.json")["cases"]:
        kept, dropped = filter_comments(case["comments"], {**rules, **case.get("rules", {})})
        if kept != case["kept"] or dropped != case["dropped"]:
            out.append(f"comment-noise case {case['name']!r}: kept {[c['n'] for c in kept]} dropped {dropped}, "
                       f"expected {[c['n'] for c in case['kept']]} {case['dropped']}")
    return out


def story_findings_check() -> list[str]:
    """The story's findings and criterion source (0.46.0, AN12): the schema refuses the broken variants."""
    sample = load("examples/story.json")
    finding, scenario = sample["findings"][0], sample["scenarios"][0]
    out = []
    if len({(f["kind"], f["text"]) for f in sample["findings"]}) != len(sample["findings"]):
        out.append("examples/story.json: a finding appears twice")
    unaccepted = {k: v for k, v in finding.items() if k not in ("accepted_by", "accepted_at")}
    broken = {
        "a finding nobody accepted": {**sample, "findings": [unaccepted]},
        "an author's e-mail": {**sample, "findings": [{**finding, "source": {**finding["source"], "author": "anna@example.com"}}]},
        "an e-mail of the person who accepted": {**sample, "findings": [{**finding, "accepted_by": {"name": "Marek", "email": "m@example.com"}}]},
        "an unknown kind": {**sample, "findings": [{**finding, "kind": "idea"}]},
        "comment number 0": {**sample, "findings": [{**finding, "source": {**finding["source"], "ref": "#0"}}]},
        "a comment number without #": {**sample, "findings": [{**finding, "source": {**finding["source"], "ref": "2"}}]},
        "a finding without a quote": {**sample, "findings": [{**finding, "source": {k: v for k, v in finding["source"].items() if k != "quote"}}]},
        "a criterion from a comment without its number": {**sample, "scenarios": [{**scenario, "source": {"kind": "comment"}}]},
        "a number on a criterion from the description": {**sample, "scenarios": [{**scenario, "source": {"kind": "description", "ref": "#1"}}]},
    }
    for where, story in broken.items():
        if not problems_in("story.schema.json", story, where):
            out.append(f"story.schema.json: accepts {where}")
    plain = {k: v for k, v in sample.items() if k != "findings"}
    plain["scenarios"] = [{k: v for k, v in sc.items() if k != "source"} for sc in sample["scenarios"]]
    out += problems_in("story.schema.json", plain, "a story without findings or sources (as before 0.46.0)")
    return out


def flaky_check() -> list[str]:
    """failures[].flaky in tests.completed (0.47.0, DV8): optional, a boolean only; broken variants are refused."""
    sample = load("examples/event-tests.completed.json")
    failures = sample["payload"]["failures"]
    out = []
    if not any(f.get("flaky") is True for f in failures) or not any("flaky" not in f for f in failures):
        out.append("examples/event-tests.completed.json: needs a flaky failure and one without the field")
    flaky = next((f for f in failures if f.get("flaky") is True), failures[0])

    def with_failure(failure: dict[str, Any]) -> dict[str, Any]:
        return {**sample, "payload": {**sample["payload"], "failures": [failure]}}

    broken = {
        "flaky as a string": with_failure({**flaky, "flaky": "yes"}),
        "flaky as a number": with_failure({**flaky, "flaky": 1}),
        "flaky as null": with_failure({**flaky, "flaky": None}),
        "another new field on a failure": with_failure({**flaky, "flaky_since": "2026-12-01"}),
    }
    for where, event in broken.items():
        if not problems_in("event.schema.json", event, where):
            out.append(f"event.schema.json: accepts {where}")
    plain = with_failure({k: v for k, v in flaky.items() if k != "flaky"})
    out += problems_in("event.schema.json", plain, "a failure without flaky (as before 0.47.0)")
    return out


def gate_policy_verdict(rule: dict[str, Any], gate: str, risk: dict[str, Any] | None, repo: str | None) -> str:
    """The reference verdict of one gate policy rule (0.48.0, DV2 part 2): `pass` or `human`. Closed by default: no risk,
    no base, the level high, a high item or a category of the suite's fixed list or of the rule's own list keeps the gate
    with a person; so does a gate outside the suite's policy gates or the rule's, and a repository outside its list."""
    settings = load("contract.json")["gate_policy"]
    when = rule["when"]
    if gate not in settings["gates"] or gate not in rule["gates"]:
        return "human"
    if not isinstance(risk, dict) or not risk.get("base") or risk.get("level") not in when["levels"]:
        return "human"
    held = set(settings["human_categories"]) | set(when.get("exclude_categories", []))
    for item in risk.get("items", []):
        if item.get("level") == "high" or item.get("category") in held:
            return "human"
    repos = when.get("repos")
    if repos is not None and (not repo or repo.lower() not in {r.lower() for r in repos}):
        return "human"
    return "pass"


def _without_description(node: Any) -> Any:
    if isinstance(node, dict):
        return {k: _without_description(v) for k, v in node.items() if k != "description"}
    if isinstance(node, list):
        return [_without_description(v) for v in node]
    return node


def gate_policy_problems(policy: dict[str, Any], where: str) -> list[str]:
    """Rule ids are unique and no rule lets a must_stay_human example through."""
    out: list[str] = []
    seen: set[str] = set()
    for rule in policy.get("rules", []):
        if rule["id"] in seen:
            out.append(f"{where}: rule {rule['id']} appears more than once")
        seen.add(rule["id"])
        for n, example in enumerate(rule.get("must_stay_human", [])):
            if gate_policy_verdict(rule, example["gate"], example.get("risk"), example.get("repo")) != "human":
                out.append(f"{where}: rule {rule['id']} lets must_stay_human[{n}] through")
    return out


def gate_policy_check(version: str) -> list[str]:
    """The example policy, the shared verdict cases and the refused variants (0.48.0, DV2 part 2)."""
    sample = load("examples/gate-policy.json")
    out = gate_policy_problems(sample, "examples/gate-policy.json")
    if sample.get("contract_version") != version:
        out.append(f"examples/gate-policy.json: contract_version is not {version}")
    schema = load("gate-policy.schema.json")
    settings = load("contract.json")["gate_policy"]
    if schema["$defs"]["rule"]["properties"]["gates"]["items"]["enum"] != settings["gates"]:
        out.append("gate-policy.schema.json: the rule's gates are not contract.json gate_policy.gates")
    event_risk = load("event.schema.json")["$defs"]["gate_requested"]["properties"]["risk"]
    if _without_description(schema["$defs"]["risk"]) != _without_description(event_risk):
        out.append("gate-policy.schema.json: $defs.risk differs from gate.requested's risk")
    rules = {r["id"]: r for r in sample["rules"]}
    if {r["mode"] for r in sample["rules"]} != {"shadow", "active"}:
        out.append("examples/gate-policy.json: needs a shadow rule and an active one")
    path = CONTRACT / "fixtures/gate-policy/cases.json"
    if not path.exists():
        return [*out, "fixtures/gate-policy/cases.json: missing (0.48.0)"]
    example_shape = {"$defs": schema["$defs"], "$ref": "#/$defs/example"}
    for n, case in enumerate(load("fixtures/gate-policy/cases.json")["cases"]):
        where = f"gate-policy case {n} ({case['why']})"
        rule = rules.get(case["rule"])
        if rule is None:
            out.append(f"{where}: no rule {case['rule']} in examples/gate-policy.json")
            continue
        request = {k: case[k] for k in ("gate", "risk", "repo") if k in case}
        found = sorted(Draft202012Validator(example_shape).iter_errors({**request, "why": case["why"]}), key=str)
        out += [f"{where}: {e.validator}" for e in found]
        got = gate_policy_verdict(rule, case["gate"], case.get("risk"), case.get("repo"))
        if got != case["expected"]:
            out.append(f"{where}: {got}, expected {case['expected']}")
    shadow = next(r for r in sample["rules"] if r["mode"] == "shadow")
    leaky = {**shadow, "must_stay_human": [{"gate": shadow["gates"][0], "risk": {"level": "low", "items": [], "base": "main"}, "why": "x"}]}
    if not gate_policy_problems({**sample, "rules": [leaky]}, "leaky"):
        out.append("check_contract.py: a must_stay_human example that passes is not caught")
    if not gate_policy_problems({**sample, "rules": [shadow, shadow]}, "twice"):
        out.append("check_contract.py: a rule id used twice is not caught")

    def with_rule(**changes: Any) -> dict[str, Any]:
        rule = {k: v for k, v in {**shadow, **changes}.items() if v is not None}
        return {**sample, "rules": [rule]}

    broken = {
        "the gate B3": with_rule(gates=["B3"]),
        "the gate B5": with_rule(gates=["B1", "B5"]),
        "the level high": with_rule(when={"levels": ["low", "high"]}),
        "an active rule without activated": with_rule(mode="active"),
        "an unknown mode": with_rule(mode="auto"),
        "no must_stay_human": with_rule(must_stay_human=[]),
        "no veto window": with_rule(veto_window=None),
        "a veto window that is not a duration": with_rule(veto_window="4h"),
        "a rule id with capitals": with_rule(id="Low-Risk"),
        "a repository without its owner": with_rule(when={"levels": ["low"], "repos": ["shop"]}),
        "an unknown field on a rule": with_rule(level=1),
        "no deciding decision": {k: v for k, v in sample.items() if k != "decision"},
    }
    for where, policy in broken.items():
        if not problems_in("gate-policy.schema.json", policy, where):
            out.append(f"gate-policy.schema.json: accepts {where}")
    out += problems_in("gate-policy.schema.json", {**sample, "rules": []}, "a policy without rules")
    return out


def gate_decided_policy_check() -> list[str]:
    """gate.decided.policy (0.48.0): optional, only with outcome approved; the example carries it."""
    sample = load("examples/event-gate.decided.json")
    policy = sample["payload"].get("policy")
    if policy is None:
        return ["examples/event-gate.decided.json: needs policy (0.48.0)"]
    out: list[str] = []

    def with_payload(**changes: Any) -> dict[str, Any]:
        payload = {k: v for k, v in {**sample["payload"], **changes}.items() if v is not None}
        return {**sample, "payload": payload}

    plain = with_payload(policy=None)
    out += problems_in("event.schema.json", plain, "gate.decided without policy (as before 0.48.0)")
    out += problems_in("event.schema.json", with_payload(policy=None, outcome="rejected"), "a person's rejection")
    broken = {
        "policy with changes_requested": with_payload(outcome="changes_requested"),
        "policy with rejected": with_payload(outcome="rejected"),
        "policy without version": with_payload(policy={k: v for k, v in policy.items() if k != "version"}),
        "policy without veto_until": with_payload(policy={k: v for k, v in policy.items() if k != "veto_until"}),
        "a version that is not SHA-256": with_payload(policy={**policy, "version": "v3"}),
        "an unknown field in policy": with_payload(policy={**policy, "decided_by": "bot"}),
    }
    for where, event in broken.items():
        if not problems_in("event.schema.json", event, where):
            out.append(f"event.schema.json: accepts {where}")
    return out


def policy_authority_check() -> list[str]:
    """authority policy (0.48.0) in the decision and in decision.recorded: automation level 2 with rule, version, veto."""
    out: list[str] = []
    automation = {"level": 2, "rule": "low-risk-intent", "veto_until": "2026-10-23T14:00:00Z",
                  "policy_version": "3a7bd3e2360a3d29eea436fcfb7e44c735d117c42d1c1835420b6b9942dd4f1b"}
    decision = {k: v for k, v in load("examples/decision.json").items() if k not in ("authority", "draft_edited")}
    recorded = load("examples/event-decision.recorded.json")
    payload = {k: v for k, v in recorded["payload"].items() if k not in ("authority", "draft_edited")}
    shapes = {
        "decision.schema.json": lambda extra: {**decision, **extra},
        "event.schema.json": lambda extra: {**recorded, "payload": {**payload, **extra}},
    }
    for rel, build in shapes.items():
        out += problems_in(rel, build({"authority": "policy", "automation": automation}), f"{rel}: a policy decision")
        broken = {
            "authority policy without automation": {"authority": "policy"},
            "authority policy at level 1": {"authority": "policy", "automation": {**automation, "level": 1}},
            "authority policy without policy_version": {
                "authority": "policy", "automation": {k: v for k, v in automation.items() if k != "policy_version"}},
            "authority policy without its rule": {
                "authority": "policy", "automation": {k: v for k, v in automation.items() if k != "rule"}},
        }
        for where, extra in broken.items():
            if not problems_in(rel, build(extra), where):
                out.append(f"{rel}: accepts {where}")
    return out


def _walk_allof(node: Any) -> list[list[str]]:
    """Every decision_type enum that an if/then rule anywhere in the schema holds at level 3."""
    found: list[list[str]] = []
    if isinstance(node, dict):
        for rule in node.get("allOf", []) if isinstance(node.get("allOf"), list) else []:
            enum = rule.get("if", {}).get("properties", {}).get("decision_type", {}).get("enum")
            if enum and rule.get("then", {}).get("properties", {}).get("level", {}).get("const") == 3:
                found.append(enum)
        for value in node.values():
            found += _walk_allof(value)
    elif isinstance(node, list):
        for value in node:
            found += _walk_allof(value)
    return found


def main() -> int:
    problems = check()
    if problems:
        print(f"✗ contract {load('contract.json').get('version')}: {len(problems)} problem(s)")
        for line in problems:
            print(f"  - {line}")
        return 1
    print(f"✓ contract {load('contract.json')['version']}: schemas, examples and fixtures are consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
