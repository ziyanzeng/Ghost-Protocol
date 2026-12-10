"""Turn the raw UE top-down captures into tactical-map images (runs in Blender's Python for numpy).

Run: /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python Tools/Maps/minimap_post.py
In:  Saved/Maps/Overviews/<map>_Overview_base.* (SCS_BaseColor) and <map>_Overview_depth.* (SCS_SceneDepth),
     both captured by build_levels.py from 200 m straight down, ortho width = span, north (+X) up, east (+Y) right.
Out: SourceArt/Maps/Overviews/T_<map>_Overview.png (1024^2): base colour lit by height (high ground brighter),
     ledge lines, everything outside the playable outline dimmed, outline stroked in the HUD blue.
Same framing and conventions as Codex's /Game/Alpha/UI/T_NewMapOverview (MapWorldCenter 0,0 + MapWorldSpan).
"""
import glob
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
RAW = os.path.join(ROOT, 'Saved', 'Maps', 'Overviews')
OV = os.path.join(ROOT, 'SourceArt', 'Maps', 'Overviews'); os.makedirs(OV, exist_ok=True)
CAPTURE_Z = 200.0  # m
HUD_BLUE = np.array([0.30, 0.62, 1.0])


def world_grid(n, span):
    t = (np.arange(n) + 0.5) / n * span - span / 2
    x = -t[:, None] * np.ones((1, n))          # row 0 = north edge (+X)
    y = np.ones((n, 1)) * t[None, :]           # col 0 = west edge (-Y)
    return x, y


def inside_mask(poly, x, y):
    c = np.zeros(x.shape, bool)
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if ay == by: continue
        cond = ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
        c ^= cond
    return c


def edge_distance(poly, x, y):
    d = np.full(x.shape, 1e9)
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * dx, y - ay - t * dy))
    return d


def stylise(rgb, poly, span, height=None):
    """rgb: (n, n, 3) float in 0..1, row 0 = north. height: (n, n) metres above ground or None."""
    n = rgb.shape[0]; x, y = world_grid(n, span)
    out = np.clip(rgb, 0, 1) ** (1 / 1.8)          # SCS_BaseColor capture is linear: lift it for a readable HUD map
    if height is not None:
        h = np.clip(height, -2, 40)
        lift = np.clip(h / 8.0, 0, 1)
        out = out * (0.85 + 0.5 * lift[..., None])
        gy, gx = np.gradient(h)
        ledge = np.clip((np.hypot(gx, gy) - 0.6) / 1.5, 0, 1)            # >0.6 m step per pixel = ledge / wall top
        out = out * (1 - 0.35 * ledge[..., None]) + 0.35 * ledge[..., None] * np.array([0.85, 0.88, 0.9])
    inside = inside_mask(poly, x, y)
    grey = out.mean(-1, keepdims=True)
    out = np.where(inside[..., None], out, 0.2 * (0.4 * out + 0.6 * grey) + 0.015)
    px = span / n
    stroke = np.clip(1.6 - edge_distance(poly, x, y) / px, 0, 1)[..., None]
    out = out * (1 - stroke) + HUD_BLUE * stroke
    return np.clip(out, 0, 1)


def load(path):
    import bpy
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size; a = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(img)
    return a


def save(path, rgb):
    import bpy
    n = rgb.shape[0]
    px = np.concatenate([rgb, np.ones((n, n, 1))], -1)[::-1].astype(np.float32).ravel()
    img = bpy.data.images.new(os.path.basename(path), n, n, alpha=False)
    img.colorspace_settings.name = 'sRGB'; img.pixels.foreach_set(px)
    img.filepath_raw = path; img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img)


def main():
    import layouts
    data = layouts.build()
    for name, d in data.items():
        base = sorted(glob.glob(os.path.join(RAW, f'{name}_Overview_base.*')))
        if not base: print('SKIP (no capture)', name); continue
        rgb = load(base[0])[..., :3]
        depth = sorted(glob.glob(os.path.join(RAW, f'{name}_Overview_depth.*')))
        height = None
        if depth:
            dz = load(depth[0])[..., 0]
            height = CAPTURE_Z - dz / 100.0 if dz.max() > 1000 else None   # SceneDepth is in cm
        save(os.path.join(OV, f'T_{name}_Overview.png'), stylise(rgb, d['outline'], d['span'], height))
        print('MINIMAP', name, 'height' if height is not None else 'no-height', base[0])


if __name__ == '__main__':
    main()
