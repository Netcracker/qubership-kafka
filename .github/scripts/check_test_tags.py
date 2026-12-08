#!/usr/bin/env python3
"""Verify test tagging per integration-tests/CONVENTIONS.md (needs: pip install robotframework)."""
import os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import glob, os, re, sys
from robot.api import TestSuiteBuilder

files = sorted(f.replace(chr(92), '/') for f in glob.glob('integration-tests/robot/tests/kafka/**/*.robot', recursive=True))
cfg = open('openspec/config.yaml', encoding='utf-8').read()
domains = set(re.findall(r'^  - ([a-z-]+):', cfg, re.M))
errors = []
expected = 0
ids = []


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def spec_slugs(path):
    reqs = {}
    cur = None
    for line in open(path, encoding='utf-8'):
        if line.startswith('### Requirement:'):
            cur = slug(line.split(':', 1)[1])
            reqs[cur] = set()
        elif line.startswith('#### Scenario:') and cur:
            reqs[cur].add(slug(line.split(':', 1)[1]))
    return reqs


for f in files:
    s = TestSuiteBuilder().build(f)
    cap = s.metadata.get('Capability')
    if not cap:
        errors.append(f + ': no Capability')
    elif cap not in domains and not os.path.isfile('openspec/specs/%s/spec.md' % cap):
        errors.append(f + ': bad capability ' + cap)
    for t in s.tests:
        idt = [x for x in t.tags if x.startswith('id:')]
        if len(idt) != 1:
            errors.append('%s: %s has %d id tags' % (f, t.name, len(idt)))
            continue
        expected += 1
        if idt[0] != 'id:KAFKA-TC-%04d' % expected:
            errors.append('%s: %s id %s expected %04d' % (f, t.name, idt[0], expected))
        ids.append(idt[0])
        for tag in t.tags:
            if tag.startswith('spec:'):
                parts = tag[5:].split('/')
                dom, capn, req, sc = parts
                ok = os.path.isfile('openspec/specs/%s/%s/spec.md' % (dom, capn)) and \
                    sc in spec_slugs('openspec/specs/%s/%s/spec.md' % (dom, capn)).get(req, ())
                if not ok:
                    errors.append('%s: bad spec tag %s' % (f, tag))
if len(set(ids)) != len(ids):
    errors.append('duplicate ids')
print('tests', len(ids), 'domains', len(domains))
print('\n'.join(errors) or 'OK')
sys.exit(1 if errors else 0)
