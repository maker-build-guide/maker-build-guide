#!/usr/bin/env python3
"""Read a schematic file into a plain parts-and-connections list.

Usage: python3 read_schematic.py <file> [out.json]

Reads:
  - KiCad netlist export (.net, the S-expression "(export ...)" format): parts and every connection.
  - SPICE netlists (.cir, .net, .sp, .spice, or LTspice "View > SPICE Netlist" text): parts and every connection.
  - KiCad schematic (.kicad_sch): parts and values only. Connections need a netlist export.
  - LTspice schematic (.asc): parts and values only. Connections need the SPICE netlist text.

Prints a numbered check list the person can confirm ("R1 220 ohm resistor: pin 1 to D13, pin 2 to LED1 pin A")
and writes JSON {"source", "parts": [{"ref", "kind", "value", "pins": {pin: net}}], "nets": {net: ["REF.pin"]},
"connections_known": bool, "notes": [...]}.
"""
import json, os, re, sys

KINDS = [(r'^R', 'resistor'), (r'^C', 'capacitor'), (r'^L', 'inductor'), (r'^D', 'diode'), (r'^LED', 'LED'),
         (r'^Q', 'transistor'), (r'^U|^IC|^X', 'chip or module'), (r'^SW|^S\d', 'switch or button'), (r'^J|^P|^CN|^CONN', 'connector'),
         (r'^BT|^B\d', 'battery'), (r'^M\d|^MOT', 'motor'), (r'^K', 'relay'), (r'^Y', 'crystal'), (r'^F', 'fuse'),
         (r'^LS|^SP|^BZ', 'speaker or buzzer'), (r'^V', 'voltage source'), (r'^I', 'current source'), (r'^A\d', 'board')]


def kind_of(ref, value='', lib=''):
    txt = ('%s %s' % (value, lib)).lower()
    if re.search(r'\bled\b', txt):
        return 'LED'
    if re.search(r'arduino|esp32|pico|raspberry|nano|uno', txt):
        return 'board'
    for rx, k in KINDS:
        if re.match(rx, ref, re.I):
            return k
    return 'part'


def sexp(text):
    """Tiny S-expression reader: lists, quoted strings, bare atoms."""
    toks = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+', text)
    stack, cur = [], []
    for t in toks:
        if t == '(':
            stack.append(cur); cur = []
        elif t == ')':
            done = cur; cur = stack.pop(); cur.append(done)
        else:
            cur.append(t[1:-1].replace('\\"', '"') if t.startswith('"') else t)
    return cur


def find(node, name):
    out = []
    if isinstance(node, list):
        if node and node[0] == name:
            out.append(node)
        for c in node:
            out.extend(find(c, name))
    return out


def field(node, name):
    for c in node:
        if isinstance(c, list) and c and c[0] == name and len(c) > 1:
            return c[1]
    return ''


def kicad_net(text):
    root = sexp(text)
    parts, nets = {}, {}
    for comp in find(root, 'comp'):
        ref = field(comp, 'ref')
        if not ref:
            continue
        lib = ' '.join(field(l, 'part') + ' ' + field(l, 'lib') for l in find(comp, 'libsource'))
        parts[ref] = {'ref': ref, 'value': field(comp, 'value'), 'kind': kind_of(ref, field(comp, 'value'), lib), 'pins': {}}
    for net in find(root, 'net'):
        name = field(net, 'name') or ('net' + field(net, 'code'))
        for node in find(net, 'node'):
            ref, pin = field(node, 'ref'), field(node, 'pin')
            fn = field(node, 'pinfunction')
            label = '%s%s' % (pin, (' (%s)' % fn) if fn and fn != pin else '')
            parts.setdefault(ref, {'ref': ref, 'value': '', 'kind': kind_of(ref), 'pins': {}})['pins'][label] = name
            nets.setdefault(name, []).append('%s.%s' % (ref, label))
    return parts, nets, True, []


def spice(text):
    parts, nets, notes = {}, {}, []
    lines, buf = [], ''
    for raw in text.splitlines():
        s = raw.strip()
        if not s or s.startswith('*') or s.startswith(';'):
            continue
        if s.startswith('+'):
            buf += ' ' + s[1:]; continue
        if buf:
            lines.append(buf)
        buf = s
    if buf:
        lines.append(buf)
    npins = {'R': 2, 'C': 2, 'L': 2, 'D': 2, 'V': 2, 'I': 2, 'Q': 3, 'J': 3, 'M': 4, 'S': 4, 'K': 0}
    for s in lines:
        if s.startswith('.'):
            continue
        tok = s.split()
        ref = tok[0]
        letter = ref[0].upper()
        if letter == 'X':   # subcircuit: X1 n1 n2 ... SUBNAME [params]
            body = [t for t in tok[1:] if '=' not in t]
            nodes, value = body[:-1], body[-1] if body else ''
        elif letter in npins and npins[letter]:
            n = npins[letter]
            nodes, value = tok[1:1 + n], ' '.join(tok[1 + n:])
        else:
            notes.append('Line not read: %s' % s[:60]); continue
        node_names = {'R': ['1', '2'], 'C': ['+', '-'], 'D': ['A (anode)', 'K (cathode)'], 'Q': ['C', 'B', 'E'], 'M': ['D', 'G', 'S', 'B'],
                      'V': ['+', '-'], 'I': ['+', '-'], 'L': ['1', '2']}.get(letter) or [str(i + 1) for i in range(len(nodes))]
        p = {'ref': ref, 'value': value, 'kind': kind_of(ref, value), 'pins': {}}
        for i, nd in enumerate(nodes):
            nd = 'GND' if nd in ('0', 'gnd', 'GND') else nd
            pn = node_names[i] if i < len(node_names) else str(i + 1)
            p['pins'][pn] = nd
            nets.setdefault(nd, []).append('%s.%s' % (ref, pn))
        parts[ref] = p
    return parts, nets, True, notes


def kicad_sch(text):
    root = sexp(text)
    parts = {}
    for sym in find(root, 'symbol'):
        if not field(sym, 'lib_id'):
            continue
        props = {c[1]: c[2] for c in sym if isinstance(c, list) and c and c[0] == 'property' and len(c) > 2}
        ref = props.get('Reference', '')
        if not ref or ref.startswith('#'):
            continue
        parts[ref] = {'ref': ref, 'value': props.get('Value', ''), 'kind': kind_of(ref, props.get('Value', ''), field(sym, 'lib_id')), 'pins': {}}
    labels = sorted(set(l[1] for n in ('label', 'global_label', 'hierarchical_label') for l in find(root, n) if len(l) > 1))
    notes = ['This file gives the parts but not reliably which pins connect. In KiCad, choose File > Export > Netlist (KiCad format) and send that .net file, or send a clear photo of the schematic.']
    if labels:
        notes.append('Net labels in the drawing: %s.' % ', '.join(labels[:30]))
    return parts, {}, False, notes


def ltspice_asc(text):
    parts, cur = {}, None
    for s in text.splitlines():
        t = s.split()
        if not t:
            continue
        if t[0] == 'SYMBOL' and len(t) > 1:
            cur = {'lib': t[1], 'ref': '', 'value': ''}
        elif t[0] == 'SYMATTR' and cur is not None and len(t) > 2:
            if t[1] == 'InstName':
                cur['ref'] = t[2]
            elif t[1] == 'Value':
                cur['value'] = ' '.join(t[2:])
            if cur['ref']:
                parts[cur['ref']] = {'ref': cur['ref'], 'value': cur['value'], 'kind': kind_of(cur['ref'], cur['value'], cur['lib']), 'pins': {}}
    notes = ['This file gives the parts but not which pins connect. In LTspice, open View > SPICE Netlist, copy all of its text into a .txt or .cir file and send that, or send a clear photo of the schematic.']
    return parts, {}, False, notes


def read(path):
    raw = open(path, 'rb').read()
    for enc in ('utf-8', 'utf-16', 'latin-1'):
        try:
            text = raw.decode(enc); break
        except UnicodeDecodeError:
            continue
    ext = os.path.splitext(path)[1].lower()
    head = text.lstrip()[:200]
    if ext == '.kicad_sch' or head.startswith('(kicad_sch'):
        return kicad_sch(text)
    if head.startswith('(export'):
        return kicad_net(text)
    if ext == '.asc' or head.startswith('Version 4') and 'SHEET' in text[:400]:
        return ltspice_asc(text)
    return spice(text)


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    path = sys.argv[1]
    parts, nets, known, notes = read(path)
    if not parts:
        print('NOTHING READ: no parts found in %s. Ask for a KiCad netlist export, an LTspice SPICE netlist, or a clear photo.' % os.path.basename(path))
        sys.exit(2)
    print('READ %d parts and %d connections from %s' % (len(parts), len(nets), os.path.basename(path)))
    for i, (ref, p) in enumerate(sorted(parts.items(), key=lambda kv: (re.sub(r'\d+', '', kv[0]), int((re.findall(r'\d+', kv[0]) or ['0'])[0]))), 1):
        line = '%d. %s: %s%s' % (i, ref, p['kind'], (' ' + p['value']) if p['value'] else '')
        if p['pins']:
            line += ': ' + '; '.join('pin %s to %s' % (pn, ', '.join(m for m in nets.get(nt, []) if not m.startswith(ref + '.')) or nt) for pn, nt in p['pins'].items())
        print(line)
    for n in notes:
        print('NOTE: ' + n)
    out = {'source': os.path.basename(path), 'parts': list(parts.values()), 'nets': nets, 'connections_known': known, 'notes': notes}
    if len(sys.argv) > 2:
        json.dump(out, open(sys.argv[2], 'w'), indent=1)
        print('WROTE ' + sys.argv[2])


if __name__ == '__main__':
    main()
