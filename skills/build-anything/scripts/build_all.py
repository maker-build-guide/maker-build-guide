#!/usr/bin/env python3
"""Build every page of a build in ONE run, then the one-page hub.

Usage:
  python3 build_all.py OUT_DIR --title "Talking parrot" [--wiring wiring.json]
      [--install install.json | --onboard onboard.json] [--preview preview.json] [--parts parts.json]

Runs each builder, prints all their reports together (so every problem can be fixed in one pass),
and builds the hub only if every page built. Re-run the same command after fixing the specs.
"""
import argparse, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.dirname(os.path.dirname(HERE))
JOBS = [  # (flag, script, output, hub flag)
    ('wiring', 'bench-wiring-guide/scripts/build_guide.py', 'wiring.html', '--wiring'),
    ('install', 'body-install-guide/scripts/build_install.py', 'guide.html', '--guide'),
    ('onboard', 'body-install-guide/scripts/build_onboard.py', 'guide.html', '--guide'),
    ('preview', 'finished-preview/scripts/build_preview.py', 'preview.html', '--preview'),
]


def run(cmd):
    r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--title', required=True)
    for flag, *_ in JOBS:
        ap.add_argument('--' + flag)
    ap.add_argument('--parts')
    ap.add_argument('--allow-fit', dest='allow_fit', action='store_true', help='build the hub even when the fit check reports a problem')
    ap.add_argument('--code-only', dest='code_only', help='code-only spec (a board with nothing to wire)')
    a = ap.parse_args()
    if a.install and a.onboard:
        print('NOT BUILT: give --install or --onboard, not both.'); sys.exit(2)
    os.makedirs(a.out, exist_ok=True)
    work = os.path.join(a.out, '_pages'); os.makedirs(work, exist_ok=True)
    hub_args, failed = [], False
    for flag, script, out, hubflag in JOBS:
        spec = getattr(a, flag)
        if not spec:
            continue
        dest = os.path.join(work, out)
        code, text = run([os.path.join(SK, script), spec, dest])
        print('=== %s (%s)\n%s\n' % (flag, os.path.basename(spec), text or '(no output)'))
        built = code == 0 and os.path.exists(dest) and 'NOT BUILT' not in text
        if built and 'FIT PROBLEM' in text and not a.allow_fit:
            print('FIT PROBLEM in %s: the parts do not fit the body as specified. Fix the spec (a bigger body, a panel, a smaller part), or add --allow-fit to build anyway and tell the person what does not fit.\n' % flag)
            failed = True
        if built:
            hub_args += [hubflag, dest]
        elif 'NO PREVIEW' in text and flag == 'preview':
            pass  # toys on the base box get no Preview tab
        else:
            failed = True
    if a.parts:
        pdir = os.path.join(a.out, 'stl')
        code, text = run([os.path.join(SK, 'printable-parts/scripts/make_parts.py'), a.parts, pdir])
        print('=== parts (%s)\n%s\n' % (os.path.basename(a.parts), text or '(no output)'))
        sheet = os.path.join(pdir, 'parts.html')
        if code == 0 and os.path.exists(sheet):
            hub_args += ['--parts', sheet]
        elif 'NOT MADE' in text:
            failed = True
    if failed:
        print('HUB NOT BUILT: fix the problems above in the specs, then run this same command again.')
        sys.exit(1)
    hub = os.path.join(a.out, 'page')
    if a.code_only:
        hub_args += ['--code-only', a.code_only]
    code, text = run([os.path.join(HERE, 'make_hub.py'), hub, '--title', a.title] + hub_args)
    print(text)
    if code:
        sys.exit(code)
    print('PUBLISH: the folder %s as one artifact (all its files). STL files, if any, are in %s.' % (hub, os.path.join(a.out, 'stl')))


if __name__ == '__main__':
    main()
