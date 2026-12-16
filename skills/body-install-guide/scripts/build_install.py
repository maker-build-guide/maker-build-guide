#!/usr/bin/env python3
"""Run the fit check for a chosen body and build the 3D install guide page.

Usage:  python3 build_install.py spec.json out.html

The design is the fixed "base box" layout: servos and speaker inside the body, and the Pi, servo
driver, amplifier, USB microphone and power bank in a box under it. The script works out the
fit, the wiring steps, the parts list, the safety checks and the starter code from a short spec.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'bench-wiring-guide', 'scripts'))
from build_guide import mains_hits, MAINS_MSG, run_safely, check_options  # noqa: E402

SERVO_AXIS = 31.0     # body plus gearbox plus shaft, along the shaft, mm
SERVO_LONG = 32.4     # across the mounting ears, mm
SERVO_THICK = 12.2
ROD = 6.0
SPEAKER = 28.0
ROLES = ('top', 'left', 'right')


def fit(cav, servos):
    w, d, h = cav
    roles = [s['role'] for s in servos]
    rows, speaker_place, suggestions = [], 'body', []

    def row(part, need, spare, extra=''):
        if spare < 0:
            rows.append({'part': part, 'need': need, 'result': 'Does not fit', 'status': 'fail', 'note': '%d mm too big%s' % (round(-spare), extra)})
        elif spare < 10:
            rows.append({'part': part, 'need': need, 'result': 'Tight', 'status': 'watch', 'note': '%d mm spare%s' % (round(spare), extra)})
        else:
            rows.append({'part': part, 'need': need, 'result': 'Fits', 'status': 'pass', 'note': ''})
        return spare

    sides = [r for r in roles if r in ('left', 'right')]
    if len(sides) == 2:
        need = 2 * SERVO_AXIS + ROD
        if row('Two side servos, back to back', '%d mm of the %d mm width' % (need, w), w - need) < 0:
            suggestions.append('Use one servo to drive both sides through a shared linkage.')
    elif len(sides) == 1:
        need = SERVO_AXIS + ROD
        row('One side servo', '%d mm of the %d mm width' % (need, w), w - need)
    if 'top' in roles:
        spare = min(w - SERVO_AXIS, d - (SERVO_THICK + ROD + 2))
        if row('Top servo', '%d x %d x %d mm' % (SERVO_AXIS, SERVO_LONG, SERVO_THICK), spare) < 0:
            suggestions.append('Choose a larger body, or move the top movement to a pull cord driven from the base box.')
    stack = (SERVO_LONG + 6 if 'top' in roles else 0) + (SERVO_LONG + 6 if sides else 0)
    sp_spare = min(w - (SPEAKER + 4), h - stack - (SPEAKER + 6), d - (SERVO_THICK + ROD + 7))
    if sp_spare < 0:
        speaker_place = 'box'
        rows.append({'part': 'Speaker, 28 mm', 'need': '28 mm across, 5 mm deep', 'result': 'In base box', 'status': 'watch',
                     'note': 'no room in the body'})
    else:
        row('Speaker, 28 mm', '28 mm across, 5 mm deep', sp_spare)
    if stack:
        if row('Servos stacked on the spine', '%d mm of the %d mm height' % (stack, h), h - stack) < 0:
            suggestions.append('Choose a taller body or use fewer servos.')
    rows.append({'part': 'Spine rod, 6 mm', 'need': 'Centre back', 'result': 'Fits', 'status': 'pass', 'note': ''})
    rows.append({'part': 'Pi, amplifier, servo driver, power bank', 'need': 'Too big for the body', 'result': 'In base box', 'status': 'pass', 'note': ''})
    return rows, speaker_place, suggestions


def low(text):
    """Lower-case a label for use mid-sentence, keeping units and abbreviations such as 7.4V, 2S, UBEC and LED."""
    return ' '.join(w if (any(c.isdigit() for c in w) or sum(c.isupper() for c in w) > 1) else w.lower() for w in str(text).split(' '))


def ident(label, i):
    s = re.sub(r'[^A-Za-z0-9]+', '_', label).strip('_').upper()
    return s if s and not s[0].isdigit() else 'SERVO_%d' % i


def pyPath(p):
    """A Pi path as Python: a file in a home folder becomes ~/..., so it works whatever username the person chose."""
    m = re.match(r'^/home/[^/]+/(.+)$', p)
    return 'os.path.expanduser("~/%s")' % m.group(1) if m else '"%s"' % p


def make_code(servos, behaviour, sound_file, trigger='button'):
    names = [ident(s['label'], i) for i, s in enumerate(servos)]
    top = [n for n, s in zip(names, servos) if s['role'] == 'top']
    side = [(n, s['role']) for n, s in zip(names, servos) if s['role'] != 'top']
    motion = trigger == 'motion'
    L = ['from gpiozero import %s, LED' % ('MotionSensor' if motion else 'Button'), 'from adafruit_servokit import ServoKit',
         *([] if motion else ['from signal import pause']),
         'import os, subprocess, threading, time', '', 'pir = MotionSensor(17)   # motion sensor OUT on pin 11' if motion else 'button = Button(17)', 'led = LED(27)', 'kit = ServoKit(channels=16)',
         ', '.join(names) + ' = ' + ', '.join(str(i) for i in range(len(names))),
         *(['MIC = "plughw:1"      # USB microphone', 'SPK = "plughw:0"      # amplifier', 'CLIP = "/tmp/heard.wav"'] if behaviour != 'sound'
           else ['SPK = "plughw:0"      # amplifier', 'CLIP = %s   # the sound it plays' % pyPath(sound_file)]),
         *(['CALL = %s   # its own sound, played after the recording' % pyPath(sound_file)] if behaviour == 'both' else []), '',
         'SETUP = True   # True: every servo goes to 90 and holds, for building (Mechanics tab). Set to False when the toy is built.',
         'DIR = [%s]    # one per servo: change a 1 to -1 if that part moves the wrong way' % ', '.join('1' for _ in names),
         'TRIM = [%s]   # one per servo: a few degrees, to line up its middle position' % ', '.join('0' for _ in names), '',
         'def turn(ch, angle):', '    kit.servo[ch].angle = max(0, min(180, 90 + DIR[ch] * (angle - 90) + TRIM[ch]))', '',
         'def rest():']
    L += ['    turn(%s, 90)' % n for n in names]
    L += ['', 'if SETUP:', '    rest()', '    print("SETUP: every servo is at 90. Build the moving parts, then set SETUP = False.")', '    while True:', '        time.sleep(1)', '']
    if side:
        L += ['def lift():']
        L += ['    turn(%s, %d)' % (n, 60 if r == 'left' else 120) for n, r in side]
        L += ['    time.sleep(0.4)']
        L += ['    turn(%s, 90)' % n for n, r in side]
        L += ['']
    L += ['def talk(stop):', '    while not stop.is_set():']
    if top:
        L += ['        turn(%s, 115)' % top[0], '        time.sleep(0.15)', '        turn(%s, 90)' % top[0], '        time.sleep(0.15)']
    else:
        L += ['        time.sleep(0.1)']
    if behaviour != 'sound':
        L += ['', 'def listen_and_repeat():', '    led.on()',
              '    subprocess.run(["arecord", "-D", MIC, "-f", "S16_LE",',
              '                    "-r", "16000", "-c", "1", "-d", "4", CLIP])', '    led.off()']
    else:
        L += ['', 'def make_sound():', '    led.on()']
    if side:
        L += ['    lift()']
    L += ['    stop = threading.Event()', '    t = threading.Thread(target=talk, args=(stop,))', '    t.start()',
          '    subprocess.run(["aplay", "-D", SPK, CLIP])',
          *(['    subprocess.run(["aplay", "-D", SPK, CALL])'] if behaviour == 'both' else []),
          '    stop.set()', '    t.join()', '    rest()',
          *(['    led.off()'] if behaviour == 'sound' else []), '',
          'rest()']
    fn = 'make_sound' if behaviour == 'sound' else 'listen_and_repeat'
    if motion:
        L += ['while True:', '    pir.wait_for_motion()     # someone walks past', '    %s()' % fn,
              '    time.sleep(5)             # a short rest before it can start again', '    pir.wait_for_no_motion()']
    else:
        L += ['button.when_pressed = %s' % fn, 'pause()']
    return '\n'.join(L)


def shape_errors(spec):
    """Types of every field the builder reads, so a mistyped spec gets a clear message instead of a traceback."""
    errors = []
    for key in ('title', 'goal', 'behaviour', 'code', 'code_file', 'code_intro', 'code_note', 'bench_url'):
        if key in spec and not isinstance(spec[key], str):
            errors.append('"%s" must be text.' % key)
    if len(str(spec.get('title') or '')) > 150:
        errors.append('"title" must be 150 characters or fewer (it is the page heading and is read aloud).')
    for key in ('config', 'install', 'linkages'):
        if key in spec and not (isinstance(spec[key], list) and all(isinstance(x, str) and x.strip() for x in spec[key])):
            errors.append('"%s" must be a list of lines of text.' % key)
    body = spec.get('body')
    if not isinstance(body, dict):
        errors.append('The spec needs "body": {"name": ..., "cavity_mm": [width, depth, height], "measured": false}.')
    else:
        for key in ('name', 'why'):
            if key in body and not isinstance(body[key], str):
                errors.append('body.%s must be text.' % key)
        if 'measured' in body and not isinstance(body['measured'], bool):
            errors.append('body.measured must be true or false.')
    sv = spec.get('servos')
    if sv is not None and not (isinstance(sv, list) and all(isinstance(x, dict) and isinstance(x.get('label', ''), str) and len(x.get('label', '')) <= 40
                                                            and isinstance(x.get('role', ''), str) for x in sv)):
        errors.append('"servos" must be a list of {"label": "Beak servo", "role": "top"}, each label 40 characters or fewer.')
    sf = spec.get('sound_file')
    if sf is not None and not (isinstance(sf, str) and re.fullmatch(r'/[A-Za-z0-9_./ -]+\.wav', sf)):
        errors.append('"sound_file" must be the WAV file\'s full path on the Pi, such as "/home/pi/bark.wav" (letters, numbers, - _ . / only).')
    ep = spec.get('extra_parts')
    if ep is not None and not (isinstance(ep, list) and all(isinstance(x, dict) and isinstance(x.get('name'), str) and x['name'].strip()
                                                            and all(isinstance(x.get(k, ''), str) for k in ('where', 'why')) for x in ep)):
        errors.append('"extra_parts" must be a list of {"name": "...", "where": "...", "why": "..."}.')
    ec = spec.get('extra_checks')
    if ec is not None and not (isinstance(ec, list) and all(isinstance(c, dict) and c.get('status') in ('pass', 'watch') and isinstance(c.get('text'), str) and c['text'].strip() for c in ec)):
        errors.append('"extra_checks" must be a list of {"status": "pass" or "watch", "text": "..."}.')
    m = spec.get('model')
    if m is not None and isinstance(m, dict) and m.get('parts'):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'finished-preview', 'scripts'))
        from build_preview import check_model  # noqa: E402
        errors += ['model: ' + e for e in check_model(m, {}, False)[0]]
    elif m is not None and not isinstance(m, dict):
        errors.append('"model" must be the preview\'s model object, with "stand", "parts" and "joints".')
    return errors


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    try:
        with open(sys.argv[1], encoding='utf-8') as f:
            spec = json.load(f)
    except OSError as e:
        print('NOT BUILT: could not read %s: %s' % (sys.argv[1], e.strerror or e))
        return 1
    except ValueError as e:
        print('NOT BUILT: %s is not valid JSON: %s' % (sys.argv[1], e))
        return 1
    if not isinstance(spec, dict):
        print('NOT BUILT: the spec must be one JSON object {...}.')
        return 1
    board = spec.get('board', 'pi-zero-2w')
    if board != 'pi-zero-2w':
        print('NOT BUILT: the base-box toy design (a talking or listening toy on a stand) is for the Raspberry Pi only in this version: '
              'it records and plays speech, which needs the Pi. Use "board": "pi-zero-2w" (or leave "board" out) for a talking toy. '
              'For an ESP32 or Arduino build, use the on-board design (build_onboard.py) with a circuit spec that names the board.')
        return 1
    errors = shape_errors(spec)
    if errors:
        print('NOT BUILT: %d problem(s) to fix in the spec:' % len(errors))
        for e in errors:
            print('  - ' + e)
        return 1
    body = spec['body']   # shape_errors() checked it is an object
    cav = body.get('cavity_mm')
    servos = spec.get('servos') or []
    if not (isinstance(servos, list) and all(isinstance(s, dict) for s in servos)):
        errors.append('"servos" must be a list of objects, for example [{"label": "Beak servo", "role": "top"}].')
        servos = []
    for key in ('title', 'goal'):
        if not spec.get(key):
            errors.append('The spec needs "%s".' % key)
    if not body.get('name'):
        errors.append('The spec needs body.name.')
    for t in mains_hits([x.get('name') for x in (spec.get('extra_parts') or []) if isinstance(x, dict)] + [body.get('name')])[:3]:
        errors.append('Mains wiring: "%s": %s' % (t[:80], MAINS_MSG))
    if not (isinstance(cav, list) and len(cav) == 3 and all(isinstance(v, (int, float)) and not isinstance(v, bool) and 20 <= v <= 400 for v in cav)):
        errors.append('body.cavity_mm must be [width, depth, height] in mm, each between 20 and 400.')
    if not (1 <= len(servos) <= 3):
        errors.append('Give 1 to 3 servos.')
    roles = [s.get('role') for s in servos]
    if any(r not in ROLES for r in roles) or len(set(roles)) != len(roles):
        errors.append('Each servo needs a different "role": "top", "left" or "right".')
    if any(not isinstance(s.get('label'), str) or not s.get('label').strip() for s in servos):
        errors.append('Each servo needs a "label", for example "Beak servo".')
    elif len(set(ident(s['label'], i) for i, s in enumerate(servos))) != len(servos):
        errors.append('Give each servo a different "label", such as "Left ear servo" and "Right ear servo", so the steps and the starter code (which names each servo from its label) can tell them apart.')
    behaviour = spec.get('behaviour')
    if behaviour not in ('repeat', 'sound', 'both'):
        errors.append('The spec needs "behaviour": "repeat" (it records the person and plays it back), "sound" (it plays its own sound file, such as a bark) or "both" (it repeats the person, then plays its own sound, such as a meow). Choose from what the person asked for.')
    trigger = spec.get('trigger', 'button')
    if trigger not in ('button', 'motion'):
        errors.append('"trigger" must be "button" (it starts when the button is pressed, the default) or "motion" (it starts when a PIR motion sensor sees someone walk past).')
    sound_file = spec.get('sound_file') or '/home/pi/sound.wav'
    if not isinstance(sound_file, str):
        errors.append('"sound_file" must be the path of a WAV file on the Pi, such as "/home/pi/bark.wav".')
    lk = spec.get('linkages')
    if not lk or not (isinstance(lk, list) and all(isinstance(x, str) and x.strip() for x in lk)):
        errors.append('The spec needs "linkages": a list with one sentence per moving part saying how its servo drives it, plus one for the spine.')
    if errors:
        print('NOT BUILT: %d problem(s) to fix in the spec:' % len(errors))
        for e in errors:
            print('  - ' + e)
        return 1

    rows, speaker_place, suggestions = fit(cav, servos)
    fails = [r for r in rows if r['status'] == 'fail']
    n = len(servos)
    spec['fit'] = rows
    spec['speaker_place'] = speaker_place
    spec['fit_note'] = ('The cavity is drawn as a plain box of the %s size, not the body\'s true shape.' % ('measured' if body.get('measured') else 'estimated')
                        + (' ' + ' '.join(suggestions) if suggestions else ''))

    bname = body['name']
    S = [('tray', 'Set out the electronics', 'cable', 'Screw the Pi Zero and the servo driver onto the electronics tray (the printed one, or a piece of 3 mm plywood or plastic sheet cut to the same size), strap on the power bank, and set the tray in the open box. Keep the power unplugged until the last step of this stage.', 'Pi Zero', 'Servo driver'),
         ('vcc', 'Servo driver logic power', 'orange', 'Pi pin 1 (3.3V) to the servo driver\'s VCC pin.', 'Pin 1 · 3.3V', 'Driver VCC'),
         ('sda', 'Servo driver data', 'blue', 'Pi pin 3 (GPIO2, SDA) to the servo driver\'s SDA pin.', 'Pin 3 · SDA', 'Driver SDA'),
         ('scl', 'Servo driver clock', 'yellow', 'Pi pin 5 (GPIO3, SCL) to the servo driver\'s SCL pin.', 'Pin 5 · SCL', 'Driver SCL'),
         ('gnd', 'Servo driver ground', 'black', 'Pi pin 6 (GND) to the servo driver\'s GND pin.', 'Pin 6 · GND', 'Driver GND'),
         ('ampvin', 'Amplifier power', 'red', 'Pi pin 4 (5V) to amplifier VIN.', 'Pin 4 · 5V', 'Amp VIN'),
         ('ampgnd', 'Amplifier ground', 'black', 'Pi pin 14 (GND) to amplifier GND.', 'Pin 14 · GND', 'Amp GND'),
         ('bclk', 'Audio bit clock', 'purple', 'Pi pin 12 (GPIO18) to amplifier BCLK.', 'Pin 12 · GPIO18', 'Amp BCLK'),
         ('lrc', 'Audio word clock', 'green', 'Pi pin 35 (GPIO19) to amplifier LRC.', 'Pin 35 · GPIO19', 'Amp LRC'),
         ('din', 'Audio data', 'blue', 'Pi pin 40 (GPIO21) to amplifier DIN.', 'Pin 40 · GPIO21', 'Amp DIN'),
         ('button', 'Button', 'purple', 'Pi pin 11 (GPIO17) to one button lead, and the other button lead to Pi pin 9 (GND).', 'Pins 11 and 9', 'Button'),
         ('led', 'LED', 'teal', 'Pi pin 13 (GPIO27) to the LED\'s positive lead, and its negative lead to Pi pin 25 (GND).', 'Pins 13 and 25', 'LED'),
         ('mic', 'Microphone', 'cable', 'Plug the USB microphone into the OTG adapter, then into the Pi\'s USB port. That is the port nearer the middle of the board.', 'Pi USB port', 'USB microphone'),
         ('servopower', 'Servo power', 'red', 'Power bank output 2 to the servo driver\'s screw terminal, using the USB to screw-terminal lead. Red to V+, black to GND.', 'Power bank output 2', 'Driver V+ terminal')]
    if behaviour == 'sound':
        S = [x for x in S if x[0] != 'mic']
    if trigger == 'motion':
        S = [('pir', 'Motion sensor', 'purple', 'Fit the PIR motion sensor in a hole in the front of the box, dome facing out. Pi pin 2 (5V) to its VCC pin, Pi pin 11 (GPIO17) to its OUT pin, and its GND pin to Pi pin 9 (GND). Its output is 3.3V, so it is safe for the Pi.', 'Pins 2, 11 and 9', 'Motion sensor')
             if x[0] == 'button' else x for x in S]
    for i, s in enumerate(servos):
        S.append(('servo:%d' % i, s['label'], 'cable',
                  'Plug a 50 cm extension lead onto the %s and plug the other end onto channel %d of the servo driver. The darkest wire (brown or black) goes to the outer edge (GND), the red one in the middle, and the lightest (orange, white or yellow) to the signal pin. Leave the servo on the table for now.' % (low(s['label']), i),
                  'Driver channel %d' % i, s['label']))
    S.append(('speaker', 'Speaker', 'grey',
              'The speaker\'s two wires go into the amplifier\'s screw terminal. Either way round works.' + (' Fix the speaker inside the box, facing the front wall.' if speaker_place == 'box' else ' Leave the speaker on the table for now.'),
              'Amp terminal', 'Speaker'))
    S.append(('pipower', 'Pi power, last', 'cable', 'Check every wire once more. Then connect power bank output 1 to the Pi\'s PWR port, the one nearer the corner.', 'Power bank output 1', 'Pi PWR port'))
    S.append(('test', 'Test on the table', 'cable',
              ('Copy the starter code to the Pi and run it. %s and check that ' + ('the servo moves' if n == 1 else 'each servo moves') + ' and the sound plays. Fix anything that does not work now, while every part is easy to reach. Then unplug the power.')
              % ('Wait a minute for the motion sensor to settle, then wave a hand in front of it' if trigger == 'motion' else 'Press the button'),
              'Motion sensor' if trigger == 'motion' else 'Button', 'Servos'))
    stage1 = len(S)
    where = {'top': 'near the top, with its arm toward the front', 'left': 'on the left side, with its arm pointing out', 'right': 'on the right side, with its arm pointing out'}
    S.append(('spine', 'Fit the spine rod', 'cable', 'The spine is an M6 threaded rod. Drill a 6.5 mm hole in the middle of the box lid. Spin a nut onto the rod about 20 mm from one end, add a large washer '
              '(or a printed rod flange), push that end down through the lid, then add a second large washer and a second nut underneath. Tighten the two nuts against the lid with two spanners '
              'so the rod stands firm and upright. Nothing is glued.', 'Box lid', 'Spine rod'))
    for i, s in enumerate(servos):
        S.append(('mount:%d' % i, 'Mount the ' + low(s['label']), 'cable',
                  ('Screw the %s into a rod bracket (the Mechanics tab shows how, screw by screw). Clamp the bracket on the spine rod between two M6 nuts and washers, at the height and angle '
                   'where the servo\'s shaft sits right at the hinge of the part it moves, as shown in the 3D view, and tighten the nuts against each other. Keep its lead plugged in and run it down beside the rod.' % low(s['label']))
                  if spec.get('model') else
                  'Screw the %s into a rod bracket (the Mechanics tab shows how, screw by screw) and clamp the bracket on the spine rod between two M6 nuts and washers, %s. '
                  'Keep its lead plugged in and run it down beside the rod.' % (low(s['label']), where[s['role']]),
                  'From the table', 'On the spine'))
    if speaker_place == 'body':
        S.append(('speakerfit', 'Fit the speaker', 'grey', 'Fix the speaker\'s rim to the speaker ring with a ring of strong double-sided mounting tape (nothing on the cone), then fasten the ring inside the chest of the body, '
                  'facing out, through its four small holes: with small screws into a hard body, or stitched to a soft one. Run its wires down beside the rod.', 'From the table', 'In the chest'))
    S.append(('body', 'Put the body on', 'cable', 'Slide the %s over the spine and servos, easing the fabric past each servo so nothing snags.' % bname, 'Spine', 'Body'))
    moving = [x for x in spec['linkages'] if not x.lower().startswith('spine')]
    S.append(('links', 'Connect the moving parts', 'cable', ' '.join(moving) if moving else 'Connect each servo arm to the part it moves.', 'Servos', 'Moving parts'))
    S.append(('close', 'Close the box and try it', 'cable', 'Put the lid on the box, plug in the power bank, %s and watch it work. If a part strains or does not move far enough, adjust its angles in the code.' % ('wait a minute, then walk past it' if trigger == 'motion' else 'press the button'), 'Lid', 'Finished toy'))
    spec['steps'] = [{'key': k, 'title': t, 'color': c, 'text': x, 'la': a, 'lb': b, 'stage': 1 if i < stage1 else 2} for i, (k, t, c, x, a, b) in enumerate(S)]
    spec['finish'] = 'The build is finished: tested on the table, fitted into the body and closed.'
    model = spec.get('model')
    if model is not None and not (isinstance(model, dict) and isinstance(model.get('parts'), list) and model['parts']
                                  and all(isinstance(q, dict) for q in model['parts']) and any(q.get('id') == 'body' for q in model['parts'])):
        print('Note: "model" has no usable pieces (it needs a list of pieces, one with id "body"), so no body outline is drawn. Use the same model as the preview spec.')
        spec.pop('model', None)
    if behaviour in ('sound', 'both') and not spec.get('sound_file'):
        print('Note: no "sound_file" given, so the code plays %s. Set "sound_file" to the WAV file the person will copy to the Pi.' % sound_file)

    in_body = 'Body' if speaker_place == 'body' else 'Box'
    L = spec.get('listings') if isinstance(spec.get('listings'), dict) else {}

    def part(key, name, where, why, buy, check):
        d = {'name': name, 'where': where, 'why': why, 'buy': buy, 'check': check}
        extra = L.get(key)
        if isinstance(extra, dict):
            d.update({k: extra[k] for k in ('buy', 'check', 'options', 'note', 'name') if k in extra})
        return d

    spec['parts'] = ([dict({'name': body['name'], 'where': 'Body', 'why': body.get('why', 'The outer body.')}, **{k: body[k] for k in ('buy', 'check', 'options', 'note') if k in body}),
                      part('servo', '%d x SG90 micro servo' % n, 'Body', ', '.join(s['label'] for s in servos) + '.', 'SG90 micro servo 9g',
                           'SG90 or MG90S size (about 23 x 12 x 29 mm), 4.8 to 6V, with its arms and screws in the bag.'),
                      part('servo_lead', '%d x servo extension lead, 50 cm' % n, 'Post', 'Reach from the body down to the box.', 'servo extension cable 50cm 3 pin JR',
                           '3-pin, one plug end and one socket end, 50 cm or longer.'),
                      part('speaker', 'Speaker, 28 mm, 4 ohm 3W', in_body, 'The voice.', 'mini speaker 28mm 4 ohm 3W',
                           '4 ohm, 3W, about 28 mm across. Wires already attached saves soldering.'),
                      part('pi', 'Raspberry Pi Zero 2 WH', 'Box', 'The brain, with pins already attached.', 'Raspberry Pi Zero 2 WH',
                           'The WH version (pins already soldered on), not the plain Zero 2 W. It needs a microSD card of 16 GB or more: add one if you have none.'),
                      part('driver', 'PCA9685 16-channel servo driver', 'Box', 'Steady servo signals and its own servo power input.', 'PCA9685 16 channel servo driver board',
                           'Pins already soldered, with the green screw terminal for servo power.'),
                      part('amp', 'MAX98357A I2S amplifier', 'Box', 'Drives the speaker.', 'MAX98357A I2S amplifier breakout',
                           'MAX98357A (I2S), 3W. Its pins and speaker terminal come loose on most boards and need soldering, unless the listing says they are fitted.'),
                      *([part('mic', 'USB mini microphone', 'Box', 'Hears the person. Plugs in, no wiring.', 'USB mini microphone Raspberry Pi',
                              'A plug-in USB microphone that works with Raspberry Pi without drivers.'),
                         part('otg', 'Micro-USB OTG adapter', 'Box', 'Joins the microphone to the Pi Zero.', 'micro USB OTG adapter',
                              'Micro-USB plug to full-size USB socket.')] if behaviour != 'sound' else []),
                      (part('pir', 'PIR motion sensor (HC-SR501)', 'Box front', 'Starts it when someone walks past.', 'HC-SR501 PIR motion sensor',
                            'HC-SR501 with three pins. Its output is 3.3V, safe for the Pi.') if trigger == 'motion' else
                       part('button', 'Panel push button (momentary)', 'Box front', 'Press to start.', 'momentary push button panel mount 12mm',
                            'Momentary (springs back), not latching. Pre-wired saves soldering.')),
                      part('led', 'Pre-wired LED with resistor, 5 mm', 'Box front', 'The light shows it is working.', 'pre-wired LED 5mm with resistor 5V',
                           'Has its resistor already in the lead (sold for 3 to 5V), so it connects straight to the Pi.'),
                      part('powerbank', 'Power bank, 5V 3A, two outputs', 'Box', 'One output for the Pi, one for the servos.', 'power bank 10000mAh 2 USB outputs 3A',
                           'Two USB outputs, 3A total or more, and it must stay on with a small load (some switch off).'),
                      part('screw_lead', 'USB to screw-terminal lead', 'Box', 'Brings the second power bank output to the servo driver.', 'USB A male to screw terminal adapter cable',
                           'USB-A plug to two screw terminals marked + and -.'),
                      part('jumpers', 'Jumper wires, socket to socket, 20 cm', 'Box', 'Every connection is one plug-in wire.', 'jumper wires female to female 20cm',
                           'Socket to socket (female to female). A pack of 40 is plenty.'),
                      part('box', 'Box about 180 x 120 x 55 mm inside, with a lid', 'Stand', 'Holds the body and hides the electronics.', 'project box 180 x 120 x 55 mm',
                           'At least 180 x 120 x 55 mm inside. A wooden craft box or a plastic project box both work.'),
                      part('rod', 'M6 threaded rod, for the spine', 'Stand', 'Holds the body above the box. Every servo bracket clamps onto it with nuts.', 'M6 threaded rod 300mm',
                           'M6 steel threaded rod, long enough for the post height in the Fit check tab plus 30 mm. It must be threaded: the nuts grip it.'),
                      part('rod_nuts', '%d x M6 nuts and %d x M6 washers (2 of them large)' % (2 * n + 2, 2 * n + 2), 'Spine', 'Two nuts clamp the rod to the box lid and two clamp each servo bracket.', 'M6 nuts and washers assortment',
                           'M6 hex nuts and flat washers. Two large (penny) washers, about 20 mm across, go either side of the box lid.'),
                      {'name': 'Printed parts: %d rod bracket%s and servo arm%s, %selectronics tray' % (n, '' if n == 1 else 's', '' if n == 1 else 's', 'speaker ring, ' if speaker_place == 'body' else ''), 'where': 'Box and body',
                       'why': 'Hold every servo on the spine and carry its movement to the part it moves.', 'buy': False,
                       'note': 'Not bought. Print them from the files that come with the Mechanics and 3D parts tabs, or send those files to a 3D printing service, a library or a makerspace. '
                               'No paper, card or glue: these parts carry the load.'}]
                     + list(spec.get('extra_parts') or []))
    for x in spec['parts']:
        if isinstance(x, dict) and 'options' in x:
            for msg in check_options(x.get('name'), x['options']):
                print('LISTING PROBLEM: ' + msg)
    nolist = [x.get('name') for x in spec['parts'] if isinstance(x, dict) and not x.get('options') and x.get('buy') is not False]
    if nolist:
        print('NO EXACT LISTING for %d part(s): %s. Open real product pages, check each one matches the part (model, voltage, pins, what is included, in stock) and add them: the body in "body" -> "options", the rest in "listings" (keys: servo, servo_lead, speaker, pi, driver, amp, mic, otg, pir, button, led, powerbank, screw_lead, jumpers, box, rod), each as {"options": [...]}.' % (len(nolist), '; '.join(str(x) for x in nolist)))
    amps = n * 0.65
    spec['checks'] = ([{'status': 'pass', 'text': t} for t in (
        'No GPIO pin is used twice.',
        'Nothing sends 5V into a GPIO pin. The servo driver\'s logic runs on 3.3V%s.' % (', and the motion sensor\'s output is 3.3V' if trigger == 'motion' else ''),
        'Servo power comes straight from the power bank\'s second output, not through the Pi, so servo movement should not restart the Pi or buzz the speaker.',
        'All grounds are joined: the servo driver\'s ground connects to the Pi, and both power bank outputs share a ground.',
        'The LED is the pre-wired kind with its resistor built in.',
        'No breadboard and no shared pins, so every connection is one plug-in wire.')]
        + [c for c in (spec.get('extra_checks') or []) if c.get('status') == 'pass']
        + [{'status': 'watch', 'text': '%s can draw about %.1fA when stalled. Check each output of the power bank is rated for it, and stop a servo that hums against a jammed part.'
            % ('The servo' if n == 1 else 'The %d servos together' % n, amps)},
           {'status': 'watch', 'text': 'Fabric and stuffing near a warm servo or speaker: leave a little air around them and do not run it unattended.'}]
        + ([{'status': 'watch', 'text': 'The motion sensor needs about a minute to settle after power-on and may start the toy once by itself. Its two knobs set how far it sees and how long its output stays on: start with both turned low.'}] if trigger == 'motion' else [])
        + ([{'status': 'watch', 'text': 'The fit check found a part that does not fit. Do not buy mounts until that is resolved.'}] if fails else [])
        + [c for c in (spec.get('extra_checks') or []) if c.get('status') == 'watch'])
    spec.setdefault('config', ['dtparam=i2c_arm=on', 'dtoverlay=max98357a'])
    spec.setdefault('install', ['pip install adafruit-circuitpython-servokit'])
    spec.setdefault('code_file', 'main.py')
    spec['trigger'] = trigger
    start = 'When someone walks past' if trigger == 'motion' else 'Press the button'
    sv = 'the servo moves' if n == 1 else 'the servos move'
    spec.setdefault('code_intro', start + (': it listens for 4 seconds, then plays the recording back while %s.' % sv if behaviour == 'repeat'
                    else ': it listens for 4 seconds, plays the recording back and then its own %s sound while %s.' % (os.path.basename(sound_file), sv) if behaviour == 'both'
                    else ': it plays its %s sound while %s.' % (os.path.basename(sound_file), sv)))
    spec.setdefault('code', make_code(servos, behaviour, sound_file, trigger))
    spec.setdefault('code_note', 'The angles are starting values. Begin with small movements and adjust them so nothing strains. '
                                 'Sound card numbers can differ: check with aplay -l%s.' % (' and arecord -l' if behaviour != 'sound' else ''))

    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, '..', 'assets', 'install-template.html'), encoding='utf-8') as f:
        page = f.read()
    data = json.dumps(spec, ensure_ascii=False, indent=1).replace('<', '\\u003c')  # no '<' at all, so no text can close or confuse the script element
    page = page.replace('__SPEC__', data).replace('<title>Install guide</title>', '<title>%s</title>' % (
        spec['title'].replace('&', '&amp;').replace('<', '&lt;')))
    with open(sys.argv[2], 'w', encoding='utf-8') as f:
        f.write(page)
    print('BUILT %s' % sys.argv[2])
    print('Cavity %s: %d x %d x %d mm.' % ('measured' if body.get('measured') else 'ESTIMATED', cav[0], cav[1], cav[2]))
    for r in rows:
        print('  fit: %-42s %s %s' % (r['part'], r['result'], r['note']))
    if fails:
        print('FIT PROBLEM: tell the person before they buy anything. ' + ' '.join(suggestions))
    print('Speaker goes in the %s. Steps: %d in stage 1 (table test), %d in stage 2 (into the body). Body outline: %s.' % (
        speaker_place, stage1, len(S) - stage1, 'yes' if spec.get('model') else 'no, add "model" from the preview spec to draw one'))
    return 0


if __name__ == '__main__':
    sys.exit(run_safely(main))
