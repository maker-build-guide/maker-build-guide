#!/usr/bin/env python3
"""Build the "Open the toy" page of a brain swap: how to open one toy, find and label its motor, speaker and battery wires, and prove each one.

usage: build_teardown.py TOY.json OUT.html
TOY.json is a profile from ../toys/ (or one written for a toy that is not there, from the person's own photos).
Prints BUILT and a summary, or NOT BUILT with what to fix."""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NEED_SAFETY = ('batter',)                      # every profile must tell the builder to take the batteries out
BANNED = re.compile(r'\b(hot glue|glue gun|super ?glue|sticky tape|cardboard|rubber band)\b', re.I)


def problems(d):
    out = []
    text = lambda v, n: isinstance(v, str) and 0 < len(v.strip()) <= n
    if not isinstance(d, dict):
        return ['The profile must be one JSON object.']
    if not text(d.get('title'), 80):
        out.append('"title" is needed (at most 80 characters).')
    if not text(d.get('toy'), 80):
        out.append('"toy" is needed: the exact toy and version this profile is for.')
    for key, least in (('safety', 2), ('tools', 2), ('steps', 4), ('labels', 2)):
        if not isinstance(d.get(key), list) or len(d[key]) < least:
            out.append('"%s" needs at least %d entries.' % (key, least))
    if isinstance(d.get('safety'), list) and not any(any(w in str(s).lower() for w in NEED_SAFETY) for s in d['safety']):
        out.append('"safety" must tell the builder to take the batteries out before opening the toy.')
    if isinstance(d.get('safety'), list) and not any('mains' in str(s).lower() or 'wall' in str(s).lower() for s in d['safety']):
        out.append('"safety" must say that a toy that plugs into the wall (mains) is not opened.')
    for i, s in enumerate(d.get('steps') or []):
        if not (isinstance(s, dict) and text(s.get('title'), 70) and text(s.get('text'), 900)):
            out.append('Step %d needs a "title" (at most 70 characters) and a "text" (at most 900).' % (i + 1))
    tags = set()
    for i, l in enumerate(d.get('labels') or []):
        if not (isinstance(l, dict) and text(l.get('tag'), 14) and text(l.get('what'), 160) and text(l.get('how'), 300)):
            out.append('Label %d needs "tag" (at most 14 characters), "what" and "how" (how the builder proves which wire it is).' % (i + 1))
        elif l['tag'] in tags:
            out.append('Label "%s" is listed twice.' % l['tag'])
        else:
            tags.add(l['tag'])
    steps_text = ' '.join(str(s.get('text', '')) + ' ' + str(s.get('check', '')) for s in d.get('steps') or [] if isinstance(s, dict))
    for t in sorted(tags):
        if t not in steps_text:
            out.append('Label "%s" is never used in a step: say in a step when that wire gets its label.' % t)
    if not re.search(r'\b(volt|multimeter|1\.5 ?V|AA battery)\b', steps_text, re.I):
        out.append('No step proves a motor wire: add the step where each motor pair is touched to a single 1.5V battery (or measured) to see what moves.')
    for i, s in enumerate(d.get('sources') or []):
        if not (isinstance(s, dict) and text(s.get('title'), 120) and isinstance(s.get('url'), str) and re.match(r'^https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/[^\s<>"\']*)?$', s['url'])):
            out.append('Source %d needs a "title" and a plain https "url".' % (i + 1))
    if d.get('known') and not d.get('sources'):
        out.append('A profile marked "known" must list its "sources": the published teardowns it rests on.')
    blob = json.dumps(d)
    m = BANNED.search(blob)
    if m:
        out.append('The profile mentions "%s": joints are made with lever connectors, screw terminals or solder, and parts are fixed with screws or cable ties.' % m.group(0))
    return out


def main():
    if len(sys.argv) != 3:
        print('usage: build_teardown.py TOY.json OUT.html')
        return 2
    try:
        with open(sys.argv[1], encoding='utf-8') as fh:
            d = json.load(fh)
    except Exception as e:
        print('NOT BUILT: the profile could not be read (%s).' % str(e)[:120])
        return 1
    bad = problems(d)
    if bad:
        print('NOT BUILT: %d problem(s) to fix in the profile:' % len(bad))
        for b in bad:
            print('  - ' + b)
        return 1
    with open(os.path.join(HERE, '..', 'assets', 'teardown-template.html'), encoding='utf-8') as fh:
        tpl = fh.read()
    keep = {k: d[k] for k in ('title', 'toy', 'lead', 'safety', 'tools', 'versions', 'steps', 'labels', 'next', 'sources', 'known') if k in d}
    keep['key'] = re.sub(r'[^a-z0-9]+', '-', d['toy'].lower())[:40]
    keep['kind'] = 'toy-teardown'
    page = tpl.replace('__TITLE__', html.escape(d['title'])).replace('__SPEC__', json.dumps(keep, ensure_ascii=False).replace('<', '\\u003c'))
    os.makedirs(os.path.dirname(os.path.abspath(sys.argv[2])) or '.', exist_ok=True)
    with open(sys.argv[2], 'w', encoding='utf-8') as fh:
        fh.write(page)
    print('BUILT %s' % sys.argv[2])
    print('Toy: %s. Steps: %d. Wire labels: %s.' % (d['toy'], len(d['steps']), ', '.join(l['tag'] for l in d['labels'])))
    if d.get('known'):
        print('KNOWN TOY: from %d published teardown(s). Not opened by this plugin: every wire is proved by the builder in the steps.' % len(d.get('sources') or []))
    else:
        print('UNKNOWN TOY: written from the person\'s own photos. Say so in the reply.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
