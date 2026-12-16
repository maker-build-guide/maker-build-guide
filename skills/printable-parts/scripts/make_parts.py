#!/usr/bin/env python3
"""Generate printable STL parts for a body install, sized from a short spec.

Usage:  python3 make_parts.py spec.json out_dir

Every part is a flat plate with cut-outs, so it prints flat on the bed without supports.
The script checks each mesh before writing it: closed (every edge shared by exactly two
triangles, in opposite directions), volume equal to the drawn outline times the thickness,
and small enough for the printer bed. It also writes parts.html, a print sheet that shows
each outline with its dimensions.

Needs numpy and scipy.
"""
import json
import math
import os
import struct
import sys

import numpy as np
from scipy.spatial import Delaunay


# ---------- 2D outlines ----------
def circle(cx, cy, r, seg=None):
    n = seg or max(24, int(2 * math.pi * r / 1.0))
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def rect(cx, cy, w, h):
    return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]


def rounded_rect(cx, cy, w, h, r):
    r = min(r, w / 2 - 0.01, h / 2 - 0.01)
    pts = []
    for (ox, oy, a0) in ((cx + w / 2 - r, cy - h / 2 + r, -90), (cx + w / 2 - r, cy + h / 2 - r, 0),
                         (cx - w / 2 + r, cy + h / 2 - r, 90), (cx - w / 2 + r, cy - h / 2 + r, 180)):
        for i in range(9):
            a = math.radians(a0 + 90 * i / 8)
            pts.append((ox + r * math.cos(a), oy + r * math.sin(a)))
    return pts


def area(poly):
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))


def densify(poly, step=1.2):
    out = []
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]
        n = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step)))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out


def inside(p, poly):
    x, y, c = p[0], p[1], False
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def dist_to_loop(p, loop):
    d = 1e9
    for i in range(len(loop)):
        a, b = loop[i], loop[(i + 1) % len(loop)]
        vx, vy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / (vx * vx + vy * vy + 1e-12)))
        d = min(d, math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy))
    return d


# ---------- extrusion ----------
def extrude(outer, holes, height):
    """Return (vertices, triangles) of the outline pushed up to the given height, and the outline's area."""
    for step in (1.2, 0.8, 0.5):
        loops = [densify(outer if area(outer) > 0 else outer[::-1], step)] + [densify(h, step) for h in holes]
        pts, edges = [], set()
        for lp in loops:
            base = len(pts)
            pts += lp
            for i in range(len(lp)):
                edges.add(frozenset((base + i, base + (i + 1) % len(lp))))
        xs, ys = [p[0] for p in loops[0]], [p[1] for p in loops[0]]
        gx = np.arange(min(xs) + 2.5, max(xs) - 1, 4.0)
        gy = np.arange(min(ys) + 2.5, max(ys) - 1, 4.0)
        for x in gx:
            for y in gy:
                p = (float(x) + 0.37, float(y) + 0.21)
                if inside(p, loops[0]) and not any(inside(p, h) for h in loops[1:]) and all(dist_to_loop(p, lp) > 1.6 for lp in loops):
                    pts.append(p)
        P = np.array(pts)
        tri = Delaunay(P).simplices
        keep = []
        for t in tri:
            c = P[t].mean(axis=0)
            if inside(c, loops[0]) and not any(inside(c, h) for h in loops[1:]):
                a, b, cc = P[t]
                twice_area = (b[0] - a[0]) * (cc[1] - a[1]) - (b[1] - a[1]) * (cc[0] - a[0])
                if abs(twice_area) < 1e-7:
                    continue                  # three points in a line: not a real triangle
                if twice_area < 0:
                    t = t[::-1]
                keep.append(tuple(int(v) for v in t))
        count = {}
        for t in keep:
            for i in range(3):
                e = frozenset((t[i], t[(i + 1) % 3]))
                count[e] = count.get(e, 0) + 1
        boundary = {e for e, n in count.items() if n == 1}
        if boundary == edges:
            break
    else:
        raise ValueError('could not mesh this outline cleanly')
    n = len(pts)
    V = [(p[0], p[1], 0.0) for p in pts] + [(p[0], p[1], float(height)) for p in pts]
    T = [(a, c, b) for a, b, c in keep] + [(a + n, b + n, c + n) for a, b, c in keep]
    for a, b, c in keep:                      # walls: each boundary edge, in the direction the top face uses it
        for u, v in ((a, b), (b, c), (c, a)):
            if frozenset((u, v)) in boundary:
                T += [(u, v, v + n), (u, v + n, u + n)]
    return np.array(V), np.array(T), area(loops[0]) - sum(abs(area(h)) for h in loops[1:])


def check(V, T, expected_volume):
    directed = {}
    for t in T:
        for i in range(3):
            e = (int(t[i]), int(t[(i + 1) % 3]))
            directed[e] = directed.get(e, 0) + 1
    closed = all(n == 1 for n in directed.values()) and all((b, a) in directed for (a, b) in directed)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    volume = float(np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6.0)
    return closed, volume, abs(volume - expected_volume) <= 0.01 * expected_volume


def write_stl(path, V, T):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    nrm = np.cross(b - a, c - a)
    nrm /= (np.linalg.norm(nrm, axis=1)[:, None] + 1e-12)
    with open(path, 'wb') as f:
        f.write(b'maker-build-guide part'.ljust(80, b' '))
        f.write(struct.pack('<I', len(T)))
        for i in range(len(T)):
            f.write(struct.pack('<12fH', *nrm[i], *a[i], *b[i], *c[i], 0))


# ---------- the parts ----------
def design(spec):
    cl = float(spec.get('clearance_mm', 0.3))
    rod = float(spec.get('rod_mm', 6)) + cl
    spk = float(spec.get('speaker_mm', 28))
    bx, bz = spec.get('box_inner_mm', [180, 120])
    n = int(spec.get('servos', 3))
    parts = []
    # 1. servo plate: the servo drops through the slot and its ears rest on the plate
    holes = [rect(0, 0, 23.0 + cl, 12.4 + cl), circle(-13.9, 0, 1.1), circle(13.9, 0, 1.1)]
    holes += [circle(x, y, 2.0) for x in (-18.5, 18.5) for y in (-11, 11)]
    parts.append({'file': 'servo_plate.stl', 'name': 'Servo plate', 'copies': n, 'thick': 3.0,
                  'outer': rounded_rect(0, 0, 46, 32, 4), 'holes': holes,
                  'use': 'One per servo. The servo body drops through the slot and its two ears screw to the plate with the servo\'s own screws. '
                         'The four corner holes take M3 or M4 screws, to bolt the plate flat to a lid, a wall or a frame. To hold a servo on the spine rod, '
                         'use the rod bracket from the Mechanics tab instead: it clamps on the rod between two nuts.',
                  'dims': ['46 x 32 mm, 3 mm thick', 'Servo slot %.1f x %.1f mm' % (23.0 + cl, 12.4 + cl), 'Screw holes 2.2 mm, 27.8 mm apart', 'Corner holes 4 mm']})
    # 2. rod flange: fixes the spine rod to the top of the post
    holes = [circle(0, 0, rod / 2)] + [circle(14 * math.cos(a), 14 * math.sin(a), 1.7) for a in (math.radians(90), math.radians(210), math.radians(330))]
    parts.append({'file': 'rod_flange.stl', 'name': 'Rod flange', 'copies': 2, 'thick': 5.0, 'outer': circle(0, 0, 20, 72), 'holes': holes,
                  'use': 'Two discs that clamp the box lid from both sides. The threaded spine rod passes through the centre hole and a nut tightens against each disc. '
                         'Three screws can fix a disc to the lid as well. Nothing is glued.',
                  'dims': ['40 mm across, 5 mm thick', 'Rod hole %.1f mm' % rod, 'Three 3.4 mm screw holes on a 28 mm circle']})
    # 3. speaker ring: holds the speaker against the fabric
    r_out = spk / 2 + 5
    holes = [circle(0, 0, spk / 2 - 2.0)] + [circle((r_out - 2.2) * math.cos(math.radians(a)), (r_out - 2.2) * math.sin(math.radians(a)), 0.9, 16) for a in range(45, 360, 90)]
    parts.append({'file': 'speaker_ring.stl', 'name': 'Speaker ring', 'copies': 1, 'thick': 2.0, 'outer': circle(0, 0, r_out, 96), 'holes': holes,
                  'use': 'Fix the speaker\'s rim to the ring with a ring of strong double-sided mounting tape (nothing on the cone), then fasten the ring inside the body '
                         'through the four small holes: small screws into a hard body, or stitched to a soft one.',
                  'dims': ['%.0f mm across, 2 mm thick' % (2 * r_out), 'Sound opening %.0f mm' % (spk - 4), 'Four 1.8 mm fixing holes']})
    # 4. electronics tray: screw the Pi and the servo driver down, strap the rest
    w, d = min(bx - 6, 174), min(bz - 6, 114)
    holes = []
    pi_c, pca_c = (w / 2 - 40, -d / 2 + 22), (w / 2 - 40, d / 2 - 20)
    holes += [circle(pi_c[0] + sx * 29, pi_c[1] + sy * 11.5, 1.4) for sx in (-1, 1) for sy in (-1, 1)]            # Pi Zero: 58 x 23 mm, M2.5
    holes += [circle(pca_c[0] + sx * 27.95, pca_c[1] + sy * 9.525, 1.4) for sx in (-1, 1) for sy in (-1, 1)]      # PCA9685: 55.9 x 19.05 mm
    holes += [rect(-w / 2 + 10, y, 3, 14) for y in (-d / 4, d / 4)] + [rect(-w / 2 + 96, y, 3, 14) for y in (-d / 4, d / 4)]   # power bank strap slots
    holes += [circle(0, d / 2 - 12, 9)]                                                                            # cable pass-through to the post
    parts.append({'file': 'electronics_tray.stl', 'name': 'Electronics tray', 'copies': 1, 'thick': 2.5, 'outer': rounded_rect(0, 0, w, d, 5), 'holes': holes,
                  'use': 'Sits in the bottom of the base box. The Pi Zero and the servo driver screw down with M2.5 screws and spacers. '
                         'The power bank is strapped through the four slots. The round hole lets cables up to the post.',
                  'dims': ['%.0f x %.0f mm, 2.5 mm thick' % (w, d), 'Pi Zero holes 58 x 23 mm', 'Servo driver holes 55.9 x 19.05 mm', 'Strap slots 3 x 14 mm']})
    return parts


def svg(part, scale=2.0):
    xs = [p[0] for p in part['outer']]
    ys = [p[1] for p in part['outer']]
    x0, y0, w, h = min(xs) - 3, min(ys) - 3, max(xs) - min(xs) + 6, max(ys) - min(ys) + 6
    def path(poly):
        return 'M' + ' L'.join('%.2f %.2f' % (x, -y) for x, y in poly) + ' Z'
    d = path(part['outer']) + ' ' + ' '.join(path(hh) for hh in part['holes'])
    return ('<svg viewBox="%.1f %.1f %.1f %.1f" role="img" aria-label="Outline of the %s, seen from above">'
            '<path d="%s" fill-rule="evenodd"/></svg>' % (x0, -(y0 + h), w, h, part['name'].lower(), d))


PAGE = '''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(title)s</title>
<style>
:root{--bg:#f4f2ee;--ink:#1d2430;--mut:#5d6675;--card:#fff;--line:#d9d5cc;--part:#3b6ea5;--warn:#6b4700;--warnbg:#fff1cc}
@media (prefers-color-scheme:dark){:root{--bg:#12161c;--ink:#e8ecf2;--mut:#9aa5b5;--card:#1b212a;--line:#2c3542;--part:#7fb2e6;--warn:#ffd88a;--warnbg:#3a2e12}}
body{margin:0;overflow-wrap:anywhere;background:var(--bg);color:var(--ink);font:16px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:900px;margin:0 auto;padding:12px}h1{font-size:1.15rem;margin:0 0 6px}h2{font-size:1rem;margin:0 0 4px}
.note{background:var(--warnbg);color:var(--warn);border-radius:8px;padding:8px 10px;font-size:.85rem;margin:8px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px;margin-top:10px}
svg{width:100%%;max-height:240px;display:block;margin:8px 0}svg path{fill:var(--part)}
ul{margin:.3rem 0 0;padding-left:1.2rem}.mut{color:var(--mut);font-size:.9rem}
</style></head><body><div class="wrap">
<h1>%(title)s</h1>
<div class="note"><strong>Designed and checked by a script, not printed or test-fitted.</strong> The meshes are closed and the sizes are exact, but nobody has printed these parts. Hole sizes are for typical parts: measure your own servo, rod and speaker first, and print one servo plate as a test before the rest.</div>
<div class="card"><strong>Print settings to start from</strong><ul><li>PLA or PETG, 0.2 mm layers, 3 walls, 20 percent infill.</li><li>Every part prints flat, with no supports.</li><li>If a hole is too tight, drill it out. If it is loose, print the part again with a smaller "clearance_mm".</li></ul></div>
%(cards)s
</div></body></html>'''


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    try:
        with open(sys.argv[1], encoding='utf-8') as f:
            spec = json.load(f)
    except OSError as e:
        print('NOT MADE: could not read %s: %s' % (sys.argv[1], e.strerror or e))
        return 1
    except ValueError as e:
        print('NOT MADE: %s is not valid JSON: %s' % (sys.argv[1], e))
        return 1
    if not isinstance(spec, dict):
        print('NOT MADE: the spec must be one JSON object {...}.')
        return 1
    errors = []

    def num(key, default, lo, hi, msg, whole=False):
        v = spec.get(key, default)
        ok = isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and lo <= v <= hi and (not whole or v == int(v))
        if not ok:
            errors.append(msg)
        return v if ok else default
    num('servos', 3, 1, 3, '"servos" must be a whole number from 1 to 3. These parts fit the base-box toy design (servos on a spine rod); they do not cover on-board builds such as walking robots or arms yet.', True)
    num('rod_mm', 6, 3, 12, '"rod_mm" must be a number between 3 and 12.')
    num('speaker_mm', 28, 20, 60, '"speaker_mm" must be a number between 20 and 60.')
    num('clearance_mm', 0.3, 0, 1, '"clearance_mm" must be a number between 0 and 1 (0.3 suits most printers).')
    bed = float(num('bed_mm', 180, 100, 400, '"bed_mm" is the printer bed size and must be a number between 100 and 400.'))
    b = spec.get('box_inner_mm', [180, 120])
    if not (isinstance(b, list) and len(b) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in b)
            and 176 <= b[0] <= 300 and 90 <= b[1] <= 250):
        errors.append('"box_inner_mm" must be [width, depth] in mm, from 176 x 90 to 300 x 250. The tray holds the Pi Zero and the power bank '
                      'side by side, which needs at least 176 mm; in a narrower box their screw holes and strap slots would overlap.')
    if 'title' in spec and not isinstance(spec['title'], str):
        errors.append('"title" must be text.')
    names = ('servo_plate', 'rod_flange', 'speaker_ring', 'electronics_tray')
    only = spec.get('only')
    if only is not None and not (isinstance(only, list) and only and all(x in names for x in only)):
        errors.append('"only" must be a list of part names from: %s.' % ', '.join(names))
    if errors:
        print('NOT MADE: %d problem(s):' % len(errors))
        for e in errors:
            print('  - ' + e)
        return 1
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    cards, bad = [], 0
    for p in design(spec):
        if only and p['file'][:-4] not in only:
            continue
        V, T, a2 = extrude(p['outer'], p['holes'], p['thick'])
        closed, vol, vol_ok = check(V, T, a2 * p['thick'])
        size = V.max(axis=0) - V.min(axis=0)
        fits = max(size[0], size[1]) <= bed
        ok = closed and vol_ok
        status = 'ok' if (ok and fits) else ('TOO BIG FOR A %d mm BED' % bed if ok else 'MESH FAILED CHECK')
        print('%-22s %s  %5.1f x %5.1f x %3.1f mm, %5.1f cm3, %5d triangles, closed=%s, volume matches=%s' % (
            p['file'], status, size[0], size[1], size[2], vol / 1000.0, len(T), closed, vol_ok))
        if not ok:
            bad += 1
            continue
        write_stl(os.path.join(out, p['file']), V, T)
        cards.append('<div class="card"><h2>%s <span class="mut">(%s, print %d)</span></h2>%s<p>%s</p><ul>%s</ul>%s</div>' % (
            p['name'], p['file'], p['copies'], svg(p), p['use'], ''.join('<li>%s</li>' % d for d in p['dims']),
            '' if fits else '<p class="mut">This part is larger than a %d mm bed. Print it in two halves or cut it from thin plywood.</p>' % bed))
    title = (spec.get('title') or 'Printable parts')
    with open(os.path.join(out, 'parts.html'), 'w', encoding='utf-8') as f:
        f.write(PAGE % {'title': title.replace('&', '&amp;').replace('<', '&lt;'), 'cards': '\n'.join(cards)})
    if bad:
        print('%d part(s) failed their mesh check and were not written.' % bad)
        return 1
    print('Wrote the STL files and parts.html to %s' % out)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except BrokenPipeError:
        raise
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError) as e:
        print('NOT MADE: the spec could not be read or has a value of the wrong type (%s: %s).' % (type(e).__name__, e))
        sys.exit(1)
