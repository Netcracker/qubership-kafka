#!/usr/bin/env python3
# ruff: noqa: UP031
"""Verify test tagging per integration-tests/CONVENTIONS.md (needs: pip install robotframework).

Checks that every suite's Metadata Capability and every test's spec: tag refer to an existing spec,
requirement and scenario in openspec/specs/ or in a delta spec of an active change.

Usage: python3 .github/scripts/check_test_tags.py
"""
import glob
import os
import re
import sys

from robot.api import TestSuiteBuilder

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

files = sorted(
    f.replace(chr(92), '/')
    for f in glob.glob('integration-tests/robot/tests/**/*.robot', recursive=True)
    if '/tests/shared/' not in f.replace(chr(92), '/')
)
cfg = open('openspec/config.yaml', encoding='utf-8').read()
domains = set(re.findall(r'^  - ([a-z-]+):', cfg, re.M))
errors = []


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def spec_slugs(path):
    """Return {requirement-slug: {scenario-slug}} of a spec; in a delta spec, skip REMOVED sections."""
    reqs = {}
    cur = None
    skip = False
    for line in open(path, encoding='utf-8'):
        if line.startswith('## '):
            skip = line.strip().upper().startswith('## REMOVED')
            cur = None
        elif skip:
            continue
        elif line.startswith('### Requirement:'):
            cur = slug(line.split(':', 1)[1])
            reqs.setdefault(cur, set())
        elif line.startswith('#### Scenario:') and cur:
            reqs[cur].add(slug(line.split(':', 1)[1]))
    return reqs


def load_specs():
    """Map '<domain>/<capability>' to its requirements and scenarios.

    Main specs come first. Delta specs of active (not archived) changes are merged in, so a test
    written while a change is applied can link to the scenarios it adds before the change is archived.
    """
    specs = {}
    sources = glob.glob('openspec/specs/*/*/spec.md') + \
        [p for p in glob.glob('openspec/changes/*/specs/*/*/spec.md')
         if '/archive/' not in p.replace(chr(92), '/')]
    for path in sources:
        parts = path.replace(chr(92), '/').split('/')
        cap = parts[-3] + '/' + parts[-2]
        for req, scs in spec_slugs(path).items():
            specs.setdefault(cap, {}).setdefault(req, set()).update(scs)
    return specs


SPECS = load_specs()


def check_spec_tag(tag):
    """Return an error message for a spec: tag that does not name an existing scenario, else None."""
    parts = tag[5:].split('/')
    if len(parts) != 4 or not all(re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', p) for p in parts):
        return 'must be spec:<domain>/<capability>/<requirement-slug>/<scenario-slug> in kebab-case'
    dom, capn, req, sc = parts
    cap = dom + '/' + capn
    if dom not in domains:
        return 'unknown domain %s (not in openspec/config.yaml)' % dom
    if cap not in SPECS:
        return 'no spec %s (openspec/specs/%s/spec.md)' % (cap, cap)
    if req not in SPECS[cap]:
        return 'no requirement %s in %s' % (req, cap)
    if sc not in SPECS[cap][req]:
        return 'no scenario %s in %s/%s' % (sc, cap, req)
    return None


DOMAIN_TAGS = {'domain:' + d for d in domains}
TAG = re.compile(r'[a-z0-9]+(_[a-z0-9]+)*')
KEY_TAG = {
    'domain': (re.compile(r'domain:[a-z0-9]+(-[a-z0-9]+)*'), 'domain:<domain>'),
    'id': (re.compile(r'id:KAFKA-TC-\d{4}'), 'id:KAFKA-TC-NNNN'),
    'jira': (re.compile(r'jira:[A-Z][A-Z0-9]*-\d+'), 'jira:<PROJECT>-<number>'),
    # read by the robotframework-retryfailed listener, not a classification tag
    'test': (re.compile(r'test:retry\(\d+\)'), 'test:retry(N)'),
}
ids = {}  # id tag -> ['<file>: <test>', ...]


def check_test(f, t, cap):
    def err(msg):
        errors.append('%s: %s: %s' % (f, t.name, msg))

    tags = list(t.tags)
    idt = [x for x in tags if x.startswith('id:')]
    if len(idt) != 1:
        err('has %d id tags, needs exactly 1' % len(idt))
    for x in idt:
        ids.setdefault(x, []).append('%s: %s' % (f, t.name))

    dom_tags = [x for x in tags if x in DOMAIN_TAGS]
    if cap:
        want = 'domain:' + cap.split('/')[0]
        if want not in tags:
            err('lacks domain tag %s' % want)
    if len(dom_tags) > 1:
        err('has %d domain tags (%s), needs exactly 1' % (len(dom_tags), ', '.join(sorted(dom_tags))))

    for tag in tags:
        key = tag.split(':', 1)[0] if ':' in tag else None
        if key is None:
            if not TAG.fullmatch(tag):
                err('tag %s is not lowercase snake_case' % tag)
        elif key == 'spec':
            msg = check_spec_tag(tag)
            if msg:
                err('bad spec tag %s: %s' % (tag, msg))
        elif key in KEY_TAG:
            pattern, form = KEY_TAG[key]
            if not pattern.fullmatch(tag):
                err('tag %s does not match %s' % (tag, form))
        else:
            err('tag %s: key:value form is allowed only for id:, domain:, spec:, jira: and test:retry(N)' % tag)

    kinds = [k for k in ('manual', 'pipeline') if k in tags]
    if len(kinds) == 2:
        err('has both manual and pipeline tags')
    if kinds:
        doc = t.doc or ''
        if 'deprecated' in tags:
            # A deprecated case is kept for history: it needs the DEPRECATED note, not runnable steps.
            if 'DEPRECATED' not in doc:
                err('deprecated test documentation lacks a DEPRECATED note')
        else:
            missing = [w for w in ('Steps:', 'Expected:') if w not in doc]
            if missing:
                err('%s test documentation lacks %s' % (kinds[0], ' and '.join(missing)))
        body = list(t.body)
        if not body or getattr(body[0], 'name', None) != 'Skip':
            err('%s test must have Skip as its body' % kinds[0])


for f in files:
    s = TestSuiteBuilder().build(f)
    cap = s.metadata.get('Capability')
    if not cap:
        errors.append(f + ': no Capability')
    elif cap not in domains and cap not in SPECS:
        errors.append(f + ': Capability %s is neither a domain from openspec/config.yaml nor an existing spec' % cap)
    for t in s.tests:
        check_test(f, t, cap)
for idt, where in sorted(ids.items()):
    if len(where) > 1:
        errors.append('duplicate %s in: %s' % (idt, '; '.join(where)))
print('tests', sum(len(w) for w in ids.values()), 'domains', len(domains))
print('\n'.join(errors) or 'OK')
sys.exit(1 if errors else 0)
