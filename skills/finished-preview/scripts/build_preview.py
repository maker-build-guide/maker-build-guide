#!/usr/bin/env python3
"""Check a finished-preview spec, including its 3D body model, and build the preview page.

Usage:  python3 build_preview.py spec.json out.html

The body is a list of simple pieces. Nobody sees the model before the page is built, so this
script checks what can be checked by arithmetic: pieces that float apart, a body that hovers or
sinks, left and right sides that do not match, and odd proportions.
"""
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'bench-wiring-guide', 'scripts'))
from build_guide import run_safely  # noqa: E402

SHAPES = ('ellipsoid', 'box', 'cylinder', 'cone')
FINISHES = ('plush', 'smooth', 'shiny', 'metal', 'rubber', 'wood')
DRIVES = ('voice', 'lift', 'listen', 'idle', 'spin')
MOVES = ('forward', 'backward', 'left', 'right', 'stop')
JTYPES = ('hinge', 'spin', 'slide')
ACTIONS = ('move', 'slide', 'spin', 'walk', 'drive', 'sound', 'say', 'light')
CALL_NAMES = ('bark', 'meow', 'squawk', 'chirp', 'growl', 'roar', 'quack', 'beep', 'tune', 'none')
LEGS = ('fl', 'fr', 'bl', 'br', 'ml', 'mr')


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float('inf')


def shape_errors(spec):
    """Types of every field the checks below read, so a mistyped spec gets a clear message, not a traceback."""
    errors = []
    for key in ('title', 'creature', 'says', 'body_note', 'kind', 'bench_url', 'install_url'):
        if key in spec and not isinstance(spec[key], str):
            errors.append('"%s" must be text.' % key)
    if len(str(spec.get('title') or '')) > 150:
        errors.append('"title" must be 150 characters or fewer.')
    acts = spec.get('actions')
    if isinstance(acts, list):
        for i, a in enumerate(acts, 1):
            if not isinstance(a, dict):
                errors.append('Action %d must be an object such as {"do": "drive", "move": "forward", "at": 0, "dur": 1.2}.' % i)
                continue
            for key in ('at', 'dur', 'to', 'speed', 'steer'):
                if key in a and not _num(a[key]):
                    errors.append('Action %d: "%s" must be a number.' % (i, key))
            for key in ('joint', 'caption', 'text', 'move', 'call', 'do'):
                if key in a and a[key] is not None and not isinstance(a[key], str):
                    errors.append('Action %d: "%s" must be text.' % (i, key))
    model = spec.get('model')
    if isinstance(model, dict):
        for key in ('parts', 'joints'):
            v = model.get(key)
            if v is not None and not (isinstance(v, list) and all(isinstance(x, dict) for x in v)):
                errors.append('model.%s must be a list of objects.' % key)
            elif v:
                for i, x in enumerate(v, 1):
                    for f in ('id', 'part', 'parent', 'axis', 'drive', 'type', 'role', 'leg', 'shape', 'finish', 'color'):
                        if f in x and x[f] is not None and not isinstance(x[f], str):
                            errors.append('model.%s entry %d: "%s" must be text.' % (key, i, f))
                    if 'degrees' in x and not _num(x['degrees']):
                        errors.append('model.%s entry %d: "degrees" must be a number.' % (key, i))
    elif model is not None:
        errors.append('"model" must be an object with "stand", "parts" and "joints".')
    for key in ('moves', 'sound', 'drive'):
        if key in spec and not isinstance(spec[key], dict):
            errors.append('"%s" must be an object.' % key)
    snd = spec.get('sound')
    if isinstance(snd, dict) and 'times' in snd and (isinstance(snd['times'], bool) or not isinstance(snd['times'], int)):
        errors.append('sound.times must be a whole number from 1 to 4.')
    dr = spec.get('drive')
    if isinstance(dr, dict) and 'speed_mm_s' in dr and not _num(dr['speed_mm_s']):
        errors.append('drive.speed_mm_s must be a number between 50 and 1500.')
    story = spec.get('story')
    if story is not None and not (isinstance(story, list) and all(isinstance(x, str) for x in story)):
        errors.append('"story" must be a list of short sentences.')
    return errors


def check_actions(spec, model, errors):
    """Validate the universal action list against the model's joints."""
    joints = model.get('joints') or [] if isinstance(model, dict) else []
    if not (isinstance(joints, list) and all(isinstance(j, dict) for j in joints)):
        joints = []
    by = {}
    for j in joints:
        by[j.get('id') or j.get('part')] = j
    acts = spec.get('actions')
    if not (isinstance(acts, list) and 1 <= len(acts) <= 60 and all(isinstance(a, dict) for a in acts)):
        errors.append('"actions" must be a list of 1 to 60 actions, each like {"do": "move", "joint": "lid", "to": -70, "at": 0, "dur": 1}.')
        return
    story = spec.get('story')
    if not (isinstance(story, list) and 1 <= len(story) <= 4 and all(isinstance(x, str) and 0 < len(x) <= 160 for x in story)):
        errors.append('"story" must be 1 to 4 short sentences saying what the build does, in order (shown beside the preview).')
    end = 0
    for i, a in enumerate(acts, 1):
        w = 'Action %d' % i
        if not isinstance(a, dict):
            errors.append('%s must be an object such as {"at": 0.5, "do": "move", "joint": "lid", "to": -70}.' % w)
            continue
        kind = a.get('do')
        if kind not in ACTIONS:
            errors.append('%s: "do" must be one of %s.' % (w, ', '.join(ACTIONS)))
            continue
        at, du = a.get('at', 0), a.get('dur', 0.6)
        if not isinstance(at, (int, float)) or not 0 <= at <= 60:
            errors.append('%s: "at" must be seconds from 0 to 60.' % w)
        if not isinstance(du, (int, float)) or not 0.05 <= du <= 20:
            errors.append('%s: "dur" must be seconds from 0.05 to 20.' % w)
        elif isinstance(at, (int, float)):
            end = max(end, at + du)
        if a.get('caption') is not None and not (isinstance(a['caption'], str) and len(a['caption']) <= 120):
            errors.append('%s: "caption" must be text of 120 characters or fewer.' % w)
        if kind in ('move', 'slide', 'spin'):
            j = by.get(a.get('joint'))
            want = {'move': 'hinge', 'slide': 'slide', 'spin': 'spin'}[kind]
            if not j:
                errors.append('%s: joint %r is not in model.joints (give the joint an "id", or use its part name).' % (w, a.get('joint')))
            elif (j.get('type') or ('spin' if j.get('drive') == 'spin' else 'hinge')) != want:
                errors.append('%s: "%s" needs a %s joint, but %r is a %s joint.' % (w, kind, want, a.get('joint'), j.get('type') or 'hinge'))
            if kind == 'move' and not (isinstance(a.get('to'), (int, float)) and abs(a['to']) <= 180):
                errors.append('%s: "to" must be an angle from -180 to 180 degrees.' % w)
            if kind == 'slide' and not (isinstance(a.get('to'), (int, float)) and abs(a['to']) <= 300):
                errors.append('%s: "to" must be a distance from -300 to 300 mm.' % w)
            if kind == 'spin' and not (isinstance(a.get('speed', 1), (int, float)) and 0 < abs(a.get('speed', 1)) <= 10):
                errors.append('%s: "speed" must be turns per second, up to 10.' % w)
        elif kind == 'walk':
            bad = sorted(set(str(j.get('leg')) for j in joints if 'leg' in j and j.get('leg') not in LEGS))
            if bad and not any('leg names' in e for e in errors):
                errors.append('%s: leg names %s are not known. Use fl, fr, bl, br (and ml, mr for six legs).' % (w, ', '.join(bad)))
            badr = sorted(set(str(j.get('id') or j.get('part')) for j in joints if j.get('leg') in LEGS and j.get('role') not in ('hip', 'knee')))
            if badr and not any('leg joints' in e for e in errors):
                errors.append('%s: leg joints %s need "role": "hip" or "knee".' % (w, ', '.join(badr)))
            legs = [j for j in joints if j.get('leg') in LEGS and j.get('role') in ('hip', 'knee')]
            if len([j for j in legs if j.get('role') == 'hip']) < 2:
                errors.append('%s: walking needs hip joints with "leg" (fl, fr, bl, br, ml, mr) and "role": "hip" (knees optional).' % w)
            if not (isinstance(a.get('speed', 60), (int, float)) and 5 <= a.get('speed', 60) <= 600):
                errors.append('%s: walking "speed" must be 5 to 600 mm per second.' % w)
        elif kind == 'drive':
            if a.get('move') not in MOVES:
                errors.append('%s: "move" must be one of %s.' % (w, ', '.join(MOVES)))
            if abs(a.get('steer', 0)) > 45:
                errors.append('%s: "steer" must be within 45 degrees.' % w)
            if a.get('steer') and not any(j.get('role') == 'steer' for j in joints):
                errors.append('%s: steering needs hinge joints with "role": "steer" on the front wheel pivots.' % w)
            if not any(j.get('role') == 'wheel' or j.get('drive') == 'spin' for j in joints):
                errors.append('%s: driving needs wheel joints ("type": "spin", "role": "wheel", on pieces ending _l and _r).' % w)
        elif kind == 'sound':
            if a.get('call') not in CALL_NAMES[:-1]:
                errors.append('%s: "call" must be one of %s.' % (w, ', '.join(CALL_NAMES[:-1])))
        elif kind == 'light':
            ids = [q.get('id') for q in (model.get('parts') or [])] if isinstance(model, dict) else []
            if a.get('part') not in ids:
                errors.append('%s: "light" needs "part", the id of a model piece that lights up (a screen, lamp or LED), not %r.' % (w, a.get('part')))
            if a.get('color') is not None and not (isinstance(a['color'], str) and HEX.fullmatch(a['color'])):
                errors.append('%s: "color" must be a colour like "#bfe3ff".' % w)
            ln = a.get('lines')
            if ln is not None and not (isinstance(ln, list) and 1 <= len(ln) <= 6 and all(isinstance(x, str) and 0 < len(x) <= 24 for x in ln)):
                errors.append('%s: "lines" must be 1 to 6 short texts (24 characters or fewer each): what the screen shows, such as ["21 C", "Sunny"].' % w)
        elif kind == 'say':
            if not (isinstance(a.get('text'), str) and 0 < len(a['text']) <= 120):
                errors.append('%s: "text" must be the words it says, 120 characters or fewer.' % w)
    if end > 45:
        errors.append('The actions run for %d seconds. Keep the preview under 45 seconds.' % round(end))


HEX = re.compile(r'#?[0-9a-fA-F]{6}')


def leg_phases(joints):
    """Same gait phases as the page: trot for four legs, tripod for six."""
    if any(j.get('leg') in ('ml', 'mr') for j in joints):
        return {'fl': 0.0, 'mr': 0.0, 'bl': 0.0, 'fr': math.pi, 'ml': math.pi, 'br': math.pi}
    return {'fl': 0.0, 'br': 0.0, 'fr': math.pi, 'bl': math.pi}


def check_gait(model, actions, errors, notes):
    """Simulate the page's walking gait and check every leg: it is named for its side, its foot rests on the
    ground, its knee lifts the foot, and the lifted foot swings to the front (+z) like a real step."""
    parts = model.get('parts') or []
    joints = model.get('joints') or []
    legj = [j for j in joints if j.get('leg') in LEGS and j.get('role') in ('hip', 'knee')]
    walks = [a for a in actions if a.get('do') == 'walk']
    if not legj or not walks:
        return
    by_id = {p['id']: p for p in parts}
    kids = {}
    for p in parts:
        if p.get('parent'):
            kids.setdefault(p['parent'], []).append(p['id'])

    def desc(i):
        out = [i]
        for k in kids.get(i, []):
            out += desc(k)
        return out
    legs = {}
    for j in legj:
        legs.setdefault(j['leg'], []).append(j)
    ph_of = leg_phases(joints)
    missing = [l for l in legs if l not in ph_of]
    if missing:
        errors.append('Legs %s have no gait phase. Four legs are fl, fr, bl, br; six legs add ml and mr.' % ', '.join(missing))
        return
    feet = {l: sorted(set(sum((desc(j['part']) for j in js if j['part'] in by_id), []))) for l, js in legs.items()}

    def pose(cur):
        world, low = {}, {}
        for p in parts:
            par = p.get('parent')
            pm, pp = world[par] if par in world else ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0, 0, 0])
            r = list(p.get('rot', [0, 0, 0]))
            for j in joints:
                if j.get('part') == p['id'] and (j.get('type') or 'hinge') == 'hinge' and not j.get('drive'):
                    r['xyz'.index(j['axis'])] += cur.get(j.get('id') or j['part'], 0)
            pivot = [a + b for a, b in zip(pp, apply(pm, p['pos']))]
            m = mul(pm, rot_matrix(r))
            world[p['id']] = (m, pivot)
            of, sz = p.get('offset', [0, 0, 0]), p['size']
            best = None
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz_ in (-1, 1):
                        w = apply(m, [of[0] + sx * sz[0] / 2.0, of[1] + sy * sz[1] / 2.0, of[2] + sz_ * sz[2] / 2.0])
                        pt = [pivot[0] + w[0], pivot[1] + w[1], pivot[2] + w[2]]
                        if best is None or pt[1] < best[1]:
                            best = pt
            low[p['id']] = best
        return low

    def foot(low, l):
        return min((low[i] for i in feet[l]), key=lambda v: v[1])

    def angles(ph0, stride, lift):
        cur = {}
        for j in legj:
            ph, k, sg = ph0 + ph_of[j['leg']], j.get('id') or j['part'], j.get('sign', 1)
            if j['role'] == 'hip':
                cur[k] = cur.get(k, 0) - sg * stride * math.sin(ph)
            else:
                cur[k] = cur.get(k, 0) + sg * lift * max(0.0, math.cos(ph))
        return cur

    rest = pose({})
    for l in sorted(legs):
        f = foot(rest, l)
        if f[1] > 3:
            errors.append('Leg %s: its foot is %d mm above the ground at rest. Make every leg reach height 0.' % (l, round(f[1])))
        side = l[1]
        if (side == 'l' and f[0] < 0) or (side == 'r' and f[0] > 0):
            errors.append('Leg %s is on the build\'s %s side. The build faces +z, so its left legs (fl, ml, bl) have positive x.'
                          % (l, 'right' if side == 'l' else 'left'))
    zs = {l: foot(rest, l)[2] for l in legs}
    if 'fl' in zs and 'bl' in zs and zs['fl'] <= zs['bl']:
        errors.append('Leg fl is not in front of leg bl. The front of the build is +z.')
    seen = set()
    for a in walks:
        stride, lift = a.get('stride', 22), a.get('lift', 28)
        if not (isinstance(stride, (int, float)) and 0 < stride <= 45 and isinstance(lift, (int, float)) and 0 <= lift <= 70):
            errors.append('A walk action\'s "stride" must be 1 to 45 degrees and "lift" 0 to 70 degrees.')
            continue
        if (stride, lift) in seen:
            continue
        seen.add((stride, lift))
        low_lift, no_knee = [], []
        for l, js in sorted(legs.items()):
            knee = [j for j in js if j['role'] == 'knee']
            hip = [j for j in js if j['role'] == 'hip']
            if knee:
                # knee alone at full lift, hip still: the foot must rise
                cur = {}
                for j in knee:
                    cur[j.get('id') or j['part']] = j.get('sign', 1) * lift
                rise = foot(pose(cur), l)[1] - foot(rest, l)[1]
                if rise < -0.5:
                    errors.append('Leg %s: the knee joint "%s" pushes the foot into the ground when it lifts. Add "sign": -1 to it (or remove the one it has).'
                                  % (l, knee[0].get('id') or knee[0]['part']))
                    continue
            if hip:
                # the lifted half of the cycle (cos(phase) > 0): the foot must travel toward the front
                ph0 = -ph_of[l]
                z0 = foot(pose(angles(ph0 - math.pi / 2 + 0.05, stride, lift)), l)[2]
                z1 = foot(pose(angles(ph0 + math.pi / 2 - 0.05, stride, lift)), l)[2]
                if z1 < z0 - 0.5:
                    errors.append('Leg %s: the lifted foot swings backward, so the preview would walk like a moonwalk. Add "sign": -1 to the hip joint "%s" (or remove the one it has).'
                                  % (l, hip[0].get('id') or hip[0]['part']))
                    continue
            if knee:
                # how far the lifted foot clears the feet still on the ground
                clear = []
                for i in range(24):
                    t = i / 24.0 * 2 * math.pi
                    low = pose(angles(t, stride, lift))
                    up = [lg for lg in legs if math.cos(t + ph_of[lg]) > 0.7]
                    down = [lg for lg in legs if math.cos(t + ph_of[lg]) < 0]
                    if l in up and down:
                        clear.append(foot(low, l)[1] - max(foot(low, d)[1] for d in down))
                if clear and max(clear) < 4:
                    low_lift.append((l, max(0, round(max(clear)))))
            else:
                no_knee.append(l)
        if not a.get('turn'):
            # the feet on the ground carry the body: their backward sweep per stance should match the walking speed
            sps = a.get('steps_per_s', 1.5) if isinstance(a.get('steps_per_s', 1.5), (int, float)) and a.get('steps_per_s', 1.5) > 0 else 1.5
            sweeps = []
            for l in legs:
                ph0 = -ph_of[l]
                z0 = foot(pose(angles(ph0 + math.pi / 2, stride, lift)), l)[2]
                z1 = foot(pose(angles(ph0 + 3 * math.pi / 2, stride, lift)), l)[2]
                sweeps.append(z0 - z1)
            v = sum(sweeps) / len(sweeps) * 2 * sps
            sp = a.get('speed', 60)
            if v > 5 and isinstance(sp, (int, float)) and abs(sp - v) > 0.35 * v:
                notes.append('A walk at speed %s with stride %s and %s steps per second: the feet on the ground sweep back at about %d mm/s, so they will look like they %s. Use "speed": %d.'
                             % (sp, stride, sps, round(v), 'slide backward' if sp < v else 'skate forward', round(v)))
        if low_lift:
            notes.append('With lift %s, legs %s lift their feet only about %d mm above the feet on the ground, so the walk will look like a shuffle. Give the walk action a bigger "lift" (and the starter code the same), or a longer lower leg.'
                         % (lift, ', '.join(l for l, _ in low_lift), max(c for _, c in low_lift)))
        if no_knee:
            notes.append('Legs %s have no knee joint, so their feet slide along the ground while they step.' % ', '.join(no_knee))


def check_poses(model, actions, errors):
    """Play the move and slide actions the way the page does and check that no piece goes into the ground or table
    (a joint turned the wrong way, such as a mirror-image leg raised with the other side's angle)."""
    if model.get('stand') not in ('ground', 'table'):
        return
    parts = model.get('parts') or []
    joints = model.get('joints') or []
    acts = [a for a in actions if a.get('do') in ('move', 'slide') and isinstance(a.get('to'), (int, float))]
    if not acts:
        return
    end = max((a.get('at') or 0) + max(0.05, a.get('dur') or 0.6) for a in acts)
    worst = None
    t = 0.0
    while t <= end + 0.05:
        cur = {}
        for a in actions:
            if a not in acts or t < (a.get('at') or 0):
                continue
            du = max(0.05, a.get('dur') or 0.6)
            f = min(1.0, (t - (a.get('at') or 0)) / du)
            e = 2 * f * f if f < 0.5 else 1 - (-2 * f + 2) ** 2 / 2
            pv = cur.get(a['joint'], 0)
            cur[a['joint']] = pv + (a['to'] - pv) * e
        world = {}
        for p in parts:
            par = p.get('parent')
            pm, pp = world[par] if par in world else ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0, 0, 0])
            r, pos = list(p.get('rot', [0, 0, 0])), list(p['pos'])
            for j in joints:
                if j.get('part') != p['id'] or j.get('axis') not in ('x', 'y', 'z'):
                    continue
                k = 'xyz'.index(j['axis'])
                if j.get('type') == 'slide':
                    pos[k] += cur.get(j.get('id') or j['part'], 0)
                elif (j.get('type') or 'hinge') == 'hinge' and not j.get('drive'):
                    r[k] += cur.get(j.get('id') or j['part'], 0)
            pivot = [a + b for a, b in zip(pp, apply(pm, pos))]
            m = mul(pm, rot_matrix(r))
            world[p['id']] = (m, pivot)
            of, sz = p.get('offset', [0, 0, 0]), p['size']
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz_ in (-1, 1):
                        y = pivot[1] + apply(m, [of[0] + sx * sz[0] / 2.0, of[1] + sy * sz[1] / 2.0, of[2] + sz_ * sz[2] / 2.0])[1]
                        if y < -4 and (worst is None or (worst[2] == t and y < worst[0])):
                            worst = (y, p['id'], t)
        if worst:
            break
        t += 0.05
    if worst:
        par = {p['id']: p.get('parent') for p in parts}
        jpart = {(j.get('id') or j.get('part')): j.get('part') for j in joints}
        chain, q = set(), worst[1]
        while q:
            chain.add(q)
            q = par.get(q)
        t = worst[2]
        moving = [a for a in acts if (a.get('at') or 0) <= t and jpart.get(a['joint']) in chain]
        live = [a for a in moving if t <= (a.get('at') or 0) + max(0.05, a.get('dur') or 0.6) + 0.05] or moving[-1:]
        errors.append('At %.1f s the piece "%s" goes into the %s. Joints moving it then: %s. Check those "to" values (a mirror-image joint with "sign": -1 needs the opposite angle in a move action).'
                      % (t, worst[1], model.get('stand'), ', '.join('"%s" to %s' % (a['joint'], a['to']) for a in live) or 'none'))


def rot_matrix(deg):
    x, y, z = (math.radians(v) for v in deg)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    # same order as the page: rotate about X, then Y, then Z axes of the parent (Euler XYZ)
    return [[cy * cz, -cy * sz, sy],
            [cx * sz + sx * sy * cz, cx * cz - sx * sy * sz, -sx * cy],
            [sx * sz - cx * sy * cz, sx * cz + cx * sy * sz, cx * cy]]


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def apply(m, v):
    return [sum(m[i][k] * v[k] for k in range(3)) for i in range(3)]


def vec3(v, name, errors, lo, hi, where):
    if not (isinstance(v, list) and len(v) == 3 and all(_num(n) for n in v)):
        errors.append('%s: "%s" must be three numbers.' % (where, name))
        return False
    if any(n < lo or n > hi for n in v):
        errors.append('%s: "%s" values must be between %s and %s.' % (where, name, lo, hi))
        return False
    return True


def check_model(model, moves, actions=False):
    errors, notes = [], []
    if not isinstance(model, dict):
        return ['The spec needs "model": copy one from the skeletons folder and adapt it.'], notes, {}
    shape = shape_errors({'model': model})
    if shape:
        return shape, notes, {}
    if model.get('stand') not in ('perch', 'box', 'ground', 'table', 'wall'):
        errors.append('model.stand must be "perch" (a bird on a bar), "box" (on the base box), "ground" (on the floor: vehicles, walkers), "table" (a gadget standing on a table) or "wall" (a box or gadget fixed to a wall or window frame).')
    parts = model.get('parts') or []
    if not (isinstance(parts, list) and all(isinstance(p, dict) for p in parts)):
        return ['model.parts must be a list of pieces, each like {"id": "head", "parent": "body", "shape": "ellipsoid", ...}.'], notes, {}
    if not (3 <= len(parts) <= 60):
        errors.append('model.parts needs between 3 and 60 pieces.')
    world, seen = {}, {}
    for i, p in enumerate(parts):
        pid = p.get('id')
        where = 'Piece "%s"' % pid
        if not pid or not re.fullmatch(r'[a-z][a-z0-9_]*', str(pid)) or pid in seen:
            errors.append('Piece %d needs a unique lowercase "id".' % (i + 1))
            continue
        parent = p.get('parent')
        if parent is not None and parent not in seen:
            errors.append('%s: its parent "%s" must be listed before it.' % (where, parent))
            continue
        ok = vec3(p.get('size'), 'size', errors, 1, 400, where) and vec3(p.get('pos'), 'pos', errors, -1500 if p.get('world') else -400, 1500 if p.get('world') else 400, where)
        ok = vec3(p.get('offset', [0, 0, 0]), 'offset', errors, -400, 400, where) and ok
        ok = vec3(p.get('rot', [0, 0, 0]), 'rot', errors, -180, 180, where) and ok
        if p.get('shape', 'ellipsoid') not in SHAPES:
            errors.append('%s: shape must be one of %s.' % (where, ', '.join(SHAPES)))
        if p.get('finish', 'plush') not in FINISHES:
            errors.append('%s: finish must be one of %s.' % (where, ', '.join(FINISHES)))
        if not HEX.fullmatch(str(p.get('color', ''))):
            errors.append('%s: color must be a 6-digit hex value such as "#8a5a2b".' % where)
        if not ok:
            continue
        pm, pp = world[parent] if parent is not None else ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0, 0, 0])
        pivot = [a + b for a, b in zip(pp, apply(pm, p['pos']))]
        m = mul(pm, rot_matrix(p.get('rot', [0, 0, 0])))
        centre = [a + b for a, b in zip(pivot, apply(m, p.get('offset', [0, 0, 0])))]
        world[pid] = (m, pivot)
        # half-extents of the piece along world axes
        half = [sum(abs(m[r][c]) * p['size'][c] / 2.0 for c in range(3)) for r in range(3)]
        seen[pid] = {'c': centre, 'h': half, 'size': p['size'], 'parent': parent, 'pos': p['pos']}
    if errors:
        return errors, notes, {}

    ids = list(seen)

    def touching(a, b):
        return all(abs(seen[a]['c'][k] - seen[b]['c'][k]) <= seen[a]['h'][k] + seen[b]['h'][k] + 2 for k in range(3))

    # 1. every piece must touch the rest of the body
    linked, frontier = {ids[0]}, [ids[0]]
    while frontier:
        a = frontier.pop()
        for b in ids:
            if b not in linked and touching(a, b):
                linked.add(b)
                frontier.append(b)
    loose = [i for i in ids if i not in linked]
    if model.get('stand') == 'perch':
        # feet sit on the bar, a little below the body: allow pieces close to the seat point
        loose = [i for i in loose if not (abs(seen[i]['c'][1]) < 25 and abs(seen[i]['c'][2]) < 25)]
    if loose and model.get('stand') in ('ground', 'table'):
        # separate things standing beside the build (a jar, a pot, a lamp) are fine when each group rests on the table
        rest, left = [], list(loose)
        while left:
            grp, fr = {left[0]}, [left[0]]
            while fr:
                a = fr.pop()
                for b in left:
                    if b not in grp and touching(a, b):
                        grp.add(b)
                        fr.append(b)
            left = [i for i in left if i not in grp]
            if abs(min(seen[i]['c'][1] - seen[i]['h'][1] for i in grp)) > 3:
                rest += sorted(grp, key=ids.index)
        if len(rest) < len(loose):
            notes.append('Some pieces stand apart from the body on the %s: %s. Check that is meant.' % (model['stand'], ', '.join(i for i in loose if i not in rest)))
        loose = rest
    if loose:
        errors.append('These pieces float apart from the body: %s. Move them so they overlap the piece they belong to.' % ', '.join(loose))

    # 2. the body must rest on its seat
    lo = min(v['c'][1] - v['h'][1] for v in seen.values())
    hi = max(v['c'][1] + v['h'][1] for v in seen.values())
    x0, x1 = min(v['c'][0] - v['h'][0] for v in seen.values()), max(v['c'][0] + v['h'][0] for v in seen.values())
    z0, z1 = min(v['c'][2] - v['h'][2] for v in seen.values()), max(v['c'][2] + v['h'][2] for v in seen.values())
    wide, deep = (x1 - x0) / 2.0, (z1 - z0) / 2.0
    if model.get('stand') in ('ground', 'table', 'wall'):
        if abs(lo) > 3:
            errors.append('%s: the lowest point is at %d mm, it should be 0.' % ({'ground': 'The wheels or feet must touch the ground', 'table': 'The build must stand on the table',
                                                                               'wall': 'With a wall, height 0 is the bottom of the build'}[model['stand']], round(lo)))
    elif model.get('stand') == 'box':
        if lo > 8:
            errors.append('The body hovers %d mm above the box. Lower it so its lowest point is at height 0.' % round(lo))
        if lo < -8:
            errors.append('The body sinks %d mm into the box. Raise it so its lowest point is at height 0.' % round(-lo))
        over = max(-100 - x0, x1 - 100, -70 - z0, z1 - 70)
        if over > 12:
            notes.append('The body overhangs the box top (200 x 140 mm) by about %d mm. Move, turn or shrink it.' % round(over))
    else:
        if not any(abs(v['c'][1]) < 20 and abs(v['c'][2]) < 25 for v in seen.values()):
            errors.append('A perched body needs feet at the seat point (height 0), gripping the bar.')
        if lo < -175 and deep < 60:
            notes.append('The lowest piece is far below the bar. Check the tail does not pass through the box.')
    if not (25 <= hi - min(lo, 0) <= 420):
        errors.append('The body is %d mm tall. Keep it between 25 and 420 mm.' % round(hi - min(lo, 0)))
    if wide > 260:
        errors.append('The body is %d mm wide. Keep it under 520 mm.' % round(wide * 2))

    # 3. left and right must mirror each other. A build on the ground or a table faces +z and is named from its own
    # point of view (its left is +x, the same side the on-board install guide calls left). A toy on the box or perch,
    # and a build on a wall, keeps the viewer's left (negative x), matching the base-box install guide.
    forward = model.get('stand') in ('ground', 'table')
    for pid in ids:
        if pid.endswith('_l'):
            twin = pid[:-2] + '_r'
            if twin not in seen:
                errors.append('Piece "%s" has no matching "%s".' % (pid, twin))
                continue
            a, b = seen[pid]['pos'], seen[twin]['pos']
            pa, pb = seen[pid]['parent'], seen[twin]['parent']
            same_parent = (pa == pb) or (pa and pb and pa.endswith('_l') and pb == pa[:-2] + '_r')
            if not same_parent or abs(a[0] + b[0]) > 0.5 or abs(a[1] - b[1]) > 0.5 or abs(a[2] - b[2]) > 0.5 or seen[pid]['size'] != seen[twin]['size']:
                errors.append('Pieces "%s" and "%s" are not mirror images. Give them the same parent (or twin parents), the same size, and the same pos with the x value negated.' % (pid, twin))
            elif pa == pb and forward and a[0] < 0:
                errors.append('Piece "%s" is on the build\'s right. It faces +z, so its own left side is +x: give "_l" pieces positive x.' % pid)
            elif pa == pb and not forward and a[0] > 0:
                errors.append('Piece "%s" is on the right. Left pieces have negative x.' % pid)
        elif pid.endswith('_r') and pid[:-2] + '_l' not in seen:
            errors.append('Piece "%s" has no matching "%s".' % (pid, pid[:-2] + '_l'))

    # 4. proportions
    if model.get('stand') in ('ground', 'table', 'wall') or actions:
        if 'body' not in seen:
            errors.append('The model needs a piece with the id "body".')
    elif 'body' not in seen or 'head' not in seen:
        errors.append('The model needs pieces with the ids "body" and "head".')
    else:
        b, h = max(seen['body']['size']), max(seen['head']['size'])
        if h < 0.3 * b or h > 1.3 * b:
            notes.append('The head is %d%% of the body\'s size. Between 30%% and 130%% usually looks right.' % round(100 * h / b))
        if seen['head']['c'][1] < seen['body']['c'][1] - 10 and model.get('stand') == 'perch':
            notes.append('The head is lower than the body.')

    # 5. joints
    joints = model.get('joints') or []
    if not (isinstance(joints, list) and all(isinstance(j, dict) for j in joints)):
        errors.append('model.joints must be a list of joints, each like {"part": "jaw", "axis": "x", "degrees": 30, "drive": "voice"}.')
        joints = []
    for j_ in joints:   # the "any build" form of a wheel ({"type": "spin", "role": "wheel"}) is the same as {"drive": "spin"}
        if j_.get('type') == 'spin' and j_.get('role') == 'wheel' and not j_.get('drive'):
            j_['drive'] = 'spin'
    drives = set()
    jids = [j.get('id') or j.get('part') for j in joints if j.get('id')]
    if len(set(jids)) != len(jids):
        errors.append('Joint ids must be unique.')
    for j in joints:
        where = 'Joint on "%s"' % j.get('part')
        if j.get('part') not in seen:
            errors.append('%s: no such piece.' % where)
        if j.get('axis') not in ('x', 'y', 'z'):
            errors.append('%s: axis must be "x", "y" or "z".' % where)
        jt = j.get('type')
        if jt is not None and jt not in JTYPES:
            errors.append('%s: type must be one of %s.' % (where, ', '.join(JTYPES)))
        if j.get('role') == 'wheel' or jt == 'spin' or jt == 'slide' or (actions and not j.get('drive')):
            if j.get('axis') not in ('x', 'y', 'z'):
                pass
            if j.get('role') == 'wheel' and not (j.get('part') or '').endswith(('_l', '_r')):
                errors.append('%s: a wheel joint goes on a piece ending in _l or _r.' % where)
            continue
        if j.get('drive') == 'spin':
            if j.get('axis') != 'x' or not (j.get('part') or '').endswith(('_l', '_r')):
                errors.append('%s: a "spin" joint turns a wheel. Put it on a wheel piece ending in _l or _r, with axis "x".' % where)
        elif not isinstance(j.get('degrees'), (int, float)) or abs(j['degrees']) > 90 or j['degrees'] == 0:
            errors.append('%s: degrees must be a number between -90 and 90, not 0.' % where)
        if j.get('drive') not in DRIVES:
            errors.append('%s: drive must be one of %s.' % (where, ', '.join(DRIVES)))
            continue
        drives.add(j.get('drive'))
    if model.get('stand') == 'ground' and not actions and sum(1 for j in joints if j.get('drive') == 'spin') < 2:
        errors.append('A vehicle needs "spin" joints on its driven wheels, at least one on each side.')
    if moves.get('mouth') and 'voice' not in drives:
        errors.append('moves.mouth is true but no joint has drive "voice". Add one on the jaw or mouth piece.')
    if moves.get('limbs') and 'lift' not in drives:
        errors.append('moves.limbs is true but no joint has drive "lift". Add them on the wings, arms or ears.')
    for j in joints:
        p = j.get('part') or ''
        if p.endswith('_l') and j.get('drive') == 'lift':
            twin = [k for k in joints if k.get('part') == p[:-2] + '_r' and k.get('axis') == j.get('axis') and k.get('drive') == 'lift']
            if not twin:
                errors.append('The "lift" joint on "%s" has no matching joint on "%s".' % (p, p[:-2] + '_r'))
            elif j.get('axis') in ('y', 'z') and twin[0].get('degrees') != -j.get('degrees'):
                errors.append('The "lift" joints on "%s" and its twin should have opposite degrees so both sides move outward.' % p)
    return errors, notes, {'height': round(hi), 'low': round(lo), 'back': round(z0), 'width': round(wide * 2), 'depth': round(deep * 2), 'pieces': len(ids), 'joints': len(joints)}


ORGANIC_SHAPES = ('ellipsoid', 'sphere', 'cone')


def mark_skin(model):
    """Decide which pieces are a decorative outer body (fur, feathers, plush, a creature's head) and must
    never be drawn: simple shapes cannot look like a real animal, and the real body is the one the person
    bought. Mechanical pieces (chassis, wheels, legs, arms, boxes, hoppers) stay, drawn as clean parts.

    model["look"]: "organic" (toys, puppets, animal shells) or "mechanical" (vehicles, robots, gadgets).
    Default: organic for "perch" and "box" stands, mechanical otherwise. A piece can say "skin": true or false.
    Returns the number of pieces that will be drawn."""
    if not isinstance(model, dict):
        return 0
    look = model.get('look') or ('organic' if model.get('stand') in ('perch', 'box') else 'mechanical')
    model['look'] = look
    shown = 0
    for q in model.get('parts') or []:
        if not isinstance(q, dict):
            continue
        if 'skin' not in q:
            q['skin'] = (look == 'organic')
        q['skin'] = bool(q['skin'])
        shown += 0 if q['skin'] else 1
    return shown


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
    errors = shape_errors(spec)
    if errors:
        print('NOT BUILT: %d problem(s) to fix in the spec:' % len(errors))
        for e in errors:
            print('  - ' + e)
        return 1
    if not spec.get('title'):
        errors.append('The spec needs "title".')
    if 'board' in spec:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'bench-wiring-guide', 'scripts'))
        from boards import BOARD_IDS  # noqa: E402
        if spec['board'] not in BOARD_IDS:
            errors.append('Unknown board %r. Use one of: %s ("pi-zero-2w" is the default), the same as the circuit.' % (spec['board'], ', '.join('"%s"' % x for x in BOARD_IDS)))
    actions = isinstance(spec.get('actions'), list)
    vehicle = spec.get('kind') == 'vehicle'
    if actions:
        spec.setdefault('moves', {'mouth': False, 'limbs': False})
        spec.setdefault('repeats_voice', False)
        spec.setdefault('sound', {'mode': 'machine', 'call': 'none'})
        spec.setdefault('says', spec.get('creature') or 'Build')
        check_actions(spec, spec.get('model'), errors)
    if vehicle and not actions:
        spec.setdefault('moves', {'mouth': False, 'limbs': False})
        spec.setdefault('repeats_voice', False)
        spec.setdefault('sound', {'mode': 'machine', 'call': 'none'})
        spec.setdefault('says', spec.get('creature') or 'Vehicle')
        dr = spec.get('drive')
        pat = dr.get('pattern') if isinstance(dr, dict) else None
        if not (isinstance(pat, list) and 1 <= len(pat) <= 12 and all(isinstance(x, list) and len(x) == 2 and x[0] in MOVES
                and isinstance(x[1], (int, float)) and 0.2 <= x[1] <= 5 for x in pat)):
            errors.append('A vehicle needs "drive": {"pattern": [["forward", 1.2], ["left", 0.9], ...]} matching the starter code. Moves: %s; seconds 0.2 to 5.' % ', '.join(MOVES))
        elif not isinstance(dr.get('speed_mm_s', 220), (int, float)) or not (50 <= dr.get('speed_mm_s', 220) <= 1500):
            errors.append('drive.speed_mm_s must be between 50 and 1500.')
        if (spec.get('model') or {}).get('stand') != 'ground':
            errors.append('A vehicle model needs "stand": "ground".')
    if not spec.get('creature'):
        errors.append('The spec needs "creature": the kind of toy in one word, for example "Dog".')
    mv = spec.get('moves')
    if not (isinstance(mv, dict) and isinstance(mv.get('mouth'), bool) and isinstance(mv.get('limbs'), bool)):
        errors.append('"moves" must be {"mouth": true or false, "limbs": true or false}, matching the servos in the install guide.')
        mv = {}
    CALLS = ('bark', 'meow', 'squawk', 'chirp', 'growl', 'roar', 'quack', 'beep', 'none')
    snd = spec.get('sound')
    if not isinstance(snd, dict) or snd.get('mode') not in ('speech', 'animal', 'both') + (('machine',) if (vehicle or actions) else ()):
        errors.append('The spec needs "sound": {"mode": "speech" (it says words), "animal" (it only makes its call) or "both"}. Choose from what the person asked the toy to do.')
        snd = {}
    else:
        if snd.get('call', 'none') not in CALLS:
            errors.append('sound.call must be one of %s.' % ', '.join(CALLS))
        if snd['mode'] == 'machine' and spec.get('repeats_voice'):
            errors.append('sound.mode "machine" does not repeat speech. Set repeats_voice to false, or sound.mode to "speech".')
        if snd['mode'] in ('animal', 'both') and snd.get('call', 'none') == 'none':
            errors.append('sound.mode "%s" needs sound.call, for example "bark".' % snd['mode'])
        if not isinstance(snd.get('times', 2), int) or not (1 <= snd.get('times', 2) <= 4):
            errors.append('sound.times must be a whole number from 1 to 4.')
    if spec.get('says') is not None and not isinstance(spec.get('says'), str):
        errors.append('"says" must be text, for example "Woof! Woof!".')
    elif not spec.get('says'):
        errors.append('The spec needs "says": the words it speaks, or for an animal call how the call is written, for example "Woof! Woof!".')
    elif len(spec['says']) > 80:
        errors.append('"says" must be 80 characters or fewer.')
    if not isinstance(spec.get('repeats_voice'), bool):
        errors.append('The spec needs "repeats_voice": true when the build records the person and plays it back, false when it only plays its own sound.')
    elif spec['repeats_voice'] and snd.get('mode') == 'animal':
        errors.append('"repeats_voice" is true but sound.mode is "animal". A toy that only makes its call does not repeat speech.')
    if spec.get('trigger') not in (None, 'button', 'motion'):
        errors.append('"trigger" must be "button" (the default) or "motion", matching the install guide.')
    if not spec.get('body_note'):
        errors.append('The spec needs "body_note": one sentence saying the body is an original illustration and not a copy of the chosen product.')
    for k in ('bench_url', 'install_url'):
        if spec.get(k) and not str(spec[k]).startswith('https://'):
            errors.append('"%s" must start with https://.' % k)
    m_err, notes, stats = check_model(spec.get('model'), mv, actions)
    errors += m_err
    if actions and not m_err:
        check_gait(spec['model'], spec.get('actions') or [], errors, notes)
        check_poses(spec['model'], spec.get('actions') or [], errors)
    if errors:
        print('NOT BUILT: %d problem(s) to fix in the spec:' % len(errors))
        for e in errors:
            print('  - ' + e)
        return 1
    spec['model']['height'] = stats['height']
    shown = mark_skin(spec['model'])
    if shown == 0:   # a toy with a bought body: draw the body as a see-through outline, so the moving beak or head and the base box show, never a cartoon body
        spec['model']['ghost'] = True
        notes_ghost = True
    else:
        notes_ghost = False
    if spec['model'].get('stand') == 'wall':
        spec['model']['wall_z'] = stats['back']   # the wall is drawn against the back of the build
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, '..', 'assets', 'preview-template.html'), encoding='utf-8') as f:
        page = f.read()
    data = json.dumps(spec, ensure_ascii=False).replace('<', '\\u003c')  # no '<' at all, so no text can close or confuse the script element
    page = page.replace('__SPEC__', data).replace('<title>Finished build preview</title>', '<title>%s</title>' % (
        spec['title'].replace('&', '&amp;').replace('<', '&lt;')))
    with open(sys.argv[2], 'w', encoding='utf-8') as f:
        f.write(page)
    print('BUILT %s' % sys.argv[2])
    print('Model: %(pieces)d pieces, %(joints)d joints, %(height)d mm tall, %(width)d mm wide, %(depth)d mm deep, lowest point %(low)d mm.' % stats)
    for n in notes:
        print('  look again: ' + n)
    if notes_ghost:
        print('MECHANISM VIEW: the toy\'s body is drawn as a see-through outline (it only shows what moves and the base box). Tell the person the real body is the one they bought.')
    print('Nobody has seen this model. Tell the person it is drawn unseen and ask them to say what looks wrong.')
    return 0


if __name__ == '__main__':
    sys.exit(run_safely(main))
