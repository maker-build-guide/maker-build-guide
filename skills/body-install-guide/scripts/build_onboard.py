#!/usr/bin/env python3
"""Build the on-board install guide: everything rides inside the body (robot cars, rovers, carts).

Usage:  python3 build_onboard.py spec.json out.html

The circuit is a bench-wiring spec (the same one the bench guide uses). Stage 1 wires and tests it on
the table, laid out the way it will sit on the vehicle's deck. Stage 2 unplugs the off-board parts,
fits motors, wheels, battery and deck into the chassis, plugs them back in and closes the body.
The script checks the circuit, works out where every part goes, runs the fit check and writes the page.
"""
import json
import math
import re
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'bench-wiring-guide', 'scripts'))
from build_guide import check as check_circuit, part_info, LABEL, LAST, load_spec, mains_hits, MAINS_MSG, run_safely, device_joins, jumper_ends, pi_pin1, role_colours  # noqa: E402
from boards import BOARDS, DEFAULT_BOARD  # noqa: E402
import looks  # noqa: E402

MOTOR_LEN, MOTOR_H, MOTOR_D = 55.0, 22.0, 22.0   # TT gear motor body, axle along its length
PLATE = 3.0            # chassis floor and deck plate thickness
DECK_TALL = 32.0       # breadboard, modules and jumper plugs above the deck plate
SLOTS = ('wheel-left', 'wheel-right', 'floor', 'front', 'rear', 'deck-front', 'deck-rear')


# ---- parts on the breadboard that the person must see, touch or point outward: they go on a panel of the case, on short jumper leads
PANEL_FACES = ('lid', 'front', 'back', 'left', 'right', 'outside')
# look -> (what it needs, the hole to make, how it is held)
def bracket_parts(panels, pid, shell_on, circuit, spec):
    """The small brackets and screws that hold sensors in place: nothing on a build is held by hot glue."""
    have = ' | '.join(str(q.get('name') or '') for q in (circuit.get('parts') or []) + list(spec.get('extra_parts') or []) if isinstance(q, dict)).lower()
    kinds = [kd for k_, kd, _, _ in panels if pid.get(k_, {}).get('col') is not None]
    out = []
    if not shell_on:
        if 'hcsr04' in kinds and 'bracket' not in have and 'holder' not in have:
            out.append({'name': 'HC-SR04 mounting bracket', 'where': 'Deck front', 'why': 'Holds the distance sensor upright at the front, facing forward.',
                        'buy': 'HC-SR04 ultrasonic sensor mounting bracket', 'check': 'Many robot chassis kits already include one. It needs two M3 screws and nuts to fix it to the deck.'})
        if any(kd in ('tof', 'irobs', 'pir') for kd in kinds) and 'right-angle bracket' not in have:
            out.append({'name': 'Small right-angle brackets with M3 screws and nuts', 'where': 'Deck edge', 'why': 'Hold the sensor upright at the edge of the deck.', 'buy': 'mini L bracket right angle M3 15mm'})
    elif any(kd in ('hcsr04', 'pir') for kd in kinds) and not re.search(r'\bm2\b', have):
        out.append({'name': 'M2 x 10 mm screws and nuts', 'where': 'Case', 'why': 'Hold the sensor board to the case through its corner holes.', 'buy': 'M2 x 10mm screws and nuts'})
    return out


PANEL_NEED = {
    'button': ('reach', 'a 12 mm round hole', 'Use a 12 mm panel-mount push button with two wires in place of the breadboard button: push it through the hole and tighten its nut from inside.'),
    'led': ('see', 'a 5 mm round hole', 'Push a 5 mm LED holder (bezel) into the hole and press the LED into it from inside.'),
    'oled': ('see', 'a 26 x 14 mm window', 'Hold it behind the window with two small screws or a strip of double-sided foam tape at each end.'),
    'tft': ('see', 'a window the size of the screen\'s glass (about 58 x 43 mm for 2.8 inch)', 'Hold it behind the window with four small screws through its corner holes.'),
    'epaper': ('see', 'a window the size of the panel\'s picture (about 67 x 30 mm for 2.9 inch)', 'Hold it behind the window with double-sided foam tape on its board, not on the glass.'),
    'lcd1602': ('see', 'a 72 x 25 mm window', 'Hold it behind the window with four small screws through its corner holes.'),
    'seg7': ('see', 'a window the size of the digits (about 42 x 13 mm)', 'Hold it behind the window with double-sided foam tape.'),
    'matrix': ('see', 'a 33 x 33 mm window', 'Hold it behind the window with double-sided foam tape.'),
    'neopixel': ('see', 'a window or a row of holes over the lights, covered with thin white plastic to soften them', 'Fix it behind the window with strong double-sided mounting tape.'),
    'rc522': ('near', 'no hole (it reads through up to about 3 mm of plastic)', 'Stick it flat against the inside of the lid with double-sided foam tape, so a card tapped on the outside is within 2 cm.'),
    'touch': ('near', 'no hole (it senses through up to about 3 mm of plastic)', 'Stick it flat against the inside with double-sided foam tape.'),
    'pir': ('window', 'a 23 mm round hole for its white dome', 'Push the dome through from inside and hold the board with two small screws and nuts through its mounting holes.'),
    'hcsr04': ('window', 'two 16 mm round holes, 26 mm apart (centre to centre)', 'Push its two round "eyes" through the holes from inside and hold the board with two M2 screws and nuts through its corner holes (drill two 2 mm holes to match).'),
    'tof': ('window', 'a 6 x 4 mm window over its tiny sensor', 'Fix it behind the window, the sensor centred in it, with two small screws through its mounting holes or strong double-sided mounting tape.'),
    'irobs': ('window', 'two 5 mm holes for its two small bulbs', 'Push the bulbs through from inside and hold the board with an M3 screw and nut through its mounting hole.'),
    'ldr': ('window', 'a 5 mm hole over the light sensor', 'Fix it behind the hole with strong double-sided mounting tape.'),
    'sound': ('air', 'a 3 mm hole over the microphone', 'Fix it behind the hole, the microphone centred on it, with strong double-sided mounting tape.'),
    'microphone': ('air', 'a 3 mm hole over the microphone', 'Fix it behind the hole, the microphone centred on it, with strong double-sided mounting tape.'),
    'dht': ('air', 'a few 3 mm air holes beside it', 'Fix it near the holes, away from the board and power parts, which warm the air.'),
    'bmp280': ('air', 'a few 3 mm air holes beside it', 'Fix it near the holes, away from the board and power parts, which warm the air.'),
    'encoder': ('reach', 'a 7 mm round hole', 'Push its shaft through from inside, tighten its nut, and press the knob on.'),
    'pot': ('reach', 'a 7 mm round hole', 'Push its shaft through from inside, tighten its nut, and press the knob on.'),
    'joystick': ('reach', 'a 28 mm round hole', 'Hold the board under the hole with four small screws so the stick pokes through.'),
    'keypad': ('reach', 'a 20 x 2 mm slot for its ribbon cable', 'Stick the keypad on the outside with its own sticky back, ribbon through the slot.'),
    'buzzer': ('air', 'a few 3 mm sound holes over it', 'Fix it just behind the holes with double-sided foam tape.'),
    'soil': ('outside', 'a 10 mm hole (or a notch at the lid edge) for its lead', 'Pass its lead out through the hole and push the sensor into the soil up to the line on it.'),
    'soilcap': ('outside', 'a 10 mm hole (or a notch at the lid edge) for its lead', 'Pass its lead out through the hole and push the sensor into the soil up to the line on it, electronics end up.'),
    'ds18b20': ('outside', 'a 6 mm hole for its lead', 'Pass the probe out through the hole and put its metal tip where it measures.'),
    'water': ('outside', 'a 10 mm hole for its lead', 'Pass its lead out through the hole and fix the sensor where the water is.'),
    'epaperdev': ('see', 'a window the size of the panel\'s picture (about 67 x 30 mm for 2.9 inch)', 'Hold it behind the window with double-sided foam tape on its board, not on the glass.'),
}
PANEL_TYPE = {'button': 'button', 'led': 'led', 'inmp441': 'microphone'}
FORWARD = ('hcsr04', 'tof', 'irobs')


def panel_kind(p):
    t = p.get('type')
    if t in PANEL_TYPE:
        return PANEL_TYPE[t]
    if t == 'device':
        lab = (p.get('label') or '') + ' ' + (p.get('look') or '')
        if re.search(r'e-?paper|e-?ink', lab, re.I):
            return 'epaperdev'
        lk = looks.look_of(p.get('label') or '', p.get('id') or '', p.get('look') or '', p.get('pins') or [])
        return lk if lk in PANEL_NEED and lk not in ('neopixel', 'relay') else ''
    if t != 'module':
        return ''
    lk = looks.look_of(p.get('label') or '', p.get('id') or '', p.get('look') or '', p.get('pins') or [])
    return lk if lk in PANEL_NEED else ''


WALL_RE = re.compile(r'(wall|plug[- ]?in|mains|\bac\b)[ -]?(adapter|supply|charger|plug)|power (adapter|brick)|\b\d+(\.\d+)? ?v\b[^,;]{0,12}\b(adapter|power supply|psu|charger|supply)\b|\bpsu\b|usb (wall )?(charger|adapter|power supply)', re.I)
LINE_RE = re.compile(r'tcrt ?5000|line (sensor|tracking|follow)', re.I)


def is_wall(p):
    """A supply that plugs into the wall socket: it stays outside the case, only its lead comes in."""
    lab = (p.get('label') or '') + ' ' + (p.get('look') or '')
    return p.get('type') == 'device' and p.get('shape') != 'battery' and bool(WALL_RE.search(lab)) and not re.search(r'power ?bank|batter', lab, re.I)


def col_x(n):
    return -50 + (n - 14) * 2.54


def deck_box(place, bank=True, board=DEFAULT_BOARD, usb=True):
    """Footprint of the deck assembly in the guide's table frame, mm: the breadboard with the Pi (or Uno) beside it and its power bank
    (unless it runs from the wall), or the breadboard with an ESP32 or Nano plugged into it, its power bank behind (none when a battery
    feeds the board's VIN, usb False)."""
    last = 10
    for p in place:
        pins, span, _ = part_info(p)
        if span:
            last = max(last, span[1])
    ncol = 30 if last <= 30 else 66
    bb_x1 = -85 + (170 if ncol == 66 else (col_x(ncol) + 4.5 + 85))
    B = BOARDS.get(board) or BOARDS[DEFAULT_BOARD]
    if B['pi']:
        right = max(bb_x1, 12.5)
        bank_x = right + 26
        x0, x1, z0, z1 = -88.0, (bank_x + 22) if bank else (right + 4), -94.0, 28.0
        return {'ncol': ncol, 'bank_x': round(bank_x, 2), 'x0': x0, 'x1': x1, 'z0': z0, 'z1': z1,
                'w': x1 - x0, 'd': z1 - z0, 'cx': (x0 + x1) / 2, 'cz': (z0 + z1) / 2}
    if B['on_bb']:
        # the board's USB end overhangs column 1 (ESP32 7.5 mm, Nano 3.8 mm); its USB plug sticks out about 10 mm more
        end = col_x(1) - (7.5 if board == 'esp32-devkit' else 1.37 if board == 'pico-w' else 3.81)
        x0 = end - (12.0 if usb else 2.0)
        bank_x, bank_z = -62.0, -46.0                     # a small bank lies behind the breadboard's left half
        x1, z0, z1 = bb_x1 + 4, (bank_z - 15) if (bank and usb) else -30.0, 28.0
    elif board == 'lolin-s2-mini':
        # the S2 Mini (34 x 25 mm) lies behind the breadboard's left half, USB-C to the right; a small bank sits just right of it
        bank_x, bank_z = 36.0, -72.0                      # its left end 18 mm past the USB-C plug, room for the cable to bend
        x0, x1, z0, z1 = -88.0, max(bb_x1 + 4, (bank_x + 25) if (bank and usb) else -5.0), -88.0, 28.0
    else:
        # the Uno lies behind the breadboard like the Pi; its USB-B jack and plug reach about x 29
        right = max(bb_x1, 30.0)
        bank_x, bank_z = right + 26, -78.0
        x0, x1, z0, z1 = -88.0, (bank_x + 22) if (bank and usb) else (right + 4), -99.0, 28.0
    return {'ncol': ncol, 'bank_x': round(bank_x, 2), 'bank_z': bank_z, 'x0': round(x0, 2), 'x1': round(x1, 2), 'z0': z0, 'z1': z1,
            'w': round(x1 - x0, 2), 'd': z1 - z0, 'cx': round((x0 + x1) / 2, 2), 'cz': (z0 + z1) / 2}


def size_of(p):
    t = p.get('type')
    if t == 'servo':
        return [32.4, 30.0, 12.2]
    if t == 'speaker':
        return [33.0, 12.0, 33.0]
    s = p.get('size') or []
    if not s and re.search(r'diode|1N ?400|resistor|capacitor', p.get('label') or '', re.I):
        return [10.0, 6.0, 6.0]
    if p.get('shape') == 'motor':
        return [MOTOR_LEN, MOTOR_H, MOTOR_D]
    if p.get('shape') == 'servo':
        return [32.4, 30.0, 12.2]
    return [float(s[0]) if len(s) > 0 else 30.0, float(s[1]) if len(s) > 1 else 12.0, float(s[2]) if len(s) > 2 else 24.0]


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float('inf')


def _txt(v):
    return isinstance(v, str) and v.strip() != ''


def validate(spec):
    """Check the shape of every field, so a mistyped spec gets a clear message instead of a traceback or a broken page."""
    errors = []
    for key in ('title', 'goal'):
        if not _txt(spec.get(key)):
            errors.append('The spec needs "%s" (text).' % key)
    if len(str(spec.get('title') or '')) > 150:
        errors.append('"title" must be 150 characters or fewer (it is the page heading and is read aloud).')
    for key in ('code', 'code_file', 'code_intro', 'code_note'):
        if key in spec and not isinstance(spec[key], str):
            errors.append('"%s" must be text.' % key)
    for key in ('config', 'install'):
        if key in spec and not (isinstance(spec[key], list) and all(isinstance(x, str) for x in spec[key])):
            errors.append('"%s" must be a list of lines.' % key)
    body = spec.get('body')
    if not isinstance(body, dict):
        errors.append('The spec needs "body": {"name": ..., "cavity_mm": [width, length, height], "wheel_mm": ..., ...}.')
        body = {}
    if not _txt(body.get('name')):
        errors.append('The spec needs body.name (text), for example "2WD robot car chassis".')
    cav = body.get('cavity_mm')
    if not (isinstance(cav, list) and len(cav) == 3 and all(_num(v) and 20 <= v <= 600 for v in cav)):
        errors.append('body.cavity_mm must be [width, length, height] inside the body, in mm, each 20 to 600.')
    if 'wheel_mm' in body and not (_num(body['wheel_mm']) and 20 <= body['wheel_mm'] <= 300):
        errors.append('body.wheel_mm must be the wheel diameter in mm, a number from 20 to 300.')
    for key, lo, hi in (('floor_y', 0, 300), ('deck_y', 5, 600)):
        if key in body and not (_num(body[key]) and lo <= body[key] <= hi):
            errors.append('body.%s must be a height in mm from %d to %d.' % (key, lo, hi))
    for key in ('measured', 'shell', 'caster', 'deck_on_top'):
        if key in body and not isinstance(body[key], bool):
            errors.append('body.%s must be true or false.' % key)
    for key in ('why', 'shell_name', 'base_note', 'deck_note', 'first_run', 'word'):
        if key in body and not isinstance(body[key], str):
            errors.append('body.%s must be text.' % key)
    if 'color' in body and not (isinstance(body['color'], str) and re.fullmatch(r'#[0-9a-fA-F]{6}', body['color'])):
        errors.append('body.color must be a 6-digit hex colour such as "#d8362e".')
    if 'power' in body and body['power'] not in ('wall', 'bank'):
        errors.append('body.power must be "wall" (a plugged-in gadget with a USB wall supply) or "bank" (the board\'s own USB power bank, the default). Mains wiring is never designed.')
    for key in ('motion', 'linkages'):
        if key in spec and not (isinstance(spec[key], list) and all(_txt(x) for x in spec[key])):
            errors.append('"%s" must be a list of sentences, one per movement.' % key)
    ep = spec.get('extra_parts')
    if ep is not None and not (isinstance(ep, list) and all(isinstance(x, dict) and _txt(x.get('name')) and all(isinstance(x.get(k, ''), str) for k in ('where', 'why')) for x in ep)):
        errors.append('"extra_parts" must be a list of {"name": "...", "where": "...", "why": "..."}.')
    ec = spec.get('extra_checks')
    if ec is not None and not (isinstance(ec, list) and all(isinstance(c, dict) and c.get('status') in ('pass', 'watch') and _txt(c.get('text')) for c in ec)):
        errors.append('"extra_checks" must be a list of {"status": "pass" or "watch", "text": "..."}.')
    pn = spec.get('panel')
    if pn is not None and not (isinstance(pn, dict) and all(isinstance(k, str) and v in PANEL_FACES for k, v in pn.items())):
        errors.append('"panel" must be an object such as {"btn": "lid", "oled": "front"}: each breadboard part that must be seen, touched or point outward, and the face of the case it goes on (%s).' % ', '.join(PANEL_FACES))
    pl = spec.get('placement')
    if pl is not None and not isinstance(pl, dict):
        errors.append('"placement" must be an object such as {"batt": "floor", "steer": {"at": [0, 21, -70]}}.')
    elif pl:
        for k, v in pl.items():
            if not isinstance(v, dict):
                continue
            for key in ('ry', 'rz'):
                if key in v and not (_num(v[key]) and abs(v[key]) <= 360):
                    errors.append('placement %r: "%s" must be an angle in degrees, -360 to 360.' % (k, key))
            for key in ('name', 'note'):
                if key in v and not isinstance(v[key], str):
                    errors.append('placement %r: "%s" must be text.' % (k, key))
            if 'outside' in v and not isinstance(v['outside'], bool):
                errors.append('placement %r: "outside" must be true or false.' % k)
    if 'model' in spec:
        m_err = check_model_shape(spec['model'])
        errors += ['model: ' + e for e in m_err]
    return errors


def check_model_shape(model):
    """The install view draws the preview's model as an outline. Use the preview's own model check, so both pages agree."""
    sys.path.insert(0, os.path.join(HERE, '..', '..', 'finished-preview', 'scripts'))
    from build_preview import check_model  # noqa: E402
    m_err, _, _ = check_model(model, {}, True)
    return m_err


def _rot(rx, ry, rz):
    """Rotation matrix for Euler XYZ angles in radians, the order the page uses (Rx * Ry * Rz)."""
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    return [[cy * cz, -cy * sz, sy],
            [cx * sz + sx * sy * cz, cx * cz - sx * sy * sz, -sx * cy],
            [sx * sz - cx * sy * cz, sx * cz + cx * sy * sz, cx * cy]]


def _ap(m, v):
    return [sum(m[i][k] * v[k] for k in range(3)) for i in range(3)]


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def item_box(it, size, y0):
    """World box of a part placed at it (x, y0, z): its own box sits on its base, centred in x and z, and is turned
    about that base point by rz and then ry, exactly as the page draws it."""
    m = _rot(0, it.get('ry', 0), it.get('rz', 0))
    pts = [_ap(m, [sx * size[0] / 2, yy, sz * size[2] / 2]) for sx in (-1, 1) for yy in (0, size[1]) for sz in (-1, 1)]
    lo = [it['x'] + min(p[0] for p in pts), y0 + min(p[1] for p in pts), it['z'] + min(p[2] for p in pts)]
    hi = [it['x'] + max(p[0] for p in pts), y0 + max(p[1] for p in pts), it['z'] + max(p[2] for p in pts)]
    return lo, hi


def model_joints(model):
    """Rest pivot and axis of every hinge joint in the preview model, in the install view's frame
    (the model is drawn turned round, front away from you: x and z change sign)."""
    out = {}
    if not isinstance(model, dict):
        return out
    world = {}
    I = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    for p in model.get('parts') or []:
        if not isinstance(p, dict) or 'id' not in p:
            continue
        pm, pp = world.get(p.get('parent'), (I, [0, 0, 0]))
        try:
            pos = [float(v) for v in (p.get('pos') or [0, 0, 0])]
            r = [math.radians(float(v)) for v in (p.get('rot') or [0, 0, 0])]
        except (TypeError, ValueError):
            continue
        piv = [a + b for a, b in zip(pp, _ap(pm, pos))]
        m = _mul(pm, _rot(*r))
        world[p['id']] = (m, piv)
    for j in model.get('joints') or []:
        if not isinstance(j, dict) or j.get('part') not in world or j.get('axis') not in ('x', 'y', 'z') or (j.get('type') or 'hinge') != 'hinge':
            continue
        m, piv = world[j['part']]
        ax = _ap(m, [1 if j['axis'] == c else 0 for c in 'xyz'])
        out[j.get('id') or j['part']] = ([-piv[0], piv[1], -piv[2]], [-ax[0], ax[1], -ax[2]])
    return out


SHAFT = (-5.2, 0.0, 0.0)   # a servo's output shaft: 5.2 mm from the middle of its case, pointing up from its base


KEEP_CASE = {'Pi', 'Raspberry', 'Zero', 'Arduino', 'Nano', 'Uno'}


def low(text):
    """Lower-case a label for use mid-sentence, keeping units, abbreviations and names such as 7.4V, 2S, UBEC, LED and Pi."""
    return ' '.join(w if (any(c.isdigit() for c in w) or sum(c.isupper() for c in w) > 1 or re.sub(r"('s)?[^A-Za-z0-9]*$", '', w) in KEEP_CASE) else w.lower()
                    for w in str(text or '').split(' '))


def page_check(path):
    """Run the built page's own drawing checks (Node.js, if this computer has it). Returns the problems found, or None when skipped."""
    import shutil, subprocess
    js = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'build-anything', 'scripts', 'check_page.js')
    node = shutil.which('node')
    if not node or not os.path.exists(js):
        return None
    try:
        r = subprocess.run([node, js, path], capture_output=True, text=True, timeout=90)
        res = json.loads((r.stdout or '').strip().splitlines()[-1])
    except Exception:
        return None
    if res.get('runtime'):
        return ['The page script stopped while loading: %s' % res['runtime']]
    return res.get('errors') or []


def finish_page(path):
    """After writing the page: refuse it if its 3D drawing has wiring problems the spec checks cannot see."""
    probs = page_check(path)
    if probs is None:
        print('Drawing check skipped (Node.js is not available here): open the page and make sure no red "This guide has problems" box shows at the top.')
        return True
    if probs:
        try:
            os.remove(path)
        except OSError:
            pass
        print('NOT BUILT: the 3D drawing has %d problem(s). Fix the spec (never edit the built page by hand) and build again:' % len(probs))
        for p in probs:
            print('  - ' + p)
        return False
    print('Drawing check passed: every wire end sits in its own free hole.')
    return True


def load_frame(path):
    """The finished printed frame from a Mechanics page (mechanical-build): its meshes, where each part, servo, horn and screw ends up,
    the deck's height and the ground. None when there is no such page."""
    if not path or not os.path.exists(path):
        return None
    try:
        with open(path, encoding='utf-8') as fh:
            m = re.search(r'<script id="spec" type="application/json">(.*?)</script>', fh.read(), re.S)
        d = json.loads(m.group(1))
        items = [{'type': i['type'], 'part': i.get('part'), 'M': i['M'], 'deck': i.get('part') == 'deck'}
                 for i in d['inst'] if i.get('until') is None and i['type'] in ('part', 'servo', 'horn') and i.get('id') != 'coupon']
        deck = next((i for i in d['inst'] if i.get('part') == 'deck' and i.get('until') is None), None)
        if deck is None:
            return None
        deck_z = float(deck['M'][11])
        import array, base64
        dm = d['meshes']['deck']
        q = array.array('H'); q.frombytes(base64.b64decode(dm['v']))
        if sys.byteorder == 'big':
            q.byteswap()
        deck_w, deck_l = [(max(q[k::3]) - min(q[k::3])) * dm['s'] for k in (0, 1)]
        fast = [{'kind': f['kind'], 'pos': f['pos'], 'dir': f['dir'], 'd': f['d'], 'len': f['len'], 'deck': f['kind'] in ('standoff', 'm3') and f['pos'][2] > -1}
                for f in d.get('fast') or [] if f.get('until') is None]
        used = {i['part'] for i in items if i['type'] == 'part'}
        norm = lambda t: re.sub(r'[^a-z]', '', str(t).lower().replace('back', 'rear').replace('servo', ''))
        servos = {norm(i.get('label')): (float(i['M'][3]), float(i['M'][7]), float(i['M'][11])) for i in d['inst'] if i['type'] == 'servo' and i.get('until') is None}
        return {'meshes': {k: v for k, v in d['meshes'].items() if k in used}, 'colors': d.get('colors') or {}, 'sv': d['sv'], 'horn': d['horn'],
                'items': items, 'fast': fast, 'deck_z': deck_z, 'ground': float(d.get('ground') or 0.0), 'servos': servos, 'deck_w': deck_w, 'deck_l': deck_l}
    except Exception:
        return None


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    spec_path = sys.argv[1]
    spec, err = load_spec(spec_path)
    if err:
        return fail([err])
    if (spec.get('circuit') or {}).get('board') == 'nano-shield' or spec.get('board') == 'nano-shield':
        return fail(['The on-board guide cannot draw the Nano I/O shield yet. For a build whose author published a 3D model with the electronics in it, '
                     'the Mechanics tab draws every wire inside the robot (mechanical-build, "wires"); give the shield circuit to --wiring as the look-up page. '
                     'Otherwise use "arduino-nano" on the breadboard on the deck.'])
    errors = validate(spec)
    if errors:
        return fail(errors)
    body = spec['body']   # validate() checked every field's type
    frame = load_frame(os.environ.get('MBG_FRAME_PAGE')) if body.get('printed_frame') else None
    if frame:
        # the real printed frame stands on the ground; its deck and base plate set the heights, and its servos are where the leads start
        body['deck_y'] = round(frame['deck_z'] - frame['ground'], 1)
        body['floor_y'] = round(-frame['ground'], 1)
        body['deck_on_top'] = True
        body['cavity_mm'] = [round(frame['deck_w'] + 4), round(frame['deck_l'] + 4), 120]      # what the printed deck can carry
        body['measured'] = True
        y0 = body['deck_y'] - frame['deck_z']
        for k, v in (spec.get('placement') or {}).items():       # "on_deck": [x, z] puts a part on the printed deck, wherever its height turns out
            if isinstance(v, dict) and isinstance(v.get('on_deck'), list) and len(v['on_deck']) == 2:
                v['at'] = [float(v['on_deck'][0]), round(body['deck_y'] + 3.0, 1), float(v['on_deck'][1])]
        norm = lambda t: re.sub(r'[^a-z]', '', str(t).lower().replace('back', 'rear').replace('servo', ''))
        for k, v in (spec.get('placement') or {}).items():
            if isinstance(v, dict) and 'at' in v:
                hit = frame['servos'].get(norm(v.get('name') or k))
                if hit:
                    v['at'] = [round(hit[0], 1), round(hit[2] + y0, 1), round(-hit[1], 1)]
                    v['in_frame'] = True
        spec['frame'] = {k: frame[k] for k in ('meshes', 'colors', 'sv', 'horn', 'items', 'fast', 'deck_z')}
        spec['frame']['y0'] = y0
        spec.pop('model', None)                             # the simple outline is not needed: the real parts are drawn
    cav = body.get('cavity_mm')
    for t in mains_hits([x.get('name') for x in (spec.get('extra_parts') or []) if isinstance(x, dict)] + [body.get('name')])[:3]:
        errors.append('Mains wiring: "%s": %s' % (t[:80], MAINS_MSG))
    circuit = spec.get('circuit')
    if isinstance(spec.get('circuit_file'), str):
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(spec_path)), spec['circuit_file']), encoding='utf-8') as f:
                circuit = json.load(f)
        except (OSError, ValueError) as e:
            errors.append('circuit_file could not be read: %s' % e)
            circuit = {}
    if not isinstance(circuit, dict):
        errors.append('The spec needs "circuit" (a bench-wiring spec) or "circuit_file" (its path).')
    if errors:
        return fail(errors)

    c_err, c_watch, c_pass, sch = check_circuit(circuit)
    if c_err:
        return fail(['Circuit: ' + e for e in c_err])
    device_joins(circuit)
    jumper_ends(circuit)
    pi_pin1(circuit)
    role_colours(circuit)
    try:
        import wokwi
        wk = wokwi.diagram(circuit, LAST.get('groups') or [], LAST.get('parts') or {})
        if wk:
            circuit['wokwi'] = wk
    except Exception:
        pass
    bid = LAST.get('board') or DEFAULT_BOARD
    B = BOARDS[bid]
    the = B['the']
    vin = (not B['pi']) and LAST.get('board_power') == 'vin'
    if LAST.get('backfeed'):
        if B['pi']:
            return fail(['Circuit: %s feeds the Pi\'s 5V pin, but the on-board design powers the Pi from its own %s. Two supplies on the 5V line fight each other. '
                         'Remove that wire and let the Pi run from its own supply, with only the grounds joined.' % (
                             ', '.join(LAST['backfeed']), 'wall supply' if body.get('power') == 'wall' else 'USB power bank')])
        return fail(['Circuit: %s feeds %s\'s 5V pin, but the on-board design powers %s from its own %s. Two supplies on the 5V line fight each other. '
                     'Remove that wire and let %s run from its own supply (or feed a battery pack to VIN), with only the grounds joined.' % (
                         ', '.join(LAST['backfeed']), the, the, 'wall supply' if body.get('power') == 'wall' else 'USB power bank', the)])
    if vin and body.get('power') == 'wall':
        return fail(['body.power is "wall", but the circuit powers %s from a battery through VIN. Use one or the other.' % the])
    place = circuit.get('place') or []
    pid = {p['id']: p for p in place}
    w, L, h = [float(v) for v in cav]
    wheel = float(body.get('wheel_mm') or 65)
    wr = wheel / 2
    over = spec.get('placement') or {}
    explicit, motor_at = {}, {}
    for k, v in over.items():
        if isinstance(v, dict):
            at = v.get('at')
            if k not in pid:
                errors.append('placement %r: there is no part with that id in the circuit (ids: %s).' % (k, ', '.join(sorted(pid))))
            elif not (isinstance(at, list) and len(at) == 3 and all(_num(n) and abs(n) <= 600 for n in at)) \
                    or not all(_num(v.get(r, 0)) for r in ('ry', 'rz')):
                errors.append('placement %r: give {"at": [x, y, z]} in mm (x right, y up from the ground, z toward the back), with optional "ry"/"rz" degrees, "note", "name", "outside".' % k)
            elif k in pid and pid[k].get('shape') == 'motor':
                motor_at[k] = v   # a drive motor: placed on its side at axle height, wheel out; only its front-to-back position is used
            else:
                explicit[k] = v
        elif k not in pid or v not in SLOTS:
            errors.append('placement: %r -> %r. Use a placed part id and one of %s, or {"at": [x, y, z]}.' % (k, v, ', '.join(SLOTS)))
        if k in pid and pid[k].get('type') not in ('servo', 'speaker', 'device'):
            errors.append('placement %r: that part sits on the breadboard, which rides on the deck. Only off-board parts (servos, speakers, devices) can be placed.' % k)
        elif k in pid and v in ('wheel-left', 'wheel-right'):
            lab = (pid[k].get('label') or '').lower()
            if pid[k].get('shape') != 'motor':
                errors.append('placement %r: only a drive motor (a device with "shape": "motor") goes at %s.' % (k, v))
            elif ('left' in lab and v == 'wheel-right') or ('right' in lab and v == 'wheel-left'):
                errors.append('placement %r: "%s" is placed at %s. Keep the motor names, the wiring, the starter code and the placement on the same side, '
                              'or the car turns the wrong way.' % (k, pid[k].get('label'), v))
    model = spec.get('model')
    if isinstance(model, dict):   # its shape was checked by validate() with the preview's own model check
        hinge_ids = set(model_joints(model))
        for k, v in explicit.items():
            jn = v.get('joint', None)
            if jn is not None and jn is not False and jn not in hinge_ids:
                errors.append('placement %r: "joint": %r is not a hinge joint id in the model (ids: %s), or use false.' % (k, jn, ', '.join(sorted(hinge_ids)) or 'none'))
    if errors:
        return fail(errors)

    # ---- where each off-board part rides
    off = [p for p in place if p['type'] in ('servo', 'speaker', 'device')]
    slot, motors = {}, []
    for p in off:
        if p['id'] in motor_at:
            ax = float(motor_at[p['id']]['at'][0]); lab_ = (p.get('label') or '').lower()
            slot[p['id']] = 'wheel-left' if ('left' in lab_ or ('right' not in lab_ and ax < 0)) else 'wheel-right'
        elif p['id'] in explicit:
            slot[p['id']] = 'explicit'
        elif p['id'] in (spec.get('panel') or {}) and p['type'] == 'device':
            slot[p['id']] = 'panel'
        elif p['id'] in over:
            slot[p['id']] = over[p['id']]
        elif p.get('shape') == 'motor':
            motors.append(p)
        elif p['type'] == 'servo':
            slot[p['id']] = 'deck-front'
        elif p['type'] == 'speaker':
            slot[p['id']] = 'rear'
        elif is_wall(p):
            slot[p['id']] = 'outside'
        elif LINE_RE.search(p.get('label') or ''):
            slot[p['id']] = 'under-front'
        else:
            slot[p['id']] = 'floor'
    for i, p in enumerate(motors):
        lab = (p.get('label') or '').lower()
        side = 'wheel-left' if 'left' in lab else 'wheel-right' if 'right' in lab else ('wheel-left' if i % 2 == 0 else 'wheel-right')
        slot[p['id']] = side
    wheels = [k for k, v in slot.items() if v.startswith('wheel')]
    for side in ('wheel-left', 'wheel-right'):
        if sum(1 for v in slot.values() if v == side) > 2:
            errors.append('More than two motors are placed at %s. A car takes one motor per side, or two (front and rear) for four-wheel drive.' % side)
    if len(wheels) == 1:
        errors.append('Only one motor is at a wheel. A car here drives with one motor at wheel-left and one at wheel-right; place the other motor there too, '
                      'or give a motor that turns something else an exact position with {"at": [x, y, z]}.')
    if errors:
        return fail(errors)

    rows, sugg = [], []
    wall = body.get('power') == 'wall'
    if B['pi']:
        pi_power = 'Plug in the Pi\'s power supply' if wall else 'Connect the Pi to its power bank'
    else:
        pi_power = ('Plug in %s\'s USB supply' % the) if wall else ('Connect %s to its power bank' % the)
    printed = bool(body.get('printed_frame'))             # the body is the printed frame of the Mechanics tab: parts go on its deck with screws and cable ties
    has_batt = any(p.get('shape') == 'battery' or 'batter' in (p.get('label') or '').lower() for p in place if p.get('type') == 'device')
    has_supply = any(any(str(r).startswith('source') for r in (p.get('roles') or {}).values()) for p in place if p.get('type') == 'device')
    pumps = [p for p in place if p.get('shape') == 'pump']
    moving = any(p.get('type') == 'servo' or p.get('shape') in ('motor', 'stepper', 'pump', 'servo') for p in place)

    def row(part, need, spare, ok_note=''):
        if spare < 0:
            rows.append({'part': part, 'need': need, 'result': 'Does not fit', 'status': 'fail', 'note': '%d mm too big' % round(-spare)})
        elif spare < 8:
            rows.append({'part': part, 'need': need, 'result': 'Tight', 'status': 'watch', 'note': '%d mm spare' % round(spare)})
        else:
            rows.append({'part': part, 'need': need, 'result': 'Fits', 'status': 'pass', 'note': ok_note})
        return spare

    # floor: plate top sits at the motor body's underside when there are motors
    plate_top = float(body['floor_y']) if isinstance(body.get('floor_y'), (int, float)) else ((wr - MOTOR_H / 2) if wheels else 6.0)
    rear_z = L / 2 - MOTOR_D / 2 - 6               # rear axle line, car frame (+z is the back)
    items = {}
    def axle(k):   # front or rear axle: two motors on a side are front and rear (by name, then by placement, then by order)
        same = [j for j in wheels if slot[j] == slot[k]]
        if len(same) < 2:
            return rear_z if k not in motor_at else (rear_z if float(motor_at[k]['at'][2]) >= 0 else -rear_z)
        def key(j):
            lab_ = (pid[j].get('label') or '').lower()
            return (0 if 'front' in lab_ else 2 if 'rear' in lab_ or 'back' in lab_ else 1, float(motor_at[j]['at'][2]) if j in motor_at else 0, same.index(j))
        return -rear_z if sorted(same, key=key)[0] == k else rear_z
    for k in wheels:
        left = slot[k] == 'wheel-left'
        x = (-1 if left else 1) * (w / 2 - MOTOR_LEN / 2 - 2)
        items[k] = {'x': x, 'y': 0.0, 'z': axle(k), 'ry': 0.0 if left else math.pi, 'slot': slot[k]}
    if wheels:
        row('Two motors side by side', '%d mm of the %d mm width' % (2 * MOTOR_LEN + 6, w), w - (2 * MOTOR_LEN + 6))
        row('Ground clearance', 'Wheels %d mm across' % wheel, plate_top - PLATE - 8, '%d mm under the floor' % round(plate_top - PLATE))
        if plate_top - PLATE - 8 < 0:
            sugg.append('Use bigger wheels.')
    # floor items laid front to back down the middle
    front_axle = any(items[k]['z'] < 0 for k in wheels)   # four-wheel drive: floor parts start behind the front motors
    zcur = (-rear_z + MOTOR_D / 2 + 6) if front_axle else (-L / 2 + 6)
    floor_h = MOTOR_H if wheels else 0
    order = [p for p in off if slot[p['id']] == 'front'] + [p for p in off if slot[p['id']] == 'floor'] + [p for p in off if slot[p['id']] == 'rear']
    for p in order:
        sw, sh, sd = size_of(p)
        if slot[p['id']] == 'rear':
            z = L / 2 - sd / 2 - 6
            room_w = w - 2 * (MOTOR_LEN + 4) if wheels else w - 6
        else:
            z = zcur + sd / 2
            zcur += sd + 6
            room_w = w - 6
            if wheels and z + sd / 2 > rear_z - MOTOR_D / 2 - 2:
                room_w = min(room_w, w - 2 * (MOTOR_LEN + 4))
        items[p['id']] = {'x': 0.0, 'y': plate_top, 'z': z, 'ry': 0.0, 'slot': slot[p['id']]}
        lab = p.get('label') or LABEL[p['type']]
        if p['type'] == 'speaker' and slot[p['id']] in ('front', 'rear') and not wheels:   # stood up behind its sound holes, cone facing out
            fr = slot[p['id']] == 'front'
            if fr:
                zcur -= sd + 6; zcur += 14
            items[p['id']].update({'z': (-L / 2 + 9) if fr else (L / 2 - 9), 'y': plate_top + sw / 2 + 1, 'rx': -math.pi / 2 if fr else math.pi / 2})
            row('%s standing at the %s wall' % (lab, 'front' if fr else 'back'), '%d mm across, cone facing out' % sw, h - sw - 2, '%d mm of the %d mm height' % (sw + 2, h))
            items[p['id']]['h'] = sw
            continue
        spare = (room_w - sw) if slot[p['id']] == 'rear' else min(room_w - sw, (L / 2 - 6) - (z + sd / 2))
        row('%s on the floor' % lab, '%d x %d mm' % (sw, sd), spare)
        items[p['id']]['h'] = sh
    if wheels and any(slot[p['id']] == 'rear' for p in off):
        pass
    for p in off:
        s_ = slot[p['id']]
        if s_ == 'panel':
            sw, sh, sd = size_of(p); f_ = (spec.get('panel') or {}).get(p['id'], 'lid')
            pos = {'lid': (0.0, plate_top + h - sh - 3, 0.0), 'front': (0.0, plate_top + h / 2, -L / 2 + sd / 2 + 3), 'back': (0.0, plate_top + h / 2, L / 2 - sd / 2 - 3),
                   'left': (-w / 2 + sw / 2 + 3, plate_top + h / 2, 0.0), 'right': (w / 2 - sw / 2 - 3, plate_top + h / 2, 0.0), 'outside': (-w / 2 + sw / 2, 0.0, L / 2 + sd / 2 + 30)}[f_]
            items[p['id']] = {'x': pos[0], 'y': pos[1], 'z': pos[2], 'ry': 0.0, 'slot': 'panel', 'face': f_, 'outside': f_ == 'outside', 'panel': True}
            continue
        if s_ == 'outside':
            sw, sh, sd = size_of(p)
            items[p['id']] = {'x': -w / 2 + sw / 2, 'y': 0.0, 'z': L / 2 + sd / 2 + 30, 'ry': 0.0, 'slot': 'outside', 'outside': True}
        elif s_ == 'under-front':
            lab_ = (p.get('label') or '').lower()
            sgn = -1 if 'left' in lab_ else 1 if 'right' in lab_ else (-1 if sum(1 for q in off if slot[q['id']] == 'under-front' and q is not p and off.index(q) < off.index(p)) == 0 else 1)
            items[p['id']] = {'x': sgn * 15.0, 'y': max(2.0, plate_top - PLATE - 14), 'z': -L / 2 + 14, 'ry': 0.0, 'slot': 'under-front'}
            row('%s under the front edge' % (p.get('label') or 'Line sensor'), 'facing down, 5 to 10 mm above the floor', (plate_top - PLATE) - 6, '%d mm from the floor' % max(5, round(plate_top - PLATE - 8)))
    if B['pi']:
        db = deck_box(place, bank=not wall)
        deck_what = 'breadboard and Pi' if wall else 'breadboard, Pi and its power bank'
    else:
        db = deck_box(place, bank=not wall, board=bid, usb=not vin)
        deck_what = (('breadboard with the %s' % B['short']) + ('' if (wall or vin) else ' and its power bank')) if B['on_bb'] else \
            (('breadboard and %s' % B['short']) if (wall or vin) else ('breadboard, %s and its power bank' % B['short']))
        deck_parts = (('the breadboard with the %s on it' % B['short']) + ('' if (wall or vin) else ', and %s\'s power bank' % the)) if B['on_bb'] else \
            (('the breadboard and %s' % the) if (wall or vin) else ('the breadboard, %s and its power bank' % the))
    cand = []
    for rot in (0.0, math.pi / 2):
        dw, dd = (db['w'], db['d']) if rot == 0 else (db['d'], db['w'])
        cand.append((min(w - 6 - dw, L - 6 - dd), rot, dw, dd))
    cand.sort(key=lambda c: -c[0])
    if body.get('deck_turn') in (0, 90):                      # the spec fixes which way the deck parts lie
        cand = [c for c in cand if (c[1] > 0.1) == (body['deck_turn'] == 90)]
    spare, rot, dw, dd = cand[0]

    def under_deck(x, z, sw, sd):   # overlaps the deck's footprint by more than the clash check's 1.5 mm
        return abs(x) < (dw + sw) / 2 - 1.5 and abs(z) < (dd + sd) / 2 - 1.5
    for k, it in list(items.items()):
        if 'h' in it:
            sw, _, sd = size_of(pid[k])
            if under_deck(it['x'], it['z'], sw, sd):
                floor_h = max(floor_h, it['h'])
    # an explicit part that starts above the deck plate (in a lid or high on a wall) does not push the deck up; the clash check covers it
    deck_top0 = (float(body['deck_y']) if isinstance(body.get('deck_y'), (int, float)) else plate_top + max(floor_h, 18) + 6 + PLATE) + DECK_TALL
    for k, v in explicit.items():
        a = v['at']
        items[k] = {'x': float(a[0]), 'y': float(a[1]), 'z': float(a[2]), 'ry': math.radians(v.get('ry', 0)), 'rz': math.radians(v.get('rz', 0)),
                    'slot': 'explicit', 'name': v.get('name') or '', 'note': v.get('note') or '', 'outside': bool(v.get('outside')), 'in_frame': bool(v.get('in_frame'))}
        if not v.get('outside'):
            lo_, hi_ = item_box(items[k], size_of(pid[k]), a[1])
            sw, sh_, sd = hi_[0] - lo_[0], hi_[1] - lo_[1], hi_[2] - lo_[2]
            if max(abs(lo_[0]), abs(hi_[0])) > w / 2 + 1 or max(abs(lo_[2]), abs(hi_[2])) > L / 2 + 1 or lo_[1] < plate_top - 1 or hi_[1] > plate_top + h + 1:
                rows.append({'part': (pid[k].get('label') or k), 'need': 'Placed at %d, %d, %d mm' % tuple(a), 'result': 'Outside the body', 'status': 'fail',
                             'note': 'move it inside or mark it "outside"'})
            if under_deck((lo_[0] + hi_[0]) / 2, (lo_[2] + hi_[2]) / 2, sw, sd) and lo_[1] < plate_top + 60 and lo_[1] < deck_top0 - DECK_TALL:
                floor_h = max(floor_h, hi_[1] - plate_top)
    # nothing under the deck and no wheels: the deck plate lies on the floor, no standoffs needed
    on_floor = not isinstance(body.get('deck_y'), (int, float)) and not wheels and floor_h == 0
    deck_y = float(body['deck_y']) - PLATE if isinstance(body.get('deck_y'), (int, float)) else (plate_top if on_floor else plate_top + max(floor_h, 18) + 6)
    row('Deck: ' + deck_what, '%d x %d mm, plus 3 mm clearance on every side, inside %d x %d mm' % (dw, dd, w, L), spare,
        'turned sideways' if rot else '')
    if spare < 0:
        sugg.append('Choose a longer or wider %s, or use a smaller breadboard.' % (body.get('word') or ('chassis' if wheels else 'case')))
    # deck-front and deck-rear parts sit on the plate edge in front of or behind the deck
    for p in off:
        s = slot[p['id']]
        if s in ('deck-front', 'deck-rear'):
            sw, sh, sd = size_of(p)
            z = (-L / 2 + sd / 2 + 2) if s == 'deck-front' else (L / 2 - sd / 2 - 2)
            items[p['id']] = {'x': 0.0, 'y': deck_y + PLATE, 'z': z, 'ry': 0.0, 'slot': s}
            free = (L - dd) / 2 - 4
            row('%s at the %s of the deck' % (p.get('label') or LABEL[p['type']], s[5:]), '%d mm of deck edge' % sd, free - sd)
    boxes = []
    for k, it in items.items():
        if it.get('in_frame'):
            continue                                        # part of the printed frame: the Mechanics tab's own collision check covers it
        y0 = it['y'] if k not in wheels else wr - MOTOR_H / 2
        lo_, hi_ = item_box(it, size_of(pid[k]), y0)
        boxes.append((tuple(lo_), tuple(hi_), pid[k].get('label') or k))
    ddw, ddd = (dw, dd)
    boxes.append(((-ddw / 2, deck_y, -ddd / 2), (ddw / 2, deck_y + PLATE + DECK_TALL, ddd / 2), 'the deck'))
    clash = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if all(min(a[1][q], b[1][q]) - max(a[0][q], b[0][q]) > 1.5 for q in range(3)):
                clash.append('%s and %s' % (a[2], b[2]))
    if clash:
        rows.append({'part': 'Parts overlapping', 'need': '; '.join(clash[:4]), 'result': 'Clash', 'status': 'fail', 'note': 'move one of each pair'})
        sugg.append('Move one part of each overlapping pair (its "at" in placement), or set body.deck_y to raise or lower the deck.')
    else:
        rows.append({'part': 'No two parts overlap', 'need': '%d parts checked' % len(boxes), 'result': 'Fits', 'status': 'pass', 'note': ''})
    # servos that drive a joint of the preview model: the shaft must lie on the joint's axis
    mj = model_joints(spec.get('model'))
    shaft_warn = []
    for k, it in items.items():
        p = pid[k]
        if not (p['type'] == 'servo' or p.get('shape') == 'servo'):
            continue
        jn = (explicit.get(k) or {}).get('joint', k)
        if not isinstance(jn, str) or jn not in mj:
            continue
        piv, ax = mj[jn]
        m = _rot(0, it.get('ry', 0), it.get('rz', 0))
        sp = _ap(m, SHAFT)
        S = [it['x'] + sp[0], it['y'] + sp[1], it['z'] + sp[2]]
        d = _ap(m, [0, 1, 0])
        if abs(sum(a * b for a, b in zip(d, ax))) < 0.9:
            shaft_warn.append('%s: its shaft points along %s but the joint "%s" turns about %s. Change "rz"/"ry" (rz 90 or -90 points the shaft sideways along x; then ry 90 points it along z).'
                              % (p.get('label') or k, 'xyz'[max(range(3), key=lambda i: abs(d[i]))], jn, 'xyz'[max(range(3), key=lambda i: abs(ax[i]))]))
            continue
        v = [piv[i] - S[i] for i in range(3)]
        along = sum(v[i] * d[i] for i in range(3))
        perp = [v[i] - along * d[i] for i in range(3)]
        dist = math.sqrt(sum(c * c for c in perp))
        if dist > 4:
            fix = [round(a + c, 1) for a, c in zip((it['x'], it['y'], it['z']), perp)]
            shaft_warn.append('%s: its shaft is %d mm from the joint "%s" in the preview model. Move it to "at": [%g, %g, %g].'
                              % (p.get("label") or k, round(dist), jn, fix[0], fix[1], fix[2]))
    if shaft_warn:
        return fail(shaft_warn + ['(A servo is matched to the model joint with its own id, or the placement\'s "joint". Give "joint": false to a servo that drives its joint through a linkage.)'])
    if mj and any((explicit.get(k) or {}).get('joint', k) in mj for k in items if (explicit.get(k) or {}).get('joint', k) is not False):
        rows.append({'part': 'Servo shafts on their joints', 'need': 'matched to the preview model', 'result': 'Fits', 'status': 'pass', 'note': ''})
    top_need = deck_y + PLATE + DECK_TALL - plate_top
    if not body.get('deck_on_top'):
        row('Height inside the ' + (body.get('word') or ('chassis' if wheels else 'body')), '%d mm of the %d mm height' % (top_need, h), h - top_need)
        if h - top_need < 0:
            sugg.append('Use a taller body or lower standoffs.')
    # ---- parts the person must see, touch or point outward must not be sealed inside a closed body
    shell_on = bool(body.get('shell', (not body.get('deck_on_top')) and not wheels))   # an open chassis kit has no shell unless the spec says so
    panel = dict(spec.get('panel') or {})
    for k in panel:
        if k not in pid or not (pid[k].get('col') is not None or pid[k].get('type') == 'device'):
            errors.append('panel %r: that is not a breadboard part or device of the circuit (ids: %s).' % (k, ', '.join(sorted(i for i, q in pid.items() if q.get('col') is not None or q.get('type') == 'device'))))
    if errors:
        return fail(errors)
    PANELS = []
    for k, q in pid.items():
        if q.get('col') is None:   # off the breadboard: only devices that ride inside (not outside, not under the car, not motors)
            it_ = items.get(k) or {}
            if q.get('type') != 'device' or it_.get('outside') or it_.get('slot') not in ('floor', 'front', 'rear', 'deck-front', 'deck-rear', 'explicit') or k in panel and False:
                if k not in panel:
                    continue
        kind_ = panel_kind(q)
        lab_ = q.get('label') or LABEL.get(q.get('type'), k)
        if k in panel:
            PANELS.append((k, kind_ or 'part', panel[k], lab_))
            rows.append({'part': lab_, 'need': 'on the %s' % panel[k], 'result': 'Fits', 'status': 'pass', 'note': 'reachable from outside'})
            continue
        if not kind_:
            continue
        need_ = PANEL_NEED[kind_][0]
        if shell_on and need_ in ('reach', 'see', 'near', 'window', 'outside'):
            rows.append({'part': lab_, 'need': 'must be %s' % {'reach': 'reached from outside', 'see': 'seen from outside', 'near': 'within 2 cm of the outside', 'window': 'pointed out of the case', 'outside': 'out where it measures (soil, water)'}[need_],
                         'result': 'Sealed inside', 'status': 'fail', 'note': 'it would be shut inside the closed body'})
            if need_ == 'outside':
                sugg.append('The %s must reach the soil or water outside the %s: add "panel": {"%s": "outside"} so its lead goes out through a hole.' % (lab_, body.get('word') or 'case', k))
            else:
                sugg.append('Put the %s on a face of the %s: add "panel": {"%s": "%s"} (or %s) to the spec.' % (lab_, body.get('word') or 'case', k, 'front' if kind_ in FORWARD else 'lid', ', '.join(f for f in PANEL_FACES if f not in (('front' if kind_ in FORWARD else 'lid'), 'outside'))))
        elif shell_on and need_ == 'air':
            rows.append({'part': lab_, 'need': 'needs outside air', 'result': 'Tight', 'status': 'watch', 'note': 'drill air holes, or put it on a panel'})
        elif kind_ in FORWARD and rot and not shell_on:
            rows.append({'part': lab_, 'need': 'must face forward', 'result': 'Faces sideways', 'status': 'fail', 'note': 'the deck is turned sideways'})
            sugg.append('The deck is turned sideways, so the %s on the breadboard would look out of the side. Add "panel": {"%s": "front"} so it is moved to the front on jumper leads.' % (lab_, k))
    fails = [r for r in rows if r['status'] == 'fail']

    # ---- steps
    steps = circuit.get('steps') or []
    offids = set(items)

    def touches(st):
        return [wi for wi, wr_ in enumerate(st.get('wires') or [])
                if any(isinstance(e, dict) and e.get('part') in offids for e in (wr_.get('from'), wr_.get('to')))]

    word = body.get('word') or ('chassis' if wheels else 'body')
    S = [('setout', 'Set out the deck parts', 'cable',
          'On the table, put %s, exactly as the 3D view shows. '
          'This is how they will sit on the deck inside the %s, so the wires you add now never need changing. Lay the other parts in front.'
          % ((('the breadboard and the Pi' if wall else 'the breadboard, the Pi and the Pi\'s power bank') if B['pi'] else
              # the board is pressed into the breadboard by the wiring steps (after any flat wires under it), not now
              ((('the breadboard (the %s goes into it in the wiring steps)' % B['short']) + ('' if (wall or vin) else ', and %s\'s power bank' % the)) if B['on_bb'] else deck_parts))
             + ('' if (not B['pi'] and B['on_bb'] and (wall or vin)) else ' side by side'), word),
          'Table', 'Deck layout')]
    for i, st in enumerate(steps):
        S.append(('w:%d' % i, st.get('title', ''), st.get('color', 'grey'), st.get('text', ''), '', ''))
    for i, t in enumerate(circuit.get('pi_plug') or []):
        S.append(('plug:%d' % i, 'Plug into the Pi', 'cable', t, 'Raspberry Pi', 'No breadboard wire'))
    if B['pi']:
        S.append(('test', 'Test on the table', 'cable',
                  'Lift the motors so the wheels can spin freely. %s, switch the battery on, copy the starter code to the Pi and run it. '
                  'Check that every part does what it should. Fix anything now, while it is easy to reach. Then switch everything off.' % pi_power if wheels else
                  ('Put the pump in a cup of water first: never run it dry. ' if pumps else '')
                  + ('%s%s, copy the starter code to the Pi and run it. '
                     '%sCheck that every part works, and fix anything now, while it is easy to reach. Then switch everything off.'
                     % (pi_power, ', switch on the separate battery' if has_batt else ', plug in the separate supply' if has_supply else '',
                        'Keep fingers and the table clear of the moving parts. ' if moving else '')),
                  'Pi power supply' if wall else 'Pi power bank', 'Battery switch' if has_batt else 'Separate supply' if has_supply else 'Starter code'))
    else:
        upload = ('Upload the starter sketch to %s from the Arduino IDE with its USB cable%s, then unplug the computer. ' % (the, ' (battery switched off)' if vin else ''))
        power_on = ('Switch the battery on (it powers %s through VIN too)' % the) if vin else (pi_power + (', switch the battery on' if has_batt else ', plug in the separate supply' if has_supply else ''))
        S.append(('test', 'Test on the table', 'cable',
                  ('Lift the motors so the wheels can spin freely. ' if wheels else ('Put the pump in a cup of water first: never run it dry. ' if pumps else ''))
                  + upload + power_on + ': the sketch starts by itself. '
                  + ('Keep fingers and the table clear of the moving parts. ' if (moving and not wheels) else '')
                  + 'Check that every part does what it should. Fix anything now, while it is easy to reach. Then switch everything off.',
                  'Battery on VIN' if vin else ('%s USB supply' % B['short'] if wall else '%s power bank' % B['short']),
                  'Battery switch' if has_batt else 'Separate supply' if has_supply else 'Starter sketch'))
    stage1 = len(S)
    replug = [i for i, st in enumerate(steps) if touches(st)]
    names = sorted(set((pid[e['part']].get('label') or LABEL[pid[e['part']]['type']])
                       for i in replug for wr_ in steps[i]['wires'] for e in (wr_['from'], wr_['to']) if isinstance(e, dict) and e.get('part') in offids))
    names = [low(n) for n in names]
    spk = any(pid[e['part']]['type'] == 'speaker' for i in replug for wr_ in steps[i]['wires'] for e in (wr_['from'], wr_['to'])
              if isinstance(e, dict) and e.get('part') in offids)
    S.append(('unplug', 'Unplug the loose parts' if replug else 'Switch off', 'cable',
              ('Switch everything off. Pull the wires of the %s out of the breadboard%s%s, and put a piece of tape with its name on each wire end so it goes back in the same place. '
               'Leave every other wire in place.%s' % (names[0] if len(names) == 1 else ', the '.join(names[:-1]) + ' and the ' + names[-1],
                                                     (' or the %s\'s header' % B['short']) if (not B['pi'] and not B.get('on_bb') and any(
                                                         isinstance(e, dict) and 'board' in e for i in replug for wr_ in steps[i]['wires'] for e in (wr_['from'], wr_['to']))) else
                                                     ' or servo driver' if any(pid[n_].get('shape') == 'servo' for n_ in offids if n_ in pid) else '',
                                                     (' or the amplifier\'s screw terminal' if any(q_.get('type') == 'max98357a' or re.search(r'amplifier|\\bamp\\b|pam8403', q_.get('label') or '', re.I) for q_ in place) else '') if spk else ' (or their screw terminals)',
                                                     (' Flat wires under the %s stay in the breadboard: unplug those at the part\'s end instead.' % B['short'])
                                                     if (not B['pi'] and any(i in set(n - 1 for n in LAST.get('flat_steps') or []) for i in replug)) else '')) if replug else
              'Switch everything off and unplug the power. Every wire stays in place: no part needs unplugging before it goes into the %s.' % word,
              'Breadboard', 'Loose parts' if replug else 'Power off'))
    S.append(('chassis', 'Lay out the ' + word, 'cable', body.get('base_note') or ('Set the %s on the table, front away from you, with its floor plate or base open.' % body['name'] if wheels else 'Set the %s on the table with its lid off, front away from you.' % body['name']), 'Table', word.capitalize()))
    exits = []
    for _, kd, f_, lb in PANELS:
        need_h = PANEL_NEED.get(kd, ('', 'a hole to suit it', ''))[1]
        if f_ == 'outside':
            exits.append('Back or side: %s for the %s.' % (need_h, low(lb)))
        elif need_h.startswith('no hole'):
            exits.append('%s: nothing to cut for the %s (%s).' % (f_.capitalize(), low(lb), need_h[len('no hole ('):-1]))
        else:
            exits.append('%s: %s for the %s.' % (f_.capitalize(), need_h, low(lb)))
    in_panel = set(k_ for k_, _, _, _ in PANELS)
    is_under = lambda it_: it_.get('slot') == 'under-front' or bool(re.search(r'\bunder(neath)?\b|below the floor', str(it_.get('name') or '') + ' ' + str(it_.get('note') or ''), re.I))
    out_leads = [low(p_.get('label') or LABEL[p_['type']]) for p_ in off if (items.get(p_['id']) or {}).get('outside') and p_['id'] not in in_panel and not is_under(items.get(p_['id']) or {})]
    under_leads = [low(p_.get('label') or LABEL[p_['type']]) for p_ in off if is_under(items.get(p_['id']) or {})]
    if wall or out_leads:
        exits.append('Back: a 12 mm hole low down (or a notch in the edge of the lid) for the leads that leave the %s: %s. %sFit a rubber grommet or tape over the edge.'
                     % (word, ', '.join((['%s\'s USB power lead' % the] if wall else []) + out_leads), 'A USB plug must pass through it, so make it big enough. ' if wall else ''))
    if under_leads:
        exits.append('Floor: a 10 mm hole in the floor plate near the front, so the leads of the %s come up from underneath to the breadboard.' % ', '.join(under_leads))
    air_ = [r_['part'] for r_ in rows if r_.get('need') == 'needs outside air']
    if air_:
        exits.append('Side: a few 3 mm air holes next to where the %s sits, so it can %s.' % (', '.join(low(a_) for a_ in air_), 'hear and measure the air' if any(re.search(r'mic', a_, re.I) for a_ in air_) else 'measure the outside air'))
    if shell_on and exits:
        S.append(('holes', 'Make the holes in the %s' % word, 'cable', ' '.join(exits) + ' Mark each one with a pencil first, then drill a small pilot hole and widen it '
                  'with a step drill bit or a craft knife. File the edges smooth.', 'Case', 'Holes'))
    for k in wheels:
        p = pid[k]
        side = 'left' if items[k]['slot'] == 'wheel-left' else 'right'
        end = 'front' if items[k]['z'] < 0 else 'rear'
        S.append(('mount:%s' % k, 'Fit the ' + low(p.get('label') or 'motor'), 'cable',
                  'Screw the %s to the %s %s corner of the floor with its two long bolts, shaft pointing out to the %s. Push its wheel firmly onto the shaft.' % (low(p.get('label') or 'motor'), end, side, side),
                  'Table', '%s %s' % (end.capitalize(), side)))
    if wheels and len(wheels) < 4 and body.get('caster', True):
        S.append(('caster', 'Fit the front caster', 'cable', 'Screw the ball caster under the front of the floor so the car sits level on its three wheels.', 'Caster', 'Front'))
    for p in order:
        k, lab = p['id'], (p.get('label') or LABEL[p['type']])
        what = ('Stick it down in the middle of the floor with strong hook-and-loop tape, switch toward the side so you can reach it.'
                if p.get('shape') == 'battery' else 'Fix it to the floor with hook-and-loop tape or two small screws.')
        if printed:
            what = ('Strap it down in the middle of the printed deck with two cable ties through the deck\'s slots, switch toward the side so you can reach it.'
                    if p.get('shape') == 'battery' else 'Fix it to the printed deck with two M3 x 10 mm screws and nuts through the deck\'s holes.')
        if re.search(r'(wall|plug[- ]?in|mains|ac)[ -]?(adapter|supply|charger)|\b\d+ ?v (dc )?(adapter|power supply|supply)\b|power (adapter|brick)', lab, re.I):
            what = ('This plugs into the wall socket, so it stays outside the %s. Drill an 8 mm hole in the back wall, push a rubber grommet into it, '
                    'and pass only its lead (or the wires from its plug adapter) through to the inside.' % word)
        elif p.get('type') == 'speaker' and items[k]['slot'] in ('front', 'rear'):
            what = ('Drill a grid of 3 mm holes in the %s wall, the size of the speaker, so the sound gets out. Fix the speaker behind them, facing the holes, '
                    'with a ring of strong double-sided mounting tape round its rim (nothing on the cone), or with two small screws and washers that catch the rim.' % ('front' if items[k]['slot'] == 'front' else 'back'))
        S.append(('mount:%s' % k, 'Fit the ' + low(lab), 'cable', what, 'Table', items[k]['slot'].replace('-', ' ').capitalize()))
    for p in off:
        k = p['id']; s_ = items[k]['slot']; lab = p.get('label') or LABEL[p['type']]
        if s_ == 'outside':
            S.append(('mount:%s' % k, 'Lead the %s in' % low(lab), 'cable', 'The %s plugs into the wall socket, so it stays outside the %s. Pass only its lead (or the wires from its plug adapter) in through the hole in the back.' % (low(lab), word), 'Outside', 'Wall socket'))
        elif s_ == 'under-front':
            S.append(('mount:%s' % k, 'Fit the ' + low(lab), 'cable', 'Fix the %s under the front edge of the floor plate with a screw or double-sided foam tape, its sensor facing down, 5 to 10 mm above the floor, '
                      'about 15 mm %s of the centre, so the tape runs between the two sensors.' % (low(lab), 'left' if items[k]['x'] < 0 else 'right'), 'Underneath', 'Front edge'))
    for p in off:
        k = p['id']
        if items[k]['slot'] == 'explicit':
            lab = p.get('label') or LABEL[p['type']]
            S.append(('mount:%s' % k, ('Find the lead of the ' if printed and p.get('type') == 'servo' else 'Fit the ') + low(lab), 'cable', items[k]['note'] or 'Fix it in place as the 3D view shows.', 'Table', items[k]['name'] or 'In place'))
    S.append(('standoffs', 'Build the printed frame first (Mechanics tab)' if printed else 'Deck plate on the floor' if on_floor else 'Deck plate on standoffs', 'cable', body.get('deck_note') or
              ('Stick the deck plate to the floor of the %s with hook-and-loop tape. Nothing goes under it, so it needs no standoffs.' % word if on_floor else
               'Screw four standoffs about %d mm tall to the floor and screw the deck plate on top. Run the loose wires up through the gap first.' % round(deck_y - plate_top)),
              'Floor', 'Deck plate'))
    if printed:                                             # the frame comes before anything is fitted to it
        fr = S.pop()
        first = next((n for n, q in enumerate(S) if str(q[0]).startswith('mount:')), len(S))
        S.insert(first, fr)
    S.append(('deck', 'Move the deck parts across', 'cable',
              ('Lift %s, keeping the wires in place, and fix them onto the printed deck%s: a board or driver with M3 x 10 mm screws and nuts through the deck\'s holes, '
               'a breadboard by its own peel-off sticky backing with a cable tie over it through the deck\'s slots.' % (
                   (('the breadboard and the Pi' if wall else 'the breadboard, the Pi and its power bank') if B['pi'] else deck_parts), ' turned sideways' if rot else '')) if printed else
              ('Lift %s together, keeping their wires in place, and stick them onto the deck plate%s with hook-and-loop tape.' % ((('the breadboard and the Pi' if wall else 'the breadboard, the Pi and its power bank') if B['pi'] else deck_parts), ' turned sideways' if rot else '')
               if (B['pi'] or not B['on_bb'] or not (wall or vin)) else
               'Lift %s, keeping its wires in place, and stick it onto the deck plate%s with hook-and-loop tape.' % (deck_parts, ' turned sideways' if rot else '')),
              'Table', 'Deck'))
    for p in off:
        k = p['id']
        if items[k]['slot'] in ('deck-front', 'deck-rear'):
            lab = p.get('label') or LABEL[p['type']]
            S.append(('mount:%s' % k, 'Fit the ' + low(lab), 'cable', 'Fix it to the %s edge of the deck plate.' % items[k]['slot'][5:], 'Table', 'Deck %s' % items[k]['slot'][5:]))
    flat = set(n - 1 for n in LAST.get('flat_steps') or [])
    early_out = set()
    for k, kd, f_, lb in PANELS:   # a probe that lives outside goes out through its hole before its wires are plugged back in
        if f_ == 'outside' and pid[k].get('col') is None:
            early_out.add(k)
            S.append(('panel:%s' % k, 'Take the %s outside' % low(lb), 'cable', 'Push the plug end of its lead out through its hole from inside, so the %s is outside and its wire ends are inside. Its wires are plugged back in the next steps. %s'
                      % (low(lb), PANEL_NEED.get(kd, ('', '', ''))[2].replace('Pass its lead out through the hole and p', 'P')), 'Breadboard', 'Outside'))
    for i in replug:
        st = steps[i]
        txt = st.get('text', '')
        if not B['pi']:
            # the circuit's steps also say when the board is pressed in: not needed when plugging back in
            if ' Use a short flat jumper wire here' in txt:
                txt = txt[:txt.index(' Use a short flat jumper wire here')]
            if LAST.get('board_prefix') and txt.startswith(LAST['board_prefix']):
                txt = txt[len(LAST['board_prefix']):]
        S.append(('rw:%d' % i, 'Plug back in: ' + low(st.get('title', '')), st.get('color', 'grey'),
                  txt + (' Its flat end stays under the %s: plug the wire back in only at the part\'s end.' % B['short'] if i in flat else ' Use the taped label to find the right hole.'), '', ''))
    for k, kd, f_, lb in PANELS:
        if k in early_out:
            continue
        q = pid[k]; c_ = q.get('col')
        if kd == 'button':
            tx = ('Pull the button out of the breadboard. Push the two wires of the panel-mount button into the two holes its legs used: row e, columns %d and %d. %s' % (c_, c_ + 2, PANEL_NEED['button'][2]))
        elif kd == 'led':
            tx = ('Pull the LED (only the LED: its resistor stays) out of the breadboard. Push the socket ends of two female-to-male jumper wires onto its legs, then push their pin ends into the holes the legs used: '
                  'the long leg\'s wire into row e, column %d, the short leg\'s into row e, column %d. %s' % (c_ + 3, c_ + 4, PANEL_NEED['led'][2]))
        elif q.get('col') is None:
            tx = (('Unplug its wires at the breadboard end (the taped labels show where they go), push the plug end of the lead out through its hole from inside, then plug the wires back into the same holes. ' if f_ == 'outside' else '')
                  + PANEL_NEED.get(kd, ('', '', 'Fix it in place with double-sided foam tape.'))[2].replace('Pass its lead out through the hole and p', 'P') + ('' if f_ == 'outside' else ' Its wires stay plugged in.'))
        else:
            hold = PANEL_NEED.get(kd, ('', '', 'Fix it in place with double-sided foam tape.'))[2]
            if not shell_on:
                hold = 'Fix it to the %s edge of the %s, facing straight out, with %s.' % (
                    'front' if f_ in ('front', 'lid') else f_, word,
                    'an HC-SR04 mounting bracket (a small holder made for it) and two screws' if kd == 'hcsr04' else 'a small right-angle bracket and two screws through its mounting holes')
            tx = ('Pull the %s out of the breadboard. One pin at a time, push the pin end of a female-to-male jumper wire into the hole that pin used, and its socket end onto that same pin, '
                  'working along the row so the order stays the same. %s' % (low(lb), hold))
        S.append(('panel:%s' % k, ('Take the %s outside' % low(lb)) if f_ == 'outside' else 'Fit the %s on the %s' % (low(lb), f_), 'cable', tx, 'Breadboard', f_.capitalize()))
    under_ids = set(p_['id'] for p_ in off if is_under(items.get(p_['id']) or {}))
    S[:] = [((s_[0], s_[1], s_[2], s_[3].rstrip() + ' Thread its leads up through the floor hole to the breadboard.') + tuple(s_[4:])) if s_[0].startswith('mount:') and s_[0][6:] in under_ids and 'floor hole' not in s_[3] else s_ for s_ in S]
    S.append(('tidy', 'Tidy the wires', 'cable', 'Bundle the wires with cable ties so none can %s. Leave %s easy to reach.'
              % ('touch a wheel' if wheels else 'catch on a moving part' if moving else 'be pinched when you close it',
                 ('the battery switch and the Pi\'s power lead' if has_batt else 'the Pi\'s power lead') if B['pi'] else
                 ('the battery switch and %s\'s USB socket' % the if has_batt else '%s\'s USB socket' % the)), 'Wires', 'Cable ties'))
    if shell_on:
        sn = body.get('shell_name') or ''
        S.append(('body', 'Put the %s on' % sn if sn and len(sn.split()) <= 3 else 'Put the body on' if wheels else 'Close the ' + word, 'cable',
                  (('Close the hinged lid slowly, watching that no wire gets caught in the hinge or under the edge%s. Add a small magnetic catch or hook if it should stay shut.' if re.search(r'hinge', str(body.get('name', '')) + str(body.get('buy', '')), re.I) else 'Put the lid on and screw it down. Before the last screw, check no wire is pinched%s.') % (', and that every panel part still sits firmly' if PANELS else '')
                   if word in ('case', 'box', 'enclosure', 'project box', 'housing') else
                   'Fit the %s over the deck and clip or screw it down.' % (body.get('shell_name') or 'body shell')), 'Body', word.capitalize()))
    if B['pi']:
        first = ('Put the car on the floor with room around it. Connect the Pi\'s power, switch the battery on and run the code. Keep a hand ready to lift it if it heads for something.' if wheels
                 else ('Power it on and run the code. Watch the first run closely and switch off if anything strains.' if moving else 'Power it on and run the code. Check it does what the description at the top says.'))
    else:
        on_ = ('switch the battery on' if vin else ('connect %s\'s power%s' % (the, ', switch the battery on' if has_batt else '')))
        first = ('Put the car on the floor with room around it. %s: the sketch starts by itself. Keep a hand ready to lift it if it heads for something.' % (on_[0].upper() + on_[1:]) if wheels
                 else ('Power it on: the sketch starts by itself. Watch the first run closely and switch off if anything strains.' if moving else 'Power it on: the sketch starts by itself. Check it does what the description at the top says.'))
    S.append(('drive', 'First run' if not wheels else 'First drive', 'cable', body.get('first_run') or first, 'Power', 'Finished build'))
    if isinstance(spec.get('model'), dict):
        from build_preview import mark_skin  # noqa: E402
        mark_skin(spec['model'])   # decorative exteriors are never drawn in the outline
    spec['steps'] = [{'key': k, 'title': t, 'color': c, 'text': x, 'la': a, 'lb': b, 'stage': 1 if i < stage1 else 2} for i, (k, t, c, x, a, b) in enumerate(S)]
    spec['circuit'] = circuit
    spec.pop('circuit_file', None)
    spec['panel_parts'] = [{'id': k, 'face': f_, 'label': lb, 'kind': kd} for k, kd, f_, lb in PANELS]
    spec['layout'] = {'w': w, 'L': L, 'h': h, 'wheel_r': wr, 'plate_top': plate_top, 'deck_y': deck_y, 'rot': rot, 'deck': db,
                      'items': items, 'car': {'x': 0, 'z': -330}, 'caster': bool(wheels) and len(wheels) < 4 and body.get('caster', True), 'shell': shell_on, 'wheels': bool(wheels),
                      'shell_color': body.get('color', '#d8362e'), 'kind': word, 'battery': has_batt, 'wall': wall,
                      'power_label': circuit.get('power_label') if body.get('power') == 'wall' else ('Pi power bank' if B['pi'] else '%s power bank' % B['short'])}
    if not B['pi']:
        spec['layout']['vin'] = vin
    spec['fit'] = rows
    spec['fit_note'] = ('Sizes are %s. %s' % ('measured' if body.get('measured') else 'estimated, so measure the %s when it arrives' % word,
                                              'The outline is the preview model\'s shape; the fit check uses the inside size.' if (spec.get('model') or {}).get('parts') else 'The body is drawn as a plain shell, not its true shape.')
                        + (' ' + ' '.join(sugg) if sugg else ''))
    spec['finish'] = ('The build is finished: tested on the table, fitted into the %s and closed.' if shell_on
                      else 'The build is finished: tested on the table and fitted into the %s.') % word
    spec['linkages'] = list(spec.get('motion') or spec.get('linkages') or [])
    pl_ = (circuit.get('power_label') or '').strip().lower() if wall else ''
    pi_supply_listed = any(re.search(r'USB (wall |power |phone )?(supply|power|adapter|plug|charger)|\bcharger\b|\bpower supply\b' if wall else r'power bank', str(q.get('name') or ''), re.I)
                           or (pl_ and pl_ in str(q.get('name') or '').lower()) for q in circuit.get('parts') or [] if isinstance(q, dict))
    keep = lambda q: {k: q[k] for k in ('buy', 'check', 'options', 'note') if k in q}   # buy links and the check-before-buying line
    if circuit.get('shop_region') and not spec.get('shop_region'):
        spec['shop_region'] = circuit['shop_region']
    if circuit.get('shop_checked') and not spec.get('shop_checked'):
        spec['shop_checked'] = circuit['shop_checked']
    spec['parts'] = ([dict({'name': body['name'], 'where': word.capitalize(), 'why': body.get('why', 'Holds everything.')}, **keep(body))]
                     + [dict({'name': p['name'], 'where': '', 'why': p.get('why', '')}, **keep(p)) for p in circuit.get('parts') or [] if isinstance(p, dict) and str(p.get('name', '')).strip().lower() != str(body['name']).strip().lower()]
                     + ([{'name': 'Ball caster', 'where': 'Floor front', 'why': 'Third wheel at the front.', 'buy': False, 'note': 'Comes with most chassis kits, including those listed for the chassis. If yours has none, ask Claude for one that matches its height.'}] if wheels and len(wheels) < 4 and body.get('caster', True) else [])
                     + ([{'name': body.get('shell_name') or 'Body shell that fits over the chassis', 'where': 'Over the deck', 'why': 'Covers the electronics; the sensor looks out through holes in its front.',
                          'buy': body.get('shell_buy') or (body.get('shell_name') or 'RC car body shell 1/16 clear lexan'),
                          'check': 'Inside at least %d x %d mm and %d mm tall; a clear shell can be painted inside.' % (round(w), round(L), round(deck_y - plate_top + 45))}]
                        if shell_on and wheels and not any(str(body.get('shell_name') or '#').lower() in str(q.get('name') or '').lower() for q in circuit.get('parts') or [] if isinstance(q, dict)) else [])
                     + ([] if (on_floor or printed) else [{'name': '4 standoffs, M3, about %d mm tall' % round(deck_y - plate_top), 'where': word.capitalize(),
                          'why': 'Hold the deck plate above the %s.' % ('battery' if has_batt else 'parts on the floor'), 'buy': 'M3 nylon standoff assortment kit',
                          'check': 'M3 thread, with lengths that add up to about %d mm (two can screw together).' % round(deck_y - plate_top)}])
                     + ([{'name': 'Printed frame with its deck, standoffs and screws', 'where': word.capitalize(), 'why': 'The robot\'s body: every moving part and the deck the electronics sit on.', 'buy': False,
                          'note': 'Built in the Mechanics tab, which has its own print list and screw list.'},
                         {'name': 'M3 x 10 mm screws with nuts', 'where': 'Deck', 'why': 'Fix the board and the driver to the printed deck.', 'buy': 'M3 x 10mm pan head machine screws with nuts'}] if printed else
                        [{'name': 'Deck plate (a piece of 3 mm plywood or stiff plastic sheet about %d x %d mm)' % (round(dw + 10), round(dd + 10)), 'where': word.capitalize(),
                         'why': 'The flat shelf the breadboard and board sit on inside the %s.' % word, 'buy': False, 'note': 'Cut from 3 mm plywood or any stiff plastic sheet, such as a plastic lid.'},
                        {'name': 'Hook-and-loop tape (sticky-back)', 'where': word.capitalize(), 'why': 'Holds the breadboard and parts down, and lets you lift them out again.', 'buy': 'sticky back hook and loop tape strips'}])
                     + [{'name': 'Small cable ties', 'where': word.capitalize(), 'why': 'Keep the wires tidy.', 'buy': 'small cable ties 100 mm'}]
                     # the Pi's own supply, unless the circuit's parts list already names it
                     + ([] if (pi_supply_listed or vin) else
                        [{'name': circuit.get('power_label') or ('5V 3A USB power supply' if B['pi'] else '5V 1A USB power supply'), 'where': 'Wall', 'why': 'Powers %s; the lead goes out through the back.' % the}] if wall else
                        [{'name': 'Small USB power bank for %s' % the.replace('the ', 'the '), 'where': 'Deck', 'why': 'Keeps %s\'s power separate from the motors.' % the}])
                     + ([{'name': 'Female-to-male jumper wires (for the parts on the case)', 'where': word.capitalize(), 'why': 'Carry each panel part\'s pins back to the breadboard holes they came from.', 'buy': 'female to male jumper wires 20cm'}]
                        if any(kd not in ('button',) and pid[k_].get('col') is not None for k_, kd, _, _ in PANELS)
                        and not any(re.search(r'female[- ]to[- ]male|F[- ]?M\b', str(q.get('name') or ''), re.I) for q in circuit.get('parts') or [] if isinstance(q, dict)) else [])
                     + ([{'name': '12 mm panel-mount momentary push button with wires', 'where': 'Case', 'why': 'The button you press from outside the case.', 'buy': '12mm panel mount momentary push button with wire leads',
                          'check': 'Momentary (springs back), normally open, 12 mm thread, two wires already attached.'}] if any(kd == 'button' for _, kd, _, _ in PANELS) else [])
                     + ([{'name': '5 mm LED holder (bezel)', 'where': 'Case', 'why': 'Holds the LED in its hole.', 'buy': '5mm LED holder bezel'}] if any(kd == 'led' for _, kd, _, _ in PANELS) else [])
                     + bracket_parts(PANELS, pid, shell_on, circuit, spec)
                     + ([{'name': 'Rubber grommets (assorted, up to 12 mm)', 'where': word.capitalize() + ' back', 'why': 'Protect the leads where they leave the %s.' % word, 'buy': 'rubber grommet assortment kit'}] if shell_on else [])
                     + list(spec.get('extra_parts') or []))
    circ_checks = circuit.get('extra_checks') or []
    spec['checks'] = ([{'status': 'pass', 'text': t} for t in c_pass]
                      + [{'status': 'pass', 'text': 'Stage 1 uses the same parts in the same layout as the finished build, so the table test proves the real wiring.'}]
                      + [{'status': 'watch', 'text': t} for t in c_watch]
                      + [c for c in circ_checks if c.get('status') == 'watch']
                      + ([{'status': 'watch', 'text': 'The fit check found a part that does not fit. Do not buy mounts until that is resolved.'}] if fails else [])
                      + [{'status': 'watch', 'text': ('Keep wires clear of the %s, and %%s before you touch the wiring.' % ('wheels' if wheels else 'moving parts') if (wheels or moving)
                                                      else 'Always %s before you touch the wiring.') % ('switch the battery off' if has_batt else 'switch off and unplug the power')}]
                      + list(spec.get('extra_checks') or []))
    for key in ('config', 'install', 'code_file', 'code', 'code_intro', 'code_note', 'libraries', 'edits', 'works_when', 'tune', 'upload_power', 'run_power'):
        if key in circuit and key not in spec:
            spec[key] = circuit[key]

    with open(os.path.join(HERE, '..', 'assets', 'onboard-template.html'), encoding='utf-8') as f:
        page = f.read()
    data = json.dumps(spec, ensure_ascii=False, indent=1).replace('<', '\\u003c')  # no '<' at all, so no text can close or confuse the script element
    page = page.replace('__SPEC__', data).replace('<title>Install guide</title>', '<title>%s</title>' % (
        spec['title'].replace('&', '&amp;').replace('<', '&lt;')))
    with open(sys.argv[2], 'w', encoding='utf-8') as f:
        f.write(page)
    if not finish_page(sys.argv[2]):
        sys.exit(1)
    print('BUILT %s' % sys.argv[2])
    print('Inside %s: %d x %d x %d mm. Deck %s, breadboard %s.' % ('measured' if body.get('measured') else 'ESTIMATED', w, L, h,
          'turned sideways' if rot else 'straight', 'half' if db['ncol'] == 30 else 'full'))
    for r in rows:
        print('  fit: %-46s %s %s%s' % (r['part'], r['result'], r['note'], ('  [' + r['need'] + ']') if r['status'] == 'fail' else ''))
    if fails:
        print('FIT PROBLEM: tell the person before they buy anything. ' + ' '.join(sugg))
    print('Steps: %d in stage 1 (table test), %d in stage 2 (into the %s).' % (stage1, len(S) - stage1, word))
    for n in model_notes(spec.get('model'), w, L):
        print('  look again: ' + n)
    return 0


def model_notes(model, w, L):
    """The install view draws the model's outline centred on the body as it lies while being built. Say when it will not line up."""
    parts = (model or {}).get('parts') if isinstance(model, dict) else None
    body = next((q for q in parts or [] if isinstance(q, dict) and q.get('id') == 'body'), None)
    if not body:
        return ['The model has no piece with id "body", so the outline cannot be checked against the inside size.'] if parts else []
    # the outline lines up when some piece (the body itself, or the case under an arm standing on a desk mat) is the
    # case: centred on the model's x 0, z 0 with about the inside's footprint
    byid = {q.get('id'): q for q in parts if isinstance(q, dict)}

    def centre(q):
        c, seen = [0.0, 0.0, 0.0], set()
        while isinstance(q, dict) and q.get('id') not in seen:
            seen.add(q.get('id'))
            c = [a + b for a, b in zip(c, q.get('pos') or [0, 0, 0])]
            q = byid.get(q.get('parent'))
        return c

    def fits(q):
        c, sz_ = centre(q), q.get('size') or [0, 0, 0]
        return (abs(c[0]) <= 15 and abs(c[2]) <= 15 and abs(sz_[0] - w) <= max(40, 0.3 * w) and abs(sz_[2] - L) <= max(40, 0.3 * L))
    if any(fits(q) for q in parts if isinstance(q, dict) and not (q.get('rot') or [0, 0, 0])[1]):
        return []
    sz, pos = body.get('size') or [0, 0, 0], body.get('pos') or [0, 0, 0]
    notes = []
    if abs(pos[0]) > 15 or abs(pos[2]) > 15:
        notes.append('The model\'s "body" piece sits %d mm to the side and %d mm forward of the centre, so the outline will not line up with the parts. '
                     'Centre it, or leave the surroundings (a wall, window or table) out of the model given to the install guide.' % (pos[0], pos[2]))
    if abs(sz[0] - w) > max(40, 0.3 * w) or abs(sz[2] - L) > max(40, 0.3 * L):
        notes.append('The model\'s "body" piece is %d wide and %d deep, but the inside is %d x %d mm as the build lies on the table. '
                     'The outline will not line up. A case that hangs on a wall is built lying on its back: give the install guide a model of the case lying flat, or leave "model" out.' % (sz[0], sz[2], w, L))
    return notes


def fail(errors):
    print('NOT BUILT: %d problem(s) to fix in the spec:' % len(errors))
    for e in errors:
        print('  - ' + e)
    return 1


if __name__ == '__main__':
    sys.exit(run_safely(main))
