#!/usr/bin/env python3
"""A Mechanics page for a build that follows someone's published project (build-anything, "Start from an existing project").

It shows the author's own printable parts, one step at a time, so the builder can recognise each part, with the order of assembly in this guide's
own words and a link to the author's picture for every step. Part files (STL) say nothing about where a part sits, so from those alone the parts are
shown side by side. When the author also published an assembly file (3MF with the parts in their real places), the page shows the parts put together,
step by step, exactly where that file has them. A STEP assembly (the usual export from the author's CAD program) is read the same way; it needs the
free CAD library "cadquery-ocp" (pip install cadquery-ocp), and is read in a separate process so a bad file cannot take the build down.

usage: build_source_mech.py SPEC.json OUT_DIR     (also reached through build_mech.py when the spec has "kind": "source")
       build_source_mech.py --list FILE [FILE...] sizes of the author's STL files, and every piece of a 3MF file with its number, name, size and place
Prints BUILT and a summary, or NOT BUILT with what to fix."""
import base64
import html
import io
import json
import os
import re
import struct
import unicodedata
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
URL = re.compile(r'^https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/[^\s<>"\']*)?$')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from licences import credit_notes, licence_info  # noqa: E402  (which licences allow showing the author's files, and what they ask)
MAX_TRI = 40000
ASM_TRI = 110000                                            # all pieces of an assembly together
UNIT = {'micron': 0.001, 'millimeter': 1.0, 'centimeter': 10.0, 'inch': 25.4, 'foot': 304.8, 'meter': 1000.0}
PPATH = '{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path'
BANNED = re.compile(r'\b(hot glue|glue gun|super ?glue|sticky tape|cardboard|rubber band)\b', re.I)


def read_stl(path):
    """Triangles of an STL file as an (n, 3, 3) array. Binary or text."""
    with open(path, 'rb') as fh:
        raw = fh.read()
    if len(raw) >= 84:
        n = struct.unpack('<I', raw[80:84])[0]
        if 84 + 50 * n == len(raw) and n > 0:
            a = np.frombuffer(raw, dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), count=n, offset=84)
            return np.array(a['v'], dtype=np.float64)
    nums = re.findall(rb'vertex\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)', raw)
    if not nums or len(nums) % 3:
        raise ValueError('not a readable STL file')
    return np.array(nums, dtype=np.float64).reshape(-1, 3, 3)


def pack(tri, max_tri=MAX_TRI, min_cells=64):
    """Indexed, 16-bit mesh for the page; a very fine mesh is thinned by merging nearby corners until it is small enough to send."""
    lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
    span = float(max(1e-6, (hi - lo).max()))
    for cells in [c for c in (65535, 1024, 512, 256, 128, 64, 40, 24, 16) if c >= min_cells]:
        q = np.clip(np.round((tri.reshape(-1, 3) - lo) / span * cells), 0, cells).astype(np.int64)
        key = (q[:, 0] << 34) | (q[:, 1] << 17) | q[:, 2]
        uniq, inv = np.unique(key, return_inverse=True)
        f = inv.reshape(-1, 3)
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        if len(f) <= max_tri or cells == min_cells:
            verts = np.stack([(uniq >> 34) & 0x1ffff, (uniq >> 17) & 0x1ffff, uniq & 0x1ffff], 1).astype(np.float64) * (65535.0 / cells)
            big = len(uniq) > 65535
            return {'o': [float(v) for v in lo], 's': span / 65535.0, 'v': base64.b64encode(np.round(verts).astype('<u2').tobytes()).decode(),
                    'i': base64.b64encode(f.astype('<u4' if big else '<u2').tobytes()).decode(), 'big': big}, len(f), [float(v) for v in (hi - lo)]


class Bad(ValueError):
    """A problem with the file, already in plain words."""


def _mat(text):
    """A 3MF transform (12 numbers, rows of a 4x3 matrix for row vectors) as (R, t) with p' = p @ R + t."""
    if not text:
        return np.eye(3), np.zeros(3)
    v = [float(x) for x in text.split()]
    if len(v) != 12 or not all(np.isfinite(v)):
        raise Bad('a transform in it is not 12 numbers')
    return np.array(v[:9]).reshape(3, 3), np.array(v[9:])


def read_3mf(path):
    """Every placed piece of a 3MF file: [{'name', 'key', 'R', 't', 'item'}] and the meshes {key: (n, 3, 3) triangles in the piece's own
    coordinates}. A piece is one mesh in one place; the same mesh placed four times is four pieces. 'item' is the top-level object it came in."""
    try:
        return _read_3mf(path)
    except Bad:
        raise
    except (zipfile.BadZipFile, ET.ParseError, OSError, EOFError, KeyError, TypeError, ValueError, OverflowError, MemoryError, RecursionError, IndexError, Exception):
        raise Bad('the file is damaged or is not a 3MF file')


def _slicer_names(zf, infos):
    """Names and non-printing parts from a slicer's own settings file, when the 3MF was saved from Bambu Studio, Orca or PrusaSlicer."""
    names, parts, skip, slicer = {}, {}, set(), ''
    try:
        for key, who in (('Metadata/model_settings.config', 'Bambu Studio or Orca'), ('Metadata/Slic3r_PE_model.config', 'PrusaSlicer')):
            if key not in infos or infos[key].file_size > 20e6:
                continue
            slicer = who
            raw = zf.read(infos[key])
            if b'<!DOCTYPE' in raw or b'<!ENTITY' in raw:
                continue
            for o in ET.fromstring(raw).iter('object'):
                for md in o.findall('metadata'):
                    if md.get('key') == 'name' and md.get('value'):
                        names[o.get('id')] = md.get('value').strip()
                for pt in o.findall('part'):
                    if pt.get('subtype') not in (None, '', 'normal_part'):
                        skip.add((o.get('id'), pt.get('id')))
                    for md in pt.findall('metadata'):
                        if md.get('key') == 'name' and md.get('value'):
                            parts[(o.get('id'), pt.get('id'))] = md.get('value').strip()
    except Exception:
        pass
    return names, parts, skip, slicer


def _read_3mf(path):
    with zipfile.ZipFile(path) as zf:
        infos = {i.filename.lstrip('/'): i for i in zf.infolist()}
        if sum(i.file_size for i in infos.values()) > 150e6:
            raise Bad('it unpacks to more than 150 MB, too big to read here')
        models = {}

        def load(name):
            key = name.lstrip('/')
            if key in models:
                return models[key]
            if key not in infos:
                raise Bad('it refers to %s, which is not inside it' % key[:60])
            raw = zf.read(infos[key])
            if raw[:2] in (b'\xff\xfe', b'\xfe\xff') or b'<!DOCTYPE' in raw or b'<!ENTITY' in raw:
                raise Bad('it is not a plain 3MF model')
            m = {'unit': 1.0, 'objects': {}, 'items': []}
            for ev, el in ET.iterparse(io.BytesIO(raw), events=('start', 'end')):
                tag = el.tag.rsplit('}', 1)[-1]
                if ev == 'start':
                    if tag == 'model':
                        m['unit'] = UNIT.get(el.get('unit', 'millimeter'), 1.0)
                    continue
                if tag == 'object':
                    tri, comps = None, []
                    for ch in el:
                        ct = ch.tag.rsplit('}', 1)[-1]
                        if ct == 'mesh':
                            vs, ts = [], []
                            for g in ch:
                                gt = g.tag.rsplit('}', 1)[-1]
                                try:
                                    if gt == 'vertices':
                                        vs = [(float(v.get('x')), float(v.get('y')), float(v.get('z'))) for v in g]
                                    elif gt == 'triangles':
                                        ts = [(int(v.get('v1')), int(v.get('v2')), int(v.get('v3'))) for v in g]
                                except (TypeError, ValueError, OverflowError):
                                    raise Bad('a mesh in it is broken')
                            if vs and ts:
                                va, ta = np.array(vs, dtype=np.float64), np.array(ts, dtype=np.int64)
                                if abs(ta).max() > 2 ** 40 or ta.min() < 0 or ta.max() >= len(va) or not np.isfinite(va).all():
                                    raise Bad('a mesh in it is broken')
                                tri = va[ta]
                        elif ct == 'components':
                            for c in ch:
                                comps.append((c.get('objectid'), _mat(c.get('transform')), c.get(PPATH)))
                    m['objects'][el.get('id')] = {'name': (el.get('name') or '').strip(), 'tri': tri, 'comps': comps, 'aid': el.get('type') in ('support', 'solidsupport')}
                    el.clear()
                elif tag == 'item':
                    m['items'].append((el.get('objectid'), _mat(el.get('transform')), el.get(PPATH)))
            models[key] = m
            return m

        root, lower = None, {k.lower(): k for k in infos}
        if '_rels/.rels' in lower:
            raw = zf.read(infos[lower['_rels/.rels']])
            if not (b'<!DOCTYPE' in raw or b'<!ENTITY' in raw):
                for el in ET.fromstring(raw).iter():
                    if str(el.get('Type', '')).endswith('/3dmodel'):
                        root = lower.get(str(el.get('Target', '')).lstrip('/').lower())
        if root not in infos:
            root = lower.get('3d/3dmodel.model') or next((k for k in sorted(infos, key=lambda k: k.count('/')) if k.lower().endswith('.model')), None)
        if root is None:
            raise Bad('there is no 3D model inside it')
        snames, sparts, sskip, slicer = _slicer_names(zf, infos)
        top = load(root)
        pieces, meshes, calls = [], {}, [0]

        def walk(mkey, oid, R, t, name, depth, item, top_id):
            calls[0] += 1
            if depth > 16 or len(pieces) >= 2000 or calls[0] > 20000:
                raise Bad('it has too many nested or placed pieces')
            m = load(mkey)
            o = m['objects'].get(oid)
            if o is None:
                raise Bad('it places an object that is not defined')
            if o['aid'] or (top_id, oid) in sskip:
                return                                      # supports, modifiers and cut-out shapes are not parts of the build
            nm = sparts.get((top_id, oid)) or o['name'] or name
            if o['tri'] is not None:
                meshes[(mkey.lstrip('/'), oid)] = o['tri']
                pieces.append({'name': nm, 'key': (mkey.lstrip('/'), oid), 'R': R, 't': t, 'item': item})
            for cid, (cR, ct), cpath in o['comps']:
                walk(cpath or mkey, cid, cR @ R, ct @ R + t, nm, depth + 1, item, top_id)

        for n, (oid, (R, t), ipath) in enumerate(top['items']):
            walk(ipath or root, oid, R, t, snames.get(oid, ''), 0, n, oid)
    if not pieces:
        raise Bad('it has no parts placed in it')
    u = top['unit']
    for i, pc in enumerate(pieces):
        pc['R'], pc['t'] = pc['R'] * u, pc['t'] * u
        pc['name'] = (clean(pc['name'])[:60].strip() or 'piece %d' % i)
        pc['slicer'] = slicer
        pts = meshes[pc['key']].reshape(-1, 3) @ pc['R'] + pc['t']
        pc['lo'], pc['hi'] = pts.min(0), pts.max(0)
    return pieces, meshes


class NeedCad(Bad):
    """The CAD library for STEP files is not installed."""


STEP_CHILD = r"""
import json, sys
try:
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (3 * 1024 ** 3, 3 * 1024 ** 3))        # a tiny file can describe a huge shape
except Exception:
    pass
try:
    import ctypes, signal
    ctypes.CDLL(None).prctl(1, signal.SIGKILL)                                    # do not outlive the build that started this
except Exception:
    pass
import numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString, TCollection_AsciiString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_Label, TDF_Tool
try:
    from OCP.TDF import TDF_LabelSequence as Seq
except ImportError:
    from OCP.collections import Sequence_TDF_Label as Seq
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
from OCP.IFSelect import IFSelect_RetDone
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.TopoDS import TopoDS
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
to_face = getattr(TopoDS, 'Face_s', None) or TopoDS.Face
src, out = sys.argv[1], sys.argv[2]
KIND = 'fcstd' if src.lower().endswith('.fcstd') else 'iges' if src.lower().endswith(('.igs', '.iges')) else 'step'
tool = None
if KIND != 'fcstd':
    doc = TDocStd_Document(TCollection_ExtendedString('mbg'))
    if KIND == 'iges':
        from OCP.IGESCAFControl import IGESCAFControl_Reader
        rd = IGESCAFControl_Reader(); rd.SetNameMode(True)
    else:
        rd = STEPCAFControl_Reader(); rd.SetNameMode(True)
    if rd.ReadFile(src) != IFSelect_RetDone:
        print('MBG-BAD it is not a readable %s file' % KIND.upper()); sys.exit(3)
    rd.Transfer(doc)
    tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
def name(l):
    n = TDataStd_Name()
    try:
        v = n.Get().ToExtString().strip() if l.FindAttribute(TDataStd_Name.GetID_s(), n) else ''
    except Exception:
        return ''
    # names the CAD kernel makes up for a part its author left unnamed
    return '' if v.startswith('=>[') or v.upper() in ('SOLID', 'COMPOUND', 'COMPSOLID', 'SHELL', 'FACE', 'OPEN CASCADE STEP TRANSLATOR') else v
def entry(l):
    a = TCollection_AsciiString(); TDF_Tool.Entry_s(l, a); return a.ToCString()
def mat(tr):
    return np.array([[tr.Value(r, c) for c in (1, 2, 3, 4)] for r in (1, 2, 3)], dtype=float)
geo, pieces, calls = {}, [], [0]
def mesh(l):
    k = entry(l)
    if k in geo:
        return k
    return mesh_shape(k, tool.GetShape_s(l))
def mesh_shape(k, sh):
    if k in geo:
        return k
    bb = Bnd_Box(); BRepBndLib.Add_s(sh, bb, False)
    if bb.IsVoid():
        geo[k] = None; return k
    a, b = bb.CornerMin(), bb.CornerMax()
    diag = ((b.X() - a.X()) ** 2 + (b.Y() - a.Y()) ** 2 + (b.Z() - a.Z()) ** 2) ** 0.5
    if diag > 150:
        # the quick box counts whole curves and control points (a servo lead can read as 20 m): measure the shape itself,
        # so the mesh fineness below (and the size check) follow the real part
        bb = Bnd_Box(); BRepBndLib.AddOptimal_s(sh, bb, False, False)
        a, b = bb.CornerMin(), bb.CornerMax()
        diag = ((b.X() - a.X()) ** 2 + (b.Y() - a.Y()) ** 2 + (b.Z() - a.Z()) ** 2) ** 0.5
    if diag > 5000:
        print('MBG-BAD a part in it is over 5 metres across: wrong units, or not a small build'); sys.exit(3)
    BRepMesh_IncrementalMesh(sh, max(0.15, diag / 1500.0), False, 0.4, True)
    tris = []
    ex = TopExp_Explorer(sh, TopAbs_FACE)
    while ex.More():
        loc = TopLoc_Location(); tr = BRep_Tool.Triangulation_s(to_face(ex.Current()), loc)
        if tr is not None and tr.NbTriangles() > 0:
            pts = np.array([[q.X(), q.Y(), q.Z()] for q in (tr.Node(i) for i in range(1, tr.NbNodes() + 1))], dtype=float)
            m = mat(loc.Transformation()); pts = pts @ m[:, :3].T + m[:, 3]
            idx = np.array([[t.Value(1), t.Value(2), t.Value(3)] for t in (tr.Triangle(i) for i in range(1, tr.NbTriangles() + 1))], dtype=np.int64) - 1
            tris.append(pts[idx])
        ex.Next()
    geo[k] = np.concatenate(tris) if tris else None
    return k
def walk(l, loc, path, item, depth):
    calls[0] += 1
    if depth > 24 or calls[0] > 20000 or len(pieces) >= 2000:
        print('MBG-BAD it has too many nested or placed pieces'); sys.exit(3)
    nm = name(l); ref = TDF_Label()
    if tool.IsReference_s(l):
        loc = loc.Multiplied(tool.GetLocation_s(l)); tool.GetReferredShape_s(l, ref); l2 = ref
    else:
        l2 = l
    nm2 = name(l2)
    # CAD exports name an occurrence "part:1" and the part itself "part": keep the plain one
    label = nm2 or nm
    if tool.IsAssembly_s(l2):
        ch = Seq(); tool.GetComponents_s(l2, ch)
        for i in range(1, ch.Length() + 1):
            walk(ch.Value(i), loc, path + [label or nm], item, depth + 1)
        return
    if KIND == 'iges':
        # an IGES file carries no assembly tree: one solid is one piece
        from OCP.TopAbs import TopAbs_SOLID, TopAbs_SHELL
        sh = tool.GetShape_s(l2); ex = TopExp_Explorer(sh, TopAbs_SOLID); n = 0; m = mat(loc.Transformation())
        if not ex.More():
            # surfaces only (common in IGES): stitch touching faces into closed parts first
            from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing
            sw = BRepBuilderAPI_Sewing(0.01); sw.Add(sh); sw.Perform(); sh = sw.SewedShape(); ex = TopExp_Explorer(sh, TopAbs_SHELL)
        while ex.More():
            k = entry(l2) + ':%d' % n; mesh_shape(k, ex.Current()); n += 1
            if geo.get(k) is not None:
                pieces.append({'name': (label + ' ' if label else 'solid ') + str(n), 'occ': nm, 'path': [p for p in path + [label] if p], 'key': k, 'R': m[:, :3].T.tolist(), 't': m[:, 3].tolist(), 'item': item})
            ex.Next()
        if n:
            return
    k = mesh(l2)
    if geo[k] is None:
        return
    m = mat(loc.Transformation())
    pieces.append({'name': label, 'occ': nm, 'path': [p for p in path if p], 'key': k, 'R': m[:, :3].T.tolist(), 't': m[:, 3].tolist(), 'item': item})
def fcstd():
    # A FreeCAD file: a zip of Document.xml (objects, their placements and groups), GuiDocument.xml (what is shown) and one BRep file per shape
    import zipfile, tempfile, os, math
    import xml.etree.ElementTree as ET
    from OCP.BRepTools import BRepTools
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Shape
    zf = zipfile.ZipFile(src)
    infos = {i.filename: i for i in zf.infolist()}
    if 'Document.xml' not in infos:
        print('MBG-BAD it is not a FreeCAD file'); sys.exit(3)
    if sum(i.file_size for i in infos.values()) > 600e6:
        print('MBG-BAD it unpacks to more than 600 MB, too big to read here'); sys.exit(3)
    def xml(nm):
        raw = zf.read(infos[nm])
        if b'<!DOCTYPE' in raw or b'<!ENTITY' in raw:
            print('MBG-BAD it is not a plain FreeCAD file'); sys.exit(3)
        return ET.fromstring(raw)
    root = xml('Document.xml')
    types = {o.get('name'): o.get('type') for o in root.iter('Object') if o.get('type')}
    data = {}
    for o in root.iter('Object'):
        if o.get('type') is not None:
            continue
        props = {}
        for pr in o.iter('Property'):
            nm = pr.get('name'); props[nm] = pr
        data[o.get('name')] = props
    shown = {}
    if 'GuiDocument.xml' in infos:
        for vp in xml('GuiDocument.xml').iter('ViewProvider'):
            for pr in vp.iter('Property'):
                if pr.get('name') == 'Visibility':
                    b = pr.find('Bool'); shown[vp.get('name')] = b is not None and b.get('value') == 'true'
    def vis(n):
        if n in shown:
            return shown[n]
        pr = data.get(n, {}).get('Visibility')
        b = pr.find('Bool') if pr is not None else None
        return True if b is None else b.get('value') == 'true'
    def label(n):
        pr = data.get(n, {}).get('Label'); st = pr.find('String') if pr is not None else None
        return (st.get('value') if st is not None else '') or n
    def links(n, prop):
        pr = data.get(n, {}).get(prop)
        if pr is None:
            return []
        out = [l.get('value') for l in pr.iter('Link') if l.get('value')]
        out += [l.get('name') for l in pr.iter('XLink') if l.get('name') and not l.get('file')]     # a link inside this same file
        return out
    def placement(n, prop='Placement'):
        pr = data.get(n, {}).get(prop); pp = pr.find('PropertyPlacement') if pr is not None else None
        if pp is None:
            return np.eye(3), np.zeros(3)
        x, y, z, w = (float(pp.get(q, 0)) for q in ('Q0', 'Q1', 'Q2', 'Q3'))
        nrm = math.sqrt(x * x + y * y + z * z + w * w) or 1.0; x, y, z, w = x / nrm, y / nrm, z / nrm, w / nrm
        Rc = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                       [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                       [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        return Rc.T, np.array([float(pp.get(q, 0)) for q in ('Px', 'Py', 'Pz')])    # row vectors: p' = p @ R + t
    def shape_file(n):
        pr = data.get(n, {}).get('Shape'); pt = pr.find('Part') if pr is not None else None
        f = pt.get('file') if pt is not None else None
        return f if f in infos else None
    CONTAINERS = ('App::Part', 'App::DocumentObjectGroup', 'App::LinkGroup')
    SKIP = ('Sketcher::', 'App::Origin', 'App::Plane', 'App::Line', 'App::Point', 'PartDesign::Plane', 'PartDesign::Line', 'PartDesign::Point',
            'PartDesign::CoordinateSystem', 'PartDesign::ShapeBinder', 'PartDesign::SubShapeBinder', 'Spreadsheet::', 'App::TextDocument', 'App::Annotation')
    inside, parent = set(), {}
    for n, t in types.items():
        if t == 'PartDesign::Body':
            inside.update(links(n, 'Group'))                       # a body's features: the body's own shape already holds them
        if t in CONTAINERS:
            for c in links(n, 'Group'):
                parent.setdefault(c, n)
    tmp = tempfile.mkdtemp()
    def read_shape(f):
        path = os.path.join(tmp, 'x.brp' if f.lower().endswith('.brp') else 'x.bin')
        with open(path, 'wb') as fh:
            fh.write(zf.read(infos[f]))
        sh = TopoDS_Shape()
        try:
            if path.endswith('.brp'):
                ok = BRepTools.Read_s(sh, path, BRep_Builder())
            else:
                from OCP.BinTools import BinTools
                ok = BinTools.Read_s(sh, path)
        except Exception:
            ok = False
        return sh if ok is not False and not sh.IsNull() else None
    def comp(A, B):                                                   # apply A, then B (row vectors: p' = p @ R + t)
        return A[0] @ B[0], A[1] @ B[0] + B[1]
    I = (np.eye(3), np.zeros(3))
    def emit(n, frame, path, override=None, via_link=False, depth=0, as_name=None):
        # draw object n inside `frame` (its parent's placement in the world); override: a link's placement, used instead of n's own
        calls[0] += 1
        if depth > 24 or calls[0] > 20000:
            print('MBG-BAD it has too many nested or linked objects'); sys.exit(3)
        t = types.get(n, '')
        if not via_link and not vis(n):
            return
        if any(t.startswith(sk) for sk in SKIP) or n in inside:
            return
        if t == 'App::Link':
            target = (links(n, 'LinkedObject') or [None])[0]
            if target and target in types:
                emit(target, frame, path, override=placement(n), via_link=True, depth=depth + 1, as_name=label(n))
            return
        if t in CONTAINERS:
            own = override if override is not None else (placement(n) if t in ('App::Part', 'App::LinkGroup') else I)
            inner = comp(own, frame)
            for c in links(n, 'Group'):
                emit(c, inner, path + [as_name or label(n)], depth=depth + 1)
            return
        f = shape_file(n)
        if not f:
            return
        if len(pieces) >= 2000:
            print('MBG-BAD it has too many placed pieces'); sys.exit(3)
        if f not in geo:
            sh = read_shape(f)
            if sh is None:
                geo[f] = None
            else:
                mesh_shape(f, sh)
        if geo.get(f) is None:
            return
        # a stored shape already carries the object's own placement; a link puts the object at the link's placement instead
        R, tt = frame
        if override is not None:
            Rs, ts = placement(n); undo = (Rs.T, -ts @ Rs.T)
            R, tt = comp(comp(undo, override), frame)
        pieces.append({'name': as_name or label(n), 'occ': n, 'path': [p for p in path if p], 'key': f, 'R': R.tolist(), 't': tt.tolist(), 'item': 0})
    roots = [n for n in types if n not in parent and n not in inside]
    try:
        for n in roots:
            emit(n, I, [])
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
free = Seq() if tool is not None else None
if tool is not None:
    tool.GetFreeShapes(free)
try:
    if KIND == 'fcstd':
        fcstd()
    for i in range(1, free.Length() + 1 if free is not None else 1):
        walk(free.Value(i), TopLoc_Location(), [], i - 1, 0)
except MemoryError:
    print('MBG-BAD it needs more memory than is available here: too detailed to show'); sys.exit(3)
keys = [k for k in geo if geo[k] is not None]
np.savez(out, meta=np.array(json.dumps({'pieces': pieces, 'keys': keys})), **{'g%d' % i: geo[k].astype(np.float32) for i, k in enumerate(keys)})
print('MBG-OK')
"""


def read_step(path):
    """Every placed piece of a STEP assembly, in the same form as read_3mf. The CAD kernel runs in its own process: it is native code reading
    a file from the internet, so a crash or a hang there must end as a plain message here."""
    if os.path.getsize(path) > 120e6:
        raise Bad('it is over 120 MB, too big to read here')
    try:
        if os.environ.get('MBG_NO_CAD'):
            raise ImportError('switched off for a test')
        import OCP  # noqa: F401
    except Exception:
        raise NeedCad('STEP, IGES and FreeCAD files need the free CAD library, which is not installed. Install it once with: pip install cadquery-ocp (add --break-system-packages if pip asks), then build again')
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, 'step.npz')
        try:
            r = subprocess.run([sys.executable, '-I', '-c', STEP_CHILD, os.path.abspath(path), out], capture_output=True, text=True, errors='replace', timeout=240)
        except subprocess.TimeoutExpired:
            raise Bad('it took more than four minutes to read, too complex to show here')
        said = [ln[8:] for ln in (r.stdout or '').splitlines() if ln.startswith('MBG-BAD ')]
        if said and r.returncode != 0:
            raise Bad(clean(said[0])[:100])
        if r.returncode != 0 or not os.path.exists(out):
            raise Bad('the CAD library could not read it (the file is damaged, or too big or detailed to show here)')
        with np.load(out, allow_pickle=False) as z:
            meta = json.loads(str(z['meta']))
            meshes = {('step', k): np.array(z['g%d' % i], dtype=np.float64) for i, k in enumerate(meta['keys'])}
    pieces = []
    for i, pc in enumerate(meta['pieces']):
        q = {'name': (clean(pc['name'])[:60].strip() or 'unnamed piece %d' % i), 'path': [clean(x)[:60].strip() for x in pc['path'] if clean(x).strip()][-6:], 'key': ('step', pc['key']),
             'R': np.array(pc['R'], dtype=np.float64), 't': np.array(pc['t'], dtype=np.float64), 'item': int(pc['item']), 'slicer': ''}
        pts = meshes[q['key']].reshape(-1, 3) @ q['R'] + q['t']
        q['lo'], q['hi'] = pts.min(0), pts.max(0)
        pieces.append(q)
    if not pieces:
        raise Bad('it has no parts placed in it')
    return pieces, meshes


def clean(v):
    """A name from a file, safe to print on one line: control and invisible characters become spaces."""
    return re.sub(r'\s+', ' ', ''.join(' ' if unicodedata.category(c)[0] in 'CZ' else c for c in str(v))).strip()


def same_name(a, b):
    f = lambda v: clean(unicodedata.normalize('NFKC', str(v))).casefold()[:60].strip()
    return f(a) == f(b)


CAD_EXT = ('.step', '.stp', '.igs', '.iges', '.fcstd')


def is_step(path):
    """A file read by the CAD library: STEP, IGES or FreeCAD."""
    return str(path).lower().endswith(CAD_EXT)


def read_assembly(path, up='z'):
    """A 3MF or STEP assembly, turned so that z points up (CAD programs such as Fusion export with y up)."""
    pieces, meshes = read_step(path) if is_step(path) else read_3mf(path)
    for pc in pieces:
        pc.setdefault('path', [])
    if up == 'y':
        T = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])       # row vectors: (x, y, z) -> (x, -z, y)
        for pc in pieces:
            pc['R'], pc['t'] = pc['R'] @ T, pc['t'] @ T
            pts = meshes[pc['key']].reshape(-1, 3) @ pc['R'] + pc['t']
            pc['lo'], pc['hi'] = pts.min(0), pts.max(0)
    return pieces, meshes


def groups_of(pieces):
    """Sub-assemblies by name: {name: [piece numbers]} for every named group that holds more than one piece."""
    g = {}
    for i, pc in enumerate(pieces):
        for nm in pc.get('path') or []:
            g.setdefault(nm, []).append(i)
    return {k: v for k, v in g.items() if 1 < len(v) < len(pieces)}


def _sample(pc, meshes, n=1500):
    v = meshes[pc['key']].reshape(-1, 3)
    return v[:: max(1, len(v) // n)] @ pc['R'] + pc['t']


def _flat(groups):
    """groups: [(lo, hi, points)]. True when all rest on one flat bed and they are not joined into one touching whole."""
    if len(groups) < 2:
        return False
    floor = min(g[0][2] for g in groups)
    if any(g[0][2] - floor > 1.5 for g in groups):
        return False
    n = len(groups)
    if n > 120:
        return True
    link = list(range(n))

    def find(a):
        while link[a] != a:
            a = link[a]
        return a
    for a in range(n):
        for b in range(a + 1, n):
            (alo, ahi, ap), (blo, bhi, bp) = groups[a], groups[b]
            if any(alo[k] - 0.6 > bhi[k] or blo[k] - 0.6 > ahi[k] for k in (0, 1, 2)):
                continue
            near = bp[np.all((bp > alo - 0.6) & (bp < ahi + 0.6), 1)][:400]
            if len(near) and len(ap) and float(np.min(np.linalg.norm(ap[None, :, :] - near[:, None, :], axis=2))) < 0.6:
                link[find(a)] = find(b)
    return len({find(a) for a in range(n)}) > 1


def laid_flat(pieces, meshes):
    """True when the file is a print plate: the objects (or, in a single object, its pieces) all rest on one flat bed with gaps between them.
    That is how files are arranged for printing, not how the parts sit in the finished build. Parts of a real assembly that all stand on the
    floor touch each other; parts on a plate do not."""
    items = {}
    for pc in pieces:
        items.setdefault(pc['item'], []).append(pc)
    def group(pcs):
        return (np.min([p['lo'] for p in pcs], 0), np.max([p['hi'] for p in pcs], 0), np.concatenate([_sample(p, meshes, max(200, 1500 // len(pcs))) for p in pcs]))
    if len(items) > 1:
        return _flat([group(v) for v in items.values()])
    return _flat([group([p]) for p in pieces])


def loose(pieces):
    """Names of pieces that touch no other piece (boxes grown by 2 mm): a sign of an exploded view."""
    out = []
    for i, a in enumerate(pieces):
        if len(pieces) > 1 and not any(j != i and all(a['lo'][k] - 2 <= b['hi'][k] and b['lo'][k] - 2 <= a['hi'][k] for k in (0, 1, 2)) for j, b in enumerate(pieces)):
            out.append(a['name'])
    return out


def list_files(paths):
    """Sizes for matching a design to the author's: each STL's box, each placed piece of a 3MF."""
    bad = 0
    for path in paths:
        print(os.path.basename(path) + ':')
        try:
            if path.lower().endswith('.3mf') or is_step(path):
                pieces, meshes = read_assembly(path)
                lo, hi = np.min([pc['lo'] for pc in pieces], 0), np.max([pc['hi'] for pc in pieces], 0)
                print('  %d piece%s; the whole model is %.1f x %.1f x %.1f mm%s' % ((len(pieces), '' if len(pieces) == 1 else 's') + tuple(hi - lo) + ((' (saved from %s)' % pieces[0]['slicer'],) if pieces[0]['slicer'] else ('',))))
                first, specks = {}, 0
                for i, pc in enumerate(pieces):
                    if max(pc['hi'] - pc['lo']) < 2.5 and pc.get('path'):
                        specks += 1
                        continue                            # a resistor on a circuit board: reached through its group
                    same = first.setdefault(pc['key'], i)
                    print('  piece %d  "%s"  size %.1f x %.1f x %.1f mm  centre at (%.1f, %.1f, %.1f)  %d triangles%s%s' % (
                        (i, pc['name']) + tuple(pc['hi'] - pc['lo']) + tuple((pc['lo'] + pc['hi']) / 2) + (len(meshes[pc['key']]), '  in "%s"' % pc['path'][-1] if pc.get('path') else '',
                                                                                                           '  same shape as piece %d' % same if same != i else '')))
                if specks:
                    print('  (%d pieces under 2.5 mm are not listed one by one: they belong to the groups below.)' % specks)
                seen, shown = set(), 0
                for nm, ids in sorted(groups_of(pieces).items(), key=lambda kv: (kv[1][0], -len(kv[1]))):
                    glo, ghi = np.min([pieces[i]['lo'] for i in ids], 0), np.max([pieces[i]['hi'] for i in ids], 0)
                    if tuple(ids) in seen or max(ghi - glo) < 8 or shown >= 30:
                        continue                            # the same group under a second name, or a speck on a circuit board
                    seen.add(tuple(ids)); shown += 1
                    runs, a0 = [], ids[0]
                    for a, b in zip(ids, ids[1:] + [None]):
                        if b != a + 1:
                            runs.append('%d' % a0 if a0 == a else '%d-%d' % (a0, a)); a0 = b
                    print('  group "%s": %d pieces (numbers %s), %.1f x %.1f x %.1f mm. Give a part the whole group with "pieces": ["%s"].' % ((nm, len(ids), ', '.join(runs[:12]) + (' ...' if len(runs) > 12 else '')) + tuple(ghi - glo) + (nm,)))
                if is_step(path):
                    print('  CAD FILE: sizes are as exported. If the author\'s pictures show the robot standing along y instead of z, add "up": "y" to "assembly".')
                elif laid_flat(pieces, meshes):
                    print('  LAID FLAT: the parts lie on one flat bed with gaps between them. This is a print plate, not the parts put together: it cannot be used as "assembly".')
                else:
                    lone = loose(pieces)
                    if lone:
                        print('  NOTE: %s touch%s no other piece. The file may be an exploded view: look before using it as "assembly".' % (', '.join('"%s"' % n for n in lone[:6]), 'es' if len(lone) == 1 else ''))
            else:
                tri = read_stl(path).reshape(-1, 3)
                print('  size %.1f x %.1f x %.1f mm' % tuple(tri.max(0) - tri.min(0)))
        except Exception as e:
            print('  could not be read: %s.' % (str(e)[:260] if isinstance(e, Bad) else 'the file is damaged or is not what its name says')); bad = 1
    return bad


def problems(d, base):
    out = []
    text = lambda v, n: isinstance(v, str) and 0 < len(v.strip()) <= n
    if not text(d.get('title'), 90):
        out.append('"title" is needed (at most 90 characters).')
    s = d.get('source')
    if not (isinstance(s, dict) and isinstance(s.get('url'), str) and URL.match(s['url']) and text(s.get('title'), 120)):
        out.append('"source" needs the project\'s "url" (plain https) and "title"; add "author" and "licence" as the page states them.')
        s = {}
    elif s.get('licence_url') is not None and not (isinstance(s.get('licence_url'), str) and URL.match(s['licence_url'])):
        out.append('"source": "licence_url" must be one plain https address (the author\'s own LICENSE file, or leave it out for the standard text).')
    parts = d.get('parts')
    if not isinstance(parts, list) or not parts:
        out.append('"parts" needs at least one part: {"id", "name", "qty"} with "file" (the author\'s STL, downloaded) or "buy" (a search phrase for a bought part).')
        parts = []
    ids = set()
    for i, p in enumerate(parts):
        if not (isinstance(p, dict) and isinstance(p.get('id'), str) and re.match(r'^[a-z0-9_]{1,24}$', p['id']) and text(p.get('name'), 60)):
            out.append('Part %d needs an "id" (lower-case letters, digits, underscore) and a "name" (at most 60 characters).' % (i + 1)); continue
        if p['id'] in ids:
            out.append('Part id "%s" is used twice.' % p['id'])
        ids.add(p['id'])
        if 'colour' in p and not (isinstance(p['colour'], str) and re.match(r'^#[0-9a-fA-F]{6}$', p['colour'])):
            out.append('Part "%s": "colour" is the real part\'s colour as "#rrggbb" (the filament colour in the author\'s photos, a blue servo "#2d6cdf").' % p['id'])
        if 'qty' in p and not (isinstance(p['qty'], int) and not isinstance(p['qty'], bool) and 1 <= p['qty'] <= 60):
            out.append('Part "%s": "qty" must be a whole number from 1 to 60.' % p['id'])
        pcs = p.get('pieces')
        if pcs is not None and not (isinstance(pcs, list) and pcs and all((isinstance(x, int) and not isinstance(x, bool) and x >= 0) or (isinstance(x, str) and x.strip()) for x in pcs)):
            out.append('Part "%s": "pieces" is a list of piece numbers or piece names from the assembly file (run --list on it).' % p['id'])
        if p.get('file') and not os.path.exists(os.path.join(base, str(p['file']))):
            out.append('Part "%s": the file %s is not there. Download the author\'s file first, or leave "file" out.' % (p['id'], p['file']))
    if d.get('files_url') is not None and not (isinstance(d['files_url'], str) and URL.match(d['files_url'])):
        out.append('"files_url" is the plain https address of the author\'s page with the print files (STL), shown beside each printed part.')
    asm = d.get('assembly')
    if asm is not None:
        f = asm.get('file') if isinstance(asm, dict) else None
        if not isinstance(f, str) or not f.strip():
            out.append('"assembly" needs "file": the author\'s 3MF assembly file, downloaded beside the spec.')
        elif not f.lower().endswith(('.3mf',) + CAD_EXT):
            out.append('"assembly": the file must be a 3MF, STEP, IGES or FreeCAD (.FCStd) file. An STL holds one shape with no places for separate parts. SolidWorks, CATIA, Inventor and Fusion files cannot be read: use the author\'s STEP export.')
        elif isinstance(asm, dict) and asm.get('up', 'z') not in ('y', 'z'):
            out.append('"assembly": "up" is "z" (the usual) or "y" (CAD programs such as Fusion).')
        elif not os.path.exists(os.path.join(base, f)):
            out.append('"assembly": the file %s is not there.' % f)
        elif not any(isinstance(p, dict) and p.get('pieces') for p in parts):
            out.append('"assembly" is given but no part says which pieces of it it is. Run build_source_mech.py --list on the file and give each part its "pieces".')
    elif any(isinstance(p, dict) and p.get('pieces') for p in parts):
        out.append('A part has "pieces" but there is no "assembly" file.')
    steps = d.get('steps')
    if not isinstance(steps, list) or len(steps) < 2:
        out.append('"steps" needs at least two assembly steps, in order.')
        steps = []
    used = set()
    for i, st in enumerate(steps):
        if not (isinstance(st, dict) and text(st.get('title'), 70) and text(st.get('text'), 900)):
            out.append('Step %d needs a "title" (at most 70 characters) and a "text" (at most 900), in this guide\'s own words.' % (i + 1)); continue
        if not isinstance(st.get('parts', []), list) or not all(isinstance(x, str) for x in st.get('parts') or []):
            out.append('Step %d: "parts" is a list of part ids, such as ["legs", "foot_servo"].' % (i + 1)); continue
        if st.get('hardware') is not None and not (isinstance(st['hardware'], list) and all(isinstance(x, str) and x.strip() for x in st['hardware'])):
            out.append('Step %d: "hardware" is a list of short texts, such as ["2 pointed screws"].' % (i + 1))
        for pid in st.get('parts') or []:
            if pid not in ids:
                out.append('Step %d names a part "%s" that is not in "parts".' % (i + 1, pid))
            used.add(pid)
        if len(st.get('parts') or []) > 6:
            out.append('Step %d shows %d parts: at most 6 fit the view. Split the step.' % (i + 1, len(st['parts'])))
        ln = st.get('link')
        if ln is not None and not (isinstance(ln, dict) and isinstance(ln.get('url'), str) and URL.match(ln['url'])):
            out.append('Step %d: "link" needs a plain https "url" (the author\'s picture, page section or video moment for this step).' % (i + 1))
    for pid in sorted(ids - used):
        out.append('Part "%s" is never used in a step: every part belongs to a step.' % pid)
    out += author_problems(d, steps)
    out += wire_problems(d, steps, ids)
    out += joint_problems(d)
    au_url = {a.get('n') for a in ((d.get('author_steps') or {}).get('steps') or []) if isinstance(a, dict) and a.get('url')} if isinstance(d.get('author_steps'), dict) else set()
    def _refs(st):
        r = st.get('author_step')
        return r if isinstance(r, list) else [r]
    if steps and not any(isinstance(st, dict) and (st.get('link') or any(x in au_url for x in _refs(st))) for st in steps):
        out.append('No step links to the author\'s own picture or instructions. Add "link" to the steps that have one: the author\'s pictures show the screws, wires and details this page cannot.')
    m = BANNED.search(json.dumps(d))
    if m:
        out.append('The spec mentions "%s". Where the author used it, give the solid alternative (screws, a bracket, cable ties) and say in the reply that this differs from the original.' % m.group(0))
    return out


WIRE_COL = {'black': '#2b2b2b', 'red': '#d62828', 'orange': '#f08c00', 'yellow': '#e9c400', 'green': '#2b9348', 'blue': '#1e6fd9', 'grey': '#8a8f98',
            'white': '#f2f2f2', 'purple': '#7b3fc4', 'brown': '#7a4a24', 'teal': '#138a8a'}
SIDES = ('+x', '-x', '+y', '-y', '+z', '-z')


def author_problems(d, steps):
    """The author's own instructions, every step of them, must be read and followed: the guide's steps say which of the author's steps
    each one covers, every author step is covered (or says why not), and the guide keeps the author's order."""
    out = []
    A = d.get('author_steps')
    if not isinstance(A, dict):
        return ['"author_steps" is missing. Read EVERY page of the author\'s instructions first (each step of an Instructables guide, every page of '
                'the project\'s build log, the README and every docs page of the repository, the video\'s chapters), then list the author\'s steps: '
                '{"read": ["each https page you read"], "steps": [{"n": 1, "title": "the author\'s step title", "url": "that step\'s own address"}, ...]}. '
                'Give every guide step "author_step": the number(s) of the author\'s step it covers. If the author published no step-by-step '
                'instructions at all, write {"none": "where you looked and what you found"} instead.']
    if A.get('none') is not None:
        if not (isinstance(A['none'], str) and 20 <= len(A['none'].strip()) <= 400):
            out.append('"author_steps": "none" must say, in 20 to 400 characters, where you looked for the author\'s instructions and what you found.')
        if A.get('steps'):
            out.append('"author_steps" has both "none" and "steps": give one.')
        return out
    read = A.get('read')
    if not (isinstance(read, list) and read and all(isinstance(u, str) and URL.match(u) for u in read)):
        out.append('"author_steps": "read" lists every https page of the author\'s instructions you actually read (at least one).')
    st = A.get('steps')
    if not (isinstance(st, list) and st):
        return out + ['"author_steps": "steps" lists every step of the author\'s instructions, in the author\'s order: {"n", "title", "url"}.']
    nums = []
    for i, a in enumerate(st):
        if not (isinstance(a, dict) and isinstance(a.get('n'), int) and not isinstance(a.get('n'), bool) and isinstance(a.get('title'), str) and 0 < len(a['title'].strip()) <= 90):
            out.append('Author step %d needs "n" (its number) and "title" (as the author wrote it, at most 90 characters).' % (i + 1)); continue
        if a.get('url') is not None and not (isinstance(a['url'], str) and URL.match(a['url'])):
            out.append('Author step %d: "url" must be one plain https address (that step\'s own page or anchor).' % a['n'])
        if a.get('skip') is not None and not (isinstance(a['skip'], str) and 8 <= len(a['skip'].strip()) <= 200):
            out.append('Author step %d: "skip" says in 8 to 200 characters why this guide has no step for it (for example "the parts list: on the Start tab").' % a['n'])
        nums.append(a['n'])
    if nums and nums != list(range(nums[0], nums[0] + len(nums))):
        out.append('"author_steps": the steps must be numbered in order with none missing (%s). List every step the author wrote, even short ones.' % ', '.join(map(str, nums)))
    known = set(nums)
    covered, last, prev = set(), None, 0
    for i, g in enumerate(steps):
        if not isinstance(g, dict):
            continue
        ref = g.get('author_step')
        refs = ref if isinstance(ref, list) else ([ref] if ref is not None else [])
        if not refs:
            if not (isinstance(g.get('extra'), str) and 8 <= len(g['extra'].strip()) <= 200):
                out.append('Guide step %d ("%s") says neither which author step it covers ("author_step") nor why it is added ("extra": for example '
                           '"centring the servos before fitting the horns, from the author\'s code").' % (i + 1, str(g.get('title', ''))[:40]))
            continue
        if not all(isinstance(r, int) and not isinstance(r, bool) and r in known for r in refs):
            out.append('Guide step %d: "author_step" %s is not one of the author\'s step numbers.' % (i + 1, json.dumps(ref))); continue
        skipped = [r for r in refs if any(isinstance(a, dict) and a.get('n') == r and a.get('skip') for a in st)]
        if skipped:
            out.append('Guide step %d covers author step %d, which "author_steps" says is left out ("skip"). Remove the "skip", or the reference.' % (i + 1, skipped[0]))
        covered.update(refs)
        if min(refs) < prev and not (isinstance(g.get('order_note'), str) and g['order_note'].strip()):
            out.append('Guide step %d covers author step %d after a guide step that already covered author step %d: keep the author\'s order, or say why '
                       'in "order_note".' % (i + 1, min(refs), prev))
        prev = max(prev, max(refs))
    for a in st:
        if isinstance(a, dict) and a.get('n') in known and a['n'] not in covered and not a.get('skip'):
            out.append('Author step %d ("%s") is not in the guide. Every step the author wrote must be covered by a guide step ("author_step": %d), '
                       'or say why it is left out ("skip").' % (a['n'], str(a.get('title', ''))[:50], a['n']))
    return out


def _end_ok(v):
    return (isinstance(v, int) and not isinstance(v, bool) and v >= 0) or (isinstance(v, str) and re.match(r'^[a-z0-9_]{1,24}(:\d{1,2})?$', v))


def wire_problems(d, steps, ids):
    out = []
    for i, g in enumerate(steps):
        w = g.get('wires') if isinstance(g, dict) else None
        if w is None:
            continue
        if not d.get('assembly'):
            return ['Step %d has "wires", but wires are drawn inside the author\'s assembly: add the "assembly" file, or write the wiring in words.' % (i + 1)]
        if not (isinstance(w, list) and 1 <= len(w) <= 8):
            out.append('Step %d: "wires" is a list of 1 to 8 wires. Split a longer wiring step.' % (i + 1)); continue
        for k, x in enumerate(w):
            if not (isinstance(x, dict) and _end_ok(x.get('from')) and _end_ok(x.get('to'))):
                out.append('Step %d wire %d needs "from" and "to": a piece number from --list, a part id (its first piece) or "partid:2" (its second piece).' % (i + 1, k + 1)); continue
            for e in ('from', 'to'):
                v = x[e]
                if isinstance(v, str) and v.split(':')[0] not in ids:
                    out.append('Step %d wire %d: "%s" names a part "%s" that is not in "parts".' % (i + 1, k + 1, e, v.split(':')[0]))
                at = x.get(e + '_at')
                if at is not None and not (isinstance(at, list) and len(at) == 3 and all(isinstance(c, (int, float)) and not isinstance(c, bool) for c in at)):
                    out.append('Step %d wire %d: "%s_at" is a point [x, y, z] in the assembly file\'s millimetres (from --list).' % (i + 1, k + 1, e))
            if not (isinstance(x.get('label'), str) and 0 < len(x['label'].strip()) <= 60):
                out.append('Step %d wire %d needs a "label" (at most 60 characters) naming both ends as printed, for example "Left hip servo to row 2 (D2)".' % (i + 1, k + 1))
            if x.get('color', 'grey') not in WIRE_COL:
                out.append('Step %d wire %d: "color" is one of %s.' % (i + 1, k + 1, ', '.join(WIRE_COL)))
    return out


def _pref(v):
    if isinstance(v, int) and not isinstance(v, bool) and v >= 0:
        return v, None
    if isinstance(v, dict) and isinstance(v.get('piece'), int) and not isinstance(v.get('piece'), bool) and v['piece'] >= 0 and v.get('side') in SIDES:
        return v['piece'], v['side']
    return None, None


def joint_problems(d):
    J = d.get('joints')
    if J is None:
        return ['"motion" is given without "joints".'] if d.get('motion') is not None else []
    out = []
    if not d.get('assembly'):
        return ['"joints" move pieces of the author\'s assembly: add the "assembly" file, or leave "joints" out.']
    if not (isinstance(J, list) and 1 <= len(J) <= 24):
        return ['"joints" is a list of 1 to 24 servo joints.']
    jid = set()
    for i, j in enumerate(J):
        if not (isinstance(j, dict) and isinstance(j.get('id'), str) and re.match(r'^[a-z0-9_]{1,24}$', j['id']) and isinstance(j.get('label'), str) and 0 < len(j['label'].strip()) <= 40):
            out.append('Joint %d needs an "id" (lower-case letters, digits, underscore) and a "label" ("Left hip", at most 40 characters).' % (i + 1)); continue
        if j['id'] in jid:
            out.append('Joint id "%s" is used twice.' % j['id'])
        for key in ('pivot', 'axis'):
            v = j.get(key)
            if not (isinstance(v, list) and len(v) == 3 and all(isinstance(c, (int, float)) and not isinstance(c, bool) for c in v)):
                out.append('Joint "%s": "%s" is [x, y, z] in the assembly file\'s millimetres: %s.' % (j['id'], key, 'the centre of the servo\'s output shaft, where the horn sits' if key == 'pivot' else 'the direction of the servo\'s shaft, such as [0, 0, 1]'))
        if isinstance(j.get('axis'), list) and len(j['axis']) == 3 and all(isinstance(c, (int, float)) for c in j['axis']) and sum(c * c for c in j['axis']) < 1e-6:
            out.append('Joint "%s": "axis" cannot be [0, 0, 0].' % j['id'])
        pcs = j.get('pieces')
        if not (isinstance(pcs, list) and pcs and all(_pref(x)[0] is not None for x in pcs)):
            out.append('Joint "%s": "pieces" lists the pieces it turns: numbers from --list, or {"piece": 5, "side": "+x"} for the half of a piece that holds both sides (one file for both legs).' % j['id'])
        if j.get('parent') is not None and j['parent'] not in jid:
            out.append('Joint "%s": "parent" must be a joint listed before it (the joint that carries this one).' % j['id'])
        r = j.get('range')
        if not (isinstance(r, list) and len(r) == 2 and all(isinstance(c, (int, float)) and not isinstance(c, bool) for c in r) and -180 <= r[0] < r[1] <= 180):
            out.append('Joint "%s": "range" is [lowest, highest] in degrees from the building position, as the author\'s code moves it.' % j['id'])
        jid.add(j['id'])
    # a piece turned by two joints that do not carry each other: it cannot follow both
    par = {j['id']: j.get('parent') for j in J if isinstance(j, dict) and isinstance(j.get('id'), str)}
    def chain(a):
        seen = []
        while a and a not in seen:
            seen.append(a); a = par.get(a)
        return seen
    claim = {}
    for j in J:
        if not isinstance(j, dict) or not isinstance(j.get('pieces'), list):
            continue
        for x in j['pieces']:
            key = _pref(x)
            if key[0] is None:
                continue
            for other in claim.get(key, []):
                if other not in chain(j['id']) and j['id'] not in chain(other):
                    out.append('Piece %s is turned by both "%s" and "%s", and neither joint carries the other. Give it to the one it is fixed to.' % (key[0] if not key[1] else '%d %s' % key, other, j['id']))
            claim.setdefault(key, []).append(j['id'])
    M = d.get('motion')
    if M is None:
        return out + ['"joints" needs "motion": what the author\'s code does with them, {"what": "...", "period": seconds, "moves": [{"joint", "amp", "phase", "offset"}]}.']
    if not (isinstance(M, dict) and isinstance(M.get('what'), str) and 10 <= len(M['what'].strip()) <= 300):
        out.append('"motion": "what" says in 10 to 300 characters what the robot does in the author\'s code ("walks forward with a side-to-side waddle").')
    if not (isinstance(M, dict) and isinstance(M.get('period'), (int, float)) and not isinstance(M.get('period'), bool) and 0.2 <= M['period'] <= 20):
        out.append('"motion": "period" is the time of one cycle in seconds (0.2 to 20), from the author\'s code.')
    mv = M.get('moves') if isinstance(M, dict) else None
    if not (isinstance(mv, list) and mv):
        return out + ['"motion": "moves" gives each joint\'s swing: {"joint": id, "amp": degrees, "phase": degrees, "offset": degrees}, taken from the author\'s code.']
    for k, m in enumerate(mv):
        if not (isinstance(m, dict) and m.get('joint') in jid and all(isinstance(m.get(f, 0), (int, float)) and not isinstance(m.get(f, 0), bool) for f in ('amp', 'phase', 'offset'))):
            out.append('"motion" move %d needs "joint" (a joint id) and numbers for "amp", "phase" and "offset" (degrees).' % (k + 1)); continue
        jj = next(x for x in J if isinstance(x, dict) and x.get('id') == m['joint'])
        r = jj.get('range') if isinstance(jj.get('range'), list) and len(jj['range']) == 2 else [-180, 180]
        lo, hi = m.get('offset', 0) - abs(m.get('amp', 0)), m.get('offset', 0) + abs(m.get('amp', 0))
        if lo < r[0] - 0.01 or hi > r[1] + 0.01:
            out.append('"motion": joint "%s" would swing from %g to %g degrees, outside its "range" %s.' % (m['joint'], lo, hi, json.dumps(r)))
    return out


def _T(up):
    return np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]]) if up == 'y' else np.eye(3)


def place_wires_joints(d, pieces, meshes, own):
    """Wire ends in the model, and the author's servo joints: pieces of a joint turn about its servo shaft. A piece that holds both sides
    (one file for both legs) is split into its halves. Returns the (maybe split) pieces, their parts, the wires per step and the joints."""
    T, bad = _T(str((d.get('assembly') or {}).get('up', 'z'))), []
    pt = lambda v: [round(float(c), 2) for c in np.array(v, dtype=float) @ T]

    def end_of(v, at, where):
        if at is not None:
            return pt(at)
        if isinstance(v, int):
            i = v
        else:
            pid, _, k = v.partition(':')
            mine = [n for n, p in sorted(own.items()) if p == pid]
            lst = next((p.get('pieces') for p in d['parts'] if p.get('id') == pid), []) or []
            listed = [x for x in lst if isinstance(x, int) and x in mine]
            mine = listed + [n for n in mine if n not in listed]          # "part:1" is the first piece the part lists
            k = int(k or 1) - 1
            if k < 0:
                bad.append('%s: "%s" counts the part\'s pieces from 1.' % (where, v))
                return None
            if not mine or k >= len(mine):
                bad.append('%s: part "%s" has %s in the assembly file.' % (where, pid, ('only %d piece(s)' % len(mine)) if mine else 'no pieces'))
                return None
            i = mine[k]
        if i >= len(pieces):
            bad.append('%s: the assembly file has no piece %d (it has %d).' % (where, i, len(pieces)))
            return None
        return [round(float(c), 2) for c in (pieces[i]['lo'] + pieces[i]['hi']) / 2]
    wires = []
    for k, st in enumerate(d['steps']):
        ws = []
        for n, x in enumerate(st.get('wires') or []):
            a_, b_ = end_of(x['from'], x.get('from_at'), 'Step %d wire %d "from"' % (k + 1, n + 1)), end_of(x['to'], x.get('to_at'), 'Step %d wire %d "to"' % (k + 1, n + 1))
            if a_ and b_ and a_ == b_:
                bad.append('Step %d wire %d starts and ends at the same place: give "from" and "to" two different parts, or a "from_at"/"to_at" point.' % (k + 1, n + 1))
            elif a_ and b_:
                ws.append({'a': a_, 'b': b_, 'label': x['label'].strip(), 'c': WIRE_COL[x.get('color', 'grey')]})
        wires.append(ws)
    J = d.get('joints') or []
    if not J:
        if bad:
            raise ValueError(bad)
        return pieces, own, wires, {}
    splits = {}
    for j in J:
        for x in j['pieces']:
            i, side = _pref(x)
            if i >= len(pieces):
                bad.append('Joint "%s": the assembly file has no piece %d.' % (j['id'], i)); continue
            if side:
                splits.setdefault(i, [])
                if side not in splits[i]:
                    splits[i].append(side)
    if bad:
        raise ValueError(bad)
    new, own2, where = [], {}, {}
    for i, pc in enumerate(pieces):
        if i not in splits:
            where[(i, None)] = [len(new)]
            if i in own:
                own2[len(new)] = own[i]
            new.append(dict(pc, orig=i)); continue
        tri = meshes[pc['key']]
        world = tri.reshape(-1, 3) @ pc['R'] + pc['t']
        cent = world.reshape(-1, 3, 3).mean(1)
        mid = (pc['lo'] + pc['hi']) / 2
        taken = np.zeros(len(tri), bool)
        for side in splits[i] + ['rest']:
            if side == 'rest':
                sel = ~taken
            else:
                ax = 'xyz'.index(side[1])
                axis_vec = np.eye(3)[ax] @ T                       # "+x" in the file's own axes, as the spec gives them
                sel = ((cent - mid) @ axis_vec) * (1 if side[0] == '+' else -1) > 0
                sel &= ~taken
            taken |= sel
            if not sel.any():
                if side != 'rest':
                    bad.append('Joint piece %d side "%s": no part of the piece lies on that side.' % (i, side))
                continue
            key = '%s|%d|%s' % (pc['key'], i, side)
            meshes[key] = tri[sel]
            pts = meshes[key].reshape(-1, 3) @ pc['R'] + pc['t']
            where[(i, side)] = [len(new)]
            where.setdefault((i, None), []).append(len(new))
            if i in own:
                own2[len(new)] = own[i]
            new.append(dict(pc, key=key, lo=pts.min(0), hi=pts.max(0), orig=i))
    depth, jidx = {}, {}
    for n, j in enumerate(J):
        jidx[j['id']] = n
        depth[j['id']] = depth[j['parent']] + 1 if j.get('parent') else 0
    for j in J:
        for x in j['pieces']:
            i, side = _pref(x)
            for q in where.get((i, side), []):
                if new[q].get('j') is None or depth[j['id']] > depth[J[new[q]['j']]['id']]:
                    new[q]['j'] = jidx[j['id']]
    if bad:
        raise ValueError(bad)
    joints = []
    for j in J:
        ax = np.array(j['axis'], dtype=float) @ T
        joints.append({'id': j['id'], 'label': j['label'].strip(), 'pivot': pt(j['pivot']), 'axis': [round(float(c), 4) for c in ax / np.linalg.norm(ax)],
                       'parent': jidx[j['parent']] if j.get('parent') else None, 'range': j['range']})
    M = d['motion']
    motion = {'what': M['what'].strip(), 'period': float(M['period']),
              'moves': [{'j': jidx[m['joint']], 'amp': float(m.get('amp', 0)), 'phase': float(m.get('phase', 0)), 'offset': float(m.get('offset', 0))} for m in M['moves']]}
    return new, own2, wires, {'joints': joints, 'motion': motion}


def page_steps(d, wires):
    A = d.get('author_steps') or {}
    au = {a['n']: a for a in A.get('steps') or [] if isinstance(a, dict)}
    out = []
    for k, st in enumerate(d['steps']):
        q = {f: st[f] for f in ('title', 'text', 'parts', 'hardware', 'link', 'extra') if f in st}
        ref = st.get('author_step')
        refs = ref if isinstance(ref, list) else ([ref] if ref is not None else [])
        if refs:
            q['author'] = [{'n': r, 'title': au[r]['title'], 'url': au[r].get('url') or ''} for r in refs if r in au]
            if not q.get('link'):
                u = next((a['url'] for a in q['author'] if a['url']), '')
                if u:
                    q['link'] = {'url': u, 'label': 'The author\'s step %d: %s' % (refs[0], au[refs[0]]['title'])}
        if k < len(wires) and wires[k]:
            q['wires'] = wires[k]
        out.append(q)
    return out


def main(argv=None):
    argv = argv or sys.argv
    if len(argv) >= 3 and argv[1] == '--list':
        return list_files(argv[2:])
    if len(argv) != 3:
        print('usage: build_source_mech.py SPEC.json OUT_DIR')
        return 2
    try:
        with open(argv[1], encoding='utf-8') as fh:
            d = json.load(fh, parse_constant=lambda c: (_ for _ in ()).throw(ValueError('%s is not a number a page can use' % c)))
        if not isinstance(d, dict):
            raise ValueError('the spec must be one JSON object')
    except Exception as e:
        print('NOT BUILT: the spec could not be read (%s).' % str(e)[:120])
        return 1
    base = os.path.dirname(os.path.abspath(argv[1]))
    try:
        bad = problems(d, base)
    except (TypeError, AttributeError, KeyError, ValueError) as e:
        bad = ['A field has the wrong kind of value (%s). Check each field against "Mechanics from a published project" in SKILL.md: lists where it says a list, text where it says text.' % str(e)[:120]]
    if bad:
        print('NOT BUILT: %d problem(s) to fix in the spec:' % len(bad))
        for b in bad:
            print('  - ' + b)
        return 1
    src = d['source']
    lic = str(src.get('licence') or '').strip()
    files = [p for p in d['parts'] if p.get('file')]
    info = licence_info(lic, src.get('licence_url'))
    open_lic = info['open']
    why = ''
    if files and not open_lic:
        why = 'the project states no licence that allows it' if not lic else 'its licence, %s, does not allow showing them here' % lic
    parts, notes = [], []
    asm, asm_why, own = None, '', {}
    wires, jspec = [], {}
    if d.get('assembly') and not open_lic:
        asm_why = 'the licence does not allow showing the author\'s files'
    elif d.get('assembly'):
        afile = str(d['assembly']['file'])
        pieces = None
        try:
            pieces, meshes = read_assembly(os.path.join(base, afile), d['assembly'].get('up', 'z'))
        except NeedCad as e:
            asm_why = str(e)
        except Exception as e:
            print('NOT BUILT: the assembly file %s could not be read: %s. Leave "assembly" out to build the page with the parts side by side.' % (os.path.basename(afile), str(e)[:100]))
            return 1
        bad, grouped = [], set()
        for p in d['parts'] if pieces is not None else []:
            for x in p.get('pieces') or []:
                if isinstance(x, str) and pieces and not any(same_name(pc['name'], x) for pc in pieces):
                    grouped.add(p['id'])                    # matched by a group name: one bought part drawn as many small pieces
                hit = [x] if isinstance(x, int) and x < len(pieces) else [i for i, pc in enumerate(pieces) if isinstance(x, str) and (same_name(pc['name'], x) or any(same_name(g, x) for g in pc.get('path') or []))]
                if not hit:
                    bad.append('Part "%s": the assembly file has no piece %s. Run --list on it for the numbers and names.' % (p['id'], json.dumps(x)))
                for i in hit:
                    if i in own and own[i] != p['id']:
                        bad.append('Piece %d of the assembly file ("%s") is given to both "%s" and "%s".' % (i, pieces[i]['name'], own[i], p['id']))
                    own[i] = p['id']
        if bad:
            print('NOT BUILT: %d problem(s) to fix in the spec:' % len(bad))
            for b in bad:
                print('  - ' + b)
            return 1
        if pieces is not None and not (not is_step(afile) and laid_flat(pieces, meshes)):
            try:
                pieces, own, wires, jspec = place_wires_joints(d, pieces, meshes, own)
            except ValueError as e:
                print('NOT BUILT: %d problem(s) to fix in the spec:' % len(e.args[0]))
                for b in e.args[0]:
                    print('  - ' + b)
                return 1
        if pieces is None:
            pass
        elif not is_step(afile) and laid_flat(pieces, meshes):
            asm_why = 'the file is a print plate (the parts laid flat on a bed with gaps between them), not the parts put together'
        else:
            used = []
            for pc in pieces:
                if pc['key'] not in used:
                    used.append(pc['key'])
            span = {k: meshes[k].reshape(-1, 3).max(0) - meshes[k].reshape(-1, 3).min(0) for k in used}
            scale = {k: float(np.abs(np.linalg.det(next(pc['R'] for pc in pieces if pc['key'] == k))) ** (1 / 3.0)) for k in used}
            speck = {k for k in used if float(span[k].max()) * scale[k] < 2.5}          # a resistor on a circuit board: drawn as a tiny box
            big = [k for k in used if k not in speck]
            total = sum(len(meshes[k]) for k in big)
            weight = {k: float(np.dot(span[k], span[k])) * scale[k] ** 2 for k in big}  # the triangle budget goes to what the eye sees: big parts
            wsum = sum(weight.values()) or 1.0
            keys, geoms = {}, []
            for k in used:
                tri = meshes[k]
                if k in speck:
                    lo_, hi_ = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
                    c8 = np.array([[(lo_, hi_)[(n >> a) & 1][a] for a in range(3)] for n in range(8)])
                    tri = c8[np.array([(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)])]
                    cap = 12
                else:
                    floor_ = max(40, min(400, ASM_TRI // (2 * max(1, len(big)))))   # many pieces share the budget: no piece may take it all by a floor
                    cap = len(tri) if total <= ASM_TRI else max(floor_, int(ASM_TRI * weight[k] / wsum))
                keys[k] = len(geoms)
                geoms.append(pack(tri, cap, 16 if total > ASM_TRI else 64)[0])
            lo, hi = np.min([pc['lo'] for pc in pieces], 0), np.max([pc['hi'] for pc in pieces], 0)
            asm = {'file': os.path.basename(afile), 'geoms': geoms, 'c': [round(float(v), 2) for v in (lo + hi) / 2], 'r': round(float(np.linalg.norm(hi - lo)), 1),
                   'size': [round(float(v), 1) for v in hi - lo],
                   'pieces': [dict({'g': keys[pc['key']], 'm': [float('%.7g' % v) for v in pc['R'].T.reshape(-1)] + [round(float(v), 3) for v in pc['t']], 'p': own.get(i), 'n': pc['name']},
                                   **({'j': pc['j']} if pc.get('j') is not None else {})) for i, pc in enumerate(pieces)],
                   'wires': wires, 'joints': jspec.get('joints') or [], 'motion': jspec.get('motion')}
            if max(asm['size']) > 1500 or max(asm['size']) < 5:
                notes.append('The assembly file is %.0f mm across: check its units before relying on it.' % max(asm['size']))
            lone = loose(pieces)
            if lone:
                notes.append('%s touch%s no other piece in the assembly file. It may be an exploded view: look at the page before delivering.' % (', '.join('"%s"' % n for n in lone[:6]), 'es' if len(lone) == 1 else ''))
            left = [pc['name'] for i, pc in enumerate(pieces) if i not in own]
            if left:
                notes.append('%d piece(s) of the assembly file belong to no part (%s): they appear in grey at the last step only.' % (len(left), ', '.join(sorted(set(left))[:6])))
    for p in d['parts']:
        q = {k: p[k] for k in ('id', 'name', 'qty', 'print', 'note', 'buy', 'colour') if k in p}
        if p.get('print') and not p.get('file') and isinstance(d.get('files_url'), str) and URL.match(d['files_url']):
            q['get'] = d['files_url']                       # a printed part shown from the assembly: its print file is on the author's files page
        if p.get('file'):
            q['file'] = os.path.basename(str(p['file']))
            if open_lic:
                try:
                    mesh, ntri, size = pack(read_stl(os.path.join(base, str(p['file']))))
                    if max(size) > 400 or max(size) < 2:
                        notes.append('%s is %.0f mm across: check the file\'s units before printing.' % (p['name'], max(size)))
                    q['mesh'], q['size'] = mesh, [round(v, 1) for v in size]
                except Exception as e:
                    notes.append('%s: the file could not be read (%s), so it is listed without a 3D view.' % (p['name'], str(e)[:60]))
        if asm:
            mine = [i for i, pid in sorted(own.items()) if pid == p['id']]
            if mine and 'mesh' not in q:
                q['g'], q['gm'] = asm['pieces'][mine[0]]['g'], asm['pieces'][mine[0]]['m'][:9]   # no part file: side by side borrows the shape, at its real size and turn
            if mine:
                q['placed'] = len(mine)
                if 'size' not in q:
                    q['size'] = [round(float(v), 1) for v in pieces[mine[0]]['hi'] - pieces[mine[0]]['lo']]
                if len(mine) != int(p.get('qty') or 1) and p['id'] not in grouped:
                    notes.append('%s: "qty" says %d but the assembly file has it %d time(s). Check which is right.' % (p['name'], int(p.get('qty') or 1), len(mine)))
        parts.append(q)
    has3d = any('mesh' in q or 'g' in q for q in parts)
    limits = ['The parts and the way they go together are the author\'s design. This guide has not printed or built them.',
              ('The put-together view places every part where the author\'s own assembly file (%s) has it, so the positions are the author\'s. ' % asm['file']
               + ('The wires are drawn by this guide from the author\'s pin list, so their path is a guide only: the labels say where each one goes. ' if any(wires) else 'It does not show wires unless the author drew them. ')
               + ('"Watch it move" turns each joint about its servo shaft as the author\'s code does; the robot is kept standing on the floor, which a real one does by its own weight.' if asm.get('motion') else 'It is a still model: it does not move.')) if asm
              else 'The 3D view shows each part by itself so you can recognise it. It does not show the parts put together, because part files do not say where each part sits. Use the link in each step for that.' if has3d
              else 'There is no 3D view of the parts on this page. Use the link in each step to see them.',
              'The steps are written in this guide\'s own words from the author\'s instructions. If a step and the author\'s page disagree, the author\'s page is right: tell the Ask box.',
              'Strength, collisions and fit of these parts were not checked by this plugin, unlike the plugin\'s own mechanical designs.']
    if has3d:
        limits.append('The author\'s files are shown under their licence (%s), with credit above. The 3D shapes are simplified copies made for this page (fewer surfaces%s), not files to print: get those from the author\'s page.' % (lic, ', turned upright' if asm and str((d.get('assembly') or {}).get('up', 'z')) == 'y' else ''))
    page_spec = {'kind': 'mech-source', 'title': d['title'], 'key': re.sub(r'[^a-z0-9]+', '-', d['title'].lower())[:40],
                 'source': {'url': src['url'], 'title': src['title'], 'author': str(src.get('author') or '')[:60], 'licence': info['name'], 'licence_url': info['url'], 'terms': credit_notes(info, str(src.get('author') or '')[:60]) if lic else []},
                 'parts': parts, 'asm': asm, 'hardware': [h for h in d.get('hardware') or [] if isinstance(h, dict) and h.get('name')], 'has3d': has3d, 'why_no3d': why,
                 'print_note': d.get('print_note') or '', 'limits': limits, 'files_url': d.get('files_url') if isinstance(d.get('files_url'), str) and URL.match(d['files_url']) else '',
                 'steps': page_steps(d, wires if asm else [])}
    au = d.get('author_steps') or {}
    if au.get('steps'):
        page_spec['author'] = {'total': len(au['steps']), 'read': len(au.get('read') or []),
                               'left': [{'n': a['n'], 'title': a['title'], 'why': a['skip']} for a in au['steps'] if a.get('skip')]}
    elif au.get('none'):
        page_spec['author'] = {'none': au['none']}
    with open(os.path.join(HERE, '..', 'assets', 'source-mech-template.html'), encoding='utf-8') as fh:
        tpl = fh.read()
    with open(os.path.join(HERE, '..', 'assets', 'ask-kit.html'), encoding='utf-8') as fh:
        kit = fh.read()
    with open(os.path.join(HERE, '..', '..', 'build-anything', 'assets', 'fullscreen-block.html'), encoding='utf-8') as fh:
        kit += fh.read()                                      # the same full-screen button as the Wiring tab
    with open(os.path.join(HERE, '..', 'assets', 'mech-screen.html'), encoding='utf-8') as fh:
        kit += fh.read()                                      # the Wiring tab's screen layout: 3D and step on one screen, buttons always visible
    tpl = tpl.replace('<!-- mbg-ask -->', kit)
    os.makedirs(argv[2], exist_ok=True)
    out = os.path.join(argv[2], 'mech.html')
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(tpl.replace('__TITLE__', html.escape(d['title'])).replace('__SPEC__', json.dumps(page_spec, ensure_ascii=False).replace('<', '\\u003c')))
    stale = os.path.join(argv[2], 'preview.html')
    if os.path.exists(stale):
        os.remove(stale)                                    # a leftover from one of the plugin's own designs in the same folder
    if asm and asm.get('motion'):
        pv = dict(page_spec, view='preview', title=d['title'].split(':')[0].strip() or d['title'])
        with open(stale, 'w', encoding='utf-8') as fh:
            fh.write(tpl.replace('__TITLE__', html.escape(pv['title'])).replace('__SPEC__', json.dumps(pv, ensure_ascii=False).replace('<', '\\u003c')))
    print('BUILT %s' % out)
    print('Mechanics from the source: %d parts (%d shown in 3D), %d steps, %d with a link to the author\'s picture.' % (
        len(parts), sum(1 for q in parts if 'mesh' in q or 'g' in q), len(d['steps']), sum(1 for st in page_spec['steps'] if st.get('link'))))
    if asm:
        print('ASSEMBLED VIEW: %d pieces from %s, %d matched to parts; the whole model is %.0f x %.0f x %.0f mm.' % ((len(asm['pieces']), asm['file'], len(own)) + tuple(asm['size'])))
        nw = sum(len(w) for w in wires)
        if nw:
            print('WIRES: %d wires drawn inside the author\'s model, in %d step(s). Look at each wiring step: every wire must start and end at the right part.' % (nw, sum(1 for w in wires if w)))
        if asm.get('motion'):
            print('MOVING: %d joints move as the author\'s code moves them ("%s"). %s is the Preview tab: the author\'s robot, moving. Open it and watch: every moving part must turn about its servo shaft and stay joined.' % (len(asm['joints']), asm['motion']['what'][:60], stale))
    au = d.get('author_steps') or {}
    if au.get('steps'):
        print('AUTHOR\'S STEPS: all %d covered (%d left out with a reason), from %d page(s) read.' % (len(au['steps']), sum(1 for a in au['steps'] if a.get('skip')), len(au.get('read') or [])))
    if not asm and asm_why:
        print('NO ASSEMBLED VIEW: %s. %s Say so in the reply.' % (asm_why, 'The parts are shown side by side instead.' if has3d else 'The page gives the parts and steps in words.'))
        if any(st.get('wires') for st in d['steps']) or d.get('joints'):
            print('NOT DRAWN: the wires and moving joints need the assembled view, so this page has neither and there is no Preview from it. Fix the cause above '
                  '(for a STEP file: pip install cadquery-ocp), or build_all.py will refuse the build.')
    if files and not open_lic:
        print('NO 3D VIEW: %s. The page lists the parts and steps in words and links to the author. Say so in the reply.' % why)
    for n in notes:
        print('NOTE: ' + n)
    if asm and asm.get('motion'):
        print('SAY IN THE REPLY: the mechanical design is the author\'s; the put-together view uses the places from the author\'s own assembly file, and its moving joints follow the author\'s code; nothing was checked for strength or fit.')
    elif asm:
        print('SAY IN THE REPLY: the mechanical design is the author\'s; the put-together view uses the places from the author\'s own assembly file and does not move; nothing was checked for strength or fit.')
    else:
        print('SAY IN THE REPLY: the mechanical design is the author\'s; the page shows the parts one by one, not assembled; nothing was checked for strength or fit.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
