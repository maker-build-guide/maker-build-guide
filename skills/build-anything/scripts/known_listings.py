#!/usr/bin/env python3
"""Checked starting listings for the newer boards and parts.
  known_listings.py "<part or board name>"   print the stored listings that match, as "options" JSON
  known_listings.py --check                  check the stored file itself"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'bench-wiring-guide', 'scripts'))
D = json.load(open(os.path.join(HERE, '..', 'assets', 'known-listings.json'), encoding='utf8'))

def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if sys.argv[1] == '--check':
        from build_guide import check_options
        errs = []
        for k, it in D['items'].items():
            re.compile(it['match'])
            errs += check_options(it['name'], it['options'])
            errs += ['%s: every listing needs "seen"' % k for o in it['options'] if not o.get('seen')]
        print('\n'.join(errs) if errs else 'KNOWN LISTINGS OK: %d items, checked %s' % (len(D['items']), D['checked']))
        sys.exit(1 if errs else 0)
    q, out = sys.argv[1].lower(), {}
    for k, it in D['items'].items():
        if re.search(it['match'], q):
            out[k] = {'name': it['name'], 'options': [{a: b for a, b in o.items() if a != 'seen'} for o in it['options']], 'seen': sorted({o['seen'] for o in it['options']})}
    for k, why in D['not_listed'].items():
        if k in q or (k in D['items'] and re.search(D['items'][k]['match'], q)):
            out.setdefault(k, {})['not_listed'] = why
    print(json.dumps({'checked': D['checked'], 'region': D['region'], 'how_to_use': D['how_to_use'], 'matches': out}, indent=1, ensure_ascii=False))

if __name__ == '__main__':
    main()
