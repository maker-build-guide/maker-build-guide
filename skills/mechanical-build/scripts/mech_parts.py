#!/usr/bin/env python3
"""The printable parts and the bought parts (servo, horn) of the mechanical designs.

Every printed part is built the way hobby robots are really built: the servo drops through a slot and is held
by its two ear screws; the servo's horn sits in a pocket of the moving part and is pulled into it by two small
screws that pass through a slot in the part and cut their thread in the horn's own holes; the horn is fixed to
the servo shaft with its own centre screw, reached through a hole in the part. No glue, tape or friction fits.

Frames used here
  servo frame:  origin on the shaft axis at the underside of the mounting ears, z along the shaft (out of the
                servo), x along the servo's long side, towards the end the shaft is nearer to.
  horn frame:   origin on the shaft axis at the top of the horn, z along the shaft, x along the horn's arm.
"""
import numpy as np

import mech_core as m

SERVOS = {
    # the MG90S is drawn with the SG90's heights (makers' tables agree within about 1 mm); its case is 0.2 mm wider
    'mg90s': {'name': 'MG90S metal-gear micro servo', 'L': 22.8, 'W': 12.4, 'below': 15.9, 'ear_t': 2.5, 'ear_len': 32.4, 'ear_hole': 13.9,
              'case_top': 6.8, 'boss_top': 10.8, 'boss_r': 5.9, 'spline_top': 14.0, 'horn_top': 14.8, 'off': 5.3,
              'mass_g': 13.4, 'stall_kgcm': 1.8, 'buy': 'MG90S metal gear micro servo'},
    'sg90': {'name': 'SG90 micro servo', 'L': 22.8, 'W': 12.2, 'below': 15.9, 'ear_t': 2.5, 'ear_len': 32.4, 'ear_hole': 13.9,
             'case_top': 6.8, 'boss_top': 10.8, 'boss_r': 5.9, 'spline_top': 14.0, 'horn_top': 14.8, 'off': 5.3,
             'mass_g': 9.0, 'stall_kgcm': 1.3, 'buy': 'SG90 micro servo'},
}
HORN = {'hub_r': 3.5, 'hub_h': 3.9, 'len': 17.0, 'r0': 2.8, 'r1': 2.0, 't': 1.5}
HORN_SLOT = (6.0, 15.2, 2.3) # the slot the two small screws pass through: from, to (along the horn's arm) and its width
HORN_SCREWS = (9.0, 13.0)    # where the two screws are drawn: any two horn holes that show in the slot will do
HORN_SCREW_LEN = 6.0         # M2 x 6: through the part, through the horn, and about 1 mm out the far side (clear of the servo)
POCKET_REACH = 19.0          # the pocket takes horns whose arm ends up to about 21 mm from the shaft
LINK_T = 5.0          # thickness of every part that carries a horn
POCKET = 1.6          # depth of the horn pocket
PLATE_T = 4.0         # thickness of every plate a servo is screwed to (its ear screws need this much to bite)


def servo_solid(sv):
    """The servo as a solid, in the servo frame (for the fit and collision checks)."""
    near, far = sv['L'] / 2 - sv['off'], -(sv['L'] / 2 + sv['off'])
    w = sv['W'] / 2
    mid = (near + far) / 2
    return m.union(m.box([far, -w, -sv['below']], [near, w, sv['case_top']]),
                   m.box([mid - sv['ear_len'] / 2, -w, 0], [mid + sv['ear_len'] / 2, w, sv['ear_t']]),
                   m.cyl('z', (0, 0), sv['boss_r'], sv['case_top'] - 1, sv['boss_top']),
                   m.box([-9, -2.8, sv['case_top'] - 1], [0, 2.8, sv['boss_top']]),
                   m.cyl('z', (0, 0), 2.4, sv['boss_top'] - 1, sv['spline_top']))


def horn_solid():
    """The single-arm horn, in the horn frame."""
    return m.union(m.cyl('z', (0, 0), HORN['hub_r'], -HORN['hub_h'], 0),
                   m.prism('z', m.capsule2(0, 0, HORN['len'], 0, HORN['r0'], HORN['r1']), -HORN['t'], 0))


def servo_cuts(sv, clr, depth=30.0, grow=(0.0, 0.0)):
    """What to cut from a plate so a servo drops in: the slot and the two pilot holes for its ear screws (servo frame).

    grow widens the slot on its -y and +y sides: used where that side is printed as a bridge, which sags a little."""
    near, far = sv['L'] / 2 - sv['off'], -(sv['L'] / 2 + sv['off'])
    w = sv['W'] / 2 + clr
    mid = (near + far) / 2
    return [m.box([far - clr, -w - grow[0], -depth], [near + clr, w + grow[1], 0.5]),
            m.cyl('z', (mid + sv['ear_hole'], 0), 0.8, -depth, 0.5),
            m.cyl('z', (mid - sv['ear_hole'], 0), 0.8, -depth, 0.5)]


def ear_screws(sv):
    near, far = sv['L'] / 2 - sv['off'], -(sv['L'] / 2 + sv['off'])
    mid = (near + far) / 2
    return [(mid + sv['ear_hole'], 0.0, sv['ear_t']), (mid - sv['ear_hole'], 0.0, sv['ear_t'])]


def horn_cuts(clr):
    """What to cut from a moving part so the horn sits in it (horn frame; the part's material is z -POCKET .. LINK_T-POCKET)."""
    a, b, w = HORN_SLOT
    return [m.prism('z', m.union2(m.capsule2(0, 0, POCKET_REACH, 0, HORN['r0'] + clr + 0.2, HORN['r1'] + clr + 0.2),
                                  m.circle2(0, 0, HORN['hub_r'] + clr + 0.1)), -8, 0),
            # the hub shows through the part: the horn's centre screw and the screwdriver reach the shaft through this hole
            m.cyl('z', (0, 0), HORN['hub_r'] + clr + 0.1, -1, 12),
            # the slot for the two small screws: whatever the spacing of the horn's holes, two of them show in it
            m.prism('z', m.capsule2(a + w / 2, 0, b - w / 2, 0, w / 2, w / 2), -1, 12)]


def frame(origin, zdir, xdir):
    """4x4 matrix of a frame given its origin and the directions of its z and x axes."""
    z = np.asarray(zdir, float)
    z = z / np.linalg.norm(z)
    x = np.asarray(xdir, float)
    x = x - z * (x @ z)
    x = x / np.linalg.norm(x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, origin
    return M


def horn_frame(servo_M, sv, deg):
    """The horn frame of a servo whose horn arm points deg degrees round from the servo's x axis."""
    return servo_M @ m.mat(m.rot('z', deg)) @ m.mat(None, (0, 0, sv['horn_top']))


MIRROR_Y = np.diag([1.0, -1.0, 1.0, 1.0])
GRIP_TAB = (-27.0, 7.0)       # the two M3 holes at the back of the gripper: x, and +-y


# ---------------------------------------------------------------- the printed parts
# Each returns: {'f': shape, 'lo', 'hi': its box, 'h': grid pitch, 'servos': {name: servo frame in the part's frame}, ...}
def leg(length, clr, tip_r=4.5):
    """A straight leg or finger: the horn pocket at one end, a round foot at the other. Horn frame."""
    body = m.prism('z', m.capsule2(0, 0, length, 0, 7.5, tip_r), -POCKET, LINK_T - POCKET)
    return {'f': m.cut(body, *horn_cuts(clr)), 'lo': [-7.5, -7.5, -POCKET], 'hi': [length + tip_r, 7.5, LINK_T - POCKET], 'h': 0.3,
            'tip': (length, 0.0, (LINK_T - POCKET) / 2 - POCKET / 2), 'print': 'flat side down, pocket up'}


def finger(length, clr):
    """The moving jaw of the gripper: a straight bar on the servo's horn. Horn frame."""
    body = m.prism('z', m.union2(m.circle2(0, 0, 7.5), m.capsule2(0, 0, length, 0, 5.0, 5.0)), -POCKET, LINK_T - POCKET)
    return {'f': m.cut(body, *horn_cuts(clr)), 'lo': [-7.5, -7.5, -POCKET], 'hi': [length + 5.0, 7.5, LINK_T - POCKET], 'h': 0.3,
            'print': 'flat side down, pocket up'}


def coxa(sv, clr, hand=1):
    """The hip bracket: its arm takes the hip servo's horn, its upright wall holds the knee servo. Horn frame of the hip.

    hand +1: the wall and the knee servo's shaft are on the +y side; hand -1 is the mirror image."""
    x1, wall_y0, wall_y1 = 46.8, 8.0, 8.0 + PLATE_T
    slot_z0 = LINK_T - POCKET + 0.6
    kz = slot_z0 + clr + sv['W'] / 2                     # height of the knee axis above the horn frame
    kx = 12.0 + 3.5 + sv['ear_hole'] + sv['off']          # the knee axis along the arm
    wall_top = slot_z0 + sv['W'] + 2 * clr + 0.4 + 4.0
    arm = m.prism('z', m.rrect2((x1 - 8.0) / 2, (wall_y1 - 8.0) / 2, x1 + 8.0, wall_y1 + 8.0, 4.0), -POCKET, LINK_T - POCKET)
    wall = m.box([12.0, wall_y0, -POCKET], [x1, wall_y1, wall_top])
    S = frame((kx, wall_y1, kz), (0, 1, 0), (1, 0, 0))
    # the wall prints standing up, so the top of its slot is a bridge: 0.4 mm more room there (the servo's -y side)
    f = m.cut(m.union(arm, wall), *(horn_cuts(clr) + [m.moved(c, S) for c in servo_cuts(sv, clr, 6.0, grow=(0.4, 0.0))]))
    lo, hi = [-8.0, -8.0, -POCKET], [x1, wall_y1, wall_top]
    if hand < 0:
        f, S = m.moved(f, MIRROR_Y), frame((kx, -wall_y1, kz), (0, -1, 0), (1, 0, 0))
        lo, hi = [-8.0, -wall_y1, -POCKET], [x1, 8.0, wall_top]
    return {'f': f, 'lo': lo, 'hi': hi, 'h': 0.3, 'servos': {'knee': S}, 'print': 'arm flat, pocket side down, wall standing up. Supports on, touching the build plate only: the pocket underneath needs them'}


def body_plate(sv, clr, hx=30.0, hy=42.0, grip=False):
    """The body of the walker: four hip servos drop through it, shafts up. Top face at z = 0.

    grip adds two M3 holes at the front edge, where a gripper bolts on underneath."""
    w, l = 2 * (hx + sv['W'] / 2 + clr + 4.0), 2 * (hy + sv['L'] / 2 - sv['off'] + clr + 0.2 + 2.5 + 3.5)
    servos, cuts = {}, []
    for name, sx, sy in (('fl', -1, 1), ('fr', 1, 1), ('rl', -1, -1), ('rr', 1, -1)):
        S = frame((sx * hx, sy * hy, 0), (0, 0, 1), (0, sy, 0))
        servos['hip_' + name] = S
        cuts += [m.moved(c, S) for c in servo_cuts(sv, clr)]
    posts = [(16.0, 14.0), (-16.0, 14.0), (16.0, -14.0), (-16.0, -14.0)]
    cuts += [m.cyl('z', p, 1.7, -10, 10) for p in posts]
    cuts.append(m.prism('z', m.rrect2(0, 0, 14, 20, 3), -10, 10))          # the servo leads come up through here
    grip_holes = [(GRIP_TAB[1], l / 2 - 5.0), (-GRIP_TAB[1], l / 2 - 5.0)] if grip else []
    cuts += [m.cyl('z', q, 1.7, -10, 10) for q in grip_holes]
    f = m.cut(m.prism('z', m.rrect2(0, 0, w, l, 6.0), -PLATE_T, 0), *cuts)
    return {'f': f, 'lo': [-w / 2, -l / 2, -PLATE_T], 'hi': [w / 2, l / 2, 0], 'h': 0.4, 'servos': servos, 'posts': posts,
            'size': (w, l), 'grip_holes': grip_holes, 'print': 'flat'}


def plate(sv, clr, w, l, servos, posts=(), corners=False, lead_hole=True):
    """A flat base plate for any build: servos drop through it wherever asked, shafts up. Top face at z = 0.

    servos: [(name, x, y, deg)]: the shaft's place and the direction (degrees from +x) of the end of the slot the shaft is nearer to.
    posts: M3 holes for standoffs that carry a deck. corners: four M3 holes near the corners, to stand or bolt the plate on."""
    out, cuts = {}, []
    for name, x, y, deg in servos:
        a = np.radians(deg)
        S = frame((x, y, 0), (0, 0, 1), (np.cos(a), np.sin(a), 0))
        out[name] = S
        cuts += [m.moved(c, S) for c in servo_cuts(sv, clr)]
    cuts += [m.cyl('z', q, 1.7, -10, 10) for q in posts]
    feet = [(sx * (w / 2 - 5.0), sy * (l / 2 - 5.0)) for sx in (-1, 1) for sy in (-1, 1)] if corners else []
    cuts += [m.cyl('z', q, 1.7, -10, 10) for q in feet]
    if lead_hole:
        cuts.append(m.prism('z', m.rrect2(0, 0, 12, 12, 3), -10, 10))        # the servo leads pass up through here to a deck
    f = m.cut(m.prism('z', m.rrect2(0, 0, w, l, 6.0), -PLATE_T, 0), *cuts)
    return {'f': f, 'lo': [-w / 2, -l / 2, -PLATE_T], 'hi': [w / 2, l / 2, 0], 'h': 0.4, 'servos': out, 'posts': list(posts), 'feet': feet,
            'size': (w, l), 'print': 'flat'}


def platform(clr, length=50.0, width=30.0):
    """A small flat platform on a servo's horn, with a grid of M3 holes: carries a camera, a sensor or anything light. Horn frame."""
    z0, z1 = -POCKET, LINK_T - POCKET
    holes = [(x, y) for x in np.arange(POCKET_REACH + 8.0, length - 3.9, 10.0) for y in ((-width / 2 + 6.0, width / 2 - 6.0) if width >= 24 else (0.0,))]
    outline = m.union2(m.circle2(0, 0, 7.5), m.rrect2((length - 4.0) / 2 + 2.0, 0, length - 4.0 + 4.0, width, 3.0))
    f = m.cut(m.prism('z', outline, z0, z1), *(horn_cuts(clr) + [m.cyl('z', q, 1.7, -10, 10) for q in holes]))
    return {'f': f, 'lo': [-7.5, -max(7.5, width / 2), z0], 'hi': [length + 2.0, max(7.5, width / 2), z1], 'h': 0.3, 'holes': holes,
            'tip': (length, 0.0, 0.0), 'print': 'flat side down, pocket up'}


def deck(size, posts):
    """The plate for the electronics, carried on four standoffs above the body. Bottom face at z = 0.
    It may be bigger than the body under it, to carry a breadboard and a battery."""
    w, l = size
    sl = 30.0 if l < 110 else l / 2 - 14.0                                   # cable-tie slots: near the ends of a long deck
    cuts = [m.cyl('z', p, 1.7, -5, 8) for p in posts]
    cuts.append(m.prism('z', m.rrect2(0, 0, 14, 20, 3), -5, 8))
    for sx in (-1, 1):                                                       # slots for cable ties that hold the battery holder
        for sy in (-1, 1):
            cuts.append(m.prism('z', m.rrect2(sx * (w / 2 - 9), sy * sl, 3.2, 9, 1.2), -5, 8))
    f = m.cut(m.prism('z', m.rrect2(0, 0, w, l, 6.0), 0, 3.0), *cuts)
    return {'f': f, 'lo': [-w / 2, -l / 2, 0], 'hi': [w / 2, l / 2, 3.0], 'h': 0.4, 'print': 'flat'}


def servo_plate(sv, clr):
    """A plain servo bracket: the servo drops through, four M3 holes fix the plate to anything. Top face at z = 0, shaft at the origin."""
    cx = -sv['off']
    w, l = 26.0, sv['ear_len'] + 20.0
    S = frame((0, 0, 0), (0, 0, 1), (1, 0, 0))
    holes = [(cx + sx * (l / 2 - 4.5), sy * (w / 2 - 4.5)) for sx in (-1, 1) for sy in (-1, 1)]
    f = m.cut(m.prism('z', m.rrect2(cx, 0, l, w, 4.0), -PLATE_T, 0), *(servo_cuts(sv, clr) + [m.cyl('z', p, 1.7, -10, 10) for p in holes]))
    return {'f': f, 'lo': [cx - l / 2, -w / 2, -PLATE_T], 'hi': [cx + l / 2, w / 2, 0], 'h': 0.3, 'servos': {'s': S}, 'holes': holes, 'print': 'flat'}


def rod_bracket(sv, clr, rod=6.0):
    """A servo bracket that clamps onto a threaded rod between two nuts, servo shaft across the rod.

    The same L shape as the hip bracket: a flat arm with the rod's hole (the rod runs along z through the origin)
    and an upright wall that holds the servo, shaft level."""
    x1, wall_y0, wall_y1 = 46.8, 8.0, 8.0 + PLATE_T
    z0, z1 = -POCKET, LINK_T - POCKET
    slot_z0 = z1 + 0.6
    kz = slot_z0 + clr + sv['W'] / 2
    kx = 12.0 + 3.5 + sv['ear_hole'] + sv['off']
    wall_top = slot_z0 + sv['W'] + 2 * clr + 0.4 + 4.0
    arm = m.prism('z', m.rrect2((x1 - 8.0) / 2, (wall_y1 - 8.0) / 2, x1 + 8.0, wall_y1 + 8.0, 4.0), z0, z1)
    wall = m.box([12.0, wall_y0, z0], [x1, wall_y1, wall_top])
    S = frame((kx, wall_y1, kz), (0, 1, 0), (1, 0, 0))
    f = m.cut(m.union(arm, wall), m.cyl('z', (0, 0), rod / 2 + 0.2, -10, 10), *[m.moved(c, S) for c in servo_cuts(sv, clr, 6.0, grow=(0.4, 0.0))])
    return {'f': f, 'lo': [-8.0, -8.0, z0], 'hi': [x1, wall_y1, wall_top], 'h': 0.3, 'servos': {'s': S}, 'faces': (z0, z1),
            'print': 'arm flat, wall standing up (the slot in the wall bridges over: no supports)'}


def rod_plate(sv, clr, rod=6.0):
    """A servo bracket that clamps onto a threaded rod between two nuts, servo shaft along the rod.

    A flat plate: the servo drops through, the rod passes through a hole in a tab beyond the shaft end. Top face at z = 0, shaft at the origin."""
    cx = -sv['off']
    w, l = 26.0, sv['ear_len'] + 8.0
    tab = 18.0
    x_end = cx + l / 2
    rx = x_end + tab / 2 - 1.0                                               # the rod's hole
    S = frame((0, 0, 0), (0, 0, 1), (1, 0, 0))
    outline = m.union2(m.rrect2(cx, 0, l, w, 4.0), m.rrect2(x_end + tab / 2 - 4.0, 0, tab + 8.0, w, 4.0))
    f = m.cut(m.prism('z', outline, -PLATE_T, 0), m.cyl('z', (rx, 0), rod / 2 + 0.2, -10, 10), *servo_cuts(sv, clr))
    return {'f': f, 'lo': [cx - l / 2, -w / 2, -PLATE_T], 'hi': [x_end + tab, w / 2, 0], 'h': 0.3, 'servos': {'s': S}, 'rod': (rx, 0.0), 'faces': (-PLATE_T, 0.0),
            'print': 'flat'}


def arm_base(sv, clr):
    """The foot of the arm: the turning servo drops through its middle, four standoffs lift it off the table."""
    w = 70.0
    S = frame((0, 0, 0), (0, 0, 1), (1, 0, 0))
    holes = [(sx * 29.0, sy * 29.0) for sx in (-1, 1) for sy in (-1, 1)]
    f = m.cut(m.prism('z', m.rrect2(0, 0, w, w, 6.0), -PLATE_T, 0), *(servo_cuts(sv, clr) + [m.cyl('z', p, 1.7, -10, 10) for p in holes]))
    return {'f': f, 'lo': [-w / 2, -w / 2, -PLATE_T], 'hi': [w / 2, w / 2, 0], 'h': 0.4, 'servos': {'yaw': S}, 'holes': holes, 'print': 'flat'}


def upper_arm(sv, clr, length):
    """The upper arm: the shoulder horn's pocket at one end, a slot for the elbow servo at the other. Horn frame of the shoulder."""
    z0, z1 = -POCKET, LINK_T - POCKET
    cx = length - sv['off']
    pad = m.rrect2(cx, 0, sv['ear_len'] + 7.0, sv['W'] + 2 * clr + 8.0, 3.0)
    outline = m.union2(m.capsule2(0, 0, cx - sv['ear_len'] / 2, 0, 7.5, sv['W'] / 2 + clr + 4.0), pad)
    S = frame((length, 0, z1), (0, 0, 1), (1, 0, 0))
    f = m.cut(m.prism('z', outline, z0, z1), *(horn_cuts(clr) + [m.moved(c, S) for c in servo_cuts(sv, clr, 8.0)]))
    hw = sv['W'] / 2 + clr + 4.0
    return {'f': f, 'lo': [-7.5, -max(7.5, hw), z0], 'hi': [cx + sv['ear_len'] / 2 + 3.5, max(7.5, hw), z1], 'h': 0.3,
            'servos': {'elbow': S}, 'print': 'flat side down, pocket up'}


def forearm(clr, length):
    """The forearm: the elbow horn's pocket at one end, two M3 holes for the gripper at the other. Horn frame of the elbow."""
    z0, z1 = -POCKET, LINK_T - POCKET
    holes = [(length, GRIP_TAB[1]), (length, -GRIP_TAB[1])]
    outline = m.union2(m.capsule2(0, 0, length - 6, 0, 7.5, 7.5), m.rrect2(length, 0, 11.0, 2 * GRIP_TAB[1] + 9.0, 3.0))
    f = m.cut(m.prism('z', outline, z0, z1), *(horn_cuts(clr) + [m.cyl('z', p, 1.7, -10, 10) for p in holes]))
    hw = GRIP_TAB[1] + 4.5
    return {'f': f, 'lo': [-7.5, -hw, z0], 'hi': [length + 5.5, hw, z1], 'h': 0.3, 'holes': holes, 'print': 'flat side down, pocket up'}


def gripper_base(sv, clr, finger):
    """The gripper's body: the servo drops through, the fixed jaw stands on it. Top face at z = 0, shaft at the origin, jaws towards +x."""
    jaw_top = sv['horn_top'] - POCKET + LINK_T
    jaw_y = -(5.0 + 0.4)                                                    # the moving finger closes onto this face
    plate = m.union2(m.rrect2(-5.0, 0, 54.0, 24.0, 3.0), m.rrect2((20.0 + finger + 2.0) / 2, (-12.0 + jaw_y) / 2, finger + 2.0 - 20.0, jaw_y + 12.0, 1.0))
    jaw = m.box([24.0, -12.0, -1.0], [finger + 2.0, jaw_y, jaw_top])
    S = frame((0, 0, 0), (0, 0, 1), (1, 0, 0))                              # the servo's body lies back, away from the jaws
    holes = [(GRIP_TAB[0], GRIP_TAB[1]), (GRIP_TAB[0], -GRIP_TAB[1])]
    f = m.cut(m.union(m.prism('z', plate, -PLATE_T, 0), jaw), *([m.moved(c, S) for c in servo_cuts(sv, clr)] + [m.cyl('z', p, 1.7, -10, 10) for p in holes]))
    return {'f': f, 'lo': [-32.0, -12.0, -PLATE_T], 'hi': [finger + 2.0, 12.0, jaw_top], 'h': 0.3, 'servos': {'grip': S}, 'holes': holes,
            'jaw_y': jaw_y, 'print': 'plate flat, jaw standing up'}


def coupon(sv, clr):
    """A small test piece to print first: one servo slot with its screw holes, and one horn pocket."""
    cx = -sv['off']
    l, w = sv['ear_len'] + 8.0, sv['W'] + 2 * clr + 8.0
    plate = m.union2(m.rrect2(cx, 0, l, w, 3.0), m.rrect2(cx, w / 2 + 11.0, l, 22.0, 3.0))
    # the pocket opens on the top face here, so the piece prints flat with nothing hanging
    horn = [m.moved(c, m.mat(m.rot('x', 180), (cx - 6.0, w / 2 + 11.0, -POCKET))) for c in horn_cuts(clr)]
    f = m.cut(m.prism('z', plate, -PLATE_T, 0), *(servo_cuts(sv, clr) + horn))
    return {'f': f, 'lo': [cx - l / 2, -w / 2, -PLATE_T], 'hi': [cx + l / 2, w / 2 + 22.0, 0], 'h': 0.3, 'print': 'flat'}
