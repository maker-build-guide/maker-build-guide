#!/usr/bin/env python3
"""Board tables for the wiring checker: which board a build uses, its pins as printed, and what each pin can do.

The Raspberry Pi keeps its own physical-pin table in build_guide.py (PIN). This module adds the ESP32 DevKit V1
(DOIT, 30 pins), the Arduino Nano, the Arduino Uno R3 and the Raspberry Pi Pico W / Pico 2 W, and maps board-neutral endpoints {"board": "<label>"}
to one canonical pin id per pin. The page template (bench-template.html, onboard-template.html) draws the same
pins from its own copy of these tables; tests compare the two.

Pin kinds: '3V3', '5V', 'VIN', 'GND', 'IO', 'EN', 'RST', 'AREF', 'IOREF', 'NC'.
Capabilities (caps): 'adc1', 'adc2', 'adc' (Arduino analogue input), 'analog-only', 'input-only', 'pwm', 'sda', 'scl',
'spi', 'uart', 'strap', 'led', 'dac', 'touch'.
"""
import re

DEFAULT_BOARD = 'pi-zero-2w'
BOARD_IDS = ('pi-zero-2w', 'esp32-devkit', 'arduino-nano', 'arduino-uno', 'arduino-uno-r4', 'pico-w', 'esp32-s3', 'xiao-esp32c3', 'lolin-s2-mini', 'nano-shield')

# ---------------------------------------------------------------- ESP32 DevKit V1 (DOIT), 30 pins
# Drawn with the USB end at breadboard column 1. Far row (top of the page) from column 1, then near row.
# Silkscreen, USB at the bottom: left row EN VP VN D34 D35 D32 D33 D25 D26 D27 D14 D12 D13 GND VIN (antenna end first),
# right row D23 D22 TX0 RX0 D21 D19 D18 D5 TX2 RX2 D4 D2 D15 GND 3V3.
ESP32_TOP = ['VIN', 'GND', 'D13', 'D12', 'D14', 'D27', 'D26', 'D25', 'D33', 'D32', 'D35', 'D34', 'VN', 'VP', 'EN']
ESP32_BOTTOM = ['3V3', 'GND.2', 'D15', 'D2', 'D4', 'RX2', 'TX2', 'D5', 'D18', 'D19', 'D21', 'RX0', 'TX0', 'D22', 'D23']
ESP32_GPIO = {'D13': 13, 'D12': 12, 'D14': 14, 'D27': 27, 'D26': 26, 'D25': 25, 'D33': 33, 'D32': 32, 'D35': 35, 'D34': 34,
              'VN': 39, 'VP': 36, 'D15': 15, 'D2': 2, 'D4': 4, 'RX2': 16, 'TX2': 17, 'D5': 5, 'D18': 18, 'D19': 19, 'D21': 21,
              'RX0': 3, 'TX0': 1, 'D22': 22, 'D23': 23}
ESP32_CAPS = {
    36: {'adc1', 'input-only'}, 39: {'adc1', 'input-only'}, 34: {'adc1', 'input-only'}, 35: {'adc1', 'input-only'},
    32: {'adc1', 'touch', 'pwm'}, 33: {'adc1', 'touch', 'pwm'},
    25: {'adc2', 'dac', 'pwm'}, 26: {'adc2', 'dac', 'pwm'}, 27: {'adc2', 'touch', 'pwm'}, 14: {'adc2', 'touch', 'pwm'},
    12: {'adc2', 'touch', 'pwm', 'strap'}, 13: {'adc2', 'touch', 'pwm'}, 15: {'adc2', 'touch', 'pwm', 'strap'},
    2: {'adc2', 'touch', 'pwm', 'strap', 'led'}, 4: {'adc2', 'touch', 'pwm'}, 0: {'adc2', 'strap'},
    16: {'uart', 'pwm'}, 17: {'uart', 'pwm'}, 5: {'pwm', 'strap', 'spi'}, 18: {'pwm', 'spi'}, 19: {'pwm', 'spi'},
    21: {'pwm', 'sda'}, 22: {'pwm', 'scl'}, 23: {'pwm', 'spi'}, 1: {'uart'}, 3: {'uart'},
}
ESP32_FLASH = (6, 7, 8, 9, 10, 11)
ESP32_ADC2 = (0, 2, 4, 12, 13, 14, 15, 25, 26, 27)

# ---------------------------------------------------------------- Arduino Nano (ATmega328P)
# Header pins 1-15: D1/TX D0/RX RESET GND D2..D12 (D12 at the USB end); 16-30: D13 3V3 AREF A0..A7 +5V RESET GND VIN.
# Drawn with the USB end at column 1: far row D12..D2 GND RST RX0 TX1, near row D13 3V3 AREF A0..A7 5V RST GND VIN.
NANO_TOP = ['D12', 'D11', 'D10', 'D9', 'D8', 'D7', 'D6', 'D5', 'D4', 'D3', 'D2', 'GND', 'RST', 'RX0', 'TX1']
NANO_BOTTOM = ['D13', '3V3', 'AREF', 'A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', '5V', 'RST.2', 'GND.2', 'VIN']

# ---------------------------------------------------------------- Arduino Uno R3
# Header sockets, inches from the board's lower-left corner with the USB jack on the left (Arduino reference layout):
# digital header at y 2.0: SCL 0.74, SDA 0.84, AREF 0.94, GND 1.04, D13 1.14 ... D8 1.64, then D7 1.80 ... D0 2.50
# (the 0.16 inch gap between D8 and D7); power header at y 0.1: NC 1.10, IOREF 1.20, RESET 1.30, 3V3 1.40, 5V 1.50,
# GND 1.60, GND 1.70, VIN 1.80; analogue header A0 2.00 ... A5 2.50. Board 2.7 x 2.1 inches (68.6 x 53.3 mm).
UNO_DIGITAL = [('SCL', 0.74), ('SDA', 0.84), ('AREF', 0.94), ('GND.3', 1.04), ('D13', 1.14), ('D12', 1.24), ('D11', 1.34),
               ('D10', 1.44), ('D9', 1.54), ('D8', 1.64), ('D7', 1.80), ('D6', 1.90), ('D5', 2.00), ('D4', 2.10), ('D3', 2.20),
               ('D2', 2.30), ('D1', 2.40), ('D0', 2.50)]
UNO_POWER = [('NC', 1.10), ('IOREF', 1.20), ('RESET', 1.30), ('3V3', 1.40), ('5V', 1.50), ('GND', 1.60), ('GND.2', 1.70),
             ('VIN', 1.80), ('A0', 2.00), ('A1', 2.10), ('A2', 2.20), ('A3', 2.30), ('A4', 2.40), ('A5', 2.50)]

ARDUINO_PWM = (3, 5, 6, 9, 10, 11)

# ---------------------------------------------------------------- Raspberry Pi Pico W and Pico 2 W (same 40-pin layout; also the Pico and Pico 2)
# Board 51 x 21 mm, two rows of 20 pins, rows 17.78 mm apart. Physical pins with the USB socket at the top:
# left 1-20: GP0 GP1 GND GP2 GP3 GP4 GP5 GND GP6 GP7 GP8 GP9 GND GP10 GP11 GP12 GP13 GND GP14 GP15;
# right 40-21: VBUS VSYS GND 3V3_EN 3V3(OUT) ADC_VREF GP28 AGND GP27 GP26 RUN GP22 GND GP21 GP20 GP19 GP18 GND GP17 GP16.
# Drawn with the USB end at column 1: far row is pins 40 down to 21, near row pins 1 to 20.
PICO_TOP = ['VBUS', 'VSYS', 'GND', '3V3_EN', '3V3', 'ADC_VREF', 'GP28', 'AGND', 'GP27', 'GP26', 'RUN', 'GP22', 'GND.2', 'GP21', 'GP20',
            'GP19', 'GP18', 'GND.3', 'GP17', 'GP16']
PICO_BOTTOM = ['GP0', 'GP1', 'GND.4', 'GP2', 'GP3', 'GP4', 'GP5', 'GND.5', 'GP6', 'GP7', 'GP8', 'GP9', 'GND.6', 'GP10', 'GP11', 'GP12',
               'GP13', 'GND.7', 'GP14', 'GP15']
PICO_ADC = (26, 27, 28)
PICO_SDA, PICO_SCL = 4, 5      # the sketches use the core's default I2C pins: GP4 (SDA) and GP5 (SCL)


def _pin(pid, kind, gpio=None, caps=(), row=None, idx=None):
    return {'id': pid, 'label': pid.split('.')[0], 'kind': kind, 'gpio': gpio, 'caps': set(caps), 'row': row, 'idx': idx}


def _esp32():
    pins = {}
    for row, names in (('top', ESP32_TOP), ('bottom', ESP32_BOTTOM)):
        for i, n in enumerate(names):
            base = n.split('.')[0]
            if base in ('VIN', '3V3', 'GND', 'EN'):
                kind = base
            else:
                kind = 'IO'
            g = ESP32_GPIO.get(n)
            pins[n] = _pin(n, kind, g, ESP32_CAPS.get(g, ()) if g is not None else (), row, i)
    return pins


def _nano():
    pins = {}
    for row, names in (('top', NANO_TOP), ('bottom', NANO_BOTTOM)):
        for i, n in enumerate(names):
            base = n.split('.')[0]
            if base in ('3V3', '5V', 'VIN', 'GND', 'AREF'):
                kind, g, caps = base, None, ()
            elif base == 'RST':
                kind, g, caps = 'RST', None, ()
            elif base.startswith('A'):
                a = int(base[1:])
                kind, g = 'IO', 14 + a
                caps = {'adc'} | ({'analog-only'} if a >= 6 else set()) | ({'sda'} if a == 4 else {'scl'} if a == 5 else set())
            else:
                d = int(re.sub(r'\D', '', base))
                kind, g = 'IO', d
                caps = ({'pwm'} if d in ARDUINO_PWM else set()) | ({'uart'} if d in (0, 1) else set()) | ({'led'} if d == 13 else set()) \
                    | ({'spi'} if d in (10, 11, 12, 13) else set())
            pins[n] = _pin(n, kind, g, caps, row, i)
    return pins


# ---------------------------------------------------------------- Arduino Nano on a Nano I/O shield (the common XD-212 style)
# The Nano plugs into the shield's sockets; every pin D2 to D13 and A0 to A7 comes out as its own 3-pin row, printed G V S:
# S is the pin itself, V is the shield's 5V and G its ground. Servos plug straight onto a row; other parts take female jumpers.
# The shield also has a power header (5V, GND, 3V3, VIN) and a DC jack that feeds VIN. No breadboard is needed.
SHIELD_DIG = ['D%d' % d for d in range(2, 14)]
SHIELD_ANA = ['A%d' % a for a in range(8)]
SHIELD_SIZE = (57.0, 53.0)


def _shield():
    pins = {n: p for n, p in _nano().items() if n in SHIELD_DIG + SHIELD_ANA}     # the Nano's own power and serial pins are inside the shield's sockets
    for row, names in (('dig', SHIELD_DIG), ('ana', SHIELD_ANA)):
        for i, n in enumerate(names):
            pins[n]['row'], pins[n]['idx'] = row, i
            pins['5V.' + n] = _pin('5V.' + n, '5V', None, (), row, i)
            pins['GND.' + n] = _pin('GND.' + n, 'GND', None, (), row, i)
    for i, n in enumerate(('5V', 'GND', '3V3', 'VIN')):              # the power header
        pins[n] = _pin(n, n, None, (), 'pow', i)
    return pins


# ---------------------------------------------------------------- ESP32-S3-DevKitC-1 (44 pins, also the common N16R8 copies)
# Header J1 (left with the antenna up, pin 1 at the antenna end): 3V3 3V3 RST 4 5 6 7 15 16 17 18 8 3 46 9 10 11 12 13 14 5V G.
# Header J3: G TX RX 1 2 42 41 40 39 38 37 36 35 0 45 48 47 21 20 19 G G. Printed labels are plain numbers; here they are IO<n>.
# Drawn with the USB end at column 1: far row is J1 from pin 22 down to 1, near row J3 from pin 22 down to 1.
# Genuine boards and copies differ in width (rows 22.86 or 25.4 mm apart), so only the far row (J1) is ever wired: its legs
# sit in row b with one free hole (row a) on every board; the near row lands in row i or j and is left alone.
S3_TOP = ['GND', '5V', 'IO14', 'IO13', 'IO12', 'IO11', 'IO10', 'IO9', 'IO46', 'IO3', 'IO8', 'IO18', 'IO17', 'IO16', 'IO15', 'IO7', 'IO6', 'IO5',
          'IO4', 'RST', '3V3', '3V3.2']
S3_BOTTOM = ['GND.2', 'GND.3', 'IO19', 'IO20', 'IO21', 'IO47', 'IO48', 'IO45', 'IO0', 'IO35', 'IO36', 'IO37', 'IO38', 'IO39', 'IO40', 'IO41',
             'IO42', 'IO2', 'IO1', 'RX', 'TX', 'GND.4']
S3_ADC1 = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10)
S3_ADC2 = (11, 12, 13, 14, 15, 16, 17, 18, 19, 20)
S3_STRAP = (0, 3, 45, 46)


def _s3():
    pins = {}
    for row, names in (('top', S3_TOP), ('bottom', S3_BOTTOM)):
        for i, n in enumerate(names):
            base = n.split('.')[0]
            g, caps = None, set()
            if base in ('GND', '3V3'):
                kind = base
            elif base == '5V':
                kind = 'VIN'          # the USB 5V; also where a 5V supply can feed the board
            elif base == 'RST':
                kind = 'RST'
            else:
                g = {'RX': 44, 'TX': 43}.get(base) if base in ('RX', 'TX') else int(base[2:])
                kind = 'IO'
                caps = {'pwm'} | ({'adc1'} if g in S3_ADC1 else set()) | ({'adc2'} if g in S3_ADC2 else set()) | ({'strap'} if g in S3_STRAP else set())
            pins[n] = _pin(n, kind, g, caps, row, i)
    return pins


# ---------------------------------------------------------------- Seeed Studio XIAO ESP32C3 (14 pins, 21 x 17.8 mm)
# USB socket at the top: left D0 D1 D2 D3 D4 D5 D6, right 5V GND 3V3 D10 D9 D8 D7. Rows 15.24 mm apart, like the Nano.
# Chip pins: D0 GPIO2, D1 GPIO3, D2 GPIO4, D3 GPIO5, D4 GPIO6 (SDA), D5 GPIO7 (SCL), D6 GPIO21 (TX), D7 GPIO20 (RX), D8 GPIO8, D9 GPIO9, D10 GPIO10.
# Drawn with the USB end at column 1: far row 5V GND 3V3 D10 D9 D8 D7, near row D0 to D6.
XIAO_TOP = ['5V', 'GND', '3V3', 'D10', 'D9', 'D8', 'D7']
XIAO_BOTTOM = ['D0', 'D1', 'D2', 'D3', 'D4', 'D5', 'D6']
XIAO_C3_GPIO = {'D0': 2, 'D1': 3, 'D2': 4, 'D3': 5, 'D4': 6, 'D5': 7, 'D6': 21, 'D7': 20, 'D8': 8, 'D9': 9, 'D10': 10}
XIAO_C3_CAPS = {'D0': {'adc1', 'strap'}, 'D1': {'adc1'}, 'D2': {'adc1'}, 'D3': {'adc2'}, 'D4': {'sda'}, 'D5': {'scl'}, 'D6': {'uart'}, 'D7': {'uart'},
                'D8': {'strap'}, 'D9': {'strap', 'boot'}, 'D10': set()}


# ---------------------------------------------------------------- LOLIN (Wemos) S2 Mini, ESP32-S2 (32 pins, 34.3 x 25.4 mm)
# Four header columns, 8 pins each, the USB-C socket at the bottom. Top to bottom (antenna end first), component side up:
# left outer EN 3 5 7 9 11 12 3V3; left inner 1 2 4 6 8 10 13 14; right inner 40 38 36 34 21 17 GND 15; right outer 39 37 35 33 18 16 GND VBUS.
# The outer columns follow the D1 mini layout (EN ... 3V3 / ... GND 5V). Inner and outer pins of one side share a breadboard
# column, so the board never goes into a breadboard: it stands beside it and every pin is reached with a female jumper wire.
# Arduino core (variants/lolin_s2_mini): LED 15, SDA 33, SCL 35, SPI SCK 7 MISO 9 MOSI 11 SS 12, UART TX 39 RX 37, A0-A19 = GPIO1-20.
S2_COLS = {'lo': ['EN', 'IO3', 'IO5', 'IO7', 'IO9', 'IO11', 'IO12', '3V3'],
           'li': ['IO1', 'IO2', 'IO4', 'IO6', 'IO8', 'IO10', 'IO13', 'IO14'],
           'ri': ['IO40', 'IO38', 'IO36', 'IO34', 'IO21', 'IO17', 'GND', 'IO15'],
           'ro': ['IO39', 'IO37', 'IO35', 'IO33', 'IO18', 'IO16', 'GND.2', 'VBUS']}
S2_ADC1 = tuple(range(1, 11))
S2_ADC2 = tuple(range(11, 21))


def _s2mini():
    pins = {}
    for col, names in S2_COLS.items():
        for i, n in enumerate(names):
            base = n.split('.')[0]
            g, caps = None, set()
            if base in ('GND', '3V3', 'EN'):
                kind = base
            elif base == 'VBUS':
                kind = 'VIN'          # the USB 5V; also where a 5V supply can feed the board
            else:
                g = int(base[2:])
                kind = 'IO'
                caps = {'pwm'} | ({'adc1'} if g in S2_ADC1 else set()) | ({'adc2'} if g in S2_ADC2 else set()) | ({'touch'} if g <= 14 else set()) \
                    | ({'dac'} if g in (17, 18) else set()) | ({'led'} if g == 15 else set()) | ({'sda'} if g == 33 else {'scl'} if g == 35 else set()) \
                    | ({'spi'} if g in (7, 9, 11, 12) else set()) | ({'uart'} if g in (37, 39) else set())
            pins[n] = _pin(n, kind, g, caps, col, i)
    return pins


def _xiao():
    pins = {}
    for row, names in (('top', XIAO_TOP), ('bottom', XIAO_BOTTOM)):
        for i, n in enumerate(names):
            if n in ('GND', '3V3'):
                pins[n] = _pin(n, n, None, (), row, i)
            elif n == '5V':
                pins[n] = _pin(n, 'VIN', None, (), row, i)
            else:
                pins[n] = _pin(n, 'IO', XIAO_C3_GPIO[n], {'pwm'} | XIAO_C3_CAPS[n], row, i)
    return pins


def _pico():
    pins = {}
    for row, names in (('top', PICO_TOP), ('bottom', PICO_BOTTOM)):
        for i, n in enumerate(names):
            base = n.split('.')[0]
            g, caps = None, set()
            if base in ('GND', 'AGND'):
                kind = 'GND'
            elif base == 'VBUS':
                kind = '5V'          # the USB 5V, live only while USB power is plugged in
            elif base == 'VSYS':
                kind = 'VIN'         # battery input, 1.8 to 5.5V
            elif base == '3V3':
                kind = '3V3'
            elif base == 'RUN':
                kind = 'RST'
            elif base in ('3V3_EN', 'ADC_VREF'):
                kind = 'KEEP'        # leave unconnected
            else:
                g = int(base[2:])
                kind = 'IO'
                caps = {'pwm'} | ({'adc'} if g in PICO_ADC else set()) | ({'sda'} if g == PICO_SDA else set()) | ({'scl'} if g == PICO_SCL else set())
            p = _pin(n, kind, g, caps, row, i)
            if base == 'AGND':
                p['label'] = 'AGND'
            pins[n] = p
    return pins


def _uno():
    pins = {}
    for row, header in (('digital', UNO_DIGITAL), ('power', UNO_POWER)):
        for i, (n, xin) in enumerate(header):
            base = n.split('.')[0]
            if base in ('3V3', '5V', 'VIN', 'GND', 'AREF', 'IOREF', 'NC'):
                kind, g, caps = base, None, ()
            elif base == 'RESET':
                kind, g, caps = 'RST', None, ()
            elif base in ('SDA', 'SCL'):
                kind, g, caps = 'IO', (18 if base == 'SDA' else 19), {'adc', base.lower()}
            elif base.startswith('A'):
                a = int(base[1:])
                kind, g = 'IO', 14 + a
                caps = {'adc'} | ({'sda'} if a == 4 else {'scl'} if a == 5 else set())
            else:
                d = int(base[1:])
                kind, g = 'IO', d
                caps = ({'pwm'} if d in ARDUINO_PWM else set()) | ({'uart'} if d in (0, 1) else set()) | ({'led'} if d == 13 else set()) \
                    | ({'spi'} if d in (10, 11, 12, 13) else set())
            p = _pin(n, kind, g, caps, row, i)
            p['xin'] = xin
            pins[n] = p
    return pins


BOARDS = {
    'pi-zero-2w': {'id': 'pi-zero-2w', 'pi': True, 'name': 'Raspberry Pi Zero 2 W', 'short': 'Pi', 'the': 'the Pi', 'logic': 3.3,
                   'on_bb': False, 'family': 'pi'},
    'esp32-devkit': {'id': 'esp32-devkit', 'pi': False, 'name': 'ESP32 DevKit V1 (30 pins)', 'short': 'ESP32', 'the': 'the ESP32', 'logic': 3.3,
                     'on_bb': True, 'family': 'esp32', 'pins': _esp32(), 'span': (1, 18), 'size_mm': (51.5, 28.3),
                     'row_mm': 25.4, 'base_ma': 250, 'v33_ma': 500, 'vin': (5.0, 12.0), 'usb': 'micro-USB',
                     'regulator': 'AMS1117 3.3V regulator'},
    'arduino-nano': {'id': 'arduino-nano', 'pi': False, 'name': 'Arduino Nano', 'short': 'Nano', 'the': 'the Nano', 'logic': 5.0,
                     'on_bb': True, 'family': 'arduino', 'pins': _nano(), 'span': (1, 16), 'size_mm': (43.2, 17.8),
                     'row_mm': 15.24, 'base_ma': 40, 'v33_ma': 50, 'vin': (7.0, 12.0), 'usb': 'mini-USB',
                     'analog': ['A%d' % i for i in range(8)], 'io_total_ma': 200},
    'arduino-uno': {'id': 'arduino-uno', 'pi': False, 'name': 'Arduino Uno R3', 'short': 'Uno', 'the': 'the Uno', 'logic': 5.0,
                    'on_bb': False, 'family': 'arduino', 'pins': _uno(), 'size_mm': (68.6, 53.3), 'base_ma': 50, 'v33_ma': 150,
                    'vin': (7.0, 12.0), 'usb': 'USB-B', 'analog': ['A%d' % i for i in range(6)], 'io_total_ma': 200,
                    'joined': [('SDA', 'A4'), ('SCL', 'A5')]},
    # UNO R4 WiFi (and R4 Minima): the Uno R3's sockets in the same places, but a Renesas chip whose pins give far less current
    'arduino-uno-r4': {'id': 'arduino-uno-r4', 'pi': False, 'name': 'Arduino UNO R4 WiFi', 'short': 'Uno R4', 'the': 'the Uno R4', 'logic': 5.0,
                       'on_bb': False, 'family': 'arduino', 'pins': _uno(), 'size_mm': (68.6, 53.3), 'base_ma': 120, 'v33_ma': 100,
                       'vin': (6.0, 24.0), 'usb': 'USB-C', 'analog': ['A%d' % i for i in range(6)], 'io_total_ma': 60, 'pin_ma': (8, 10),
                       'joined': [('SDA', 'A4'), ('SCL', 'A5')], 'usb_native': True},
    'esp32-s3': {'id': 'esp32-s3', 'pi': False, 'name': 'ESP32-S3 DevKitC-1', 'short': 'ESP32-S3', 'the': 'the ESP32-S3', 'logic': 3.3,
                 'on_bb': True, 'family': 'esp32', 'pins': _s3(), 'span': (1, 25), 'size_mm': (63.0, 25.4),
                 'row_mm': 22.86, 'base_ma': 250, 'v33_ma': 500, 'vin': (4.5, 5.5), 'usb': 'USB-C', 'regulator': '3.3V regulator',
                 'far_only': True},
    'xiao-esp32c3': {'id': 'xiao-esp32c3', 'pi': False, 'name': 'Seeed Studio XIAO ESP32C3', 'short': 'XIAO', 'the': 'the XIAO', 'logic': 3.3,
                     'on_bb': True, 'family': 'esp32', 'pins': _xiao(), 'span': (1, 8), 'size_mm': (21.0, 17.8),
                     'row_mm': 15.24, 'base_ma': 200, 'v33_ma': 500, 'vin': (4.5, 5.5), 'usb': 'USB-C', 'regulator': '3.3V regulator',
                     'no_vin_feed': True},
    'lolin-s2-mini': {'id': 'lolin-s2-mini', 'pi': False, 'name': 'LOLIN S2 Mini (ESP32-S2)', 'short': 'S2 Mini', 'the': 'the S2 Mini', 'logic': 3.3,
                      'on_bb': False, 'family': 'esp32', 'pins': _s2mini(), 'size_mm': (34.3, 25.4), 'base_ma': 250, 'v33_ma': 500,
                      'vin': (4.75, 5.5), 'usb': 'USB-C', 'regulator': 'ME6211 3.3V regulator (500 mA)', 'usb_native': True},
    'nano-shield': {'id': 'nano-shield', 'pi': False, 'name': 'Arduino Nano on a Nano I/O shield', 'short': 'shield', 'the': 'the shield', 'logic': 5.0,
                    'on_bb': False, 'family': 'arduino', 'pins': _shield(), 'size_mm': SHIELD_SIZE, 'base_ma': 40, 'v33_ma': 50, 'vin': (7.0, 12.0),
                    'usb': 'mini-USB', 'analog': ['A%d' % i for i in range(8)], 'io_total_ma': 200, 'shield': True},
    'pico-w': {'id': 'pico-w', 'pi': False, 'name': 'Raspberry Pi Pico W or Pico 2 W', 'short': 'Pico', 'the': 'the Pico', 'logic': 3.3,
               'on_bb': True, 'family': 'pico', 'pins': _pico(), 'span': (1, 20), 'size_mm': (51.0, 21.0),
               'row_mm': 17.78, 'base_ma': 150, 'v33_ma': 300, 'vin': (1.8, 5.5), 'usb': 'micro-USB',
               'io_total_ma': 50, 'pin_ma': (8, 12)},
}

# Breadboard rows used by the boards that plug into it. ROW index 0..4 is the distance from the centre gap
# (3.81, 6.35, 8.89, 11.43, 13.97 mm), side -1 is the far half (rows a-e), +1 the near half (rows f-j).
ROW_MM = [3.81, 6.35, 8.89, 11.43, 13.97]
ROW_LETTER = {(-1, 4): 'a', (-1, 3): 'b', (-1, 2): 'c', (-1, 1): 'd', (-1, 0): 'e', (1, 0): 'f', (1, 1): 'g', (1, 2): 'h', (1, 3): 'i', (1, 4): 'j'}


def bb_geometry(board_id, free='top'):
    """For a board that plugs into the breadboard: {pin id: {'col', 'side', 'row', 'holes', 'flat'}}.
    'row' is the ROW index its leg sits in, 'holes' the ROW indexes left for wires in the same column, and
    'flat' True when those holes are under the board (only a flat jumper laid before the board goes in fits)."""
    b = BOARDS[board_id]
    out = {}
    if board_id == 'esp32-devkit':
        # rows 25.4 mm apart: legs in b and j (one free row, a, on the far side) or a and i (free row j on the near side)
        top_row, bot_row = (3, 4) if free == 'top' else (4, 3)
    elif board_id == 'esp32-s3':
        top_row, bot_row = 3, 3      # ESP32-S3: far legs in row b (free hole in row a); the near row is never wired
    elif board_id == 'pico-w':
        top_row, bot_row = 2, 2      # Pico: legs in rows c and h, 17.78 mm apart, two free holes on each side
    else:
        top_row, bot_row = 2, 1      # Nano: legs in rows c and g, 15.24 mm apart
    for p in b['pins'].values():
        side = -1 if p['row'] == 'top' else 1
        r = top_row if side < 0 else bot_row
        if board_id == 'esp32-devkit':
            blocked = (side > 0) == (free == 'top')
            holes = [r - 1] if blocked else [4]
        elif board_id == 'esp32-s3':
            blocked = False
            holes = [4] if side < 0 else []
        else:
            holes = list(range(r + 1, 5))
            blocked = False
        out[p['id']] = {'col': 1 + p['idx'], 'side': side, 'row': r, 'holes': holes, 'flat': blocked}
    return out


def uno_socket_xz(p, ux=-20.0, uz=-70.0):
    """Scene position (x, z) of an Uno header socket. The Uno lies behind the breadboard turned half a turn, so its
    USB jack points right (toward the supply) and the digital header faces the breadboard."""
    xs = p['xin'] * 25.4
    ys = 50.8 if p['row'] == 'digital' else 2.54
    return (round(ux + 34.29 - xs, 3), round(uz + (ys - 26.67), 3))


S2_COL_Z = {'lo': 11.43, 'li': 8.89, 'ri': -8.89, 'ro': -11.43}


def s2_pin_xz(p, ux=-30.0, uz=-72.0, length=34.3):
    """Scene position (x, z) of an S2 Mini header pin. The board lies behind the breadboard, antenna end to the left and
    USB-C to the right, pins up; its left columns (with 3V3 and EN) come nearest the breadboard."""
    return (round(ux - length / 2 + 6 + p['idx'] * 2.54, 3), round(uz + S2_COL_Z[p['row']], 3))


# ---------------------------------------------------------------- names people write for a pin
def esp32_aliases():
    a = {}
    for pid, p in BOARDS['esp32-devkit']['pins'].items():
        a[pid.upper()] = pid
        g = p['gpio']
        if g is not None:
            for f in ('GPIO%d', 'IO%d', 'D%d', 'G%d', '%d'):
                a.setdefault(f % g, pid)
    a.update({'3.3V': '3V3', '3V3': '3V3', 'GND': 'GND', '5V': 'VIN', 'SVP': 'VP', 'SVN': 'VN', 'TX': 'TX0', 'RX': 'RX0',
              'TXD0': 'TX0', 'RXD0': 'RX0', 'TXD2': 'TX2', 'RXD2': 'RX2', 'EN': 'EN', 'RST': 'EN'})
    return a


def arduino_aliases(board_id):
    a = {}
    for pid in BOARDS[board_id]['pins']:
        a[pid.upper()] = pid
    a.update({'3.3V': '3V3', '+5V': '5V', 'GND': 'GND'})
    if board_id == 'arduino-nano':
        a.update({'D0': 'RX0', 'RX': 'RX0', 'D1': 'TX1', 'TX': 'TX1', 'TX0': 'TX1', 'RX1': 'RX0', 'RESET': 'RST'})
    else:
        a.update({'RST': 'RESET', 'RX': 'D0', 'TX': 'D1', 'RX0': 'D0', 'TX1': 'D1', 'GND.1': 'GND'})
    for i in range(8):
        if ('A%d' % i) in BOARDS[board_id]['pins']:
            a['D%d' % (14 + i)] = 'A%d' % i
    for d in range(14):
        key = 'D%d' % d
        if key in a:
            a.setdefault(str(d), a[key])
    return a


def s3_aliases():
    a = {}
    for pid, p in BOARDS['esp32-s3']['pins'].items():
        a[pid.upper()] = pid
        g = p['gpio']
        if g is not None:
            for f in ('GPIO%d', 'IO%d', 'G%d', 'D%d', '%d'):
                a.setdefault(f % g, pid)
    a.update({'3.3V': '3V3', 'G': 'GND', 'VIN': '5V', '+5V': '5V', 'EN': 'RST', 'RESET': 'RST', 'TXD0': 'TX', 'RXD0': 'RX', 'TX0': 'TX', 'RX0': 'RX'})
    return a


def xiao_aliases():
    a = {}
    for pid, p in BOARDS['xiao-esp32c3']['pins'].items():
        a[pid.upper()] = pid
        if p['gpio'] is not None:
            a.setdefault('GPIO%d' % p['gpio'], pid)
    a.update({'3.3V': '3V3', 'VIN': '5V', 'VBUS': '5V', '+5V': '5V', 'A0': 'D0', 'A1': 'D1', 'A2': 'D2', 'A3': 'D3', 'SDA': 'D4', 'SCL': 'D5', 'TX': 'D6', 'RX': 'D7',
              'SCK': 'D8', 'MISO': 'D9', 'MOSI': 'D10'})
    return a


def s2_aliases():
    a = {}
    for pid, p in BOARDS['lolin-s2-mini']['pins'].items():
        a[pid.upper()] = pid
        g = p['gpio']
        if g is not None:
            for f in ('GPIO%d', 'IO%d', 'G%d', 'D%d', '%d'):
                a.setdefault(f % g, pid)
            if 1 <= g <= 20:
                a.setdefault('A%d' % (g - 1), pid)
    a.update({'3.3V': '3V3', '5V': 'VBUS', '+5V': 'VBUS', 'VIN': 'VBUS', 'RST': 'EN', 'RESET': 'EN', 'SDA': 'IO33', 'SCL': 'IO35',
              'SCK': 'IO7', 'MISO': 'IO9', 'MOSI': 'IO11', 'SS': 'IO12', 'TX': 'IO39', 'RX': 'IO37', 'LED': 'IO15'})
    return a


def pico_aliases():
    a = {}
    for pid, p in BOARDS['pico-w']['pins'].items():
        a[pid.upper()] = pid
        g = p['gpio']
        if g is not None:
            for f in ('GP%d', 'GPIO%d', 'IO%d', 'G%d', 'D%d', '%d'):
                a.setdefault(f % g, pid)
    a.update({'3.3V': '3V3', '3V3(OUT)': '3V3', '3V3OUT': '3V3', '3V3_OUT': '3V3', '5V': 'VBUS', '+5V': 'VBUS', 'GND': 'GND', 'RESET': 'RUN', 'RST': 'RUN',
              'EN': '3V3_EN', '3V3EN': '3V3_EN', 'VREF': 'ADC_VREF', 'ADCVREF': 'ADC_VREF', 'A0': 'GP26', 'A1': 'GP27', 'A2': 'GP28',
              'ADC0': 'GP26', 'ADC1': 'GP27', 'ADC2': 'GP28', 'SDA': 'GP4', 'SCL': 'GP5'})
    return a


def shield_aliases():
    a = {n: n for n in BOARDS['nano-shield']['pins']}
    a.update({'V': '5V', 'G': 'GND', '+5V': '5V', 'VCC': '5V', '3.3V': '3V3', 'GND.1': 'GND'})
    for i in range(8):
        a['D%d' % (14 + i)] = 'A%d' % i
    for d in range(2, 14):
        a[str(d)] = 'D%d' % d
    for n in SHIELD_DIG + SHIELD_ANA:
        a['V' + n[1:] if n[0] == 'D' else 'V' + n] = '5V.' + n          # "V2" is row 2's V pin; "VA0" row A0's
        a['G' + n[1:] if n[0] == 'D' else 'G' + n] = 'GND.' + n
        a['S' + n[1:] if n[0] == 'D' else 'S' + n] = n
        a['5V.' + n] = '5V.' + n
        a['GND.' + n] = 'GND.' + n
    return a


ALIASES = {'nano-shield': shield_aliases(), 'lolin-s2-mini': s2_aliases(), 'xiao-esp32c3': xiao_aliases(), 'esp32-s3': s3_aliases(), 'pico-w': pico_aliases(), 'esp32-devkit': esp32_aliases(), 'arduino-nano': arduino_aliases('arduino-nano'), 'arduino-uno': arduino_aliases('arduino-uno'), 'arduino-uno-r4': arduino_aliases('arduino-uno-r4')}


def canon(board_id, label):
    """Canonical pin id for a written label, or (None, reason)."""
    b = BOARDS[board_id]
    s = str(label).strip().upper().replace(' ', '')
    s = re.sub(r'^(?:PIN)', '', s)
    if board_id == 'esp32-devkit':
        m = re.fullmatch(r'(?:GPIO|IO|D|G)?(\d+)', s)
        if m:
            g = int(m.group(1))
            if g in ESP32_FLASH:
                return None, ('GPIO%d is wired to the ESP32\'s flash memory chip (GPIO6 to GPIO11) and can never be used. '
                              'The 30-pin DevKit V1 does not even bring it out. Pick a free GPIO such as D25, D26, D27, D32 or D33.' % g)
            if g == 0:
                return None, 'GPIO0 is the BOOT button on the DevKit V1 and is not on its 30-pin header. Pick another pin.'
        if s in ('SD0', 'SD1', 'SD2', 'SD3', 'CMD', 'CLK', 'SDO', 'SDI'):
            return None, 'Pin %s is one of the ESP32\'s flash pins (GPIO6 to GPIO11) and can never be used.' % label
    if board_id == 'esp32-s3':
        m = re.fullmatch(r'(?:GPIO|IO|G|D)?(\d+)', s)
        if m and int(m.group(1)) in tuple(range(22, 35)):
            return None, ('GPIO%s is not on the ESP32-S3 DevKitC-1 header (GPIO26 to GPIO32 run its flash memory). Pick a far-row pin such as IO4, IO5, IO6 or IO7.' % m.group(1))
    if board_id == 'pico-w':
        m = re.fullmatch(r'(?:GPIO|GP|IO|G|D)?(\d+)', s)
        if m and int(m.group(1)) in (23, 24, 25, 29):
            return None, ('GP%s is used inside the Pico for its wireless chip and is not on the header. Pick a free pin from GP0 to GP22, or GP26 to GP28.' % m.group(1))
    pid = ALIASES[board_id].get(s)
    if pid:
        return pid, None
    names = [p['label'] for p in b['pins'].values()]
    seen = []
    for n in names:
        if n not in seen:
            seen.append(n)
    return None, 'the %s has no pin %r. Its pins are labelled: %s.' % (b['name'], label, ', '.join(seen))


def pin_label(board_id, pid):
    """How a pin is named in messages and on the page: as printed, with the GPIO number on the ESP32 where it differs."""
    b = BOARDS[board_id]
    p = b['pins'][pid]
    lab = p['label']
    if board_id == 'esp32-devkit' and p['gpio'] is not None and lab != 'D%d' % p['gpio']:
        return '%s (GPIO%d)' % (lab, p['gpio'])
    if b.get('shield') and p['row'] in ('dig', 'ana'):
        row = pid.split('.')[-1]
        rn = row[1:] if row[0] == 'D' else row
        return ('S on row %s (%s)' % (rn, row)) if p['kind'] == 'IO' else ('%s on row %s' % ('V' if p['kind'] == '5V' else 'G', rn))
    if b.get('shield') and p['row'] == 'pow':
        return '%s on the power header' % lab
    if board_id == 'esp32-s3' and p['gpio'] is not None and lab.startswith('IO'):
        return '%s (printed %s)' % (lab, lab[2:])
    return lab


def gpio_to_pin(board_id, n):
    """Map a pin number used in an Arduino sketch (digital number, or 14+ for A0...) to a pin id."""
    for pid, p in BOARDS[board_id]['pins'].items():
        if p['kind'] == 'IO' and p['gpio'] == n and not (board_id.startswith('arduino-uno') and pid in ('SDA', 'SCL')):
            return pid
    return None
