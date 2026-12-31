#!/usr/bin/env python3
# ruff: noqa: UP031
"""Generate an HTML report of how integration tests cover the OpenSpec capabilities
(needs: pip install robotframework).

For every domain from openspec/config.yaml it lists the capabilities (openspec/specs/<domain>/<capability>/spec.md),
their requirements and scenarios, and the Robot tests whose `spec:` tags link to each scenario
(see integration-tests/CONVENTIONS.md). Capabilities and scenarios without tests are highlighted, and the
overall coverage is calculated at capability, requirement and scenario level.

Scenarios added by delta specs of active (not archived) changes are included, the same way
check_test_tags.py resolves them, and marked with the change that adds them.

Usage: python3 .github/scripts/spec_coverage_report.py [-o report.html]
"""
import argparse
import datetime
import glob
import html
import os
import re
import sys
from collections import OrderedDict

from robot.api import TestSuiteBuilder
from robot.output import LOGGER

LOGGER.unregister_console_logger()  # parser deprecation warnings are not relevant to the report

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
TESTS_DIR = 'integration-tests/robot/tests'


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def norm(p):
    return p.replace(os.sep, '/').replace(chr(92), '/')


# ---------------------------------------------------------------- specs

def load_domains():
    """Return OrderedDict domain -> description from the Domains list in openspec/config.yaml."""
    cfg = open('openspec/config.yaml', encoding='utf-8').read()
    return OrderedDict(re.findall(r'^  - ([a-z-]+):\s*(.*)$', cfg, re.M))


def parse_spec(path):
    """Return (purpose, OrderedDict req_slug -> {'name', 'scenarios': OrderedDict sc_slug -> name}).

    In a delta spec, REMOVED sections are skipped.
    """
    purpose, reqs = [], OrderedDict()
    cur, section = None, None
    for line in open(path, encoding='utf-8'):
        if line.startswith('## '):
            section = line[3:].strip().upper()
            cur = None
        elif section and section.startswith('REMOVED'):
            continue
        elif line.startswith('### Requirement:'):
            name = line.split(':', 1)[1].strip()
            cur = reqs.setdefault(slug(name), {'name': name, 'scenarios': OrderedDict()})
        elif line.startswith('#### Scenario:') and cur is not None:
            name = line.split(':', 1)[1].strip()
            cur['scenarios'].setdefault(slug(name), name)
        elif section == 'PURPOSE' and line.strip():
            purpose.append(line.strip())
    return ' '.join(purpose), reqs


def load_specs():
    """Map '<domain>/<capability>' to {'purpose', 'requirements': {req: {'name', 'scenarios': {sc: {...}}}}}.

    Main specs come first; delta specs of active changes are merged in, and what they add is marked with
    the change name.
    """
    specs = OrderedDict()
    sources = [(p, None) for p in sorted(glob.glob('openspec/specs/*/*/spec.md'))]
    for p in sorted(glob.glob('openspec/changes/*/specs/*/*/spec.md')):
        p = norm(p)
        if '/archive/' not in p:
            sources.append((p, p.split('/')[2]))
    for path, change in sources:
        parts = norm(path).split('/')
        cap = parts[-3] + '/' + parts[-2]
        purpose, reqs = parse_spec(path)
        spec = specs.get(cap)
        if spec is None:
            spec = specs[cap] = {'purpose': purpose, 'requirements': OrderedDict(), 'change': change}
        elif not spec['purpose']:
            spec['purpose'] = purpose
        for rs, r in reqs.items():
            req = spec['requirements'].setdefault(rs, {'name': r['name'], 'scenarios': OrderedDict(),
                                                       'change': change})
            for ss, sname in r['scenarios'].items():
                req['scenarios'].setdefault(ss, {'name': sname, 'change': change, 'tests': []})
    return specs


# ---------------------------------------------------------------- tests

def load_tests():
    """Return a list of tests: {'id', 'name', 'file', 'kind', 'capability', 'specs', 'jira'}."""
    files = sorted(norm(f) for f in glob.glob(TESTS_DIR + '/**/*.robot', recursive=True))
    tests = []
    for f in files:
        if '/tests/shared/' in f:
            continue
        suite = TestSuiteBuilder().build(f)
        cap = suite.metadata.get('Capability', '')
        for t in suite.tests:
            tags = list(t.tags)
            kind = 'manual' if 'manual' in tags else 'pipeline' if 'pipeline' in tags else 'automated'
            tests.append({
                'id': next((x[3:] for x in tags if x.startswith('id:')), ''),
                'name': t.name,
                'file': f,
                'kind': kind,
                'capability': cap,
                'specs': [x[5:] for x in tags if x.startswith('spec:')],
                'jira': [x[5:] for x in tags if x.startswith('jira:')],
            })
    return tests


def link_tests(specs, tests):
    """Attach tests to scenarios. Return (dangling, unlinked): broken spec: tags and tests with none."""
    dangling, unlinked = [], []
    for t in tests:
        if not t['specs']:
            unlinked.append(t)
        for ref in t['specs']:
            parts = ref.split('/')
            sc = None
            if len(parts) == 4:
                cap = specs.get(parts[0] + '/' + parts[1])
                req = cap and cap['requirements'].get(parts[2])
                sc = req and req['scenarios'].get(parts[3])
            if sc:
                if t not in sc['tests']:
                    sc['tests'].append(t)
            else:
                dangling.append((t, ref))
    return dangling, unlinked


# ---------------------------------------------------------------- metrics

def pct(a, b):
    return 100.0 * a / b if b else 0.0


def status(covered, total):
    if total == 0:
        return 'empty'
    if covered == 0:
        return 'none'
    return 'full' if covered == total else 'partial'


def compute(domains, specs):
    """Return per-domain, per-capability and overall metrics."""
    caps_by_domain = OrderedDict((d, []) for d in domains)
    for cap in specs:
        caps_by_domain.setdefault(cap.split('/')[0], []).append(cap)

    overall = dict(caps=0, caps_cov=0, reqs=0, reqs_cov=0, scs=0, scs_cov=0, scs_auto=0, scs_robot=0)
    result = OrderedDict()
    for d, caps in caps_by_domain.items():
        dm = dict(caps=0, caps_cov=0, reqs=0, reqs_cov=0, scs=0, scs_cov=0, scs_auto=0, scs_robot=0, tests={}, items=[])
        for cap in caps:
            spec = specs[cap]
            cm = dict(reqs=0, reqs_cov=0, scs=0, scs_cov=0, scs_auto=0, scs_robot=0, tests={})
            for req in spec['requirements'].values():
                scs = req['scenarios'].values()
                cov = sum(1 for s in scs if s['tests'])
                req['covered'], req['total'] = cov, len(req['scenarios'])
                req['status'] = status(cov, len(req['scenarios']))
                cm['reqs'] += 1
                cm['reqs_cov'] += 1 if cov else 0
                cm['scs'] += len(req['scenarios'])
                cm['scs_cov'] += cov
                cm['scs_auto'] += sum(1 for s in scs if any(t['kind'] != 'manual' for t in s['tests']))
                cm['scs_robot'] += sum(1 for s in scs if any(t['kind'] == 'automated' for t in s['tests']))
                for s in scs:
                    for t in s['tests']:
                        cm['tests'][t['id'] or t['name']] = t['kind']
            cm['status'] = status(cm['scs_cov'], cm['scs'])
            dm['items'].append((cap, cm))
            dm['caps'] += 1
            dm['caps_cov'] += 1 if cm['scs_cov'] else 0
            for k in ('reqs', 'reqs_cov', 'scs', 'scs_cov', 'scs_auto', 'scs_robot'):
                dm[k] += cm[k]
            dm['tests'].update(cm['tests'])
        dm['status'] = status(dm['scs_cov'], dm['scs'])
        result[d] = dm
        for k in overall:
            overall[k] += dm[k]
    return result, overall


# ---------------------------------------------------------------- html

CSS = """
:root{--bg:#f7f7f5;--card:#fff;--fg:#1f2328;--muted:#646a73;--line:#e3e3df;
--ok:#1a7f37;--ok-bg:#dcf3e2;--warn:#9a6700;--warn-bg:#fdf1cf;--bad:#c62828;--bad-bg:#fde4e2;--acc:#3756c4}
@media (prefers-color-scheme:dark){:root{--bg:#16181c;--card:#1f2228;--fg:#e6e6e3;--muted:#9aa0a8;--line:#30343b;
--ok:#5cc178;--ok-bg:#1d3324;--warn:#e0b54a;--warn-bg:#3a3120;--bad:#ff7b72;--bad-bg:#3d2224;--acc:#8aa4ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:14px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1200px;margin:0 auto;padding:32px 24px 64px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:36px 0 12px}
.sub{color:var(--muted);margin:0 0 24px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px}
.kpi .v{font-size:28px;font-weight:650;font-variant-numeric:tabular-nums}
.kpi .l{color:var(--muted);font-size:13px}
.bar{height:8px;border-radius:4px;background:var(--line);overflow:hidden;margin-top:8px;display:flex}
.bar i{display:block;height:100%;background:var(--ok)}.bar i.m{background:var(--warn)}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;
overflow:hidden}
th,td{text-align:left;padding:8px 12px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12px;text-transform:uppercase;letter-spacing:.03em;color:var(--muted);font-weight:600}
td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tr:last-child td{border-bottom:0}
.pill{display:inline-block;padding:1px 8px;border-radius:999px;font-size:12px;font-weight:600;white-space:nowrap}
.full{color:var(--ok);background:var(--ok-bg)}.partial{color:var(--warn);background:var(--warn-bg)}
.none,.empty{color:var(--bad);background:var(--bad-bg)}
.toolbar{display:flex;gap:16px;align-items:center;flex-wrap:wrap;margin:8px 0 12px}
.toolbar input[type=search]{flex:1;min-width:220px;padding:7px 10px;border:1px solid var(--line);border-radius:8px;
background:var(--card);color:var(--fg)}
a{color:var(--fg)}
details>summary{cursor:pointer;list-style:none}
details>summary::-webkit-details-marker{display:none}
details>summary:before{content:"\\25B8";display:inline-block;width:14px;color:var(--muted);flex:none}
details[open]>summary:before{content:"\\25BE"}
details.dom{background:var(--card);border:1px solid var(--line);border-radius:10px;margin:10px 0}
details.dom>summary{padding:12px 16px;display:flex;gap:12px;align-items:center;font-weight:600;color:var(--fg)}
details.dom>summary .d{color:var(--muted);font-weight:400;flex:1;font-size:13px}
details.cap{border-top:1px solid var(--line);padding:0 0 0 20px}
details.cap.none,details.cap.empty{background:var(--bad-bg);border-left:4px solid var(--bad)}
details.cap.partial{border-left:4px solid var(--warn)}
details.cap.full{border-left:4px solid var(--ok)}
details.cap>summary{padding:10px 16px 10px 0;font-size:15px;font-weight:600;display:flex;gap:10px;
align-items:center;flex-wrap:wrap}
details.cap>summary code{font-size:14px;color:var(--fg)}
.cap-body{padding:0 16px 12px 14px}.cap .p{color:var(--muted);margin:0 0 6px;font-size:13px}
details.req{margin:4px 0 0}
details.req>summary{padding:4px 0;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
details.req>summary b{font-weight:600}
ul.sc{list-style:none;margin:0 0 4px 14px;padding:0}
ul.sc>li{padding:2px 0}
.ic{display:inline-block;width:16px;font-weight:700}
li.ok .ic{color:var(--ok)}li.gap .ic{color:var(--bad)}
li.gap .sn{color:var(--bad);font-weight:550}
details.scn>summary{padding:2px 0}
details.scn>summary:before{width:12px}
.tests{margin:2px 0 4px 28px;display:flex;flex-wrap:wrap;gap:4px 6px}
li.gap .tests{margin-left:16px}
.t{font-size:12px;border:1px solid var(--line);border-radius:6px;padding:1px 6px;color:var(--fg)}
.t .k{font-size:11px;color:var(--muted)}.t.manual{border-style:dashed}
.t.automated{border-color:var(--ok)}.t.pipeline{border-style:double;border-width:3px}.t.manual{border-color:var(--warn)}
.tag{font-size:11px;color:var(--muted);border:1px solid currentColor;border-radius:4px;padding:0 4px;
font-weight:400}
.muted{color:var(--muted)}code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:12px}
.hide{display:none!important}
"""

JS = """
const q=document.getElementById('q'),g=document.getElementById('gaps');
function apply(){const s=q.value.trim().toLowerCase(),only=g.checked;
document.querySelectorAll('.cap').forEach(c=>{
  let vis=!s||c.textContent.toLowerCase().includes(s);
  if(only){c.querySelectorAll('ul.sc>li.ok').forEach(li=>li.classList.add('hide'));
    c.querySelectorAll('.req').forEach(r=>r.classList.toggle('hide',!r.querySelector('li.gap')));
    if(c.classList.contains('full'))vis=false;}
  else{c.querySelectorAll('.hide').forEach(e=>e.classList.remove('hide'));}
  c.classList.toggle('hide',!vis);});
document.querySelectorAll('details.dom').forEach(d=>{
  const any=d.querySelector('.cap:not(.hide)');d.classList.toggle('hide',!any&&d.querySelector('.cap'));
  if(s||only){d.open=!!any;d.querySelectorAll('details').forEach(x=>x.open=true);}});}
q.addEventListener('input',apply);g.addEventListener('change',apply);
document.getElementById('exp').onclick=()=>document.querySelectorAll('details').forEach(d=>d.open=true);
document.getElementById('col').onclick=()=>document.querySelectorAll('details').forEach(d=>d.open=false);
"""

LABEL = {'full': 'covered', 'partial': 'partial', 'none': 'not tested', 'empty': 'no scenarios'}


def e(s):
    return html.escape(str(s), quote=True)


def pill(st, text=None):
    return '<span class="pill %s">%s</span>' % (st, e(text or LABEL[st]))


def bar(cov, auto, total):
    a, m = pct(auto, total), pct(cov - auto, total)
    return '<div class="bar"><i style="width:%.1f%%"></i><i class="m" style="width:%.1f%%"></i></div>' % (a, m)


def kpi(value, label, cov=None, auto=None, total=None):
    b = bar(cov, auto, total) if total is not None else ''
    return '<div class="kpi"><div class="v">%s</div><div class="l">%s</div>%s</div>' % (value, label, b)


def kinds_text(kinds):
    """'3 automated · 1 pipeline · 2 manual' for an iterable of test kinds."""
    kinds = list(kinds)
    return ' · '.join('%d %s' % (kinds.count(k), k) for k in ('automated', 'pipeline', 'manual') if k in kinds) \
        or 'no tests'


def test_chip(t):
    title = '%s — %s' % (t['file'], t['name'])
    if t['jira']:
        title += ' (%s)' % ', '.join(t['jira'])
    return '<span class="t %s" title="%s">%s <span class="k">%s · %s</span></span>' % (
        t['kind'], e(title), e(t['id'] or '?'), e(t['name']), t['kind'])


def render(domains, specs, tests, dangling, unlinked, metrics, overall):
    out = []
    w = out.append
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    w('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
      '<meta name="viewport" content="width=device-width,initial-scale=1">'
      '<title>Spec coverage by integration tests</title><style>%s</style></head><body><main>' % CSS)
    w('<h1>Spec coverage by integration tests</h1>')
    w('<p class="sub">OpenSpec capabilities in <code>openspec/specs</code> (plus active changes) against the '
      '<code>spec:</code> tags of Robot tests in <code>%s</code>. Generated %s.</p>' % (TESTS_DIR, now))

    # -- overall
    o = overall
    linked = sum(1 for t in tests if t['specs'])
    w('<h2>Overall coverage</h2><div class="kpis">')
    w(kpi('%.1f%%' % pct(o['scs_auto'], o['scs']),
          '<b>Automated scenarios</b> (%d of %d): covered by at least one non-manual test, manual-only '
          'scenarios not counted<br>%d of them run in Robot suites, %d only in deployment pipelines'
          % (o['scs_auto'], o['scs'], o['scs_robot'], o['scs_auto'] - o['scs_robot']),
          o['scs_auto'], o['scs_auto'], o['scs']))
    w(kpi('%.1f%%' % pct(o['scs_cov'], o['scs']),
          'Scenarios covered by any test (%d of %d)<br>%d covered by manual tests only'
          % (o['scs_cov'], o['scs'], o['scs_cov'] - o['scs_auto']),
          o['scs_cov'], o['scs_auto'], o['scs']))
    w(kpi('%.1f%%' % pct(o['reqs_cov'], o['reqs']),
          'Requirements with at least one tested scenario (%d of %d)' % (o['reqs_cov'], o['reqs'])))
    w(kpi('%.1f%%' % pct(o['caps_cov'], o['caps']),
          'Capabilities with at least one tested scenario (%d of %d)' % (o['caps_cov'], o['caps'])))
    w(kpi('%d / %d' % (linked, len(tests)),
          'Tests linked to a scenario<br>%s' % kinds_text(t['kind'] for t in tests)))
    w('</div><p class="muted" style="font-size:12px;margin-top:8px">Bar: green = covered by an automated or '
      'pipeline test, amber = covered only by manual tests.<br><b>automated</b> = executed by Robot suites; '
      '<b>pipeline</b> = verified by e2e deployment pipelines (Robot body is Skip); <b>manual</b> = run by hand.</p>')

    # -- by domain
    w('<h2>By domain</h2><table><tr><th>Domain</th><th>Capabilities</th><th class="n">Tested caps</th>'
      '<th class="n">Requirements</th><th class="n">Scenarios covered</th>'
      '<th class="n">Automated scenarios</th><th>Tests</th><th style="width:16%">Coverage</th>'
      '<th>Status</th></tr>')
    for d, dm in metrics.items():
        caps = ', '.join('<span class="pill %s">%s</span>' % (cm['status'], e(c.split('/', 1)[1]))
                         for c, cm in dm['items']) or '<span class="muted">no specs</span>'
        w('<tr><td><a href="#d-%s"><b>%s</b></a></td><td>%s</td><td class="n">%d / %d</td><td class="n">%d / %d</td>'
          '<td class="n">%d / %d</td><td class="n"><b>%.1f%%</b> (%d / %d)</td><td class="muted">%s</td>'
          '<td>%.1f%%%s</td><td>%s</td></tr>' % (
              d, e(d), caps, dm['caps_cov'], dm['caps'], dm['reqs_cov'], dm['reqs'], dm['scs_cov'], dm['scs'],
              pct(dm['scs_auto'], dm['scs']), dm['scs_auto'], dm['scs'], e(kinds_text(dm['tests'].values())),
              pct(dm['scs_cov'], dm['scs']), bar(dm['scs_cov'], dm['scs_auto'], dm['scs']),
              pill(dm['status'] if dm['caps'] else 'empty', None if dm['caps'] else 'no specs')))
    w('</table>')

    # -- untested capabilities
    gaps = [(c, cm) for dm in metrics.values() for c, cm in dm['items'] if cm['status'] in ('none', 'empty')]
    w('<h2>Capabilities without tests (%d)</h2>' % len(gaps))
    if gaps:
        w('<table><tr><th>Capability</th><th>Purpose</th><th class="n">Requirements</th>'
          '<th class="n">Scenarios</th></tr>')
        for c, cm in gaps:
            w('<tr><td><a href="#c-%s"><code>%s</code></a></td><td>%s</td><td class="n">%d</td>'
              '<td class="n">%d</td></tr>' % (slug(c), e(c), e(specs[c]['purpose']), cm['reqs'], cm['scs']))
        w('</table>')
    else:
        w('<p>Every capability has at least one tested scenario.</p>')

    # -- details
    w('<h2>Capabilities, requirements and tests</h2><div class="toolbar">'
      '<input type="search" id="q" placeholder="Filter by capability, scenario, test name or ID">'
      '<label><input type="checkbox" id="gaps"> Show only gaps</label>'
      '<a href="#" id="exp" onclick="return false">Expand all</a>'
      '<a href="#" id="col" onclick="return false">Collapse all</a></div>')
    for d, dm in metrics.items():
        w('<details class="dom" id="d-%s"%s><summary>%s <span class="d">%s</span> %s '
          '<span class="muted" style="font-weight:400">%d/%d scenarios</span></summary>' % (
              d, ' open' if dm['status'] != 'full' else '', e(d), e(domains.get(d, '')),
              pill(dm['status'] if dm['caps'] else 'empty', None if dm['caps'] else 'no specs'),
              dm['scs_cov'], dm['scs']))
        for c, cm in dm['items']:
            spec = specs[c]
            badge = ' <span class="tag">change: %s</span>' % e(spec['change']) if spec['change'] else ''
            w('<details class="cap %s" id="c-%s"%s><summary><code>%s</code>%s %s <span class="muted" '
              'style="font-weight:400;font-size:13px">%d/%d scenarios covered · %d automated · %s</span></summary>'
              '<div class="cap-body">' % (
                  cm['status'], slug(c), ' open' if cm['status'] != 'full' else '', e(c), badge,
                  pill(cm['status']), cm['scs_cov'], cm['scs'], cm['scs_auto'], e(kinds_text(cm['tests'].values()))))
            if spec['purpose']:
                w('<div class="p">%s</div>' % e(spec['purpose']))
            for req in spec['requirements'].values():
                rb = ' <span class="tag">change: %s</span>' % e(req['change']) \
                    if req['change'] and req['change'] != spec['change'] else ''
                w('<details class="req"%s><summary><b>%s</b>%s %s</summary><ul class="sc">' % (
                    ' open' if req['status'] != 'full' else '', e(req['name']), rb,
                    pill(req['status'], '%d/%d' % (req['covered'], req['total']))))
                for sc in req['scenarios'].values():
                    sb = ' <span class="tag">change: %s</span>' % e(sc['change']) \
                        if sc['change'] and sc['change'] != req['change'] else ''
                    if sc['tests']:
                        n = len(sc['tests'])
                        if all(t['kind'] == 'manual' for t in sc['tests']):
                            sb += ' <span class="pill partial">manual only</span>'
                        w('<li class="ok"><details class="scn"><summary><span class="ic">&#10003;</span>'
                          '<span class="sn">%s</span>%s <span class="muted" style="font-size:12px">'
                          '%d test%s</span></summary><div class="tests">%s</div></details></li>' % (
                              e(sc['name']), sb, n, '' if n == 1 else 's',
                              ''.join(test_chip(t) for t in sc['tests'])))
                    else:
                        w('<li class="gap"><span class="ic">&#10007;</span><span class="sn">%s</span>%s '
                          '<span class="muted" style="font-size:12px">no tests</span></li>' % (
                              e(sc['name']), sb))
                w('</ul></details>')
            w('</div></details>')
        if not dm['items']:
            w('<div class="muted" style="padding:12px 16px">No specs in this domain yet.</div>')
        w('</details>')

    # -- tests not linked / broken links
    w('<h2>Tests without <code>spec:</code> tags (%d)</h2>' % len(unlinked))
    if unlinked:
        w('<table><tr><th>ID</th><th>Test</th><th>Kind</th><th>Suite capability</th><th>File</th></tr>')
        for t in sorted(unlinked, key=lambda t: (t['capability'], t['id'])):
            w('<tr><td><code>%s</code></td><td>%s</td><td>%s</td><td><code>%s</code></td><td><code>%s</code></td>'
              '</tr>' % (e(t['id']), e(t['name']), t['kind'], e(t['capability']), e(t['file'])))
        w('</table>')
    if dangling:
        w('<h2>Tags pointing to unknown scenarios (%d)</h2><table><tr><th>ID</th><th>Test</th><th>Tag</th></tr>'
          % len(dangling))
        for t, ref in dangling:
            w('<tr><td><code>%s</code></td><td>%s</td><td><code>spec:%s</code></td></tr>' % (
                e(t['id']), e(t['name']), e(ref)))
        w('</table>')
    w('</main><script>%s</script></body></html>' % JS)
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('-o', '--output', default='spec-coverage-report.html',
                    help='output HTML file (default: %(default)s, relative to the current directory)')
    args = ap.parse_args()
    output = os.path.abspath(args.output)

    os.chdir(ROOT)
    domains = load_domains()
    specs = load_specs()
    tests = load_tests()
    dangling, unlinked = link_tests(specs, tests)
    metrics, overall = compute(domains, specs)

    with open(output, 'w', encoding='utf-8') as f:
        f.write(render(domains, specs, tests, dangling, unlinked, metrics, overall))

    o = overall
    print('capabilities %d/%d (%.1f%%), requirements %d/%d (%.1f%%), scenarios %d/%d (%.1f%%)' % (
        o['caps_cov'], o['caps'], pct(o['caps_cov'], o['caps']), o['reqs_cov'], o['reqs'],
        pct(o['reqs_cov'], o['reqs']), o['scs_cov'], o['scs'], pct(o['scs_cov'], o['scs'])))
    print('tests %d, unlinked %d, broken spec tags %d' % (len(tests), len(unlinked), len(dangling)))
    print('report:', output)
    return 0


if __name__ == '__main__':
    sys.exit(main())
