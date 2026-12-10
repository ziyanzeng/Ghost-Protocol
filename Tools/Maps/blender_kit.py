"""Ghost Protocol level kit (levels 2-6): procedural low-poly props + painted grunge textures.

Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python Tools/Maps/blender_kit.py
Out:  SourceArt/Maps/Kit/GP_LevelKit.glb, SourceArt/Maps/Kit/kit_manifest.json, SourceArt/Maps/Kit/textures/*.png

Style follows /Game/map/ghostprotocolmap: simple chunky shapes, per-material base colour with
blotchy grunge, ORM (occlusion/roughness/metal) maps, imported through Interchange glTF (M_GLTF).
Units: metres here (UE imports as cm). Every mesh is modelled in its own local space:
pivot = centre of the footprint at floor level unless noted (walls/modules: min corner).
Box-mapped UVs use object-space metres / material tile size, so texel density is consistent.
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'SourceArt', 'Maps', 'Kit')
TEX = os.path.join(OUT, 'textures')
os.makedirs(TEX, exist_ok=True)
RES = 512
rng = np.random.default_rng(415)

# ----------------------------------------------------------------------------- textures
def value_noise(res, cells, seed):
    g = np.random.default_rng(seed).random((cells, cells))
    x = np.linspace(0, cells, res, endpoint=False)
    i0 = np.floor(x).astype(int); f = x - i0; i1 = (i0 + 1) % cells
    f = f * f * (3 - 2 * f)
    a = g[i0][:, i0]; b = g[i0][:, i1]; c = g[i1][:, i0]; d = g[i1][:, i1]
    fx = f[None, :]; fy = f[:, None]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(res, seed, base=4, octaves=5, gain=0.5):
    out = np.zeros((res, res)); amp = 1.0; tot = 0.0
    for o in range(octaves):
        out += amp * value_noise(res, base * 2 ** o, seed + o * 31); tot += amp; amp *= gain
    return out / tot


def blotch(res, seed, base=3, thresh=0.62, soft=0.08):
    n = fbm(res, seed, base, 5)
    return np.clip((n - thresh) / soft, 0, 1)


def grunge(col, res, seed, stain=(0.32, 0.18, 0.12), amount=0.55, var=0.12, dirt=0.25):
    """Base colour with low-frequency variation, fine speckle and blotchy stains (kit look)."""
    col = np.array(col, float)
    n = fbm(res, seed, 3, 5)
    fine = value_noise(res, 128, seed + 7)
    c = col[None, None, :] * (1 + var * (n[..., None] - 0.5) * 2) * (1 - 0.06 * fine[..., None])
    b = blotch(res, seed + 101, 3, 0.6, 0.1) * amount
    c = c * (1 - b[..., None]) + np.array(stain)[None, None, :] * b[..., None]
    d = blotch(res, seed + 202, 6, 0.66, 0.12) * dirt
    c = c * (1 - 0.45 * d[..., None])
    return np.clip(c, 0, 1)


def orm(res, seed, rough=0.8, rough_var=0.15, metal=0.0):
    r = np.clip(rough + rough_var * (fbm(res, seed + 55, 4, 4) - 0.5) * 2, 0.05, 1)
    return np.stack([np.ones((res, res)), r, np.full((res, res), metal)], -1)


def stripes_v(res, period_px, depth=0.18, phase=0):
    x = (np.arange(res) + phase) % period_px / period_px
    s = 1 - depth * (0.5 + 0.5 * np.cos(2 * np.pi * x))
    return np.tile(s[None, :], (res, 1))


def grid_lines(res, n, width_px, axis=None):
    m = np.zeros((res, res))
    step = res / n
    idx = (np.arange(res) % step) < width_px
    if axis in (None, 'x'): m[:, idx] = 1
    if axis in (None, 'y'): m[idx, :] = 1
    return m


def save_png(name, rgb, alpha=None):
    path = os.path.join(TEX, name + '.png')
    h, w = rgb.shape[:2]
    a = np.ones((h, w)) if alpha is None else alpha
    px = np.concatenate([rgb, a[..., None]], -1)[::-1].astype(np.float32).ravel()
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    img.pixels.foreach_set(px)
    img.filepath_raw = path; img.file_format = 'PNG'; img.save()
    img.colorspace_settings.name = 'sRGB'
    return img


MATS = {}  # name -> (tile_m, bpy material)


def material(name, bc, orm_map, tile, alpha=None, emissive=None, ecol=(1, 1, 1)):
    bc_img = save_png(f'T_{name}_BC', bc, alpha)
    orm_img = save_png(f'T_{name}_ORM', orm_map)
    orm_img.colorspace_settings.name = 'Non-Color'
    m = bpy.data.materials.new('M_' + name); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bc_img
    nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
    o = nt.nodes.new('ShaderNodeTexImage'); o.image = orm_img
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(o.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Green'], bs.inputs['Roughness'])
    nt.links.new(sep.outputs['Blue'], bs.inputs['Metallic'])
    if alpha is not None:
        gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
        nt.links.new(t.outputs['Alpha'], gt.inputs[0]); nt.links.new(gt.outputs[0], bs.inputs['Alpha'])
    if emissive is not None:
        e_img = save_png(f'T_{name}_E', emissive)
        e = nt.nodes.new('ShaderNodeTexImage'); e.image = e_img
        nt.links.new(e.outputs['Color'], bs.inputs['Emission Color'])
        bs.inputs['Emission Strength'].default_value = 1.0
    MATS[name] = (tile, m)
    return m


def build_materials():
    R = RES
    def solid(name, col, tile, rough=0.85, metal=0.0, seed=None, **kw):
        s = seed if seed is not None else abs(hash(name)) % 10000
        material(name, grunge(col, R, s, **kw), orm(R, s, rough, 0.15, metal), tile)

    # concrete family
    solid('Concrete', (0.55, 0.54, 0.50), 4, 0.9, stain=(0.30, 0.27, 0.24), amount=0.35)
    solid('ConcreteDark', (0.34, 0.34, 0.33), 4, 0.9, stain=(0.18, 0.17, 0.16), amount=0.4)
    floor = grunge((0.47, 0.47, 0.45), R, 11, stain=(0.25, 0.23, 0.2), amount=0.35)
    floor *= (1 - 0.35 * grid_lines(R, 1, 3))[..., None]
    material('ConcreteFloor', floor, orm(R, 11, 0.85), 4)
    asph = grunge((0.17, 0.17, 0.18), R, 12, stain=(0.10, 0.10, 0.10), amount=0.3, var=0.25)
    asph *= (1 + 0.25 * (value_noise(R, 256, 13) - 0.5))[..., None]
    material('Asphalt', np.clip(asph, 0, 1), orm(R, 12, 0.92), 6)
    pav = grunge((0.50, 0.48, 0.45), R, 14, amount=0.3)
    pav *= (1 - 0.4 * grid_lines(R, 8, 2))[..., None]
    material('Pavers', pav, orm(R, 14, 0.88), 4)
    # paints and metals
    for nm, col in [('Yellow', (0.78, 0.60, 0.12)), ('Blue', (0.16, 0.30, 0.48)), ('Red', (0.55, 0.14, 0.10)),
                    ('Green', (0.20, 0.36, 0.22)), ('Orange', (0.78, 0.36, 0.10)), ('Grey', (0.50, 0.52, 0.53)),
                    ('Olive', (0.30, 0.32, 0.18)), ('White', (0.78, 0.78, 0.75))]:
        solid('Paint' + nm, col, 3, 0.65, 0.25, stain=(0.36, 0.20, 0.12), amount=0.45)
    solid('SteelDark', (0.20, 0.21, 0.23), 2, 0.55, 0.8, stain=(0.32, 0.18, 0.10), amount=0.35)
    solid('Rust', (0.40, 0.22, 0.12), 2, 0.85, 0.4, stain=(0.20, 0.10, 0.06), amount=0.5)
    solid('Rubber', (0.06, 0.06, 0.06), 1, 0.95, stain=(0.1, 0.1, 0.1), amount=0.1)
    # corrugated: containers and siding (ridges run vertically in the texture's U axis)
    for nm, col in [('Red', (0.52, 0.13, 0.10)), ('Blue', (0.14, 0.28, 0.46)), ('Green', (0.17, 0.33, 0.22)),
                    ('Orange', (0.74, 0.34, 0.10)), ('Grey', (0.46, 0.48, 0.49)), ('Teal', (0.12, 0.38, 0.40))]:
        c = grunge(col, R, 300 + len(nm) * 7, stain=(0.35, 0.18, 0.10), amount=0.55) * stripes_v(R, 32, 0.28)[..., None]
        material('Container' + nm, np.clip(c, 0, 1), orm(R, 301, 0.6, 0.15, 0.4), 2.44)
    sid = grunge((0.42, 0.47, 0.50), R, 320, stain=(0.30, 0.20, 0.14), amount=0.45) * stripes_v(R, 24, 0.25)[..., None]
    material('Siding', np.clip(sid, 0, 1), orm(R, 320, 0.6, 0.15, 0.3), 4)
    roof = grunge((0.30, 0.31, 0.32), R, 321, stain=(0.25, 0.15, 0.10), amount=0.4) * stripes_v(R, 32, 0.2)[..., None]
    material('RoofMetal', np.clip(roof, 0, 1), orm(R, 321, 0.6, 0.15, 0.5), 4)
    gr = np.full((R, R, 3), 0.16) * (1 + 0.5 * grid_lines(R, 16, 5))[..., None]
    gr = gr * (1 - 0.3 * blotch(R, 330, 3)[..., None]) + np.array([0.2, 0.1, 0.05]) * 0.2 * blotch(R, 331, 4)[..., None]
    material('Grating', np.clip(gr, 0, 1), orm(R, 330, 0.5, 0.1, 0.8), 1)
    yy, xx = np.mgrid[0:R, 0:R]
    haz = np.where(((xx + yy) // (R // 8)) % 2 == 0, 1.0, 0.0)
    hz = haz[..., None] * np.array([0.82, 0.62, 0.08]) + (1 - haz[..., None]) * np.array([0.05, 0.05, 0.05])
    material('Hazard', np.clip(hz * (1 - 0.25 * blotch(R, 340, 4)[..., None]), 0, 1), orm(R, 340, 0.7), 1)
    wood = grunge((0.45, 0.32, 0.20), R, 350, stain=(0.25, 0.16, 0.10), amount=0.3)
    wood *= (1 - 0.3 * grid_lines(R, 4, 3, 'y'))[..., None] * (1 + 0.15 * (value_noise(R, 64, 351)[:, :1] - 0.5))[..., None]
    material('Wood', np.clip(wood, 0, 1), orm(R, 350, 0.85), 1.2)
    # buildings
    def windows(base, lit_col, seed, cols=4, rows=4, lit_frac=0.3, frame=(0.12, 0.13, 0.14), glass=(0.10, 0.16, 0.22)):
        c = grunge(base, R, seed, amount=0.35)
        e = np.zeros((R, R, 3))
        cw, rh = R // cols, R // rows
        r2 = np.random.default_rng(seed)
        for i in range(rows):
            for j in range(cols):
                y0, x0 = i * rh + rh // 5, j * cw + cw // 6
                y1, x1 = (i + 1) * rh - rh // 6, (j + 1) * cw - cw // 6
                c[y0:y1, x0:x1] = glass
                c[y0 - 3:y0, x0:x1] = frame; c[y1:y1 + 3, x0:x1] = frame
                if r2.random() < lit_frac:
                    e[y0:y1, x0:x1] = lit_col; c[y0:y1, x0:x1] = np.array(lit_col) * 0.6
        return np.clip(c, 0, 1), np.clip(e, 0, 1)
    c, e = windows((0.30, 0.33, 0.36), (0.9, 0.72, 0.45), 400, 2, 1, 0.25, glass=(0.12, 0.18, 0.24))
    material('TowerGlass', c, orm(R, 400, 0.25, 0.1, 0.6), 4, emissive=e * 0.8)
    c, e = windows((0.28, 0.26, 0.25), (0.85, 0.6, 0.35), 401, 4, 3, 0.2, glass=(0.08, 0.10, 0.12))
    material('FactoryFacade', c, orm(R, 401, 0.85), 8, emissive=e * 0.6)
    c = grunge((0.47, 0.25, 0.18), R, 402, stain=(0.25, 0.15, 0.1), amount=0.3)
    c *= (1 - 0.35 * np.maximum(grid_lines(R, 32, 2, 'y'), ((xx // (R // 16) + (yy // (R // 32)) % 2 * 0.5) % 1 < 0.06)))[..., None]
    material('Brick', np.clip(c, 0, 1), orm(R, 402, 0.9), 2)
    glass_dark = grunge((0.08, 0.11, 0.14), R, 403, amount=0.2)
    material('GlassDark', glass_dark, orm(R, 403, 0.2, 0.05, 0.3), 2)
    # military
    sb = grunge((0.52, 0.45, 0.32), R, 500, stain=(0.32, 0.26, 0.18), amount=0.35)
    bag = ((np.sin(xx / R * np.pi * 4 + (yy // (R // 4)) % 2 * np.pi / 2) ** 2) * (np.sin(yy / R * np.pi * 4) ** 2)) ** 0.3
    material('Sandbag', np.clip(sb * (0.65 + 0.35 * bag)[..., None], 0, 1), orm(R, 500, 0.95), 1)
    hs = grunge((0.56, 0.50, 0.36), R, 501, stain=(0.35, 0.28, 0.18), amount=0.4)
    hs *= (1 - 0.45 * grid_lines(R, 6, 3))[..., None]
    material('Hesco', np.clip(hs, 0, 1), orm(R, 501, 0.9, 0.1, 0.1), 1)
    solid('Canvas', (0.30, 0.32, 0.20), 3, 0.95, stain=(0.2, 0.2, 0.12), amount=0.3)
    camo = grunge((0.28, 0.30, 0.18), R, 510, amount=0)
    for k, col in enumerate([(0.18, 0.20, 0.12), (0.38, 0.34, 0.22), (0.12, 0.13, 0.10)]):
        m = blotch(R, 511 + k, 3, 0.55 + 0.04 * k, 0.03)
        camo = camo * (1 - m[..., None]) + np.array(col) * m[..., None]
    material('Camo', camo, orm(R, 510, 0.8, 0.1, 0.3), 3)
    # nature
    gcol = grunge((0.20, 0.30, 0.12), R, 600, stain=(0.28, 0.24, 0.12), amount=0.35, var=0.25)
    material('Grass', gcol, orm(R, 600, 0.95), 4)
    material('Dirt', grunge((0.33, 0.25, 0.17), R, 601, stain=(0.22, 0.17, 0.12), amount=0.4, var=0.2), orm(R, 601, 0.95), 4)
    material('Rock', grunge((0.40, 0.39, 0.36), R, 602, stain=(0.25, 0.24, 0.20), amount=0.45, var=0.3), orm(R, 602, 0.9), 2)
    material('Hay', np.clip(grunge((0.66, 0.54, 0.26), R, 603, stain=(0.45, 0.35, 0.15), amount=0.3) * stripes_v(R, 6, 0.2)[..., None], 0, 1), orm(R, 603, 0.95), 1)
    material('Bark', np.clip(grunge((0.26, 0.19, 0.13), R, 604, amount=0.3) * stripes_v(R, 10, 0.3)[..., None], 0, 1), orm(R, 604, 0.95), 1)
    # alpha cards: foliage clusters and grass blades
    leaf = np.zeros((R, R)); r2 = np.random.default_rng(610)
    for _ in range(900):
        cx, cy, rr = r2.integers(0, R), r2.integers(0, R), r2.integers(6, 18)
        d = (xx - cx) ** 2 + (yy - cy) ** 2
        leaf = np.maximum(leaf, (d < rr * rr).astype(float))
    fol = grunge((0.16, 0.27, 0.10), R, 611, stain=(0.10, 0.17, 0.06), amount=0.5, var=0.35)
    material('Foliage', fol, orm(R, 611, 0.9), 2, alpha=leaf)
    blades = np.zeros((R, R))
    for _ in range(420):
        x0 = r2.integers(0, R); h = r2.integers(R // 3, R); w = r2.integers(2, 5); lean = r2.normal(0, 0.15)
        for y in range(R - h, R):
            t = (R - y) / h; x = int(x0 + lean * (R - y)) % R
            ww = max(1, int(w * (1 - t)))
            blades[y, max(0, x - ww):x + ww] = 1
    tg = grunge((0.30, 0.36, 0.14), R, 612, stain=(0.45, 0.40, 0.18), amount=0.4, var=0.3)
    tg *= (0.6 + 0.4 * (1 - yy / R))[..., None]
    material('TallGrass', np.clip(tg, 0, 1), orm(R, 612, 0.95), 2, alpha=blades)
    chain = np.maximum(((xx + yy) % 24 < 2), ((xx - yy) % 24 < 2)).astype(float)
    material('ChainLink', np.full((R, R, 3), 0.45), orm(R, 620, 0.5, 0.1, 0.8), 1, alpha=chain)
    material('Water', grunge((0.04, 0.09, 0.11), R, 630, amount=0.0, var=0.35), orm(R, 630, 0.12, 0.05), 8)
    # markings
    material('MarkWhite', np.full((R, R, 3), 0.78) * (1 - 0.3 * blotch(R, 640, 6))[..., None], orm(R, 640, 0.8), 1)
    material('MarkYellow', np.array([0.80, 0.62, 0.10])[None, None] * (1 - 0.3 * blotch(R, 641, 6))[..., None], orm(R, 641, 0.8), 1)
    hp = grunge((0.22, 0.24, 0.22), R, 642, amount=0.2)
    rad = np.hypot(xx - R / 2, yy - R / 2)
    ring = (np.abs(rad - R * 0.42) < R * 0.025)
    hbar = ((np.abs(xx - R * 0.35) < R * 0.04) | (np.abs(xx - R * 0.65) < R * 0.04)) & (np.abs(yy - R / 2) < R * 0.22)
    hmid = (np.abs(yy - R / 2) < R * 0.035) & (np.abs(xx - R / 2) < R * 0.15)
    hp[ring | hbar | hmid] = (0.85, 0.85, 0.80)
    material('Helipad', hp, orm(R, 642, 0.85), 20)


# ----------------------------------------------------------------------------- geometry
class Mesh:
    """Accumulates faces in local metres; box-mapped UVs from object space per material tile."""

    def __init__(self, name, pivot='center'):
        self.name = name; self.pivot = pivot
        self.bm = bmesh.new(); self.mats = []; self.uv = self.bm.loops.layers.uv.new('UVMap')

    def _mat(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)

    def face(self, pts, m):
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs); f.material_index = self._mat(m)
        tile = MATS[m][0]
        n = f.normal if f.normal.length > 0 else None
        f.normal_update(); n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for loop in f.loops:
            co = loop.vert.co
            if ax == 0: u, v = co.y * (1 if n.x > 0 else -1), co.z
            elif ax == 1: u, v = co.x * (-1 if n.y > 0 else 1), co.z
            else: u, v = co.x, co.y
            loop[self.uv].uv = (u / tile, v / tile)
        return f

    def box(self, x0, y0, z0, x1, y1, z1, m, skip=(), mat=None):
        P = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        if mat is not None: P = [tuple(mat @ __import__('mathutils').Vector(p)) for p in P]
        F = {'bottom': (0, 3, 2, 1), 'top': (4, 5, 6, 7), '-y': (0, 1, 5, 4), '+x': (1, 2, 6, 5), '+y': (2, 3, 7, 6), '-x': (3, 0, 4, 7)}
        for k, idx in F.items():
            if k not in skip: self.face([P[i] for i in idx], m)

    def cyl(self, cx, cy, z0, z1, r, m, seg=12, caps=True, axis='z', r1=None):
        r1 = r if r1 is None else r1
        ring = [(math.cos(2 * math.pi * i / seg), math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        def P(a, b, z, rr):
            if axis == 'z': return (cx + a * rr, cy + b * rr, z)
            if axis == 'x': return (z, cx + a * rr, cy + b * rr)
            return (cx + a * rr, z, cy + b * rr)
        for i in range(seg):
            a, b = ring[i]; c, d = ring[(i + 1) % seg]
            q = [P(a, b, z0, r), P(c, d, z0, r), P(c, d, z1, r1), P(a, b, z1, r1)]
            self.face(q if axis != 'y' else q[::-1], m)
        if caps:
            top = [P(a, b, z1, r1) for a, b in ring]; bot = [P(a, b, z0, r) for a, b in ring][::-1]
            if axis == 'y': top, bot = top[::-1], bot[::-1]
            self.face(top, m); self.face(bot, m)

    def prism(self, poly, z0, z1, m, mtop=None):
        n = len(poly)
        for i in range(n):
            (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
            self.face([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], m)
        self.face([(x, y, z1) for x, y in poly], mtop or m)
        self.face([(x, y, z0) for x, y in poly][::-1], m)

    def ramp(self, x0, y0, x1, y1, z0, z1, m, thick=0.2):
        """Solid wedge rising along +X from z0 at x0 to z1 at x1."""
        self.face([(x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0)][::-1], m)
        self.face([(x0, y0, z0 - thick), (x0, y1, z0 - thick), (x1, y1, z1 - thick), (x1, y0, z1 - thick)][::-1], m)
        self.face([(x0, y0, z0 - thick), (x1, y0, z1 - thick), (x1, y0, z1), (x0, y0, z0)], m)
        self.face([(x0, y1, z0), (x1, y1, z1), (x1, y1, z1 - thick), (x0, y1, z0 - thick)], m)
        self.face([(x1, y0, z1 - thick), (x1, y1, z1 - thick), (x1, y1, z1), (x1, y0, z1)], m)

    def stairs(self, x0, y0, y1, rise, run, m, steps=None, z0=0.0, stringer='SteelDark', solid=False, cleated=False):
        """cleated=True: a ramp with 3 cm tread cleats instead of 20 cm steps. Recast voxelises 20 cm steps
        differently depending on where the stair sits on its cell grid (some placements came out as a ledge);
        a ~32 deg ramp (walkable limit 44) navigates the same everywhere and reads as an industrial stair."""
        steps = steps or max(1, round(rise / 0.2))
        h = rise / steps; d = run / steps
        if cleated:
            self.ramp(x0, y0, x0 + run, y1, z0, z0 + rise, m, 0.12)
            for i in range(1, steps):
                xa = x0 + i * d; za = z0 + i * h
                self.box(xa - 0.03, y0, za - 0.05, xa + 0.03, y1, za + 0.03, stringer)
            steps = 0
        for i in range(steps):
            xa = x0 + i * d
            zb = z0 if solid else z0 + i * h - 0.05
            self.box(xa, y0, zb, xa + d, y1, z0 + (i + 1) * h, m)
        for yy in (y0 - 0.06, y1):
            self.face([(x0, yy, z0), (x0 + run, yy, z0 + rise), (x0 + run, yy, z0 + rise + 0.25), (x0, yy, z0 + 0.25)], stringer)
            self.face([(x0, yy + 0.06, z0 + 0.25), (x0 + run, yy + 0.06, z0 + rise + 0.25), (x0 + run, yy + 0.06, z0 + rise), (x0, yy + 0.06, z0)], stringer)

    def railing(self, pts, z, m='PaintYellow', h=1.05, post=1.5):
        for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
            L = math.hypot(bx - ax, by - ay); n = max(1, round(L / post))
            for i in range(n + 1):
                px, py = ax + (bx - ax) * i / n, ay + (by - ay) * i / n
                self.box(px - 0.03, py - 0.03, z, px + 0.03, py + 0.03, z + h, m)
            for hh in (h, h * 0.5):
                dx, dy = (bx - ax) / L, (by - ay) / L; nx, ny = -dy * 0.025, dx * 0.025
                zz = z + hh
                self.face([(ax + nx, ay + ny, zz - 0.05), (bx + nx, by + ny, zz - 0.05), (bx + nx, by + ny, zz), (ax + nx, ay + ny, zz)], m)
                self.face([(ax - nx, ay - ny, zz), (bx - nx, by - ny, zz), (bx - nx, by - ny, zz - 0.05), (ax - nx, ay - ny, zz - 0.05)], m)
                self.face([(ax - nx, ay - ny, zz), (ax + nx, ay + ny, zz), (bx + nx, by + ny, zz), (bx - nx, by - ny, zz)], m)

    def slope_rail(self, x0, x1, y, z0, z1, m='PaintYellow', h=1.0, post=1.5):
        """Stair handrail following the slope (posts + top and mid rails), on the stair's edge line y."""
        n = max(1, round((x1 - x0) / post))
        zf = lambda x: z0 + (z1 - z0) * (x - x0) / (x1 - x0)
        for i in range(n + 1):
            px = x0 + (x1 - x0) * i / n
            self.box(px - 0.03, y - 0.03, zf(px), px + 0.03, y + 0.03, zf(px) + h, m)
        for hh in (h, h * 0.5):
            for side in (-0.025, 0.025):
                q = [(x0, y + side, z0 + hh - 0.05), (x1, y + side, z1 + hh - 0.05), (x1, y + side, z1 + hh), (x0, y + side, z0 + hh)]
                self.face(q if side > 0 else q[::-1], m)
            self.face([(x0, y - 0.025, z0 + hh), (x1, y - 0.025, z1 + hh), (x1, y + 0.025, z1 + hh), (x0, y + 0.025, z0 + hh)][::-1], m)

    def card(self, cx, cy, w, h, yaw, m, z0=0.0):
        c, s = math.cos(yaw), math.sin(yaw)
        a = (cx - c * w / 2, cy - s * w / 2); b = (cx + c * w / 2, cy + s * w / 2)
        self.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z0 + h), (a[0], a[1], z0 + h)], m)
        self.face([(a[0], a[1], z0 + h), (b[0], b[1], z0 + h), (b[0], b[1], z0), (a[0], a[1], z0)], m)


MESHES = []
META = {}


def mesh(name, pivot='center', role='prop', collision='complex', minimap=True, note=''):
    def deco(fn):
        MESHES.append((name, fn)); META[name] = dict(pivot=pivot, role=role, collision=collision, minimap=minimap, note=note)
        return fn
    return deco


# ---- industrial / factory -------------------------------------------------------
@mesh('K_IndWall_4x8', pivot='min', role='wall', note='4 m x 8 m siding wall, x 0..4, y 0..0.25')
def _(M):
    M.box(0, 0, 0, 4, 0.25, 8, 'Siding'); M.box(0, -0.05, 0, 4, 0.3, 0.6, 'ConcreteDark')


@mesh('K_IndWall_Window_4x8', pivot='min', role='wall')
def _(M):
    M.box(0, 0, 0, 4, 0.25, 4.8, 'Siding'); M.box(0, 0, 6.6, 4, 0.25, 8, 'Siding')
    for x0, x1 in ((0, 0.3), (1.85, 2.15), (3.7, 4)): M.box(x0, 0, 4.8, x1, 0.25, 6.6, 'SteelDark')
    M.box(0.3, 0.08, 4.8, 1.85, 0.17, 6.6, 'GlassDark'); M.box(2.15, 0.08, 4.8, 3.7, 0.17, 6.6, 'GlassDark')
    M.box(0, -0.05, 0, 4, 0.3, 0.6, 'ConcreteDark')


@mesh('K_IndWall_Door_4x8', pivot='min', role='wall', note='open roller door, 3.6 x 5 m clear')
def _(M):
    M.box(0, 0, 5, 4, 0.25, 8, 'Siding'); M.box(0, 0, 0, 0.2, 0.25, 5, 'PaintYellow'); M.box(3.8, 0, 0, 4, 0.25, 5, 'PaintYellow')
    M.box(0.2, -0.3, 5, 3.8, 0.35, 5.6, 'SteelDark'); M.box(0.2, 0, 4.9, 3.8, 0.25, 5.0, 'Hazard')


@mesh('K_IndRoof_8x8', pivot='min', role='roof', minimap=False, note='roof panel, hidden in tactical map bake')
def _(M):
    M.box(0, 0, 0, 8, 8, 0.25, 'RoofMetal')
    for y in (0, 4): M.box(0, y + 1.9, -0.6, 8, y + 2.1, 0, 'SteelDark')


@mesh('K_SteelColumn_8', role='column')
def _(M):
    M.box(-0.2, -0.2, 0, 0.2, 0.2, 8, 'PaintBlue'); M.box(-0.3, -0.3, 0, 0.3, 0.3, 0.15, 'SteelDark')


@mesh('K_Catwalk_4', pivot='min', role='walkway', note='4 x 2.5 grating deck, top at z=0, rails on both long sides')
def _(M):
    M.box(0, 0, -0.15, 4, 2.5, 0, 'Grating'); M.box(0, 0, -0.4, 4, 0.12, -0.15, 'PaintYellow'); M.box(0, 2.38, -0.4, 4, 2.5, -0.15, 'PaintYellow')
    M.railing([(0, 0.05), (4, 0.05)], 0); M.railing([(0, 2.45), (4, 2.45)], 0)


@mesh('K_Catwalk_4_Open', pivot='min', role='walkway', note='4 x 2.5 grating deck, no rails (wall side / joins)')
def _(M):
    M.box(0, 0, -0.15, 4, 2.5, 0, 'Grating'); M.box(0, 0, -0.4, 4, 0.12, -0.15, 'PaintYellow'); M.box(0, 2.38, -0.4, 4, 2.5, -0.15, 'PaintYellow')


@mesh('K_Catwalk_4_Rail1', pivot='min', role='walkway', note='rail on +Y side only')
def _(M):
    M.box(0, 0, -0.15, 4, 2.5, 0, 'Grating'); M.box(0, 0, -0.4, 4, 0.12, -0.15, 'PaintYellow'); M.box(0, 2.38, -0.4, 4, 2.5, -0.15, 'PaintYellow')
    M.railing([(0, 2.45), (4, 2.45)], 0)


@mesh('K_CatwalkLeg_4', role='column')
def _(M):
    M.box(-0.1, -0.1, 0, 0.1, 0.1, 4, 'PaintYellow')


@mesh('K_StairSteel_4', pivot='min', role='stair', note='rise 4 m over 6.4 m run along +X, 1.6 m wide (y 0..1.6)')
def _(M):
    M.stairs(0, 0, 1.6, 4.0, 6.4, 'Grating', steps=20, cleated=True)
    M.slope_rail(0, 6.4, 0.03, 0, 4.0); M.slope_rail(0, 6.4, 1.57, 0, 4.0)


@mesh('K_StairSteel_4W', pivot='min', role='stair', note='wide: rise 4 m over 6.4 m run along +X, 2.2 m wide (y 0..2.2); '
      'use where the 1.6 m stair leaves too narrow a navmesh strip')
def _(M):
    M.stairs(0, 0, 2.2, 4.0, 6.4, 'Grating', steps=20, cleated=True)
    M.slope_rail(0, 6.4, 0.03, 0, 4.0); M.slope_rail(0, 6.4, 2.17, 0, 4.0)
    for x in (2.1, 4.3): M.box(x - 0.08, 0.7, 0, x + 0.08, 0.9, 4.0 * x / 6.4 - 0.1, 'SteelDark')


@mesh('K_StairSteel_2p6', pivot='min', role='stair', note='rise 2.6 m (one container) over 4.2 m run along +X, 2.0 m wide')
def _(M):
    M.stairs(0, 0, 2.0, 2.6, 4.2, 'Grating', steps=13, cleated=True)
    M.slope_rail(0, 4.2, 0.03, 0, 2.6); M.slope_rail(0, 4.2, 1.97, 0, 2.6)


@mesh('K_StairConcrete_3', pivot='min', role='stair', note='solid concrete stair, rise 3.5 m over 6 m, 3 m wide')
def _(M):
    M.stairs(0, 0, 3.0, 3.5, 6.0, 'Concrete', steps=18, solid=True, stringer='ConcreteDark')


@mesh('K_Conveyor_4', role='low', note='4 x 1.2 m, top 0.75 m: jump-on low cover')
def _(M):
    M.box(-2, -0.6, 0.6, 2, 0.6, 0.75, 'Rubber'); M.box(-2, -0.65, 0.45, 2, -0.55, 0.8, 'PaintYellow'); M.box(-2, 0.55, 0.45, 2, 0.65, 0.8, 'PaintYellow')
    for x in (-1.8, 1.8):
        for y in (-0.55, 0.45): M.box(x - 0.06, y, 0, x + 0.06, y + 0.1, 0.6, 'SteelDark')
    M.box(-1.9, -0.5, 0.1, 1.9, 0.5, 0.2, 'SteelDark')


@mesh('K_Machine_Press', role='hide', note='3 x 3 m footprint, 4.5 m tall: full cover')
def _(M):
    M.box(-1.5, -1.5, 0, 1.5, 1.5, 0.6, 'ConcreteDark'); M.box(-1.3, -1.2, 0.6, 1.3, 1.2, 3.6, 'PaintGreen')
    M.box(-1.5, -1.4, 3.6, 1.5, 1.4, 4.5, 'PaintGreen'); M.box(-0.6, -1.3, 1.2, 0.6, 1.3, 2.4, 'SteelDark')
    M.box(1.3, -0.4, 1.0, 1.6, 0.4, 2.0, 'PaintYellow'); M.cyl(0, 0, 4.5, 4.9, 0.5, 'SteelDark')


@mesh('K_Machine_Lathe', role='low', note='4 x 1.6 m, 1.1 m tall: shoot-over cover, double-jump on')
def _(M):
    M.box(-2, -0.8, 0, 2, 0.8, 0.9, 'PaintGrey'); M.box(-2, -0.8, 0.9, -1.2, 0.8, 1.6, 'PaintGrey')
    M.box(-1.2, -0.3, 0.9, 1.8, 0.3, 1.1, 'SteelDark'); M.box(1.6, -0.6, 0.9, 2, 0.6, 1.4, 'PaintOrange')


@mesh('K_Machine_Generator', role='low', note='2.5 x 1.5 x 1.8')
def _(M):
    M.box(-1.25, -0.75, 0, 1.25, 0.75, 0.25, 'SteelDark'); M.box(-1.15, -0.65, 0.25, 1.15, 0.65, 1.8, 'PaintOrange')
    for x in (-0.6, 0, 0.6): M.box(x - 0.15, -0.67, 0.6, x + 0.15, 0.67, 1.5, 'SteelDark')


@mesh('K_Tank_Vertical', role='hide', note='3 m diameter, 6.2 m tall chemical tank on legs')
def _(M):
    for a in range(4):
        x, y = 1.1 * math.cos(a * math.pi / 2 + 0.78), 1.1 * math.sin(a * math.pi / 2 + 0.78)
        M.box(x - 0.12, y - 0.12, 0, x + 0.12, y + 0.12, 1.2, 'SteelDark')
    M.cyl(0, 0, 1.0, 5.6, 1.5, 'PaintWhite', 16); M.cyl(0, 0, 5.6, 6.2, 1.5, 'PaintWhite', 16, r1=0.6)
    M.cyl(0, 0, 3.0, 3.3, 1.55, 'PaintBlue', 16)


@mesh('K_Tank_Horizontal', role='hide', note='7 m long, 2.4 m diameter fuel tank on saddles, top 3 m')
def _(M):
    for x in (-2.5, 2.5): M.box(x - 0.3, -1.0, 0, x + 0.3, 1.0, 0.9, 'ConcreteDark')
    M.cyl(0, 1.8, -3.5, 3.5, 1.2, 'PaintWhite', 16, axis='x')
    M.cyl(0, 1.8, -3.0, -2.8, 1.25, 'PaintRed', 16, caps=False, axis='x'); M.cyl(0, 1.8, 2.8, 3.0, 1.25, 'PaintRed', 16, caps=False, axis='x')


@mesh('K_PipeRack_8', pivot='center', role='overhead', note='8 m pipe rack, deck at 4 m, walk under')
def _(M):
    for x in (-3.8, 3.8):
        for y in (-1.1, 1.1): M.box(x - 0.15, y - 0.15, 0, x + 0.15, y + 0.15, 4.4, 'PaintBlue')
        M.box(x - 0.15, -1.25, 4.0, x + 0.15, 1.25, 4.3, 'PaintBlue')
    for y in (-1.1, 1.1): M.box(-4, y - 0.12, 4.0, 4, y + 0.12, 4.3, 'PaintBlue')
    for i, (y, r, mm) in enumerate([(-0.8, 0.25, 'PaintGrey'), (-0.2, 0.35, 'PaintYellow'), (0.5, 0.3, 'Rust'), (1.0, 0.15, 'PaintRed')]):
        M.cyl(y, 4.3 + r, -4, 4, r, mm, 10, axis='x')


@mesh('K_Rack_8', role='hide', note='8 x 1.4 x 5 m storage rack with goods: full cover')
def _(M):
    for x in (-4, 0, 4):
        for y in (-0.7, 0.6): M.box(x - 0.06, y, 0, x + 0.06, y + 0.1, 5, 'PaintOrange')
    for z in (0.15, 1.8, 3.4):
        M.box(-4, -0.7, z, 4, 0.7, z + 0.1, 'PaintBlue')
    r2 = np.random.default_rng(77)
    for z in (0.25, 1.9, 3.5):
        x = -3.9
        while x < 3.6:
            w = float(r2.uniform(0.9, 1.4)); h = float(r2.uniform(0.8, 1.4))
            M.box(x, -0.6, z, min(x + w, 3.9), 0.6, z + h, 'Wood' if r2.random() < 0.6 else 'PaintGrey'); x += w + 0.08


@mesh('K_PalletStack', role='low', note='1.2 x 1.0 x 1.3 boxed pallet')
def _(M):
    M.box(-0.6, -0.5, 0, 0.6, 0.5, 0.15, 'Wood'); M.box(-0.55, -0.45, 0.15, 0.55, 0.45, 1.3, 'Wood')
    M.box(-0.56, -0.05, 0.15, 0.56, 0.05, 1.31, 'PaintBlue')


@mesh('K_Pallet', role='decal', note='1.2 x 1.0 x 0.15')
def _(M):
    M.box(-0.6, -0.5, 0, 0.6, 0.5, 0.15, 'Wood')


@mesh('K_Forklift', role='low', note='2.8 x 1.2 x 2.2 (cab); forks +X')
def _(M):
    M.box(-1.4, -0.6, 0.3, 0.6, 0.6, 1.2, 'PaintYellow'); M.box(-1.4, -0.6, 1.2, -0.7, 0.6, 1.5, 'SteelDark')
    for y in (-0.55, 0.5):
        M.box(-0.5, y, 1.2, -0.4, y + 0.05, 2.2, 'SteelDark'); M.box(-1.3, y, 1.2, -1.2, y + 0.05, 2.2, 'SteelDark')
    M.box(-1.35, -0.6, 2.2, -0.35, 0.6, 2.28, 'SteelDark'); M.box(0.6, -0.5, 0.05, 0.75, 0.5, 2.3, 'SteelDark')
    for y in (-0.35, 0.25): M.box(0.75, y, 0.05, 1.9, y + 0.1, 0.12, 'SteelDark')
    for x in (-1.0, 0.3):
        M.cyl(x, -0.62, -0.62 - 0.25 + 0.25, -0.62 + 0.0, 0.3, 'Rubber', 10, axis='y') if False else None
        M.box(x - 0.3, -0.7, 0, x + 0.3, -0.5, 0.6, 'Rubber'); M.box(x - 0.3, 0.5, 0, x + 0.3, 0.7, 0.6, 'Rubber')


@mesh('K_JerseyBarrier', role='low', note='2 x 0.6 x 0.8 m: jump-on low cover')
def _(M):
    M.prism([(-1, -0.3), (1, -0.3), (1, 0.3), (-1, 0.3)], 0, 0.25, 'Concrete')
    M.face([(-1, -0.3, 0.25), (1, -0.3, 0.25), (1, -0.12, 0.8), (-1, -0.12, 0.8)], 'Concrete')
    M.face([(1, 0.3, 0.25), (-1, 0.3, 0.25), (-1, 0.12, 0.8), (1, 0.12, 0.8)], 'Concrete')
    M.face([(-1, -0.12, 0.8), (1, -0.12, 0.8), (1, 0.12, 0.8), (-1, 0.12, 0.8)], 'Concrete')
    M.face([(-1, 0.3, 0.25), (-1, -0.3, 0.25), (-1, -0.12, 0.8), (-1, 0.12, 0.8)], 'Concrete')
    M.face([(1, -0.3, 0.25), (1, 0.3, 0.25), (1, 0.12, 0.8), (1, -0.12, 0.8)], 'Concrete')
    M.box(-1, -0.31, 0.35, 1, 0.31, 0.45, 'Hazard')


@mesh('K_ConcreteWall_4', pivot='min', role='wall', note='perimeter wall 4 x 0.4 x 3.5, x 0..4')
def _(M):
    M.box(0, 0, 0, 4, 0.4, 3.5, 'Concrete'); M.box(0, -0.05, 3.5, 4, 0.45, 3.7, 'ConcreteDark')


@mesh('K_ChainFence_4', pivot='min', role='fence', collision='pawn_only', note='chain-link fence 4 x 3 m: blocks movement, not sight or bullets')
def _(M):
    for x in (0.05, 3.95): M.cyl(x, 0, 0, 3.1, 0.05, 'PaintGrey', 6)
    M.cyl(0, 3.0, 0, 4, 0.03, 'PaintGrey', 6, axis='x')
    M.card(2, 0, 3.9, 2.95, 0, 'ChainLink')


@mesh('K_LoadingDock_8', pivot='min', role='low', note='8 x 4 m dock, top 1.2 m (double-jump or ramp)')
def _(M):
    M.box(0, 0, 0, 8, 4, 1.2, 'Concrete'); M.box(0, -0.05, 1.1, 8, 4, 1.25, 'Hazard')
    for x in (1, 4, 7): M.box(x - 0.25, -0.25, 0.3, x + 0.25, 0, 1.0, 'Rubber')


@mesh('K_DockRamp', pivot='min', role='ramp', note='ramp 6 m long x 3 m wide rising 1.2 m along +X')
def _(M):
    M.ramp(0, 0, 6, 3, 0, 1.2, 'Concrete', 1.2)


@mesh('K_Smokestack', role='backdrop', note='3 m diameter, 32 m tall')
def _(M):
    M.cyl(0, 0, 0, 32, 1.8, 'Brick', 14, r1=1.4)
    for z in (26, 29): M.cyl(0, 0, z, z + 0.6, 1.55, 'PaintRed', 14)


@mesh('K_BackdropFactory', role='backdrop', note='40 x 20 x 14 m factory block with sawtooth roof')
def _(M):
    M.box(-20, -10, 0, 20, 10, 12, 'FactoryFacade')
    for i in range(5):
        x0 = -20 + i * 8
        M.face([(x0, -10, 12), (x0 + 8, -10, 12), (x0 + 8, -10, 14), (x0, -10, 12)], 'RoofMetal')
        M.prism([(x0, -10), (x0 + 8, -10), (x0 + 8, 10), (x0, 10)], 12, 12.2, 'RoofMetal')
        M.box(x0 + 7.7, -10, 12, x0 + 8, 10, 14.5, 'GlassDark')


@mesh('K_BackdropTower', role='backdrop', note='24 x 24 x 90 m glass tower (far backdrop)')
def _(M):
    M.box(-12, -12, 0, 12, 12, 90, 'TowerGlass'); M.box(-12.3, -12.3, 90, 12.3, 12.3, 91.5, 'ConcreteDark')
    M.box(-6, -6, 91.5, 6, 6, 95, 'SteelDark')


@mesh('K_LightMast', role='decor', note='12 m floodlight mast')
def _(M):
    M.cyl(0, 0, 0, 12, 0.18, 'PaintGrey', 8, r1=0.12); M.box(-1.2, -0.3, 11.6, 1.2, 0.3, 12.4, 'SteelDark')
    for x in (-0.8, 0, 0.8): M.box(x - 0.3, 0.3, 11.7, x + 0.3, 0.5, 12.3, 'PaintWhite')


@mesh('K_Office_8x12', role='hide', note='8 x 12 x 4 m site office; roof walkable at 4.1 m, railing on 3 sides, +X edge open')
def _(M):
    M.box(-4, -6, 0, 4, 6, 4, 'PaintWhite'); M.box(-4.1, -6.1, 3.9, 4.1, 6.1, 4.1, 'ConcreteDark')
    for y in (-4, -1, 2):
        M.box(-4.05, y, 1.3, 4.05, y + 2.0, 2.6, 'GlassDark')
    M.box(4.0, 3.6, 0, 4.06, 4.8, 2.3, 'PaintBlue')
    M.railing([(4, -6), (-4, -6), (-4, 6), (4, 6)], 4.1)  # +X edge left open: stair / jump-off side


# ---- shipyard -------------------------------------------------------------------
for col in ('Red', 'Blue', 'Green', 'Orange', 'Grey', 'Teal'):
    for L, tag in ((6.06, '20'), (12.19, '40')):
        def make(M, L=L, col=col):
            m = 'Container' + col
            M.box(-L / 2, -1.22, 0, L / 2, 1.22, 2.59, m)
            M.box(-L / 2 - 0.02, -1.24, 0, -L / 2 + 0.15, 1.24, 2.61, 'SteelDark'); M.box(L / 2 - 0.15, -1.24, 0, L / 2 + 0.02, 1.24, 2.61, 'SteelDark')
            for x in (-L / 2 + 0.6, L / 2 - 0.6): pass
            M.box(L / 2 + 0.0, -0.9, 0.2, L / 2 + 0.05, -0.85, 2.4, 'SteelDark'); M.box(L / 2, 0.85, 0.2, L / 2 + 0.05, 0.9, 2.4, 'SteelDark')
        mesh(f'K_Container{tag}_{col}', role='hide', note=f'{L} x 2.44 x 2.59 m ISO container; stack every 2.59 m')(make)


@mesh('K_GantryCrane', role='hide', note='ship-to-shore crane: legs 16 m (X) x 14 m (Y) apart, boom to +Y; 34 m tall')
def _(M):
    for x in (-8, 8):
        for y in (-7, 7):
            M.box(x - 0.7, y - 0.7, 0, x + 0.7, y + 0.7, 1.2, 'Rubber')
            M.box(x - 0.55, y - 0.55, 1.2, x + 0.55, y + 0.55, 30, 'PaintOrange')
        M.box(x - 0.6, -7.6, 12, x + 0.6, 7.6, 13.2, 'PaintOrange')
    for y in (-7, 7): M.box(-8.6, y - 0.6, 28, 8.6, y + 0.6, 30, 'PaintOrange')
    M.box(-2, -30, 29, 2, 40, 31, 'PaintOrange'); M.box(-3, -12, 30, 3, -6, 34, 'PaintWhite')
    M.box(-1.5, 6, 24, 1.5, 9, 28.5, 'PaintWhite')


@mesh('K_Bollard', role='low', note='mooring bollard 0.8 m')
def _(M):
    M.cyl(0, 0, 0, 0.55, 0.3, 'SteelDark', 10); M.cyl(0, 0, 0.55, 0.8, 0.4, 'SteelDark', 10)


@mesh('K_QuayEdge_8', pivot='min', role='low', note='8 m quay edge kerb + fender, top 0.4 m')
def _(M):
    M.box(0, 0, 0, 8, 0.8, 0.4, 'ConcreteDark'); M.box(0, 0.8, -3, 8, 1.2, 0.3, 'Concrete')
    for x in (1, 4, 7): M.box(x - 0.5, 1.2, -2.0, x + 0.5, 1.6, 0.0, 'Rubber')


@mesh('K_ShipHull', role='structure', note='cargo ship hull 65 x 18 m, deck 5.6 m; bow +X; railing gaps at local x -6..-2 and 14..18')
def _(M):
    poly = [(-32, -9), (24, -9), (30, -6), (33, 0), (30, 6), (24, 9), (-32, 9)]
    M.prism(poly, -6, 5.5, 'PaintRed', mtop='SteelDark')
    M.prism([(x * 1.002, y * 1.002) for x, y in poly], 3.0, 3.5, 'PaintWhite')
    for side in (-1, 1):  # gangway openings at local x -6..-2 and 14..18
        for xa, xb in ((-31.5, -6), (-2, 14), (18, 24)):
            M.railing([(xa, 8.7 * side), (xb, 8.7 * side)], 5.5, 'PaintWhite')
    M.box(-24, -7, 5.5, 20, 7, 5.6, 'Grating')


@mesh('K_ShipBridge', role='hide', note='bridge superstructure 10 x 16 x 10 m; wing deck at +4 m (stairs in layout)')
def _(M):
    M.box(-5, -6, 0, 5, 6, 8, 'PaintWhite')
    for z in (2.6, 5.4): M.box(-5.05, -6.05, z, 5.05, 6.05, z + 1.0, 'GlassDark')
    M.box(-4, -8, 4, 4, 8, 4.25, 'SteelDark'); M.railing([(-4, -8), (4, -8)], 4.25, 'PaintWhite'); M.railing([(-4, 8), (4, 8)], 4.25, 'PaintWhite')
    M.box(-4.5, -5, 8, 4.5, 5, 10, 'PaintWhite'); M.box(-4.6, -5.1, 8.6, 4.6, 5.1, 9.4, 'GlassDark')
    M.cyl(2, 0, 10, 14, 0.8, 'PaintRed', 10)


@mesh('K_Gangway', pivot='min', role='ramp', note='gangway ramp 14 m x 2 m rising 5.5 m along +X')
def _(M):
    M.ramp(0, 0, 14, 2, 0, 5.5, 'Grating', 0.3)
    M.railing([(0, 0.05), (14, 0.05)], 0, 'PaintWhite') if False else None
    for y in (0.05, 1.95):
        for i in range(8):
            x = i * 2; M.box(x - 0.03, y - 0.03, 5.5 * x / 14, x + 0.03, y + 0.03, 5.5 * x / 14 + 1.0, 'PaintWhite')
        M.face([(0, y - 0.03, 1.0), (14, y - 0.03, 6.5), (14, y - 0.03, 6.45), (0, y - 0.03, 0.95)][::-1], 'PaintWhite')
        M.face([(0, y + 0.03, 1.0), (14, y + 0.03, 6.5), (14, y + 0.03, 6.45), (0, y + 0.03, 0.95)], 'PaintWhite')


@mesh('K_Water_120', role='water', collision='none', minimap=True, note='120 x 120 m water surface at z=-1.5 m')
def _(M):
    M.face([(-60, -60, -1.5), (60, -60, -1.5), (60, 60, -1.5), (-60, 60, -1.5)], 'Water')


@mesh('K_StraddleCarrier', role='hide', note='straddle carrier 9 x 5 x 14 m frame (walk under, legs = cover)')
def _(M):
    for x in (-4.2, 4.2):
        for y in (-2.3, 2.3):
            M.box(x - 0.35, y - 0.35, 0, x + 0.35, y + 0.35, 1.0, 'Rubber'); M.box(x - 0.3, y - 0.3, 1.0, x + 0.3, y + 0.3, 13, 'PaintYellow')
        M.box(x - 0.35, -2.6, 0.9, x + 0.35, 2.6, 1.5, 'PaintYellow')
    for y in (-2.3, 2.3): M.box(-4.5, y - 0.4, 12.5, 4.5, y + 0.4, 13.6, 'PaintYellow')
    M.box(3.2, -2.3, 13.6, 4.6, -0.5, 15.2, 'PaintWhite')


# ---- skyscraper street ----------------------------------------------------------
@mesh('K_Tower_A', role='hide', note='24 x 24 x 80 m glass tower; storefront podium is built from NewMap facades')
def _(M):
    M.box(-12, -12, 0, 12, 12, 80, 'TowerGlass'); M.box(-12.4, -12.4, 80, 12.4, 12.4, 81.5, 'ConcreteDark')
    for z in range(8, 80, 12): M.box(-12.1, -12.1, z, 12.1, 12.1, z + 0.5, 'ConcreteDark')


@mesh('K_Tower_B', role='hide', note='20 x 32 x 64 m tower with setback crown')
def _(M):
    M.box(-10, -16, 0, 10, 16, 52, 'TowerGlass'); M.box(-8, -13, 52, 8, 13, 64, 'TowerGlass')
    M.box(-10.3, -16.3, 52, 10.3, 16.3, 52.6, 'ConcreteDark'); M.box(-3, -3, 64, 3, 3, 70, 'SteelDark')
    M.box(-8.2, -13.2, 64, 8.2, 13.2, 64.5, 'ConcreteDark')


@mesh('K_Podium_12x12', role='hide', note='12 x 12 x 7 m podium block; flat roof walkable at 7 m (parapets per level)')
def _(M):
    M.box(-6, -6, 0, 6, 6, 7, 'Concrete')
    for y in (-6.05, 6.05):
        M.box(-5.5, y - 0.02, 0.4, 5.5, y + 0.02, 3.4, 'GlassDark')
    for x in (-6.05, 6.05):
        M.box(x - 0.02, -5.5, 0.4, x + 0.02, 5.5, 3.4, 'GlassDark')
    M.box(-6.1, -6.1, 3.6, 6.1, 6.1, 4.0, 'ConcreteDark')
    # parapets are placed per level (K_Parapet_4) so bridge/stair openings can be left


@mesh('K_Skybridge_24', pivot='center', role='walkway', note='24 x 4 m pedestrian bridge along X, deck at z=0 (place at +7 m), parapets 1.1 m')
def _(M):
    M.box(-12, -2, -0.6, 12, 2, 0, 'Concrete'); M.box(-12, -2.1, -1.2, 12, 2.1, -0.6, 'ConcreteDark')
    for y in (-2, 1.8): M.box(-12, y, 0, 12, y + 0.2, 1.1, 'Concrete')
    for x in (-11, -5.5, 0, 5.5, 11):
        for y in (-2, 1.8): M.box(x - 0.1, y, 1.1, x + 0.1, y + 0.2, 3.0, 'SteelDark')
    M.box(-12, -2.2, 3.0, 12, 2.2, 3.2, 'GlassDark')


@mesh('K_Bus', role='hide', note='12 x 2.6 x 3.2 m city bus')
def _(M):
    M.box(-6, -1.3, 0.45, 6, 1.3, 3.1, 'PaintBlue'); M.box(-5.6, -1.32, 1.6, 5.2, 1.32, 2.6, 'GlassDark')
    M.box(5.6, -1.2, 1.2, 6.02, 1.2, 2.7, 'GlassDark'); M.box(-6, -1.3, 3.1, 6, 1.3, 3.25, 'PaintWhite')
    for x in (-4, 3.8):
        for y in (-1.25, 0.95): M.box(x - 0.5, y, 0, x + 0.5, y + 0.3, 0.9, 'Rubber')


@mesh('K_Car_Sedan', role='low', note='4.6 x 1.9 x 1.45 m sedan: double-jump on')
def _(M):
    M.box(-2.3, -0.95, 0.3, 2.3, 0.95, 0.95, 'PaintGrey')
    M.prism([(-1.2, -0.85), (1.0, -0.85), (1.0, 0.85), (-1.2, 0.85)], 0.95, 1.45, 'GlassDark')
    for x in (-1.5, 1.5):
        for y in (-1.0, 0.75): M.box(x - 0.35, y, 0, x + 0.35, y + 0.25, 0.65, 'Rubber')


@mesh('K_Car_Wreck', role='low', note='burnt sedan wreck 4.6 x 1.9 x 1.2')
def _(M):
    M.box(-2.3, -0.95, 0.15, 2.3, 0.95, 0.9, 'Rust')
    M.prism([(-1.0, -0.8), (0.8, -0.8), (0.8, 0.8), (-1.0, 0.8)], 0.9, 1.2, 'SteelDark')


@mesh('K_Planter', role='low', note='2.4 x 2.4 x 0.7 m planter with shrubs: jump-on')
def _(M):
    M.box(-1.2, -1.2, 0, 1.2, 1.2, 0.7, 'Concrete'); M.box(-1.0, -1.0, 0.7, 1.0, 1.0, 0.75, 'Dirt')
    for a in range(3):
        M.card(0, 0, 1.6, 1.0, a * math.pi / 3, 'Foliage', 0.7)


@mesh('K_Scaffold_4', pivot='min', role='walkway', note='scaffold bay 4 x 1.6 m, plank deck at 3 m: stack for 6 m')
def _(M):
    for x in (0.05, 3.95):
        for y in (0.05, 1.55): M.cyl(x, y, 0, 3.0, 0.04, 'PaintGrey', 6)
    M.box(0, 0, 2.9, 4, 1.6, 3.0, 'Wood'); M.box(0, 1.55, 3.0, 4, 1.6, 3.25, 'Wood')
    M.railing([(0, 1.58), (4, 1.58)], 3.0, 'PaintGrey'); M.railing([(0, 0.02), (4, 0.02)], 3.0, 'PaintGrey')
    M.cyl(0.05, 0.05, 0, 0.2, 0.15, 'SteelDark', 6) if False else None


@mesh('K_SubwayEntrance', role='hide', note='4 x 8 m subway entrance kiosk 3 m tall (cover block)')
def _(M):
    M.box(-2, -4, 0, 2, 4, 1.1, 'ConcreteDark'); M.box(-2, -4, 1.1, 2, -3.8, 2.8, 'SteelDark'); M.box(-2, 3.8, 1.1, 2, 4, 2.8, 'SteelDark')
    M.box(-2.2, -4.2, 2.8, 2.2, 4.2, 3.0, 'PaintGreen'); M.box(-0.5, -4.25, 2.0, 0.5, -4.2, 2.6, 'PaintWhite')


@mesh('K_BusShelter', role='low', note='4 x 1.5 x 2.6 m shelter')
def _(M):
    M.box(-2, 0.6, 0, 2, 0.7, 2.5, 'GlassDark'); M.box(-2.1, -0.7, 2.5, 2.1, 0.8, 2.65, 'SteelDark')
    M.box(-1.5, 0.1, 0.4, 1.5, 0.5, 0.5, 'Wood')


@mesh('K_Fountain', role='low', note='8 m fountain: rim 0.7 m (jump-on), centre plinth 2 m')
def _(M):
    M.cyl(0, 0, 0, 0.7, 4.0, 'Concrete', 20); M.cyl(0, 0, 0.7, 0.72, 3.6, 'Water', 20, caps=True)
    M.cyl(0, 0, 0.7, 2.0, 0.9, 'ConcreteDark', 12); M.cyl(0, 0, 2.0, 3.2, 0.4, 'PaintGrey', 10)


@mesh('K_ConcreteColumn_7', role='column', note='0.8 m column, 7 m')
def _(M):
    M.box(-0.4, -0.4, 0, 0.4, 0.4, 7, 'Concrete')


@mesh('K_Deck_4', pivot='min', role='walkway', note='4 x 4 m concrete slab, 0.4 m thick, top at z=0')
def _(M):
    M.box(0, 0, -0.4, 4, 4, 0, 'Concrete')


@mesh('K_Parapet_4', pivot='min', role='low', note='4 m parapet 0.25 x 1.1 m')
def _(M):
    M.box(0, 0, 0, 4, 0.25, 1.1, 'ConcreteDark')


@mesh('K_Mark_Line_4', pivot='center', role='decal', collision='none', note='road line 4 x 0.15 m')
def _(M):
    M.face([(-2, -0.075, 0.02), (2, -0.075, 0.02), (2, 0.075, 0.02), (-2, 0.075, 0.02)], 'MarkWhite')


@mesh('K_Mark_Yellow_4', pivot='center', role='decal', collision='none')
def _(M):
    for y in (-0.15, 0.1): M.face([(-2, y, 0.02), (2, y, 0.02), (2, y + 0.06, 0.02), (-2, y + 0.06, 0.02)], 'MarkYellow')


@mesh('K_Mark_Crosswalk_8', pivot='center', role='decal', collision='none', note='zebra crossing 8 m (across Y) x 4 m (X)')
def _(M):
    for i in range(8):
        y = -4 + i * 1.0 + 0.2
        M.face([(-2, y, 0.02), (2, y, 0.02), (2, y + 0.55, 0.02), (-2, y + 0.55, 0.02)], 'MarkWhite')


# ---- ground tiles -------------------------------------------------------------
for gname, gmat in [('Asphalt', 'Asphalt'), ('Concrete', 'ConcreteFloor'), ('Pavers', 'Pavers'), ('Grass', 'Grass'), ('Dirt', 'Dirt'), ('ConcreteDark', 'ConcreteDark')]:
    def make(M, gmat=gmat):
        M.box(0, 0, -0.3, 20, 20, 0, gmat, skip=('bottom',))
    mesh(f'K_Ground_{gname}_20', pivot='min', role='ground', note='20 x 20 m ground tile, top at z=0')(make)


@mesh('K_Kerb_4', pivot='min', role='decal', note='4 m kerb 0.3 x 0.15 (walkable)')
def _(M):
    M.box(0, 0, 0, 4, 0.3, 0.15, 'Concrete')


# ---- field ----------------------------------------------------------------------
def rock(M, seed, sx, sy, sz):
    r2 = np.random.default_rng(seed)
    n = 9
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = r2.uniform(0.8, 1.15)
        pts.append((math.cos(a) * sx * rr, math.sin(a) * sy * rr))
    top = [(x * r2.uniform(0.45, 0.7), y * r2.uniform(0.45, 0.7)) for x, y in pts]
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]; c, d = top[(i + 1) % n], top[i]
        M.face([(a[0], a[1], -0.2), (b[0], b[1], -0.2), (c[0], c[1], sz), (d[0], d[1], sz)], 'Rock')
    M.face([(x, y, sz) for x, y in top], 'Rock')


@mesh('K_Rock_A', role='hide', note='boulder ~3.4 x 2.6 x 2.2 m: full cover')
def _(M): rock(M, 1, 1.7, 1.3, 2.2)


@mesh('K_Rock_B', role='low', note='rock ~2.4 x 1.8 x 1.0 m: low cover, double-jump on')
def _(M): rock(M, 2, 1.2, 0.9, 1.0)


@mesh('K_Rock_C', role='hide', note='rock slab ~5 x 2.4 x 2.8 m')
def _(M): rock(M, 3, 2.5, 1.2, 2.8)


@mesh('K_Bush_A', role='conceal', collision='sight_only', note='bush 2.4 m: blocks enemy sight only')
def _(M):
    for a in range(4): M.card(0, 0, 2.6, 1.7, a * math.pi / 4, 'Foliage')
    M.face([(-1.1, -1.1, 1.0), (1.1, -1.1, 1.0), (1.1, 1.1, 1.0), (-1.1, 1.1, 1.0)], 'Foliage')


@mesh('K_Bush_B', role='conceal', collision='sight_only', note='wide hedge bush 4 x 1.6 m')
def _(M):
    for x in (-1.2, 0, 1.2):
        for a in range(3): M.card(x, 0, 1.9, 1.6, a * math.pi / 3, 'Foliage')


@mesh('K_TallGrass', role='conceal', collision='sight_only', note='tall grass patch 4 x 4 m, 1.3 m')
def _(M):
    r2 = np.random.default_rng(9)
    for _i in range(26):
        M.card(float(r2.uniform(-1.7, 1.7)), float(r2.uniform(-1.7, 1.7)), 1.6, float(r2.uniform(1.0, 1.4)), float(r2.uniform(0, math.pi)), 'TallGrass')


@mesh('K_GrassBlock_4', role='low', note='grass berm 4 x 2 m, 1.1 m high: low cover, double-jump on')
def _(M):
    M.prism([(-2, -1), (2, -1), (2, 1), (-2, 1)], 0, 0.3, 'Dirt')
    M.face([(-2, -1, 0.3), (2, -1, 0.3), (1.6, -0.5, 1.1), (-1.6, -0.5, 1.1)], 'Grass')
    M.face([(2, 1, 0.3), (-2, 1, 0.3), (-1.6, 0.5, 1.1), (1.6, 0.5, 1.1)], 'Grass')
    M.face([(-1.6, -0.5, 1.1), (1.6, -0.5, 1.1), (1.6, 0.5, 1.1), (-1.6, 0.5, 1.1)], 'Grass')
    M.face([(2, -1, 0.3), (2, 1, 0.3), (1.6, 0.5, 1.1), (1.6, -0.5, 1.1)], 'Grass')
    M.face([(-2, 1, 0.3), (-2, -1, 0.3), (-1.6, -0.5, 1.1), (-1.6, 0.5, 1.1)], 'Grass')


@mesh('K_GrassBlock_8', role='low', note='grass berm 8 x 3 m, 1.4 m high, ramped ends (walk up)')
def _(M):
    M.face([(-4, -1.5, 0), (4, -1.5, 0), (2.5, -0.6, 1.4), (-2.5, -0.6, 1.4)], 'Grass')
    M.face([(4, 1.5, 0), (-4, 1.5, 0), (-2.5, 0.6, 1.4), (2.5, 0.6, 1.4)], 'Grass')
    M.face([(-2.5, -0.6, 1.4), (2.5, -0.6, 1.4), (2.5, 0.6, 1.4), (-2.5, 0.6, 1.4)], 'Grass')
    M.face([(4, -1.5, 0), (4, 1.5, 0), (2.5, 0.6, 1.4), (2.5, -0.6, 1.4)], 'Grass')
    M.face([(-4, 1.5, 0), (-4, -1.5, 0), (-2.5, -0.6, 1.4), (-2.5, 0.6, 1.4)], 'Grass')


@mesh('K_Knoll', role='walkway', note='grass knoll 24 m dia, flat top 8 m dia at 3 m, ~21 deg slopes')
def _(M):
    n = 16; r0, r1, h = 12.0, 4.0, 3.0
    ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    for i in range(n):
        (a, b), (c, d) = ring[i], ring[(i + 1) % n]
        M.face([(a * r0, b * r0, -0.2), (c * r0, d * r0, -0.2), (c * r1, d * r1, h), (a * r1, b * r1, h)], 'Grass')
    M.face([(a * r1, b * r1, h) for a, b in ring], 'Grass')


@mesh('K_HayBale_Round', role='low', note='round bale 1.6 m dia, lying: 1.6 m (double-jump)')
def _(M):
    M.cyl(0, 0.8, -0.6, 0.6, 0.8, 'Hay', 14, axis='y')


@mesh('K_HayStack', role='low', note='square bales stack 3 x 1.2 x 1.0 m (low cover)')
def _(M):
    for x in (-1, 0, 1):
        M.box(x - 0.48, -0.58, 0, x + 0.48, 0.58, 0.5, 'Hay')
    for x in (-0.5, 0.5): M.box(x - 0.48, -0.58, 0.5, x + 0.48, 0.58, 1.0, 'Hay')


@mesh('K_Log_Fallen', role='low', note='fallen trunk 8 m, 0.9 m high')
def _(M):
    M.cyl(0, 0.45, -4, 4, 0.45, 'Bark', 10, axis='x')
    M.cyl(2.5, 0.8, 0.0, 1.4, 0.15, 'Bark', 6)


@mesh('K_StoneWall_4', pivot='min', role='low', note='field stone wall 4 x 0.7 x 1.0 m')
def _(M):
    M.box(0, 0, 0, 4, 0.7, 0.9, 'Rock'); M.box(0.1, 0.1, 0.9, 3.9, 0.6, 1.05, 'Rock')


@mesh('K_StoneWall_Broken_4', pivot='min', role='low', note='broken stone wall, gap in middle')
def _(M):
    M.box(0, 0, 0, 1.4, 0.7, 1.0, 'Rock'); M.box(2.8, 0, 0, 4, 0.7, 0.8, 'Rock'); M.box(1.4, 0, 0, 2.8, 0.7, 0.3, 'Rock')


@mesh('K_Fence_Wood_4', pivot='min', role='fence', collision='pawn_only', note='rail fence 4 x 1.2 m (blocks movement only)')
def _(M):
    for x in (0.1, 2.0, 3.9): M.box(x - 0.07, -0.07, 0, x + 0.07, 0.07, 1.25, 'Wood')
    for z in (0.5, 1.0): M.box(0, -0.04, z, 4, 0.04, z + 0.12, 'Wood')


@mesh('K_Barn_Ruin', role='hide', note='ruined barn 10 x 7 m: 3 walls, gaps, half roof at 5.2 m; loft deck at 2.8 m (2.2 m headroom)')
def _(M):
    M.box(-5, -3.5, 0, 5, -3.2, 5.2, 'Wood'); M.box(-5, 3.2, 0, -1, 3.5, 4, 'Wood'); M.box(2, 3.2, 0, 5, 3.5, 2.2, 'Wood')
    M.box(4.7, -3.2, 0, 5, 3.2, 5.2, 'Wood'); M.box(-5, -3.2, 0, -4.7, -0.5, 3.2, 'Wood')
    M.prism([(-5, -3.6), (5, -3.6), (5, 0.3), (-5, 0.3)], 5.2, 5.4, 'RoofMetal')
    M.box(0.5, -3.2, 2.6, 4.7, 1.0, 2.8, 'Wood')
    M.stairs(-3.5, -1.5, -0.4, 2.8, 4.0, 'Wood', steps=14, stringer='Wood', cleated=True)


@mesh('K_Tree_A', role='hide', note='tree: trunk 0.6 m blocks; canopy blocks sight', collision='complex')
def _(M):
    M.cyl(0, 0, 0, 5.5, 0.35, 'Bark', 8, r1=0.22)
    for z, r in ((4.0, 2.8), (5.5, 2.4), (7.0, 1.6)):
        for a in range(4): M.card(0, 0, r * 2, r * 1.4, a * math.pi / 4, 'Foliage', z - r * 0.5)


@mesh('K_TreeLine_20', role='backdrop', collision='none', note='20 m tree-line card cluster (boundary dressing)')
def _(M):
    r2 = np.random.default_rng(5)
    for i in range(7):
        x = -10 + i * 3.2 + float(r2.uniform(-0.8, 0.8)); h = float(r2.uniform(7, 11))
        M.cyl(x, 0, 0, h * 0.5, 0.3, 'Bark', 6)
        for a in range(3): M.card(x, 0, 5.5, h * 0.75, a * math.pi / 3 + i, 'Foliage', h * 0.3)


@mesh('K_Windpump', role='decor', note='farm wind pump tower 10 m (landmark)')
def _(M):
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        M.face([(x * 1.2, y * 1.2, 0), (x * 1.2 + 0.1, y * 1.2, 0), (x * 0.3 + 0.1, y * 0.3, 9), (x * 0.3, y * 0.3, 9)], 'SteelDark')
        M.face([(x * 0.3, y * 0.3, 9), (x * 0.3 + 0.1, y * 0.3, 9), (x * 1.2 + 0.1, y * 1.2, 0), (x * 1.2, y * 1.2, 0)], 'SteelDark')
    M.box(-0.4, -0.4, 9, 0.4, 0.4, 9.5, 'SteelDark')
    for a in range(10): M.card(0.5, 0, 0.5, 2.0, 0, 'PaintWhite', 9.2) if a == 0 else None
    M.cyl(0.5, 9.6, -0.1, 0.1, 1.8, 'PaintGrey', 12, axis='y', caps=True)


# ---- military -------------------------------------------------------------------
@mesh('K_Sandbag_2', role='low', note='sandbag wall 2 x 0.7 x 1.0 m (shoot-over cover)')
def _(M):
    for z, h in ((0, 0.34), (0.32, 0.34), (0.64, 0.36)):
        M.box(-1, -0.35 + z * 0.08, z, 1, 0.35 - z * 0.08, z + h, 'Sandbag')


@mesh('K_Sandbag_Ring', role='low', note='sandbag nest ring 4 m dia, 1 m high, opening to -X')
def _(M):
    for i in range(10):
        a0 = math.radians(30 + i * 30); a1 = a0 + math.radians(30)
        if i > 9: continue
        p = [(math.cos(a0) * 1.65, math.sin(a0) * 1.65), (math.cos(a1) * 1.65, math.sin(a1) * 1.65), (math.cos(a1) * 2.25, math.sin(a1) * 2.25), (math.cos(a0) * 2.25, math.sin(a0) * 2.25)]
        M.prism(p, 0, 1.0, 'Sandbag')


@mesh('K_Hesco_4', role='hide', note='HESCO barrier 4 x 1.1 x 1.4 m (shoot-over when standing on 0.6 m step)')
def _(M):
    for x in (-1.5, -0.5, 0.5, 1.5): M.box(x - 0.5, -0.55, 0, x + 0.48, 0.55, 1.4, 'Hesco')


@mesh('K_Hesco_Tall_4', role='hide', note='stacked HESCO 4 x 1.1 x 2.6 m: full cover')
def _(M):
    for x in (-1.5, -0.5, 0.5, 1.5):
        M.box(x - 0.5, -0.55, 0, x + 0.48, 0.55, 1.3, 'Hesco'); M.box(x - 0.48, -0.5, 1.3, x + 0.46, 0.5, 2.6, 'Hesco')


@mesh('K_Watchtower', role='hide', note='watchtower: 4 x 4 m cabin deck at 6 m, stair to -X, sandbag rim')
def _(M):
    for x in (-1.8, 1.8):
        for y in (-1.8, 1.8): M.box(x - 0.15, y - 0.15, 0, x + 0.15, y + 0.15, 6, 'Wood')
    M.box(-2.1, -2.1, 5.8, 2.1, 2.1, 6.0, 'Wood')
    for (x0, y0, x1, y1) in ((-2.1, -2.1, 2.1, -1.8), (-2.1, 1.8, 2.1, 2.1), (1.8, -1.8, 2.1, 1.8), (-2.1, 0.6, -1.8, 1.8)):
        M.box(x0, y0, 6.0, x1, y1, 7.0, 'Sandbag')
    for x in (-2.0, 2.0):
        for y in (-2.0, 2.0): M.box(x - 0.08, y - 0.08, 7.0, x + 0.08, y + 0.08, 8.4, 'Wood')
    M.box(-2.4, -2.4, 8.4, 2.4, 2.4, 8.6, 'RoofMetal')
    M.stairs(-11.2, -2.1, -0.6, 6.0, 9.2, 'Wood', steps=30, z0=0.0, stringer='Wood', cleated=True)
    M.box(-2.1, -2.1, 5.8, -1.9, -0.55, 6.0, 'Wood')


@mesh('K_Tent', role='hide', note='army tent 6 x 10 x 3.8 m (closed)')
def _(M):
    M.box(-3, -5, 0, 3, 5, 1.8, 'Canvas')
    M.face([(-3, -5, 1.8), (3, -5, 1.8), (0, -5, 3.8)], 'Canvas'); M.face([(3, 5, 1.8), (-3, 5, 1.8), (0, 5, 3.8)], 'Canvas')
    M.face([(-3, -5, 1.8), (0, -5, 3.8), (0, 5, 3.8), (-3, 5, 1.8)][::-1], 'Canvas'); M.face([(3, -5, 1.8), (3, 5, 1.8), (0, 5, 3.8), (0, -5, 3.8)][::-1], 'Canvas')


@mesh('K_Barracks', role='hide', note='barracks 24 x 8 x 4 m; flat roof walkable at 4 m with parapet; stairs placed in layout')
def _(M):
    M.box(-12, -4, 0, 12, 4, 4, 'Concrete'); M.box(-12.1, -4.1, 3.9, 12.1, 4.1, 4.05, 'ConcreteDark')
    for x in range(-10, 11, 4):
        M.box(x - 0.8, -4.05, 1.4, x + 0.8, 4.05, 2.4, 'GlassDark')
    M.box(-0.8, -4.06, 0, 0.8, -4.0, 2.3, 'PaintOlive'); M.box(-0.8, 4.0, 0, 0.8, 4.06, 2.3, 'PaintOlive')
    M.box(-12.1, -4.1, 4.05, 12.1, -3.85, 4.9, 'ConcreteDark'); M.box(-12.1, 3.85, 4.05, 12.1, 4.1, 4.9, 'ConcreteDark')
    M.box(-12.1, -3.85, 4.05, -11.85, 3.85, 4.9, 'ConcreteDark'); M.box(11.85, -3.85, 4.05, 12.1, 1.5, 4.9, 'ConcreteDark')


@mesh('K_Bunker', role='hide', note='command bunker 12 x 9 m, roof 1.6 m (ramp on -X side), sandbag rim, firing slit +X')
def _(M):
    M.box(-6, -4.5, 0, 6, 4.5, 1.6, 'ConcreteDark'); M.box(5.95, -3, 0.7, 6.02, 3, 1.0, 'SteelDark')
    M.ramp(-10, -2, -6, 2, 0, 1.6, 'ConcreteDark', 1.6)
    for (x0, y0, x1, y1) in ((-6, -4.5, 6, -3.9), (-6, 3.9, 6, 4.5), (5.4, -3.9, 6, 3.9)):
        M.box(x0, y0, 1.6, x1, y1, 2.4, 'Sandbag')
    M.box(-2, -1.5, 1.6, 2, 1.5, 2.6, 'ConcreteDark')
    M.cyl(1.5, 0, 2.6, 8, 0.08, 'SteelDark', 6)


@mesh('K_Hangar', role='hide', note='hangar 30 x 24 x 11 m arched; open front (+X) and back gap; walls 0.4 m')
def _(M):
    seg = 12
    for i in range(seg):
        a0 = math.pi * i / seg; a1 = math.pi * (i + 1) / seg
        y0, z0 = -12 * math.cos(a0), 11 * math.sin(a0); y1, z1 = -12 * math.cos(a1), 11 * math.sin(a1)
        M.face([(-15, y0, z0), (15, y0, z0), (15, y1, z1), (-15, y1, z1)], 'RoofMetal')
        M.face([(-15, y1, z1), (15, y1, z1), (15, y0, z0), (-15, y0, z0)], 'RoofMetal')
    pts = [(-12 * math.cos(math.pi * i / seg), 11 * math.sin(math.pi * i / seg)) for i in range(seg + 1)]
    back = [(-15, y, z) for y, z in pts]
    for i in range(seg):
        (ya, za), (yb, zb) = pts[i], pts[i + 1]
        if abs((ya + yb) / 2) < 2.5 and za < 4.5: continue
        M.face([(-15, ya, za), (-15, yb, zb), (-15, yb, 0), (-15, ya, 0)], 'Siding')
        M.face([(-15.3, ya, 0), (-15.3, yb, 0), (-15.3, yb, zb), (-15.3, ya, za)], 'Siding')
    for x in range(-14, 15, 6): M.box(x - 0.2, -12.2, 0, x + 0.2, -11.8, 1.0, 'ConcreteDark'); M.box(x - 0.2, 11.8, 0, x + 0.2, 12.2, 1.0, 'ConcreteDark')


@mesh('K_MilTruck', role='hide', note='military truck 7.4 x 2.5 x 3.1 m')
def _(M):
    M.box(-3.7, -1.25, 0.6, 3.7, 1.25, 1.1, 'PaintOlive'); M.box(1.8, -1.2, 1.1, 3.7, 1.2, 2.6, 'PaintOlive')
    M.box(2.6, -1.22, 1.8, 3.72, 1.22, 2.5, 'GlassDark'); M.box(-3.7, -1.25, 1.1, 1.6, 1.25, 3.1, 'Canvas')
    for x in (-2.6, -1.2, 2.8):
        for y in (-1.35, 1.0): M.box(x - 0.5, y, 0, x + 0.5, y + 0.35, 1.0, 'Rubber')


@mesh('K_TankTrap', role='low', note='steel hedgehog 1.6 m (blocks vehicles; see-through cover)')
def _(M):
    for ax in range(3):
        mm = __import__('mathutils').Matrix.Rotation(math.radians(45), 4, 'XYZ'[ax])
        M.box(-0.9, -0.08, 0.7, 0.9, 0.08, 0.86, 'Rust', mat=__import__('mathutils').Matrix.Translation((0, 0, 0)) @ mm)
    M.box(-0.1, -0.1, 0, 0.1, 0.1, 1.5, 'Rust')


@mesh('K_Helipad', pivot='min', role='decal', note='20 x 20 m helipad slab 0.1 m, x/y 0..20')
def _(M):
    M.box(0, 0, 0, 20, 20, 0.1, 'Helipad', skip=('bottom',))


@mesh('K_PerimeterWall_4', pivot='min', role='wall', note='base wall 4 x 0.5 x 3.5 m with wire')
def _(M):
    M.box(0, 0, 0, 4, 0.5, 3.5, 'Concrete'); M.box(0, -0.05, 3.5, 4, 0.55, 3.6, 'ConcreteDark')
    for x in (0.1, 2.0, 3.9): M.box(x - 0.03, 0.22, 3.6, x + 0.03, 0.28, 4.3, 'SteelDark')
    M.cyl(0.25, 4.15, 0, 4, 0.12, 'SteelDark', 6, caps=False, axis='x')


@mesh('K_GateHouse', role='hide', note='guard post 4 x 4 x 3 m with boom gate to +Y')
def _(M):
    M.box(-2, -2, 0, 2, 2, 3, 'PaintWhite'); M.box(-2.1, -2.1, 3, 2.1, 2.1, 3.25, 'ConcreteDark')
    M.box(-2.05, -1.2, 1.2, 2.05, 1.2, 2.2, 'GlassDark')
    M.box(-0.2, 2.2, 0, 0.2, 2.6, 1.2, 'PaintRed'); M.box(-0.06, 2.6, 1.0, 0.06, 10, 1.12, 'Hazard')


@mesh('K_AmmoCrate', role='low', note='ammo crates 1.2 x 0.6 x 0.5 (x2 stack)')
def _(M):
    M.box(-0.6, -0.3, 0, 0.6, 0.3, 0.5, 'PaintOlive'); M.box(-0.55, -0.28, 0.5, 0.65, 0.32, 1.0, 'PaintOlive')


@mesh('K_RadioMast', role='decor', note='lattice radio mast 18 m')
def _(M):
    for x, y in ((-0.6, -0.6), (0.6, -0.6), (0.6, 0.6), (-0.6, 0.6)):
        M.box(x - 0.05, y - 0.05, 0, x + 0.05, y + 0.05, 18, 'PaintRed')
    for z in range(1, 18, 2): M.box(-0.65, -0.65, z, 0.65, 0.65, z + 0.08, 'PaintWhite')


@mesh('K_CamoNet', role='decor', collision='sight_only', note='camo net canopy 8 x 6 m at 3 m (hides from snipers above)')
def _(M):
    for x, y in ((-3.8, -2.8), (3.8, -2.8), (3.8, 2.8), (-3.8, 2.8)): M.cyl(x, y, 0, 3.0, 0.06, 'Wood', 6)
    M.face([(-4, -3, 3.0), (4, -3, 3.0), (4, 3, 3.0), (-4, 3, 3.0)], 'Camo'); M.face([(-4, 3, 2.98), (4, 3, 2.98), (4, -3, 2.98), (-4, -3, 2.98)], 'Camo')


@mesh('K_BlockingWall_20', pivot='min', role='invisible', collision='blocking', minimap=False, note='invisible 20 x 0.5 x 12 m player boundary')
def _(M):
    M.box(0, 0, -1, 20, 0.5, 12, 'ConcreteDark')


# ----------------------------------------------------------------------------- build + export
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_materials()
    manifest = {}
    objs = []
    for name, fn in MESHES:
        M = Mesh(name, META[name]['pivot'])
        fn(M)
        me = bpy.data.meshes.new(name)
        bmesh.ops.remove_doubles(M.bm, verts=M.bm.verts, dist=0.0005)
        M.bm.to_mesh(me); M.bm.free()
        for mm in M.mats: me.materials.append(MATS[mm][1])
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
        xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
        manifest[name] = dict(META[name], min=[round(min(xs) * 100, 1), round(min(ys) * 100, 1), round(min(zs) * 100, 1)],
                              max=[round(max(xs) * 100, 1), round(max(ys) * 100, 1), round(max(zs) * 100, 1)],
                              materials=list(M.mats), tris=sum(len(p.vertices) - 2 for p in me.polygons))
    path = os.path.join(OUT, 'GP_LevelKit.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=False, export_yup=True,
                              export_image_format='AUTO', export_materials='EXPORT', use_selection=False)
    with open(os.path.join(OUT, 'kit_manifest.json'), 'w') as f:
        json.dump(dict(units='cm, Blender local axes (X fwd, Y left, Z up) before UE import', meshes=manifest,
                       materials={k: v[0] for k, v in MATS.items()}), f, indent=1)
    # contact-sheet render for visual review
    if '--render' in sys.argv:
        render_sheet(objs)
    print('KIT', len(manifest), 'meshes', len(MATS), 'materials ->', path)


def render_sheet(objs):
    """Review sheet: every mesh scaled to fit a 10 m cell (display only), 3/4 view, labelled."""
    sc = bpy.context.scene
    show = [o for o in objs if META[o.name]['role'] not in ('ground', 'water', 'invisible')
            and not (o.name.startswith('K_Container') and not o.name.endswith('Red'))]
    for o in objs: o.hide_render = o not in show
    cols = 12; cell = 10.0
    rows = (len(show) + cols - 1) // cols
    for i, ob in enumerate(show):
        d = ob.dimensions; s = 8.0 / max(d.x, d.y, d.z, 0.5)
        vs = ob.data.vertices
        cx = (min(v.co.x for v in vs) + max(v.co.x for v in vs)) / 2; cy = (min(v.co.y for v in vs) + max(v.co.y for v in vs)) / 2
        ob.scale = (s, s, s)
        ob.location = ((i % cols) * cell - cx * s, -(i // cols) * cell - cy * s, -min(v.co.z for v in vs) * s)
        t = bpy.data.curves.new('t' + ob.name, 'FONT'); t.body = ob.name[2:]; t.size = 0.9
        to = bpy.data.objects.new('lbl' + ob.name, t); sc.collection.objects.link(to)
        to.location = ((i % cols) * cell - 4.5, -(i // cols) * cell - 4.8, 0)
    eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; W = cols * cell; H = rows * cell
    cam.data.ortho_scale = W * 1.02
    cam.rotation_euler = (math.radians(35), 0, 0)
    cy = -(rows - 1) * cell / 2
    cam.location = ((cols - 1) * cell / 2, cy - 60 * math.sin(math.radians(35)), 60 * math.cos(math.radians(35)) + 3)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(30)); sun.data.energy = 3.5
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    sc.render.resolution_x = 2400; sc.render.resolution_y = int(2400 * H * math.cos(math.radians(35)) / W) + 200
    sc.render.filepath = os.path.join(OUT, 'kit_sheet.png'); bpy.ops.render.render(write_still=True)


main()
