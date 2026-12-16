#!/usr/bin/env python3
"""Put a build's pages into one all-in-one page with tabs.

Usage:
  python3 make_hub.py OUT_DIR --title "Talking parrot" [--guide install.html] [--preview preview.html]
                      [--wiring wiring.html] [--parts parts.html] [--mech mech.html]

Writes OUT_DIR/index.html (the tab page) and copies each page beside it as guide.html, preview.html,
wiring.html and parts.html. Publish the whole folder as ONE artifact (index.html plus the copied pages)
and switch on its abilities once: the pages inside use the outer page's abilities.
The build guide tab opens first. At least one page is needed.
"""
import argparse
import html
import os
import re
import shutil
import sys

TABS = [('toy', 'Open the toy', 'Open the toy, then find, test and label its motor, speaker and battery wires.'),
        ('guide', 'Build guide', 'The step-by-step build, with a narrated walkthrough.'),
        ('wiring', 'Wiring', 'Wire the circuit on a breadboard, one wire at a time, and check it with a photo.'),
        ('code', 'Code', 'Put the code on your board, step by step: for beginners and for people who have done it before.'),
        ('mech', 'Mechanics', 'Build the moving parts: every bracket, joint and screw, step by step, then see them move.'),
        ('preview', 'Preview', 'What the finished build does, with sound.'),
        ('parts', '3D parts', 'Printable parts, only if you have a 3D printer.')]

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<style>
/* VOICE calm workshop app. IDEA a project binder with tabbed sections. PICTURE each tab is the live page.
   COLOUR indigo to teal accent on white or ink. TYPE Inter. LAYOUT title row, tab row, page fills the rest. */
:root{color-scheme:light dark;--bg:light-dark(#f4f6fb,#0d1117);--surface:light-dark(#ffffff,#161b22);--ink:light-dark(#0f172a,#e6edf3);
  --muted:light-dark(#5b6475,#9aa4b2);--line:light-dark(#e3e7ef,#2a313c);--acc:#4f46e5;--acc2:#0e7490}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html,body{height:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.4 Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;display:flex;flex-direction:column;overflow:hidden}
header{padding:10px max(12px,env(safe-area-inset-left)) 8px;background:var(--surface);border-bottom:1px solid var(--line)}
h1{margin:0 0 8px;font-size:15px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
nav{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:4px;padding:4px;border-radius:14px;background:light-dark(#eef1f7,#0d1117)}
nav button{font:600 13.5px/1 Inter,system-ui,sans-serif;min-height:40px;border:0;border-radius:10px;background:transparent;color:var(--muted);cursor:pointer;padding:0 6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
nav button[aria-selected=true]{background:var(--surface);color:var(--acc);box-shadow:0 1px 3px rgba(15,23,42,.14)}
nav button{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:44px;font-size:14px;transition:background .15s,color .15s}
nav button svg{width:18px;height:18px;flex:0 0 auto}
nav button span{overflow:hidden;text-overflow:ellipsis}
nav{border-radius:16px;padding:5px}
nav button{border-radius:12px}
nav button[aria-selected=true]{box-shadow:0 2px 10px rgba(79,70,229,.18)}
header{box-shadow:0 4px 18px rgba(15,23,42,.05);position:relative;z-index:2}
h1{font-size:16px;letter-spacing:-.01em}
@media (max-height:720px){h1{font-size:14px;margin-bottom:5px}nav button{min-height:38px;font-size:13.5px}nav{padding:4px}#scope{margin-top:4px;font-size:11px}header{padding-top:7px;padding-bottom:6px}}
nav button:focus-visible{outline:2px solid var(--acc);outline-offset:1px}
:root[data-theme=dark] nav button[aria-selected=true]{color:#a5b4fc}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) nav button[aria-selected=true]{color:#a5b4fc}}
#hint{margin:6px 2px 0;font-size:12.5px;color:var(--muted)}
@media (max-width:600px){#hint{display:none}h1{font-size:14px;margin-bottom:6px}header{padding-top:8px;padding-bottom:6px}}
#trow{display:flex;align-items:center;gap:8px;margin:0 0 8px}#trow h1{margin:0!important;flex:0 1 auto}
#lvl{flex:0 0 auto;border:0;border-radius:999px;padding:4px 10px;font:700 12px/1.2 Inter,system-ui,sans-serif;cursor:pointer;min-height:26px;display:inline-flex;align-items:center;gap:5px}
#lvl::before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor}
#lvl.easy{background:light-dark(#dcfce7,#0f2e1c);color:light-dark(#166534,#86efac)}#lvl.medium{background:light-dark(#fef3c7,#33260a);color:light-dark(#92400e,#fcd34d)}#lvl.hard{background:light-dark(#fee2e2,#3a1414);color:light-dark(#991b1b,#fca5a5)}
#lvlwhy{margin:0 2px 8px;padding:8px 10px;border-radius:12px;background:light-dark(#f4f6fb,#0d1117);font-size:12.5px;line-height:1.4}#lvlwhy[hidden]{display:none}#lvlwhy ul{margin:4px 0;padding-left:18px}#lvlwhy b{font-weight:700}#lvlwhy details{margin:3px 0 2px}#lvlwhy summary{cursor:pointer;color:#4f46e5;font-weight:600}#lvlwhy{max-height:60vh;overflow-y:auto}
#scope{margin:6px 2px 0;font-size:11.5px;line-height:1.35;color:var(--muted)}
#lvl::after{content:'';display:inline-block;width:6px;height:6px;margin:0 2px 2px 6px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(45deg);transition:transform .15s}#lvl[aria-expanded="true"]::after{transform:rotate(-135deg);margin-bottom:-2px}
#scopemore::after{content:'';display:inline-block;width:6px;height:6px;margin:0 2px 2px 6px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(45deg);transition:transform .15s;width:5px;height:5px;margin-left:5px}#scopemore[aria-expanded="true"]::after{transform:rotate(-135deg);margin-bottom:-1px}
#lvlwhy summary{list-style:none}#lvlwhy summary::-webkit-details-marker{display:none}#lvlwhy summary::after{content:'';display:inline-block;width:6px;height:6px;margin:0 2px 2px 6px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(45deg);transition:transform .15s;width:5px;height:5px}#lvlwhy details[open] summary::after{transform:rotate(-135deg);margin-bottom:-1px}
#scopemore{border:0;background:none;padding:0 2px;font:600 11.5px/1.35 Inter,system-ui,sans-serif;color:var(--acc);cursor:pointer;text-decoration:underline}
main{position:relative;flex:1}
iframe{position:absolute;inset:0;width:100%;height:100%;border:0;display:none;background:var(--bg)}
iframe.on{display:block}
body.typing header,body.fs header{display:none}
@media (max-width:560px){nav.many button svg{display:none}nav.many button{padding:0 3px;font-size:13px!important}}
@media (max-width:460px){nav.many button span{font-size:0!important}nav.many button span::after{content:attr(data-s);font-size:13px}}
@media (orientation:landscape) and (max-height:540px){nav button svg{display:none}nav button{padding:0 6px}nav button span{font-size:0!important}nav button span::after{content:attr(data-s);font-size:13px}}
@media (max-width:460px){nav.many.six button{padding:0 1px;letter-spacing:-.2px}nav.many.six button span::after{font-size:12.5px}}
/* Phone turned sideways: title, tabs and the notice share one slim line so the page below keeps the height */
@media (orientation:landscape) and (max-height:540px){
  header{display:flex;align-items:center;gap:10px;padding:4px max(10px,env(safe-area-inset-left)) 4px!important}
  #trow{margin:0!important;flex:0 1 26%;min-width:0}h1{margin:0!important;font-size:13.5px!important;min-width:0}#lvl{padding:2px 7px;min-height:22px;font-size:11px}#lvlwhy{position:absolute;top:100%;left:8px;right:8px;z-index:5;box-shadow:0 8px 24px rgba(15,23,42,.2)}
  nav{flex:1 1 auto;padding:3px!important}
  nav button{min-height:34px!important;font-size:13px!important}
  #hint{display:none}
  #scope{margin:0!important;flex:0 1 24%;min-width:0;font-size:10.5px!important;line-height:1.25!important;max-height:2.6em;overflow:hidden}
}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style>
</head>
<body>
<header>
  <div id="trow"><h1 id="title">__TITLE__</h1>__LEVEL__</div>
  <nav role="tablist" aria-label="Parts of this build"__NAVCLASS__>__TABS__</nav>
  __LEVELWHY__
  <p id="hint"></p>
  <p id="scope"><span id="scopeshort">Beta. Low-voltage builds only. Not hardware-tested.</span><span id="scopefull" hidden>Best for small low-voltage builds with a Raspberry Pi, Pico, ESP32 or Arduino: toys, robots, cars and home gadgets. Not for mains wiring, loose lithium batteries, drones or anything that flies, heavy or high-power machines, medical or safety-critical uses. Checked by software, not tested on real hardware.</span> <button type="button" id="scopemore" aria-expanded="false">More</button></p>
</header>
<main id="main"></main>
<script>
{
  // A page says when the phone keyboard is up: fold the header away so the conversation keeps the room
  window.addEventListener('message', e => { const d = e.data; if(d && d.mbg === 'tab' && typeof d.id === 'string' && [...document.querySelectorAll('iframe')].some(f => f.contentWindow === e.source)){ show(d.id); if(typeof d.then === 'string') relay(d.id, {mbg: d.then, name: typeof d.name === 'string' ? d.name : ''}); return; } if(d && (d.mbg === 'typing' || d.mbg === 'fs') && [...document.querySelectorAll('iframe')].some(f => f.contentWindow === e.source)) document.body.classList.toggle(d.mbg, !!d.on); });
  const TABS = __DATA__;
  const main = document.getElementById('main'), hint = document.getElementById('hint');
  const btns = [...document.querySelectorAll('nav button')], frames = {};
  function show(id){
    if(!TABS.some(t => t.id === id)) id = TABS[0].id;
    btns.forEach(b => { const on = b.dataset.id === id; b.setAttribute('aria-selected', on ? 'true' : 'false'); b.tabIndex = on ? 0 : -1; });
    if(!frames[id]){ const f = document.createElement('iframe'); f.src = id + '.html'; f.title = TABS.find(t => t.id === id).label; f.addEventListener('load', () => { f.dataset.loaded = '1'; try{ f.contentWindow.postMessage({mbg: 'tabs', ids: TABS.map(t => t.id)}, '*'); }catch(e){} });
      f.setAttribute('allow', 'autoplay; fullscreen'); main.appendChild(f); frames[id] = f; 
      if(TABS.find(t => t.id === id).ref) f.addEventListener('load', () => { try{ f.contentWindow.postMessage({mbg: 'ref', text: String(TABS.find(t => t.id === id).ref)}, '*'); }catch(e){} }); }
    const back = frames[id] && !frames[id].classList.contains('on');
    Object.keys(frames).forEach(k => frames[k].classList.toggle('on', k === id));
    if(back){ try{ frames[id].contentWindow.postMessage({mbg: 'shown'}, '*'); }catch(e){} }   // coming back to a tab: it shows its step, not wherever it was scrolled
    hint.textContent = TABS.find(t => t.id === id).hint;
    if(location.hash !== '#' + id){ try{ history.replaceState(null, '', '#' + id); }catch(e){} }
  }
  // The Start tab asks another tab to do something (open its parts list, ask about a part): pass it on once that tab has loaded
  function relay(id, m){ const f = frames[id]; if(!f) return; const go = () => setTimeout(() => { try{ f.contentWindow.postMessage(m, '*'); }catch(e){} }, 600); if(f.dataset.loaded) go(); else f.addEventListener('load', go, {once: true}); }
  btns.forEach((b, i) => {
    b.addEventListener('click', () => show(b.dataset.id));
    b.addEventListener('keydown', e => { const d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0; if(!d) return; e.preventDefault();
      const n = btns[(i + d + btns.length) % btns.length]; n.focus(); show(n.dataset.id); });
  });
  window.addEventListener('hashchange', () => show(location.hash.slice(1)));
  show(location.hash.slice(1));
  const lv = document.getElementById('lvl');
  if(lv) lv.addEventListener('click', () => { const w = document.getElementById('lvlwhy'), open = w.hidden; w.hidden = !open; lv.setAttribute('aria-expanded', open ? 'true' : 'false'); });
  if(lv) document.addEventListener('click', e => { const w = document.getElementById('lvlwhy'); if(!w.hidden && e.target !== lv && !w.contains(e.target)){ w.hidden = true; lv.setAttribute('aria-expanded', 'false'); } });
  const sm = document.getElementById('scopemore');
  sm.addEventListener('click', () => { const open = sm.getAttribute('aria-expanded') !== 'true'; document.getElementById('scopefull').hidden = !open; document.getElementById('scopeshort').hidden = open; sm.textContent = open ? 'Less' : 'More'; sm.setAttribute('aria-expanded', open ? 'true' : 'false'); });
}
</script>
</body>
</html>
"""


def page_spec(path):
    """The spec a built page carries in its <script id="spec"> block, or {}."""
    import json, re
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            m = re.search(r'<script id="spec" type="application/json">(.*?)</script>', f.read(), re.S)
        return json.loads(m.group(1)) if m else {}
    except Exception:
        return {}


def make_code_page(pages, title, extra=None):
    """Build code.html (the Code tab) from the build's own code: the finished build's guide first, else the wiring page."""
    import json
    specs = [page_spec(pages[k]) for k in ('guide', 'wiring') if k in pages] + ([extra] if extra else [])
    src = next((sp for sp in specs if isinstance(sp.get('code'), str) and sp['code'].strip()), None)
    if not src:
        return None
    def board_of(sp):
        c = sp.get('circuit')
        return sp.get('board') or (c.get('board') if isinstance(c, dict) else None)
    board = board_of(src) or next((board_of(sp) for sp in specs if board_of(sp)), None)
    keep = dict((k, src[k]) for k in ('code', 'code_file', 'code_intro', 'code_note', 'install', 'config', 'libraries', 'board_name', 'board_usb', 'edits', 'works_when', 'tune', 'upload_power', 'run_power') if k in src)
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'bench-wiring-guide', 'scripts'))
        import libmap
        add, _ = libmap.needed(keep.get('code', ''), keep.get('libraries'))
        if add and not str(keep.get('code_file', '')).endswith('.py'):
            keep['libraries'] = list(keep.get('libraries') or []) + add
    except Exception:
        pass
    keep['title'] = title
    keep['wiretab'] = 'Circuit' if (('guide' in pages or INBODY) and 'wiring' in pages) else 'Wiring'
    if INBODY:
        keep['guidetab'] = 'Mechanics tab'
    if extra and not any(k in pages for k in ('guide', 'wiring')):
        keep['code_only'] = True
    wsrc = next((sp for sp in specs if isinstance(sp.get('steps'), list) and sp.get('place') is not None), None) or next((sp.get('circuit') for sp in specs if isinstance(sp.get('circuit'), dict)), None)
    if isinstance(wsrc, dict):
        keep['wiring_text'] = ' | '.join('%s: %s' % (s.get('title', ''), s.get('text', '')) for s in (wsrc.get('steps') or []) if isinstance(s, dict) and s.get('wires'))[:6000]
    keep['board'] = board or 'pi-zero-2w'
    wk = next((sp.get('wokwi') or (sp.get('circuit') or {}).get('wokwi') for sp in specs if isinstance(sp, dict) and (sp.get('wokwi') or isinstance(sp.get('circuit'), dict) and sp['circuit'].get('wokwi'))), None)
    if wk:
        keep['wokwi'] = wk
    keep['parts'] = [p.get('name') for p in (src.get('parts') or []) if isinstance(p, dict)]
    det = detect_modules(specs)
    keep['mods'] = [{'id': m['id'], 'name': m['name'], 'steps': m.get('steps') or []} for m in det['mods'] if m.get('steps')]
    keep['use_steps'] = det['use_steps']
    tpl = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'code-template.html')
    with open(tpl, encoding='utf-8') as f:
        page = f.read()
    page = page.replace('__TITLE__', html.escape(title)).replace('__SPEC__', json.dumps(keep, ensure_ascii=False).replace('<', '\\u003c'))
    import tempfile
    fd, out = tempfile.mkstemp(suffix='.html', prefix='code-')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(page)
    return out


_MODS = None


def load_modules():
    global _MODS
    import json
    if _MODS is None:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'modules.json')
        with open(p, encoding='utf-8') as fh:
            _MODS = json.load(fh)
    return _MODS


def detect_modules(specs):
    """Which feature modules a build needs, worked out from its parts and code.
    Returns {'mods': [module dicts], 'need': [things to have], 'first': [(line, how)], 'uncovered': [part names], 'use_steps': [custom steps]}."""
    import re
    lib = load_modules()
    def circ(sp):
        c = sp.get('circuit')
        return c if isinstance(c, dict) else {}
    names, ptext, code, steptext, board, off, on, custom = [], [], '', [], '', set(), set(), []
    for sp in specs:
        board = board or str(sp.get('board') or circ(sp).get('board') or '')
        for src in (sp, circ(sp)):
            for p in src.get('parts') or []:
                if isinstance(p, dict):
                    nm = str(p.get('name') or '')
                    if nm and nm not in names:
                        names.append(nm)
                    o0 = (p.get('options') or [{}])[0] if isinstance(p.get('options'), list) and p.get('options') else {}
                    ptext.append(' '.join(str(x or '') for x in (nm, p.get('why'), p.get('check'), p.get('note'), o0.get('note') if isinstance(o0, dict) else '')))
                elif isinstance(p, str):
                    names.append(p); ptext.append(p)
            for st in src.get('steps') or []:
                if isinstance(st, dict):
                    steptext.append(str(st.get('text') or ''))
            if isinstance(src.get('code'), str) and len(src['code']) > len(code):
                code = src['code']
            m = src.get('modules')
            if isinstance(m, dict):
                off.update(str(x) for x in (m.get('off') or [])); on.update(str(x) for x in (m.get('on') or []))
            for u in (src.get('use_steps') or []):
                if isinstance(u, dict) and u.get('title') and u.get('text') and u not in custom:
                    custom.append(u)
    pt = ' | '.join(ptext)
    is_pico = board.startswith('pico') or (not board and bool(re.search(r'\bpico\b', pt, re.I)))
    is_pi = (not is_pico) and (board.startswith('pi-') or (not board and 'raspberry pi' in pt.lower()))
    kind = 'pi' if is_pi else 'pico' if is_pico else 'esp32' if 'esp32' in (board + pt).lower() else 'arduino'
    mods, covered = [], set()
    for m in lib['modules']:
        if m['id'] in off:
            continue
        hit = m['id'] in on or (bool(m.get('always')) and (not m.get('boards') or kind in m['boards']))
        if not hit and m.get('boards') and kind not in m['boards']:
            continue
        if not hit and m.get('parts') and re.search(m['parts'], pt, re.I):
            hit = True
        if not hit and m.get('code') and code and re.search(m['code'], code):
            hit = True
        if hit:
            mods.append(m)
        if m.get('parts'):
            covered.update(n for n in names if re.search(m['parts'], n, re.I))
    ids = set(m['id'] for m in mods)
    if 'esp_bt' in ids or 'ble' in ids:   # one way of talking to the phone, not two
        mods = [m for m in mods if m['id'] != 'bt_classic' or re.search(r'HC-?0[56]', pt, re.I)]
    need, first = [], []
    for m in mods:
        for n in m.get('need') or []:
            if n not in need:
                need.append(n)
        if m.get('first'):
            first.append((m['first'], m.get('how') or ''))
    alltext = pt + ' | ' + ' | '.join(steptext)
    for label, rx in lib.get('tools') or []:
        if re.search(rx, alltext, re.I) and label not in need:
            need.append(label)
    uncovered = []
    for n in names:
        if n not in covered and not re.search(lib.get('basic') or '^$', n, re.I) and n not in uncovered:
            uncovered.append(n)
    return {'mods': mods, 'need': need, 'first': first, 'uncovered': uncovered, 'use_steps': custom, 'kind': kind}


def difficulty(pages):
    """How hard the build is for someone new to this: (level, reasons, tip). A spec's own "difficulty" wins."""
    import re
    specs = [page_spec(p) for k, p in pages.items() if k not in ('mech', 'toy')]
    for sp in specs:
        d = sp.get('difficulty')
        if isinstance(d, str) and d.strip().lower() in ('easy', 'medium', 'hard'):
            d = {'level': d}
        if isinstance(d, dict) and str(d.get('level', '')).strip().lower() in ('easy', 'medium', 'hard'):
            lvl = d['level'].strip().capitalize()
            why = d.get('why') or []
            return lvl, ([why] if isinstance(why, str) else [str(w) for w in why]), TIPS[lvl]
    def circ(sp):
        c = sp.get('circuit')
        return c if isinstance(c, dict) else {}
    board = ''
    for sp in specs:
        board = board or str(sp.get('board') or circ(sp).get('board') or '')
    parts, wires, code = [], 0, ''
    for sp in specs:
        for src in (sp, circ(sp)):
            for p in src.get('parts') or []:
                if isinstance(p, dict):
                    parts.append(' '.join(str(p.get(k) or '') for k in ('name', 'check')))
                elif isinstance(p, str):
                    parts.append(p)
            n = sum(1 for st in (src.get('steps') or []) if isinstance(st, dict) and st.get('wires'))
            wires = max(wires, n)
        if isinstance(sp.get('code'), str):
            code = code or sp['code']
    names = ' | '.join(parts).lower()
    is_pico = board.startswith('pico') or (not board and bool(re.search(r'\bpico\b', names)))
    is_pi = (not is_pico) and (board.startswith('pi-') or 'raspberry pi' in names)
    is_esp = (not is_pico) and ('esp32' in board or 'esp32' in names)
    if not board and not is_pi and not is_esp and not is_pico and 'arduino' not in names:
        is_pi = bool(code) and not re.search(r'void\s+setup\s*\(', code)
    score, why = 0, []
    if is_pi:
        score += 2; why.append('Raspberry Pi: you set up a memory card and type commands to install the software.')
    elif is_esp:
        score += 1; why.append('ESP32: one extra setup step in the Arduino app.')
    elif is_pico:
        score += 1; why.append('Pico: one extra setup step in the Arduino app, and a button to hold for the first upload.')
    else:
        why.append('Arduino: no operating system to set up; you plug it in and upload.')
    if re.search(r'microphone|\bmic\b|i2s|max98357|inmp441|usb audio|sound card', names):
        score += 1; why.append('Sound: getting the speaker and microphone settings right takes some care.')
    if any(sp.get('servos') and sp.get('body') for sp in specs):
        score += 1; why.append('Toy body: fitting everything inside it is the fiddliest stage.')
    if wires > 14:
        score += 1; why.append('%d wires to place, so more chances for one to be off by a hole.' % wires)
    elif wires:
        why.append('%d wires to place.' % wires)
    det = detect_modules(specs)
    extra = 0
    for m in det['mods']:
        if m.get('level') and m.get('why') and m['why'] not in why:
            extra += int(m['level']); why.append(m['why'])
    score += min(2, extra)   # features add up, but never more than two steps on their own
    if re.search(r'WiFi\.begin|wifi\.connect|network\.WLAN', code):
        score += 1; why.append('Wi-Fi: you type your network name and password into the code.')
    mech = page_spec(pages['mech']) if 'mech' in pages else {}
    if mech.get('prints'):
        n = sum(int(p.get('n') or 1) for p in mech['prints'] if p.get('file') != 'coupon.stl')
        j = len(mech.get('joints') or [])
        score += 2 if j >= 4 else 1
        why.append('Moving parts: %d printed part%s (or a ready-made kit) and %d servo joint%s to put together with small screws.' % (n, '' if n == 1 else 's', j, '' if j == 1 else 's'))
    lvl = 'Easy' if score <= 1 else 'Medium' if score <= 3 else 'Hard'
    return lvl, why, TIPS[lvl]


TIPS = {'Easy': 'A good first build.',
        'Medium': 'Fine as a first build if you go slowly: the Code tab walks through every step, and Check my wiring catches wrong wires.',
        'Hard': 'Not ideal as a very first build. If you are new to this, build an Easy one first, or have someone who has used a Raspberry Pi nearby.'}


BOARD_NAMES = {'pi-zero-2w': 'Raspberry Pi Zero 2 W', 'esp32-devkit': 'ESP32 DevKit', 'arduino-nano': 'Arduino Nano', 'arduino-uno': 'Arduino Uno',
               'arduino-uno-r4': 'Arduino UNO R4', 'pico-w': 'Raspberry Pi Pico W or Pico 2 W', 'esp32-s3': 'ESP32-S3', 'xiao-esp32c3': 'XIAO ESP32C3',
               'lolin-s2-mini': 'LOLIN S2 Mini', 'nano-shield': 'Arduino Nano on a Nano I/O shield'}


PROOF = None    # {'level', 'why'}: how proven the build is, shown on the Start tab
INBODY = False  # the Mechanics tab wires the build inside the author's model (the wiring page is a look-up)
SOURCE = None   # the existing project this build follows, when there is one: {'url', 'title', 'author', 'licence', 'licence_url', 'terms'}


def source_from(args):
    """The credit for a build that follows someone's published project. Returns (source or None, error or '')."""
    url = (getattr(args, 'source_url', None) or '').strip()
    if not url:
        return None, ''
    if not re.match(r'^https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/[^\s<>"\']*)?$', url) or len(url) > 300:
        return None, 'NOT BUILT: --source-url must be one plain https:// web address of the project page (no spaces, at most 300 characters).'
    clean = lambda t, n: re.sub(r'[\x00-\x1f<>]', ' ', str(t or '')).strip()[:n]
    lurl = (getattr(args, 'source_licence_url', None) or '').strip()
    if lurl and (not re.match(r'^https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/[^\s<>"\']*)?$', lurl) or len(lurl) > 300):
        return None, 'NOT BUILT: --source-licence-url must be one plain https:// address (the author\'s own LICENSE file), or leave it out.'
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'mechanical-build', 'scripts'))
    from licences import credit_notes, licence_info
    author = clean(getattr(args, 'source_author', ''), 60)
    info = licence_info(getattr(args, 'source_licence', '') or '', lurl)
    return {'url': url, 'title': clean(getattr(args, 'source_title', ''), 120) or 'the original project', 'author': author,
            'licence': info['name'], 'licence_url': info['url'], 'terms': credit_notes(info, author) if info['name'] else []}, ''


def make_start_page(pages, title, extra, out, first=None):
    """start.html: one simple path for a first-timer (get the parts, a quick win with the board, build, code, switch on), with ticks kept on the device."""
    import json
    specs = [page_spec(pages[k]) for k in ('guide', 'wiring') if k in pages] + ([extra] if extra else [])
    sp = next((s for s in specs if s.get('parts')), specs[0] if specs else {})
    circ = sp.get('circuit') if isinstance(sp.get('circuit'), dict) else {}
    board = sp.get('board') or circ.get('board') or 'pi-zero-2w'
    parts = [{'name': str(p.get('name')), 'buy': p.get('buy') is not False} for p in (sp.get('parts') or []) if isinstance(p, dict) and p.get('name')]
    parts = [dict(name=p['name'], **({'buy': False} if not p['buy'] else {})) for p in parts]
    ids = list(pages.keys()) + (['code'] if extra and 'code' not in pages else [])
    if not any(k in pages for k in ('guide', 'wiring')) and 'code' not in ids:
        return None   # a hub with only a preview or printable parts has no path to follow
    data = {'title': title, 'tabs': ids, 'parts': parts, 'board': sp.get('board_name') or BOARD_NAMES.get(board, 'board'),
            'pi': str(board).startswith('pi-zero') or str(board) == 'pi', 'ask': 'guide' in pages or 'wiring' in pages,
            'staged': 'guide' in pages and any(page_spec(pages['guide']).get(k) for k in ('circuit', 'bench_url', 'servos')), 'first': [str(x) for x in (first or [])][:4]}
    if SOURCE:
        data['source'] = SOURCE
    if INBODY:
        data['inbody'] = True
    if PROOF:
        data['proof'] = dict(PROOF, sim=any(isinstance(x, dict) and (x.get('wokwi') or isinstance(x.get('circuit'), dict) and x['circuit'].get('wokwi')) for x in specs))
    if board not in BOARD_NAMES:
        print('UNKNOWN BOARD %r in the spec: the Start and Code tabs will use generic wording. Use one of: %s.' % (board, ', '.join(BOARD_NAMES)))
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        tpl = open(os.path.join(here, '..', 'assets', 'start-template.html'), encoding='utf-8').read()
    except Exception:
        return None
    with open(out, 'w', encoding='utf-8') as f:
        f.write(tpl.replace('__DATA__', json.dumps(data).replace('<', '\\u003c')))
    return out


def tid_ok(path):
    return os.path.basename(path) not in ('code.html', 'mech.html')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out')
    ap.add_argument('--title', required=True)
    for tid, _, _ in TABS:
        ap.add_argument('--' + tid)
    ap.add_argument('--code-only', dest='code_only', help='a JSON spec with only code (a board with nothing to wire, such as one with a built-in screen)')
    ap.add_argument('--mech-wires', dest='mech_wires', action='store_true', help='the Mechanics tab wires the build inside the author\'s model, so the wiring page becomes a look-up tab')
    ap.add_argument('--source-url', dest='source_url', help='the https address of the published project this build follows (shown as a credit on the Start tab)')
    ap.add_argument('--source-title', dest='source_title', help='that project\'s title')
    ap.add_argument('--source-author', dest='source_author', help='its author\'s name or user name, as shown on the page')
    ap.add_argument('--proof', choices=['author', 'toy', 'kit', 'wiring', 'experimental'], help='how proven the build is (build_all.py works it out)')
    ap.add_argument('--proof-why', dest='proof_why', default='[]', help='JSON list: why it is experimental')
    ap.add_argument('--proof-placed', dest='proof_placed', action='store_true', help='parts are placed on a body from its listed size (on-board guide)')
    ap.add_argument('--proof-changed', dest='proof_changed', default='[]', help='JSON list: what differs from the author\'s build')
    ap.add_argument('--source-licence', dest='source_licence', help='the licence the project states (e.g. "CC BY-SA 4.0", "MIT", "GPL v3"); shown with a link to its text')
    ap.add_argument('--source-licence-url', dest='source_licence_url', help='https address of the author\'s own LICENSE file, when there is one (otherwise the standard text is linked)')
    a = ap.parse_args()
    global PROOF
    if a.proof:
        try:
            w = __import__('json').loads(a.proof_why or '[]')
        except ValueError:
            w = []
        try:
            ch = __import__('json').loads(a.proof_changed or '[]')
        except ValueError:
            ch = []
        clean = lambda v: [re.sub(r'[\x00-\x1f<>]', ' ', str(x))[:160] for x in (v if isinstance(v, list) else [])][:6]
        PROOF = {'level': a.proof, 'why': clean(w), 'changed': clean(ch), 'placed': bool(a.proof_placed)}
    global SOURCE
    SOURCE, src_err = source_from(a)
    if src_err:
        print(src_err)
        return 1
    extra = None
    if a.code_only:
        import json as _j
        try:
            extra = _j.load(open(a.code_only, encoding='utf-8'))
        except Exception as e:
            print('NOT BUILT: could not read %s: %s' % (a.code_only, e)); return 1
        if not (isinstance(extra.get('code'), str) and extra['code'].strip()):
            print('NOT BUILT: the code-only spec needs "code".'); return 1
    tabs = []
    for tid, label, hint in TABS:
        src = getattr(a, tid)
        if not src:
            continue
        if not os.path.isfile(src):
            print('NOT BUILT: %s page %r does not exist.' % (tid, src))
            return 1
        with open(src, encoding='utf-8', errors='replace') as f:
            head = f.read(400).lstrip().lower()
        if not head.startswith('<!doctype html') and not head.startswith('<html'):
            print('NOT BUILT: %s page %r is not an HTML page.' % (tid, src))
            return 1
        if tid == 'preview' and page_spec(src).get('kind') == 'mech-finished':
            hint = 'The finished build, made of the real printed parts, servos and screws, moving. Pause at any moment.'
        tabs.append((tid, label, hint, src))
    if not tabs and not extra:
        print('NOT BUILT: give at least one page (--guide, --preview, --wiring or --parts).')
        return 1
    global INBODY
    INBODY = bool(a.mech_wires and any(t[0] == 'mech' for t in tabs) and any(t[0] == 'wiring' for t in tabs))
    code_page = make_code_page(dict((t, s) for t, _, _, s in tabs), a.title, extra)
    if code_page:
        tabs = [t for t in tabs if t[0] != 'code']
        at = next((i + 1 for k in ('wiring', 'guide', 'preview') for i, t in enumerate(tabs) if t[0] == k), 0)   # build order: guide, wiring, code, preview
        tabs.insert(at, ('code', 'Code', dict((t, h) for t, _, h in TABS)['code'], code_page))
    # A build with a Build guide wires the circuit there (its table test), so the wiring page becomes a look-up tab, last in the row
    ref = any(t[0] == 'guide' for t in tabs) and any(t[0] == 'wiring' for t in tabs)
    ref_text = 'You wire this build in the Build guide. Use this page to look up a connection.'
    if not ref and a.mech_wires and any(t[0] == 'mech' for t in tabs) and any(t[0] == 'wiring' for t in tabs):
        # a published project whose author's 3D model holds the electronics: the wires are drawn inside the robot, in the author's order
        ref = True
        ref_text = 'You wire this build inside the robot, on the Mechanics tab. Use this page to look up a connection, shop for the parts or check your wiring with a photo.'
        tabs = [(t, l, 'The author\'s robot, put together step by step in the author\'s order, with every wire drawn inside it. Then watch it move.' if t == 'mech' else h, sx) for t, l, h, sx in tabs]
        w = [t for t in tabs if t[0] == 'wiring'][0]
        m = [t for t in tabs if t[0] == 'mech'][0]
        tabs = [t for t in tabs if t[0] not in ('wiring', 'mech')]
        tabs.insert(0, m)                                   # build order: the robot (with its wires), then the code, then see it move
        tabs += [('wiring', 'Circuit', 'Look-up page: every connection, the parts list and the photo check. You wire the build inside the robot on the Mechanics tab.', w[3])]
    elif ref:
        w = [t for t in tabs if t[0] == 'wiring'][0]
        tabs = [t for t in tabs if t[0] != 'wiring'] + [('wiring', 'Circuit', 'Look-up page: the schematic and every wire. You wire the build in the Build guide.', w[3])]
    os.makedirs(a.out, exist_ok=True)
    det0 = detect_modules([page_spec(sx) for _, _, _, sx in tabs if sx.endswith('.html') and tid_ok(sx)] + ([extra] if extra else []))
    start = make_start_page(dict((t, s) for t, _, _, s in tabs), a.title, extra, os.path.join(a.out, 'start.html'), [x[0] for x in det0['first']])
    if start:
        tabs.insert(0, ('start', 'Start', 'Your path from parts to a working build, with a tick for each stop.', start))
    for tid, _, _, src in tabs:
        dst = os.path.join(a.out, tid + '.html')
        if os.path.abspath(src) != os.path.abspath(dst):
            shutil.copyfile(src, dst)
    import json
    data = json.dumps([dict({'id': t, 'label': l, 'hint': h}, **({'ref': ref_text} if (ref and t == 'wiring') else {})) for t, l, h, _ in tabs]).replace('<', '\\u003c')
    ICONS = {'guide': '<path d="M4 5h11a3 3 0 0 1 3 3v11H7a3 3 0 0 1-3-3z"/><path d="M8 9h6M8 13h6"/>',
             'preview': '<circle cx="12" cy="12" r="9"/><path d="M10 8.5v7l6-3.5z"/>',
             'wiring': '<path d="M4 7h6l4 10h6"/><circle cx="4" cy="7" r="1.6"/><circle cx="20" cy="17" r="1.6"/>',
             'parts': '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M12 12l8-4.5M12 12v9M12 12L4 7.5"/>',
             'code': '<path d="M8 8l-4 4 4 4M16 8l4 4-4 4M13.5 6l-3 12"/>',
             'start': '<path d="M5 21V4"/><path d="M5 4h11l-2 4 2 4H5"/>',
             'toy': '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-2.4z"/>',
             'mech': '<circle cx="12" cy="12" r="3.2"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1"/>'}
    def icon(t):
        return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>' % ICONS.get(t, '')
    SHORT = {'start': 'Start', 'toy': 'Toy', 'guide': 'Guide', 'mech': 'Mech', 'code': 'Code', 'preview': 'Preview', 'parts': '3D', 'wiring': 'Circuit' if ref else 'Wiring'}
    if len(tabs) >= 6:
        SHORT['preview'] = 'View'      # six or seven tabs on a phone: the short names must all fit
    buttons = ''.join('<button role="tab" type="button" data-id="%s" aria-selected="false" aria-label="%s">%s<span data-s="%s">%s</span></button>' % (t, html.escape(l), icon(t), html.escape(SHORT.get(t, l)), html.escape(l)) for t, l, _, _ in tabs)
    title = html.escape(a.title)
    lvl, why, tip = difficulty(dict((t, s) for t, _, _, s in tabs))
    level = '<button type="button" id="lvl" class="%s" aria-expanded="false" aria-controls="lvlwhy" title="How hard is this build?">%s</button>' % (lvl.lower(), lvl)
    det = detect_modules([page_spec(sx) for _, _, _, sx in tabs if sx.endswith('.html') and tid_ok(sx)] + ([extra] if extra else []))
    extra = ''
    if det['need']:
        extra += '<b>You also need:</b><ul>%s</ul>' % ''.join('<li>%s</li>' % html.escape(n) for n in det['need'])
    if det['first']:
        extra += '<b>Know before you start:</b><ul>%s</ul>' % ''.join('<li>%s%s</li>' % (html.escape(t), ('<details><summary>How</summary>%s</details>' % html.escape(h)) if h else '') for t, h in det['first'])
    levelwhy = '<div id="lvlwhy" hidden><b>%s build.</b> %s<ul>%s</ul>%s</div>' % (lvl, html.escape(tip), ''.join('<li>%s</li>' % html.escape(w) for w in why), extra)
    level = level.replace('>%s</button>' % lvl, '>%s%s</button>' % (lvl, ' \u00b7 read first' if det['first'] else ''))
    page = PAGE.replace('__LEVELWHY__', levelwhy).replace('__LEVEL__', level).replace('__TITLE__', title).replace('__TABS__', buttons).replace('__DATA__', data).replace('__NAVCLASS__', (' class="many six"' if len(tabs) >= 6 else ' class="many"') if len(tabs) >= 4 else '')
    with open(os.path.join(a.out, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page)
    print('LEVEL: %s (%s)' % (lvl, ' '.join(why)))
    print('MODULES: %s' % (', '.join(m['id'] for m in det['mods']) or 'none') + ('; custom steps: %d' % len(det['use_steps']) if det['use_steps'] else ''))
    if det['need']:
        print('ALSO NEEDED: ' + '; '.join(det['need']))
    if det['uncovered']:
        print('NO MODULE FOR: %s. If using any of these needs setup, an app, calibration or care that the guide does not already explain, add "use_steps" to the spec (see build-anything SKILL.md, Modules) and build again.' % '; '.join(det['uncovered']))
    print('BUILT %s with tabs: %s. Publish the folder as one artifact: %s.' % (
        os.path.join(a.out, 'index.html'), ', '.join(l for _, l, _, _ in tabs),
        ', '.join(['index.html'] + [t + '.html' for t, _, _, _ in tabs])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
