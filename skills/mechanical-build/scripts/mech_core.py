#!/usr/bin/env python3
"""Solid geometry for the mechanical parts: shapes as distance functions, a mesher, mesh checks and STL output.

A shape is a function f(P) -> d, where P is an (N, 3) array of points in millimetres and d is negative inside
the solid, positive outside. Shapes are combined with union, cut and both, then turned into a closed triangle
mesh on a fine grid. Flat faces are re-triangulated from their outline, so the files stay small.

Needs numpy and scipy. Uses scikit-image for the surface when it is installed, and its own mesher otherwise.
"""
import math
import struct

import numpy as np
from scipy.spatial import Delaunay

AX = {'x': 0, 'y': 1, 'z': 2}


# ---------------------------------------------------------------- shapes
def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    c, h = (lo + hi) / 2, (hi - lo) / 2

    def f(P):
        q = np.abs(P - c) - h
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0)
    return f


def _slab(d2, t, lo, hi):
    """A 2D distance d2 pushed out along one axis from lo to hi (t is the coordinate along that axis)."""
    dz = np.abs(t - (lo + hi) / 2) - (hi - lo) / 2
    return np.minimum(np.maximum(d2, dz), 0) + np.hypot(np.maximum(d2, 0), np.maximum(dz, 0))


def _uv(axis):
    a = AX[axis]
    return a, [(1, 2), (2, 0), (0, 1)][a]      # the two in-plane axes, in right-hand order


def cyl(axis, centre, r, lo, hi):
    """A cylinder along an axis. centre is its (u, v) position in the plane across that axis."""
    a, (u, v) = _uv(axis)

    def f(P):
        return _slab(np.hypot(P[:, u] - centre[0], P[:, v] - centre[1]) - r, P[:, a], lo, hi)
    return f


def prism(axis, sdf2, lo, hi):
    """Any 2D outline (a function of u and v) pushed out along an axis from lo to hi."""
    a, (u, v) = _uv(axis)

    def f(P):
        return _slab(sdf2(P[:, u], P[:, v]), P[:, a], lo, hi)
    return f


# 2D outlines for prism()
def rrect2(cu, cv, w, h, r=0.0):
    def g(u, v):
        qu, qv = np.abs(u - cu) - (w / 2 - r), np.abs(v - cv) - (h / 2 - r)
        return np.hypot(np.maximum(qu, 0), np.maximum(qv, 0)) + np.minimum(np.maximum(qu, qv), 0) - r
    return g


def circle2(cu, cv, r):
    return lambda u, v: np.hypot(u - cu, v - cv) - r


def capsule2(u0, v0, u1, v1, r0, r1):
    """A bar with round ends: radius r0 at (u0, v0), radius r1 at (u1, v1)."""
    h = math.hypot(u1 - u0, v1 - v0)
    du, dv = (u1 - u0) / h, (v1 - v0) / h
    b = (r0 - r1) / h
    a = math.sqrt(max(1e-9, 1 - b * b))

    def g(u, v):
        along = (u - u0) * du + (v - v0) * dv
        perp = np.abs(-(u - u0) * dv + (v - v0) * du)
        k = -b * perp + a * along
        d = a * perp + b * along - r0
        d = np.where(k < 0, np.hypot(perp, along) - r0, d)
        return np.where(k > a * h, np.hypot(perp, along - h) - r1, d)
    return g


def union2(*gs):
    return lambda u, v: np.minimum.reduce([g(u, v) for g in gs])


def union(*fs):
    return lambda P: np.minimum.reduce([f(P) for f in fs])


def cut(f, *holes):
    return lambda P: np.maximum.reduce([f(P)] + [-h(P) for h in holes])


def both(*fs):
    return lambda P: np.maximum.reduce([f(P) for f in fs])


def moved(f, M):
    """The shape f placed by the 4x4 matrix M (rotation or mirror, then shift)."""
    Mi = np.linalg.inv(np.asarray(M, float))
    R, t = Mi[:3, :3].T, Mi[:3, 3]
    return lambda P: f(P @ R + t)


# ---------------------------------------------------------------- placing things
def mat(rot=None, shift=(0, 0, 0)):
    M = np.eye(4)
    if rot is not None:
        M[:3, :3] = rot
    M[:3, 3] = shift
    return M


def rot(axis, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    a = AX[axis]
    R = np.eye(3)
    u, v = [(1, 2), (2, 0), (0, 1)][a]
    R[u, u], R[u, v], R[v, u], R[v, v] = c, -s, s, c
    return R


def rot_about(origin, direction, deg):
    """4x4 turn by deg about the line through origin along direction."""
    d = np.asarray(direction, float)
    d = d / np.linalg.norm(d)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    K = np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]])
    R = np.eye(3) * c + s * K + (1 - c) * np.outer(d, d)
    o = np.asarray(origin, float)
    return mat(R, o - R @ o)


def apply(M, P):
    P = np.asarray(P, float)
    return P @ np.asarray(M)[:3, :3].T + np.asarray(M)[:3, 3]


# ---------------------------------------------------------------- surface of a shape on a grid
def _field(f, lo, hi, h):
    n = [int(math.ceil((hi[i] - lo[i]) / h)) + 5 for i in range(3)]
    o = [lo[i] - 2 * h for i in range(3)]
    xs = [o[i] + h * np.arange(n[i]) for i in range(3)]
    V = np.empty(n)
    Y, Z = np.meshgrid(xs[1], xs[2], indexing='ij')
    yz = np.stack([Y.ravel(), Z.ravel()], axis=1)
    for i, x in enumerate(xs[0]):                       # one slice at a time keeps the memory small
        P = np.empty((len(yz), 3))
        P[:, 0] = x
        P[:, 1:] = yz
        V[i] = f(P).reshape(n[1], n[2])
    return V, np.array(o), n


_TETS = [(0, 1, 3, 7), (0, 3, 2, 7), (0, 2, 6, 7), (0, 6, 4, 7), (0, 4, 5, 7), (0, 5, 1, 7)]


def _tets(V, o, h):
    """Marching tetrahedra: the zero surface of V, without scikit-image."""
    n = V.shape
    idx = np.arange(V.size).reshape(n)
    cube = []
    for c in range(8):
        dx, dy, dz = c & 1, (c >> 1) & 1, (c >> 2) & 1
        cube.append(idx[dx:n[0] - 1 + dx, dy:n[1] - 1 + dy, dz:n[2] - 1 + dz].ravel())
    cube = np.stack(cube, axis=1)
    val = V.ravel()
    sgn = val[cube] < 0
    mixed = sgn.any(axis=1) & ~sgn.all(axis=1)
    cube = cube[mixed]
    tris, grads = [], []   # each row of tris: three edges, an edge is a pair of grid points; grads: which way is out
    corner = np.array([[c & 1, (c >> 1) & 1, (c >> 2) & 1] for c in range(8)], float)
    for t in _TETS:
        g = cube[:, t]
        s = val[g] < 0
        cnt = s.sum(axis=1)
        Minv = np.linalg.inv(corner[list(t[1:])] - corner[t[0]])
        gall = (val[g[:, 1:]] - val[g[:, :1]]) @ Minv.T
        for k in (1, 3):
            m = cnt == k
            if not m.any():
                continue
            gg, ss = g[m], s[m]
            lone = np.argmax(ss if k == 1 else ~ss, axis=1)
            rows = np.arange(len(gg))
            a = gg[rows, lone]
            rest = np.array([[j for j in range(4) if j != l] for l in range(4)])[lone]
            b = gg[rows[:, None], rest]
            tris.append(np.stack([np.stack([a, b[:, 0]], 1), np.stack([a, b[:, 1]], 1), np.stack([a, b[:, 2]], 1)], 1))
            grads.append(gall[m])
        m = cnt == 2
        if m.any():
            gg, ss = g[m], s[m]
            order = np.argsort(~ss, axis=1, kind='stable')      # the two inside points first
            gg = np.take_along_axis(gg, order, axis=1)
            i0, i1, o0, o1 = gg[:, 0], gg[:, 1], gg[:, 2], gg[:, 3]
            e = lambda p, q: np.stack([p, q], 1)
            tris.append(np.stack([e(i0, o0), e(i0, o1), e(i1, o1)], 1))
            tris.append(np.stack([e(i0, o0), e(i1, o1), e(i1, o0)], 1))
            grads += [gall[m], gall[m]]
    T = np.concatenate(tris, axis=0)                              # (m, 3, 2)
    E = np.sort(T.reshape(-1, 2), axis=1)
    key = E[:, 0].astype(np.int64) * V.size + E[:, 1]
    uq, inv = np.unique(key, return_inverse=True)
    p, q = uq // V.size, uq % V.size
    vp, vq = val[p], val[q]
    w = (vp / (vp - vq))[:, None]
    P = np.stack(np.unravel_index(p, n), 1) * (1 - w) + np.stack(np.unravel_index(q, n), 1) * w
    verts = o + h * P
    faces = inv.reshape(-1, 3)
    # face the triangles outward: along the direction in which the field grows inside their tetrahedron
    G = np.concatenate(grads, axis=0)
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    flip = (np.cross(b - a, c - a) * G).sum(axis=1) < 0
    faces[flip] = faces[flip][:, ::-1]
    return verts, faces


def _weld(verts, faces, tol=1e-4):
    key = np.round(verts / tol).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    faces = inv.reshape(-1)[faces]
    good = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
    return verts[first], faces[good]


def _inside_loops(pu, pv, eu0, ev0, eu1, ev1):
    """Even-odd test of points against a set of outline edges."""
    out = np.zeros(len(pu), bool)
    for s in range(0, len(pu), 4000):
        u, v = pu[s:s + 4000, None], pv[s:s + 4000, None]
        cross = (ev0 > v) != (ev1 > v)
        with np.errstate(divide='ignore', invalid='ignore'):
            xi = (eu1 - eu0) * (v - ev0) / (ev1 - ev0) + eu0
        out[s:s + 4000] = (np.sum(cross & (u < xi), axis=1) % 2) == 1
    return out


def _flatten(verts, faces):
    """Re-triangulate every flat face that lies in an axis plane from its outline only. Keeps the mesh closed."""
    verts = verts.copy()
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    nrm = np.cross(b - a, c - a)
    keep = np.ones(len(faces), bool)
    extra = []
    for ax in range(3):
        u, v = [(1, 2), (2, 0), (0, 1)][ax]
        co = verts[faces][:, :, ax]
        flat = (np.abs(co - co[:, :1]).max(axis=1) < 2e-3) & keep & (np.abs(nrm[:, ax]) > 0)
        if not flat.any():
            continue
        ids = np.nonzero(flat)[0]
        lvl = np.round(co[ids, 0] / 2e-3).astype(np.int64)
        sgn = np.sign(nrm[ids, ax]).astype(np.int64)
        for key in set(zip(lvl.tolist(), sgn.tolist())):
            grp = ids[(lvl == key[0]) & (sgn == key[1])]
            if len(grp) < 8:
                continue
            F = faces[grp]
            level = float(np.mean(verts[F.ravel(), ax]))
            E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
            Es = np.sort(E, axis=1)
            ek = Es[:, 0].astype(np.int64) * len(verts) + Es[:, 1]
            uq, inv, cnt = np.unique(ek, return_inverse=True, return_counts=True)
            bd = cnt[inv] == 1
            B = E[bd]                                     # outline edges, in the triangles' own direction
            if len(B) < 3 or (cnt > 2).any():
                continue
            bv = np.unique(B)
            if len(bv) >= len(np.unique(F)):              # nothing to gain
                continue
            pts = verts[bv][:, [u, v]]
            try:
                tri = Delaunay(pts)
            except Exception:
                continue
            S = tri.simplices
            pa, pb, pc = pts[S[:, 0]], pts[S[:, 1]], pts[S[:, 2]]
            ar = 0.5 * ((pb[:, 0] - pa[:, 0]) * (pc[:, 1] - pa[:, 1]) - (pb[:, 1] - pa[:, 1]) * (pc[:, 0] - pa[:, 0]))
            cen = (pa + pb + pc) / 3
            ok = (np.abs(ar) > 1e-9) & _inside_loops(cen[:, 0], cen[:, 1], verts[B[:, 0], u], verts[B[:, 0], v], verts[B[:, 1], u], verts[B[:, 1], v])
            S, ar = S[ok], ar[ok]
            if not len(S):
                continue
            # the triangles' turning direction in (u, v) must match the face normal
            want = key[1]
            S = np.where((np.sign(ar) == want)[:, None], S, S[:, ::-1])
            N = bv[S]
            NE = np.concatenate([N[:, [0, 1]], N[:, [1, 2]], N[:, [2, 0]]])
            nk = np.sort(NE, axis=1)
            nk = nk[:, 0].astype(np.int64) * len(verts) + nk[:, 1]
            nu, ninv, ncnt = np.unique(nk, return_inverse=True, return_counts=True)
            nb = NE[ncnt[ninv] == 1]
            old_area = 0.5 * np.abs(np.cross(b[grp] - a[grp], c[grp] - a[grp])[:, ax]).sum()
            same = (len(nb) == len(B) and (ncnt <= 2).all()
                    and set(map(tuple, nb.tolist())) == set(map(tuple, B.tolist()))
                    and abs(np.abs(ar).sum() - old_area) < 1e-6 * max(1.0, old_area))
            if not same:
                continue                                  # keep the fine triangles for this face
            verts[bv, ax] = level
            keep[grp] = False
            extra.append(N)
    faces = np.concatenate([faces[keep]] + extra) if extra else faces
    used = np.unique(faces)
    remap = -np.ones(len(verts), np.int64)
    remap[used] = np.arange(len(used))
    return verts[used], remap[faces]


def _unsliver(verts, faces, eps=1e-7, rounds=4):
    """Take out triangles with no area (three points in a line). Each is merged into the neighbour across its long side,
    which is split at the middle point instead, so the mesh stays closed."""
    faces = [tuple(int(x) for x in f) for f in faces]
    for _ in range(rounds):
        P = verts[np.array(faces)]
        area = 0.5 * np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
        bad = np.nonzero(area < eps)[0]
        if not len(bad):
            break
        edge = {}
        for i, (a, b, c) in enumerate(faces):
            edge[(a, b)], edge[(b, c)], edge[(c, a)] = i, i, i
        dead, new, touched = set(), [], set()
        for i in bad.tolist():
            if i in dead or i in touched:
                continue
            f = faces[i]
            ln = [np.linalg.norm(verts[f[(k + 1) % 3]] - verts[f[k]]) for k in range(3)]
            k = int(np.argmax(ln))
            u, v, w = f[k], f[(k + 1) % 3], f[(k + 2) % 3]           # w lies on the long side u-v
            j = edge.get((v, u))
            if j is None or j in dead or j in touched or j == i:
                continue
            g = faces[j]
            d = [x for x in g if x not in (u, v)]
            if len(d) != 1 or (w, d[0]) in edge or (d[0], w) in edge:
                continue
            d = d[0]
            dead.update((i, j))
            new += [(v, w, d), (w, u, d)]
            for x in (i, j):
                for e in ((faces[x][0], faces[x][1]), (faces[x][1], faces[x][2]), (faces[x][2], faces[x][0])):
                    n = edge.get((e[1], e[0]))
                    if n is not None:
                        touched.add(n)
        if not dead:
            break
        faces = [f for n, f in enumerate(faces) if n not in dead] + new
    return verts, np.array(faces, np.int64)


def mesh(f, lo, hi, h=0.4, simplify=True, own=False):
    """The closed surface of shape f inside the box lo..hi, on a grid of pitch h. Returns (vertices, triangles)."""
    V, o, n = _field(f, lo, hi, h)
    done = False
    if not own:
        try:
            from skimage.measure import marching_cubes
            verts, faces, _, _ = marching_cubes(V, level=0.0, spacing=(h, h, h))
            verts = verts.astype(float) + o
            faces = faces.astype(np.int64)
            done = True
        except Exception:
            done = False
    if not done:
        verts, faces = _tets(V, o, h)
    verts, faces = _weld(verts, faces)
    if volume(verts, faces) < 0:
        faces = faces[:, ::-1]
    if simplify:
        verts, faces = _flatten(verts, faces)
        v2, f2 = _unsliver(verts, faces)
        if closed(v2, f2) and abs(volume(v2, f2) - volume(verts, faces)) < 1e-6 * max(1.0, abs(volume(verts, faces))):
            verts, faces = v2, f2
    return verts, faces


# ---------------------------------------------------------------- mesh checks and files
def volume(verts, faces):
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    return float(np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6.0)


def closed(verts, faces):
    """True when every edge is shared by exactly two triangles that run along it in opposite directions."""
    E = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    fwd = E[:, 0].astype(np.int64) * (len(verts) + 1) + E[:, 1]
    back = E[:, 1].astype(np.int64) * (len(verts) + 1) + E[:, 0]
    uf, cf = np.unique(fwd, return_counts=True)
    return bool((cf == 1).all() and len(uf) == len(np.unique(back)) and np.array_equal(uf, np.unique(back)))


def pieces(verts, faces):
    """How many separate bodies the mesh has (a good part is one piece)."""
    parent = np.arange(len(verts))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    i = np.concatenate([faces[:, 0], faces[:, 1]])
    j = np.concatenate([faces[:, 1], faces[:, 2]])
    g = coo_matrix((np.ones(len(i)), (i, j)), shape=(len(verts), len(verts)))
    n, _ = connected_components(g, directed=False)
    return int(n)


def write_stl(path, verts, faces, name='part'):
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    n = np.cross(b - a, c - a)
    ln = np.linalg.norm(n, axis=1)
    n = n / np.where(ln > 0, ln, 1)[:, None]
    rec = np.zeros(len(faces), dtype=[('n', '<f4', 3), ('a', '<f4', 3), ('b', '<f4', 3), ('c', '<f4', 3), ('attr', '<u2')])
    rec['n'], rec['a'], rec['b'], rec['c'] = n, a, b, c
    with open(path, 'wb') as fh:
        fh.write((name[:79]).encode('ascii', 'replace').ljust(80, b' '))
        fh.write(struct.pack('<I', len(faces)))
        fh.write(rec.tobytes())


def read_stl(path):
    with open(path, 'rb') as fh:
        fh.read(80)
        n = struct.unpack('<I', fh.read(4))[0]
        rec = np.frombuffer(fh.read(50 * n), dtype=[('n', '<f4', 3), ('a', '<f4', 3), ('b', '<f4', 3), ('c', '<f4', 3), ('attr', '<u2')])
    P = np.concatenate([rec['a'], rec['b'], rec['c']]).astype(float)
    verts, inv = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    return verts, inv.reshape(3, n).T
