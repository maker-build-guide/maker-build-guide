"""A Wokwi diagram.json for the build, so the code can be tried in the free online simulator before the parts arrive.

Only parts the simulator has are drawn; motors, drivers, amplifiers and the like are left out (the code still runs).
Board and part pin names are Wokwi's own (docs.wokwi.com and the wokwi-boards repository)."""
import re

BOARDS = {   # board id -> (wokwi type, new-project path, pin name function)
    'arduino-uno': ('wokwi-arduino-uno', 'arduino-uno'),
    'arduino-nano': ('wokwi-arduino-nano', 'arduino-nano'),
    'esp32-devkit': ('board-esp32-devkit-c-v4', 'esp32'),
    'esp32-s3': ('board-esp32-s3-devkitc-1', 'esp32-s3'),
    'xiao-esp32c3': ('board-xiao-esp32-c3', 'esp32-c3'),
    'pico-w': ('wokwi-pi-pico', 'pi-pico'),
}


BW = {'arduino-uno': 300, 'arduino-nano': 260, 'pico-w': 140, 'esp32-devkit': 160, 'esp32-s3': 160, 'xiao-esp32c3': 90}   # how wide each board is drawn


def board_pin(bid, name):
    n = str(name).strip()
    u = n.upper()
    if bid == 'nano-shield':                 # the shield's rows are the Nano's own pins, its V pins its 5V
        bid = 'arduino-nano'
        u = '5V' if u.startswith('5V') else u
    if u in ('GND', 'G', '-') or u.startswith('GND'):
        return 'GND' if bid == 'xiao-esp32c3' else 'GND.1'
    if bid in ('arduino-uno', 'arduino-nano'):
        if u in ('5V', 'VIN'):
            return '5V'
        if u in ('3V3', '3.3V'):
            return '3.3V'
        m = re.fullmatch(r'D?(\d+)', u)
        if m:
            return m.group(1)
        if re.fullmatch(r'A[0-7]', u):
            return u
        return None
    if bid == 'esp32-devkit':
        if u in ('3V3', '3.3V'):
            return '3V3'
        if u in ('VIN', '5V', 'V5'):
            return '5V'
        m = re.fullmatch(r'(?:D|GPIO|IO|G)?(\d+)', u)
        if m:
            return {'1': 'TX', '3': 'RX'}.get(m.group(1), m.group(1))
        return {'TX0': 'TX', 'RX0': 'RX', 'TX': 'TX', 'RX': 'RX', 'VP': 'VP', 'VN': 'VN'}.get(u)
    if bid == 'esp32-s3':
        if u in ('3V3', '3.3V'):
            return '3V3.1'
        if u in ('5V', 'VIN'):
            return '5V'
        m = re.fullmatch(r'(?:IO|GPIO|D|G)?(\d+)', u)
        return m.group(1) if m else ({'TX': 'TX', 'RX': 'RX'}.get(u))
    if bid == 'xiao-esp32c3':
        if u in ('3V3', '3.3V'):
            return '3V3'
        if u in ('5V', 'VIN', 'VBUS'):
            return '5V'
        m = re.fullmatch(r'D(\d+)', u)
        return 'D' + m.group(1) if m else None
    if bid == 'pico-w':
        if u in ('3V3', '3.3V', '3V3(OUT)'):
            return '3V3'
        if u in ('VBUS', 'VSYS'):
            return u
        m = re.fullmatch(r'(?:GP|GPIO)?(\d+)', u)
        return 'GP' + m.group(1) if m else None
    return None


def _txt(q):
    return ('%s %s %s' % (q.get('label') or '', q['spec'].get('look') or '', ' '.join(q['spec'].get('pins') or []))).lower()


def part_map(q):
    """(wokwi type, attrs, {our pin: wokwi pin}) or None when the simulator has no such part."""
    t = q['spec'].get('type'); x = _txt(q)
    if t == 'led':
        col = str(q['spec'].get('color') or q.get('label') or 'red').lower()
        col = next((c for c in ('green', 'blue', 'yellow', 'white', 'orange', 'purple') if c in col), 'red')
        return ('wokwi-led', {'color': col}, {'IN': 'A', 'GND': 'C'})
    if t == 'button':
        return ('wokwi-pushbutton', {}, {'A': '1.l', 'B': '2.l'})
    if t == 'resistor':
        m = re.search(r'(\d+(?:\.\d+)?)\s*(k|m)?\s*(ohm|\u03a9|r\b)', x)
        v = str(int(float(m.group(1)) * {'k': 1000, 'm': 1000000}.get(m.group(2) or '', 1))) if m else '1000'
        return ('wokwi-resistor', {'value': v}, {'A': '1', 'B': '2'})
    if t == 'servo':
        return ('wokwi-servo', {}, {'signal': 'PWM', '5V': 'V+', 'GND': 'GND'})
    if t not in ('module', 'device'):
        return None
    def m_(pins):   # our pin names to the part's, matched by name
        return pins
    if re.search(r'hc-?sr04|ultrasonic|rcwl|\btrig\b.*\becho\b', x):
        return ('wokwi-hc-sr04', {}, {'VCC': 'VCC', 'TRIG': 'TRIG', 'ECHO': 'ECHO', 'GND': 'GND'})
    if re.search(r'ssd1306|oled', x) and re.search(r'\bsda\b', x):
        return ('board-ssd1306', {'i2cAddress': '0x3c'}, {'GND': 'GND', 'VCC': 'VCC', 'VDD': 'VCC', '3V3': 'VCC', 'SCL': 'SCL', 'SCK': 'SCL', 'SDA': 'SDA'})
    if re.search(r'lcd ?1602|1602 lcd|16x2', x) and re.search(r'\bsda\b', x):
        return ('wokwi-lcd1602', {'pins': 'i2c'}, {'GND': 'GND', 'VCC': 'VCC', 'SDA': 'SDA', 'SCL': 'SCL'})
    if re.search(r'dht ?22|am2302|dht ?11', x):
        return ('wokwi-dht22', {}, {'VCC': 'VCC', '+': 'VCC', 'DATA': 'SDA', 'OUT': 'SDA', 'S': 'SDA', 'GND': 'GND', '-': 'GND'})
    if re.search(r'ds18b20', x):
        return ('wokwi-ds18b20', {}, {'VCC': 'VCC', 'VDD': 'VCC', 'DQ': 'DQ', 'DATA': 'DQ', 'OUT': 'DQ', 'GND': 'GND'})
    if re.search(r'potentiometer|\bpot\b|\bknob\b', x):
        return ('wokwi-potentiometer', {}, {'GND': 'GND', '-': 'GND', 'VCC': 'VCC', '+': 'VCC', 'SIG': 'SIG', 'OUT': 'SIG', 'WIPER': 'SIG', 'W': 'SIG', 'AO': 'SIG', 'A0': 'SIG', 'AOUT': 'SIG', 'S': 'SIG'})
    if re.search(r'\bpir\b|hc-?sr501|am312|motion sensor', x):
        return ('wokwi-pir-motion-sensor', {}, {'VCC': 'VCC', 'OUT': 'OUT', 'GND': 'GND'})
    if re.search(r'ldr|light sensor|photoresistor', x):
        return ('wokwi-photoresistor-sensor', {}, {'VCC': 'VCC', 'GND': 'GND', 'DO': 'DO', 'D0': 'DO', 'AO': 'AO', 'A0': 'AO'})
    if re.search(r'relay', x):
        return ('wokwi-relay-module', {}, {'VCC': 'VCC', 'GND': 'GND', 'IN': 'IN', 'SIG': 'IN', 'COM': 'COM', 'NO': 'NO', 'NC': 'NC'})
    if re.search(r'buzzer|piezo', x):
        pins_ = [str(p_).upper() for p_ in q['spec'].get('pins') or []]
        if any(p_ in ('I/O', 'IO', 'SIG', 'S') for p_ in pins_):   # a 3-pin module: the signal drives the buzzer, VCC stays unwired here
            return ('wokwi-buzzer', {}, {'SIG': '2', 'IO': '2', 'I/O': '2', 'S': '2', '-': '1', 'GND': '1'}, 'the simulator’s buzzer is a plain one: a steady HIGH stays silent there; use tone() (or switch the pin on and off) to hear it')
        return ('wokwi-buzzer', {}, {'+': '2', 'SIG': '2', 'IO': '2', 'I/O': '2', 'VCC': '2', '-': '1', 'GND': '1'})
    # stand-ins: the simulator has no such sensor, but a knob or a switch on the same pins lets you try the code's reactions
    if re.search(r'soil|moisture|water level|\bgas\b|mq-?\d|flex|force sens|fsr', x) and t == 'module' or re.search(r'soil|moisture', x):
        return ('wokwi-potentiometer', {}, {'AOUT': 'SIG', 'AO': 'SIG', 'A0': 'SIG', 'OUT': 'SIG', 'SIG': 'SIG', 'S': 'SIG', 'VCC': 'VCC', '+': 'VCC', 'GND': 'GND', '-': 'GND'}, 'a knob stands in for the ' + ((q.get('label') or 'sensor')[:1].lower() + (q.get('label') or 'sensor')[1:]) + ': turn it to change the reading')
    if re.search(r'tcrt|line[- ]?(sensor|track|follow)|ir (obstacle|sensor)|obstacle|flame|sound sens|tilt|vibration|hall', x):
        lb_ = q.get('label') or 'sensor'; lb_ = lb_[:1].lower() + lb_[1:]
        return ('wokwi-slide-switch', {}, {'DO': '2', 'D0': '2', 'OUT': '2', 'DOUT': '2', 'VCC': '1', '+': '1', 'GND': '3', '-': '3'}, 'a slide switch stands in for the ' + lb_ + ': it starts at “nothing seen”; slide it to the right side to make the sensor see something')
    if re.search(r'neopixel|ws2812|sk6812', x) and re.search(r'ring|strip|stick', x):
        n = re.search(r'(\d+)\s*-?\s*(?:led|pixel)', x)
        return ('wokwi-led-ring', {'pixels': n.group(1) if n else '16'}, {'GND': 'GND', 'VCC': 'VCC', '5V': 'VCC', '+5V': 'VCC', 'DIN': 'DIN', 'DI': 'DIN', 'IN': 'DIN', 'DOUT': 'DOUT'})
    return None


def diagram(spec, groups, parts):
    """Return {'board', 'url', 'diagram', 'left_out'} or None when the board is not in the simulator."""
    bid = spec.get('board')
    if bid not in BOARDS and bid != 'nano-shield':
        return None
    btype, path = BOARDS['arduino-nano' if bid == 'nano-shield' else bid]
    out = {'version': 1, 'author': 'maker-build-guide', 'editor': 'wokwi',
           'parts': [{'type': btype, 'id': 'mcu', 'top': 0, 'left': 0, 'attrs': {}}], 'connections': []}
    mapped, left, stand, unm = {}, [], [], []
    x0 = 300
    for pid, q in parts.items():
        m = part_map(q)
        if not m:
            left.append(q.get('label') or pid)
            continue
        wt, attrs, pins = m[:3]
        if len(m) > 3:
            stand.append(m[3])
        wid = re.sub(r'[^A-Za-z0-9_]', '_', pid)
        top, lft = 0, 0   # placed after all parts are known (layout below)
        out['parts'].append({'type': wt, 'id': wid, 'top': top, 'left': lft, 'attrs': attrs})
        if wt == 'wokwi-led':   # the guide's LED has its 330 ohm resistor built in: put it in series here too
            out['parts'].append({'type': 'wokwi-resistor', 'id': wid + '_r', 'top': top + 95, 'left': lft - 10, 'rotate': 90, 'attrs': {'value': '330'}})
            out['connections'].append([wid + '_r:2', wid + ':A', 'green', []])
            pins = dict(pins, IN=None)
            mapped[pid] = (wid, pins, {'IN': wid + '_r:1'})
            continue
        mapped[pid] = (wid, pins, {})
    seen = set()
    for g in groups:
        ends = []
        for n in g:
            if n[0] == 'pi':
                bp = board_pin(bid, n[1])
                if bp:
                    ends.append('mcu:' + bp)
            elif n[0] == 'part' and n[1] in mapped:
                wid, pins, direct = mapped[n[1]]
                if n[2] in direct:
                    ends.append(direct[n[2]]); continue
                wp = pins.get(n[2]) or pins.get(str(n[2]).upper())
                if wp:
                    ends.append('%s:%s' % (wid, wp))
        for n in g:   # a part pin that reaches the board but has no simulator pin: say so instead of dropping it silently
            if n[0] == 'part' and n[1] in mapped and n[2] not in mapped[n[1]][2] and not (mapped[n[1]][1].get(n[2]) or mapped[n[1]][1].get(str(n[2]).upper())) and any(m_[0] == 'pi' for m_ in g):
                unm.append('%s %s' % (parts[n[1]].get('label') or n[1], n[2]))
        ends = list(dict.fromkeys(ends))
        if len(ends) < 2:
            continue
        hub = next((e for e in ends if e.startswith('mcu:')), ends[0])
        col = 'black' if 'GND' in hub else 'red' if re.search(r':(5V|3V3|VBUS|VSYS)', hub) else 'green'
        for e in ends:
            if e != hub and (hub, e) not in seen:
                seen.add((hub, e)); out['connections'].append([hub, e, col, []])
    used = set(e for c in out['connections'] for e in c[:2])
    for pid, (wid, pins, direct) in mapped.items():   # a servo whose own battery pack is left out: power it from the board, in the simulator only
        if any(p_['id'] == wid and p_['type'] == 'wokwi-servo' for p_ in out['parts']):
            vp = board_pin(bid, 'VBUS' if bid == 'pico-w' else '5V')
            if wid + ':V+' not in used and vp:
                out['connections'].append(['mcu:' + vp, wid + ':V+', 'red', []])
                stand.append('the servo takes its power from the board here, because its battery pack is not in the simulator')
            if wid + ':GND' not in used:
                out['connections'].append(['mcu:' + board_pin(bid, 'GND'), wid + ':GND', 'black', []])
    # layout: two columns right of the board, each as wide as its widest part, rows tall enough for the tallest; an LED's resistor sits under it
    WP = {'wokwi-lcd1602': (320, 130), 'board-ssd1306': (160, 110), 'wokwi-hc-sr04': (200, 110), 'wokwi-led-ring': (230, 230), 'wokwi-relay-module': (170, 90),
          'wokwi-potentiometer': (120, 120), 'wokwi-servo': (180, 110), 'wokwi-led': (60, 120), 'wokwi-pushbutton': (90, 70)}
    main = [p_ for p_ in out['parts'][1:] if not p_['id'].endswith('_r')]
    w0 = max([WP.get(p_['type'], (140, 110))[0] for p_ in main[0::2]] or [0])
    y = [-40, -40]
    for i_, p_ in enumerate(main):
        c_ = i_ % 2; w_, h_ = WP.get(p_['type'], (140, 110))
        p_['left'] = BW.get(bid, 200) + 50 + (0 if c_ == 0 else w0 + 50); p_['top'] = y[c_]
        r_ = next((r for r in out['parts'] if r['id'] == p_['id'] + '_r'), None)
        if r_:
            r_['left'] = p_['left'] - 20; r_['top'] = p_['top'] + h_ + 10; h_ += 50
        y[c_] += h_ + 40
    if bid in ('esp32-devkit', 'esp32-s3'):   # Wokwi's own ESP32 templates wire the serial monitor like this; without it Serial.print shows nothing
        out['connections'] += [['mcu:TX', '$serialMonitor:RX', '', []], ['mcu:RX', '$serialMonitor:TX', '', []]]
    if len(out['parts']) < 2:
        return None
    code = str(spec.get('code') or '')
    m_n = re.search(r'Adafruit_NeoPixel\s+\w+\s*\(\s*(\d+)|(?:#define|const\s+int)\s+\w*(?:NUM_?LEDS|LED_COUNT|PIXELS?|NUMPIXELS)\w*\s*=?\s*(\d+)', code)
    if m_n:
        for p_ in out['parts']:
            if p_['type'] == 'wokwi-led-ring':
                p_['attrs']['pixels'] = m_n.group(1) or m_n.group(2)
    notes = (['In the simulator: ' + '; '.join(stand) + '.'] if stand else [])
    # a sketch that stops and waits when a part does not answer will wait forever in the simulator if that part is left out
    if left and re.search(r'while\s*\(\s*(true|1)\s*\)|for\s*\(\s*;\s*;\s*\)', code) and re.search(r'begin\s*\(', code):
        notes.append('The code stops if a part does not answer at start-up (look for while (true) in setup). The simulator has no ' + ', '.join(left) + ', so the simulation stops there: in the simulator copy only, put // in front of that while line to try the rest.')
    if unm:
        notes.append('Not wired in the simulator (no matching pin there): ' + ', '.join(dict.fromkeys(unm)) + '.')
    if re.search(r'esp_deep_sleep_start|esp_light_sleep_start|deepSleep\(', code):
        notes.append('Deep sleep is not simulated: the simulator restarts the board straight away instead of sleeping, and values kept in RTC memory start again. On the real board it sleeps as written.')
    if bid in ('esp32-devkit', 'esp32-s3'):
        notes.append('The simulator shows a similar ESP32 board with its own layout: match the wires by pin name, not by position.')
    if bid == 'pico-w' and re.search(r'WiFi\.', code):
        notes.append('Wi-Fi is not simulated for the Pico here: the rest of the code runs, the Wi-Fi part will not connect.')
    return {'board': btype, 'url': 'https://wokwi.com/projects/new/' + path, 'diagram': out, 'left_out': left, 'notes': notes}
