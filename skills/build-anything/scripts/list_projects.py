"""The built-in project list: published builds that real people have already made, checked for this plugin.

usage:
  list_projects.py                         every project, easiest first
  list_projects.py --find "walking robot"  the projects that match the words (name, what it does, parts, tags), best first
  list_projects.py --board esp32-devkit --level beginner --kind kit      filters (any combination)
  list_projects.py --show SLUG             everything stored about one project: start "Start from an existing project" with it
  list_projects.py --check                 validate every entry (the tests run this)
  list_projects.py --page projects.html    a gallery page to publish: search, filters, and a "copy my request" button on every project

The list holds facts and links only: no author's text, photos or files. The guide is always built from the author's live page.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(HERE, '..', 'projects')
BOARD_IDS = ('pi', 'pico-w', 'esp32-devkit', 'esp32-s3', 'xiao-esp32c3', 'arduino-nano', 'arduino-uno', 'arduino-uno-r4', 'lolin-s2-mini', 'nano-shield')
KINDS = {'kit': 'bought kit', 'author-assembly': "author's parts, put together in 3D", 'author-parts': "author's printed parts",
         'electronics': 'electronics only'}
LEVELS = ('beginner', 'intermediate', 'advanced')
SHORT = {'pi': 'Raspberry Pi', 'pico-w': 'Pico W', 'esp32-devkit': 'ESP32', 'esp32-s3': 'ESP32-S3', 'xiao-esp32c3': 'XIAO ESP32C3',
         'arduino-nano': 'Arduino Nano', 'arduino-uno': 'Arduino Uno', 'arduino-uno-r4': 'Arduino UNO R4',
         'lolin-s2-mini': 'LOLIN S2 Mini', 'nano-shield': 'Nano + I/O shield'}
URL = re.compile(r'^https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/[^\s<>"\']*)?$')
NEEDED = ('slug', 'name', 'what_it_does', 'board_id', 'board', 'kind', 'difficulty', 'difficulty_why', 'soldering', 'main_parts',
          'page_url', 'author', 'licence_code', 'licence_hardware', 'proof', 'checked')


def load():
    out = []
    for f in sorted(os.listdir(FOLDER)) if os.path.isdir(FOLDER) else []:
        if f.endswith('.json'):
            with open(os.path.join(FOLDER, f), encoding='utf-8') as fh:
                d = json.load(fh)
            for e in d if isinstance(d, list) else [d]:
                e['_file'] = f
                out.append(e)
    return out


def problems(e):
    bad = []
    for k in NEEDED:
        if not e.get(k):
            bad.append('missing "%s"' % k)
    if e.get('board_id') not in BOARD_IDS:
        bad.append('"board_id" must be one of %s' % ', '.join(BOARD_IDS))
    if e.get('kind') not in KINDS:
        bad.append('"kind" must be one of %s' % ', '.join(KINDS))
    if e.get('difficulty') not in LEVELS:
        bad.append('"difficulty" must be one of %s' % ', '.join(LEVELS))
    if not re.match(r'^[a-z0-9]+(-[a-z0-9]+)*$', str(e.get('slug', ''))):
        bad.append('"slug" must be kebab-case')
    for k in ('page_url', 'repo_url', 'files_url', 'licence_url', 'cad_assembly'):
        v = e.get(k)
        if v and not URL.match(str(v)):
            bad.append('"%s" must be one https address' % k)
    if not isinstance(e.get('main_parts'), list) or not all(isinstance(x, str) and x for x in e.get('main_parts') or []):
        bad.append('"main_parts" is a list of part names')
    if e.get('kind') == 'author-assembly' and not e.get('cad_assembly'):
        bad.append('"author-assembly" needs "cad_assembly": the STEP or 3MF file of the whole build')
    hw = str(e.get('licence_hardware', '')).lower()
    if e.get('kind') in ('author-assembly', 'author-parts') and (re.search(r'\bnd\b|noderiv|all rights reserved|none stated|not stated', hw)):
        bad.append('the author\'s files are used, so "licence_hardware" must allow it (no ND, no "all rights reserved", not missing)')
    if not re.match(r'^20\d\d-\d\d-\d\d$', str(e.get('checked', ''))):
        bad.append('"checked" is the date the entry was checked, YYYY-MM-DD')
    return bad


def rank_key(e):
    return (LEVELS.index(e['difficulty']) if e.get('difficulty') in LEVELS else 9, ('electronics', 'kit', 'author-assembly', 'author-parts').index(e['kind']) if e.get('kind') in KINDS else 9, e.get('name', ''))


STOP = {'a', 'an', 'the', 'with', 'that', 'and', 'or', 'to', 'for', 'of', 'i', 'want', 'make', 'build', 'robot', 'from', 'my', 'can', 'me',
        'something', 'some', 'it', 'is', 'which', 'like', 'using', 'use', 'on', 'in', 'by', 'project', 'thing', 'drive', 'control', 'controlled'}


def stem(w):
    for suf in ('ing', 'ed', 'es', 's'):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            return w[:-len(suf)]
    return w


def words(s):
    return set(re.findall(r'[a-z0-9]+', str(s).lower()))


def score(e, want):
    """Name, purpose and tags count most; parts and the board count too. The board's own words ("esp32", "pico") match only the board."""
    top = {stem(w) for w in words(' '.join([e.get('name', ''), e.get('what_it_does', ''), ' '.join(e.get('tags') or [])]))}
    low = {stem(w) for w in words(' '.join(e.get('main_parts') or []))}
    brd = {stem(w) for w in words(e.get('board', '') + ' ' + SHORT.get(e.get('board_id'), ''))}
    sc = 0
    for w in {stem(x) for x in want}:
        if w in ('esp32', 'pico', 'pi', 'raspberry', 'arduino', 'uno', 'nano', 'xiao', 's3', 's2', 'lolin', 'wemo'):
            sc += 3 if w in brd else 0
        else:
            sc += 2 if w in top else 1 if w in low else 0
    return sc


def line(e):
    return '%-34s %-12s %-34s %-14s | %s | %s' % (e['slug'], e['difficulty'], KINDS.get(e['kind'], e['kind']), SHORT.get(e['board_id'], ''), e['what_it_does'], e.get('build_time', ''))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--find'); ap.add_argument('--board', choices=BOARD_IDS); ap.add_argument('--level', choices=LEVELS)
    ap.add_argument('--kind', choices=list(KINDS)); ap.add_argument('--show'); ap.add_argument('--check', action='store_true'); ap.add_argument('--page')
    a = ap.parse_args(argv)
    items = load()
    if a.check:
        bad, seen = 0, set()
        for e in items:
            p = problems(e)
            if e.get('slug') in seen:
                p.append('the slug is used twice')
            seen.add(e.get('slug'))
            if p:
                bad += 1
                print('%s (%s): %s' % (e.get('slug') or '?', e['_file'], '; '.join(p)))
        print('%d projects, %d with problems' % (len(items), bad))
        return 1 if bad else 0
    if a.page:
        good = sorted([e for e in items if not problems(e)], key=rank_key)
        keep = ('slug', 'name', 'what_it_does', 'board', 'board_id', 'kind', 'difficulty', 'difficulty_why', 'soldering', 'build_time', 'main_parts', 'page_url',
                'repo_url', 'files_url', 'author', 'licence_code', 'licence_hardware', 'proof', 'notes', 'checked', 'cad_assembly', 'cad_assembly_file', 'tags', 'own_board', 'lithium')
        data = [dict({k: e.get(k) for k in keep if e.get(k)}, board_short=SHORT.get(e['board_id'], '')) for e in good]
        with open(os.path.join(HERE, '..', 'assets', 'projects-template.html'), encoding='utf-8') as fh:
            tpl = fh.read()
        with open(a.page, 'w', encoding='utf-8') as fh:
            fh.write(tpl.replace('__DATA__', json.dumps({'projects': data, 'kinds': KINDS}).replace('<', '\\u003c')))
        print('PAGE: %s, %d projects. Publish it as an artifact.' % (a.page, len(data)))
        return 0
    if a.show:
        e = next((x for x in items if x.get('slug') == a.show), None)
        if not e:
            print('No project "%s". Run list_projects.py to see the slugs.' % a.show)
            return 1
        print(json.dumps({k: v for k, v in e.items() if not k.startswith('_')}, indent=1, ensure_ascii=False))
        print('NEXT: follow "Start from an existing project" with page_url (and repo_url / files_url / cad_assembly). Read the author\'s live page: '
              'the list holds facts checked on %s, and the page may have changed since.' % e['checked'])
        return 0
    sel = [e for e in items if (not a.board or e.get('board_id') == a.board) and (not a.level or e.get('difficulty') == a.level) and (not a.kind or e.get('kind') == a.kind)]
    if a.find:
        want = words(a.find) - STOP or words(a.find)
        sel = [(score(e, want), e) for e in sel]
        sel = [e for s, e in sorted(sel, key=lambda t: (-t[0], rank_key(t[1]))) if s > 0]
    else:
        sel.sort(key=rank_key)
    if not sel:
        print('No listed project matches. Search the web for a published one (build-anything: "The proven road first"): a written guide with the connections, a licence, ideally the author\'s STEP, FreeCAD or 3MF assembly.')
        return 0
    print('%d project(s). slug, level, kind, board | what it does | build time' % len(sel))
    for e in sel:
        print(line(e))
    return 0


if __name__ == '__main__':
    sys.exit(main())
