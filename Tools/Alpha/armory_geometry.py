"""Original Ghost Protocol weapon silhouettes in the exported animation rigs."""

from collections import defaultdict
import json
from math import cos, sin, tau, sqrt
import struct

from prepare_shop_weapon_meshes import SkeletalGlb, read_accessor


FINISHES = {
    # Linear paint color, metallic, roughness, indicator intensity
    'Graphite': ((.038, .054, .073), .64, .36, 0),
    'Ceramic': ((.37, .44, .46), .16, .37, 0),
    'Titanium': ((.16, .22, .26), .82, .28, 0),
    'Rubber': ((.015, .022, .031), .03, .68, 0),
    'Teal': ((.016, .29, .32), .44, .31, 0),
    'Amber': ((.58, .20, .034), .28, .41, 0),
    'Oxide': ((.44, .057, .03), .27, .46, 0),
    'Stencil': ((.62, .74, .76), .08, .43, 0),
    'Indicator': ((.033, .64, .68), .1, .3, .55),
}


def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w - z*v, z*u - x*w, x*v - y*u


class Model:
    """Closed, beveled shells built in forward, up, side coordinates."""

    def __init__(self, body, forward_is_x=False):
        self.body = body
        self.forward_is_x = forward_is_x
        self.sections = defaultdict(list)

    def triangle(self, a, b, c, finish, bone):
        # The authored faces are outward in the model's working axes.
        if not self.forward_is_x:
            a, b, c = a[::-1], c[::-1], b[::-1]
        normal = cross(subtract(b, a), subtract(c, a))
        length = sqrt(sum(v*v for v in normal))
        assert length > 1e-8, (a, b, c)
        normal = tuple(v / length for v in normal)
        axis = max(range(3), key=lambda i: abs(normal[i]))
        for point in (a, b, c):
            uv = tuple(v / 16 for i, v in enumerate(point) if i != axis)
            self.sections[finish].append((tuple(v * .01 for v in point), normal, uv, bone or self.body))

    def bridge(self, rings, finish, bone):
        for lower, upper in zip(rings, rings[1:]):
            for i, a in enumerate(lower):
                j = (i + 1) % len(lower)
                self.triangle(a, lower[j], upper[j], finish, bone)
                self.triangle(a, upper[j], upper[i], finish, bone)
        for i in range(1, len(rings[0]) - 1):
            self.triangle(rings[0][0], rings[0][i+1], rings[0][i], finish, bone)
            self.triangle(rings[-1][0], rings[-1][i], rings[-1][i+1], finish, bone)

    def shell(self, outline, half_width, finish, *, bevel=.22, side=0, bone=None):
        """Extrude a convex counterclockwise profile, with inset bevel faces."""
        bevel = min(bevel, half_width * .7)
        center = tuple(sum(column) / len(outline) for column in zip(*outline))
        radius = max(sqrt(sum(v*v for v in subtract(p, center))) for p in outline)
        scale = 1 - bevel / radius
        inset = [(center[0] + scale*(x-center[0]), center[1] + scale*(y-center[1])) for x, y in outline]
        self.bridge([
            [(x, y, side+w) for x, y in ring]
            for ring, w in ((inset, -half_width), (outline, -half_width+bevel),
                            (outline, half_width-bevel), (inset, half_width))
        ], finish, bone)

    def block(self, start, end, bottom, top, width, finish, *, cut=.35, **kwargs):
        cut = min(cut, .33 * (end-start), .33 * (top-bottom))
        self.shell([(start+cut, bottom), (end-cut, bottom), (end, bottom+cut),
                    (end, top-cut), (end-cut, top), (start+cut, top),
                    (start, top-cut), (start, bottom+cut)], width, finish, **kwargs)

    def collar(self, sections, height, width, finish, *, sides=8, bone=None, shift=0):
        """Build faceted housings around the forward axis."""
        self.bridge([[(x, height + cos((i+.5)*tau/sides)*ry,
                       shift + sin((i+.5)*tau/sides)*width*scale)
                      for i in range(sides)] for x, ry, scale in sections], finish, bone)

    def panels(self, outline, distance, finish, *, thickness=.15, bone=None):
        for side in (-distance, distance):
            self.shell(outline, thickness, finish, bevel=thickness*.46, side=side, bone=bone)

    def stripes(self, start, height, distance, count, step, size, finish, bone=None):
        for i in range(count):
            f = start + i * step
            self.panels([(f, height), (f+size*.48, height),
                         (f+size, height+size), (f+size*.52, height+size)],
                        distance, finish, thickness=.065, bone=bone)

    def rivets(self, points, distance, size, bone=None):
        for x, y in points:
            self.panels([(x+cos(i*tau/6)*size, y+sin(i*tau/6)*size) for i in range(6)],
                        distance, 'Titanium', thickness=.11, bone=bone)

    def insignia(self, start, height, distance, size, bone=None):
        # The same split chevron is embossed into all four housings.
        for offset in (0, size*.68):
            x, y = start+offset, height
            self.panels([(x, y), (x+size*.3, y), (x+size*.8, y+size),
                         (x+size*.5, y+size)], distance, 'Stencil', thickness=.06, bone=bone)


def pistol():
    m = Model('Grip')
    block, shell = m.block, m.shell
    shell([(-4.5, -5.8), (1.5, -5.8), (2.7, .8), (3.2, 4.4), (1.2, 7.2),
           (-1.6, 7.9), (-2.9, 4.9)], 2.03, 'Rubber', bevel=.31)
    m.panels([(-4.2, -4.8), (.95, -4.8), (2.2, 3.7), (.85, 5.7), (-1.5, 4.75)],
             2.05, 'Graphite')
    for h in (-3.7, -2.5, -1.3, -.1, 1.1):
        block(-2.9+h*.16, 1.35+h*.16, h, h+.30, 2.19, 'Rubber', bevel=.06)
    shell([(-3.65, 5.2), (15.9, 5.55), (17.7, 7.05),
           (16.6, 8.9), (-2.7, 9.05), (-4.1, 7.8)], 2.3, 'Graphite', bevel=.35)
    block(2.0, 8.45, 2.45, 3.48, 1.15, 'Graphite')
    block(7.45, 8.65, 3.0, 5.65, 1.18, 'Graphite')
    shell([(4.2, 3.6), (5.3, 3.75), (4.95, 5.8), (3.9, 5.9)], .33, 'Titanium', bone='Trigger')
    block(-4.5, 1.45, -6.35, -5.08, 2.18, 'Teal', bone='Magazine')
    block(-3.85, 1.03, -5.8, .3, 1.62, 'Titanium', bone='Magazine')
    shell([(-5.15, 8.1), (16.0, 8.1), (17.8, 9.05), (17.4, 10.24),
           (15.0, 11.75), (-2.8, 11.75), (-5.15, 10.65)], 2.45, 'Ceramic', bevel=.54, bone='Slide')
    m.panels([(-4.1, 8.7), (14.1, 8.7), (12.6, 10.25), (-3.9, 10.25)],
             2.43, 'Graphite', thickness=.12, bone='Slide')
    m.stripes(-3.0, 8.95, 2.58, 4, 1.2, .84, 'Titanium', 'Slide')
    m.stripes(11.5, 9.1, 2.56, 3, 1.14, 1.1, 'Teal', 'Slide')
    m.insignia(2.24, 9.12, 2.56, .84, 'Slide')
    m.panels([(6.65, 9.07), (11.1, 9.07), (10.3, 9.96), (6.95, 9.96)],
             2.59, 'Titanium', thickness=.14, bone='Door')
    m.rivets([(1.9, 7.15), (15.3, 7.15)], 2.25, .34)
    # The graphic front cap aligns with the presentation muzzle.
    m.collar([(15.5, 1.18, .9), (16.3, 1.42, 1), (18.7, 1.42, 1), (19.1, 1.2, .83)],
             8.35, 1.47, 'Titanium', bone='Barrel')
    m.collar([(19.06, .76, 1), (19.12, .77, 1)], 8.35, .79, 'Rubber', bone='Barrel')
    for side in (-1.62, 1.62):
        block(-4.4, -.7, 11.54, 12.76, .63, 'Graphite', side=side, bone='Slide')
        block(-4.45, -3.55, 12.1, 12.53, .26, 'Indicator', side=side, bevel=.08, bone='Slide')
    block(12.9, 15.8, 11.45, 12.3, .57, 'Graphite', bone='Slide')
    block(13.2, 14.85, 12.19, 12.51, .23, 'Indicator', bevel=.075, bone='Slide')
    return m


def rifle():
    m = Model('root', forward_is_x=True)
    block, shell = m.block, m.shell
    shell([(-26, -.7), (-22.2, -.8), (-3.7, 4.4), (-1.6, 8.0),
           (-24.5, 8.05), (-26.0, 6.05)], 1.77, 'Graphite', bevel=.43)
    shell([(-26.5, -.95), (-24.25, -.95), (-24.25, 7.9), (-26.5, 7.9)], 2.08, 'Rubber', bevel=.23)
    m.panels([(-23.4, 4.82), (-16.5, 4.82), (-10.3, 6.86), (-23.4, 6.86)], 1.76, 'Ceramic')
    shell([(-4.1, -7.15), (.3, -7.15), (3.65, .4), (3.2, 3.52),
           (-.7, 4.06), (-2.15, 1.48)], 1.55, 'Rubber', bevel=.29)
    block(.75, 9.75, .65, 1.5, 1.01, 'Graphite')
    block(8.68, 10.2, 1.37, 4.22, 1.02, 'Graphite')
    shell([(4.4, 1.8), (5.73, 2.32), (6.05, 4.43), (4.62, 4.43)],
          .29, 'Titanium', bone='trigger')
    shell([(-3, 3.75), (22.3, 3.75), (25.2, 5.6), (25.2, 9.75),
           (20.5, 11.6), (-.7, 11.6), (-3, 9.4)], 2.42, 'Graphite', bevel=.57)
    m.panels([(-2.1, 5.6), (20.25, 5.6), (23.3, 8.95), (18.45, 10.6), (-1.75, 10.6)],
             2.39, 'Ceramic', thickness=.24)
    m.panels([(5.85, 6.85), (18.55, 6.85), (21, 8.8), (7.0, 8.8)], 2.64, 'Graphite')
    m.stripes(7.4, 7.18, 2.82, 4, 1.45, 1.01, 'Teal')
    m.insignia(15.4, 7.11, 2.82, 1.15)
    m.rivets([(-.8, 6.66), (19.05, 9.55)], 2.66, .39)
    block(13.1, 20.7, 8.68, 9.86, .38, 'Titanium', side=-2.77, bone='bolt')
    block(14.9, 16.75, 8.57, 10.1, .9, 'Rubber', side=-3.41, bone='bolt')
    block(9.4, 11.25, 3.5, 4.9, 1.12, 'Titanium', bone='release')
    for bone in ('mag01', 'mag02'):
        shell([(12.4, -12.95), (20.25, -12.95), (20.8, 5.1),
               (11.95, 5.1), (11.45, -4.15)], 1.59, 'Graphite', bevel=.42, bone=bone)
        block(12.4, 20.25, -13.35, -11.15, 1.78, 'Teal', bone=bone)
        m.panels([(13.2, -10.65), (18.5, -10.65), (18.28, -1.8), (12.66, -1.8)],
                 1.6, 'Titanium', bone=bone)
    shell([(22.5, 5.4), (44.2, 5.4), (49.0, 7.08), (49, 10.08),
           (44.1, 12.85), (23.8, 12.85)], 2.58, 'Graphite', bevel=.56)
    m.panels([(24.2, 6.6), (42.8, 6.6), (46.4, 9.72), (43.5, 11.6), (24.8, 11.6)],
             2.6, 'Teal', thickness=.21)
    m.stripes(31.5, 7.71, 2.86, 6, 1.61, 1.19, 'Rubber')
    block(26.4, 29.8, 9.3, 9.88, 2.88, 'Indicator', bevel=.08)
    m.collar([(46.1, 1.75, .94), (48.2, 1.83, 1), (55.8, 1.63, .91)],
             7.25, 1.68, 'Titanium')
    m.collar([(54.6, 2.0, .86), (55.35, 2.72, 1), (60.75, 2.72, 1), (61.7, 2.1, .8)],
             7.25, 2.41, 'Graphite')
    m.collar([(61.68, 1.29, 1), (61.82, 1.28, 1)], 7.25, 1.3, 'Rubber')
    block(-1.3, 6.7, 11.06, 12.55, 1.65, 'Graphite')
    for side in (-1.05, 1.05):
        block(-.7, 4.2, 12.14, 14.14, .42, 'Graphite', side=side)
        block(-.72, .26, 13.03, 13.67, .21, 'Indicator', side=side, bevel=.1)
    block(40.7, 45.2, 12.41, 13.73, .56, 'Titanium')
    return m


def shotgun():
    m = Model('root')
    shell, block = m.shell, m.block
    shell([(-22, -3.6), (-18.7, -3.6), (-3.6, 5.03), (-2.35, 9.45),
           (-10.3, 9.95), (-20.6, 6.75), (-22, 4.3)], 1.82, 'Graphite', bevel=.42)
    block(-22.4, -19.65, -4.18, 5.8, 2.02, 'Rubber', bevel=.34)
    m.panels([(-19.5, 1.2), (-14.4, 1.2), (-7.8, 6.65), (-10.8, 7.77), (-19.5, 4.95)],
             1.80, 'Ceramic', thickness=.18)
    shell([(-5.85, -10.7), (-.6, -11.75), (2.37, -6.0), (3.25, .75),
           (1.35, 5.97), (-1.7, 5.97)], 1.82, 'Rubber', bevel=.34)
    block(1.45, 10.6, 1.1, 2.1, 1.26, 'Graphite')
    block(9.2, 11.0, 1.4, 6.4, 1.29, 'Graphite')
    shell([(-2.7, 5.15), (21.45, 5.15), (25.4, 8.35), (25.4, 13.23),
           (19.6, 16.74), (-.2, 16.74), (-2.7, 14.2)], 3.12, 'Graphite', bevel=.68)
    m.panels([(-1.45, 6.6), (17.25, 6.6), (23.45, 11.3), (19.0, 14.45), (-.85, 14.45)],
             3.1, 'Ceramic', thickness=.26)
    m.panels([(3.6, 8.2), (14.55, 8.2), (20.45, 12.3), (6.15, 12.3)],
             3.39, 'Graphite', thickness=.16)
    m.stripes(7.0, 9.17, 3.59, 3, 2.42, 2.32, 'Amber')
    m.insignia(14.55, 10.85, 3.59, 1.13)
    m.rivets([(1.0, 7.82), (18.91, 13.27)], 3.39, .42)
    m.collar([(21.8, 2.34, 1), (22.6, 2.5, 1), (61.7, 2.23, .92)],
             10.8, 2.86, 'Titanium')
    m.collar([(21.6, 1.53, 1), (60.4, 1.53, 1)], 6.7, 1.81, 'Graphite')
    m.collar([(24.9, 2.73, .84), (27.35, 3.05, 1), (42.55, 3.05, 1), (45.0, 2.56, .85)],
             8.72, 3.58, 'Amber', bone='pump')
    for x in (27.9, 30.35, 32.8, 35.25, 37.7, 40.15, 42.6):
        m.collar([(x-.2, 3.22, 1), (x+.76, 3.22, 1)], 8.72, 3.71, 'Rubber', bone='pump')
    m.collar([(59.3, 3.0, .86), (61.2, 3.69, 1), (66.9, 3.69, 1), (67.92, 3.13, .83)],
             10.8, 3.7, 'Graphite')
    m.collar([(67.9, 2.12, 1), (68.05, 2.09, 1)], 10.8, 2.15, 'Rubber')
    block(0.6, 10.4, 16.35, 18.08, 1.77, 'Graphite', bevel=.27)
    for side in (-1.35, 1.35):
        block(.7, 3.2, 17.6, 19.05, .51, 'Titanium', side=side)
        block(.65, 1.65, 18.04, 18.64, .26, 'Indicator', side=side, bevel=.11)
    block(62.0, 65.9, 14.02, 14.97, .66, 'Amber')
    return m


def machine_gun():
    m = Model('root')
    shell, block = m.shell, m.block
    shell([(-25.8, -2.15), (-22.45, -3.2), (-3.75, 4.73), (-1.8, 9.8),
           (-11.3, 10.6), (-22.42, 8.5), (-25.8, 6.32)], 2.12, 'Graphite', bevel=.46)
    block(-26.12, -23.28, -3.45, 6.8, 2.33, 'Rubber', bevel=.34)
    m.panels([(-22.35, 1.9), (-15.8, 1.9), (-8.83, 7.55), (-13.55, 8.65), (-22.35, 6.57)],
             2.10, 'Oxide', thickness=.20)
    shell([(-6.3, -12.6), (.5, -12.6), (3.0, -5.42), (3.6, 1.86),
           (2.25, 5.7), (-1.78, 4.8)], 1.85, 'Rubber', bevel=.34)
    block(1.55, 10.4, 1.15, 2.15, 1.35, 'Graphite')
    block(9.15, 10.77, 1.75, 5.78, 1.35, 'Graphite')
    shell([(-2.8, 5.5), (27.9, 5.5), (31.0, 8.15), (31.0, 14.1),
           (26.0, 18.4), (.8, 18.4), (-2.8, 14.87)], 3.8, 'Graphite', bevel=.62)
    m.panels([(-.65, 7.15), (23.9, 7.15), (28.1, 12.11), (24.38, 15.8), (-.22, 15.8)],
             3.78, 'Ceramic', thickness=.25)
    m.panels([(3.2, 9.0), (18.2, 9.0), (23.58, 13.58), (5.7, 13.58)],
             4.08, 'Graphite', thickness=.17)
    m.stripes(9.0, 9.6, 4.28, 4, 2.59, 2.31, 'Oxide')
    m.insignia(19.0, 11.04, 4.28, 1.25)
    m.rivets([(1.4, 8.18), (24.2, 14.25)], 4.08, .49)
    shell([(7.1, -8.2), (17.8, -8.2), (20.55, -5.15), (20.55, 4.2),
           (17.25, 6.6), (8.7, 6.6), (5.95, 3.87), (5.95, -5.75)],
          4.78, 'Graphite', bevel=.62, bone='magazine')
    m.panels([(7.5, -5.62), (16.9, -5.62), (18.6, -3.55), (18.6, 3.1),
              (16.95, 4.6), (8.17, 4.6), (7.5, 3.55)],
             4.75, 'Oxide', thickness=.31, bone='magazine')
    m.stripes(8.85, -2.7, 5.05, 4, 1.89, 1.71, 'Graphite', 'magazine')
    block(8.1, 18.0, -7.45, -6.56, 4.87, 'Titanium', bone='magazine')
    shell([(28.2, 6.3), (51.18, 6.3), (55.0, 8.7), (55.0, 14.15),
           (49.9, 16.05), (28.2, 16.05)], 3.39, 'Graphite', bevel=.6)
    m.panels([(30.35, 7.65), (49.6, 7.65), (52.55, 11.48), (48.4, 14.1), (30.35, 14.1)],
             3.36, 'Titanium', thickness=.25)
    m.stripes(32.95, 8.47, 3.66, 7, 2.06, 1.85, 'Rubber')
    block(32.9, 47.7, 15.95, 17.45, 2.24, 'Oxide', bevel=.27)
    m.collar([(54.4, 2.37, 1), (56.2, 2.24, .96), (64.2, 2.03, .82)],
             10.6, 2.43, 'Titanium')
    m.collar([(61.25, 2.94, .91), (63.3, 3.13, 1), (71.15, 3.13, 1), (72.67, 2.6, .82)],
             10.6, 3.51, 'Graphite')
    m.collar([(72.65, 1.59, 1), (72.82, 1.56, 1)], 10.6, 1.65, 'Rubber')
    block(3.15, 14.4, 17.9, 19.4, 2.05, 'Graphite')
    for side in (-1.7, 1.7):
        block(3.6, 8.1, 18.89, 21.05, .54, 'Graphite', side=side)
        block(3.31, 4.62, 19.3, 20.3, .27, 'Indicator', side=side, bevel=.1)
    block(42.35, 47.95, 17.32, 18.36, .68, 'Graphite')
    return m


DESIGNS = {
    'pistol': ('SK_Wisp', pistol),
    'rifle': ('SK_Relay', rifle),
    'shotgun': ('SK_Breach', shotgun),
    'machinegun': ('SK_Bastion', machine_gun),
}


def write_weapon(model, name, rig_file, destination):
    """Transfer the exported reference hierarchy and inverse binds, with new geometry."""
    raw = rig_file.read_bytes()
    magic, version, size, json_length, json_type = struct.unpack_from('<4s4I', raw)
    assert (magic, version, size, json_type) == (b'glTF', 2, len(raw), 0x4e4f534a)
    rig = json.loads(raw[20:20+json_length])
    skin, = rig['skins']
    joints = skin['joints']
    indices = {joint: index for index, joint in enumerate(joints)}
    nodes = [dict(rig['nodes'][joint]) for joint in joints]
    for node in nodes:
        if 'children' in node:
            node['children'] = [indices[child] for child in node['children'] if child in indices]
    bone_index = {node['name']: index for index, node in enumerate(nodes)}
    target = SkeletalGlb()
    doc = target.document
    doc['asset']['generator'] = 'Ghost Protocol armory'
    doc.update(scene=0, scenes=[{'nodes': [0, len(nodes)]}],
               nodes=nodes + [{'name': name, 'mesh': 0, 'skin': 0}])
    inverse = read_accessor(rig, raw[28+json_length:], skin['inverseBindMatrices'])
    doc['skins'] = [dict(joints=list(range(len(nodes))), skeleton=0,
                         inverseBindMatrices=target.accessor(inverse, 'MAT4'))]
    doc['materials'] = [{'name': finish} for finish in model.sections]
    primitives = []
    for material, vertices in enumerate(model.sections.values()):
        points, normals, uvs, bones = zip(*vertices)
        weights = [(bone_index[bone], 0, 0, 0) for bone in bones]
        attrs = {
            'POSITION': target.accessor(points, 'VEC3', target=34962, bounds=True),
            'NORMAL': target.accessor(normals, 'VEC3', target=34962),
            'TEXCOORD_0': target.accessor(uvs, 'VEC2', target=34962),
            'JOINTS_0': target.accessor(weights, 'VEC4', 5121, 34962),
            'WEIGHTS_0': target.accessor([(1, 0, 0, 0)] * len(points), 'VEC4', target=34962),
        }
        index = target.accessor([(i,) for i in range(len(points))], 'SCALAR', 5123, 34963)
        primitives.append(dict(attributes=attrs, indices=index, material=material))
    doc['meshes'] = [dict(name=name, primitives=primitives)]
    target.write(destination)
