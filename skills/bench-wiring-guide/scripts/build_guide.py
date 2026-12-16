#!/usr/bin/env python3
"""Check a wiring-guide spec and build the 3D guide page from it.

Usage:  python3 build_guide.py spec.json out.html

The script refuses to write the page when the spec has an error, so a guide
that reaches the user has passed every check below. It also writes the
safety-check list and the schematic into the page from the wiring itself.
"""
import json
import re
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import looks  # noqa: E402
import libmap  # noqa: E402
from boards import (BOARDS, BOARD_IDS, DEFAULT_BOARD, bb_geometry, canon, pin_label, gpio_to_pin,  # noqa: E402
                    ESP32_FLASH, ESP32_ADC2, ROW_LETTER)

PIN = {1: '3.3V', 2: '5V', 3: 'GPIO2', 4: '5V', 5: 'GPIO3', 6: 'GND', 7: 'GPIO4', 8: 'GPIO14', 9: 'GND', 10: 'GPIO15',
       11: 'GPIO17', 12: 'GPIO18', 13: 'GPIO27', 14: 'GND', 15: 'GPIO22', 16: 'GPIO23', 17: '3.3V', 18: 'GPIO24',
       19: 'GPIO10', 20: 'GND', 21: 'GPIO9', 22: 'GPIO25', 23: 'GPIO11', 24: 'GPIO8', 25: 'GND', 26: 'GPIO7',
       27: 'GPIO0', 28: 'GPIO1', 29: 'GPIO5', 30: 'GND', 31: 'GPIO6', 32: 'GPIO12', 33: 'GPIO13', 34: 'GND',
       35: 'GPIO19', 36: 'GPIO16', 37: 'GPIO26', 38: 'GPIO20', 39: 'GND', 40: 'GPIO21'}
COLORS = {'black', 'red', 'orange', 'yellow', 'green', 'blue', 'grey', 'white', 'purple', 'teal', 'brown'}
LABEL = {'max98357a': 'Amplifier', 'inmp441': 'Microphone', 'button': 'Button', 'led': 'LED', 'servo': 'Servo',
         'speaker': 'Speaker', 'module': 'Module', 'device': 'Device', 'dfplayer': 'MP3 player', 'resistor': 'Resistor'}
# typical peak current in mA, used only for the supply estimate
PEAK_MA = {'max98357a': 600, 'inmp441': 2, 'button': 0, 'led': 20, 'servo': 650, 'speaker': 0, 'module': 20, 'device': 0, 'dfplayer': 300, 'resistor': 0}
DFPLAYER_PINS = ['VCC', 'RX', 'TX', 'DAC_R', 'DAC_L', 'SPK_1', 'GND', 'SPK_2', 'IO_1', 'GND_2', 'IO_2', 'ADKEY_1', 'ADKEY_2', 'USB+', 'USB-', 'BUSY']
PI_MA = 500



def check_options(name, opts):
    """Real product listings for one part: up to 5, each with a title and a plain https product link (no tracking or affiliate tags)."""
    errs = []
    if not isinstance(opts, list) or not (1 <= len(opts) <= 5):
        return ['Part "%s": "options" must be a list of 1 to 5 listings.' % name]
    for i, o in enumerate(opts, 1):
        if not (isinstance(o, dict) and isinstance(o.get('title'), str) and o['title'].strip() and isinstance(o.get('url'), str)):
            errs.append('Part "%s" option %d needs a "title" and a "url".' % (name, i)); continue
        u = o['url']
        if not u.startswith('https://') or ' ' in u:
            errs.append('Part "%s" option %d: the url must be a plain https link.' % (name, i))
        if re.search(r'[?&](tag|ref|aff|affiliate|utm_[a-z]+|ascsubtag|linkCode|camp|creative)=', u, re.I):
            errs.append('Part "%s" option %d: remove tracking or affiliate parameters from the url (%s).' % (name, i, u))
        for k in ('shop', 'specs', 'price', 'note'):
            if k in o and not isinstance(o[k], str):
                errs.append('Part "%s" option %d: "%s" must be text.' % (name, i, k))
    return errs

def part_info(p):
    """Return (pins, span, rules) for a placed part. span is (first_col, last_col) or None for off-board parts."""
    t, c = p.get('type'), p.get('col')
    if t == 'max98357a':
        pins = ['LRC', 'BCLK', 'DIN', 'GAIN', 'SD', 'GND', 'VIN', 'SPK+', 'SPK-']
        return pins, (c - 3, c + 3), {'gnd': ['GND'], 'power': ['VIN'], 'signal': ['LRC', 'BCLK', 'DIN'], 'max_v': {'VIN': 5.5}, 'source': {}, 'load': []}
    if t == 'inmp441':
        return ['SD', 'VDD', 'GND', 'SCK', 'WS', 'LR'], (c, c + 2), {
            'gnd': ['GND'], 'power': ['VDD'], 'signal': ['SD', 'SCK', 'WS'], 'max_v': {'VDD': 3.3}, 'source': {}, 'load': []}
    if t == 'button':
        # a 6 mm tactile button: legs 6.5 mm apart across the centre gap (rows e and f) and 4.5 mm along the row, so two columns apart
        return ['A', 'B'], (c, c + 2), {'gnd': [], 'power': [], 'signal': ['A', 'B'], 'max_v': {}, 'source': {}, 'load': []}
    if t == 'resistor':
        # lies flat in one row on the far side: legs in columns col and col+3
        return ['A', 'B'], (c, c + 3), {'gnd': [], 'power': [], 'signal': [], 'max_v': {}, 'source': {}, 'load': []}
    if t == 'led':
        return ['IN', 'GND'], (c, c + 4), {'gnd': ['GND'], 'power': [], 'signal': ['IN'], 'max_v': {}, 'source': {}, 'load': []}
    if t in ('module', 'device'):
        pins = list(p.get('pins') or [])
        roles = dict(p.get('roles') or {})
        ncol = (len(pins) + 1) // 2 if (t == 'module' and p.get('rows') == 2) else len(pins)   # a two-row module straddles the gap: half its pins per row
        if roles:
            return pins, ((c, c + ncol - 1) if t == 'module' else None), roles_to_rules(pins, roles, p)
        gnd = [x for x in pins if x.upper() in ('GND', 'G', '-')]
        power = [x for x in pins if x.upper() in ('VCC', 'VIN', 'VDD', '3V3', '3.3V', '5V', 'V+', '+')]
        rules = {'gnd': gnd, 'power': power, 'signal': [], 'max_v': dict(p.get('max_v') or {}), 'source': {}, 'load': []}
        if t == 'device':
            rules['load'] = [x for x in pins if x not in gnd and x not in power]
        return pins, ((c, c + ncol - 1) if t == 'module' else None), rules
    if t == 'servo':
        return ['GND', '5V', 'signal'], None, {'gnd': ['GND'], 'power': ['5V'], 'signal': ['signal'], 'max_v': {'5V': 6.0}, 'source': {}, 'load': []}
    if t == 'speaker':
        return ['+', '-'], None, {'gnd': [], 'power': [], 'signal': ['+', '-'], 'max_v': {}, 'source': {}, 'load': []}
    if t == 'dfplayer':
        # DFPlayer Mini: two rows of 8 pins straddling the centre gap; pins 1-8 (VCC ... SPK_2) on the far row, 9-16 on the near row
        return list(DFPLAYER_PINS), (c, c + 7), {'gnd': ['GND'], 'power': ['VCC'], 'signal': ['RX', 'TX'], 'max_v': {'VCC': 5.5}, 'source': {},
                                                 'load': ['SPK_1', 'SPK_2']}
    return None, None, None


ROLE_NAMES = ('power', 'gnd', 'signal', 'load', 'source', 'free')
MAINS_RE = re.compile(r'\bmains\b|\b(?:100|110|115|120|127|220|230|240)\s*v(?:ac)?\b|\blive (?:wire|lead|terminal|to)\b|\bneutral\b'
                      r'|\bextension (?:lead|cord)\b|\bac (?:lamp|plug|power|outlet|socket|mains)\b', re.I)
# wall sockets are fine when the text is about the Pi's plug-in USB supply
SOCKET_RE = re.compile(r'\bwall (?:socket|outlet|plug)\b|\bpower outlet\b|\bplug socket\b', re.I)
MAINS_MSG = ('this guide only designs low-voltage circuits, so it never wires mains (household power). Switch a mains lamp or appliance with a '
             'certified smart plug that the Pi controls over the network, or use a USB or battery light switched by the relay instead. '
             'If the text only names a ready-made plug-in adapter, say "USB power supply" instead.')


def mains_hits(texts):
    """Return the texts that describe mains wiring (household power)."""
    return [t for t in texts if isinstance(t, str) and (MAINS_RE.search(t) or (SOCKET_RE.search(t) and 'usb' not in t.lower()))]


def roles_to_rules(pins, roles, p):
    """roles: {"VM": "power", "GND": "gnd", "AIN1": "signal", "AO1": "load", "+": "source:7.4", "STBY": "free"}"""
    rules = {'gnd': [], 'power': [], 'signal': [], 'max_v': dict(p.get('max_v') or {}), 'source': {}, 'load': [], 'bad': []}
    for pn in pins:
        r = str(roles.get(pn, 'signal'))
        if r.startswith('source:'):
            try:
                rules['source'][pn] = float(r.split(':', 1)[1])
            except ValueError:
                rules['bad'].append(pn)
        elif r in ('power', 'gnd', 'signal', 'load'):
            rules[r].append(pn)
        elif r == 'analog':     # an analogue output (a soil sensor's AOUT, a potentiometer's wiper): a signal the board reads with its ADC
            rules['signal'].append(pn)
            rules.setdefault('analog', []).append(pn)
        elif r != 'free':
            rules['bad'].append(pn)
    return rules


class Nets:
    def __init__(self):
        self.parent = {}

    def find(self, a):
        self.parent.setdefault(a, a)
        while self.parent[a] != a:
            self.parent[a] = self.parent[self.parent[a]]
            a = self.parent[a]
        return a

    def join(self, a, b):
        self.parent[self.find(a)] = self.find(b)

    def groups(self):
        out = {}
        for n in list(self.parent):
            out.setdefault(self.find(n), []).append(n)
        return list(out.values())


PI_B = True   # set by check(): the build's board is a Raspberry Pi
TYPES = ('max98357a', 'inmp441', 'button', 'led', 'module', 'servo', 'device', 'speaker', 'dfplayer', 'resistor')
SHAPES = ('box', 'motor', 'battery', 'stepper', 'pump', 'servo')
LED_COLORS = ('red', 'green', 'yellow', 'blue', 'white')
MOD_COLORS = ('blue', 'red', 'green', 'purple', 'black')
MAX_SUPPLY_V = 12.0
LAST = {}   # facts from the most recent check(), for the on-board builder


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float('inf')


def _str(v):
    return isinstance(v, str) and v.strip() != ''


def validate(spec):
    """Check the shape of the spec (types of every field) so the checks below never crash on bad input."""
    if not isinstance(spec, dict):
        return ['The spec must be one JSON object {...}.']
    errors = []
    if 'board' in spec and spec['board'] not in BOARD_IDS:
        errors.append('Unknown board %r. Use one of: %s ("pi-zero-2w" is the default).' % (spec['board'], ', '.join('"%s"' % b for b in BOARD_IDS)))
    if 'wifi' in spec and not isinstance(spec['wifi'], bool):
        errors.append('"wifi" must be true or false.')
    for key in ('title', 'goal', 'power_label', 'code_intro', 'code_file', 'code', 'code_note', 'finish'):
        if key in spec and spec[key] is not None and not isinstance(spec[key], str):
            errors.append('"%s" must be text.' % key)
    for key in ('config', 'install'):
        if key in spec and not (isinstance(spec[key], list) and all(isinstance(x, str) for x in spec[key])):
            errors.append('"%s" must be a list of lines.' % key)
    if 'parts' in spec and not (isinstance(spec['parts'], list) and all(isinstance(x, dict) and _str(x.get('name')) for x in spec['parts'])):
        errors.append('"parts" must be a list of {"name": "...", "why": "..."}, each with a name.')
    for x in (spec.get('parts') or []):
        if isinstance(x, dict) and 'options' in x:
            errors.extend(check_options(x.get('name'), x['options']))
    _names = [str(x.get('name') or '') for x in (spec.get('parts') or []) if isinstance(x, dict)]
    if any(re.search(r'battery (holder|box|case)', n, re.I) for n in _names) and not any(re.search(r'batteries|\bcells\b', n, re.I) and not re.search(r'holder|box|case', n, re.I) for n in _names):
        print('BATTERIES MISSING: the parts list has a battery holder but not the batteries. Add them as their own part (for example "4 x AA batteries (alkaline)", "buy": false with a "note").')
    if spec.get('board') in (None, '', 'pi', 'pi-zero-2w') and spec.get('place') is not None and not any(re.search(r'micro ?sd|sd card', str(x.get('name') or ''), re.I) for x in (spec.get('parts') or []) if isinstance(x, dict)):
        print('SD CARD MISSING: a Raspberry Pi build needs a microSD card in the parts list (16 GB or more, A1 or faster); the Code tab starts by writing it.')
    nolist = [x.get('name') for x in (spec.get('parts') or []) if isinstance(x, dict) and not x.get('options') and x.get('buy') is not False]
    if nolist:
        print('NO EXACT LISTING for %d part(s): %s. Open real product pages, check each one matches the part (model, voltage, pins, what is included, in stock) and add them as "options"; for household items set "buy": false with a "note".' % (len(nolist), '; '.join(str(n) for n in nolist)))
    ec = spec.get('extra_checks')
    if ec is not None and not (isinstance(ec, list) and all(isinstance(c, dict) and c.get('status') in ('pass', 'watch') and _str(c.get('text')) for c in ec)):
        errors.append('"extra_checks" must be a list of {"status": "pass" or "watch", "text": "..."}.')
    plug = spec.get('pi_plug')
    if plug is not None and not (isinstance(plug, list) and all(_str(x) and len(x) <= 240 for x in plug)):
        errors.append('"pi_plug" must be a list of sentences, one per part that plugs straight into the Pi (a camera ribbon, a USB speaker).')
    place = spec.get('place')
    if not isinstance(place, list) or not place:
        errors.append('"place" must be a list of the parts to draw and wire.')
        place = []
    for i, p in enumerate(place, 1):
        if not isinstance(p, dict):
            errors.append('place entry %d must be an object {"id": ..., "type": ...}.' % i)
            continue
        pid = p.get('id')
        if not _str(pid):
            errors.append('place entry %d needs an "id" (short text).' % i)
            continue
        w = 'Part "%s"' % pid
        t = p.get('type')
        if t not in TYPES:
            errors.append('%s has unknown type %r. Use one of %s.' % (w, t, ', '.join(TYPES)))
            continue
        if t in ('max98357a', 'inmp441', 'button', 'led', 'module', 'dfplayer'):
            if not isinstance(p.get('col'), int) or isinstance(p.get('col'), bool):
                errors.append('%s needs a whole-number "col" (its breadboard column).' % w)
        if t in ('module', 'device'):
            pins = p.get('pins')
            if not (isinstance(pins, list) and pins and all(_str(x) for x in pins)):
                errors.append('%s needs "pins": a list of its pin names as text, for example ["VCC", "GND", "OUT"].' % w)
                continue
            roles = p.get('roles')
            if roles is not None and not (isinstance(roles, dict) and all(isinstance(v, str) for v in roles.values())):
                errors.append('%s: "roles" must be an object such as {"VCC": "power", "GND": "gnd"}.' % w)
            elif roles:
                for k in roles:
                    if k not in pins:
                        errors.append('%s: "roles" names pin %r, which is not in its "pins".' % (w, k))
            mv = p.get('max_v')
            if mv is not None and not (isinstance(mv, dict) and all(_num(v) and v > 0 for v in mv.values())):
                errors.append('%s: "max_v" must be an object such as {"VCC": 3.3}, with numbers in volts.' % w)
            elif mv:
                for k in mv:
                    if k not in pins:
                        errors.append('%s: "max_v" names pin %r, which is not in its "pins".' % (w, k))
            j = p.get('joined')
            if j is not None and not (isinstance(j, list) and all(isinstance(x, list) and len(x) == 2 and all(isinstance(y, str) for y in x) for x in j)):
                errors.append('%s: "joined" must be a list of pin pairs, such as [["IN-", "OUT-"]].' % w)
        if 'ma' in p and not (_num(p['ma']) and 0 <= p['ma'] <= 20000):
            errors.append('%s: "ma" must be its peak current in milliamps, 0 to 20000.' % w)
        if 'max_a' in p and not (_num(p['max_a']) and 0 < p['max_a'] <= 50):
            errors.append('%s: "max_a" must be the supply\'s rated current in amps, more than 0 and up to 50.' % w)
        if 'from' in p and not isinstance(p['from'], str):
            errors.append('%s: "from" must be the id of the supply part, as text.' % w)
        if 'label' in p and not isinstance(p['label'], str):
            errors.append('%s: "label" must be text.' % w)
        elif len(str(p.get('label') or '')) > 40:
            errors.append('%s: "label" is drawn on a small tag in the 3D view; keep it to 40 characters or fewer.' % w)
        if 'size' in p and not (isinstance(p['size'], list) and 1 <= len(p['size']) <= 3 and all(_num(v) and 1 <= v <= 400 for v in p['size'])):
            errors.append('%s: "size" must be [width, height, depth] in mm, each 1 to 400.' % w)
        if t == 'device' and 'shape' in p and p['shape'] not in SHAPES:
            errors.append('%s: "shape" must be one of %s.' % (w, ', '.join(SHAPES)))
        if t == 'led' and 'color' in p and p['color'] not in LED_COLORS:
            errors.append('%s: "color" must be one of %s.' % (w, ', '.join(LED_COLORS)))
        if t in ('module', 'device') and 'color' in p and p['color'] not in MOD_COLORS:
            errors.append('%s: "color" must be one of %s.' % (w, ', '.join(MOD_COLORS)))
    steps = spec.get('steps')
    if not isinstance(steps, list) or not steps:
        errors.append('"steps" must be a list of wiring steps.')
        steps = []
    for i, s in enumerate(steps, 1):
        w = 'Step %d' % i
        if not isinstance(s, dict):
            errors.append('%s must be an object with "title", "color", "text" and "wires".' % w)
            continue
        for key in ('title', 'text'):
            if key in s and not isinstance(s[key], str):
                errors.append('%s: "%s" must be text.' % (w, key))
        if 'labels' in s and not (isinstance(s['labels'], list) and len(s['labels']) == 2 and all(isinstance(x, str) for x in s['labels'])):
            errors.append('%s: "labels" must be two pieces of text: ["label at the from end", "label at the to end"].' % w)
        ws = s.get('wires')
        if not isinstance(ws, list):
            errors.append('%s: "wires" must be a list of {"from": ..., "to": ...}.' % w)
            continue
        for wi in ws:
            if not isinstance(wi, dict) or not isinstance(wi.get('from'), dict) or not isinstance(wi.get('to'), dict):
                errors.append('%s: each wire needs "from" and "to" endpoints, such as {"pi": 12} or {"part": "amp", "pin": "BCLK"}.' % w)
                continue
            for e in (wi['from'], wi['to']):
                if 'pi' in e and (not isinstance(e['pi'], int) or isinstance(e['pi'], bool)):
                    errors.append('%s: "pi" must be a physical pin number 1 to 40, not %r.' % (w, e['pi']))
                elif 'board' in e and not (isinstance(e['board'], (str, int)) and not isinstance(e['board'], bool) and str(e['board']).strip()):
                    errors.append('%s: "board" must be the pin\'s label as printed on the board, such as "D25" or "GND".' % w)
                elif 'rail' in e and not isinstance(e['rail'], str):
                    errors.append('%s: "rail" must be "3.3V", "5V" or "GND".' % w)
                elif 'pi' not in e and 'board' not in e and 'rail' not in e and not (isinstance(e.get('part'), str) and isinstance(e.get('pin'), str)):
                    errors.append('%s: an endpoint needs "pi", "rail", or "part" and "pin" as text.' % w)
    return errors


# Parts the library marks as unsupported, caught by name so they cannot slip in as a generic module or device.
# (Mains wiring is caught by mains_hits() on every label, part name and step text.)
UNSUPPORTED = [
    (r'hc[- ]?sr0?4(?!p)\b', 'The HC-SR04 echo pin outputs 5V, which would damage a GPIO pin. Use the 3.3V HC-SR04P or RCWL-1601, powered from 3.3V.'),
    (r'^(?!.*(neo-?pixel|ws281|sk6812|addressable|ws2815|apa102)).*(\b12 ?v\b.*\b(led|light|rgb) ?strip|\b(led|light|rgb) ?strip.*\b12 ?v\b|\b(5050|3528) (led )?strip)',
     'Plain 12V LED strips are not designed here. Use an addressable 5V strip (WS2812B / NeoPixel), which this guide wires with its own 5V supply.'),
    (r'^(?!.*(protected|protection|\bbms\b|power ?bank)).*(\b(18650|14500|16340|21700|26650|cr123a?)\b|\bli-?ion\b|\bli-?po\b|\blipo\b|lithium|\bli-?fe(po4)?\b)',
     'Bare lithium cells and home-made lithium packs are not designed here. Use an AA holder, a USB power bank, or a ready-made pack with built-in protection (say "protected" in its name).'),
]


CODE_DEV = re.compile(r'\b(Button|LED|PWMLED|Servo|AngularServo|OutputDevice|DigitalOutputDevice|PWMOutputDevice|InputDevice|DigitalInputDevice|'
                      r'Motor|DistanceSensor|MotionSensor|LineSensor|Buzzer|TonalBuzzer)\(((?:[^()]|\([^()]*\))*)\)')
CODE_KW = re.compile(r'\b(pin|forward|backward|enable|echo|trigger)\s*=\s*(\d+)')


def art(word):
    """'an ESP32', 'a Nano', 'a Uno' (said "you-no")."""
    return ('an ' if (word[:1] in 'AEIOaeio' and not word.startswith('Uno')) or re.match(r'S\d', word) else 'a ') + word   # "an S2 Mini" (said "ess")


def mains_msg(B):
    """The mains message, naming the build's own board."""
    return MAINS_MSG if B['pi'] else MAINS_MSG.replace('that the Pi controls', 'that %s controls' % B['the'])


# Which way a part pin's signal goes, judged from its type or its printed name: 'drive' means the board must drive it
# (an output pin is needed), 'read' means the board reads it. None when the name does not say.
DRIVE_RE = re.compile(r'^(IN\d*|[AB]IN\d|IN[AB]\d?|PWM[AB]?|STBY|EN[AB]?|TRIG(GER)?|DIN|DI|CS|SS|NSS|MOSI|SDI|SCK|SCLK|CLK|SCL|SDA|RXD?|'
                      r'DC|CE|CTRL|STEP|DIR|LRC|LRCLK|WS|BCLK|SET|PWM)$', re.I)
READ_RE = re.compile(r'^(OUT\d*|DOUT|D0|DO|AO|AOUT|ECHO|TXD?|MISO|SDO|INT\d*|IRQ|BUSY|ALERT|DRDY|SIG_OUT)$', re.I)
ANALOG_RE = re.compile(r'^(AO|AOUT|A_OUT|ANALOG|AN)$', re.I)


def pin_dir(q, pn):
    t = q['spec']['type']
    if t == 'servo':
        return 'drive' if pn == 'signal' else None
    if t == 'led':
        return 'drive' if pn == 'IN' else None
    if t == 'button':
        return 'read'
    if t == 'max98357a':
        return 'drive' if pn in ('LRC', 'BCLK', 'DIN') else None
    if t == 'inmp441':
        return 'drive' if pn in ('SCK', 'WS') else ('read' if pn == 'SD' else None)
    if t == 'dfplayer':
        return 'drive' if pn == 'RX' else ('read' if pn in ('TX', 'BUSY') else None)
    if pn in (q['rules'].get('analog') or []):
        return 'read'
    if DRIVE_RE.match(pn):
        return 'drive'
    if READ_RE.match(pn):
        return 'read'
    return None


def is_analog(q, pn, B):
    if pn in (q['rules'].get('analog') or []):
        return True
    return (not B['pi']) and q['spec']['type'] in ('module', 'device') and bool(ANALOG_RE.match(pn))


# Arduino sketch: functions whose first argument (or listed arguments) is a pin
INO_CALL = re.compile(r'\b(pinMode|digitalWrite|digitalRead|analogRead|analogWrite|tone|noTone|pulseIn|ledcAttachPin|ledcAttach|attach|'
                      r'attachInterrupt|Wire\.begin|Wire1\.begin|Serial[12]\.begin|esp_sleep_enable_ext0_wakeup|rtc_gpio_[a-z_]+|'
                      r'(?:SoftwareSerial|NewPing|DHT|OneWire)\s+\w+)\s*\(([^;{}]*?)\)', re.S)
INO_DEF = re.compile(r'#define\s+([A-Za-z_]\w*)\s+([A-Za-z_]\w*|\d+)\b|(?:const\s+|static\s+|constexpr\s+)*(?:unsigned\s+)?(?:int|uint8_t|byte|short|long|int8_t|uint16_t|int16_t|gpio_num_t)\s+'
                     r'([A-Za-z_]\w*)\s*=\s*([A-Za-z_]\w*|\d+)\s*;')
INO_IO = re.compile(r'\.(?:bck|ws|data_out|data_in|mck)_io_num\s*=\s*([A-Za-z_]\w*|\d+)|setPins\s*\(([^)]*)\)')


def code_pins(code, B, errors):
    """Pins an Arduino sketch uses: [(pin id or None, number or name, where it appears)]."""
    out = []
    if not code:
        return out
    stripped = re.sub(r'//[^\n]*|/\*.*?\*/', '', code, flags=re.S)
    names = {}
    for m in INO_DEF.finditer(stripped):
        k, v = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        names[k] = v

    def value(tok, depth=0):
        tok = tok.strip()
        tok = re.sub(r'^\(?\s*(?:uint8_t|int|gpio_num_t)\s*\)\s*', '', tok)
        if re.fullmatch(r'\d+', tok):
            return int(tok)
        if re.fullmatch(r'GPIO_NUM_\d+', tok):
            return int(tok[9:])
        if re.fullmatch(r'A[0-7]', tok) and B['family'] == 'arduino':
            return tok
        if re.fullmatch(r'A[0-2]', tok) and B['family'] == 'pico':
            return 26 + int(tok[1])
        if B['id'] == 'lolin-s2-mini' and re.fullmatch(r'A(?:1\d|\d)', tok):
            return int(tok[1:]) + 1
        if B['id'] == 'xiao-esp32c3' and re.fullmatch(r'D(?:10|\d)|A[0-3]|SDA|SCL', tok):
            return {'SDA': 'D4', 'SCL': 'D5'}.get(tok, 'D' + tok[1:] if tok[0] == 'A' else tok)
        if tok in ('LED_BUILTIN', 'BUILTIN_LED'):
            return 'LED_BUILTIN'
        if tok in names and depth < 5:
            return value(names[tok], depth + 1)
        return None

    def to_pin(v, analog=False):
        if v is None or v == 'LED_BUILTIN':
            return None, v
        if isinstance(v, str):
            return (v if v in B['pins'] else None), v
        if B['family'] == 'arduino':
            if analog and 0 <= v <= 7:
                return 'A%d' % v, 'A%d' % v
            return gpio_to_pin(B['id'], v), v
        return gpio_to_pin(B['id'], v), v

    stripped = re.sub(r'randomSeed\s*\(\s*analogRead\s*\([^)]*\)', 'randomSeed(0', stripped)   # reading a floating pin for a random seed is not a wire
    for m in INO_CALL.finditer(stripped):
        fn, args = re.sub(r'\s+\w+$', '', m.group(1)), m.group(2)
        parts_ = [a for a in re.split(r',', args)]
        if fn in ('Wire.begin', 'Wire1.begin'):
            idx = [0, 1] if len(parts_) >= 2 and parts_[0].strip() else []
        elif fn in ('Serial1.begin', 'Serial2.begin'):
            idx = [2, 3] if len(parts_) >= 4 else []
        elif fn in ('SoftwareSerial', 'NewPing'):
            idx = [0, 1]
        elif fn in ('DHT', 'OneWire'):
            idx = [0]
        elif fn == 'attachInterrupt':
            mm = re.search(r'digitalPinToInterrupt\s*\(\s*([^)]*)\)', args)
            if mm:
                v = value(mm.group(1))
                out.append(to_pin(v) + ('attachInterrupt(...)',))
            continue
        else:
            idx = [0]
        for i in idx:
            if i >= len(parts_):
                continue
            tok = parts_[i]
            if fn == 'attach' and i == 0 and not re.search(r'\w', tok):
                continue
            v = value(tok)
            if v is None:
                continue
            pid, shown = to_pin(v, analog=(fn == 'analogRead'))
            out.append((pid, shown, '%s(%s)' % (fn, args.strip()[:40])))
    for m in INO_IO.finditer(stripped):
        toks = [m.group(1)] if m.group(1) else m.group(2).split(',')
        for tok in toks:
            v = value(tok)
            if isinstance(v, int) and v >= 0:
                pid, shown = to_pin(v)
                out.append((pid, shown, 'I2S pins'))
    return out



# ---- names in the sketch must match what the wire reaches (TFT_CS on the screen's CS, not its DC), and SPI/serial wires must not be crossed
PIN_ROLE = {'CS': 'CS', 'SS': 'CS', 'NSS': 'CS', 'CE': 'CS', 'DC': 'DC', 'A0DC': 'DC', 'RST': 'RST', 'RESET': 'RST', 'RES': 'RST',
            'MOSI': 'MOSI', 'SDI': 'MOSI', 'DIN': 'MOSI', 'DI': 'MOSI', 'COPI': 'MOSI', 'MISO': 'MISO', 'SDO': 'MISO', 'DO': 'MISO', 'CIPO': 'MISO',
            'SCK': 'SCK', 'SCLK': 'SCK', 'CLK': 'SCK', 'SCL': 'SCL', 'SDA': 'SDA', 'TRIG': 'TRIG', 'ECHO': 'ECHO', 'BUSY': 'BUSY',
            'IN1': 'IN1', 'IN2': 'IN2', 'IN3': 'IN3', 'IN4': 'IN4', 'ENA': 'ENA', 'ENB': 'ENB', 'AIN1': 'AIN1', 'AIN2': 'AIN2', 'BIN1': 'BIN1', 'BIN2': 'BIN2',
            'PWMA': 'PWMA', 'PWMB': 'PWMB', 'DIO0': 'DIO0', 'G0': 'DIO0', 'IRQ': 'IRQ', 'INT': 'IRQ'}
NOT_PIN = re.compile(r'(COUNT|NUM|LEDS\b|PIXELS?\b|N_LEDS|HOUR|MINUTE|SECOND|_MS\b|MS$|DELAY|STEPS|SPEED|BAUD|ADDR|WIDTH|HEIGHT|SIZE|MAX|MIN|LEVEL|THRESH|DRY|WET|TIME|ANGLE|'
                     r'FREQ|RATE|BRIGHT|PERIOD|LIMIT|OFFSET|CHANNEL|INTERVAL|DIST|TEMP|VOLUME|PORT)', re.I)
HW_SPI = {'esp32-devkit': {23: 'MOSI', 19: 'MISO', 18: 'SCK'}, 'esp32-s3': {11: 'MOSI', 13: 'MISO', 12: 'SCK'}, 'lolin-s2-mini': {11: 'MOSI', 9: 'MISO', 7: 'SCK'},
          'xiao-esp32c3': {10: 'MOSI', 9: 'MISO', 8: 'SCK'}, 'arduino-nano': {11: 'MOSI', 12: 'MISO', 13: 'SCK'},
          'arduino-uno': {11: 'MOSI', 12: 'MISO', 13: 'SCK'}, 'arduino-uno-r4': {11: 'MOSI', 12: 'MISO', 13: 'SCK'}}


def pin_role(name):
    """The job a pin name stands for, from its last meaningful piece: 'SDI(MOSI)' -> MOSI, 'TFT_CS' -> CS, 'T_DO' -> MISO."""
    s = str(name).upper()
    inner = re.findall(r'\(([A-Z0-9_ ]+)\)', s)
    for cand in inner + [re.sub(r'\(.*?\)', '', s)]:
        toks = [t for t in re.split(r'[^A-Z0-9]+', cand) if t and t != 'PIN']
        for t in reversed(toks):
            if t in PIN_ROLE:
                return PIN_ROLE[t]
    return None


def serial_role(name):
    s = re.sub(r'\(.*?\)', '', str(name).upper())
    toks = [t for t in re.split(r'[^A-Z0-9]+', s) if t]
    for t in reversed(toks):
        if t in ('TX', 'TXD', 'TXO', 'TX0', 'TX1', 'TX2'):
            return 'TX'
        if t in ('RX', 'RXD', 'RXI', 'RX0', 'RX1', 'RX2'):
            return 'RX'
    return None


def side_word(text):
    s = str(text).upper()
    if re.search(r'(^|[^A-Z])(LEFT|L)([^A-Z]|$)', s):
        return 'LEFT'
    if re.search(r'(^|[^A-Z])(RIGHT|R)([^A-Z]|$)', s):
        return 'RIGHT'
    return None


def spi_part(q):
    """A part that talks SPI: it has a clock pin and a data pin."""
    roles = set(pin_role(pn) for pn in q.get('pins') or [])
    return 'SCK' in roles and bool(roles & {'MOSI', 'MISO'})



def is_i2c_pin(q, pn):
    """SDA/SCL on an I2C part. An SPI part (RC522 card reader and others print "SDA" on their chip-select pin) is not I2C."""
    if not re.fullmatch(r'SDA|SCL', str(pn), re.I):
        return False
    names = set(str(x).upper() for x in (q.get('pins') or []))
    return not (names & {'SCK', 'SCLK', 'MOSI', 'MISO', 'SDI', 'SDO'} and names & {'MOSI', 'MISO', 'SDI', 'SDO'})


def sketch_pin_checks(code, B, parts, nets, pin_ids_wired, bref, errors, watch):
    """Compare the sketch's named pins and serial/SPI calls with where the wires really go."""
    if not code or B['family'] == 'pi':
        return
    stripped = re.sub(r'//[^\n]*|/\*.*?\*/', '', code, flags=re.S)
    consts = {}
    for m in INO_DEF.finditer(stripped):
        k, v = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        consts[k] = v
    found = {}
    for k in consts:
        for pid_, shown, where_ in code_pins('const int X = %s;\npinMode(X, OUTPUT);' % k + '\n' + '\n'.join(
                'const int %s = %s;' % (a, b) for a, b in consts.items()), B, []):
            found[k] = (pid_, shown)
            break
    groups = nets.groups()

    def reach(pid):
        for g in groups:
            if ('pi', pid) in g:
                return [(n[1], n[2]) for n in g if n[0] == 'part']
        return []
    seen = set()
    for k, (pid, shown) in found.items():
        if pid is None or NOT_PIN.search(k):
            continue
        role = pin_role(k)
        looks_pin = role or re.search(r'PIN|BTN|BUTTON|LED|SERVO|RELAY|PUMP|SENSOR|BUZZ|MOTOR|LINE|TRIG|ECHO', k, re.I)
        if not looks_pin:
            continue
        if pid not in pin_ids_wired:
            if pid not in seen:
                errors.append('The sketch sets %s to %s (%s %s), but no wire goes there. Make the sketch and the wiring use the same pin.'
                              % (k, consts[k], B['short'], bref(pid)))
            seen.add(pid)
            continue
        ends = reach(pid)
        if role and ends:
            roles = [('CS' if (pn.upper() == 'SDA' and not is_i2c_pin(parts[pi_], pn)) else pin_role(pn)) for pi_, pn in ends]
            if all(roles) and role not in roles and not any(r in ('SDA', 'SCL') for r in roles + [role]):
                pp = ends[0]
                errors.append('The sketch calls %s "%s" (a %s pin), but %s %s is wired to %s\'s %s pin. Swap the two wires, or change the number in the sketch.'
                              % (bref(pid), k, role, B['short'], bref(pid), parts[pp[0]]['label'], pp[1]))
        sw = side_word(k)
        if sw and ends:
            other = 'RIGHT' if sw == 'LEFT' else 'LEFT'
            for part_id, pn in ends:
                if side_word(parts[part_id]['label']) == other:
                    errors.append('The sketch calls %s "%s" (%s), but %s %s is wired to "%s". Left and right are swapped: swap the two wires or the two numbers.'
                                  % (bref(pid), k, sw.lower(), B['short'], bref(pid), parts[part_id]['label']))
    # serial: SoftwareSerial(rx, tx) and SerialN.begin(baud, cfg, rx, tx) - the board's RX must meet the part's TX
    calls = [(m.group(1), [a.strip() for a in m.group(2).split(',')]) for m in
             re.finditer(r'\b(SoftwareSerial\s+\w+|Serial[12]\.begin)\s*\(([^;{}]*?)\)', stripped)]
    for fn, args in calls:
        pair = args[0:2] if fn.startswith('SoftwareSerial') else (args[2:4] if len(args) >= 4 else [])
        for tok, want_part, mine in zip(pair, ('TX', 'RX'), ('RX', 'TX')):
            tok = consts.get(tok, tok)
            res = code_pins('pinMode(%s, INPUT);' % tok, B, [])
            if not res or res[0][0] is None:
                continue
            pid = res[0][0]
            for part_id, pn in reach(pid):
                r = serial_role(pn)
                if r and r != want_part:
                    errors.append('%s uses %s %s as the board\'s %s, so it must go to %s\'s %s pin, but it goes to its %s pin. Swap the two serial wires '
                                  '(the board\'s RX meets the part\'s TX).' % (fn.split()[0], B['short'], bref(pid), mine, parts[part_id]['label'], want_part, pn))
    # I2C pins named in the sketch: Wire.begin(sda, scl) in that order
    for m in re.finditer(r'\bWire1?\.begin\s*\(\s*([A-Za-z_]\w*|\d+)\s*,\s*([A-Za-z_]\w*|\d+)', stripped):
        for tok, want in ((m.group(1), 'SDA'), (m.group(2), 'SCL')):
            res = code_pins('pinMode(%s, INPUT);' % consts.get(tok, tok), B, [])
            if not res or res[0][0] is None:
                continue
            pid = res[0][0]
            for part_id, pn in reach(pid):
                if is_i2c_pin(parts[part_id], pn) and pn.upper() != want:
                    errors.append('Wire.begin(%s, %s) uses %s %s as %s, but it is wired to %s\'s %s pin. The first number is SDA and the second SCL: swap them in the sketch or swap the two wires.'
                                  % (m.group(1), m.group(2), B['short'], bref(pid), want, parts[part_id]['label'], pn))
    # hardware SPI: data-in and data-out must not be crossed
    hw = HW_SPI.get(B['id'])
    custom_spi = re.search(r'SPI\.begin\s*\(\s*[^)\s]', stripped)
    if hw and not custom_spi:
        for g in groups:
            board = [n[1] for n in g if n[0] == 'pi']
            for bp in board:
                gnum = B['pins'].get(bp, {}).get('gpio') if isinstance(B['pins'].get(bp), dict) else None
                if gnum is None:
                    m = re.match(r'^(?:D|GPIO|IO)?(\d+)$', str(bp))
                    gnum = int(m.group(1)) if m else None
                job = hw.get(gnum)
                if job not in ('MOSI', 'MISO'):
                    continue
                for n in g:
                    if n[0] == 'part' and spi_part(parts[n[1]]):
                        r = pin_role(n[2])
                        if r in ('MOSI', 'MISO') and r != job:
                            errors.append('%s %s is the board\'s SPI %s (data %s), but it goes to %s\'s %s pin (data %s). The two SPI data wires are crossed: swap them.'
                                          % (B['short'], bref(bp), job, 'out' if job == 'MOSI' else 'in', parts[n[1]]['label'], n[2], 'in' if r == 'MOSI' else 'out'))
    # hardware serial pins: a part's TX on the board's TX is crossed
    for g in groups:
        for bp in [n[1] for n in g if n[0] == 'pi']:
            br = serial_role(bp)
            if not br:
                continue
            for n in g:
                if n[0] == 'part' and serial_role(n[2]) == br and not re.search(r'SoftwareSerial|Serial[12]\.begin', stripped):
                    errors.append('%s %s is the board\'s %s, and it goes to %s\'s %s pin. TX must meet RX: swap the two serial wires.'
                                  % (B['short'], bref(bp), br, parts[n[1]]['label'], n[2]))



TYPE_WORDS = {'speaker': r'speaker', 'button': r'button|switch|tactile', 'led': r'\bled', 'resistor': r'resistor', 'dfplayer': r'dfplayer|mp3',
              'max98357a': r'max98357|amplifier|\bamp\b', 'inmp441': r'inmp441|microphone|\bmic\b', 'servo': r'servo'}
STOP = set('the a an and with for to of in on module board sensor small mini pack set kit wire wires lead leads part parts its left right front back '
           'top bottom one two this that from your plus'.split())


def missing_from_parts(spec, parts):
    """Placed parts that no "parts" entry covers: the builder would never know to buy them."""
    entries = [(str(e.get('name') or '') + ' ' + str(e.get('buy') or '')).lower() for e in spec.get('parts') or [] if isinstance(e, dict)]
    blob = ' '.join(entries)
    out = []
    for pid, q in parts.items():
        s = q['spec']; ty = s.get('type')
        lab = str(q['label'])
        if lab.lower().strip() and any(lab.lower().strip() in e or e.strip() and e.split('  ')[0].strip() in lab.lower() for e in entries):
            continue
        if ty in TYPE_WORDS and re.search(TYPE_WORDS[ty], blob):
            continue
        lk = looks.look_of(lab, pid, s.get('look', ''), q['pins']) if ty in ('module', 'device') else ''
        if lk and any(looks.look_of(e, '', '', ()) == lk for e in entries):
            continue
        words = [w for w in re.findall(r'[a-z0-9][a-z0-9+-]{2,}', (lab + ' ' + str(s.get('look') or '')).lower()) if w not in STOP]
        if words and any(re.search(r'(?<![a-z0-9])' + re.escape(w), blob) for w in words):
            continue
        out.append(lab)
    return out

def check(spec):
    LAST.clear()
    errors = validate(spec)
    if errors:
        return errors, [], [], []
    errors, watch, passes = [], [], []
    bid = spec.get('board') or DEFAULT_BOARD
    B = BOARDS[bid]
    global PI_B
    PI_B = B['pi']
    LAST['board'] = bid
    the = B['the']                                   # "the Pi", "the ESP32", "the Nano", "the Uno"
    AN = art(B['short'])                             # "an ESP32", "a Nano", "a Uno"
    VIN_LAB = 'VSYS' if B.get('family') == 'pico' else '5V' if bid in ('esp32-s3', 'xiao-esp32c3') else 'VBUS' if bid == 'lolin-s2-mini' else 'VIN'
    The = the[0].upper() + the[1:]
    unsupported = UNSUPPORTED if B['logic'] < 4 else UNSUPPORTED[1:]   # a 5V HC-SR04 is fine on a 5V Arduino
    if not PI_B:
        unsupported = [(pat, msg.replace('would damage a GPIO pin', 'would damage %s pin (3.3V at most)' % art(B['short']))) for pat, msg in unsupported]
    for p in spec['place']:
        txt = ' '.join(str(p.get(k) or '') for k in ('id', 'label', 'name')).lower()
        for pat, msg in unsupported:
            if re.search(pat, txt):
                errors.append('Part "%s": %s' % (p['id'], msg))
    for p in spec.get('parts') or []:
        txt = str(p.get('name') or '').lower()
        for pat, msg in unsupported:
            if re.search(pat, txt):
                errors.append('Parts list "%s": %s' % (p['name'], msg))
    place = spec.get('place') or []
    steps = spec.get('steps') or []
    if not (isinstance(place, list) and all(isinstance(p, dict) for p in place)):
        errors.append('"place" must be a list of parts, each like {"id": "amp", "type": "max98357a", "col": 14}.')
    if not (isinstance(steps, list) and all(isinstance(st, dict) and isinstance(st.get('wires', []), list) and all(isinstance(w, dict) for w in st.get('wires', [])) for st in steps)):
        errors.append('"steps" must be a list of steps, each like {"title": "...", "color": "red", "text": "...", "wires": [{"from": {"pi": 2}, "to": {"rail": "5V"}}]}.')
    if errors:
        return errors, watch, passes, []
    if not PI_B:
        if spec.get('config'):
            errors.append('"config" holds lines for the Raspberry Pi\'s config.txt. The %s has no such file: leave "config" out and set everything up in the sketch.' % B['short'])
        if spec.get('pi_plug'):
            errors.append('"pi_plug" is for parts that plug straight into a Raspberry Pi (a camera ribbon, a USB speaker). The %s has no such sockets: wire the part on the breadboard instead.' % B['short'])
    parts = {}

    # ---- parts and placement
    spans, servos, speakers, servos_board = [], 0, 0, 0
    for p in place:
        pid = p.get('id')
        if not pid or pid in parts:
            errors.append('Every placed part needs its own unique "id" (problem with %r).' % pid)
            continue
        pins, span, rules = part_info(p)
        if pins is None:
            errors.append('Part "%s" has unknown type %r.' % (pid, p.get('type')))
            continue
        rules.setdefault('analog', [])
        if p['type'] == 'module' and p.get('rows') not in (None, 1, 2):
            errors.append('Module "%s": "rows" must be 1 or 2.' % pid)
        if p['type'] == 'module' and p.get('rows') == 2 and float(p.get('row_gap', 0.5)) not in (0.3, 0.5, 0.6, 0.7):
            errors.append('Module "%s": "row_gap" (inches between its two pin rows) must be 0.3, 0.5, 0.6 or 0.7.' % pid)
        if p['type'] == 'module' and not (1 <= len(pins) <= 22):
            errors.append('Module "%s" needs between 1 and 22 pins (a PCA9685 with all 16 channels listed has 22).' % pid)
        if p['type'] == 'device' and not (1 <= len(pins) <= 12):
            errors.append('Device "%s" needs between 1 and 12 pins.' % pid)
        if len(set(pins)) != len(pins):
            errors.append('Part "%s" lists the same pin name twice.' % pid)
        for pn in rules.get('bad', []):
            errors.append('Part "%s" pin %s has an unknown role. Use power, gnd, signal, load, free or source:<volts>%s.' % (pid, pn, '' if PI_B else ', or analog'))
        if span is not None:
            if not isinstance(p.get('col'), int):
                errors.append('Part "%s" needs a whole-number "col".' % pid)
                continue
            if span[0] < 1 or span[1] > 66:
                errors.append('Part "%s" does not fit on the breadboard (columns %d to %d; the board has 1 to 66).' % (pid, span[0], span[1]))
            spans.append((span[0], span[1], pid))
        servos += p['type'] == 'servo'
        servos_board += p['type'] == 'servo' and not p.get('from')   # a servo on its own pack cannot dip the board's 5V
        speakers += p['type'] == 'speaker'
        parts[pid] = {'spec': p, 'pins': pins, 'rules': rules, 'label': p.get('label') or LABEL[p['type']]}
    spans.sort()
    for (a0, a1, an), (b0, b1, bn) in zip(spans, spans[1:]):
        if b0 <= a1 + 1:
            errors.append('Parts "%s" and "%s" overlap or touch. Leave at least one empty column between parts.' % (an, bn))
    # the 3D page draws each module like the real board, often wider than its row of pins: those boards must not overlap either
    if not errors:
        drawn = []
        for s0, s1, pid in spans:
            q = parts.get(pid)
            if q and q['spec']['type'] == 'module':
                lk = looks.look_of(q['label'], pid, q['spec'].get('look', ''), q['pins'])
                d0, d1 = (s0, s1 + 1) if q['spec'].get('rows') == 2 else looks.footprint_cols(s0, len(q['pins']), lk)
                drawn.append((min(s0, d0), max(s1, d1), pid, True))
            else:
                drawn.append((s0, s1, pid, False))
        if B.get('on_bb'):
            drawn.append((B['span'][0], B['span'][1], '__board__', False))
        spec['top_rail_blocked'] = [[a0, a1] for a0, a1, pid_, ism in drawn if ism and pid_ in parts
                                    and looks.covers_top_rails(looks.look_of(parts[pid_]['label'], pid_, parts[pid_]['spec'].get('look', ''), parts[pid_]['pins']))]
        drawn.sort()
        clash = any(b0 <= a1 and (am or bm) for i, (a0, a1, an, am) in enumerate(drawn) for b0, b1, bn, bm in drawn[i + 1:])
        if clash:
            # one layout that fixes every clash at once: keep the order, push each part right just enough
            plan, end = [], 0
            for s0, s1, pid, ism in sorted(drawn):
                if pid == '__board__':
                    end = max(end, s1); continue
                col = parts[pid]['spec']['col']
                left = col - s0          # how far the drawn board reaches left of its first pin
                new = max(col, end + 2 + left)
                plan.append((pid, col, new)); end = new + (s1 - col)
            moves = ['"%s" %d -> %d' % (pid, c, n) for pid, c, n in plan if n != c]
            if end > 66:
                errors.append('Some boards are drawn wider than their pins and the parts do not fit side by side on one breadboard (they need %d columns, '
                              'the board has 66). Put a large module (a screen, card reader or driver board) off the breadboard as a "device" wired '
                              'with female-to-male jumpers, or use fewer parts on this breadboard.' % end)
            elif moves:
                errors.append('Parts drawn like the real boards would sit on top of each other. Move them to these columns (their wires follow, '
                              'since wires name pins, not holes): ' + '; '.join(moves) + '.')
            drawn = []
        for i, (a0, a1, an, am) in enumerate(drawn):
            for b0, b1, bn, bm in drawn[i + 1:]:
                if b0 <= a1 and (am or bm):
                    nm = lambda x: B['name'] if x == '__board__' else parts[x]['label']
                    mover = bn if bn != '__board__' else an
                    q = parts[mover]['spec']
                    shift = a1 - b0 + 2 if mover == bn else 0
                    errors.append('"%s" is drawn like the real board and covers columns %d to %d, so it would sit on top of "%s" (columns %d to %d). '
                                  'Move "%s" to column %d or later (and its wires with it).'
                                  % (nm(an), a0, a1, nm(bn), b0, b1, nm(mover), q.get('col', 0) + max(shift, 1)))
    if B.get('on_bb'):
        c0, c1 = B['span']
        for a0, a1, an in spans:
            if a0 <= c1 + 1 and a1 >= c0:
                errors.append('Part "%s" (columns %d to %d) sits on or against the %s, which fills breadboard columns %d to %d. '
                              'Start it at column %d or later.' % (an, a0, a1, B['short'], c0, c1, c1 + 2))
    if servos > 3:
        errors.append('The bench layout has room for at most 3 servos.')
    if speakers > 1:
        errors.append('The bench layout has room for one speaker.')
    texts = ([p.get(k) for p in place if isinstance(p, dict) for k in ('label', 'name')] + [p.get('name') for p in (spec.get('parts') or []) if isinstance(p, dict)]
             + [t for st in steps if isinstance(st, dict) for t in (st.get('title'), st.get('text'))])
    for t in mains_hits(texts)[:3]:
        errors.append('Mains wiring: "%s": %s' % (t[:80], mains_msg(B)))
    if B['family'] == 'arduino':
        for pid, q in parts.items():
            t = q['spec']['type']
            nm = (q['label'] + ' ' + str(q['spec'].get('name') or '')).lower()
            if t in ('max98357a', 'inmp441') or re.search(r'max ?98357|inmp ?441|\bi2s\b', nm):
                errors.append('%s: the %s cannot run I2S audio parts (the MAX98357A amplifier or the INMP441 microphone): it has no I2S and too little memory '
                              'for sound. For sound clips use a DFPlayer Mini MP3 module (part type "dfplayer") with a small speaker; to record a voice, use '
                              'an ESP32 or a Raspberry Pi instead.' % (q['label'], B['name']))

    if bid == 'lolin-s2-mini':
        if re.search(r'SerialBT|BluetoothSerial|BTstack|BLEDevice|NimBLE|BluetoothHCI', re.sub(r'//[^\n]*', '', spec.get('code') or '')):
            errors.append('The sketch uses Bluetooth, but the S2 Mini (ESP32-S2) has no Bluetooth at all, only Wi-Fi. Control the build over Wi-Fi '
                          '("wifi": true), or use the ESP32 DevKit for Bluetooth.')
        code_ = re.sub(r'//[^\n]*', '', spec.get('code') or '')
        if re.search(r'\banalogRead\s*\(', code_) and not re.search(r'analogReadResolution\s*\(|8191', spec.get('code') or ''):
            errors.append('The sketch uses analogRead, but on the S2 Mini (ESP32-S2) it gives 0 to 8191, not 0 to 4095 as on other ESP32 boards, so a threshold '
                          'written for those would be wrong. Add analogReadResolution(12); in setup(), or write the thresholds for 0 to 8191 and say so in a comment.')
    if bid == 'xiao-esp32c3':
        if re.search(r'BluetoothSerial', re.sub(r'//[^\n]*', '', spec.get('code') or '')):
            errors.append('The sketch uses BluetoothSerial, but the XIAO ESP32C3 has no classic Bluetooth (only Bluetooth Low Energy). Control the build over Wi-Fi '
                          'instead ("wifi": true), or use the ESP32 DevKit for a Bluetooth serial app.')
    if B['family'] == 'pico':
        for pid, q in parts.items():
            t = q['spec']['type']
            nm = (q['label'] + ' ' + str(q['spec'].get('name') or '')).lower()
            if t in ('max98357a', 'inmp441') or re.search(r'max ?98357|inmp ?441|\bi2s\b', nm):
                errors.append('%s: this version does not set up I2S audio parts (the MAX98357A amplifier or the INMP441 microphone) on the Pico. For sound clips use a '
                              'DFPlayer Mini MP3 module (part type "dfplayer") with a small speaker; for a microphone or speech, use an ESP32 or a Raspberry Pi instead.' % q['label'])
        if re.search(r'SerialBT|BluetoothSerial|BTstack|BLEDevice|BluetoothHCI', re.sub(r'//[^\n]*', '', spec.get('code') or '')):
            errors.append('The sketch uses Bluetooth, which this version does not set up on the Pico. Control the build from a phone over Wi-Fi instead '
                          '(a small web page the Pico W serves, "wifi": true), or use an ESP32 for Bluetooth.')

    # ---- board endpoints: {"board": "<label>"} becomes the board's own pin id ({"pi": n} on the Pi)
    geo = {}
    if PI_B:
        named = {'GND': [6, 9, 14, 20, 25, 30, 34, 39], '3V3': [1, 17], '3.3V': [1, 17], '5V': [2, 4]}
        taken = [e['pi'] for st in steps for w in (st.get('wires') or []) if isinstance(w, dict)
                 for e in (w.get('from'), w.get('to')) if isinstance(e, dict) and isinstance(e.get('pi'), int)]
        gp = dict((v, k) for k, v in PIN.items() if v.startswith('GPIO'))
        for i, st in enumerate(steps, 1):
            for w in st.get('wires') or []:
                for e in (w.get('from'), w.get('to')):
                    if not (isinstance(e, dict) and 'board' in e):
                        continue
                    lab = str(e['board']).strip().upper().replace(' ', '')
                    n = None
                    if re.fullmatch(r'\d+', lab) and int(lab) in PIN:
                        n = int(lab)
                    elif re.fullmatch(r'GPIO\d+', lab) and lab in gp:
                        n = gp[lab]
                    elif lab in named:
                        free = [x for x in named[lab] if x not in taken]
                        n = (free or named[lab])[0]
                    if n is None:
                        errors.append('Step %d: the Raspberry Pi has no pin %r. Use a physical pin number such as "11", a GPIO name such as "GPIO17", or "GND", "3V3", "5V".' % (i, e['board']))
                        continue
                    taken.append(n)
                    del e['board']
                    e['pi'] = n
    else:
        multi = {}
        for pid_, p_ in B['pins'].items():
            multi.setdefault(p_['label'], []).append(pid_)
        pend, pend_ids = [], set()
        for i, st in enumerate(steps, 1):
            for w in st.get('wires') or []:
                for e in (w.get('from'), w.get('to')):
                    if not isinstance(e, dict):
                        continue
                    if 'pi' in e:
                        errors.append('Step %d: {"pi": %s} is a Raspberry Pi header pin, but this build uses the %s. Name the board\'s own pin as printed, '
                                      'for example {"board": "%s"}.' % (i, e['pi'], B['name'], 'D25' if bid == 'esp32-devkit' else 'GP15' if bid == 'pico-w' else 'IO4' if bid in ('esp32-s3', 'lolin-s2-mini') else 'D2'))
                        continue
                    if 'board' not in e:
                        continue
                    pid_, why = canon(bid, e['board'])
                    if not pid_:
                        errors.append('Step %d: %s' % (i, why[0].upper() + why[1:] if why.startswith('the ') else why))
                        continue
                    e['board'] = pid_
                    if len(multi.get(B['pins'][pid_]['label'], [])) > 1 and '.' not in pid_:
                        pend.append(e)
                        pend_ids.add(id(e))
        # the ESP32 leaves free holes on one side only: give them to the side with more wires
        if bid == 'esp32-devkit':
            cnt = {'top': 0, 'bottom': 0}
            for st in steps:
                for w in st.get('wires') or []:
                    for e in (w.get('from'), w.get('to')):
                        if isinstance(e, dict) and e.get('board') in B['pins'] and id(e) not in pend_ids:
                            cnt[B['pins'][e['board']]['row']] += 1
            free_side = 'bottom' if cnt['bottom'] > cnt['top'] else 'top'
            spec['board_free'] = free_side
        if B.get('on_bb'):
            geo = bb_geometry(bid, spec.get('board_free', 'top'))
        # a plain "GND" (or "RST") goes to the next pin of that name with room, on the free side first
        used = {}
        for st in steps:
            for w in st.get('wires') or []:
                for e in (w.get('from'), w.get('to')):
                    if isinstance(e, dict) and e.get('board') in B['pins'] and id(e) not in pend_ids:
                        used[e['board']] = used.get(e['board'], 0) + 1
        for e in pend:
            cands = multi[B['pins'][e['board']]['label']]
            if B.get('shield'):
                # a plain "5V" or "GND" on the shield: the power header first, then the V or G pin of a row whose S pin nothing uses, from row 13 down
                sig = {x['board'] for st in steps for w in (st.get('wires') or []) for x in (w.get('from'), w.get('to')) if isinstance(x, dict) and x.get('board') in B['pins'] and B['pins'][x['board']]['kind'] == 'IO'}
                cands = sorted(cands, key=lambda c: (B['pins'][c]['row'] != 'pow', c.split('.')[-1] in sig, B['pins'][c]['row'] != 'dig', -(B['pins'][c]['idx'] or 0)))
            if geo:
                cands = sorted(cands, key=lambda c: (geo[c]['flat'], -len(geo[c]['holes'])))
            room = [c for c in cands if used.get(c, 0) < (len(geo[c]['holes']) if geo and not geo[c]['flat'] else 1)]
            e['board'] = (room or cands)[0]
            used[e['board']] = used.get(e['board'], 0) + 1
    if errors:
        return errors, watch, passes, []

    def bref(key):
        """A board pin in messages: "pin 12" on the Pi, "D23" or "TX2 (GPIO17)" on other boards."""
        return ('pin %d' % key) if PI_B else pin_label(bid, key)

    def pkind(key):
        if PI_B:
            return PIN[key] if PIN[key] in ('5V', '3.3V', 'GND') else 'GPIO'
        k = B['pins'][key]['kind']
        return {'3V3': '3.3V', '5V': '5V', 'GND': 'GND', 'IO': 'GPIO', 'IOREF': '5V', 'VIN': 'VIN'}.get(k, 'CTRL')

    # ---- wires
    nets, pi_used, pin_uses, gnd_sides, wire_color, rail_first = Nets(), {}, {}, set(), {}, {}

    def node(e, other, where):
        if not isinstance(e, dict):
            errors.append('%s: an endpoint is missing.' % where)
            return None
        if 'pi' in e:
            n = e['pi']
            if n not in PIN:
                errors.append('%s: Pi pin %r does not exist (use physical pin numbers 1 to 40).' % (where, n))
                return None
            pi_used[n] = pi_used.get(n, 0) + 1
            return ('pi', n)
        if 'board' in e:
            n = e['board']
            pi_used[n] = pi_used.get(n, 0) + 1
            return ('pi', n)
        if 'rail' in e:
            r = e['rail']
            if r not in ('3.3V', '5V', 'GND'):
                errors.append('%s: unknown rail %r (use "3.3V", "5V" or "GND").' % (where, r))
                return None
            if r != 'GND':
                return ('rail', r)
            side = e.get('side')
            if side not in ('top', 'bottom'):
                side = 'top'
                if isinstance(other, dict) and other.get('part') in parts:
                    q = parts[other['part']]
                    t, pn = q['spec']['type'], other.get('pin')
                    side = 'top' if (t in ('button', 'led') or (t == 'inmp441' and pn in ('SD', 'VDD', 'GND'))
                                     or (t == 'dfplayer' and pn in DFPLAYER_PINS[:8])) else 'bottom'
                elif isinstance(other, dict) and other.get('board') in geo:
                    side = 'top' if geo[other['board']]['side'] < 0 else 'bottom'
            gnd_sides.add(side)
            rail_first.setdefault(side, where)
            return ('rail', 'GND', side)
        pid, pn = e.get('part'), e.get('pin')
        if pid not in parts:
            errors.append('%s: part %r is not in "place".' % (where, pid))
            return None
        if pn == 'L/R':
            pn = 'LR'
        if pn not in parts[pid]['pins']:
            errors.append('%s: %s has no pin %r (it has: %s).' % (where, parts[pid]['label'], pn, ', '.join(parts[pid]['pins'])))
            return None
        pin_uses[(pid, pn)] = pin_uses.get((pid, pn), 0) + 1
        return ('part', pid, pn)

    board_steps = []      # (step number, board pin ids it wires), for the ESP32's wiring order
    for i, s in enumerate(steps, 1):
        where = 'Step %d' % i
        if not s.get('title') or not s.get('text'):
            errors.append('%s needs a "title" and a "text".' % where)
        if s.get('color') not in COLORS:
            errors.append('%s: color %r is not one of %s.' % (where, s.get('color'), ', '.join(sorted(COLORS))))
        if not s.get('wires'):
            errors.append('%s has no wires.' % where)
        bp = []
        for w in s.get('wires') or []:
            if not isinstance(w, dict):
                errors.append('%s: each wire must be {"from": ..., "to": ...}.' % where)
                continue
            a, b = node(w.get('from'), w.get('to'), where), node(w.get('to'), w.get('from'), where)
            if a and b:
                nets.join(a, b)
                wire_color[a] = wire_color[b] = s.get('color')
            bp += [x[1] for x in (a, b) if x and x[0] == 'pi' and not PI_B]
        board_steps.append((i, bp))
    for n, cnt in (sorted(pi_used.items()) if PI_B else sorted(pi_used.items(), key=lambda kv: str(kv[0]))):
        if PI_B:
            if cnt > 1:
                errors.append('Pi pin %d (%s) has %d wires. A header pin takes one jumper: split on the breadboard instead.' % (n, PIN[n], cnt))
            continue
        room = (len(geo[n]['holes']) if not geo[n]['flat'] else 1) if geo else 1
        if B['pins'][n]['kind'] == 'NC':
            errors.append('The Uno\'s first power-header socket (NC on the R3, BOOT on the R4) is not for wiring. Use another pin.')
        if B.get('far_only') and geo and geo[n]['side'] > 0:
            errors.append('%s %s is on the near row of the %s, which this guide never wires: genuine boards and copies differ in width, so only the far row '
                          '(GND, 5V, IO14, IO13, IO12, IO11, IO10, IO9, IO46, IO3, IO8, IO18, IO17, IO16, IO15, IO7, IO6, IO5, IO4, RST, 3V3) has a free hole on every board. '
                          'Move this wire to a far-row pin.' % (B['short'], bref(n), B['short']))
            continue
        if B['pins'][n]['kind'] == 'KEEP':
            errors.append('Leave the %s\'s %s pin unconnected. %s' % (B['short'], bref(n), 'Pulling 3V3_EN low switches the whole board off.' if n == '3V3_EN'
                          else 'ADC_VREF is the reference for the analogue inputs, not a supply: take 3.3V for parts from the 3V3 pin.'))
        if cnt > room:
            where_ = ('one free hole beside it' if room == 1 else '%d free holes beside it' % room) if geo else 'one socket'
            errors.append('%s %s has %d wires but has room for %d (%s). %s'
                          % (B['short'], bref(n), cnt, room, where_, 'Use the V or G pin of another row instead: every V pin is the same 5V and every G pin the same ground.'
                             if B.get('shield') else 'Split on the breadboard instead, through a rail or a part\'s column.'))
    for (pid, pn), cnt in pin_uses.items():
        t = parts[pid]['spec']['type']
        limit = 2 if ((t == 'led' and pn == 'IN') or t == 'dfplayer') else 4
        if t == 'module' and parts[pid]['spec'].get('rows') == 2:   # the board covers the rows between its legs: only the outer holes are free
            limit = {0.3: 4, 0.5: 3, 0.6: 2, 0.7: 2}.get(float(parts[pid]['spec'].get('row_gap', 0.5)), 2)
        if t in ('max98357a', 'inmp441', 'button', 'led', 'module', 'dfplayer') and pn not in ('SPK+', 'SPK-') and cnt > limit:
            errors.append('%s %s has %d wires but its breadboard row has room for %d.' % (parts[pid]['label'], pn, cnt, limit))

    # ---- pins joined inside a part (a converter's two grounds, for example), and inside the board (the Uno's SDA and A4)
    for pid, q in parts.items():
        for pair in q['spec'].get('joined') or []:
            if len(pair) == 2 and all(x in q['pins'] for x in pair):
                nets.join(('part', pid, pair[0]), ('part', pid, pair[1]))
            else:
                errors.append('Part "%s": "joined" must list two of its own pins.' % pid)
        if q['spec']['type'] == 'dfplayer':
            nets.join(('part', pid, 'GND'), ('part', pid, 'GND_2'))
    for a_, b_ in B.get('joined') or []:
        if a_ in pi_used or b_ in pi_used:
            nets.join(('pi', a_), ('pi', b_))
    if B.get('shield'):
        # every V pin on the shield is one 5V track and every G pin one ground track
        for k_ in ('5V', 'GND'):
            same = [n for n in pi_used if B['pins'][n]['kind'] == k_]
            for n in same[1:]:
                nets.join(('pi', same[0]), ('pi', n))

    # ---- electrical checks on each net
    def kind(n):
        if n[0] == 'pi':
            return pkind(n[1])
        return None

    def vlabel(v):
        return '3.3V' if abs(v - 3.3) < 0.05 else ('%gV' % v)

    logic_max = 3.4 if B['logic'] < 4 else 5.25
    net_of, backfeed = {}, []
    LAST['backfeed'] = backfeed
    LAST['vin_power'] = []
    LAST['fed5'] = False
    for pid, q in parts.items():
        for pn, sv in q['rules']['source'].items():
            if not (1 <= sv <= MAX_SUPPLY_V) or sv != sv:
                mm = mains_msg(B)
                errors.append('%s %s: a supply output must be between 1 and %gV (low voltage only), not %r. %s' % (q['label'], pn, MAX_SUPPLY_V, sv, mm[0].upper() + mm[1:]))
        if q['rules']['source'] and not q['rules']['gnd']:
            errors.append('%s is a supply but none of its pins has the role "gnd". Mark its negative pin "gnd" so the checker can make sure it shares %s\'s ground.' % (q['label'], the))
    for g in nets.groups():
        src, ext = {}, []
        for n in g:
            k = kind(n)
            if k:
                src.setdefault(k, []).append(n)
            elif n[0] == 'part' and n[2] in parts[n[1]]['rules']['source']:
                ext.append((parts[n[1]]['rules']['source'][n[2]], n))
        ext_names = ', '.join('%s %s' % (parts[n[1]]['label'], n[2]) for _, n in ext)
        if 'VIN' in src:
            # VIN is the board's power input. On the ESP32 DevKit it also carries the USB 5V when nothing feeds it.
            if ext and B.get('no_vin_feed'):
                errors.append('%s feeds %s\'s 5V pin. That pin is joined to the USB socket, so a supply there needs a protection diode, which this guide does not add. '
                              'Power %s through its USB-C socket (a power bank works) and give motors or servos their own supply.' % (ext_names, the, the))
                src.pop('VIN')
            elif ext:
                lo, hi = B['vin']
                vv = max(v_ for v_, _ in ext)
                LAST['vin_power'].append(ext_names)
                if not (lo - 0.05 <= vv <= hi + 0.05):
                    hint = ''
                    if B['family'] == 'pico' and vv > hi:
                        hint = (' That is more than VSYS takes: four fresh alkaline AA cells are 6V. Use 3 x AA (4.5V), 4 x rechargeable NiMH AA (4.8V), or a USB power bank on the USB socket.')
                    elif B['family'] == 'arduino' and vv < lo:
                        hint = (' %s is too low for the %s\'s regulator, so its 5V would sag and it would reset. Power the %s from a USB power bank instead '
                                '(the motor pack can still feed the motors), or use a 6 x AA pack (9V) on VIN.' % (vlabel(vv), B['short'], B['short']))
                    elif vv > hi:
                        hint = ' That is more than its regulator takes. Use a lower-voltage pack.'
                    else:
                        hint = ' Use a supply in that range.'
                    errors.append('%s (%s) feeds %s\'s %s pin, which needs %g to %gV.%s' % (ext_names, vlabel(vv), the, VIN_LAB, lo, hi, hint))
                packs = ', '.join(sorted(set(parts[n[1]]['label'] for _, n in ext)))
                if bid == 'esp32-devkit':
                    watch.append('%s powers the ESP32 through VIN (5 to 12V) and its %s. Switch it off before you plug the ESP32 into a computer to upload.'
                                 % (packs, B['regulator']))
                elif bid == 'lolin-s2-mini':
                    watch.append('%s powers the S2 Mini through its VBUS pin (5V). VBUS is joined straight to the USB-C socket with no diode: always switch this supply off before you plug the S2 Mini into a computer, or it can push current into the computer\'s USB port.' % packs)
                elif bid == 'esp32-s3':
                    watch.append('%s powers the ESP32-S3 through its 5V pin. Switch it off before you plug the ESP32-S3 into a computer to upload.' % packs)
                elif B['family'] == 'pico':
                    watch.append('%s powers the Pico through VSYS (1.8 to 5.5V). Switch the pack off before you plug the Pico into a computer to upload, so the USB power cannot push '
                                 'current back into the batteries. VBUS (5V) is live only while USB is plugged in, so on batteries nothing can be powered from VBUS.' % packs)
                else:
                    watch.append('%s powers %s through VIN and its 5V regulator. The parts on the 5V pin then also run from this pack, through the regulator, which gets warm above about 300 mA.'
                                 % (packs, the))
            elif B['family'] == 'esp32':
                src.setdefault('5V', []).extend(src.pop('VIN'))
            else:
                others = [x for x in g if not (x[0] == 'pi' and pkind(x[1]) == 'VIN')]
                if others:
                    errors.append('%s %s is a power input (%g to %gV from a battery pack), not an output. Take 5V for parts from the %s pin instead.' % (B['short'], VIN_LAB, B['vin'][0], B['vin'][1], 'VBUS' if B['family'] == 'pico' else '5V'))
                src.pop('VIN')
        if 'CTRL' in src:
            ctl = [x[1] for x in src['CTRL']]
            if 'GND' in src and len(g) == 2:
                errors.append('%s %s is wired straight to ground, which holds %s in reset. Wire it through a push button, or leave it unconnected.' % (B['short'], bref(ctl[0]), the))
            if any(B['pins'][c]['kind'] == 'AREF' for c in ctl):
                watch.append('%s AREF is wired. Call analogReference(EXTERNAL) in setup() before the first analogRead(), or the board can be damaged.' % B['short'])
        vs = [5.0] * ('5V' in src) + [3.3] * ('3.3V' in src) + [5.0 if ('5V' in src and 4.5 <= v <= 5.5) else v for v, _ in ext]   # 4 NiMH cells (4.8V) on a 5V line are that 5V supply
        v = max(vs) if vs else None
        volts = None if v is None else ('5V' if abs(v - 5) < 0.05 else vlabel(v))
        names = sorted(set(k for k in src if k not in ('VIN', 'CTRL')))
        if 'GND' in src and v:
            errors.append('Short circuit: %s is wired to ground.' % (ext_names or volts))
        if len(set(round(x, 1) for x in vs)) > 1 and not ('VIN' in src and not ('5V' in src or '3.3V' in src)):
            errors.append('Two different supply voltages are wired together (%s).' % ', '.join(sorted(set(vlabel(x) for x in vs))))
        pi_power = [x for x in g if x[0] == 'pi' and kind(x) in ('5V', '3.3V')]
        if ext and pi_power and v and v > 5.25:
            if PI_B:
                errors.append('%s (%s) reaches the Pi\'s power pins, which take 5V at most. Use a 5V converter.' % (ext_names, vlabel(v)))
            else:
                errors.append('%s (%s) reaches %s\'s %s pin, which takes %s at most. Feed a battery pack through %s%s, never straight into the %s pin.'
                              % (ext_names, vlabel(v), the, bref(pi_power[0][1]), '5V' if pkind(pi_power[0][1]) == '5V' else '3.3V',
                                 VIN_LAB, ' (%g to %gV)' % B['vin'], bref(pi_power[0][1])))
        if 'GPIO' in src:
            gp = ', '.join(bref(n[1]) for n in src['GPIO'])
            if v and v > logic_max:
                if PI_B:
                    errors.append('%s reaches a GPIO pin (%s). GPIO pins accept 3.3V at most.' % (volts, gp))
                else:
                    errors.append('%s reaches %s pin (%s). Its pins accept %s at most.' % (volts, AN, gp, '3.3V' if B['logic'] < 4 else '5V'))
            if '3.3V' in src or 'GND' in src or ext or '5V' in src:
                if PI_B:
                    if '3.3V' in src or 'GND' in src or ext:
                        errors.append('A GPIO pin (%s) is wired straight to %s.' % (gp, ' and '.join([x for x in names if x != 'GPIO'] + ([ext_names] if ext else []))))
                elif not (v and v > logic_max):
                    errors.append('%s pin (%s) is wired straight to %s.' % (AN[0].upper() + AN[1:], gp, ' and '.join([x for x in names if x != 'GPIO'] + ([ext_names] if ext else []))))
            if len(src['GPIO']) > 1:
                if PI_B:
                    errors.append('Two GPIO pins are wired together (%s).' % gp)
                elif not (len(src['GPIO']) == 2 and set(x[1] for x in src['GPIO']) in [set(pr) for pr in (B.get('joined') or [])]):
                    errors.append('Two %s pins are wired together (%s).' % (B['short'], gp))
        ext_parts = sorted(set(n[1] for _, n in ext))
        if len(ext_parts) > 1:
            errors.append('Two separate supplies are wired together (%s). Each supply must feed its own parts; join only their grounds.' % ext_names)
        if ext and '3.3V' in src and not (v and v > 3.4):
            errors.append('%s is wired to %s\'s 3.3V pin. Never feed %s\'s 3.3V line from another supply.' % (ext_names, the, the))
        if ext and '5V' in src and len(vs) and max(vs) <= 5.25:
            backfeed.append(ext_names)
        loads = [n for n in g if n[0] == 'part' and n[2] in parts[n[1]]['rules'].get('load', [])]
        if loads and 'GPIO' in src:
            errors.append('%s is wired to a%s pin (%s). Motor, pump and switch outputs must never reach a%s pin.' % (
                ', '.join('%s %s' % (parts[n[1]]['label'], n[2]) for n in loads), ' GPIO' if PI_B else AN[1:],
                ', '.join(bref(n[1]) for n in src['GPIO']), ' GPIO' if PI_B else AN[1:]))
        dev_loads = [n for n in loads if parts[n[1]]['spec']['type'] == 'device' and not (re.search(r'relay', str(parts[n[1]]['label']), re.I) and re.fullmatch(r'COM\d?|NO\d?|NC\d?', str(n[2]), re.I))]   # a relay's own contacts switch the supply: that is the point
        if dev_loads and v:
            errors.append('%s is wired straight to %s. Motors, pumps, fans and other loads must go through a driver or relay, '
                          'on their own supply. (A switch or fuse in a supply line: give its pins the role "free" and list them in "joined".)' % (
                              ', '.join('%s %s' % (parts[n[1]]['label'], n[2]) for n in dev_loads), ext_names or ('%s\'s %s' % (the, volts))))
        for n in g:
            net_of[n] = {'volts': volts, 'v': v, 'gnd': 'GND' in src, 'gpio': [x[1] for x in src.get('GPIO', [])], 'ext': bool(ext),
                         'size': len(g), 'members': g}
            if n[0] == 'rail':
                need = n[1]
                ok = ('GND' in src) if need == 'GND' else (need in src)
                if not ok and need == '5V' and not PI_B and ext and v and 4.75 <= v <= 5.5:
                    ok = True   # a 5V supply (a buck converter, a USB lead) feeds the 5V rail, and the board takes its power from the rail
                if not ok:
                    side = (' (%s)' % n[2]) if need == 'GND' else ''
                    hint = ''
                    if need == 'GND':
                        if PI_B:
                            hint = (' %s uses it (a ground wire from a part picks the rail nearer that pin unless it has "side"). Add a step wiring Pi pin %d to the %s ground rail, '
                                    'or give that wire "side": "%s".' % (rail_first.get(n[2], 'A wire'), 9 if n[2] == 'bottom' else 6, n[2], 'top' if n[2] == 'bottom' else 'bottom'))
                        else:
                            hint = (' %s uses it (a ground wire from a part picks the rail nearer that pin unless it has "side"). Add a step wiring %s GND pin to the %s ground rail, '
                                    'or give that wire "side": "%s".' % (rail_first.get(n[2], 'A wire'), AN, n[2], 'top' if n[2] == 'bottom' else 'bottom'))
                    if PI_B:
                        errors.append('The %s rail%s is used but no Pi %s pin feeds it.%s' % (need, side, need, hint))
                    else:
                        feeder = {'5V': '5V' if B['family'] == 'arduino' else 'VBUS (USB 5V)' if bid == 'lolin-s2-mini' else '5V' if bid in ('esp32-s3', 'xiao-esp32c3') else 'VIN (USB 5V)',
                                  '3.3V': '3V3', 'GND': 'GND'}[need]
                        errors.append('The %s rail%s is used but no %s %s pin feeds it.%s' % (need, side, B['short'], feeder, hint))
                if need in ('5V', '3.3V') and volts and volts != need:
                    errors.append('The %s rail is fed with %s.' % (need, volts))

    for pid, q in parts.items():   # polarity of electrolytic capacitors and diodes, said once where they are wired
        lab_ = str(q.get('label') or ''); qt_ = q['spec'].get('type')
        if qt_ == 'device' and re.search(r'capacitor|\d ?(u|µ)f\b', lab_, re.I) and not re.search(r'ceramic', lab_, re.I):
            watch.append('%s: its minus leg is the shorter one, under the light stripe printed down its side. That leg goes to GND. Fitted backwards it can swell or burst.' % lab_)
        elif qt_ == 'device' and re.search(r'\bdiode\b|1N ?4\d\d\d|1N ?58\d\d', lab_, re.I):
            watch.append('%s: the end with the grey or white band goes to the + side (5V or the supply), the plain end to the part\'s - side. Backwards it shorts the supply.' % lab_)
    # one ground rail with parts on it but no wire to the board's ground: say that once, not once per part
    dead_gnd = set()
    for side_ in ('top', 'bottom'):
        rn = ('rail', 'GND', side_)
        if rn in nets.parent and not (net_of.get(rn) or {}).get('gnd') and not any(('GND rail (%s)' % side_) in e_ for e_ in errors):
            on_it = [n for g in nets.groups() if rn in g for n in g if n[0] == 'part']
            if on_it:
                dead_gnd.add(nets.find(rn))
                errors.append('The %s ground rail has parts on it (%s) but no wire joins it to %s\'s ground. Add a wire from a GND pin (or the other ground rail) to the %s ground rail, '
                              'or give those wires "side": "%s".' % (side_, ', '.join(sorted(set('%s %s' % (parts[n[1]]['label'], n[2]) for n in on_it)))[:160], the if not PI_B else 'the Pi', side_,
                                                                      'bottom' if side_ == 'top' else 'top'))
    for side_ in ('top', 'bottom'):
        rn = ('rail', 'GND', side_)
        if rn in nets.parent and not (net_of.get(rn) or {}).get('gnd'):
            dead_gnd.add(nets.find(rn))
    in_dead = lambda node: nets.find(node) in dead_gnd if node in nets.parent else False
    for pid, q in parts.items():
        r, lab = q['rules'], q['label']
        for pn in r['gnd']:
            st = net_of.get(('part', pid, pn))
            if in_dead(('part', pid, pn)):
                continue
            if not st or not st['gnd']:
                errors.append('%s %s is not connected to ground.%s' % (lab, pn, (' Join it to %s\'s ground so both sides share it.' % the) if r.get('source') else ''))
        for pn in r['power']:
            st = net_of.get(('part', pid, pn))
            if not st or not st['volts']:
                errors.append('%s %s is not connected to power.' % (lab, pn))
        for pn in r['signal']:
            if ('part', pid, pn) not in net_of:
                errors.append('%s %s is not connected.' % (lab, pn))
        for pn, mv in r['max_v'].items():
            st = net_of.get(('part', pid, pn))
            if st and st['v'] and st['v'] > float(mv) + 0.05:
                errors.append('%s %s is on %s but takes %sV at most.' % (lab, pn, st['volts'], mv))
        for pn in r.get('load', []):
            st = net_of.get(('part', pid, pn))
            if not st or st['size'] < 2:
                errors.append('%s %s is not connected.' % (lab, pn))
        for pn in r.get('source', {}):
            st = net_of.get(('part', pid, pn))
            if not st or st['size'] < 2:
                errors.append('%s %s (a supply output) is not connected to anything.' % (lab, pn))
        if q['spec']['type'] == 'servo':
            st = net_of.get(('part', pid, '5V'))
            if st and st['volts'] == '3.3V':
                errors.append('%s is powered from 3.3V. Servos need 5V.' % lab)
            st = net_of.get(('part', pid, 'signal'))
            if st and (st['v'] or st['gnd']):
                errors.append('%s signal is wired to %s. It needs a %s pin (or a servo driver channel).' % (lab, 'ground' if st['gnd'] else st['volts'], 'GPIO' if PI_B else 'signal'))
        if q['spec']['type'] == 'button':
            sa, sb = net_of.get(('part', pid, 'A')), net_of.get(('part', pid, 'B'))
            pull = ' (the Pi\'s built-in pull-up is used)' if PI_B else ' (%s\'s built-in pull-up is used: INPUT_PULLUP in the sketch)' % the
            if sa and sb:
                if (sa['v'] and sb['gnd']) or (sb['v'] and sa['gnd']):
                    errors.append('%s would short power to ground when pressed.' % lab)
                elif (sa['gpio'] and sb['v'] and sb['v'] > 3.4) or (sb['gpio'] and sa['v'] and sa['v'] > 3.4):
                    if PI_B:
                        errors.append('%s would send %s into GPIO pin %s when pressed. Wire its other leg to ground instead (the Pi\'s built-in pull-up is used).' % (
                            lab, (sb if sa['gpio'] else sa)['volts'], (sa['gpio'] or sb['gpio'])[0]))
                    else:
                        errors.append('%s would send %s into %s %s when pressed. Wire its other leg to ground instead%s.' % (
                            lab, (sb if sa['gpio'] else sa)['volts'], B['short'], bref((sa['gpio'] or sb['gpio'])[0]), pull))
                elif in_dead(('part', pid, 'A')) or in_dead(('part', pid, 'B')):
                    pass
                elif not ((sa['gpio'] and sb['gnd']) or (sb['gpio'] and sa['gnd'])):
                    errors.append('%s should have one leg on a%s pin and the other on ground%s.' % (lab, ' GPIO' if PI_B else AN[1:], pull))
        if q['spec']['type'] == 'dfplayer':
            rx = net_of.get(('part', pid, 'RX')) or {}
            via_res = any(n[0] == 'part' and parts.get(n[1], {}).get('spec', {}).get('type') == 'resistor'
                          for g in nets.groups() if ('part', pid, 'RX') in g for n in g)
            if rx.get('gpio') and not via_res:
                if B['family'] in ('arduino',) and not PI_B:
                    errors.append('%s RX goes straight to %s %s. From a 5V board it needs a 1k resistor in that wire: place a "resistor" part '
                                  '(value "1k") and wire board pin to one leg, the other leg to %s RX.' % (lab, B['short'], bref(rx['gpio'][0]), lab))
                else:
                    watch.append('%s RX: a 1k resistor in that wire (a "resistor" part) cuts hiss in the speaker.' % lab)
            watch.append('%s: copy the MP3 files to the card one at a time, in the order they should play (the player numbers them by copy order). '
                         'On a Mac, empty the card\'s hidden "._" files first or they count as songs.' % lab)
        if q['spec']['type'] == 'inmp441' and ('part', pid, 'LR') not in net_of:
            watch.append('%s L/R is not connected, so its channel is undefined. Wire it to ground for the left channel.' % lab)
        # logic pins on a supply line above 5V (a battery wired to a signal input)
        for pn in r['signal']:
            st = net_of.get(('part', pid, pn))
            if st and st['v'] and st['v'] > 5.25 and not (pn in r['max_v'] and float(r['max_v'][pn]) >= st['v']):
                errors.append('%s %s is a logic pin but is wired to %s. Logic pins take 3.3V or 5V; never wire a battery or motor supply to them.' % (lab, pn, st['volts']))
        # a speaker only ever connects to an amplifier's speaker outputs
        spk_pins = ['+', '-'] if q['spec']['type'] == 'speaker' else (['SPK+', 'SPK-'] if q['spec']['type'] == 'max98357a' else
                                                                       ['SPK_1', 'SPK_2'] if q['spec']['type'] == 'dfplayer' else [])
        for pn in spk_pins:
            st = net_of.get(('part', pid, pn))
            if st and (st['v'] or st['gnd'] or st['gpio']):
                if PI_B:
                    errors.append('%s %s is wired to %s. A speaker connects only to the amplifier\'s SPK+ and SPK- terminals, never to a Pi pin, power or ground.' % (
                        lab, pn, 'a GPIO pin' if st['gpio'] else ('ground' if st['gnd'] else st['volts'])))
                else:
                    errors.append('%s %s is wired to %s. A speaker connects only to the amplifier\'s or MP3 player\'s speaker outputs, never to a board pin, power or ground.' % (
                        lab, pn, ('%s pin' % AN) if st['gpio'] else ('ground' if st['gnd'] else st['volts'])))
        # a motor, pump, fan or other load must never run from the board's own 5V or 3.3V pins, whatever roles its pins were given
        if q['spec']['type'] == 'device' and (q['spec'].get('shape') in ('motor', 'pump', 'stepper') or
                                               re.search(r'motor|pump|\bfan\b|solenoid|heater|vibrat|actuator', lab.lower() + ' ' + pid.lower())):
            pi_v = sorted(set(m[1] for pn in q['pins'] for m in (net_of.get(('part', pid, pn)) or {}).get('members', [])
                              if m[0] == 'pi' and pkind(m[1]) in ('5V', '3.3V', 'VIN')), key=(None if PI_B else str))
            if pi_v and not (r['load'] and any(pn in r['load'] for pn in q['pins'])):
                if PI_B:
                    errors.append('%s is powered straight from the Pi\'s %s pin (pin %s). Motors, pumps and fans must go through a driver or relay, '
                                  'on their own supply, with grounds joined.' % (lab, PIN[pi_v[0]], ', '.join(str(x) for x in pi_v)))
                else:
                    errors.append('%s is powered straight from %s\'s %s pin. Motors, pumps and fans must go through a driver or relay, '
                                  'on their own supply, with grounds joined.' % (lab, the, bref(pi_v[0])))
        # an echo or output pin of a board powered from 5V (an HC-SR04 by another name) gives 5V into a 3.3V pin
        if q['spec']['type'] in ('module', 'device') and not r['source'] and B['logic'] < 4:
            pv5 = [st for st in (net_of.get(('part', pid, pn)) for pn in r['power']) if st and st['v'] and st['v'] > 3.4]
            for pn in q['pins']:
                st = net_of.get(('part', pid, pn))
                if pv5 and st and st['gpio'] and re.fullmatch(r'echo', pn, re.I):
                    if PI_B:
                        errors.append('%s %s outputs %s (its supply) into GPIO pin %s, which takes 3.3V at most. Power the sensor from 3.3V instead '
                                      '(use one made for 3.3V, such as the HC-SR04P or RCWL-1601).' % (lab, pn, pv5[0]['volts'], st['gpio'][0]))
                    else:
                        errors.append('%s %s outputs %s (its supply) into %s %s, which takes 3.3V at most. Power the sensor from 3.3V instead '
                                      '(use one made for 3.3V, such as the HC-SR04P or RCWL-1601), or use an Arduino, whose pins take 5V.' % (lab, pn, pv5[0]['volts'], B['short'], bref(st['gpio'][0])))
        # an enable or standby pin wired to a board pin that the code never sets: the part stays asleep
        code_ = str(spec.get('code') or '')
        if code_.strip():
            for pn in q['pins']:
                if not re.fullmatch(r'STBY|STANDBY|EN|ENA|ENB|EN[12]|SLEEP|SLP|NSLEEP|RST|RESET|OE', pn, re.I):
                    continue
                for g in (net_of.get(('part', pid, pn)) or {}).get('gpio', []):
                    num = re.sub(r'\D', '', str(g))
                    if num and not re.search(r'(?<![\w.])(%s|%s)(?![\w.])' % (re.escape(str(g)), num), code_):
                        watch.append('%s %s goes to %s, but the code never mentions that pin, so nothing will set it. %s stays %s. Set the pin in the code (HIGH to run), or wire %s to the 3.3V or 5V rail if it should always be on.'
                                     % (lab, pn, 'GPIO pin %s' % g if PI_B else bref(g), lab, 'asleep or off' if re.match(r'(STBY|STANDBY|EN|SLEEP|SLP|NSLEEP)', pn, re.I) else 'in reset', pn))
        # a bare LED drawn as a device has no resistor
        if q['spec']['type'] == 'device' and re.search(r'\bleds?\b', lab.lower() + ' ' + pid.lower()) and 'resistor' not in lab.lower() \
                and not re.search(r'strip|ring|matrix|neo-?pixel|ws28|sk68|pixel|panel|bulb|lamp', lab.lower() + ' ' + str(q['spec'].get('look') or '')):
            errors.append('%s looks like a bare LED. Use the "led" part type, which has its 330 ohm resistor built in, so the %s pin is not overloaded.' % (lab, 'GPIO' if PI_B else B['short']))
        # a board powered from 5V whose pins go to a 3.3V pin: its outputs may be 5V
        if q['spec']['type'] in ('module', 'device') and not r['source'] and B['logic'] < 4:
            pv = [st for st in (net_of.get(('part', pid, pn)) for pn in r['power']) if st and st['v']]
            if pv and any(st['v'] > 3.4 for st in pv) and not any(abs(st['v'] - 3.3) < 0.05 for st in pv):
                gp = sorted(set(g for pn in q['pins'] for g in (net_of.get(('part', pid, pn)) or {}).get('gpio', [])), key=(None if PI_B else str))
                if not PI_B and all(pin_dir(q, pn) == 'drive' for pn in q['pins'] if (net_of.get(('part', pid, pn)) or {}).get('gpio')):
                    gp = []      # only its inputs reach the board's pins: nothing comes back at 5V
                comp = re.search(r'tcrt|line[- ]?(sensor|track|follow)|ir (obstacle|sensor|avoid)|obstacle|flame|sound sens|mic(rophone)? module|ldr|light sensor module|lm393|comparator|rain|tilt|vibration|(?<!capacitive )soil moisture sensor module|hall', (lab + ' ' + str(q['spec'].get('look') or '')).lower()) and 'capacitive' not in lab.lower()
                do_gp = [g for pn in q['pins'] if re.fullmatch(r'D0|DO|DOUT|OUT|D_?OUT', pn, re.I) for g in (net_of.get(('part', pid, pn)) or {}).get('gpio', [])]
                if comp and do_gp:   # these modules pull their output up to their own supply: 5V into a 3.3V pin
                    errors.append('%s is powered from %s, and its digital output is pulled up to that voltage, so %s %s would get %s; it takes 3.3V at most. '
                                  'Power the sensor from the %s\'s 3.3V pin instead (these modules work on 3.3V).' % (lab, pv[0]['volts'], 'GPIO pin' if PI_B else B['short'], ', '.join(str(x) if PI_B else bref(x) for x in do_gp), pv[0]['volts'], 'Pi' if PI_B else B['short']))
                    gp = []
                txt_ = (lab + ' ' + str(q['spec'].get('look') or '')).lower()
                if gp and re.search(r'\bpir\b|hc-?sr501|am312', txt_):
                    gp = []   # its output is 3.3V even on a 5V supply: safe
                if gp and (re.search(r'lcd|1602|2004|i2c backpack|pcf8574|oled|ssd1306|bme|bmp|rtc|ds3231', txt_) and any(re.fullmatch(r'SDA|SCL', pn, re.I) for pn in q['pins'])):
                    watch.append('%s is powered from %s and its I2C lines go to %s. Most of these boards have pull-up resistors to their own supply, so SDA and SCL sit at %s. Power it from 3.3V if it works there, '
                                 'or use a 4-channel I2C level shifter (or remove the pull-ups on the module) so the pins only see 3.3V.' % (lab, pv[0]['volts'], 'the Pi' if PI_B else B['short'], pv[0]['volts']))
                    gp = []
                if gp:
                    if PI_B:
                        watch.append('%s is powered from %s and connects to GPIO pin%s %s. That is safe only for its inputs, or outputs that give 3.3V. '
                                     'Check the board\'s datasheet before connecting it.' % (lab, pv[0]['volts'], '' if len(gp) == 1 else 's', ', '.join(str(x) for x in gp)))
                    else:
                        watch.append('%s is powered from %s and connects to %s %s. That is safe only for its inputs, or outputs that give 3.3V. '
                                     'Check the board\'s datasheet before connecting it.' % (lab, pv[0]['volts'], B['short'], ', '.join(bref(x) for x in gp)))

        # ESP32 and Arduino: a part powered above 5.5V can send that voltage out of its output pins into the board's pin
        if not PI_B and q['spec']['type'] in ('module', 'device') and not r['source']:
            hv = [st for st in (net_of.get(('part', pid, pn)) for pn in r['power']) if st and st['v'] and st['v'] > 5.5]
            if hv:
                on_io = [pn for pn in q['pins'] if (net_of.get(('part', pid, pn)) or {}).get('gpio')]
                outs = [pn for pn in on_io if pin_dir(q, pn) == 'read' or is_analog(q, pn, B)]
                unk = [pn for pn in on_io if pn not in outs and pin_dir(q, pn) is None]
                lim = '3.3V' if B['logic'] < 4 else '5V'
                for pn in outs:
                    st = net_of[('part', pid, pn)]
                    errors.append('%s is powered from %s, so its %s output can carry up to %s into %s %s, which takes %s at most. Power it from the %s pin '
                                  'if it works at that voltage, or put a level shifter (or a voltage divider) between them.'
                                  % (lab, hv[0]['volts'], pn, hv[0]['volts'], B['short'], bref(st['gpio'][0]), lim, '3V3' if B['logic'] < 4 else '5V'))
                if unk and B['logic'] > 4:
                    watch.append('%s is powered from %s and connects to %s %s. That is safe only for its inputs, or outputs that give 5V at most. '
                                 'Check the board\'s datasheet before connecting it.' % (lab, hv[0]['volts'], B['short'],
                                                                                         ', '.join(bref(net_of[('part', pid, pn)]['gpio'][0]) for pn in unk)))
    # ---- what each board pin is used for, and the rules of that board
    if not errors:
        board_checks(spec, B, parts, net_of, nets, pi_used, geo, board_steps, errors, watch, passes, bref)

    # ---- pass list and supply estimate
    if not errors:
        if PI_B:
            passes += ['No Pi header pin is used twice.',
                       'Nothing sends 5V into a GPIO pin, and no power pin is shorted to ground.',
                       'Every power rail in use is fed from the matching Pi pin, and all grounds are joined.',
                       'Every part has its power, ground and signal pins connected.']
        else:
            passes += ['No %s pin has more wires than it has room for.' % B['short'],
                       ('Nothing sends more than 3.3V into %s pin, and no power pin is shorted to ground.' % AN) if B['logic'] < 4 else
                       ('Nothing sends more than 5V into %s pin, and no power pin is shorted to ground.' % AN),
                       'Every power rail in use is fed from the matching %s pin, and all grounds are joined.' % B['short'],
                       'Every part has its power, ground and signal pins connected.']
        if any(q['spec']['type'] == 'led' for q in parts.values()):
            passes.append('Each LED has a 330 ohm resistor in series.')
        if any(float(v) <= 3.6 for q in parts.values() for v in q['rules']['max_v'].values()):
            passes.append('Parts limited to 3.3V are powered from the 3.3V rail.')
    own = {}
    for pid, q in parts.items():
        f = q['spec'].get('from')
        if f:
            if f not in parts or not parts[f]['rules'].get('source'):
                errors.append('Part "%s": "from" must name a placed supply part (a part with a source pin).' % pid)
            else:
                own.setdefault(f, []).append(q)
    for f, qs in own.items():
        ma = sum(int(q['spec'].get('ma', PEAK_MA[q['spec']['type']])) for q in qs)
        cap = parts[f]['spec'].get('max_a')
        line = '%s: the parts it powers draw up to about %.1fA.' % (parts[f]['label'], ma / 1000.0)
        if cap:
            line += ' It is rated %sA%s' % (cap, ', which is enough.' if ma / 1000.0 <= float(cap) else '. That is not enough: choose a bigger supply.')
            if ma / 1000.0 > float(cap):
                errors.append('%s is rated %sA but its parts draw up to about %.1fA.' % (parts[f]['label'], cap, ma / 1000.0))
        watch.append(line)
    if any(q['rules'].get('source') for q in parts.values()):
        passes.append('Each separate supply stays on its own parts, shares ground with %s, and never reaches a%s pin.' % (the, ' GPIO' if PI_B else AN[1:] + ' signal'))
    if PI_B:
        total = PI_MA + sum(int(q['spec'].get('ma', PEAK_MA[q['spec']['type']])) for q in parts.values() if not q['spec'].get('from'))
        amps = total / 1000.0
        supply = max(2.5, -(-amps // 0.5) * 0.5)      # round up to the next half amp
        watch.append('Power: estimated peak draw is about %.1fA. Use a 5V supply rated %.1fA or more, not a phone charger.' % (amps, supply))
        if amps > 2.5:
            watch.append('That is more than the Pi\'s own power input is meant to carry. Do not move all the servos at full load together on the bench, '
                         'and for the finished build power the servos separately, as the install guide does.')
    else:
        on_board = [q for q in parts.values() if not q['spec'].get('from')]
        one_servo = sum(q['spec']['type'] == 'servo' for q in on_board) == 1
        # one small servo running unloaded draws about 250 mA; its 650 mA stall peak is a short spike (the capacitor watch covers it)
        total = B['base_ma'] + sum(int(q['spec'].get('ma', 250 if (one_servo and q['spec']['type'] == 'servo') else PEAK_MA[q['spec']['type']])) for q in on_board)
        vin = bool(LAST['vin_power'])
        LAST['board_ma'] = total
        fed5 = [n for n in pi_used if B['pins'][n]['kind'] == '5V' and (net_of.get(('pi', n)) or {}).get('ext')]
        LAST['fed5'] = bool(fed5)
        if fed5 and not vin:
            pass                                            # the supply on the 5V line is checked with everything it feeds, above
        elif vin:
            watch.append('Power: %s and the parts it feeds draw up to about %d mA from the battery on %s. You still need a USB cable to upload the sketch.' % (the, total, VIN_LAB))
        else:
            watch.append('Power: %s and the parts it feeds draw up to about %d mA, all through its %s lead. A USB power bank or a 5V USB supply rated 1A or more '
                         'is enough; a computer\'s USB port gives only about 500 mA.' % (the, total, B['usb']))
            if B['family'] == 'arduino' and total > 500:
                errors.append('%s and the parts on its 5V pin draw up to about %d mA, but its USB input has a 500 mA fuse. Power the motors, servos or '
                              'other big loads from a separate supply, with grounds joined.' % (The, total))
    for names in backfeed:
        if PI_B:
            watch.append('%s feeds the Pi through its 5V pin, which has no fuse or reverse protection. Never plug USB power into the Pi at the same time, '
                         'and switch this supply off before connecting the Pi to a computer.' % names)
        else:
            watch.append('%s feeds %s through its 5V pin, which skips its regulator and protection. Never plug USB into %s at the same time, '
                         'and switch this supply off before connecting it to a computer.' % (names, the, the))
        # the page draws the board's own supply as power_label, "5V USB power" when it is not given
        usb = [x for x in [spec.get('power_label') or '5V USB power'] + [p.get('name', '') for p in spec.get('parts') or []]
               if (re.search(r'usb|official|wall|plug', x, re.I) and re.search(r'power|supply|charger|bank|adapter', x, re.I))
               or re.search(r'power ?bank', x, re.I)]
        if usb:
            if PI_B:
                errors.append('%s feeds the Pi\'s 5V pin, but the spec also powers the Pi from "%s". Two supplies on the 5V line fight each other: '
                              'use one or the other.' % (names, usb[0]))
            else:
                errors.append('%s feeds %s\'s 5V pin, but the spec also powers %s from "%s". Two supplies on the 5V line fight each other: '
                              'use one or the other.' % (names, the, the, usb[0]))
    if servos_board:
        if PI_B:
            watch.append('A moving servo can dip the 5V line and cause %sa Pi restart. If that happens, add a 470 to 1000 ' % (
                         'a speaker buzz or ' if any(p.get('type') in ('speaker', 'max98357a') for p in spec.get('place') or []) else '') +
                         'microfarad capacitor across the 5V and ground rails, or power the servo separately with grounds joined.')
        else:
            watch.append('A moving servo can dip the 5V line and cause %s%s to reset. If that happens, add a 470 to 1000 ' % (
                         'a speaker buzz or ' if any(p.get('type') in ('speaker', 'max98357a', 'dfplayer') for p in spec.get('place') or []) else '', the) +
                         'microfarad capacitor across the 5V and ground rails, or power the servo separately with grounds joined.')

    # ---- the starter code must use the pins the wiring uses
    code = spec.get('code') if isinstance(spec.get('code'), str) else ''
    if PI_B:
        # gpiozero parts, first argument or pin=/forward=/backward=/enable=/echo=/trigger=
        wired = set(int(PIN[n][4:]) for n in pi_used if PIN[n].startswith('GPIO'))
        gpio_pin = dict((int(v[4:]), k) for k, v in PIN.items() if v.startswith('GPIO'))
        seen_gp = set()
        for m in CODE_DEV.finditer(code):
            args = m.group(2)
            nums = [int(n) for _, n in CODE_KW.findall(args)]
            first = re.match(r'\s*(\d+)\s*(,|$)', args)
            if first:
                nums.append(int(first.group(1)))
            for g in nums:
                if g in seen_gp:
                    continue
                seen_gp.add(g)
                if g not in gpio_pin:
                    errors.append('The starter code uses GPIO%d in %s(...), which the Pi does not have. gpiozero takes GPIO numbers, not pin numbers.' % (g, m.group(1)))
                elif g not in wired:
                    errors.append('The starter code uses GPIO%d (Pi pin %d) in %s(%s), but no wire goes to Pi pin %d. Make the code and the wiring use the same pin.'
                                  % (g, gpio_pin[g], m.group(1), args.strip(), gpio_pin[g]))
    else:
        wired_ids = set(pi_used)
        for a_, b_ in B.get('joined') or []:
            if a_ in wired_ids or b_ in wired_ids:
                wired_ids |= {a_, b_}
        seen = set()
        for pid_, shown, where_ in code_pins(code, B, errors):
            key = (pid_, str(shown))
            if key in seen:
                continue
            seen.add(key)
            if pid_ is None:
                if shown == 'LED_BUILTIN':
                    continue
                if isinstance(shown, int) and bid == 'esp32-devkit' and shown in ESP32_FLASH:
                    errors.append('The sketch uses GPIO%d in %s. GPIO6 to GPIO11 are wired to the ESP32\'s flash chip and can never be used.' % (shown, where_))
                else:
                    errors.append('The sketch uses pin %s in %s, which the %s does not have on its header.' % (shown, where_, B['name']))
                continue
            if pid_ not in wired_ids:
                errors.append('The sketch uses %s in %s, but no wire goes to %s %s. Make the sketch and the wiring use the same pin.'
                              % (bref(pid_), where_, B['short'], bref(pid_)))
        sketch_pin_checks(code, B, parts, nets, wired_ids, bref, errors, watch)
        add_, unk_ = libmap.needed(code, spec.get('libraries'))
        if add_:
            spec['libraries'] = list(spec.get('libraries') or []) + add_
            print('LIBRARY ADDED (the sketch includes them): ' + ', '.join(add_))
        for inc_ in unk_:
            print('UNKNOWN INCLUDE <%s>: add the exact Library Manager name that provides it to "libraries", or it will not compile.' % inc_)
        if code and not spec.get('code_file'):
            slug = re.sub(r'[^a-z0-9]+', '_', str(spec.get('title') or 'sketch').split(':')[0].lower()).strip('_')[:40] or 'sketch'
            spec['code_file'] = slug + '.ino'
    # a switch-like part (no power pin of its own) with a signal pin on a supply and another pin on ground shorts it when closed
    for pid, q in parts.items():
        if q['spec']['type'] not in ('module', 'device') or q['rules']['power'] or q['rules'].get('source'):
            continue
        hot = [pn for pn in q['rules']['signal'] if (net_of.get(('part', pid, pn)) or {}).get('volts') and not net_of[('part', pid, pn)]['gpio']]
        low = [pn for pn in q['pins'] if (net_of.get(('part', pid, pn)) or {}).get('gnd')]
        if hot and low:
            errors.append('%s has %s on %s and %s on ground: as a switch it would short the supply when pressed. Wire its signal pin to a%s pin instead.'
                          % (q['label'], hot[0], net_of[('part', pid, hot[0])]['volts'], low[0], ' GPIO' if PI_B else AN[1:]))

    # a chip or module whose power pins have no wire at all gets no power, and nothing on it works
    for pid, q in parts.items():
        if q['spec']['type'] not in ('module', 'device') or q['spec'].get('from') or q['rules'].get('source'):
            continue
        pw_ = [pn for pn in q['rules']['power'] if pn in q['pins']]
        if pw_ and not any(('part', pid, pn) in net_of for pn in pw_):
            errors.append('%s has no power: none of its power pins (%s) is wired. Add a step that wires %s to the supply it needs.'
                          % (q['label'], ', '.join(pw_), pw_[0]))
    # a bare LED needs a resistor in series, and an LED or an electrolytic capacitor must not be wired the wrong way round
    def _members(pid, pn):
        return (net_of.get(('part', pid, pn)) or {}).get('members') or []
    for pid, q in parts.items():
        if q['spec']['type'] not in ('module', 'device'):
            continue
        lab_ = str(q['label'])
        names = {str(pn).lower(): pn for pn in q['pins']}
        plus = next((names[k] for k in ('+', 'a', 'anode', 'pos', 'positive') if k in names), None)
        minus = next((names[k] for k in ('-', 'k', 'cathode', 'neg', 'negative') if k in names), None)
        is_led = re.search(r'\bLED\b', lab_, re.I) and not re.search(r'strip|ring|matrix|neopixel|ws2812|module|panel|bar|driver|7.?seg', lab_, re.I) and len(q['pins']) == 2
        is_cap = re.search(r'electrolytic|\d+ ?(u|\u00b5)F', lab_, re.I) and not re.search(r'ceramic', lab_, re.I) and len(q['pins']) == 2
        if (is_led or is_cap) and plus and minus:
            pn_, mn_ = net_of.get(('part', pid, plus)) or {}, net_of.get(('part', pid, minus)) or {}
            if pn_.get('gnd') and (mn_.get('volts') or mn_.get('gpio')):
                errors.append('%s is the wrong way round: its %s pin is on ground and its %s pin on %s. Swap its two pins (%s).'
                              % (lab_, plus, minus, mn_.get('volts') or 'a signal pin', 'the longer leg is +' if is_led else 'the stripe marks the - side'))
        if is_led:
            ok_r = any(parts.get(m[1], {}).get('spec', {}).get('type') in ('resistor', 'led') or re.search(r'resistor|ohm|\d+ ?[kK]?\u03a9', str(parts.get(m[1], {}).get('label', '')), re.I)
                       for pn in q['pins'] for m in _members(pid, pn) if m[0] == 'part' and m[1] != pid)
            if not ok_r:
                errors.append('%s has no resistor in series: an LED wired straight to a pin or supply burns out. Use the "led" part (it has its 330 ohm resistor), '
                              'or put a "resistor" (220 to 1k ohm) between the pin and the LED.' % lab_)
    # a solenoid, lock, valve or bare relay coil switched by a MOSFET needs a flyback diode across it, or the switch dies
    coil = [q['label'] for q in parts.values() if q['spec']['type'] == 'device' and re.search(r'solenoid|door lock|electric lock|electromagnet|\bvalve\b', q['label'], re.I)]
    have_d = re.search(r'diode|1N ?400\d|1N ?58\d\d|flyback|SS[13]4', ' '.join(str(e.get('name', '')) + ' ' + str(e.get('buy', '')) for e in spec.get('parts') or [] if isinstance(e, dict))
                       + ' '.join(q['label'] for q in parts.values()), re.I)
    if coil and not have_d:
        errors.append('%s is a coil: when it switches off it kicks back a high voltage that destroys the MOSFET or relay driving it. Add a flyback diode (1N4007, about $0.10) '
                      'to "parts", and say in the step that wires the coil where it goes: across the coil\'s two terminals, its silver stripe on the + side.' % coil[0])
    # a half-size breadboard has 30 columns: the layout must fit the board the parts list names
    far_col = max([s1 for s0, s1, _ in spans] + [0]) if spans else 0
    half = [str(e.get('name', '')) for e in spec.get('parts') or [] if isinstance(e, dict) and re.search(r'breadboard', str(e.get('name', '')), re.I)
            and re.search(r'half|400[- ]?(tie|point|hole)|mini', str(e.get('name', '')) + ' ' + str(e.get('buy', '')), re.I)]
    if half and far_col > 30:
        errors.append('The parts reach column %d, but "%s" is a half-size breadboard with 30 columns. List a full-size breadboard (830 holes, 63 columns) instead, '
                      'or move the parts closer together.' % (far_col, half[0]))
    for lab_ in missing_from_parts(spec, parts):
        errors.append('"%s" is placed and wired but is not in "parts", so the Parts list never tells the builder to buy it. Add a parts entry for it.' % lab_)
    for pid, q in parts.items():
        lk = looks.look_of(q['label'], pid, q['spec'].get('look', ''), q['pins']) if q['spec']['type'] in ('module', 'device') else ''
        if lk not in ('neopixel', 'ws2812'):
            continue
        strip = re.search(r'strip', q['label'] + ' ' + str(q['spec'].get('look') or ''), re.I)
        din = next((pn for pn in q['pins'] if re.fullmatch(r'(?i)din|di|data|d-?in|in', pn)), None)
        st = net_of.get(('part', pid, din)) if din else None
        via_r = None
        if din and ('part', pid, din) in nets.parent:
            for g in nets.groups():
                if ('part', pid, din) in g:
                    via_r = next((n[1] for n in g if n[0] == 'part' and parts[n[1]]['spec']['type'] == 'resistor'), None)
        if via_r:   # look through the resistor to the board pin
            other = 'B' if ('part', via_r, 'A') in next(g for g in nets.groups() if ('part', pid, din) in g) else 'A'
            st = net_of.get(('part', via_r, other)) or st
        if B['logic'] < 4 and st and st.get('gpio'):
            watch.append('%s: the board sends 3.3V data and a 5V strip wants about 3.5V. Most strips still work; if the colours flicker or the far end '
                         'stays dark, add a 74AHCT125 level shifter in the data wire (the steps WLED recommends).' % q['label'])
        watch.append(('%s: the resistor in the data wire protects the first LED; put it close to the strip. Add a 1000 microfarad capacitor across its 5V and GND at the '
                     'strip end.' if via_r else '%s: put a 330 ohm resistor in the data wire close to the strip, and a 1000 microfarad capacitor across its 5V and GND at the '
                     'strip end.') % q['label'] + ' Each LED can draw 60 mA at full white: %s' % (
                     'power a long strip from its own 5V supply sized for it (for example 60 LEDs: 5V 4A), grounds joined with the board.'
                     if strip else 'a ring of up to 16 LEDs is fine from the board\'s 5V.'))
        if strip:
            watch.append('%s: a strip ends in a 3-pin JST-SM plug or bare wires, which do not go into a breadboard. Use a JST-SM 3-pin pigtail '
                         '(male-to-female set) with its wires pushed into the breadboard, or solder male header pins to the strip\'s pads.' % q['label'])
    # ---- schematic rows: one per board-signal-to-part connection
    sch = []
    for g in nets.groups():
        gp = [n for n in g if n[0] == 'pi' and kind(n) == 'GPIO']
        if not PI_B:
            # the Uno's SDA socket and A4 are one pin: show it once
            seen_lab = []
            for n in gp:
                if not any(set((n[1], o)) in [set(pr) for pr in (B.get('joined') or [])] for o in seen_lab):
                    seen_lab.append(n[1])
            gp = [n for n in gp if n[1] in seen_lab]
        if len(gp) != 1:
            continue
        for n in sorted(x for x in g if x[0] == 'part'):
            sch.append({'pi': ('%s (pin %d)' % (PIN[gp[0][1]], gp[0][1])) if PI_B else bref(gp[0][1]), 'part': parts[n[1]]['label'], 'pin': n[2],
                        'color': wire_color.get(n) or wire_color.get(gp[0]) or 'grey'})
    sch.sort(key=lambda r: (r['part'], r['pin']))
    if not PI_B:
        LAST['board_power'] = 'vin' if LAST['vin_power'] else '5v' if LAST.get('fed5') else 'usb'
        spec['board_power'] = LAST['board_power']
        if not errors and geo:
            board_step_text(spec, B, geo, board_steps)
    LAST['groups'] = [list(g) for g in nets.groups()]
    LAST['parts'] = parts
    return errors, watch, passes, sch


def board_step_text(spec, B, geo, board_steps):
    """A board that plugs into the breadboard needs to be pressed in at the right moment: say so in the steps."""
    steps = spec.get('steps') or []
    if not steps:
        return
    fl = sorted(set(i for i, bp in board_steps if any(geo[n]['flat'] for n in bp)))
    LAST['flat_steps'] = fl
    rows = sorted(set(ROW_LETTER[(g['side'], g['row'])] for g in geo.values()))
    where = 'USB end at column 1, legs in rows %s and %s, across the centre gap' % (rows[0], rows[1])
    if B.get('far_only'):
        where = 'USB end at column 1, the row of legs with 5V and 3V3 in row b, across the centre gap'
    if fl:
        for i in fl:
            st = steps[i - 1]
            bits, offb = [], False
            offtypes = set(p_.get('id') for p_ in spec.get('place') or [] if isinstance(p_, dict) and p_.get('type') in ('device', 'servo', 'speaker'))
            for w in st.get('wires') or []:
                for e, o in ((w.get('from'), w.get('to')), (w.get('to'), w.get('from'))):
                    if isinstance(e, dict) and e.get('board') in geo and geo[e['board']]['flat']:
                        g = geo[e['board']]
                        bits.append('%s: row %s, column %d' % (pin_label(B['id'], e['board']), ROW_LETTER[(g['side'], g['holes'][0])], g['col']))
                        offb = offb or (isinstance(o, dict) and o.get('part') in offtypes)
            if offb:
                # the other end is off the breadboard: a short pre-cut jumper cannot reach it
                add = (' Use a thin solid-core wire here: push its end into the breadboard under where the %s goes (%s), bend it flat and lead it along the '
                       'breadboard out past the edge of the board: once the board is in, this side has no free hole.' % (B['short'], '; '.join(bits)))
            else:
                add = (' Use a short flat jumper wire here, laid on the breadboard under where the %s goes (%s): once the board is in, this side has no free hole.'
                       % (B['short'], '; '.join(bits)))
            if i == fl[-1]:
                add += ' Then press the %s into the breadboard on top of the flat wires: %s.' % (B['short'], where)
            if add.strip() not in st.get('text', ''):
                st['text'] = st.get('text', '') + add
    else:
        first = 'First press the %s into the left end of the breadboard: %s. ' % (B['short'], where)
        LAST['board_prefix'] = first
        if not steps[0].get('text', '').startswith(first):
            steps[0]['text'] = first + steps[0].get('text', '')


def board_checks(spec, B, parts, net_of, nets, pi_used, geo, board_steps, errors, watch, passes, bref):
    """Per-board pin rules: what each pin can do, the board's own limits, and its place on the breadboard."""
    bid = B['id']
    if B['pi']:
        # the Pi has no analogue inputs: only parts that say so with the "analog" role are checked, so older specs behave as before
        for pid, q in parts.items():
            for pn in q['rules'].get('analog') or []:
                st = net_of.get(('part', pid, pn))
                if st and st['gpio']:
                    errors.append('%s %s gives an analogue voltage, but the Raspberry Pi has no analogue inputs. Use a digital version of the sensor, '
                                  'an ADC module (such as an ADS1115 on I2C), or an ESP32 or Arduino.' % (q['label'], pn))
        return
    P = B['pins']
    wifi = spec.get('wifi') is True
    short = B['short']
    # board pin -> part pins on the same net
    on_pin = {}
    for pid, q in parts.items():
        for pn in q['pins']:
            st = net_of.get(('part', pid, pn))
            if st:
                for gid in st['gpio']:
                    on_pin.setdefault(gid, []).append((pid, pn))
    used_io = sorted(on_pin, key=lambda k: (P[k]['row'], P[k]['idx']))
    pin_ma = {}
    for gid in used_io:
        drive = [(pid, pn) for pid, pn in on_pin[gid] if pin_dir(parts[pid], pn) == 'drive']
        reads = [(pid, pn) for pid, pn in on_pin[gid] if pin_dir(parts[pid], pn) == 'read']
        analog = [(pid, pn) for pid, pn in on_pin[gid] if is_analog(parts[pid], pn, B)]
        buttons = [pid for pid, pn in on_pin[gid] if parts[pid]['spec']['type'] == 'button']
        caps = P[gid]['caps']
        name = bref(gid)
        desc = lambda lst: ', '.join('%s %s' % (parts[a]['label'], b) for a, b in lst)
        # a level shifter the wrong way round: its HV side gives 5V, its LV side only 3.3V
        for pid_, pn_ in on_pin[gid]:
            if re.fullmatch(r'HV\d+', pn_) and B['logic'] < 4:
                errors.append('%s %s is the 5V (HV) side of the level shifter, but it goes to %s %s, a 3.3V pin. Turn it round: the %s goes to an LV pin, '
                              'the 5V part to the matching HV pin.' % (parts[pid_]['label'], pn_, short, name, short))
            elif re.fullmatch(r'LV\d+', pn_) and B['logic'] > 4:
                errors.append('%s %s is the 3.3V (LV) side of the level shifter, but it goes to %s %s, a 5V pin. Turn it round: the %s goes to an HV pin, '
                              'the 3.3V part to the matching LV pin.' % (parts[pid_]['label'], pn_, short, name, short))
        # an analogue sensor needs the pin to itself: another part's signal on the same pin spoils the reading (the Uno's SDA socket is A4)
        others = [(a, b) for a, b in on_pin[gid] if (a, b) not in analog and not any(a == x for x, _ in analog)]
        if analog and others and gid not in [x for pr in (B.get('joined') or []) for x in pr[:1]]:
            errors.append('%s gives an analogue voltage on %s, but %s is on the same pin%s. An analogue sensor needs a pin of its own: move one of them.'
                          % (desc(analog), name, desc(others), ' (the Uno\'s SDA and SCL sockets are A4 and A5)' if B.get('joined') else ''))
        if bid == 'esp32-devkit':
            if 'input-only' in caps and drive:
                errors.append('%s is an input-only pin on the ESP32 (GPIO34 to GPIO39 cannot output), but %s needs a signal from it. '
                              'Use an output pin such as D25, D26, D27, D32 or D33.' % (name, desc(drive)))
            if 'input-only' in caps and buttons:
                errors.append('%s (GPIO34 to GPIO39) has no built-in pull-up, so %s would float. Wire the button to a pin such as D25, D26, D27, D32 or D33.'
                              % (name, parts[buttons[0]]['label']))
            g = P[gid]['gpio']
            if 'strap' in caps:
                watch.append({12: 'D12 (GPIO12) is a strapping pin: if the part on it pulls it high while the ESP32 starts, the ESP32 picks the wrong flash voltage and does not boot. Use another pin if you can.',
                              2: 'D2 (GPIO2) is a strapping pin and drives the onboard blue LED: it must not be held high while you upload, or the upload fails. Use another pin if you can.',
                              15: 'D15 (GPIO15) is a strapping pin: if it is held low while the ESP32 starts, the start-up messages on the serial monitor are silenced. Usually harmless.',
                              5: 'D5 (GPIO5) is a strapping pin: keep it from being pulled low while the ESP32 starts.',
                              0: 'GPIO0 is the BOOT strapping pin.'}.get(g, '%s is a strapping pin.' % name))
            if analog:
                if 'adc1' not in caps and 'adc2' not in caps:
                    errors.append('%s gives an analogue voltage, but %s cannot read one. Use an ADC1 pin: D32, D33, D34, D35, VP or VN.' % (desc(analog), name))
                elif 'adc2' in caps and wifi:
                    errors.append('%s gives an analogue voltage on %s, an ADC2 pin, and this build uses Wi-Fi ("wifi": true). ADC2 pins cannot read analogue '
                                  'while Wi-Fi is on. Use an ADC1 pin: D32, D33, D34, D35, VP or VN.' % (desc(analog), name))
                elif 'adc2' in caps:
                    watch.append('%s reads %s on %s, an ADC2 pin. ADC2 pins stop reading while Wi-Fi is on; if you add Wi-Fi later, move it to D32, D33, D34, D35, VP or VN.'
                                 % (short, desc(analog), name))
            if g in (1, 3):
                watch.append('%s also carries the USB serial link: unplug the part on it while you upload, or move it to another pin.' % name)
        elif bid == 'xiao-esp32c3':
            if 'boot' in caps and (buttons or reads or drive):
                watch.append('D9 is the XIAO\'s BOOT pin: if the part on it holds it low while the XIAO powers up, the XIAO waits for an upload and the build does not start. Use another pin if you can.')
            elif 'strap' in caps:
                watch.append('%s is a start-up (strapping) pin on the XIAO ESP32C3: a part that pulls it the wrong way at power-up can stop the board starting. Use another pin if you can.' % name)
            if analog and 'adc1' not in caps:
                errors.append('%s gives an analogue voltage, but %s cannot read one reliably. On the XIAO ESP32C3 use D0, D1 or D2 (A0, A1, A2).' % (desc(analog), name))
            for pid, pn in on_pin[gid]:
                if is_i2c_pin(parts[pid], pn) and pn.lower() not in caps:
                    errors.append('%s %s is on %s, but the XIAO\'s I2C %s is %s. Wire it there.' % (parts[pid]['label'], pn, name, pn.upper(), 'D4' if pn.upper() == 'SDA' else 'D5'))
        elif bid == 'lolin-s2-mini':
            g = P[gid]['gpio']
            if g == 46:
                errors.append('IO46 is not on the S2 Mini\'s headers.')
            if g in (19, 20):
                errors.append('IO19 and IO20 carry the S2 Mini\'s USB link and are not on its headers. Use another pin.')
            if analog:
                if 'adc1' not in caps and 'adc2' not in caps:
                    errors.append('%s gives an analogue voltage, but %s cannot read one. Use IO1 to IO10.' % (desc(analog), name))
                elif 'adc2' in caps and wifi:
                    errors.append('%s gives an analogue voltage on %s, an ADC2 pin, and this build uses Wi-Fi ("wifi": true). ADC2 pins cannot read analogue '
                                  'while Wi-Fi is on. Use IO1 to IO10.' % (desc(analog), name))
                elif 'adc2' in caps:
                    watch.append('%s reads %s on %s, an ADC2 pin. ADC2 pins stop reading while Wi-Fi is on; if you add Wi-Fi later, move it to IO1 to IO10.' % (short, desc(analog), name))
            if g == 15 and (buttons or reads):
                watch.append('IO15 also drives the S2 Mini\'s blue LED. Fine for an output; a button or sensor on it may read wrongly. Use another pin for inputs.')
        elif bid == 'esp32-s3':
            g = P[gid]['gpio']
            if g == 46 and (drive or reads or buttons):
                errors.append('IO46 is a strapping pin that must stay low while the ESP32-S3 starts, or it does not boot. Use another far-row pin such as IO4, IO5, IO6 or IO7.')
            elif 'strap' in caps:
                watch.append('%s is a strapping pin: the ESP32-S3 reads it as it starts. Use another pin if you can.' % name)
            if analog:
                if 'adc1' not in caps and 'adc2' not in caps:
                    errors.append('%s gives an analogue voltage, but %s cannot read one. Use IO4, IO5, IO6, IO7, IO8, IO9 or IO10.' % (desc(analog), name))
                elif 'adc2' in caps and wifi:
                    errors.append('%s gives an analogue voltage on %s, an ADC2 pin, and this build uses Wi-Fi ("wifi": true). ADC2 pins cannot read analogue '
                                  'while Wi-Fi is on. Use IO4, IO5, IO6, IO7, IO8, IO9 or IO10.' % (desc(analog), name))
                elif 'adc2' in caps:
                    watch.append('%s reads %s on %s, an ADC2 pin. ADC2 pins stop reading while Wi-Fi is on; if you add Wi-Fi later, move it to IO4 to IO10.' % (short, desc(analog), name))
        elif B['family'] == 'pico':
            if analog and 'adc' not in caps:
                errors.append('%s gives an analogue voltage, but %s cannot read one. On the Pico only GP26, GP27 and GP28 read analogue (A0, A1 and A2 in the sketch).'
                              % (desc(analog), name))
            for pid, pn in on_pin[gid]:
                if is_i2c_pin(parts[pid], pn) and pn.lower() not in caps:
                    errors.append('%s %s is on %s, but this guide puts the Pico\'s I2C %s on %s (the pins the Arduino core uses by default). Wire it there.' % (
                        parts[pid]['label'], pn, name, pn.upper(), 'GP4' if pn.upper() == 'SDA' else 'GP5'))
        else:
            if analog and 'adc' not in caps:
                errors.append('%s gives an analogue voltage, but %s is a digital pin. Analogue sensors go to %s.' % (
                    desc(analog), name, 'A0 to A7' if bid == 'arduino-nano' else 'A0 to A5'))
            if 'analog-only' in caps and (drive or buttons or [x for x in reads if x not in analog]):
                errors.append('%s on the Nano is an analogue input only: it has no digital output, no digitalRead and no pull-up. Move %s to a D pin.'
                              % (name, desc(drive or [(b, 'A') for b in buttons] or reads)))
            if 'led' in caps:
                watch.append('D13 also drives the onboard L LED. Fine for an output; a button or sensor on it may read wrongly. Use another pin for inputs.')
            if 'uart' in caps and not B.get('usb_native'):
                watch.append('%s (%s) also carries the USB upload: unplug the part on it while you upload, or move it to another pin.' % (name, 'RX' if P[gid]['gpio'] == 0 else 'TX'))
            # a 5V Arduino pin driving a part that takes 3.3V signals
            for pid, pn in drive:
                q = parts[pid]
                if q['spec']['type'] == 'dfplayer':
                    continue
                mv = q['rules']['max_v'].get(pn)
                pw = [net_of.get(('part', pid, x)) for x in q['rules']['power']]
                on33 = pw and all(st and st['volts'] == '3.3V' for st in pw)
                if (mv is not None and float(mv) < 4.5) or (on33 and not (mv is not None and float(mv) >= 4.5)):
                    if is_i2c_pin(parts[pid], pn):
                        watch.append('%s %s runs on 3.3V and shares the I2C line with the %s, whose pull-ups go to 5V. Most 3.3V breakout boards have their own pull-ups and cope, '
                                     'but a level shifter module, or a version of the part made for 5V, is the safe choice.' % (q['label'], pn, short))
                    else:
                        errors.append('%s %s takes 3.3V signals, but %s %s drives it with 5V. Put a level shifter module between them (its HV side to the %s, '
                                      'its LV side to the part), or use a version of the part made for 5V.' % (q['label'], pn, short, name, short))
            # I2C is on A4 (SDA) and A5 (SCL)
            for pid, pn in on_pin[gid]:
                if is_i2c_pin(parts[pid], pn) and pn.lower() not in caps:
                    errors.append('%s %s is on %s, but the %s\'s I2C %s is %s%s. Wire it there.' % (
                        parts[pid]['label'], pn, name, short, pn.upper(), 'A4' if pn.upper() == 'SDA' else 'A5',
                        ' (also brought out as the SDA/SCL pins by AREF)' if bid.startswith('arduino-uno') else ''))
        # current from the pin itself: LEDs, and parts with "pin_ma"
        ma = 0
        for pid, pn in on_pin[gid]:
            q = parts[pid]
            if q['spec']['type'] == 'led' and pn == 'IN':
                ma += 10 if B['logic'] > 4 else 5
            elif isinstance(q['spec'].get('pin_ma'), (int, float)):
                ma += q['spec']['pin_ma']
        pin_ma[gid] = ma
        ok_ma, max_ma = B.get('pin_ma') or (20, 40)
        if ma > max_ma:
            errors.append('%s would source about %d mA. Each %s pin gives %d mA safely and %d mA at the very most: drive the load through a transistor, MOSFET or driver module.' % (name, ma, short, ok_ma, max_ma))
        elif ma > ok_ma:
            watch.append('%s sources about %d mA, more than the %d mA it gives comfortably. Use a bigger resistor or a driver.' % (name, ma, ok_ma))
    if B.get('io_total_ma') and sum(pin_ma.values()) > B['io_total_ma']:
        errors.append('The %s\'s pins together would source about %d mA, more than its %d mA total. Drive the bigger loads through a driver module.' % (short, sum(pin_ma.values()), B['io_total_ma']))
    # I2C on the ESP32: any pins, but the sketch must name them when they are not GPIO21/GPIO22
    if bid == 'esp32-devkit':
        i2c = {}
        for gid in used_io:
            for pid, pn in on_pin[gid]:
                if is_i2c_pin(parts[pid], pn):
                    i2c[pn.upper()] = P[gid]['gpio']
        if i2c and (i2c.get('SDA', 21) != 21 or i2c.get('SCL', 22) != 22):
            code = re.sub(r'//[^\n]*', '', spec.get('code') or '')
            want = (i2c.get('SDA', 21), i2c.get('SCL', 22))
            m = re.search(r'Wire\.begin\s*\(\s*([A-Za-z_]\w*|\d+)\s*,\s*([A-Za-z_]\w*|\d+)', code)
            if code and not m:
                errors.append('I2C is wired to GPIO%d (SDA) and GPIO%d (SCL), not the ESP32\'s default GPIO21 and GPIO22, so the sketch must start it with '
                              'Wire.begin(%d, %d) before the display or sensor starts.' % (want[0], want[1], want[0], want[1]))
        # I2S audio runs on any free pins: say which
        i2s = [(parts[pid]['label'], pn, bref(gid)) for gid in used_io for pid, pn in on_pin[gid] if parts[pid]['spec']['type'] in ('max98357a', 'inmp441')]
        if i2s:
            passes.append('I2S audio uses ESP32 pins %s. The ESP32 can put I2S on any free output pins; the sketch sets the same ones.'
                          % ', '.join('%s for %s %s' % (c, a, b) for a, b, c in i2s))
        # deep sleep: only RTC pins can wake the ESP32, and the DevKit board itself keeps drawing current
        code_ = spec.get('code') or ''
        rtc = (0, 2, 4, 12, 13, 14, 15, 25, 26, 27, 32, 33, 34, 35, 36, 37, 38, 39)
        for pid_, shown, where_ in code_pins(code_, B, []):
            if where_.startswith('esp_sleep_enable_ext0_wakeup') and isinstance(shown, int) and shown not in rtc:
                errors.append('The sketch wakes the ESP32 from deep sleep on GPIO%d, but only RTC pins can do that (D4, D2, D15, D13, D12, D14, D27, D26, D25, '
                              'D33, D32, D35, D34, VP, VN). Move the wake-up part to one of them.' % shown)
        if re.search(r'esp_deep_sleep|esp_sleep_enable', re.sub(r'//[^\n]*', '', code_)) or (
                LAST.get('vin_power') and re.search(r'\b(weeks?|months?|years?|battery life|lasts?)\b', str(spec.get('goal') or ''), re.I)):
            watch.append('Battery life: the DevKit V1 board keeps its USB chip, AMS1117 regulator and power LED running, so it draws about 5 to 12 mA even '
                         'while the ESP32 is in deep sleep (and 100 to 250 mA awake with Wi-Fi). 4 x AA cells (about 2000 mAh) then last roughly one to two '
                         'weeks, not months. For months on batteries, use the XIAO ESP32C3 board (board "xiao-esp32c3") with a protected 3.7V LiPo soldered to its battery pads: asleep it draws well under 1 mA, so it lasts months.')
    code_s = re.sub(r'//[^\n]*', '', spec.get('code') or '')
    sleeps = re.search(r'esp_deep_sleep|esp_sleep_enable|deepSleep|LowPower\.', code_s)
    bank_ = any(re.search(r'power ?bank', str(e.get('name', '')), re.I) for e in spec.get('parts') or [] if isinstance(e, dict)) or re.search(r'power ?bank', str(spec.get('power_label') or ''), re.I)
    if sleeps and bank_:
        watch.append('Deep sleep and a power bank do not mix: most power banks switch themselves off when the board draws so little while asleep, so the build never wakes. '
                     'Use a battery pack or a power bank with an always-on (low-current) mode.')
    if sleeps and B['family'] == 'esp32':
        watch.append('Uploading again after deep sleep: the board is asleep most of the time and its port vanishes. Hold %s, press and let go of %s, let go of %s, then click Upload.'
                     % (('B', 'R', 'B') if bid == 'xiao-esp32c3' else ('BOOT', 'EN (or RST)', 'BOOT')))
    if bid == 'xiao-esp32c3' and (sleeps or re.search(r'\b(weeks?|months?|years?|battery life)\b', str(spec.get('goal') or ''), re.I)):
        watch.append('Months on a battery: the XIAO ESP32C3 has two battery pads (BAT+ and BAT-) on its underside for a 3.7V lithium battery, and charges it from USB-C. '
                     'Solder the red and black wires of a protected 3.7V LiPo (with a JST lead, 1000 to 2000 mAh) to those pads, + to BAT+. Asleep it then lasts months. '
                     'The guide draws the board powered from USB; the battery is this one extra step, done after the table test.')
    if bid == 'esp32-s3':
        i2c = {}
        for gid in used_io:
            for pid, pn in on_pin[gid]:
                if is_i2c_pin(parts[pid], pn):
                    i2c[pn.upper()] = P[gid]['gpio']
        code = re.sub(r'//[^\n]*', '', spec.get('code') or '')
        if len(i2c) == 2 and code and not re.search(r'Wire\.begin\s*\(\s*([A-Za-z_]\w*|\d+)\s*,\s*([A-Za-z_]\w*|\d+)', code):
            errors.append('I2C is wired to IO%d (SDA) and IO%d (SCL). On the ESP32-S3 the sketch must name the pins: start I2C with Wire.begin(%d, %d) before the display or sensor starts.'
                          % (i2c['SDA'], i2c['SCL'], i2c['SDA'], i2c['SCL']))
    # servos and other parts on the board's own 5V
    fivev = [n for n in pi_used if B['pins'][n]['kind'] in ('5V',) or (B['family'] == 'esp32' and B['pins'][n]['kind'] == 'VIN')]
    on5 = set()
    for n in fivev:
        st = net_of.get(('pi', n))
        if st and not st['ext']:
            on5 |= set(m[1] for m in st['members'] if m[0] == 'part')
    sv5 = [parts[p]['label'] for p in on5 if parts[p]['spec']['type'] == 'servo' or parts[p]['spec'].get('shape') == 'servo']
    # a servo's signal wire on a supply or ground pin: the servo can never be driven, and the code's pin drives nothing
    for pid_, q in parts.items():
        if not (q['spec']['type'] == 'servo' or q['spec'].get('shape') == 'servo'):
            continue
        if B.get('shield'):
            # its 3-pin plug sits on one row: S, V and G must all be that row's
            rows = set()
            for st_ in spec.get("steps") or []:
                for w in st_.get('wires') or []:
                    ends = (w.get('from'), w.get('to'))
                    if any(isinstance(e, dict) and e.get('part') == pid_ for e in ends):
                        for e in ends:
                            if isinstance(e, dict) and e.get('board') in B['pins'] and B['pins'][e['board']]['row'] in ('dig', 'ana'):
                                rows.add(e['board'].split('.')[-1])
            if len(rows) > 1:
                errors.append('%s: its plug is one 3-pin block, so its signal, 5V and ground go on ONE row of the shield (S, V and G of the same number), not on rows %s.'
                              % (q['label'], ', '.join(sorted(rows))))
        for pn in ('signal', 'SIG', 'S', 'PWM', 'IN'):
            st = net_of.get(('part', pid_, pn))
            if st and st['gpio'] and any('analog-only' in B['pins'][g_].get('caps', ()) for g_ in st['gpio'] if not PI_B and g_ in B['pins']):
                errors.append('%s: its signal wire goes to %s, which can only read analogue voltages and cannot drive a servo. Use a D pin.' % (q['label'], bref(st['gpio'][0])))
            if st and not st['gpio'] and (st['v'] or st['gnd']):
                errors.append('%s: its signal wire goes to %s, not to a board pin. Put the signal (orange or yellow) wire on the pin the code drives%s.'
                              % (q['label'], 'ground' if st['gnd'] else st['volts'] or 'a supply pin', ' (the S pin of that row)' if B.get('shield') else ''))
    if len(sv5) > 1:
        errors.append('%s run from %s\'s own 5V. Two or more servos need their own 5 to 6V supply (a 4 x AA pack or a UBEC), with grounds joined: '
                      'the board\'s USB 5V cannot carry their stall current.' % (' and '.join(sv5), B['the']))
    # the board's 3.3V output
    p33 = [n for n in pi_used if B['pins'][n]['kind'] == '3V3']
    on33 = set()
    for n in p33:
        st = net_of.get(('pi', n))
        if st:
            on33 |= set(m[1] for m in st['members'] if m[0] == 'part')
    ma33 = sum(int(parts[p]['spec'].get('ma', PEAK_MA[parts[p]['spec']['type']])) for p in on33 if not parts[p]['spec'].get('from')
               and any(net_of.get(('part', p, x)) and net_of[('part', p, x)]['volts'] == '3.3V' for x in parts[p]['rules']['power']))
    if B['family'] == 'esp32' and p33:
        tot = B['base_ma'] + ma33
        if tot > B['v33_ma']:
            errors.append('%s (about %d mA with Wi-Fi) and the parts on its 3V3 pin (about %d mA) need about %d mA, more than the board\'s %s gives (about %d mA). '
                          'Power the bigger parts from VIN (5V) or their own supply.' % (B['the'][0].upper() + B['the'][1:], B['base_ma'], ma33, tot, B['regulator'], B['v33_ma']))
        else:
            watch.append('3V3 pin: %s (up to about %d mA with Wi-Fi) and the parts on its 3V3 pin (about %d mA) share its %s, which gives about %d mA in total.'
                         % (B['the'], B['base_ma'], ma33, B['regulator'], B['v33_ma']))
    elif p33 and ma33 > B['v33_ma']:
        errors.append('The parts on the %s\'s 3V3 pin draw about %d mA, but it gives only about %d mA. Power them from 5V (if they take it) or a 3.3V regulator module.'
                      % (short, ma33, B['v33_ma']))
    elif p33:
        watch.append('The %s\'s 3V3 pin gives only about %d mA; the parts on it draw about %d mA.' % (short, B['v33_ma'], ma33))
    # where the board sits
    if bid == 'esp32-devkit':
        free = spec.get('board_free', 'top')
        fl = 'far' if free == 'top' else 'near'
        bl = 'near' if free == 'top' else 'far'
        legs = 'b and j' if free == 'top' else 'a and i'
        blocked = [n for n in pi_used if geo[n]['flat']]
        watch.append('The ESP32 DevKit is wide (rows 25.4 mm apart): on one breadboard its legs go in rows %s, which leaves one free row of holes on the %s side (row %s) '
                     'and none on the %s side. Each %s-side pin takes one wire in that free row. %s'
                     % (legs, fl, 'a' if free == 'top' else 'j', bl, fl,
                        ('Its %s-side pins (%s) are reached with short flat jumper wires laid on the breadboard under the board before it goes in.'
                         % (bl, ', '.join(bref(n) for n in sorted(blocked, key=lambda k: B['pins'][k]['idx'])))) if blocked else
                        'This build uses no %s-side pins.' % bl))
        if blocked:
            last_flat = max(i for i, bp in board_steps if any(geo[n]['flat'] for n in bp))
            early = [i for i, bp in board_steps if i < last_flat and any(not geo[n]['flat'] for n in bp)]
            if early:
                errors.append('Step %d wires the ESP32\'s %s side, but step %d still lays a flat wire under the board. Put every under-board wire (to %s) first, '
                              'because the ESP32 is pressed in on top of them.' % (early[0], fl, last_flat, ', '.join(bref(n) for n in blocked)))
            LAST['seat_after'] = last_flat
            watch.append('Easier than flat wires, if you have them: two breadboards side by side with the power-rail strip between them removed, the ESP32 '
                         'pressed in across the joint, so every pin has free holes beside it; or a 30-pin ESP32 expansion board, wired with '
                         'female-to-male jumpers. The 3D view shows the one-breadboard way; with either other way, wire each step to the same ESP32 pin.')
            opt = ('Optional, instead of flat wires under the ESP32: a second breadboard, or a 30-pin ESP32 expansion board and female-to-male jumper wires')
            if isinstance(spec.get('parts'), list) and not any(isinstance(p_, dict) and p_.get('name') == opt for p_ in spec['parts']):
                spec['parts'].append({'name': opt, 'why': 'Easier for beginners: every ESP32 pin then has free holes, so no wire has to go under the board (see the watch list).'})
    elif bid == 'lolin-s2-mini':
        passes.append('The S2 Mini stands beside the breadboard, not in it: each wire goes from its pin with a female jumper end, so no two pins can short through the breadboard.')
        watch.append('Buy the S2 Mini with its header pins soldered on, or solder its four 8-pin headers on first with the long pins pointing up on the side with the chip, as in the 3D view (if yours came with the pins soldered pointing down, turn it over: then go by the numbers printed on the board, because the columns swap sides). Its inner and outer pin columns are '
                     'only 2.54 mm apart, so it never goes into a breadboard: use female-to-male jumper wires from its pins. The pins are printed as plain numbers: IO33 is the pin marked 33.')
        watch.append('First upload on a new S2 Mini: hold the 0 button, press and let go of RST, let go of 0, then pick the new port in Tools > Port and click Upload. '
                     'After uploading press RST once. Later uploads usually work without the buttons.')
    elif bid == 'esp32-s3':
        passes.append('Every wire to the ESP32-S3 goes to its far row, which has a free hole (row a) beside each pin on genuine boards and on the wider copies alike.')
        watch.append('Press the ESP32-S3 in with its USB end at column 1 and its far-row legs (the row with 5V and 3V3) in row b. The near-row legs land in row i or row j, '
                     'depending on how wide your board is: both are fine, because nothing is wired to that row. The pins are printed as plain numbers: IO4 is the pin marked 4.')
        watch.append('Boards with two USB-C sockets: use the one marked UART or COM to upload.')
    elif B.get('on_bb'):
        rows_ = sorted(set(ROW_LETTER[(g_['side'], g_['row'])] for g_ in geo.values())) if geo else ['c', 'g']
        passes.append('The %s sits at the left end of the breadboard across the centre gap (legs in rows %s and %s, columns 1 to %d), and no part uses its columns.'
                      % (short, rows_[0], rows_[1], max(p_['idx'] for p_ in P.values()) + 1))
        if bid == 'xiao-esp32c3':
            watch.append('Buy the XIAO with its header pins already soldered on (sold as "pre-soldered"), or it cannot plug into the breadboard. Its pin names are printed very small: use the 3D view and the column numbers to find each pin.')
        if B['family'] == 'pico':
            passes.append('Every Pico pin has two free holes beside it. Its pins are 3.3V only: nothing in this build sends 5V into one.')
            watch.append('Buy the Pico with its header pins already soldered on (sold as "WH" or "with headers"), or it cannot plug into the breadboard. '
                         'The pin names are printed on the underside: use the 3D view and the column numbers to find each pin from above.')


def load_spec(path):
    """Read a JSON spec. Returns (spec, None) or (None, a one-line reason)."""
    try:
        with open(path, encoding='utf-8') as f:
            spec = json.load(f)
    except OSError as e:
        return None, 'could not read %s: %s' % (path, e.strerror or e)
    except ValueError as e:
        return None, '%s is not valid JSON: %s' % (path, e)
    if not isinstance(spec, dict):
        return None, 'the spec must be one JSON object {...}, not a %s.' % type(spec).__name__
    return spec, None


SCREW_DEV = re.compile(r'screw|terminal|mosfet|d4184|irf520|relay|barrel|\d ?v\b.*(adapter|supply)|power supply', re.I)
HEADER_PIN = re.compile(r'SIG|TRIG|PWM|IN\d?|VCC|GND|S|DAT|DATA|CTRL', re.I)
SUPPLY_DEV = re.compile(r'barrel|adapter|supply', re.I)


def device_joins(spec):
    """Device leads that meet other wires off the breadboard: say how to join them (a lever connector) and how to use
    screw terminals, in the step where each happens, and add the connectors to the parts list. A bare lead cannot take two wires."""
    dev = {p['id']: p for p in spec.get('place') or [] if isinstance(p, dict) and p.get('type') == 'device' and p.get('id')}
    if not dev:
        return
    ends = {}
    for st in spec.get('steps') or []:
        for w in st.get('wires') or []:
            for a, b in ((w.get('from'), w.get('to')), (w.get('to'), w.get('from'))):
                if isinstance(a, dict) and a.get('part') in dev:
                    ends.setdefault((a['part'], str(a.get('pin'))), []).append(b)
    def name(pid, pin):
        return 'the %s lead of the %s' % (pin, dev[pid].get('label') or pid)
    told, screw_told, need = set(), set(), 0
    for st in spec.get('steps') or []:
        add = []
        for w in st.get('wires') or []:
            de = [x for x in (w.get('from'), w.get('to')) if isinstance(x, dict) and x.get('part') in dev]
            loose = []
            for a in de:
                key = (a['part'], str(a.get('pin'))); lab = str(dev[a['part']].get('label') or '')
                if SCREW_DEV.search(lab) and not SUPPLY_DEV.search(lab) and HEADER_PIN.fullmatch(key[1]) and not re.search(r'\b%s\b[^.]{0,40}\bterminal|d4184' % re.escape(key[1]), str(st.get('text') or '') + ' ' + lab, re.I):
                    continue   # a header pin on the module: an ordinary jumper wire
                if SCREW_DEV.search(lab) and not re.search(r'strip|\bled\b|sensor', lab, re.I):
                    if a['part'] not in screw_told:
                        screw_told.add(a['part'])
                        add.append('Screw terminal on the %s: turn its screw out a few turns, push the bare wire end (8 mm stripped and twisted, or in a ferrule) fully in, '
                                   'tighten it firmly and tug the wire to check it holds.%s' % (lab, ' Two wires can share one screw if both go in together.' if len(ends[key]) > 1 else ''))
                else:
                    loose.append(key)
            hub = [k for k in loose if len(ends[k]) >= 2]
            if hub:
                k = max(hub, key=lambda k: len(ends[k])); n = len(ends[k])
                if k in told:
                    add.append('Join: this wire goes into the same lever connector on %s.' % name(*k))
                else:
                    told.add(k); need = max(need, n + 1)
                    add.append('Join: %s meets %d wires, so join them all in one %s lever connector, not by twisting: strip 11 mm of insulation off each, '
                               'lift a lever, push the bare end in, press the lever down, and tug to check. The later wires to it go into the same connector.'
                               % (name(*k), n, '3-way (Wago 221-413)' if n + 1 <= 3 else '5-way (Wago 221-415)'))
            elif len(loose) == 2:
                need = max(need, 2)
                add.append('Join: %s and %s go into a lever connector (Wago 221-412 or larger): strip 11 mm off each, lift a lever, push the bare end in, press the lever down, and tug to check.'
                           % (name(*loose[0]), name(*loose[1])))
        if add:
            seen_ = []
            for s in add:
                if s not in seen_:
                    seen_.append(s)
            st['text'] = (str(st.get('text') or '').rstrip() + ' ' + ' '.join(seen_)).strip()
    if need:
        blob = ' '.join((str(e.get('name') or '') + ' ' + str(e.get('buy') or '')).lower() for e in spec.get('parts') or [] if isinstance(e, dict))
        if not re.search(r'wago|lever (wire )?connector|terminal block', blob):
            spec.setdefault('parts', []).append({'name': 'Wago 221-41%s lever wire connectors, %s (pack)' % ('3' if need <= 3 else '5', '3-way' if need <= 3 else '5-way'),
                                                 'why': 'Join a part\'s lead to two or more wires safely, without soldering or twisting.'})
            print('PART ADDED: lever wire connectors, to join part leads that meet more than one wire.')


LEAD_DEV = re.compile(r'motor|battery|batteries|\bpack\b|adapter|supply|ubec|buck|boost|strip|lock|solenoid|pump|valve|fan|speaker|bulb|cell|power bank|usb|charger|lipo|18650|capacitor|diode|\bwire\b|electromagnet|heater|peltier', re.I)
HEADER_DEV = re.compile(r'relay|sensor|module|pir|hc-?sr04|dht|ld2410|radar|oled|display|screen|lcd|tft|e-?paper|gps|rtc|clock|sd card|mmwave|\bir\b|keypad|joystick|encoder|mosfet|driver|camera|rfid|rc522|lora|amp|max98357|dfplayer|mp3|accelerometer|mpu|imu|gyro|bme|bmp|scale|hx711|load cell amp|neopixel ring|ring|matrix|buzzer|microphone|mic\b|tof|vl53', re.I)
F_BOARDS = ('pi-zero-2w', 'pi', 'pi-4', 'pi-5', None, '', 'lolin-s2-mini', 'nano-shield')   # boards with male header pins that a jumper's female end goes onto
JNAME = {('M', 'M'): 'male-to-male', ('F', 'M'): 'female-to-male', ('M', 'F'): 'female-to-male', ('F', 'F'): 'female-to-female'}


def jumper_ends(spec):
    """Which jumper each wire needs: a male end goes into a breadboard hole or a socket (Uno headers, a servo plug),
    a female end goes onto a male pin (the Pi's GPIO header, a module's header pins off the breadboard). Say it in the
    step when it is not the usual male-to-male, and put the counts of each kind in the parts list."""
    place = {p['id']: p for p in spec.get('place') or [] if isinstance(p, dict) and p.get('id')}
    board_f = spec.get('board') in F_BOARDS
    term_dev = set()   # a module whose pins the steps call terminals: all its pins are screw terminals
    for st in spec.get('steps') or []:
        tx = str(st.get('text') or '')
        for w in st.get('wires') or []:
            for e in (w.get('from'), w.get('to')):
                if isinstance(e, dict) and e.get('part') in place and e.get('pin') and re.search(r'\b%s\b[^.]{0,40}\bterminal' % re.escape(str(e['pin'])), tx, re.I):
                    term_dev.add(e['part'])
    def kind(e, txt=''):
        if not isinstance(e, dict):
            return 'M', ''
        if 'pi' in e or 'board' in e:
            return ('F', 'the S2 Mini\'s pin' if spec.get('board') == 'lolin-s2-mini' else 'the shield\'s pin' if spec.get('board') == 'nano-shield' else 'the Pi\'s header pin') if board_f else ('M', '')
        if 'part' in e and e['part'] in place:
            q = place[e['part']]; lab = str(q.get('label') or q['id']); pin = str(e.get('pin') or '')
            if spec.get('board') == 'nano-shield' and (q.get('type') == 'servo' or re.search(r'servo', lab, re.I) or q.get('shape') == 'servo'):
                return 'L', ''   # a servo's plug goes straight onto the shield's 3-pin row: no jumper
            if spec.get('board') == 'nano-shield' and re.search(r'header', lab, re.I):
                return 'F', 'the header pin of the %s' % lab
            if q.get('type') == 'servo':
                return 'M', 'servo'
            if q.get('type') != 'device':
                return 'M', ''   # breadboard parts and speaker leads take a male end
            if re.search(r'servo', lab, re.I):
                return 'M', 'servo'   # its plug is a socket: a male end goes in
            if re.search(r'capacitive soil|soil (moisture )?sensor v?1\.2|soilcap', lab + ' ' + str(q.get('look') or ''), re.I):
                return 'M', 'lead'    # comes with a lead ending in sockets: a male end goes in
            if SCREW_DEV.search(lab) and not HEADER_PIN.fullmatch(pin) or LEAD_DEV.search(lab) and not HEADER_DEV.search(lab):
                return 'L', ''   # its own lead or a screw terminal: no jumper end
            if q['id'] in term_dev or pin and re.search(r'\b%s\b[^.]{0,40}\bterminal' % re.escape(pin), txt, re.I) or re.search(r'd4184', lab, re.I):
                return 'L', ''   # the step says it is a screw terminal
            if HEADER_DEV.search(lab) or HEADER_PIN.fullmatch(pin):
                return 'F', 'the %s\'s %s pin' % (lab, pin)
            return 'L', ''
        return 'M', ''
    count = {'male-to-male': 0, 'female-to-male': 0, 'female-to-female': 0}
    amp_told = False
    for st in spec.get('steps') or []:
        notes = []
        if not amp_told and any(isinstance(e, dict) and e.get('part') in place and place[e['part']].get('type') == 'max98357a' and str(e.get('pin')) in ('SPK+', 'SPK-')
                                for w in st.get('wires') or [] for e in (w.get('from'), w.get('to'))):
            amp_told = True
            st['text'] = (str(st.get('text') or '').rstrip() + ' The amplifier’s speaker output is a small screw terminal: turn each screw out a few turns, push the speaker wire’s bare end (5 mm stripped and twisted) fully in, tighten, and tug to check.').strip()
        for w in st.get('wires') or []:
            if w.get('flat') or w.get('kind') == 'flat':
                continue
            tx = str(st.get('text') or '') + ' ' + str(st.get('title') or '')
            (ka, na), (kb, nb) = kind(w.get('from'), tx), kind(w.get('to'), tx)
            if 'L' in (ka, kb):
                continue
            jt = JNAME[(ka, kb)]; count[jt] += 1
            mtxt = {'servo': 'the socket of the servo’s plug', 'lead': 'the socket at the end of the sensor’s own lead'}
            mend = [mtxt[nn] for kk, nn in ((ka, na), (kb, nb)) if kk == 'M' and nn in mtxt]
            if jt == 'male-to-male' and mend:
                notes.append('a male-to-male jumper, one end into ' + mend[0])
            if jt == 'female-to-male':
                notes.append('a female-to-male jumper (female end on %s%s)' % (na if ka == 'F' else nb, ', male end into ' + mend[0] if mend else ''))
            elif jt == 'female-to-female':
                notes.append('a female-to-female jumper (from %s to %s)' % (na, nb))
        if notes:
            uniq = []
            for n in notes:
                if n not in uniq:
                    uniq.append(n)
            st['text'] = (str(st.get('text') or '').rstrip() + ' Jumpers: use ' + '; '.join(uniq) + '.').strip()
    total = sum(count.values())
    if not total:
        return
    need = ', '.join('%d %s' % (n, k) for k, n in count.items() if n)
    pack = ['%s' % k for k, n in count.items() if n]
    line = 'Jumper wires for this build: %s (10 cm or 20 cm). A mixed Dupont pack (male-to-male, female-to-male, female-to-female, 40 of each) covers it with spares.' % need
    spec['jumper_counts'] = count
    ent = [e for e in spec.get('parts') or [] if isinstance(e, dict) and re.search(r'jumper|dupont', str(e.get('name', '')), re.I)]
    if ent:
        e = ent[0]
        blob = ' '.join([str(e.get('name', '')), str(e.get('buy', ''))] + [str(o.get('title', '')) for o in e.get('options') or [] if isinstance(o, dict)]).lower()
        kinds_named = set(k for k in count if re.search(r'(?<![a-z])' + k.replace('-to-', r'[- ]?(?:to|/)[- ]?'), blob))
        missing = [k for k, n in count.items() if n and k not in kinds_named]
        if kinds_named and missing and not re.search(r'mixed|assort|kit|set of|all three|3 kinds|three kinds', blob):
            # the listed jumpers are one kind, but the build also needs another kind: list a mixed pack instead of a wrong link
            print('JUMPER LIST FIXED: "%s" is only %s, but this build also needs %s. Listed a mixed Dupont pack instead.' % (
                e.get('name'), ' and '.join(sorted(kinds_named)), ' and '.join(missing)))
            for k_ in ('options', 'buy', 'check'):
                e.pop(k_, None)
            e['name'] = 'Jumper wires, mixed Dupont pack (male-to-male, female-to-male, female-to-female)'
            e['why'] = ''
        e['why'] = (str(e.get('why') or '').rstrip() + (' ' if e.get('why') else '') + line).strip()
    else:
        spec.setdefault('parts', []).append({'name': 'Jumper wires, mixed Dupont pack (male-to-male, female-to-male, female-to-female)', 'why': line})
    print('JUMPERS: %s.' % need)


def role_colours(spec):
    """Like the best 2D tools: ground wires are black and power wires red, so a wrong colour never hints at the wrong rail."""
    fixed = 0
    def kind(e):
        if not isinstance(e, dict):
            return ''
        if 'rail' in e:
            return 'gnd' if e['rail'] == 'GND' else 'pwr'
        n = e.get('board', e.get('pi'))
        name = str(PIN.get(n, n) if isinstance(n, int) else n or '').upper()
        if re.match(r'GND', name):
            return 'gnd'
        if re.match(r'(5V|3V3|3\.3V|VIN|VBUS|VSYS)', name):
            return 'pwr'
        return ''
    for st in spec.get('steps') or []:
        ks = set(kind(e) for w in st.get('wires') or [] for e in (w.get('from'), w.get('to'))) - {''}
        if ks == {'gnd'} and st.get('color') == 'red':
            st['color'] = 'black'; fixed += 1
        elif ks == {'pwr'} and st.get('color') == 'black':
            st['color'] = 'red'; fixed += 1
    if fixed:
        print('COLOURS: %d wire(s) recoloured so ground is black and power is red.' % fixed)


def pi_pin1(spec):
    """Say once where pin 1 is, the first time a Pi pin is used."""
    if spec.get('board') in (None, '', 'pi', 'pi-zero-2w'):
        for st in spec.get('steps') or []:
            if any(isinstance(e, dict) and 'pi' in e for w in st.get('wires') or [] for e in (w.get('from'), w.get('to'))):
                st['text'] = (str(st.get('text') or '').rstrip() + ' Finding the pin: pin 1 is the header pin nearest the microSD card end, with a square solder pad. Odd numbers (1, 3, 5…) run along the inner row, even numbers (2, 4, 6…) along the board’s edge.').strip()
                break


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


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    spec, err = load_spec(sys.argv[1])
    if err:
        print('NOT BUILT: ' + err)
        return 1
    errors, watch, passes, sch = check(spec)
    for key in ('title', 'goal', 'parts'):
        if not spec.get(key):
            errors.append('The spec needs "%s".' % key)
    plug = spec.get('pi_plug')
    if errors:
        print('NOT BUILT: %d problem(s) to fix in the spec:' % len(errors))
        for e in errors:
            print('  - ' + e)
        return 1
    device_joins(spec)
    jumper_ends(spec)
    pi_pin1(spec)
    role_colours(spec)
    try:   # a diagram for the free online simulator, so the code can be tried before the parts arrive
        import wokwi
        wk = wokwi.diagram(spec, LAST.get('groups') or [], LAST.get('parts') or {})
        if wk:
            spec['wokwi'] = wk
            print('SIMULATOR: Wokwi diagram made (%s)%s.' % (wk['board'], '; left out (not in the simulator): ' + ', '.join(wk['left_out']) if wk['left_out'] else ''))
    except Exception as e:
        print('SIMULATOR: skipped (%s)' % e)
    extra = spec.get('extra_checks') or []
    spec['checks'] = ([{'status': 'pass', 'text': t} for t in passes]
                      + [c for c in extra if c.get('status') == 'pass']
                      + [{'status': 'watch', 'text': t} for t in watch]
                      + [c for c in extra if c.get('status') == 'watch']
                      + [{'status': 'watch', 'text': 'Plug in before you power on (no breadboard wire): ' + t} for t in plug or []])
    spec['schematic'] = sch
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, '..', 'assets', 'bench-template.html'), encoding='utf-8') as f:
        page = f.read()
    data = json.dumps(spec, ensure_ascii=False, indent=1).replace('<', '\\u003c')  # no '<' at all, so no text can close or confuse the script element
    page = page.replace('__SPEC__', data).replace('<title>Wiring guide</title>', '<title>%s</title>' % (
        spec['title'].replace('&', '&amp;').replace('<', '&lt;')))
    with open(sys.argv[2], 'w', encoding='utf-8') as f:
        f.write(page)
    if not finish_page(sys.argv[2]):
        sys.exit(1)
    print('BUILT %s' % sys.argv[2])
    print('Checks passed: %d. To watch: %d.' % (len([c for c in spec['checks'] if c['status'] == 'pass']),
                                                len([c for c in spec['checks'] if c['status'] == 'watch'])))
    for c in spec['checks']:
        if c['status'] == 'watch':
            print('  watch: ' + c['text'])
    print('Wiring steps: %d. Schematic rows: %d.' % (len(spec.get('steps') or []), len(sch)))
    return 0


def run_safely(main):
    """Run main(); a spec with a value of the wrong type gets a NOT BUILT message instead of a Python traceback."""
    try:
        return main()
    except BrokenPipeError:
        raise
    except (OSError, ValueError) as e:
        print('NOT BUILT: could not read the spec: %s' % e)
        return 1
    except (TypeError, KeyError, AttributeError, IndexError) as e:
        print('NOT BUILT: the spec has a value of the wrong type or a missing field (%s: %s). Check numbers are numbers, '
              'lists are lists, and every field follows the format in the skill.' % (type(e).__name__, e))
        return 1


if __name__ == '__main__':
    sys.exit(run_safely(main))
