#!/usr/bin/env python3
# ruff: noqa: UP031
"""Check OpenSpec naming conventions.

Errors (exit code 1):
  - capability path is not <domain>/<capability> in kebab-case, or the domain
    is not in the "Domains:" list of openspec/config.yaml
  - capability name ends with a version (-v2) or contains a banned word
  - change ID is not kebab-case or does not start with an allowed verb
  - duplicate requirement name in a spec, or duplicate scenario name in a requirement
    (compared by slug, the form test tags use)
  - requirement name contains SHALL or MUST

Warnings (printed, exit code 0):
  - capability name starts with a component ID from AGENTS.md
  - capability name longer than 3 words, change ID longer than 5 words,
    scenario name longer than 12 words

Usage: python3 .github/scripts/check_openspec_naming.py [repo-root]
"""
import re
import sys
from pathlib import Path

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
VERBS = {"add", "update", "remove", "fix", "support", "guard", "migrate", "document",
         "deprecate", "rename", "refactor", "improve", "enable", "disable", "allow", "split", "merge"}
BANNED_IN_CAPABILITY = {"job", "controller", "operator", "helm", "configmap", "add", "new", "support"}

errors, warnings = [], []


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def read_list(text, heading, pattern):
    """Read `- <id>: ...` lines that follow `heading`, until the first blank line after the list."""
    items, started = [], False
    for line in text.splitlines():
        stripped = line.strip()
        if not started:
            started = stripped == heading
            continue
        if not stripped:
            if items:
                break
            continue
        match = re.match(pattern, stripped)
        if not match:
            if items:
                break
            continue  # text between the heading and the list
        items.append(match.group(1))
    return items


def check_capability(path, where):
    parts = path.split("/")
    if len(parts) != 2 or not all(KEBAB.match(p) for p in parts):
        errors.append(f"{where}: capability path '{path}' must be <domain>/<capability> in kebab-case")
        return
    domain, name = parts
    if domain not in DOMAINS:
        errors.append(f"{where}: domain '{domain}' is not in the Domains list of openspec/config.yaml")
    words = name.split("-")
    if re.search(r"-v\d+$", name):
        errors.append(f"{where}: capability '{name}' must not end with a version")
    banned = sorted(BANNED_IN_CAPABILITY.intersection(words))
    if banned:
        errors.append(f"{where}: capability '{name}' contains {', '.join(banned)}; "
                      "name the behaviour, not the implementation or the change")
    if len(words) > 3:
        warnings.append(f"{where}: capability '{name}' is longer than 3 words")
    for component in COMPONENTS:
        if name.startswith(component + "-"):
            warnings.append(f"{where}: capability '{name}' starts with component '{component}'; "
                            "fine only if no other component has this behaviour")


def check_spec_file(spec, where):
    requirements = {}  # slug -> name
    current = None
    scenarios = {}
    for line in spec.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            requirements, current = {}, None  # each delta section (ADDED, MODIFIED, ...) is checked on its own
        req = re.match(r"^### Requirement:\s*(.+?)\s*$", line)
        if req:
            name = req.group(1)
            if re.search(r"\b(SHALL|MUST)\b", name):
                errors.append(f"{where}: requirement '{name}' must not contain SHALL or MUST in its name")
            key = slug(name)
            if key in requirements:
                errors.append(f"{where}: requirement '{name}' duplicates '{requirements[key]}' (same slug '{key}')")
            requirements[key] = name
            current, scenarios = name, {}
            continue
        scen = re.match(r"^#### Scenario:\s*(.+?)\s*$", line)
        if scen:
            name = scen.group(1)
            key = slug(name)
            if key in scenarios:
                errors.append(f"{where}: scenario '{name}' in requirement '{current}' "
                              f"duplicates '{scenarios[key]}' (same slug '{key}')")
            scenarios[key] = name
            if len(name.split()) > 12:
                warnings.append(f"{where}: scenario '{name}' is longer than 12 words")


root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
config_text = (root / "openspec" / "config.yaml").read_text(encoding="utf-8")
DOMAINS = read_list(config_text, "Domains:", r"^- ([a-z][a-z0-9-]*): ")
agents = root / "AGENTS.md"
COMPONENTS = []
if agents.exists():
    COMPONENTS = read_list(agents.read_text(encoding="utf-8"), "## Components", r"^- `([a-z][a-z0-9-]*)`: ")
if not DOMAINS:
    sys.exit("openspec/config.yaml: no Domains list found in context")

specs_dir = root / "openspec" / "specs"
for spec in sorted(specs_dir.rglob("spec.md")):
    rel = spec.parent.relative_to(specs_dir).as_posix()
    check_capability(rel, f"specs/{rel}")
    check_spec_file(spec, f"specs/{rel}")

changes_dir = root / "openspec" / "changes"
for change in sorted(p for p in changes_dir.iterdir() if p.is_dir() and p.name != "archive"):
    words = change.name.split("-")
    if not KEBAB.match(change.name):
        errors.append(f"changes/{change.name}: change ID must be kebab-case")
    elif words[0] not in VERBS:
        errors.append(f"changes/{change.name}: change ID must start with a verb ({', '.join(sorted(VERBS))})")
    if len(words) > 5:
        warnings.append(f"changes/{change.name}: change ID is longer than 5 words")
    delta_dir = change / "specs"
    if delta_dir.is_dir():
        for spec in sorted(delta_dir.rglob("spec.md")):
            rel = spec.parent.relative_to(delta_dir).as_posix()
            check_capability(rel, f"changes/{change.name}/specs/{rel}")
            check_spec_file(spec, f"changes/{change.name}/specs/{rel}")

for message in warnings:
    print(f"warning: {message}")
for message in errors:
    print(f"error: {message}")
print(f"{len(errors)} error(s), {len(warnings)} warning(s); domains: {len(DOMAINS)}, components: {len(COMPONENTS)}")
sys.exit(1 if errors else 0)