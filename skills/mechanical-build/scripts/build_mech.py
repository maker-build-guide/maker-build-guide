#!/usr/bin/env python3
"""Design, check and write the mechanical side of a build: printable parts, an assembly page, and the checks.

Usage:  python3 build_mech.py spec.json out_dir

Writes out_dir/mech.html (the 3D assembly guide: one step per part or screw group, then the joints moving),
one STL file per printed part, and prints the checks. Nothing is written when a check fails.

The spec:
  {"title": "...", "kind": "walker4" | "arm" | "gripper" | "joint",
   "servo": "mg90s" | "sg90", "clearance_mm": 0.3, "bed_mm": 180, "material": "PETG",
   "leg_mm": 60, "payload_g": 200,            (walker4: leg length, 50 to 90; weight of the electronics and battery on the deck)
   "gripper": true, "carry_g": 20,            (walker4, optional: a gripper under the front of the body, and the weight it carries; needs longer legs)
   "upper_mm": 60, "fore_mm": 55,             (arm: lengths; "payload_g": what the gripper should lift)
   "finger_mm": 55,                           (gripper and arm)
   "link_mm": 60,                             (joint: the arm's length, 25 to 150; a list gives each joint its own)
   "count": 3, "mount": "rod", "shaft": "across", "rod_mm": 6,   (joint, optional: how many; "rod" clamps each bracket on an M6 or M8 threaded rod
                                              between two nuts, servo shaft across the rod or along it; the default "plate" bolts down flat)
   "names": {"hip_fl": "Front left hip (channel 0)", ...}}   (optional: what the wiring guide calls each servo)
"""
import base64
import json
import itertools
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mech_core as m      # noqa: E402
import mech_parts as P     # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DENSITY = {'PLA': 1.24, 'PETG': 1.27}
FILL = 0.7                 # share of a part's volume that is plastic with 4 walls and 40% infill (an estimate)
COLORS = {'body_plate': '#3b82d6', 'deck': '#7c8aa0', 'coxa_a': '#e07a2f', 'coxa_b': '#e07a2f', 'shoulder_bracket': '#d9a019', 'leg': '#2f9e6b', 'finger': '#2f9e6b',
          'servo_plate': '#3b82d6', 'arm_base': '#3b82d6', 'upper_arm': '#e07a2f', 'forearm': '#2f9e6b', 'gripper_base': '#8b5cf6', 'coupon': '#7c8aa0', 'rod_bracket': '#e07a2f', 'rod_plate': '#3b82d6'}
NICE = {'body_plate': 'Body plate', 'deck': 'Deck plate', 'coxa_a': 'Hip bracket A', 'coxa_b': 'Hip bracket B (mirror of A)', 'shoulder_bracket': 'Shoulder bracket', 'leg': 'Leg',
        'finger': 'Moving jaw', 'servo_plate': 'Servo bracket', 'arm_base': 'Arm base', 'upper_arm': 'Upper arm', 'forearm': 'Forearm',
        'gripper_base': 'Gripper body with fixed jaw', 'coupon': 'Fit test piece', 'rod_bracket': 'Rod bracket', 'rod_plate': 'Rod bracket (flat)'}


class Build:
    def __init__(self, sv, clr):
        self.sv, self.clr = sv, clr
        self.lib, self.inst, self.fast, self.joints, self.steps, self.hw = {}, [], [], [], [], {}
        self.masses = []          # (grams, world point, chain) for the torque checks
        self.cur = 0
        self.groups, self.grp, self.ready, self.nice = {}, None, [], dict(NICE)
        self.colors, self.mult = dict(COLORS), {}        # mult: how many of a part the whole build needs, when the picture shows only one

    # ----- groups: parts that are put together on the table first, then fitted as one piece
    def group(self, gid, ref):
        self.groups[gid] = {'id': gid, 'ref': np.array(ref, float), 'poses': []}
        return gid

    def bench(self, gid, pos, flip=False, turn=0.0):
        """From this step on the group lies on the table at pos (pocket side up when flip is set, turned flat by turn degrees)."""
        g = self.groups[gid]
        D = m.mat(m.rot('z', turn) @ (m.rot('x', 180) if flip else np.eye(3)), pos) @ np.linalg.inv(g['ref'])
        g['poses'].append([self.cur, [float(x) for x in D.ravel()]])

    def home(self, gid):
        """From this step on the group is in its place on the build."""
        self.groups[gid]['poses'].append([self.cur, [float(x) for x in np.eye(4).ravel()]])

    # ----- library of printed parts
    def part_def(self, name, d):
        if name not in self.lib:
            self.lib[name] = d
        return self.lib[name]

    # ----- instances
    def add(self, kind, iid, M, chain, part=None, label=None, on=None):
        M = np.array(M, float)
        come = {'servo': M[:3, 2] * 28.0, 'horn': -M[:3, 2] * 18.0}.get(kind, np.zeros(3))
        self.inst.append({'id': iid, 'type': kind, 'part': part, 'M': M, 'chain': list(chain), 'step': self.cur,
                          'label': label or (self.nice.get(part) if part else kind), 'on': on, 'grp': self.grp, 'come': [float(x) for x in come]})
        return iid

    def screw(self, kind, pos, direction, chain, d=2.0, length=8.0, of=''):
        self.fast.append({'kind': kind, 'pos': [float(x) for x in pos], 'dir': [float(x) for x in direction], 'chain': list(chain),
                          'd': d, 'len': length, 'step': self.cur, 'grp': self.grp, 'of': of})

    def standoff(self, pos, length):
        self.fast.append({'kind': 'standoff', 'pos': [float(x) for x in pos], 'dir': [0.0, 0.0, 1.0], 'chain': [], 'd': 5.0, 'len': length, 'step': self.cur, 'grp': self.grp})

    def need(self, name, n, buy=None, why=''):
        e = self.hw.setdefault(name, {'n': 0, 'buy': buy or name, 'why': why})
        e['n'] += n
        if why and why not in e['why']:
            e['why'] = (e['why'] + ' ' + why).strip()

    def servo(self, iid, M, chain, label):
        self.add('servo', iid, M, chain, label=label)
        for p in P.ear_screws(self.sv):
            self.screw('ear', m.apply(M, p), -M[:3, 2], chain, 2.0, 8.0, of=label)
        self.masses.append((self.sv['mass_g'], m.apply(M, (-self.sv['off'], 0, -4.0)), list(chain)))
        self.need(self.sv['name'], 1, self.sv['buy'], 'One per joint. Each comes with horns, two mounting screws and a horn screw.')

    def horn_in(self, H, chain, servo_id):
        """The horn laid in its part's pocket (its screws come in the next step, the centre screw when it goes on the servo)."""
        self.add('horn', 'horn_' + servo_id, H, chain, label='Horn', on=servo_id)

    def horn_screws(self, H, chain, of=''):
        """The two small screws: through the slot in the part, into two of the horn's holes."""
        for x in P.HORN_SCREWS:
            self.screw('horn', m.apply(H, (x, 0, P.LINK_T - P.POCKET)), -H[:3, 2], chain, 2.0, P.HORN_SCREW_LEN, of=of)
        self.need('M2 x 6 mm self-tapping screws, pan head', 2, 'M2 x 6mm pan head self tapping screws',
                  'Two per joint: they pull the servo horn into the printed part. Not longer than 6 mm.')

    def centre(self, H, chain, of=''):
        self.screw('centre', m.apply(H, (0, 0, 0)), -H[:3, 2], chain, 2.0, 5.0, of=of)

    def joint(self, jid, name, S, lo, hi, parent_chain, demo=(20.0, 0.0)):
        self.joints.append({'id': jid, 'name': name, 'origin': [float(x) for x in S[:3, 3]], 'dir': [float(x) for x in S[:3, 2]],
                            'lo': lo, 'hi': hi, 'chain': list(parent_chain), 'amp': demo[0], 'phase': demo[1]})
        return list(parent_chain) + [jid]

    def step(self, title, text, focus=None, view=None):
        self.steps.append({'title': title, 'text': text})
        if focus:
            self.steps[-1]['focus'] = list(focus)      # the view shows these close up (group or instance ids)
        if view:
            self.steps[-1]['view'] = [float(x) for x in view]      # where the camera looks from (a direction from the build to the eye)
        self.cur = len(self.steps) - 1


def plus_does(B, jid, chain, tip, axis, up, down):
    """Note on the joint what a bigger angle does to the far end of what it carries (the code needs to know)."""
    j = next(x for x in B.joints if x['id'] == jid)
    tip = np.asarray(tip, float)
    way = np.eye(3)['xyz'.index(axis)] if isinstance(axis, str) else np.asarray(axis, float)
    moved = m.apply(pose_matrix(B, chain, {jid: 5.0}), tip) - tip
    j['plus'] = up if float(moved @ way) > 0 else down


def pick_deg(S, sv, want, options=(0, 90, 180, 270)):
    """The horn angle whose arm points closest to the wanted world direction."""
    want = np.asarray(want, float)
    return max(options, key=lambda d: float(P.horn_frame(S, sv, d)[:3, 0] @ want))


BOARD = (200.0, 160.0, 40.0, 150.0)      # the arm's base board: length, width, how far its middle sits in front of the turning axis, grams


PRINT_TEXT = ('Print the small fit test piece first. Try a servo in it: feed its lead through the slot, then the servo; it must drop in without force and its two screws must bite. '
              'Try a horn in it: the horn\'s arm must lie flat in the pocket without rocking. If either is tight or loose, ask Claude for the parts again with "clearance_mm" changed by 0.1. '
              'Then print everything in the Print list below: PETG or PLA+, 0.2 mm layers, 4 walls, 40% infill. The flat parts print without supports. '
              'For every bracket with an upright wall, switch supports on ("touching the build plate only"): the horn pocket is on its underside and must come out flat, or the horn will not seat. '
              'Peel the support out of the pocket and try a horn in it before going on.')
HORN_IN_TEXT = ('The horn is the small plastic arm that comes in the servo bag; its hub is the round socket that later pushes onto the servo\'s shaft. '
                'Lay the horn\'s arm flat in the pocket with the hub standing up out of it, as in the picture. It should sit without rocking. '
                'If the horn\'s arm is longer than the pocket, cut its tip off with side cutters (small wire-cutting pliers).')
HORN_SCREW_TEXT = ('Hold each horn in with a finger and turn the part over. Through the slot you see the horn\'s small holes. Drive two M2 x 6 mm pointed self-tapping screws '
                   '(M1.7 x 6 also works) into two of them, leaving one hole free between the two and not using the hole at the very tip. '
                   'The screws cut their own thread in the horn: stop as soon as the heads sit down. If the horn turns white or cracks at a hole, move to the next hole. '
                   'Do not use longer screws: their tips would reach the servo.')
READY_NOTE = ('A kit\'s parts have their own sizes, so follow the kit\'s leaflet for the mechanical steps. Many kits bring their own control board and code: you can use those, '
              'or keep this page\'s wiring and code. Either way, set every servo to its middle before its horn goes on.')
SETUP_TEXT = ('Wire the servos as the Wiring tab shows and run the starter code the way it comes, with SETUP = True: %s '
              'Switch the power off without turning the shafts. Every joint is then built in its middle position, so it can swing equally both ways.')
TEETH = 'The shaft has fine teeth, so a horn only goes on in steps of about 17 degrees: take the nearest position.'
TRIM_TITLE = 'Switch on and line up the joints'
TRIM_TEXT = ('Switch on with SETUP still True: every joint must stand as in this picture. Where one is a little off, change that servo\'s TRIM number in the code '
             'by a few degrees (up to about 10) until it matches. If a joint is further off than that, take its horn off the shaft and press it back on one tooth over. Then set SETUP = False.')
EAR_WALL = (' If a mounting screw will not bite in the wall, or the wall starts to split, drill the two small holes out to 2.2 mm and use M2 x 12 mm screws with nuts instead.')
CLOSE_UP = 'The view shows one bracket and one leg close up: all eight are done the same way. Zoom out to see them all.'
CLOSE_UP_ONE = 'The view shows one bracket close up: all four are done the same way.'
HUB_Z = 4.4      # how high a part's horn frame sits above the table when it rests on its horn's hub, outer face up


def horned(B, gid, iid, H, chain, part, label, servo_id, pos, turn=0.0):
    """A printed part lying pocket-up on the table, its horn laid in the pocket."""
    B.grp = B.group(gid, H)
    B.bench(gid, pos, flip=True, turn=turn)
    B.add('part', iid, H, chain, part, label)
    B.horn_in(H, chain, servo_id)
    B.grp = None
    B.groups[gid]['spot'] = (pos, turn, H, chain, label)


def screwed(B, gid, z=HUB_Z):
    """The same part turned over, outer face up, and its horn's two screws driven in."""
    pos, turn, H, chain, label = B.groups[gid]['spot']
    B.bench(gid, (pos[0], pos[1], z), turn=turn)
    B.grp = gid
    B.horn_screws(H, chain, of=label)
    B.grp = None


def demo_servo(B, ground):
    """For the 'set it to its middle' step: one servo standing on the table, so the picture is not empty."""
    B.inst.append({'id': 'demo%d' % B.cur, 'type': 'servo', 'part': None, 'M': m.mat(None, (0.0, -30.0, ground + B.sv['below'])), 'chain': [], 'step': B.cur, 'until': B.cur,
                   'label': 'Servo: shaft at 90 degrees, no horn yet', 'on': None, 'grp': None, 'come': [0.0, 0.0, 0.0]})


def coupon_step(B, pos):
    B.part_def('coupon', P.coupon(B.sv, B.clr))
    B.step('Print the parts, the test piece first', PRINT_TEXT)
    B.add('part', 'coupon', m.mat(None, pos), [], 'coupon')
    B.inst[-1]['until'] = 0


# ------------------------------------------------------------------ the designs
def deck_size(spec, plate):
    """The deck is as big as the plate under it, or "deck_mm": [w, l] when the electronics need more room."""
    d = spec.get('deck_mm')
    return (float(d[0]), float(d[1])) if d else plate


def design_walker4(spec, B):
    sv, clr = B.sv, B.clr
    leg_len = float(spec.get('leg_mm', 60))
    names = spec.get('names') or {}
    grip = bool(spec.get('gripper'))
    bp = B.part_def('body_plate', P.body_plate(sv, clr, grip=grip))
    B.part_def('coxa_a', P.coxa(sv, clr, 1))
    B.part_def('coxa_b', P.coxa(sv, clr, -1))
    B.part_def('leg', P.leg(leg_len, clr))
    B.part_def('deck', P.deck(deck_size(spec, bp['size']), bp['posts']))
    legs = [('fl', 'front left', -1, 1), ('fr', 'front right', 1, 1), ('rl', 'rear left', -1, -1), ('rr', 'rear right', 1, -1)]
    fr = {}
    for key, word, sx, sy in legs:
        S = bp['servos']['hip_' + key]
        hand = -sx * sy
        ch1 = B.joint('hip_' + key, names.get('hip_' + key, word.capitalize() + ' hip'), S, -35, 35, [], (18.0, 0.0 if key in ('fl', 'rr') else 180.0))
        H = P.horn_frame(S, sv, pick_deg(S, sv, (sx, sy, 0), options=(45, 135, 225, 315)))
        K = H @ B.lib['coxa_a' if hand > 0 else 'coxa_b']['servos']['knee']
        ch2 = B.joint('knee_' + key, names.get('knee_' + key, word.capitalize() + ' knee'), K, -40, 40, ch1, (14.0, 90.0 if key in ('fl', 'rr') else 270.0))
        want = 0.42 * H[:3, 0] + np.array([0, 0, -0.91])                 # about 65 degrees below level, pointing outward
        HK = P.horn_frame(K, sv, max(range(0, 360, 5), key=lambda d: float(P.horn_frame(K, sv, d)[:3, 0] @ want)))
        fr[key] = {'S': S, 'H': H, 'K': K, 'HK': HK, 'ch1': ch1, 'ch2': ch2, 'hand': hand, 'word': word}
    feet = {k: m.apply(fr[k]['HK'], (leg_len, 0, 0)) for k in fr}
    ground = min(float(p[2]) for p in feet.values()) - 4.5
    row1, row2 = -(bp['size'][1] / 2 + 75.0), -(bp['size'][1] / 2 + 140.0)
    slot = {'fl': -96.0, 'fr': -32.0, 'rl': 32.0, 'rr': 96.0}

    if grip:
        # the gripper hangs under the front of the body plate, upside down: its jaws work close to the ground, its servo stands up in front of the plate
        gb, _, fl = gripper_parts(spec, B)
        G = m.mat(np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, -1.0]]), (0.0, bp['grip_holes'][0][1] - P.GRIP_TAB[0], -2 * P.PLATE_T))
        SG = G @ gb['servos']['grip']
        chg = B.joint('grip', names.get('grip', 'Gripper'), SG, -GRIP_HALF, GRIP_HALF, [], (GRIP_HALF - 0.5, 45.0))
        HG = P.horn_frame(SG, sv, GRIP_HALF)
    n_horn = 9 if grip else 8
    coupon_step(B, (-bp['size'][0] / 2 - 70.0, 0, ground + P.PLATE_T))
    B.step('Set every servo to its middle first', SETUP_TEXT % 'every servo moves to 90 degrees, the middle of its travel, and holds there.')
    demo_servo(B, ground)
    B.step('Lay a horn in each hip bracket and each leg' + (', and in the gripper\'s moving jaw' if grip else ''),
           'Take the single-arm horn from each servo bag: %s in all. Turn each of the four hip brackets%s pocket-up and lay a horn in its pocket. '
           % ('nine' if grip else 'eight', ', the four legs and the moving jaw' if grip else ' and four legs')
           + HORN_IN_TEXT + ' Two brackets are type A and two are type B, the mirror image. ' + CLOSE_UP.replace('all eight', 'all ' + ('nine' if grip else 'eight')), focus=('cox_fl', 'leg_fl'))
    for k, f in fr.items():
        # on the table every bracket is turned so the outside of its wall faces the viewer (type A is turned round)
        horned(B, 'cox_' + k, 'coxa_' + k, f['H'], f['ch1'], 'coxa_a' if f['hand'] > 0 else 'coxa_b',
               f['word'].capitalize() + ' bracket (%s)' % ('A' if f['hand'] > 0 else 'B'), 'hip_' + k,
               (slot[k] + (18.8 if f['hand'] > 0 else -20.0), row1, ground + 22.5), turn=180.0 if f['hand'] > 0 else 0.0)
        horned(B, 'leg_' + k, 'leg_' + k, f['HK'], f['ch2'], 'leg', f['word'].capitalize() + ' leg', 'knee_' + k, (slot[k], row2 + 30.0, ground + 4.0), turn=-90.0)
    if grip:
        horned(B, 'jaw', 'finger', HG, chg, 'finger', 'Moving jaw', 'grip', (slot['rr'] + 64.0, row2 + 30.0, ground + 4.0), turn=-90.0)
    B.step('Turn each part over and screw its horn on', HORN_SCREW_TEXT + ' The brackets now stand on their arm, wall up. '
           + CLOSE_UP.replace('all eight', 'all ' + ('nine' if grip else 'eight')), focus=('cox_fl', 'leg_fl'))
    for k in fr:
        screwed(B, 'cox_' + k, ground + HUB_Z)
        screwed(B, 'leg_' + k, ground + HUB_Z)
    if grip:
        screwed(B, 'jaw', ground + HUB_Z)
    B.step('Drop the four hip servos into the body plate',
           'Rest the body plate on a small box so the servos can hang free. Feed each servo\'s lead down through its slot, then the servo, shaft up, '
           'with the shaft at the outer end of the slot (towards the front for the front pair, towards the back for the rear pair). Its ears rest on the plate. '
           'The ears are the two flat tabs with a hole at each end of the servo. Fix each servo with the two mounting screws from its bag, through the ears into the small holes.')
    B.add('part', 'body', np.eye(4), [], 'body_plate')
    B.inst.append({'id': 'stand', 'type': 'prop', 'part': None, 'M': m.mat(None, (0, 0, (ground - P.PLATE_T) / 2)), 'chain': [], 'step': B.cur, 'until': None,
                   'label': 'A box to rest it on', 'on': None, 'grp': None, 'come': [0, 0, 0], 'size': [40.0, 44.0, -P.PLATE_T - ground]})
    for k, f in fr.items():
        B.servo('hip_' + k, f['S'], [], f['word'].capitalize() + ' hip servo')
    B.step('Fit a knee servo into each hip bracket',
           'Stand each bracket on its flat arm, as in the picture. Push a servo through the slot in the wall, lead (its cable) first, from the side of the wall that faces away from the flat arm, '
           'so its shaft points the same way. Turn it so the shaft is at the end of the slot farthest from the horn. '
           'Its ears rest on the wall. Fix it with its two mounting screws.' + EAR_WALL + ' ' + CLOSE_UP_ONE, focus=('cox_fl',))
    for k, f in fr.items():
        B.grp = 'cox_' + k
        B.servo('knee_' + k, f['K'], f['ch1'], f['word'].capitalize() + ' knee servo')
        B.grp = None
    B.step('Press the hip brackets onto the hip servos',
           'With the hip servos still at 90 degrees, press each bracket\'s horn onto its hip shaft so the bracket points out at 45 degrees, away from the body\'s corner. '
           'Type A goes front left and rear right, type B front right and rear left: every knee servo\'s shaft then faces the middle of the robot\'s side. ' + TEETH + ' '
           'Fix each with the horn\'s centre screw (the short one in the servo bag), through the round hole in the bracket.')
    for k, f in fr.items():
        B.home('cox_' + k)
        B.centre(f['H'], f['ch1'], of=f['word'].capitalize() + ' bracket')
    B.step('Press the legs onto the knee servos',
           'With the knee servos at 90 degrees, press each leg\'s horn onto its knee shaft so the leg points down and a little outward, the same on all four. ' + TEETH + ' '
           'Fix each with the horn\'s centre screw.')
    for k, f in fr.items():
        B.home('leg_' + k)
        B.centre(f['HK'], f['ch2'], of=f['word'].capitalize() + ' leg')
    if grip:
        B.step('Bolt the gripper under the front of the body',
               'Turn the robot onto its back (the picture shows it from underneath). Lay the gripper body on the underside of the body plate at the front, jaws pointing forward, '
               'its two holes over the two holes at the plate\'s front edge. Fix it with two M3 x 16 mm screws and M3 lock nuts. Then push the gripper servo into its slot, lead first, '
               'shaft at the jaw end, and fix it with its two mounting screws.', view=(0.45, 0.75, -0.5))
        B.add('part', 'gripper', G, [], 'gripper_base')
        B.inst[-1]['come'] = [0.0, 0.0, -30.0]
        for x, y in bp['grip_holes']:
            B.screw('m3', (x, y, 0.0), (0, 0, -1), [], 3.0, 16.0)
        B.servo('grip', SG, [], 'Gripper servo')
        B.need('M3 x 16 mm screws', 2, 'M3 x 16mm pan head machine screws', 'Bolt the gripper under the body plate.')
        B.need('M3 lock nuts', 2, 'M3 nyloc lock nuts', 'They do not shake loose.')
        B.step('Press the moving jaw onto the gripper servo', GRIP_ON_TEXT % round(fl * math.sin(math.radians(GRIP_HALF))) + ' Turn the robot back onto its box.',
               view=(0.45, 0.75, -0.5))
        B.home('jaw')
        B.centre(HG, chg, of='Moving jaw')
        B.ready.append({'name': 'Robot gripper (claw) kit for a micro servo, acrylic or aluminium', 'buy': 'SG90 robot gripper claw kit', 'covers': 'Replaces the two printed gripper parts.'})
    next(i for i in B.inst if i['id'] == 'stand')['until'] = len(B.steps)          # the box stays under the body until the deck is on
    B.step('Add the standoffs and the deck',
           'A standoff is a metal post with a thread in each end. Lift the robot off its box: push an M3 x 8 mm screw up through each of the four round holes in the body plate from below '
           'and screw an M3 x 40 mm standoff onto it from above. Feed the %s servo leads up through the big hole in the middle of the body plate, then through the hole in the deck plate. ' % ('nine' if grip else 'eight') +
           'Set the deck plate on the standoffs and fix it with four more M3 x 8 mm screws. Leave each knee servo\'s lead a loose loop, so its leg can swing freely.')
    top = 40.0
    for x, y in bp['posts']:
        B.standoff((x, y, 0.0), top)
        B.screw('m3', (x, y, -P.PLATE_T), (0, 0, 1), [], 3.0, 8.0)
        B.screw('m3', (x, y, top + 3.0), (0, 0, -1), [], 3.0, 8.0)
    B.add('part', 'deck', m.mat(None, (0, 0, top)), [], 'deck')
    B.inst[-1]['come'] = [0.0, 0.0, 30.0]
    B.need('M3 x 40 mm standoffs (female-female)', 4, 'M3 x 40mm hex standoff female female', 'Carry the deck above the legs.')
    B.need('M3 x 8 mm screws', 8, 'M3 x 8mm pan head machine screws', 'Fix the standoffs to the body plate and the deck.')
    B.step('Mount the electronics on the deck',
           'Fix the board, the servo driver and the battery on the deck as the Build guide and Wiring tabs show (they are not drawn here): boards with M3 screws through the deck\'s holes, '
           'the battery strapped down with two cable ties through the deck\'s slots, heaviest part in the middle. Plug each servo lead in as the Wiring tab shows. '
           'Push a 15 mm piece of silicone or heat-shrink tubing over each leg tip for grip.')
    B.need('Silicone or heat-shrink tubing, about 12 mm across', 1, 'silicone tubing 12mm inner diameter', 'A short piece over each leg tip, for grip. Heat-shrink tubing works too.')
    B.need('Cable ties, 2.5 mm wide', 4, 'cable ties 2.5mm x 100mm', 'Strap the battery to the deck and tidy the servo leads.')
    B.step(TRIM_TITLE, 'Hold the robot off the table. ' + TRIM_TEXT + ' Set it down: it should stand level on all four feet.')
    B.ready.append({'name': 'Four-legged "spider" robot frame kit for 8 micro servos (acrylic or printed)', 'buy': 'quadruped spider robot frame kit SG90 8 servo',
                    'covers': 'Replaces every printed part of this walker.'})
    payload = float(spec.get('payload_g', 200))
    B.masses.append((payload, (0, 0, top + 15.0), []))
    carry = float(spec.get('carry_g', 20)) if grip else 0.0
    if grip:
        jaw = m.apply(G, (fl * 0.6, gb['jaw_y'], sv['horn_top']))
        B.masses.append((carry, jaw, []))
        plus_does(B, 'grip', chg, m.apply(HG, (fl, 0, 0)), G[:3, 1], 'opens the jaws', 'closes the jaws')
    for k, f in fr.items():
        plus_does(B, 'hip_' + k, f['ch2'], feet[k], 'y', 'swings the foot forward', 'swings the foot back')
        plus_does(B, 'knee_' + k, f['ch2'], feet[k], 'z', 'lifts the foot', 'lowers the foot')
    # The preview plays the starter code's own trot: diagonal legs together (front left with rear right), hip 15 degrees each way,
    # knee lifting 0 to 20 degrees only while that foot swings forward, 1.6 steps a second. The servos on the two sides are mirrored,
    # so the sign of each joint comes from what + does on it, as DIR does in the code.
    TROT = {'fl': 0.0, 'rr': 0.0, 'fr': 180.0, 'rl': 180.0}
    for k in fr:
        jh = next(x for x in B.joints if x['id'] == 'hip_' + k); jk = next(x for x in B.joints if x['id'] == 'knee_' + k)
        jh['amp'], jh['phase'], jh['hz'] = 15.0, TROT[k] + (0.0 if jh['plus'].endswith('forward') else 180.0), 1.6
        jk['amp'], jk['phase'], jk['wave'], jk['hz'] = (20.0 if jk['plus'].startswith('lifts') else -20.0), TROT[k] + 90.0, 'half', 1.6
    B.feet = [{'p': [float(v) for v in feet[k]], 'chain': list(fr[k]['ch2'])} for k in fr]
    out = {'feet': feet, 'knees': {k: fr[k]['K'] for k in fr}, 'payload': payload, 'ground': ground, 'carry': carry, 'servos': n_horn}
    if grip:
        out.update({'grip_axis': SG, 'jaw_mid': jaw})
    return out


GRIP_HALF = 27.5      # the jaw swings this far each way from where it is built: closed at one end, wide open at the other
GRIP_ON_TEXT = ('With the gripper servo at 90 degrees, press the jaw\'s horn onto the shaft so the jaws stand half open: about %d mm between their tips. ' + TEETH + ' '
                'Fix it with the horn\'s centre screw. Then find the closed angle: with SETUP still True, change GRIP_TEST in the code two degrees at a time '
                '(start with minus; if the jaws open, go the other way) until the jaws almost touch, with a gap as thin as a sheet of card. Write that number in as GRIP_CLOSED and never drive the servo past it. '
                'To hold an object, close only until the jaws touch it and two or three degrees more. A servo that hums while holding is pushing against a stop: open it a little, or it overheats.')


def gripper_parts(spec, B):
    fl = float(spec.get('finger_mm', 55))
    return B.part_def('gripper_base', P.gripper_base(B.sv, B.clr, fl)), B.part_def('finger', P.finger(fl, B.clr)), fl


def design_gripper(spec, B):
    sv = B.sv
    names = spec.get('names') or {}
    gb, _, fl = gripper_parts(spec, B)
    S = gb['servos']['grip']
    ch = B.joint('grip', names.get('grip', 'Gripper'), S, -GRIP_HALF, GRIP_HALF, [], (GRIP_HALF - 0.5, 0.0))
    H = P.horn_frame(S, sv, GRIP_HALF)
    ground = -sv['below'] - 1.0
    coupon_step(B, (-95.0, 0, ground + P.PLATE_T))
    B.step('Set the servo to its middle first', SETUP_TEXT % 'the servo moves to 90 degrees, the middle of its travel, and holds there.')
    demo_servo(B, ground)
    B.step('Lay the horn in the moving jaw', 'Take the single-arm horn from the servo bag, turn the moving jaw pocket-up and lay the horn in its pocket. ' + HORN_IN_TEXT)
    horned(B, 'jaw', 'finger', H, ch, 'finger', 'Moving jaw', 'grip', (0.0, -60.0, ground + 4.0))
    B.step('Turn the jaw over and screw the horn on', HORN_SCREW_TEXT)
    screwed(B, 'jaw', ground + HUB_Z)
    B.step('Drop the servo into the gripper body',
           'Feed the lead down through the slot, then the servo, shaft up, with the shaft at the jaw end. Fix it with its two mounting screws.')
    B.add('part', 'gripper', np.eye(4), [], 'gripper_base')
    B.servo('grip', S, [], 'Gripper servo')
    B.step('Press the moving jaw onto the servo', GRIP_ON_TEXT % round(fl * math.sin(math.radians(GRIP_HALF)))
           + ' Bolt the gripper to your build through the two M3 holes at its back.')
    B.home('jaw')
    B.centre(H, ch, of='Moving jaw')
    B.need('M3 x 16 mm screws and lock nuts', 2, 'M3 x 16mm machine screws nyloc nuts', 'Bolt the gripper to your build.')
    B.ready.append({'name': 'Robot gripper (claw) kit for a micro servo, acrylic or aluminium', 'buy': 'SG90 robot gripper claw kit', 'covers': 'Replaces both printed parts.'})
    plus_does(B, 'grip', ch, m.apply(H, (fl, 0, 0)), 'y', 'opens the jaws', 'closes the jaws')
    return {'grip_axis': S, 'jaw_mid': np.array((fl * 0.6, gb['jaw_y'], sv['horn_top'])), 'ground': ground, 'payload': 0.0}


def design_arm(spec, B):
    sv, clr = B.sv, B.clr
    la, lf = float(spec.get('upper_mm', 60)), float(spec.get('fore_mm', 55))
    names = spec.get('names') or {}
    base = B.part_def('arm_base', P.arm_base(sv, clr))
    # the mirror-image bracket: the arm then builds up towards the viewer's side, and the gripper's fixed jaw ends up underneath
    cox = B.part_def('shoulder_bracket', P.coxa(sv, clr, -1))
    ua = B.part_def('upper_arm', P.upper_arm(sv, clr, la))
    fa = B.part_def('forearm', P.forearm(clr, lf))
    gb, _, fl = gripper_parts(spec, B)
    foot = 40.0
    T = m.mat(None, (0, 0, foot + P.PLATE_T))
    S0 = T @ base['servos']['yaw']
    ch0 = B.joint('yaw', names.get('yaw', 'Base turn'), S0, -80, 80, [], (40.0, 0.0))
    H0 = P.horn_frame(S0, sv, 0)
    S1 = H0 @ cox['servos']['knee']
    ch1 = B.joint('shoulder', names.get('shoulder', 'Shoulder'), S1, -50, 50, ch0, (25.0, 90.0))
    H1 = P.horn_frame(S1, sv, pick_deg(S1, sv, (0, 0, 1)))
    S2 = H1 @ ua['servos']['elbow']
    ch2 = B.joint('elbow', names.get('elbow', 'Elbow'), S2, -50, 50, ch1, (25.0, 180.0))
    H2 = P.horn_frame(S2, sv, pick_deg(S2, sv, H0[:3, 0]))
    G = H2 @ m.mat(None, (lf - P.GRIP_TAB[0], 0, P.LINK_T - P.POCKET + P.PLATE_T))
    S3 = G @ gb['servos']['grip']
    ch3 = B.joint('grip', names.get('grip', 'Gripper'), S3, -GRIP_HALF, GRIP_HALF, ch2, (GRIP_HALF - 0.5, 270.0))
    H3 = P.horn_frame(S3, sv, GRIP_HALF)
    # how far down the shoulder and elbow may swing: the gripper must stay at least 6 mm above the board in every pose
    gd, fd = B.lib['gripper_base'], B.lib['finger']
    corners = lambda d: np.array([(x, y, z) for x in (d['lo'][0], d['hi'][0]) for y in (d['lo'][1], d['hi'][1]) for z in (d['lo'][2], d['hi'][2])])
    low_pts = [(ch2, m.apply(G, corners(gd))), (ch2, m.apply(S3, np.array([(x, y, z) for x in (-18.0, 7.0) for y in (-7.0, 7.0) for z in (-16.5, 15.0)])))]
    low_pts += [(ch3, m.apply(P.horn_frame(S3, sv, a), corners(fd))) for a in (-GRIP_HALF, GRIP_HALF)]

    def lowest(sl, el):
        z = 1e9
        for a in np.arange(sl, 50.01, 5.0):
            for b_ in np.arange(el, 50.01, 5.0):
                q = {'shoulder': float(a), 'elbow': float(b_)}
                z = min(z, min(float(m.apply(pose_matrix(B, ch, q), p)[:, 2].min()) for ch, p in low_pts))
        return z
    best = None
    for sl in range(-50, 1, 5):
        for el in range(-50, 1, 5):
            if lowest(sl, el) >= 6.0 and (best is None or sl + el < best[0] + best[1] or (sl + el == best[0] + best[1] and abs(sl - el) < abs(best[0] - best[1]))):
                best = (sl, el)
    sl, el = best or (0, 0)
    for j in B.joints:
        if j['id'] == 'shoulder':
            j['lo'], j['amp'] = sl, min(25.0, abs(sl) - 1 if sl else 10.0)
        if j['id'] == 'elbow':
            j['lo'], j['amp'] = el, min(25.0, abs(el) - 1 if el else 10.0)
    row, row2 = -105.0, -150.0                # where the parts lie on the table, in front of the board
    bt = 9.0                                   # the board's thickness; the table is under it
    gz = -bt

    coupon_step(B, (-110.0, 0, gz + P.PLATE_T))
    B.step('Set every servo to its middle first', SETUP_TEXT % 'all four servos move to 90 degrees, the middle of their travel, and hold there.')
    demo_servo(B, gz)
    B.step('Lay a horn in the shoulder bracket, the upper arm, the forearm and the moving jaw',
           'Take the single-arm horn from each of the four servo bags. Turn each of the four parts pocket-up and lay a horn in its pocket. ' + HORN_IN_TEXT)
    horned(B, 'g_br', 'shoulder_bracket', H0, ch0, 'shoulder_bracket', 'Shoulder bracket', 'yaw', (-70.0, row, gz + 22.5))
    horned(B, 'g_ua', 'upper_arm', H1, ch1, 'upper_arm', 'Upper arm', 'shoulder', (0.0, row, gz + 4.0))
    horned(B, 'g_fa', 'forearm', H2, ch2, 'forearm', 'Forearm', 'elbow', (-70.0, row2, gz + 4.0))
    horned(B, 'g_jaw', 'finger', H3, ch3, 'finger', 'Moving jaw', 'grip', (0.0, row2, gz + 4.0))
    B.step('Turn each part over and screw its horn on', HORN_SCREW_TEXT + ' The bracket now stands on its arm, wall up.')
    for g in ('g_br', 'g_ua', 'g_fa', 'g_jaw'):
        screwed(B, g, gz + HUB_Z)
    d0 = S0[:3, 0]
    yaw_end = ('long end of the board, where the arm will reach' if d0[0] > 0.7 else 'near short edge of the board' if d0[0] < -0.7 else 'middle of the base plate')
    B.step('Build the base on a board',
           'The arm reaches far past its base, so it must stand on a board or it tips over. Take a flat board about 200 x 160 mm and 9 to 12 mm thick (plywood, MDF or acrylic). '
           'Lay the printed base plate on the board, its middle 60 mm in from one short edge and half way across, and mark its four corner holes with a pencil (they form a 58 mm square). '
           'Drill the four marks with a 3.5 mm drill. A standoff is a metal post with a thread in each end: push four M3 x 16 mm screws up through the board from below into four M3 x 40 mm standoffs, '
           'then stick a rubber foot under each corner of the board so it does not rest on the screw heads. '
           'Set the base plate on the standoffs and fix it with four M3 x 8 mm screws. Feed the turning servo\'s lead (its cable) down through the slot, then the servo, shaft up, '
           'with its shaft at the end of the slot nearest the %s. Fix it with its two mounting screws.' % yaw_end)
    B.inst.append({'id': 'board', 'type': 'prop', 'part': None, 'M': m.mat(None, (BOARD[2], 0, -bt / 2)), 'chain': [], 'step': B.cur, 'until': None,
                   'label': 'Board, about 200 x 160 mm', 'on': None, 'grp': None, 'come': [0, 0, 0], 'size': [BOARD[0], BOARD[1], bt], 'solid': True})
    B.table = (BOARD[2], 0.0, -bt - 2.5)                       # the table top, under the board's rubber feet
    B.add('part', 'base', T, [], 'arm_base')
    for x, y in base['holes']:
        B.standoff((x, y, 0.0), foot)
        B.screw('m3', (x, y, foot + P.PLATE_T), (0, 0, -1), [], 3.0, 8.0)
        B.screw('m3', (x, y, -bt), (0, 0, 1), [], 3.0, 16.0)
    B.servo('yaw', S0, [], 'Turning servo')
    B.need('M3 x 40 mm standoffs (female-female)', 4, 'M3 x 40mm hex standoff female female', 'Lift the base plate so the turning servo hangs free and the arm can reach down in front.')
    B.need('M3 x 8 mm screws', 4, 'M3 x 8mm pan head machine screws', 'Fix the base plate to the standoffs.')
    B.need('M3 x 16 mm screws', 4, 'M3 x 16mm pan head machine screws', 'Up through the board into the standoffs.')
    B.need('Flat board, about 200 x 160 mm, 9 to 12 mm thick', 1, 'plywood board 200 x 160 x 9mm', 'The arm stands on it so it cannot tip. Plywood, MDF or acrylic. You also need a drill with a 3.5 mm bit.')
    B.need('Stick-on rubber feet, about 8 mm', 4, 'self adhesive rubber feet bumper 8mm', 'Under the board\'s corners: they lift it off the screw heads and stop it sliding.')
    B.step('Fit the shoulder and elbow servos',
           'Stand the bracket on its flat arm, as in the picture. Push the shoulder servo through the slot in its wall, lead (its cable) first, from the side of the wall that faces away from the flat arm, '
           'and turn it so its shaft is at the end of the slot farthest from the horn. '
           'Drop the elbow servo through the slot at the end of the upper arm, lead first, from the face where the two horn screw heads are, with its shaft at the tip of the upper arm. '
           'Fix each with its two mounting screws.' + EAR_WALL)
    B.bench('g_ua', (0.0, row, gz + sv['below'] - (P.LINK_T - P.POCKET) + 0.5))
    B.grp = 'g_br'
    B.servo('shoulder', S1, ch0, 'Shoulder servo')
    B.grp = 'g_ua'
    B.servo('elbow', S2, ch1, 'Elbow servo')
    B.grp = None
    B.step('Press the bracket, the upper arm and the forearm onto their servos',
           'With every servo at 90 degrees: press the bracket onto the turning servo, pointing forward. Press the upper arm onto the shoulder servo, pointing straight up. '
           'Press the forearm onto the elbow servo, pointing forward and level. ' + TEETH + ' Fix each with its horn\'s centre screw (the short one in the servo bag) through the round hole.')
    for g, H, ch, of in (('g_br', H0, ch0, 'Shoulder bracket'), ('g_ua', H1, ch1, 'Upper arm'), ('g_fa', H2, ch2, 'Forearm')):
        B.home(g)
        B.centre(H, ch, of=of)
    B.step('Bolt the gripper body to the forearm and fit its servo',
           'Lay the flat back end of the gripper body against the end of the forearm, as in the picture, its two holes over the forearm\'s two holes. '
           'Push two M3 x 16 mm screws through from the gripper\'s side and tighten an M3 lock nut on each from the forearm\'s side. '
           'Then drop the gripper servo through its slot, lead first, shaft at the jaw end, and fix it with its two mounting screws.')
    B.add('part', 'gripper', G, ch2, 'gripper_base')
    for x, y in fa['holes']:
        B.screw('m3', m.apply(G, (P.GRIP_TAB[0], y, 0)), -G[:3, 2], ch2, 3.0, 16.0)
    B.servo('grip', S3, ch2, 'Gripper servo')
    B.need('M3 x 16 mm screws', 2, 'M3 x 16mm pan head machine screws', 'Bolt the gripper to the forearm.')
    B.need('M3 lock nuts', 2, 'M3 nyloc lock nuts', 'They do not shake loose.')
    B.step('Press the moving jaw onto the gripper servo', GRIP_ON_TEXT % round(fl * math.sin(math.radians(GRIP_HALF))), focus=('g_jaw', 'gripper'))
    B.home('g_jaw')
    B.centre(H3, ch3, of='Moving jaw')
    B.step(TRIM_TITLE, TRIM_TEXT)
    B.ready.append({'name': 'Small acrylic robot arm kit for 4 micro servos (MeArm type)', 'buy': 'MeArm acrylic robot arm kit 4DOF SG90', 'covers': 'Replaces every printed part of this arm, with its own gripper.'})
    B.ready.append({'name': 'Robot gripper (claw) kit for a micro servo', 'buy': 'SG90 robot gripper claw kit', 'covers': 'Replaces only the printed gripper.'})
    payload = float(spec.get('payload_g', 20))
    jaw = m.apply(G, (fl * 0.6, gb['jaw_y'], sv['horn_top']))
    B.masses.append((payload, jaw, ch2))
    plus_does(B, 'yaw', ch2, jaw, 'y', 'turns the arm to the left', 'turns the arm to the right')
    plus_does(B, 'shoulder', ch2, jaw, 'x', 'leans the arm forward', 'leans the arm back')
    plus_does(B, 'elbow', ch2, jaw, 'z', 'raises the forearm', 'lowers the forearm')
    plus_does(B, 'grip', ch3, m.apply(H3, (fl, 0, 0)), G[:3, 1], 'opens the jaws', 'closes the jaws')     # the fixed jaw is on the gripper's -y side
    return {'payload': payload, 'jaw_mid': jaw, 'grip_axis': S3, 'ground': -bt, 'board_front': BOARD[2] + BOARD[0] / 2}


def design_joint(spec, B):
    """One servo in a bracket with one arm on its horn. The bracket bolts to a flat surface, or clamps onto a threaded rod
    between two nuts (the spine of a toy or puppet). "count" makes several, with arms of different lengths if wanted."""
    sv, clr = B.sv, B.clr
    names = spec.get('names') or {}
    mount, shaft, rod = str(spec.get('mount', 'plate')).lower(), str(spec.get('shaft', 'across')).lower(), float(spec.get('rod_mm', 6))
    links = spec.get('link_mm', 60)
    links = [float(x) for x in (links if isinstance(links, list) else [links])]
    count = int(spec.get('count', len(links)))
    if len(links) == 1:
        links = links * count
    ll = max(links)                                          # the picture and the checks use the longest arm
    arm_name = lambda L: 'arm_%d' % round(L)
    for L in sorted(set(links)):
        B.part_def(arm_name(L), P.leg(L, clr))
        B.nice[arm_name(L)], B.colors[arm_name(L)] = 'Arm, %d mm' % round(L), '#2f9e6b'
        B.mult[arm_name(L)] = links.count(L)
    on_rod = mount == 'rod'
    key = ('rod_bracket' if shaft == 'across' else 'rod_plate') if on_rod else 'servo_plate'
    pl = B.part_def(key, (P.rod_bracket(sv, clr, rod) if shaft == 'across' else P.rod_plate(sv, clr, rod)) if on_rod else P.servo_plate(sv, clr))
    B.mult[key] = count
    many = ' This build has %d of these joints: do each step %d times.' % (count, count) if count > 1 else ''
    if len(set(links)) > 1:
        many += ' The arms differ in length (%s mm): the picture shows the longest.' % ', '.join(str(round(L)) for L in links)
    if on_rod:
        h0 = ll + 45.0                                       # how high up the rod the bracket sits in the picture
        T = m.mat(None, (0, 0, h0 - pl['faces'][0])) if shaft == 'across' else m.mat(None, (-pl['rod'][0], 0, h0 + P.PLATE_T))
        ground = 0.0
    else:
        T, ground = np.eye(4), -sv['below'] - 1.0
    S = T @ pl['servos']['s']
    ch = B.joint('joint', names.get('joint', 'Joint'), S, -80, 80, [], (45.0, 0.0))
    # the arm's middle position: away from the rod when the shaft runs along it, level and away from the rod when across it
    H = P.horn_frame(S, sv, (180 if shaft == 'along' else 0) if on_rod else 0)
    bench_y = -55.0 if not on_rod else -70.0
    coupon_step(B, (-95.0, 0, ground + P.PLATE_T))
    B.steps[-1]['text'] += many
    B.step('Set the servo to its middle first', SETUP_TEXT % 'the servo moves to 90 degrees, the middle of its travel, and holds there.')
    demo_servo(B, ground)
    B.step('Lay the horn in the arm', 'Take the single-arm horn from the servo bag, turn the arm pocket-up and lay the horn in its pocket. ' + HORN_IN_TEXT)
    horned(B, 'arm', 'arm', H, ch, arm_name(ll), 'Arm', 'joint', (-10.0, bench_y, ground + 4.0))
    B.step('Turn the arm over and screw the horn on', HORN_SCREW_TEXT)
    screwed(B, 'arm', ground + HUB_Z)
    if not on_rod:
        B.step('Drop the servo into the bracket', 'Feed the lead down through the slot, then the servo, shaft up. Fix it with its two mounting screws. '
               'Bolt the bracket to your build through its four M3 holes.')
        B.add('part', 'bracket', np.eye(4), [], 'servo_plate')
        B.servo('joint', S, [], 'Servo')
        B.need('M3 x 10 mm screws and nuts', 4, 'M3 x 10mm machine screws and nuts', 'Bolt the bracket to your build.')
        B.ready.append({'name': 'Micro servo mounting bracket (plastic or aluminium)', 'buy': 'SG90 servo mount bracket holder', 'covers': 'Replaces the printed servo bracket. The printed arm is still needed.'})
    else:
        nut_h, wash = 5.0, 1.2
        f0, f1 = pl['faces']
        z_lo = float(T[2, 3]) + f0                           # the bracket's lower face on the rod
        z_hi = float(T[2, 3]) + f1
        B.step('Fit the servo in its bracket',
               ('Stand the bracket on its flat arm. Push the servo through the slot in the wall from the outside, lead first, with its shaft at the end away from the round hole. '
                if shaft == 'across' else 'Feed the lead down through the slot, then the servo, shaft up, with its shaft at the end nearer the round hole. ')
               + 'Its ears rest on the bracket. Fix it with its two mounting screws.')
        B.grp = B.group('br', T)
        # on the table the bracket is turned so the outside of its wall, where the servo goes in, faces the viewer
        B.bench('br', (-95.0 + (38.8 if shaft == 'across' else 0.0), bench_y, ground + (-f0 if shaft == 'across' else sv['below'] + 1.0)), turn=180.0 if shaft == 'across' else 0.0)
        B.add('part', 'bracket', T, [], key, 'Rod bracket')
        B.servo('joint', S, [], 'Servo')
        B.grp = None
        B.step('Clamp the bracket on the threaded rod',
               'The spine of the build is an M%d threaded rod, fixed upright (see the Build guide). Spin one nut down the rod to the height of the part this servo moves and drop a washer on it. '
               'Slide the bracket on, the rod through its round hole, then a second washer and a second nut. Turn the bracket so the servo\'s shaft lines up with the hinge of the part it moves, '
               'then tighten the two nuts against each other with two spanners. Nothing here is glued or tied: to move the bracket, loosen the nuts.' % round(rod), focus=('br',))
        B.fast.append({'kind': 'rod', 'pos': [0.0, 0.0, 0.0], 'dir': [0.0, 0.0, 1.0], 'chain': [], 'd': rod, 'len': z_hi + 50.0, 'step': B.cur, 'grp': None, 'of': ''})
        for z, up in ((z_lo - wash, -1), (z_hi + wash, 1)):
            B.fast.append({'kind': 'nut', 'pos': [0.0, 0.0, z if up > 0 else z - nut_h], 'dir': [0.0, 0.0, 1.0], 'chain': [], 'd': rod, 'len': nut_h, 'step': B.cur, 'grp': None, 'of': ''})
        B.home('br')
        B.inst.append({'id': 'table', 'type': 'prop', 'part': None, 'M': m.mat(None, (0, 0, -3.0)), 'chain': [], 'step': B.cur, 'until': None,
                       'label': 'The build\'s base', 'on': None, 'grp': None, 'come': [0, 0, 0], 'size': [90.0, 70.0, 6.0]})
        B.need('M%d nuts' % round(rod), 2, 'M%d hex nuts' % round(rod), 'Clamp each bracket on the rod, one below and one above.')
        B.need('M%d washers' % round(rod), 2, 'M%d flat washers' % round(rod), 'One under each nut.')
        B.ready.append({'name': 'Aluminium micro servo bracket', 'buy': 'SG90 MG90S aluminium servo bracket',
                        'covers': 'Replaces the printed rod bracket: drill a %g mm hole in its flat tab and clamp it between the same two nuts. The printed arm is still needed.' % (rod + 0.5)})
    B.step('Press the arm onto the servo', 'With the servo at 90 degrees, press the arm\'s horn onto the shaft, pointing where the middle of its swing should be. ' + TEETH
           + ' Fix it with the horn\'s centre screw. ' + TRIM_TEXT.replace('every joint', 'the arm') + (' The arm reaches into the part it moves (a beak, a jaw, a wing, a lid) and carries it directly.' if on_rod else ''))
    B.home('arm')
    B.centre(H, ch, of='Arm')
    for v in B.hw.values():
        v['n'] *= count
    if on_rod:
        B.need('M%d threaded rod, 300 mm' % round(rod), 1, 'M%d threaded rod 300mm' % round(rod), 'The spine every bracket clamps onto. Steel or stainless.')
        B.need('M%d nuts' % round(rod), 2, None, '')
        B.need('M%d washers, large' % round(rod), 2, 'M%d penny washers 20mm' % round(rod), 'Either side of the base the rod stands in.')
    payload = float(spec.get('payload_g', 0))
    if payload:
        B.masses.append((payload, m.apply(H, (ll, 0, 0)), ch))
    B.joints[0]['plus'] = 'turns the arm counter-clockwise, seen from the horn side'
    return {'payload': payload, 'ground': ground}


WANT = {'up': (0, 0, 1), 'down': (0, 0, -1), 'forward': (0, 1, 0), 'back': (0, -1, 0), 'left': (-1, 0, 0), 'right': (1, 0, 0)}
PART_WORD = {'bracket': 'bracket', 'arm': 'arm', 'link': 'link', 'platform': 'platform'}


def design_custom(spec, B):
    """Any build made from the checked blocks: a base plate with servos wherever asked, and on each servo a chain of
    brackets (next servo's shaft across), arms (next servo's shaft parallel), and a link or a platform at the end."""
    sv, clr = B.sv, B.clr
    pl = spec.get('plate') or {}
    w, l = float(pl.get('w_mm', 90)), float(pl.get('l_mm', 120))
    stands = str(spec.get('stands', 'fixed')).lower()
    chains = spec['chains']
    use_deck = bool(spec.get('deck', stands == 'legs'))
    posts = [tuple(float(v) for v in q) for q in (spec.get('posts') or auto_posts(spec))] if use_deck else []
    slots, dflt = [], chain_defaults(spec)
    for n, c in enumerate(chains):
        x, y = (float(v) for v in c['at'])
        slots.append(('s%d' % n, x, y, float(c.get('shaft_to', dflt[n][0]))))
    bp = B.part_def('base_plate', P.plate(sv, clr, w, l, slots, posts, corners=(stands != 'legs'), lead_hole=use_deck))
    B.nice['base_plate'], B.colors['base_plate'] = 'Base plate', '#3b82d6'
    if use_deck:
        B.part_def('deck', P.deck(deck_size(spec, (w, l)), posts))
    auto_names = ['Chain %d' % (i + 1) for i in range(len(chains))]
    if stands == 'legs':                                    # legs get their place as a name: Front left leg, Middle right leg
        for sgn, word in ((-1, 'left'), (1, 'right')):
            row = sorted([i for i, c in enumerate(chains) if (float(c['at'][0]) >= 0) == (sgn > 0)], key=lambda i: -float(chains[i]['at'][1]))
            places = {1: ['Middle'], 2: ['Front', 'Rear'], 3: ['Front', 'Middle', 'Rear'], 4: ['Front', 'Second', 'Third', 'Rear']}.get(len(row))
            for r, i in enumerate(row):
                auto_names[i] = '%s %s leg' % (places[r], word) if places else '%s leg %d' % (word.capitalize(), r + 1)
    palette = {'bracket': '#e07a2f', 'arm': '#d9a019', 'link': '#2f9e6b', 'platform': '#8b5cf6'}
    built = []                                              # every moving part: dict(level, gid, iid, part, label, H, chain, servo_id, kind, next servo)
    tips, feet, n_servo, foot_low = {}, {}, 0, []
    for n, c in enumerate(chains):
        cid = str(c.get('id') or 'c%d' % (n + 1))
        cname = str(c.get('name') or auto_names[n])
        S = bp['servos']['s%d' % n]
        x0, y0 = float(c['at'][0]), float(c['at'][1])
        radial = np.array([x0, y0, 0.0]) / max(1e-6, math.hypot(x0, y0)) if (abs(x0) + abs(y0)) > 1 else np.array([S[0, 0], S[1, 0], 0.0])
        side = np.array([1.0 if x0 >= 0 else -1.0, 0.0, 0.0])              # straight out sideways, whatever the corner
        chain, parts, ahead = [], c['parts'], radial
        for k, pt in enumerate(parts):
            typ = pt['type']
            jid = '%s_%d' % (cid, k + 1)
            sid = jid
            lo, hi = pt.get('range') or (-45, 45)
            label = str(pt.get('name') or ('%s %s' % (cname, PART_WORD[typ]) + (' %d' % (k + 1) if sum(1 for q in parts if q['type'] == typ) > 1 else '')))
            leg_word = (['hip', 'knee'] if len(parts) == 2 else ['hip', 'thigh', 'knee'])[k] if stands == 'legs' and len(parts) > 1 and cname.endswith(' leg') else None
            jname = str(pt.get('joint') or ('%s %s' % (cname[:-4], leg_word) if leg_word else '%s joint %d' % (cname, k + 1)))
            servo_label = jname + ' servo'
            chj = B.joint(jid, jname, S, float(lo), float(hi), chain, (min(20.0, (float(hi) - float(lo)) / 2), 90.0 * k + 180.0 * (n % 2)))
            point = pt.get('point')
            if point is None:
                point = dflt[n][1] if k == 0 else 'ahead' if parts[k - 1]['type'] == 'arm' else ('down-ahead' if stands == 'legs' else 'up')
            if isinstance(point, (int, float)):
                H = P.horn_frame(S, sv, float(point))
            else:
                want = {'out': radial, 'side': side, 'splay': np.array([0.7071 * side[0], 0.7071 * (1.0 if y0 >= 0 else -1.0), 0.0]), 'down-out': 0.42 * radial + np.array([0, 0, -0.91]), 'down-side': 0.42 * side + np.array([0, 0, -0.91]),
                        'up-out': 0.5 * radial + np.array([0, 0, 0.87]), 'ahead': ahead, 'down-ahead': 0.34 * ahead + np.array([0, 0, -0.94])}.get(point)
                want = np.asarray(WANT[point], float) if want is None else want
                H = P.horn_frame(S, sv, max(range(0, 360), key=lambda d: float(P.horn_frame(S, sv, d)[:3, 0] @ want)))
            flat = np.array([H[0, 0], H[1, 0], 0.0])
            if np.linalg.norm(flat) > 0.3:
                ahead = flat / np.linalg.norm(flat)             # the way this part points, seen from above: the next part carries on that way
            nxt = None
            if typ == 'bracket':
                if 'hand' in pt:
                    hand = 1 if int(pt['hand']) > 0 else -1
                elif stands == 'legs':                          # the mirror image that puts the next servo towards the nearer end of the body, away from its neighbours
                    far = {hd: abs(float((H @ P.coxa(sv, clr, hd)['servos']['knee'])[1, 3])) for hd in (1, -1)}
                    hand = 1 if far[1] >= far[-1] - 1e-6 else -1
                else:
                    hand = 1
                key = 'bracket_a' if hand > 0 else 'bracket_b'
                d = B.part_def(key, P.coxa(sv, clr, hand))
                B.nice[key] = 'Bracket A' if hand > 0 else 'Bracket B (mirror of A)'
                nxt = H @ d['servos']['knee']
            elif typ == 'arm':
                L = float(pt.get('len_mm', 60))
                key = 'arm_%d' % round(L)
                d = B.part_def(key, P.upper_arm(sv, clr, L))
                B.nice[key] = 'Arm with a servo slot, %d mm' % round(L)
                nxt = H @ d['servos']['elbow']
            elif typ == 'link':
                L = float(pt.get('len_mm', 60))
                key = 'link_%d' % round(L)
                d = B.part_def(key, P.leg(L, clr))
                B.nice[key] = 'Link, %d mm' % round(L)
                tips[cid] = (m.apply(H, (L, 0, 0)), chj)
                if stands == 'legs' and pt.get('foot', True):
                    feet[cid] = m.apply(H, (L, 0, 0))
                    foot_low.append(float(feet[cid][2]) - 7.5 * abs(float(H[2, 0])) - 2.5 * math.sqrt(max(0.0, 1 - float(H[2, 0]) ** 2)))   # the rounded end of the link
            else:
                L, W = float(pt.get('len_mm', 50)), float(pt.get('w_mm', 30))
                key = 'platform_%dx%d' % (round(L), round(W))
                d = B.part_def(key, P.platform(clr, L, W))
                B.nice[key] = 'Platform, %d x %d mm' % (round(L), round(W))
                tips[cid] = (m.apply(H, (L * 0.6, 0, 6.0)), chj)
            B.colors[key] = palette[typ]
            if typ == 'bracket':
                label += ' (Bracket %s)' % ('A' if key == 'bracket_a' else 'B')
            built.append({'level': k, 'gid': 'g_' + jid, 'iid': 'p_' + jid, 'part': key, 'label': label, 'H': H, 'chain': chj, 'sid': sid, 'typ': typ,
                          'S': S, 'servo_label': servo_label, 'nxt': nxt, 'cid': cid, 'cname': cname, 'load': float(pt.get('load_g', 0)), 'hand': pt.get('hand', 1)})
            n_servo += 1
            chain, S = chj, nxt
    ground = (min(foot_low) - 0.2) if foot_low else -(P.PLATE_T + 25.0)
    if stands == 'legs' and not feet:
        ground = -sv['below'] - 30.0

    # ---- the steps
    count_word = lambda k: ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'][k] if k <= 12 else str(k)
    first = built[0]['cid']
    focus = tuple(b['gid'] for b in built if b['cid'] == first)
    many = len(chains) > 1
    close = (' The view shows the parts of the %s close up: the others are done the same way. Zoom out to see them all.' % built[0]['cname'].lower()) if many else ''
    coupon_step(B, (-w / 2 - 70.0, 0, ground + P.PLATE_T))
    B.step('Set every servo to its middle first', SETUP_TEXT % ('%s to 90 degrees, the middle of %s travel, and hold%s there.' % (
               ('all %s servos move' % count_word(n_servo)) if n_servo > 2 else 'both servos move' if n_servo == 2 else 'the servo moves', 'their' if n_servo > 1 else 'its', '' if n_servo > 1 else 's'))
           + ((' Before you unplug them, write on each plug which joint it is for (a strip of masking tape and a pen, or a paint marker): with %s identical servos the plugs are easy to mix up later. '
               'From here on, the servo named in a step is the one with that name on its plug.' % count_word(n_servo)) if n_servo > 2 else ''))
    demo_servo(B, ground)
    B.step('Lay a horn in every moving part',
           'Take the single-arm horn from each servo bag: %s in all. Set every part down as in the picture, with its pocket (the shallow recess shaped like the horn) facing up, and lay a horn in it. A bracket stands on the edge of its wall for this; hold it or lean it against something. ' % count_word(n_servo)
           + ('Brackets A and B are mirror images: the labels say which one each joint takes. ' if 'bracket_b' in B.lib and 'bracket_a' in B.lib else '')
           + HORN_IN_TEXT + close, focus=focus if many else None)
    col = {}
    for b in built:
        n = col.setdefault(b['level'], 0)
        col[b['level']] += 1
        x = (n - (sum(1 for q in built if q['level'] == b['level']) - 1) / 2) * 66.0
        y = -(l / 2 + 80.0) - 70.0 * b['level']
        if b['typ'] == 'bracket':
            a_side = b['part'] == 'bracket_a'
            horned(B, b['gid'], b['iid'], b['H'], b['chain'], b['part'], b['label'], b['sid'], (x + (18.8 if a_side else -20.0), y, ground + 22.5), turn=180.0 if a_side else 0.0)
        else:
            horned(B, b['gid'], b['iid'], b['H'], b['chain'], b['part'], b['label'], b['sid'], (x, y + 30.0, ground + 4.0), turn=-90.0)
    B.step('Turn each part over and screw its horn on', HORN_SCREW_TEXT + close, focus=focus if many else None)
    for b in built:
        screwed(B, b['gid'], ground + HUB_Z)
    base = [b for b in built if b['level'] == 0]
    if stands == 'legs':
        B.step('Drop the servos into the base plate',
               'Rest the base plate on a small box so the servos can hang free. Feed each servo\'s lead (its cable) down through its slot, then the servo, shaft up, '
               'with the shaft at the end of the slot the picture shows. The ears are the two flat tabs with a hole at each end of the servo: they rest on the plate. '
               'Fix each servo with the two mounting screws from its bag, through the ears into the small holes.')
        B.add('part', 'base', np.eye(4), [], 'base_plate')
        B.inst.append({'id': 'stand', 'type': 'prop', 'part': None, 'M': m.mat(None, (0, 0, (ground - P.PLATE_T) / 2)), 'chain': [], 'step': B.cur, 'until': None,
                       'label': 'A box to rest it on', 'on': None, 'grp': None, 'come': [0, 0, 0], 'size': [min(40.0, w * 0.45), min(44.0, l * 0.35), -P.PLATE_T - ground]})
    else:
        B.step('Stand the base plate on its posts and drop the servos in',
               'A standoff is a metal post with a thread in each end. Fix an M3 x 25 mm standoff under each corner hole of the base plate with an M3 x 8 mm screw from above. '
               'The plate now stands clear of the table, so the servos can hang below it; later, bolt the four standoffs to your build or to a board with four more M3 screws from below. '
               'Feed each servo\'s lead (its cable) down through its slot, then the servo, shaft up, with the shaft at the end of the slot the picture shows. '
               'Its ears (the two flat tabs with a hole) rest on the plate. Fix each servo with its two mounting screws.')
        B.add('part', 'base', np.eye(4), [], 'base_plate')
        for x, y in bp['feet']:
            B.standoff((x, y, -P.PLATE_T - 25.0), 25.0)
            B.screw('m3', (x, y, 0.0), (0, 0, -1), [], 3.0, 8.0)
        B.need('M3 x 25 mm standoffs (female-female)', 4, 'M3 x 25mm hex standoff female female', 'The base plate stands on them, so the servos hang free underneath.')
        B.need('M3 x 8 mm screws', 8, 'M3 x 8mm pan head machine screws', 'Fix the standoffs to the base plate, and to whatever the build stands on.')
        B.inst.append({'id': 'table', 'type': 'prop', 'part': None, 'M': m.mat(None, (0, 0, ground - 3.0)), 'chain': [], 'step': B.cur, 'until': None,
                       'label': 'Your build, or a board', 'on': None, 'grp': None, 'come': [0, 0, 0], 'size': [w + 40.0, l + 40.0, 6.0]})
        B.table = (0.0, 0.0, ground)
    for b in base:
        B.servo(b['sid'], b['S'], [], b['servo_label'])
    carriers = [b for b in built if b['nxt'] is not None]
    after = {id(b): built[i + 1] for i, b in enumerate(built) if b['nxt'] is not None}
    if carriers:
        has_br, has_arm = any(b['typ'] == 'bracket' for b in carriers), any(b['typ'] == 'arm' for b in carriers)
        B.step('Fit a servo into each bracket and arm',
               ('Stand each bracket on its flat arm, as in the picture. Push a servo through the slot in its wall, lead first, from the side of the wall that faces away from the flat arm, '
                'and turn it so its shaft is at the end of the slot farthest from the horn. ' if has_br else '')
               + ('Drop a servo through the slot at the end of each arm, lead first, from the face where the two horn screw heads are, with its shaft at the tip of the arm. ' if has_arm else '')
               + 'The ears rest on the part. Fix each servo with its two mounting screws.' + (EAR_WALL if has_br else '') + close, focus=tuple(b['gid'] for b in carriers if b['cid'] == first) if many else None)
        for b in carriers:
            nb = after[id(b)]
            if b['typ'] == 'arm':
                pos, turn = B.groups[b['gid']]['spot'][0], B.groups[b['gid']]['spot'][1]
                B.bench(b['gid'], (pos[0], pos[1], ground + sv['below'] - (P.LINK_T - P.POCKET) + 0.5), turn=turn)
            B.grp = b['gid']
            B.servo(nb['sid'], b['nxt'], b['chain'], nb['servo_label'])
            B.grp = None
    for lvl in sorted({b['level'] for b in built}):
        group = [b for b in built if b['level'] == lvl]
        kinds = sorted({PART_WORD[b['typ']] + 's' for b in group})
        on = 'the servos in the base plate' if lvl == 0 else 'the servos fitted in the last step' if lvl == 1 else 'the next servos'
        B.step('Press the %s onto %s' % (' and '.join(kinds), on) if lvl == 0 else 'Press the next parts on: %s' % ' and '.join(kinds),
               'With every servo still at 90 degrees, press each part\'s horn onto its servo\'s shaft so the part points as in the picture. ' + TEETH
               + ' Fix each with its horn\'s centre screw (the short one in the servo bag), through the round hole in the part.')
        for b in group:
            B.home(b['gid'])
            B.centre(b['H'], b['chain'], of=b['label'])
    top = 40.0
    if use_deck:
        if stands == 'legs':
            next(i for i in B.inst if i['id'] == 'stand')['until'] = len(B.steps)
        B.step('Add the standoffs and the deck',
               'A standoff is a metal post with a thread in each end. ' + ('Lift the build off its box: push' if stands == 'legs' else 'Push')
               + ' an M3 x 8 mm screw up through each of the four round holes near the middle of the base plate from below and screw an M3 x 40 mm standoff onto it from above. '
               '(The picture shows it from above; those four screw heads are underneath.) Feed the leads of the servos in the base plate up through the square hole in its middle, '
               'then through the hole in the deck plate; the leads of the servos out on the legs come up past the edge of the deck. '
               'Set the deck plate on the standoffs and fix it with four more M3 x 8 mm screws. Leave each lead a loose loop where it crosses a joint, so the joint can swing freely.')
        for x, y in posts:
            B.standoff((x, y, 0.0), top)
            B.screw('m3', (x, y, -P.PLATE_T), (0, 0, 1), [], 3.0, 8.0)
            B.screw('m3', (x, y, top + 3.0), (0, 0, -1), [], 3.0, 8.0)
        B.add('part', 'deck', m.mat(None, (0, 0, top)), [], 'deck')
        B.inst[-1]['come'] = [0.0, 0.0, 30.0]
        B.need('M3 x 40 mm standoffs (female-female)', 4, 'M3 x 40mm hex standoff female female', 'Carry the deck above the moving parts.')
        B.need('M3 x 8 mm screws', 8, 'M3 x 8mm pan head machine screws', 'Fix the deck\'s standoffs to the base plate and the deck.')
        B.step('Mount the electronics on the deck',
               'Fix the board, the servo driver and the battery on the deck as the Wiring tab shows (they are not drawn here): boards with M3 x 10 mm screws and nuts through the deck\'s holes, '
               'the battery strapped down with two cable ties through the deck\'s slots, heaviest part in the middle. Plug each servo lead in as the Wiring tab shows.'
               + (' Push a 15 mm piece of 16 mm heat-shrink tubing over each foot and shrink it with a hair dryer or a lighter held well below it, for grip.' if feet else ''))
        B.need('Cable ties, 2.5 mm wide', 4, 'cable ties 2.5mm x 100mm', 'Strap the battery to the deck and tidy the servo leads.')
        B.need('M3 x 10 mm screws with nuts', 8, 'M3 x 10mm pan head machine screws with nuts', 'Fix the board and the servo driver to the deck.')
        if feet:
            B.need('Heat-shrink tubing, 16 mm across before shrinking', 1, 'heat shrink tubing 16mm', 'A short piece shrunk over each foot (15 x 5 mm), for grip.')
    B.step(TRIM_TITLE, ('Hold the build off the table. ' if stands == 'legs' else '') + TRIM_TEXT
           + (' (For a horn under the deck, undo the deck\'s four top screws and lift the deck aside with its wiring still on it.)' if use_deck else '')
           + (' Set it down: it should stand level on all its feet.' if feet else ''))
    B.ready.append({'name': 'Micro servo brackets, aluminium or acrylic', 'buy': 'SG90 MG90S servo bracket mount', 'covers': 'Each replaces one printed bracket. The printed links, arms and plates are still needed.'})
    payload = float(spec.get('payload_g', 0))
    if payload:
        B.masses.append((payload, (0, 0, (top + 15.0) if use_deck else 10.0), []))
    for b in built:
        if b['load'] and b['cid'] in tips:
            B.masses.append((b['load'], tips[b['cid']][0], b['chain']))
    for b in built:                                         # what a bigger angle does to the end of its chain, for the code
        tip, tch = tips.get(b['cid'], (m.apply(b['H'], (40.0, 0, 0)), b['chain']))
        d = m.apply(pose_matrix(B, tch, {b['chain'][-1]: 5.0}), tip) - tip
        ax = int(np.argmax(np.abs(d)))
        j = next(q for q in B.joints if q['id'] == b['chain'][-1])
        j['plus'] = (('moves the tip to the right', 'moves the tip to the left'), ('swings the tip forward', 'swings the tip back'), ('lifts the tip', 'lowers the tip'))[ax][0 if d[ax] > 0 else 1]
        half0 = (j['hi'] - j['lo']) / 2
        if abs(float(j['dir'][2])) > 0.7:
            spin = float(j['dir'][2])                           # seen from above, a positive turn about an upward axis is anticlockwise
            j['plus'] = 'turns it anticlockwise, seen from above' if spin > 0 else 'turns it clockwise, seen from above'
        elif abs(d[2]) >= 0.5 * max(abs(d[0]), abs(d[1])):
            j['plus'] = 'lifts its tip' if d[2] > 0 else 'lowers its tip'
        else:
            hx = int(np.argmax(np.abs(d[:2])))
            j['plus'] = (('tilts it to the right', 'tilts it to the left'), ('tilts it forward', 'tilts it back'))[hx][0 if d[hx] > 0 else 1]
        j['amp'] = half0 * 0.85
        if b['cid'] in feet:                                # a leg: say what the foot does, and play a walking pattern
            ci = [c2 for c2 in range(len(chains)) if str(chains[c2].get('id') or 'c%d' % (c2 + 1)) == b['cid']][0]
            x0c, y0c = float(chains[ci]['at'][0]), float(chains[ci]['at'][1])
            row = sorted({round(float(c2['at'][1])) for c2 in chains if (float(c2['at'][0]) >= 0) == (x0c >= 0)}, reverse=True).index(round(y0c))
            group = 180.0 * ((row + (1 if x0c >= 0 else 0)) % 2)          # neighbours and opposite legs step in turn, as walkers do
            half = (j['hi'] - j['lo']) / 2
            if abs(float(j['dir'][2])) > 0.7:
                j['plus'] = 'swings the foot forward' if d[1] > 0 else 'swings the foot back'
                j['amp'], j['phase'] = min(half, 18.0), group + (0.0 if d[1] > 0 else 180.0)
            else:
                j['plus'] = 'lifts the foot' if d[2] > 0 else 'lowers the foot'
                last = b['typ'] in ('link', 'platform')
                j['amp'], j['phase'] = min(half, 14.0 if (last and b['level'] == 1) or not last else 6.0), group + 90.0 + (0.0 if d[2] > 0 else 180.0)
    B.feet = [{'p': [float(v) for v in p], 'chain': list(tips[c][1])} for c, p in feet.items()]
    return {'payload': payload, 'ground': ground, 'feet': feet, 'stands': stands, 'servos': n_servo, 'loads': sum(b['load'] for b in built)}


def motion_keys(spec, B, kind):
    """What the finished view plays: the spec's own "motion" (written to match the starter code), else a task-like default:
    an arm picks something up on its left and puts it down on its right, a gripper opens, closes and holds. Others keep the sweep."""
    J = {j['id']: j for j in B.joints}
    mo = spec.get('motion')
    if mo is not None:
        if not isinstance(mo, dict) or not isinstance(mo.get('keys'), dict) or not mo['keys']:
            return None, '"motion" must be {"period": seconds, "keys": {"joint id": [[seconds, degrees], ...]}}.'
        per = mo.get('period')
        if not isinstance(per, (int, float)) or not 1 <= per <= 60:
            return None, '"motion.period" must be the length of one cycle in seconds (1 to 60).'
        for jid, ks in mo['keys'].items():
            if jid not in J:
                return None, '"motion.keys" names "%s", but the joints are: %s.' % (jid, ', '.join(J))
            if not isinstance(ks, list) or len(ks) < 2 or any(not isinstance(k, list) or len(k) != 2 or not all(isinstance(v, (int, float)) for v in k) for k in ks):
                return None, '"motion.keys.%s" must be a list of at least two [seconds, degrees] pairs.' % jid
            if any(not 0 <= k[0] <= per for k in ks) or [k[0] for k in ks] != sorted(k[0] for k in ks):
                return None, '"motion.keys.%s": the seconds must go up, from 0 to the period (%s).' % (jid, per)
            bad = [k[1] for k in ks if not J[jid]['lo'] <= k[1] <= J[jid]['hi']]
            if bad:
                return None, '"motion.keys.%s" asks for %s degrees, outside the range checked for that joint (%s to %s).' % (jid, bad[0], J[jid]['lo'], J[jid]['hi'])
        return {'period': float(per), 'keys': mo['keys']}, None
    def sg(jid, word):
        return 1.0 if word in str(J[jid].get('plus', '')) else -1.0
    def clamp(jid, v):
        return max(J[jid]['lo'], min(J[jid]['hi'], v))
    if kind == 'arm' and all(k in J for k in ('yaw', 'elbow', 'grip')):
        yl, el, op = sg('yaw', 'left'), sg('elbow', 'raises'), sg('grip', 'opens')
        o, c = clamp('grip', 22 * op), clamp('grip', -22 * op)
        keys = {'yaw': [[0, 0], [1.2, clamp('yaw', 45 * yl)], [3.0, clamp('yaw', 45 * yl)], [4.4, clamp('yaw', -45 * yl)], [6.0, clamp('yaw', -45 * yl)], [7.2, 0], [8, 0]],
                'elbow': [[0, 0], [1.2, 0], [1.8, clamp('elbow', -30 * el)], [2.6, clamp('elbow', -30 * el)], [3.2, clamp('elbow', 15 * el)], [4.4, clamp('elbow', 15 * el)],
                          [5.0, clamp('elbow', -30 * el)], [5.8, clamp('elbow', -30 * el)], [6.4, 0], [8, 0]],
                'grip': [[0, o], [2.0, o], [2.5, c], [5.2, c], [5.6, o], [8, o]]}
        if 'shoulder' in J:
            keys['shoulder'] = [[0, clamp('shoulder', 0)], [8, clamp('shoulder', 0)]]
        return {'period': 8.0, 'keys': keys}, None
    if kind == 'gripper' and 'grip' in J:
        op = sg('grip', 'opens'); o, c = clamp('grip', 24 * op), clamp('grip', -20 * op)
        return {'period': 4.0, 'keys': {'grip': [[0, o], [1.0, o], [1.5, c], [3.0, c], [3.5, o], [4, o]]}}, None
    return None, None


DESIGNS = {'walker4': design_walker4, 'arm': design_arm, 'gripper': design_gripper, 'joint': design_joint, 'custom': design_custom}


# ------------------------------------------------------------------ poses and checks
def pose_matrix(B, chain, q):
    M = np.eye(4)
    by = {j['id']: j for j in B.joints}
    for jid in chain:
        j = by[jid]
        M = M @ m.rot_about(j['origin'], j['dir'], q.get(jid, 0.0))
    return M


def surface_points(f, lo, hi, n=1800, h=0.7):
    v, fa = m.mesh(f, lo, hi, h, simplify=False)
    rng = np.random.default_rng(1)
    return v[rng.choice(len(v), size=min(n, len(v)), replace=False)]


POSTS = {'standoff': 'A standoff', 'rod': 'The threaded rod', 'nut': 'A nut on the rod'}
SCREW_NAME = {'ear': 'A mounting screw of', 'horn': 'A horn screw of', 'centre': 'The horn centre screw of', 'm3': 'An M3 screw'}


def screw_points(f):
    """Points on one screw, in the build's frame: (on and around its head, along its shaft)."""
    z = np.asarray(f['dir'], float)
    z = z / np.linalg.norm(z)
    x = np.cross(z, (0.0, 0.0, 1.0) if abs(z[2]) < 0.9 else (1.0, 0.0, 0.0))
    x = x / np.linalg.norm(x)
    y = np.cross(z, x)
    o, d = np.asarray(f['pos'], float), float(f['d'])
    ring = [(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    head = [o + z * t + (x * c + y * s_) * (0.95 * d) for t in (-0.6 * d, -0.3 * d) for c, s_ in ring] + [o - z * 0.6 * d]
    shaft = [o + z * t + (x * c + y * s_) * (d / 2) for t in np.arange(0.4, f['len'] + 0.01, 0.8) for c, s_ in ring[::2]] + [o + z * f['len']]
    return np.array(head), np.array(shaft)


def hull_margin(p, pts):
    """How far point p lies inside the outline of pts, in mm (negative: outside). Two points or fewer have no inside."""
    pts = sorted(set(pts))
    if len(pts) < 3:
        return -1e9 if not pts else -math.hypot(p[0] - pts[0][0], p[1] - pts[0][1])
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for q in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    for q in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    hull = lower[:-1] + upper[:-1]
    if len(hull) < 3:
        return -1.0
    out = 1e9
    for i in range(len(hull)):
        a, b = hull[i], hull[(i + 1) % len(hull)]
        out = min(out, cross(a, b, p) / max(1e-9, math.hypot(b[0] - a[0], b[1] - a[1])))
    return out


def sweep_poses(B, step=2.0, pairs=False):
    """The poses the collision check runs through: [(name, {joint: degrees}, the one joint that moved or None)]."""
    poses = [('middle', {}, None)]
    for j in B.joints:
        n = max(1, int(math.ceil((j['hi'] - j['lo']) / step)))
        for k in range(n + 1):
            a = j['lo'] + (j['hi'] - j['lo']) * k / n
            if abs(a) > 1e-6:
                poses.append(('%s at %+d degrees' % (j['name'], round(a)), {j['id']: a}, j['id']))
    if len(B.joints) > 1:
        poses += [('every joint at its lowest angle', {j['id']: j['lo'] for j in B.joints}, None),
                  ('every joint at its highest angle', {j['id']: j['hi'] for j in B.joints}, None)]
        rng = np.random.default_rng(7)
        for k in range(12):
            poses.append(('joints at mixed ends of their travel', {j['id']: float(rng.choice((j['lo'], j['hi']))) for j in B.joints}, None))
        for k in range(24 if not pairs else 120):
            poses.append(('a mixed pose', {j['id']: float(rng.uniform(j['lo'], j['hi'])) for j in B.joints}, None))
        if pairs:
            # two chains can meet only when both are away from the middle: every pair of chains, each joint of the two at one end of its travel
            roots = {}
            for j in B.joints:
                roots.setdefault((j['chain'] + [j['id']])[0], []).append(j)
            keys = list(roots)
            for a in range(len(keys)):
                for b in range(a + 1, len(keys)):
                    js = roots[keys[a]] + roots[keys[b]]
                    combos = list(itertools.product((0, 1), repeat=len(js)))
                    if len(combos) > 32:
                        combos = [combos[i] for i in rng.choice(len(combos), 32, replace=False)]
                    for cmb in combos:
                        poses.append(('%s and %s both at an end of their travel' % (roots[keys[a]][0]['name'], roots[keys[b]][0]['name']),
                                      {j['id']: (j['hi'] if c else j['lo']) for j, c in zip(js, cmb)}, None))
                    for k in range(4):
                        poses.append(('a mixed pose', {j['id']: float(rng.uniform(j['lo'], j['hi'])) for j in js}, None))
            for key in keys:                                    # and each chain alone, all its joints at their ends
                js = roots[key]
                if len(js) > 1:
                    for cmb in itertools.product((0, 1), repeat=len(js)):
                        poses.append(('%s with its joints at the ends of their travel' % js[0]['name'], {j['id']: (j['hi'] if c else j['lo']) for j, c in zip(js, cmb)}, None))
    return poses


def collisions(B, solids, pts, poses, tol=0.3):
    """Everything that runs into something else in any of the poses: printed parts, servos, horns and every screw.

    Returns [(what, what it hits, depth in mm, pose name)]. A screw may pass through what it is screwed into."""
    label = {i['id']: i['label'] for i in B.inst}
    bodies = []
    for i in B.inst:
        if i['id'] in pts:
            bodies.append({'id': i['id'], 'chain': tuple(i['chain']), 'M': i['M'], 'pts': pts[i['id']], 'solid': solids[i['id']], 'on': i.get('on'),
                           'skip': set(), 'name': label[i['id']]})
    def slab(iid, name, centre, size, step):
        sx, sy, sz = (float(x) / 2 for x in size)
        gx, gy = np.arange(-sx, sx + 0.01, step), np.arange(-sy, sy + 0.01, step)
        top = [(x, y, z) for x in gx for y in gy for z in (sz, -sz)]
        bodies.append({'id': iid, 'chain': (), 'M': m.mat(None, centre), 'pts': np.array(top), 'solid': m.box([-sx, -sy, -sz], [sx, sy, sz]), 'on': None, 'skip': set(), 'name': name})
    for i in B.inst:                                           # a board the build stands on is as solid as any part
        if i['type'] == 'prop' and i.get('solid'):
            slab(i['id'], 'the board', i['M'][:3, 3], i['size'], 4.0)
    if getattr(B, 'table', None) is not None:                  # and so is the table under it
        slab('table', 'the table', (B.table[0], B.table[1], B.table[2] - 15.0), (700.0, 700.0, 30.0), 20.0)
    for n, f in enumerate(B.fast):
        if f['kind'] in POSTS:                                 # a standoff (hexagonal, 5.5 mm across its flats), a threaded rod, or a nut on it
            o, L = np.asarray(f['pos'], float), float(f['len'])
            r = {'standoff': 3.2, 'rod': f['d'] / 2, 'nut': f['d'] * 0.97}[f['kind']]
            ring = [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
            bodies.append({'id': 'post%d' % n, 'chain': tuple(f['chain']), 'M': m.mat(None, o), 'solid': m.cyl('z', (0, 0), r, 0.0, L), 'on': None, 'skip': set(),
                           'pts': np.array([(x, y, z) for z in np.arange(0.5, L, 2.0) for x, y in ring]), 'name': POSTS[f['kind']], 'post': f['kind']})
    for a in bodies:                                           # a nut sits on its rod, and the rod passes through the bracket's hole
        if a.get('post') in ('rod', 'nut'):
            a['skip'] = {b['id'] for b in bodies if b.get('post') in ('rod', 'nut') and b is not a}
    real = [b for b in bodies]
    for n, f in enumerate(B.fast):
        if f['kind'] in POSTS:
            continue
        head, shaft = screw_points(f)
        # what the screw is screwed into: every solid its shaft passes through as built
        hosts = {b['id'] for b in real if float(b['solid'](m.apply(np.linalg.inv(b['M']), shaft)).min()) < -tol}
        f['hosts'] = sorted(hosts)
        bodies.append({'id': 'screw%d' % n, 'chain': tuple(f['chain']), 'M': np.eye(4), 'pts': np.vstack([head, shaft]), 'solid': None, 'on': None,
                       'skip': hosts, 'name': ('%s %s' % (SCREW_NAME.get(f['kind'], 'A screw of'), f.get('of') or '')).strip()})
    hits = {}
    for name, q, only in poses:
        cm = {}
        for b in bodies:
            if b['chain'] not in cm:
                cm[b['chain']] = pose_matrix(B, b['chain'], q)
        Ms = [cm[b['chain']] @ b['M'] for b in bodies]
        W = [m.apply(Ms[k], b['pts']) for k, b in enumerate(bodies)]
        box = [(w.min(axis=0), w.max(axis=0)) for w in W]
        inv = {}
        for a in range(len(bodies)):
            A = bodies[a]
            for b in range(a + 1, len(bodies)):
                Bb = bodies[b]
                if A['solid'] is None and Bb['solid'] is None:
                    continue                                   # two screws
                if A['on'] == Bb['id'] or Bb['on'] == A['id'] or Bb['id'] in A['skip'] or A['id'] in Bb['skip']:
                    continue                                   # a horn sits on its own servo's shaft; a screw sits in its own parts
                if only is not None:
                    if (only in A['chain']) == (only in Bb['chain']):
                        continue                               # this joint does not move them against each other
                elif name != 'middle' and A['chain'] == Bb['chain']:
                    continue                                   # they never move against each other
                if (box[a][0] > box[b][1] + 1).any() or (box[b][0] > box[a][1] + 1).any():
                    continue
                worst = 0.0
                for x, y in ((a, b), (b, a)):
                    if bodies[y]['solid'] is None:
                        continue
                    if y not in inv:
                        inv[y] = np.linalg.inv(Ms[y])
                    worst = min(worst, float(bodies[y]['solid'](m.apply(inv[y], W[x])).min()))
                if worst < -tol and (A['id'], Bb['id']) not in hits:
                    first, second = (Bb, A) if A['solid'] is not None and Bb['solid'] is None else (A, Bb)
                    hits[(A['id'], Bb['id'])] = (first['name'], second['name'], -worst, name)
    return list(hits.values())


FINISHED_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__: finished build</title>
<style>html,body{margin:0;height:100%}iframe{display:block;border:0;width:100%;height:100%}p{font:16px system-ui,sans-serif;padding:16px}</style></head>
<body><noscript><p>Open the Mechanics tab and tap Watch it work.</p></noscript>
<script id="spec" type="application/json">{"kind":"mech-finished"}</script>
<script>
// The finished build, made of the real parts and moving: the Mechanics page shown in its "finished" mode. "#embed" is passed on for the small player in the guides.
(function(){
  var f = document.createElement('iframe'); f.title = 'The finished build, moving'; f.setAttribute('allow', 'fullscreen');
  f.src = 'mech.html#finished' + (/embed/.test(location.hash) ? '-embed' : '');
  document.body.appendChild(f);
  window.addEventListener('message', function(e){ var d = e.data; if(!d || typeof d !== 'object') return;
    if(e.source === f.contentWindow){ try{ window.parent.postMessage(d, '*'); }catch(x){} }
    else if(e.source === window.parent && d.mbg === 'player'){ try{ f.contentWindow.postMessage(d, '*'); }catch(x){} } });
})();
</script></body></html>
"""


def chain_defaults(spec):
    """For each chain of a custom build: (shaft_to in degrees, 'out' or 'side' for its first part, hand of a first bracket).

    Fixed builds: the shaft is on the side away from the plate's middle. Builds on legs: the legs at the two ends of each side
    turn their shafts to the ends and splay outwards; the legs between them sit square and point straight out sideways,
    so neighbours do not swing into each other. Brackets on opposite corners are mirror images."""
    chains = spec.get('chains') or []
    legs = str(spec.get('stands', 'fixed')).lower() == 'legs'
    out = []
    for c in chains:
        x, y = float(c['at'][0]), float(c['at'][1])
        radial = math.degrees(math.atan2(y, x)) if (abs(x) + abs(y)) > 1 else 0.0
        if not legs:
            out.append((radial, 'out', 1)); continue
        same = [float(q['at'][1]) for q in chains if (float(q['at'][0]) >= 0) == (x >= 0)]
        end = len(same) < 3 or y >= max(same) - 1e-6 or y <= min(same) + 1e-6
        if end and abs(y) > 1:
            out.append((90.0 if y > 0 else -90.0, 'splay', 1 if (x < 0) == (y >= 0) else -1))
        else:
            out.append((0.0 if x >= 0 else 180.0, 'side', 1 if (x < 0) == (y >= 0) else -1))
    return out


def servo_rects(spec):
    """Where each chain's first servo lies on the plate: (centre x, centre y, ux, uy), ears along (ux, uy), 33 x 13 mm."""
    out = []
    for c, d in zip(spec.get('chains') or [], chain_defaults(spec)):
        a = math.radians(float(c.get('shaft_to', d[0])))
        out.append((float(c['at'][0]) - 5.3 * math.cos(a), float(c['at'][1]) - 5.3 * math.sin(a), math.cos(a), math.sin(a)))
    return out


def auto_posts(spec):
    """Four standoff places (+-px, +-py) for the deck that keep clear of every servo in the plate, as near the middle line as they go. None when there is no room."""
    pl = spec.get('plate') or {}
    w, l = float(pl.get('w_mm', 90)), float(pl.get('l_mm', 120))
    rects = servo_rects(spec)
    def clear(px, py):
        for sx in (1, -1):
            for sy in (1, -1):
                for cx, cy, ux, uy in rects:
                    dx, dy = sx * px - cx, sy * py - cy
                    if abs(dx * ux + dy * uy) < 16.7 + 8.5 and abs(-dx * uy + dy * ux) < 6.7 + 8.5:
                        return False
        return True
    best = None
    for px in range(10, int(w / 2 - 7), 2):
        for py in range(int(l / 2 - 8), 9, -2):
            if clear(px, py):
                score = (py >= 20, -px, py)                      # well apart along the body, then close to the middle line
                if best is None or score > best[0]:
                    best = (score, px, py)
    return None if best is None else [(best[1], best[2]), (-best[1], best[2]), (best[1], -best[2]), (-best[1], -best[2])]


def custom_errors(spec):
    """What is wrong with a "custom" spec, in plain words, or '' when it can be designed."""
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    pl = spec.get('plate') or {}
    if not isinstance(pl, dict):
        return '"plate" must be an object with "w_mm" and "l_mm".'
    w, l = pl.get('w_mm', 90), pl.get('l_mm', 120)
    if not (num(w) and num(l) and 40 <= w <= 200 and 40 <= l <= 200):
        return '"plate" needs "w_mm" and "l_mm" between 40 and 200.'
    if str(spec.get('stands', 'fixed')).lower() not in ('legs', 'fixed'):
        return '"stands" must be "legs" (it stands on the ends of its links) or "fixed" (its base plate is bolted down).'
    stands_legs = str(spec.get('stands', 'fixed')).lower() == 'legs'
    chains = spec.get('chains')
    if not isinstance(chains, list) or not 1 <= len(chains) <= 8:
        return '"chains" must be a list of 1 to 8 chains: each starts at a servo in the base plate.'
    total, ids, rects = 0, set(), []
    for n, c in enumerate(chains):
        who = str(c.get('name') or 'Chain %d' % (n + 1)) if isinstance(c, dict) else 'Chain %d' % (n + 1)
        if not isinstance(c, dict) or not (isinstance(c.get('at'), list) and len(c['at']) == 2 and all(num(v) for v in c['at'])):
            return who + ' needs "at": [x, y], where its first servo\'s shaft sits on the base plate (mm from the middle).'
        x, y = c['at']
        if 'shaft_to' in c and not num(c['shaft_to']):
            return who + ': "shaft_to" is a direction in degrees (0 is +x, 90 is +y).'
        deg = c.get('shaft_to', None)
        ux, uy = (math.cos(math.radians(deg)), math.sin(math.radians(deg))) if deg is not None else (None, None)
        rects.append((who, x - 5.3 * ux, y - 5.3 * uy, ux, uy, 16.7, 6.7) if ux is not None else (who, x, y, None, None, 16.7, 6.7))          # the servo with its ears: 33 x 13 mm, centred 5.3 mm behind the shaft
        cid = str(c.get('id') or 'c%d' % (n + 1))
        if not cid.isalnum() or cid in ids:
            return who + ': "id" must be letters and digits only (no spaces or underscores), and different for every chain.'
        if 'name' in c and not (isinstance(c['name'], str) and 0 < len(c['name']) <= 40):
            return who + ': "name" must be text of at most 40 letters.'
        ids.add(cid)
        parts = c.get('parts')
        if not isinstance(parts, list) or not 1 <= len(parts) <= 3:
            return who + ' needs "parts": 1 to 3 parts, the last one a "link" or a "platform".'
        for k, pt in enumerate(parts):
            typ = pt.get('type') if isinstance(pt, dict) else None
            if not isinstance(typ, str) or typ not in PART_WORD:
                return who + ', part %d: "type" must be one of bracket, arm, link, platform.' % (k + 1)
            last = k == len(parts) - 1
            if last and typ not in ('link', 'platform'):
                return who + ' must end in a "link" or a "platform": a bracket or an arm carries another servo.'
            if not last and typ in ('link', 'platform'):
                return who + ', part %d: a "%s" is the end of a chain. Use a "bracket" or an "arm" to carry the next servo.' % (k + 1, typ)
            lim = {'arm': (45, 90), 'link': (25, 150), 'platform': (35, 90)}.get(typ)
            if lim and 'len_mm' in pt and not (num(pt['len_mm']) and lim[0] <= pt['len_mm'] <= lim[1]):
                return who + ', part %d: "len_mm" of a %s must be between %d and %d.' % (k + 1, typ, lim[0], lim[1])
            r = pt.get('range')
            if r is not None and not (isinstance(r, list) and len(r) == 2 and all(num(v) for v in r) and -90 <= r[0] < r[1] <= 90):
                return who + ', part %d: "range" is [lowest, highest] in degrees from the middle, within -90 to 90.' % (k + 1)
            pnt = pt.get('point')
            if pnt is not None and not num(pnt) and pnt not in list(WANT) + ['out', 'side', 'splay', 'ahead', 'down-ahead', 'down-out', 'down-side', 'up-out']:
                return who + ', part %d: "point" must be one of out, side, splay, ahead, up, down, down-ahead, down-out, down-side, up-out, forward, back, left, right, or an angle in degrees.' % (k + 1)
            if typ == 'platform' and 'w_mm' in pt and not (num(pt['w_mm']) and 20 <= pt['w_mm'] <= 80):
                return who + ', part %d: "w_mm" of a platform must be between 20 and 80.' % (k + 1)
            if 'hand' in pt and pt['hand'] not in (1, -1):
                return who + ', part %d: "hand" must be 1 or -1.' % (k + 1)
            for key in ('name', 'joint'):
                if key in pt and not (isinstance(pt[key], str) and 0 < len(pt[key]) <= 40):
                    return who + ', part %d: "%s" must be text of at most 40 letters.' % (k + 1, key)
            if 'load_g' in pt and not (num(pt['load_g']) and 0 <= pt['load_g'] <= 300):
                return who + ', part %d: "load_g" must be between 0 and 300.' % (k + 1)
            total += 1
    if total > 18:
        return 'This build has %d servos; 18 is the most one page can show.' % total
    if stands_legs and sum(1 for c in chains if c['parts'][-1].get('type') == 'link' and c['parts'][-1].get('foot', True) is not False) < 3:
        return 'A build that stands on legs needs at least three chains that end in a "link" (its feet). For a build that does not walk, use "stands": "fixed".'
    dflt = chain_defaults(spec)
    rects = [(r[0], r[1], r[2], r[3], r[4], r[5], r[6]) if r[3] is not None else
             (r[0], chains[i]['at'][0] - 5.3 * math.cos(math.radians(dflt[i][0])), chains[i]['at'][1] - 5.3 * math.sin(math.radians(dflt[i][0])),
              math.cos(math.radians(dflt[i][0])), math.sin(math.radians(dflt[i][0])), r[5], r[6]) for i, r in enumerate(rects)]
    stands = str(spec.get('stands', 'fixed')).lower()
    use_deck = bool(spec.get('deck', stands == 'legs'))
    posts = spec.get('posts') or auto_posts(spec)
    if use_deck and posts is None:
        return 'There is no room on the plate for the four standoffs that carry the deck. Make the plate longer or wider, or give "posts" yourself.'
    if use_deck and not (isinstance(posts, list) and len(posts) == 4 and all(isinstance(q, (list, tuple)) and len(q) == 2 and all(num(v) for v in q) for q in posts)):
        return '"posts" must be four [x, y] places for the deck\'s standoffs.'
    def corners(r, grow=0.0):
        _, cx, cy, ux, uy, a, b = r
        return [(cx + sa * (a + grow) * ux - sb * (b + grow) * uy, cy + sa * (a + grow) * uy + sb * (b + grow) * ux) for sa, sb in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    def apart(p, q):                                    # two rectangles (corner lists): True when a line separates them
        for poly in (p, q):
            for i in range(4):
                ex, ey = poly[(i + 1) % 4][0] - poly[i][0], poly[(i + 1) % 4][1] - poly[i][1]
                nx, ny = -ey, ex
                a = [nx * vx + ny * vy for vx, vy in p]; b = [nx * vx + ny * vy for vx, vy in q]
                if max(a) < min(b) or max(b) < min(a):
                    return True
        return False
    box = lambda x, y, h: [(x + h, y + h), (x + h, y - h), (x - h, y - h), (x - h, y + h)]
    holes = []
    if use_deck:
        if l < 84:
            return 'A build with a deck needs a plate at least 84 mm long ("l_mm"), for the deck\'s battery slots.'
        holes.append(('the square hole for the leads in the middle of the plate', box(0, 0, 5.5)))
    if use_deck:
        holes += [('a standoff of the deck', box(float(q[0]), float(q[1]), 5.5)) for q in posts]
        for q in posts:
            if abs(q[0]) > w / 2 - 6 or abs(q[1]) > l / 2 - 6:
                return 'A deck standoff at [%g, %g] is off the plate or too close to its edge.' % (q[0], q[1])
    if stands != 'legs':
        holes += [('a corner bolt hole of the plate', box(sx * (w / 2 - 5.0), sy * (l / 2 - 5.0), 5.0)) for sx in (-1, 1) for sy in (-1, 1)]
    for i, r in enumerate(rects):
        for vx, vy in corners(r):
            if abs(vx) > w / 2 - 2.0 or abs(vy) > l / 2 - 2.0:
                return r[0] + ': its servo does not fit on the plate there (a servo with its ears needs 33 x 13 mm, and 2 mm of plate around it). Move "at" inward, turn "shaft_to", or make the plate bigger.'
        for sgn in (1, -1):                                 # the ear screws need plate to bite into: not in the square hole for the leads
            ex, ey = r[1] + sgn * 13.9 * r[3], r[2] + sgn * 13.9 * r[4]
            if use_deck and abs(ex) < 9.0 and abs(ey) < 9.0:
                return r[0] + ': one of its servo\'s ear screws would land in the square hole for the leads in the middle of the plate. Move "at" a little, or turn "shaft_to".'
        for what, hb in holes:
            if not apart(corners(r, 1.5), hb):
                return r[0] + ': its servo sits on ' + what + '. Move "at" or turn "shaft_to".'
        for q in rects[:i]:
            if not apart(corners(r, 0.75), corners(q, 0.75)):
                return r[0] + ' and ' + q[0] + ': their servos overlap on the plate. Move them at least a servo\'s width apart.'
    return ''


def run_checks(spec, B, info, meshes, kind):
    sv = B.sv
    checks, fails = [], []

    def ok(t):
        checks.append({'status': 'pass', 'text': t})

    def watch(t):
        checks.append({'status': 'watch', 'text': t})

    def fail(t):
        fails.append(t)

    # 1. every printed part is one closed solid and fits the printer
    bed = float(spec.get('bed_mm', 180))
    for name, d in B.lib.items():
        v, fa = meshes[name]
        size = v.max(axis=0) - v.min(axis=0)
        if not m.closed(v, fa) or m.pieces(v, fa) != 1:
            fail('%s: the mesh is not one closed solid.' % B.nice.get(name, name))
        b2, a2 = sorted(size)[-2:]                           # the footprint on the bed: fits straight, or turned 45 degrees
        if b2 > bed or (a2 > bed and (a2 + b2) / math.sqrt(2) > bed):
            fail('%s is %d x %d mm, too big for a %d mm printer bed%s. %s' % (B.nice.get(name, name), size[0], size[1], bed, '' if a2 > bed * 1.4 else ', even turned corner to corner',
                 'Make the plate smaller, or set "bed_mm" to the real size of the person\'s printer bed if it is bigger (many are 220).' if kind == 'custom' else 'Shorten it (a smaller "leg_mm", "upper_mm" or "fore_mm").'))
    ok('Every printed part is a single closed solid and fits a %d mm printer bed. The flat parts print without supports; the brackets with a wall need supports under their horn pocket.' % bed)

    # 2. nothing runs into anything else, in the middle position and through every joint's swing
    solids, pts = {}, {}
    sv_f, horn_f = P.servo_solid(sv), P.horn_solid()
    sv_p = surface_points(sv_f, [-22, -7, -16.5], [11.5, 7, 14])
    horn_p = surface_points(horn_f, [-4, -4, -4.5], [20, 4, 0.5], h=0.5)
    cache = {}
    for i in B.inst:
        if i['type'] == 'prop' or i['id'] == 'coupon' or i['id'].startswith('demo'):
            continue                                           # the resting box, the test piece and the servo shown for step 2 are not part of the build
        if i['type'] == 'servo':
            solids[i['id']], pts[i['id']] = sv_f, sv_p
        elif i['type'] == 'horn':
            solids[i['id']], pts[i['id']] = horn_f, horn_p
        else:
            d = B.lib[i['part']]
            if i['part'] not in cache:
                cache[i['part']] = surface_points(d['f'], d['lo'], d['hi'])
            solids[i['id']], pts[i['id']] = d['f'], cache[i['part']]
    poses = sweep_poses(B, pairs=(kind == 'custom'))
    hits = collisions(B, solids, pts, poses)
    for a, b, depth, pose in hits:
        fail('%s runs into %s by %.1f mm (%s).' % (a, b, depth, pose))
    if not hits:
        ok('Nothing touches anything it should not, screw heads and screw tips included: checked in the middle position, through every joint\'s '
           'whole swing in steps of 2 degrees, and in mixed poses (%d poses).' % len(poses))

    # 3. weight and servo strength
    dens = DENSITY.get(str(spec.get('material', 'PETG')).upper(), 1.27)
    grams = {name: m.volume(*meshes[name]) / 1000.0 * dens * FILL for name in B.lib}
    for i in B.inst:
        if i['type'] == 'part' and i['id'] != 'coupon':
            d = B.lib[i['part']]
            c = m.apply(i['M'], (np.asarray(d['lo']) + np.asarray(d['hi'])) / 2)
            B.masses.append((grams[i['part']], c, i['chain']))
    if kind == 'custom':                                    # horns, screws, standoffs and cable ties: about a tenth on top, spread like the rest
        B.masses[:] = [(g * 1.1, c, ch) for g, c, ch in B.masses]
    total = sum(g for g, _, _ in B.masses)
    stall = sv['stall_kgcm']
    g_cm = lambda kgcm: kgcm

    def judge(what, need, extra=''):
        share = need / stall
        t = '%s needs about %.2f kg·cm, %d%% of what the %s can give (%.1f kg·cm).%s' % (what, need, round(share * 100), sv['name'], stall, extra)
        if share <= 0.5:
            ok(t + ' Servos last when they stay under half.')
        elif share <= 0.65:
            watch(t + ' That is more than half: it will work, but the servos run warm. A lighter load or shorter parts help.')
        else:
            fail(t + ' That is too much. Use shorter parts, a lighter load, or the MG90S instead of the SG90.')

    if kind == 'walker4':
        worst = 0.0
        for k, foot in info['feet'].items():
            K = info['knees'][k]
            axis, o = K[:3, 2], K[:3, 3]
            r = foot - o
            r = r - axis * (r @ axis)
            lever = math.hypot(r[0], r[1]) / 10.0                    # level distance from the knee to the foot, in cm
            worst = max(worst, lever)
        # where the weight sits, front to back: a gripper and what it carries shift it forward, onto the front legs
        feet = np.array(list(info['feet'].values()))
        cg = sum(g * np.asarray(c, float) for g, c, _ in B.masses) / max(total, 1e-9)
        y_front, y_back = float(feet[:, 1].max()), float(feet[:, 1].min())
        share = 0.5 + abs(float(cg[1]) - (y_front + y_back) / 2) / (y_front - y_back)         # the busier end's share of the weight
        # while walking, two legs carry the robot at times, and a bent leg has a longer lever: allow 1.5 times the standing lever
        need = (total / 1000.0) * share * worst * 1.5
        carried = (', the gripper carrying %d g' % round(info['carry'])) if info.get('carry') else ''
        ok('The robot weighs about %d g ready to walk (printed parts about %d g, %d servos %d g, electronics and battery %d g as given%s).' % (
            round(total), round(sum(grams[i['part']] for i in B.inst if i['type'] == 'part' and i['id'] != 'coupon')), info['servos'], round(info['servos'] * sv['mass_g']),
            round(info['payload']), carried))
        judge('Each knee', need, ' Worked out for two legs carrying the whole robot with the legs bent%s.' % (', and the gripper\'s load on the front legs' if info.get('carry') else ''))
        legs = [i for i in B.inst if i['id'].startswith('leg_') and i['id'] in pts]
        ground = min(float(m.apply(i['M'], pts[i['id']])[:, 2].min()) for i in legs) if legs else info['ground']      # where the feet really touch
        fixed = [i for i in B.inst if i['id'] in pts and not any(j.startswith(('hip_', 'knee_')) for j in i['chain'])]
        low, what = min((float(m.apply(i['M'], pts[i['id']])[:, 2].min()), i['label']) for i in fixed)
        gap = low - ground
        under = ' (the gripper\'s jaws)' if 'jaw' in what.lower() or 'gripper' in what.lower() else ''
        if gap < 8:
            fail('The legs are too short: the lowest part of the body%s would be only %d mm above the ground, and it needs 8. Use a longer "leg_mm": about %d or more.' % (
                under, max(0, math.floor(gap)), math.ceil(float(spec.get('leg_mm', 60)) + (8 - gap) / 0.9)))
        else:
            ok('Standing, the lowest part of the body%s is %d mm above the ground.' % (under, math.floor(gap)))
        if abs(float(cg[1])) > 0.5 * y_front or abs(float(cg[0])) > 0.5 * float(feet[:, 0].max()):
            fail('The weight sits too far from the middle (%d mm forward): the robot would tip. Use a lighter gripper load or move the battery back on the deck.' % round(cg[1]))
        elif info.get('carry'):
            ok('With %d g in the gripper the weight sits %d mm ahead of the middle, well inside the feet (they reach %d mm ahead). Put the battery at the back of the deck to balance it.' % (
                round(info['carry']), round(cg[1]), round(y_front)))
    elif kind == 'custom':
        by = {j['id']: j for j in B.joints}
        feet = info['feet']
        ok('The build weighs about %d g (printed parts about %d g, %d servos %d g%s).' % (
            round(total), round(sum(grams[i['part']] for i in B.inst if i['type'] == 'part' and i['id'] != 'coupon')), info['servos'], round(info['servos'] * sv['mass_g']),
            (', %d g of load as given' % round(info['payload'] + info['loads'])) if info['payload'] + info['loads'] else ''))
        worst = {}
        foot_chain = {}                                     # joint id -> the chain (leg) it belongs to, when that chain stands on the ground
        for j in B.joints:
            cid = j['id'].rsplit('_', 1)[0]                     # joint ids are "<chain id>_<number>", and chain ids hold no underscore
            if cid in feet:
                foot_chain[j['id']] = cid
        how = ''
        if feet:
            # standing on its feet: at times only half of them carry the build, unevenly (1.5 times an even share), in any pose the legs can take
            carry = max(1, len(feet) // 2)
            force = total / carry * 1.5
            for cid, foot in feet.items():
                js = [j for j in B.joints if foot_chain.get(j['id']) == cid]
                tipch = js[-1]['chain'] + [js[-1]['id']]
                for cmb in itertools.product((0.0, 0.5, 1.0), repeat=len(js)):
                    q = {j['id']: j['lo'] + (j['hi'] - j['lo']) * c for j, c in zip(js, cmb)}
                    ft = m.apply(pose_matrix(B, tipch, q), np.asarray(foot, float))
                    for j in js:
                        Mj = pose_matrix(B, j['chain'], q)
                        o, a = m.apply(Mj, np.array(j['origin'])), Mj[:3, :3] @ np.array(j['dir'])
                        t = abs(float(np.cross(ft - o, (0.0, 0.0, 1.0)) @ a)) * force / 10000.0
                        worst[j['id']] = max(worst.get(j['id'], 0.0), t)
            how = ' Worked out for %d of its %d feet carrying the whole build, unevenly, with the legs anywhere in their travel.' % (carry, len(feet))
        free = [j for j in B.joints if j['id'] not in foot_chain]
        if free:
            # held by the base: each of these joints must hold up what hangs on it, in any pose
            poses = [q for _, q, _ in sweep_poses(B, step=15.0)]
            for q in poses:
                for j in free:
                    Mj = pose_matrix(B, j['chain'], q)
                    o, a = m.apply(Mj, np.array(j['origin'])), Mj[:3, :3] @ np.array(j['dir'])
                    t = 0.0
                    for g, c, chain in B.masses:
                        if j['id'] in chain:
                            r = m.apply(pose_matrix(B, chain, q), np.asarray(c, float)) - o
                            t += g * float(np.cross(r, (0.0, 0.0, -1.0)) @ a)
                    worst[j['id']] = max(worst.get(j['id'], 0.0), abs(t) / 10000.0)
            how += ' Worked out for the worst of %d poses, holding up everything that hangs on it.' % len(poses) if not feet else ''
        top3 = sorted(worst.items(), key=lambda kv: -kv[1])
        if top3:
            jid, need = top3[0]
            judge('The hardest-working joint (%s)' % by[jid]['name'], need, how + ' Every other joint needs less.')
        if feet:
            g0 = min(float(z[2]) for z in feet.values())
            legs = {i['id'] for i in B.inst if any(jj in foot_chain for jj in i['chain'])}
            fixed = [i for i in B.inst if i['id'] in pts and i['id'] not in legs]
            ground = min(float(m.apply(i['M'], pts[i['id']])[:, 2].min()) for i in B.inst if i['id'] in pts and i['id'] in legs)      # where the feet really touch
            low = min(float(m.apply(i['M'], pts[i['id']])[:, 2].min()) for i in fixed)
            if low - ground < 8:
                fail('The legs are too short: the lowest part of the body would be only %d mm above the ground, and it needs 8. Use longer links.' % max(0, math.floor(low - ground)))
            else:
                ok('Standing, the lowest part of the body is %d mm above the ground.' % math.floor(low - ground))
            zs = [float(z[2]) for z in feet.values()]
            if max(zs) - min(zs) > 1.0:
                fail('The feet are not at the same height (%.1f mm apart): give every leg the same parts, and the same "point" on its last link (for example "down-side" on all of them).' % (max(zs) - min(zs)))
            cg = sum(g * np.asarray(c, float) for g, c, _ in B.masses) / max(total, 1e-9)
            names = list(feet)
            fx = [tuple(float(v) for v in feet[c][:2]) for c in names]
            inside = hull_margin((float(cg[0]), float(cg[1])), fx)
            if inside < 10.0:
                fail('The weight does not sit over the feet (its centre is %s): the build would tip over standing still. Spread the legs evenly round the plate and put the load in the middle.'
                     % ('%d mm outside them' % round(-inside) if inside < 0 else 'only %d mm inside their outline' % round(inside)))
            elif len(fx) >= 4:
                # walking lifts feet: with any one foot up (four legs), or every second foot up (six and more), the weight must stay over the feet on the ground
                order = sorted(range(len(fx)), key=lambda i: math.atan2(fx[i][1] - cg[1], fx[i][0] - cg[0]))
                sets = [[fx[i] for i in order if i != k] for k in order] if len(fx) < 6 else [[fx[i] for n, i in enumerate(order) if n % 2 == par] for par in (0, 1)]
                worst_in = min(hull_margin((float(cg[0]), float(cg[1])), st) for st in sets)
                if worst_in < -3:
                    (fail if worst_in < -15 else watch)('With %s the weight is %d mm outside the feet still on the ground: %s' % (
                        'one foot lifted' if len(fx) < 6 else 'every second foot lifted', round(-worst_in),
                        'it would fall over when it steps. Put the legs evenly at both ends of the body and the load in the middle.' if worst_in < -15 else
                        'it must lean before each step, so the gait in the code has to shift the body first. Legs further apart, or the load nearer the middle, fix it.'))
                elif len(fx) < 6 and worst_in < 3:
                    ok('On four legs the weight sits on the line between two opposite feet when a foot lifts, as on every four-legged walker: it steps best slowly, one leg at a time.')
                else:
                    ok('The weight stays over the feet on the ground when it steps (%s, %d mm to spare).' % ('any one foot lifted' if len(fx) < 6 else 'every second foot lifted', round(worst_in)))
        if any(abs(float(j['dir'][2])) > 0.7 for j in B.joints if j['id'] in foot_chain):
            watch('The hip servos carry the robot\'s weight sideways on their shafts, as on most small walkers. That load is not worked out here: keep the build light and do not press down on it.')
        watch('This build was put together from the plugin\'s checked blocks for this request. The blocks and their fit are the same as in the ready designs; the layout is new, so look at "Move the joints" before printing.')
    elif kind == 'joint':
        j = B.joints[0]
        o, ax = np.array(j['origin']), np.array(j['dir'])
        need = 0.0
        for g, c, chain in B.masses:
            if j['id'] in chain:
                r = np.asarray(c, float) - o
                need += g / 1000.0 * np.linalg.norm(r - ax * (r @ ax)) / 10.0
        judge('The joint', need, (' Worked out with the arm level and %d g at its tip.' % round(info['payload'])) if info['payload'] else ' Worked out with the arm level and nothing on it: give "payload_g" to check a load.')
    elif kind == 'arm':
        by = {j['id']: j for j in B.joints}
        sh, el = np.array(by['shoulder']['origin']), np.array(by['elbow']['origin'])
        ax = np.array(by['shoulder']['dir'])

        def flat(v):                                        # length of v across the shoulder's axis: the arm swings in that plane
            v = np.asarray(v, float)
            return float(np.linalg.norm(v - ax * (v @ ax)))

        def reach(c, chain):                                # how far from the shoulder a thing is when the arm is stretched out straight
            if 'elbow' in chain:
                return flat(el - sh) + flat(np.asarray(c, float) - el)
            return flat(np.asarray(c, float) - sh)
        need_s = sum(g / 1000.0 * reach(c, ch) / 10.0 for g, c, ch in B.masses if 'shoulder' in ch)
        need_e = sum(g / 1000.0 * flat(np.asarray(c, float) - el) / 10.0 for g, c, ch in B.masses if 'elbow' in ch)
        tail = ' Worked out for the worst case there could be, the arm stretched out straight and level (further than its limits let it go), with %d g in the gripper.' % round(info['payload'])
        judge('The shoulder', need_s, tail)
        judge('The elbow', need_e, tail)
        # stretched out level and forward, does the arm tip its board over the front edge?
        edge = info['board_front']
        over = keep = 0.0
        for g, c, chain in B.masses + [(BOARD[3], (BOARD[2], 0, 0), [])]:
            x = float(np.asarray(c, float)[0]) if 'shoulder' not in chain else float(sh[0]) + reach(c, chain)
            if x > edge:
                over += g * (x - edge)
            else:
                keep += g * (edge - x)
        if over * 2 > keep:
            fail('The arm would tip its board over when it reaches out with %d g. Use shorter parts or a lighter load.' % round(info['payload']))
        else:
            ok('On its board the arm cannot tip over, even stretched out straight and level with %d g in the gripper.' % round(info['payload']))
    if 'jaw_mid' in info:
        lever = np.linalg.norm(np.asarray(info['jaw_mid']) - info['grip_axis'][:3, 3]) / 10.0
        ok('The jaws can press with about %d g at their middle without the servo working at more than half its strength. Enough for light things: a pen, a small box, a foam ball.' % round(stall * 0.5 / lever * 1000))
    watch('Designed and checked by software. Not yet printed or built by a person: print the fit test piece first, and tell us what you find.')
    return checks, fails, grams, total


# ------------------------------------------------------------------ writing the page
def b64(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode('ascii')


def pack_mesh(v, fa):
    lo, hi = v.min(axis=0), v.max(axis=0)
    sc = float((hi - lo).max()) / 65000.0 or 1.0
    q = np.round((v - lo) / sc).astype('<u2')
    return {'o': [float(x) for x in lo], 's': sc, 'v': b64(q), 'i': b64(fa.astype('<u4' if len(v) > 65535 else '<u2')), 'big': len(v) > 65535}


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    with open(sys.argv[1], encoding='utf-8') as fh:
        spec = json.load(fh)
    if not isinstance(spec, dict):
        print('NOT BUILT: the spec must be one JSON object, like the files in the examples folder.')
        return 1
    if 'title' in spec and not isinstance(spec['title'], str):
        print('NOT BUILT: "title" must be text.')
        return 1
    for key in ('payload_g', 'clearance_mm', 'bed_mm'):
        v = spec.get(key)
        if key in spec and not (isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0):
            print('NOT BUILT: "%s" must be a plain number, zero or more.' % key)
            return 1
    if spec.get('kind') == 'source':                         # the mechanics of a published project: the author's own parts and steps
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import build_source_mech
        return build_source_mech.main([sys.argv[0], sys.argv[1], sys.argv[2]])
    dm = spec.get('deck_mm')
    if 'deck_mm' in spec and not (isinstance(dm, list) and len(dm) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) and 60 <= v <= 200 for v in dm)):
        print('NOT BUILT: "deck_mm" must be [width, length] in mm, each between 60 and 200: the size of the deck plate that carries the electronics.')
        return 1
    kind = spec.get('kind')
    if not isinstance(kind, str):
        kind = None
    if kind not in DESIGNS:
        print('NOT BUILT: "kind" must be one of: %s. Other mechanisms are not available yet: use a ready-made kit body for those.' % ', '.join(DESIGNS))
        return 1
    svk = str(spec.get('servo', 'mg90s')).lower()
    if svk not in P.SERVOS:
        print('NOT BUILT: "servo" must be one of: %s. Bigger servos (MG996R and the like) are not available yet.' % ', '.join(P.SERVOS))
        return 1
    clr = float(spec.get('clearance_mm', 0.3))
    if not 0.1 <= clr <= 0.6:
        print('NOT BUILT: "clearance_mm" must be between 0.1 and 0.6.')
        return 1
    if spec.get('gripper') and kind != 'walker4':
        print('NOT BUILT: "gripper": true only goes with "kind": "walker4". An arm has its gripper already; for a gripper alone use "kind": "gripper".')
        return 1
    if not 0 <= float(spec.get('carry_g', 20)) <= 60:
        print('NOT BUILT: "carry_g" must be between 0 and 60: a micro-servo gripper holds light things.')
        return 1
    lim = {'leg_mm': (50, 90), 'upper_mm': (45, 90), 'fore_mm': (45, 90), 'finger_mm': (40, 80), 'link_mm': (25, 150)}
    for k, (a, b) in lim.items():
        vals = spec.get(k)
        vals = vals if isinstance(vals, list) and k == 'link_mm' else ([] if vals is None else [vals])
        try:
            bad = [v for v in vals if not a <= float(v) <= b]
        except (TypeError, ValueError):
            bad = vals
        if bad or (k in spec and not vals):
            print('NOT BUILT: "%s" must be between %d and %d.' % (k, a, b))
            return 1
    if kind == 'custom':
        err = custom_errors(spec)
        if err:
            print('NOT BUILT: ' + err)
            return 1
    if kind == 'joint':
        links = spec.get('link_mm', 60)
        n_links = len(links) if isinstance(links, list) else 1
        try:
            count = int(spec.get('count', n_links))
        except (TypeError, ValueError):
            count = 0
        if not 1 <= count <= 6 or n_links not in (1, count):
            print('NOT BUILT: "count" must be 1 to 6, and "link_mm" one length or one length per joint.')
            return 1
        if str(spec.get('mount', 'plate')).lower() not in ('plate', 'rod') or str(spec.get('shaft', 'across')).lower() not in ('across', 'along'):
            print('NOT BUILT: "mount" must be "plate" or "rod", and "shaft" (for a rod mount) "across" or "along".')
            return 1
        if float(spec.get('rod_mm', 6)) not in (6.0, 8.0):
            print('NOT BUILT: "rod_mm" must be 6 or 8: the rod is an M6 or M8 threaded rod.')
            return 1
    elif any(k in spec for k in ('mount', 'count', 'shaft', 'rod_mm')):
        print('NOT BUILT: "mount", "shaft", "rod_mm" and "count" only go with "kind": "joint".')
        return 1
    B = Build(P.SERVOS[svk], clr)
    info = DESIGNS[kind](spec, B)
    B.motion, why = motion_keys(spec, B, kind)
    if why:
        print('NOT BUILT: ' + why)
        return 1
    meshes = {name: m.mesh(d['f'], d['lo'], d['hi'], d['h']) for name, d in B.lib.items()}
    checks, fails, grams, total = run_checks(spec, B, info, meshes, kind)
    if fails:
        print('NOT BUILT: %d problem(s) with the mechanical design:' % len(fails))
        for t in fails:
            print('  - ' + t)
        return 1
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    listing = os.path.join(out, 'mech_files.txt')          # the STL files this script wrote here last time: those that are no longer part of the build go
    if os.path.exists(listing):
        with open(listing, encoding='utf-8') as fh:
            for old in fh.read().split():
                if old.endswith('.stl') and os.path.basename(old) == old and old[:-4] not in B.lib and os.path.exists(os.path.join(out, old)):
                    os.remove(os.path.join(out, old))
    counts = {}
    for i in B.inst:
        if i['type'] == 'part':
            counts[i['part']] = counts.get(i['part'], 0) + 1
    prints = []
    for name, d in B.lib.items():
        v, fa = meshes[name]
        fn = name + '.stl'
        # written the way it lies on the printer bed: lowest face at z = 0
        vv = v.copy()
        if 'pocket up' in d.get('print', ''):
            vv = vv @ m.rot('x', 180).T
        vv = vv - vv.min(axis=0)
        ff = fa if m.volume(vv, fa) > 0 else fa[:, ::-1]
        m.write_stl(os.path.join(out, fn), vv, ff, name)
        size = vv.max(axis=0)
        prints.append({'file': fn, 'name': B.nice.get(name, name), 'n': B.mult.get(name, counts.get(name, 1)), 'size': [round(float(x), 1) for x in size], 'grams': round(grams[name], 1),
                       'how': d.get('print', 'flat'), 'tris': int(len(fa))})
    show = {name: pack_mesh(*m.mesh(d['f'], d['lo'], d['hi'], 0.6)) for name, d in B.lib.items()}
    hw = [{'name': k, 'n': v['n'], 'buy': v['buy'], 'why': v['why']} for k, v in B.hw.items()]
    hw.append({'name': '%s filament' % str(spec.get('material', 'PETG')).upper(), 'n': 1, 'buy': '%s filament 1.75mm' % str(spec.get('material', 'PETG')).upper(),
               'why': 'About %d g for all the parts.' % math.ceil(sum(p['grams'] * p['n'] for p in prints))})
    page = {'title': spec.get('title') or 'Mechanical build', 'kind': kind, 'servo': B.sv['name'], 'sv': {k: B.sv[k] for k in ('L', 'W', 'below', 'ear_t', 'ear_len', 'case_top', 'boss_top', 'boss_r', 'spline_top', 'off')},
            'horn': P.HORN, 'meshes': show, 'colors': B.colors,
            'inst': [{'id': i['id'], 'type': i['type'], 'part': i['part'], 'M': [float(x) for x in i['M'].ravel()], 'chain': i['chain'], 'step': i['step'], 'label': i['label'],
                      'grp': i.get('grp'), 'come': i.get('come'), 'until': i.get('until'), 'size': i.get('size')} for i in B.inst],
            'fast': [{k: v for k, v in f.items() if k not in ('hosts', 'of')} for f in B.fast], 'joints': B.joints, 'feet': getattr(B, 'feet', []), 'motion_hz': getattr(B, 'motion_hz', None), 'motion': getattr(B, 'motion', None), 'drawn': 'The board, battery and wires are not drawn.' if kind in ('custom', 'walker4', 'arm') else '', 'steps': B.steps,
            'groups': [{'id': g['id'], 'ref': g['ref'], 'poses': g['poses']} for g in B.groups.values()], 'prints': prints, 'hardware': hw, 'ready': B.ready, 'ready_note': READY_NOTE if B.ready else '',
            'checks': checks, 'weight_g': round(total), 'ground': float(info.get('ground', 0.0))}
    for g in page['groups']:
        g['ref'] = [float(x) for x in np.asarray(g['ref']).ravel()]
    with open(os.path.join(HERE, '..', 'assets', 'mech-template.html'), encoding='utf-8') as fh:
        html = fh.read()
    with open(os.path.join(HERE, '..', 'assets', 'ask-kit.html'), encoding='utf-8') as fh:
        kit = fh.read()
    with open(os.path.join(HERE, '..', '..', 'build-anything', 'assets', 'fullscreen-block.html'), encoding='utf-8') as fh:
        kit += fh.read()                                      # the same full-screen button as the Wiring tab
    with open(os.path.join(HERE, '..', 'assets', 'mech-screen.html'), encoding='utf-8') as fh:
        kit += fh.read()                                      # the Wiring tab's screen layout: 3D and step on one screen, buttons always visible
    html = html.replace('<!-- mbg-ask -->', kit)
    data = json.dumps(page, ensure_ascii=False).replace('<', '\\u003c')
    html = html.replace('__SPEC__', data).replace('<title>Mechanical build</title>', '<title>%s</title>' % page['title'].replace('&', '&amp;').replace('<', '&lt;'))
    with open(os.path.join(out, 'mech.html'), 'w', encoding='utf-8') as fh:
        fh.write(html)
    with open(listing, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(p['file'] for p in prints) + '\n')
    # the hub's Preview tab for a build with mechanics: the same real parts, finished and moving (one copy of the data: this page only opens the other)
    with open(os.path.join(out, 'preview.html'), 'w', encoding='utf-8') as fh:
        fh.write(FINISHED_PAGE.replace('__TITLE__', page['title'].replace('&', '&amp;').replace('<', '&lt;')))
    print('BUILT %s' % os.path.join(out, 'mech.html'))
    print('Printed parts: ' + ', '.join('%s x%d (%s)' % (p['name'], p['n'], p['file']) for p in prints))
    print('Checks passed: %d. To watch: %d.' % (len([c for c in checks if c['status'] == 'pass']), len([c for c in checks if c['status'] == 'watch'])))
    for c in checks:
        print('  %s: %s' % (c['status'], c['text']))
    print('JOINTS FOR THE CODE (every servo is built at 90 degrees; a bigger angle is taken to turn the horn counter-clockwise, seen from the horn side):')
    for j in B.joints:
        print('  - %s ("%s"): %+g to %+g degrees from 90, so %g to %g. A bigger angle %s.' % (
            j['id'], j['name'], j['lo'], j['hi'], 90 + j['lo'], 90 + j['hi'], j.get('plus') or 'turns it counter-clockwise'))
    print('ADD TO THE PARTS LIST of the wiring spec (so the Start tab and shop links cover them):')
    for h in hw:
        print('  - %s x%d  (search: %s)' % (h['name'], h['n'], h['buy']))
    print('NO 3D PRINTER? Tell the person both ways: (1) send these STL files to a 3D printing service, a library or a makerspace (PETG, PLA+ or nylon): '
          'the parts then match the guide exactly; (2) buy a ready-made part or kit instead.')
    if B.ready:
        print('READY-MADE INSTEAD OF PRINTING (find a real listing for each, as for any other part):')
        for r in B.ready:
            print('  - %s  (search: %s). %s' % (r['name'], r['buy'], r['covers']))
        print('  ' + READY_NOTE)
    return 0


def safe_main():
    """A spec that cannot be read or designed is refused in plain words, never with a Python error."""
    try:
        return main()
    except SystemExit:
        raise
    except Exception as e:                                   # noqa: a wrong value somewhere the checks above did not name
        print('NOT BUILT: this spec could not be designed (%s: %s). Compare it with the example for its "kind" in the examples folder: '
              'every size is a plain number, every name is text, and the keys are spelled as there.' % (type(e).__name__, str(e)[:160]))
        return 1


if __name__ == '__main__':
    sys.exit(safe_main())
