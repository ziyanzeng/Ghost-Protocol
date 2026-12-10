"""Level layouts for Ghost Protocol levels 2-6, as plain data (no unreal / bpy imports).

Units are metres and UE axes: +X north, +Y east, +Z up; yaw in degrees (+90 turns +X toward +Y).
`build()` returns {map_name: dict(items=[...], covers=[...], ...)}; build_levels.py converts to cm.

Kit pivots in UE space (see SourceArt/Maps/Kit/kit_manifest.json; UE y = -Blender y):
  pivot 'min' modules (walls, catwalks, stairs, tiles) run along local +X, depth on local -Y.
  K_StairSteel_4: x 0..6.4 rising 0 -> 4.0, y -1.6..0.   K_StairSteel_2p6: x 0..4.2 rising 0 -> 2.6, y -2.0..0. K_StairSteel_4W: y -2.2..0.
  K_StairConcrete_3: x 0..6 rising 0 -> 3.5, y -3..0.     K_Catwalk_4*: x 0..4, y -2.5..0, deck top z 0.
  K_Ground_*_20: x 0..20, y -20..0, top z 0.               K_Gangway: x 0..14 rising 0 -> 5.5, y -2..0.

Design vocabulary (README.md): hide >= 2 m, low 0.75-1.1 m, jump-on <= 0.8 m, double-jump <= 1.6 m,
high ground >= 4 m reached by stairs, every high point has at least two ways down.
"""
import math
import random

LEVELS = [
    # map name, level, title, half-size (m), minimap span (m), theme
    ('L2_Factory', 2, 'Production Factory', 50, 110, 'factory'),
    ('L3_SkyscraperStreet', 3, 'Skyscraper Street', 60, 130, 'city'),
    ('L4_Shipyard', 4, 'Shipyard', 70, 150, 'shipyard'),
    ('L5_Field', 5, 'Field', 92, 190, 'field'),
    ('L6_MilitaryBase', 6, 'Military Base', 74, 160, 'military'),
]

SODIUM = (1.0, 0.62, 0.32)
COOL = (0.62, 0.75, 1.0)
WHITE = (1.0, 0.95, 0.88)


class Level:
    def __init__(self, name, level, title, half, span, theme):
        self.name, self.level, self.title, self.half, self.span, self.theme = name, level, title, half, span, theme
        self.items = []; self.covers = []; self.lights = []; self.notes = []
        self.start = (0, 0, 0); self.no_spawn = []; self._xf = [(0.0, 0.0, 0.0, 0.0)]
        self.blockers = []  # invisible walls: (ax, ay, bx, by, z0, z1)
        self.outline = []   # playable-area polygon (m), counter-clockwise or clockwise

    # ---- transforms
    class _At:
        def __init__(self, lv, x, y, yaw, z):
            self.lv, self.t = lv, (x, y, z, yaw)
        def __enter__(self):
            self.lv._xf.append(self.lv.world(*self.t)); return self.lv
        def __exit__(self, *a):
            self.lv._xf.pop()

    def at(self, x, y, yaw=0.0, z=0.0):
        return Level._At(self, x, y, yaw, z)

    def world(self, x, y, z=0.0, yaw=0.0):
        ox, oy, oz, oyaw = self._xf[-1]
        c, s = math.cos(math.radians(oyaw)), math.sin(math.radians(oyaw))
        return (ox + x * c - y * s, oy + x * s + y * c, oz + z, (oyaw + yaw) % 360)

    # ---- placement
    def p(self, mesh, x, y, z=0.0, yaw=0.0, s=1.0, **flags):
        wx, wy, wz, wyaw = self.world(x, y, z, yaw)
        sc = (s, s, s) if isinstance(s, (int, float)) else tuple(s)
        self.items.append(dict(mesh=mesh, x=round(wx, 3), y=round(wy, 3), z=round(wz, 3), yaw=round(wyaw, 2), s=sc, **flags))

    def run(self, mesh, length, ax, ay, bx, by, z=0.0, every=None, **flags):
        """Repeat a pivot-min module of `length` from a to b (axis or diagonal). Returns count."""
        d = math.hypot(bx - ax, by - ay); n = max(1, round(d / length)); yaw = math.degrees(math.atan2(by - ay, bx - ax))
        for i in range(n):
            m = mesh(i) if callable(mesh) else mesh
            if m: self.p(m, ax + (bx - ax) * i / n, ay + (by - ay) * i / n, z, yaw, (d / n / length, 1, 1), **flags)
        return n

    def tiles(self, mesh, x0, y0, x1, y1, z=0.0, size=20.0):
        x = x0
        while x < x1 - 0.01:
            w = min(size, x1 - x); y = y0
            while y < y1 - 0.01:
                h = min(size, y1 - y)
                self.p(mesh, x, y + h, z, 0, (w / size, h / size, 1), ground=True)
                y += h
            x += w

    def catwalk(self, ax, ay, bx, by, z, legs=True, mesh='K_Catwalk_4_Open'):
        n = self.run(mesh, 4, ax, ay, bx, by, z)
        if legs:
            yaw = math.atan2(by - ay, bx - ax); c, s = math.cos(yaw), math.sin(yaw)
            for i in range(n + 1):
                px, py = ax + (bx - ax) * i / n, ay + (by - ay) * i / n
                for off in (0.15, 2.35):  # local -Y side of the deck
                    self.p('K_CatwalkLeg_4', px + s * off, py - c * off, 0, 0, (1, 1, z / 4))

    def parapet(self, x0, y0, x1, y1, z, gaps=()):
        """Parapet ring around a rectangle; gaps = list of (side, a, b) with side in N,S,E,W and a..b along it."""
        sides = {'S': ((x0, y0), (x0, y1)), 'E': ((x0, y1), (x1, y1)), 'N': ((x1, y1), (x1, y0)), 'W': ((x1, y0), (x0, y0))}
        for side, ((ax, ay), (bx, by)) in sides.items():
            L = math.hypot(bx - ax, by - ay); n = round(L / 4)
            for i in range(n):
                t0, t1 = i / n, (i + 1) / n
                px, py = ax + (bx - ax) * t0, ay + (by - ay) * t0
                qx, qy = ax + (bx - ax) * t1, ay + (by - ay) * t1
                along = (px + qx) / 2 if side in 'EW' else (py + qy) / 2
                if any(g[0] == side and g[1] <= along <= g[2] for g in gaps): continue
                yaw = math.degrees(math.atan2(qy - py, qx - px))
                self.p('K_Parapet_4', px, py, z, yaw, (L / n / 4, 1, 1))

    def stack(self, x, y, yaw=0.0, size='40', levels=1, colors=('Red',), z=0.0):
        for k in range(levels):
            self.p(f'K_Container{size}_{colors[k % len(colors)]}', x, y, z + 2.59 * k, yaw)

    def cover(self, x, y, z=0.0, high=False, why='', jump=False):
        """jump=True: a perch only the player reaches (double jump); AI only starts there, it never paths up."""
        wx, wy, wz, _ = self.world(x, y, z)
        self.covers.append(dict(x=round(wx, 2), y=round(wy, 2), z=round(wz, 2), high=high, why=why, jump=jump))

    def light(self, x, y, z, intensity=40.0, color=SODIUM, radius=1800.0):
        wx, wy, wz, _ = self.world(x, y, z); self.lights.append(dict(x=wx, y=wy, z=wz, intensity=intensity, color=color, radius=radius))

    def mast(self, x, y, yaw=0.0, color=SODIUM, intensity=60.0):
        self.p('K_LightMast', x, y, 0, yaw); self.light(x, y, 11.0, intensity, color, 2600)

    def set_outline(self, pts, dress=None, length=4.0, gaps=(), z1=14.0, outside=None):
        """Irregular playable outline: invisible walls on every edge, optional dressing module along it
        (skipped near `gaps` = [(x, y, r)]), optional `outside(ax, ay, bx, by, nx, ny)` for backdrop dressing."""
        self.outline = [tuple(p) for p in pts]
        n = len(pts)
        cx = sum(p[0] for p in pts) / n; cy = sum(p[1] for p in pts) / n
        for i in range(n):
            (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
            self.blockers.append((ax, ay, bx, by, -2.0, z1))
            mx, my = (ax + bx) / 2, (ay + by) / 2; L = math.hypot(bx - ax, by - ay)
            nx, ny = -(by - ay) / L, (bx - ax) / L
            if nx * (mx - cx) + ny * (my - cy) < 0: nx, ny = -nx, -ny       # outward normal
            if dress:
                k = max(1, round(L / length))
                for j in range(k):
                    px, py = ax + (bx - ax) * (j + 0.5) / k, ay + (by - ay) * (j + 0.5) / k
                    if any(math.hypot(px - gx, py - gy) < gr for gx, gy, gr in gaps): continue
                    self.p(dress, ax + (bx - ax) * j / k, ay + (by - ay) * j / k, 0, math.degrees(math.atan2(by - ay, bx - ax)), (L / k / length, 1, 1))
            if outside: outside(ax, ay, bx, by, nx, ny)

    def boundary(self, half, z1=14.0):
        h = half
        for a, b in (((-h, -h), (-h, h)), ((-h, h), (h, h)), ((h, h), (h, -h)), ((h, -h), (-h, -h))):
            self.blockers.append((a[0], a[1], b[0], b[1], -2.0, z1))

    def data(self):
        return dict(name=self.name, level=self.level, title=self.title, half=self.half, span=self.span, theme=self.theme,
                    items=self.items, covers=self.covers, lights=self.lights, start=self.start, no_spawn=self.no_spawn,
                    blockers=self.blockers, outline=self.outline or [(-self.half, -self.half), (self.half, -self.half), (self.half, self.half), (-self.half, self.half)], notes=self.notes)


# =============================================================================== L2 factory
def factory(L):
    """Compact walled works yard around one production hall. Short sightlines, two 4 m mezzanines.
    Teaches the vertical loop: stairs up, run the mezzanine, drop off onto conveyors/racks."""
    rnd = random.Random(2)
    L.start = (-44.0, 0.0, 0.0)
    L.no_spawn.append((-44, 0, 16))
    L.tiles('K_Ground_Concrete_20', -100, -100, 100, 100)
    L.tiles('K_Ground_Asphalt_20', -50, -8, 0, 8, 0.01)          # truck road from the gate to the docks
    # perimeter wall with a gate gap at the south (player side)
    L.set_outline([(-50, -14), (-46, -44), (-30, -48), (-12, -44), (-4, -50), (30, -50), (50, -42), (50, -6), (44, 10), (50, 18),
                   (50, 48), (30, 50), (10, 46), (-6, 50), (-30, 46), (-40, 38), (-50, 20)],
                  dress='K_ConcreteWall_4', gaps=[(-50, 0, 7.5)])
    for x, y, yaw in ((-80, -10, 90), (-75, 40, 0), (10, 80, 0), (60, 80, 0), (85, 20, 90), (85, -40, 90), (20, -80, 0), (-40, -80, 0)):
        L.p('K_BackdropFactory', x, y, 0, yaw, backdrop=True)
    L.p('K_Smokestack', 46, 44); L.p('K_Smokestack', 70, -60, backdrop=True)

    # ---- production hall: x 0..40, y -24..8, walls 8 m, roof hidden from the tactical map
    doors = {('S', -16), ('S', 0), ('E', 16), ('N', -8), ('W', 24)}
    def wall(side, a):
        if (side, a) in doors: return 'K_IndWall_Door_4x8'
        return 'K_IndWall_Window_4x8' if (a // 4) % 3 == 1 else 'K_IndWall_4x8'
    for y in range(-24, 8, 4): L.p(wall('S', y), 0, y, 0, 90)            # south face, along +Y, depth inside? flipped below
    for x in range(0, 40, 4): L.p(wall('E', x), x, 8, 0, 0)
    for y in range(8, -24, -4): L.p(wall('N', y - 4), 40, y, 0, -90)
    for x in range(40, 0, -4): L.p(wall('W', x - 4), x, -24, 0, 180)
    for x in range(0, 40, 8):
        for y in range(-24, 8, 8):
            if (x, y) in ((8, -16), (24, -8)): continue                   # two skylight gaps
            L.p('K_IndRoof_8x8', x, y + 8, 8.0, 0, roof=True)
    for x in (8, 16, 24, 32):
        for y in (-16, -8, 0):
            if (x, y) != (16, -8): L.p('K_SteelColumn_8', x, y)
    for x in (6, 18, 30):
        for y in (-18, -2): L.light(x, y, 7.0, 34, SODIUM, 1500)

    # mezzanines at 4.1 m: west (along the W wall) and north (along the N wall)
    L.catwalk(10, -21.3, 38, -21.3, 4.1)                     # deck y -23.8..-21.3
    L.p('K_StairSteel_4', 3.6, -21.75, 0.1)                   # SW stair (y -23.35..-21.75), centred on the west deck (y -23.8..-21.3)
    L.catwalk(37.3, -23.8, 37.3, 0.2, 4.1)                    # yaw 90: deck x 37.3..39.8
    L.p('K_StairSteel_4', 39.35, 6.6, 0.1, -90)               # NE stair (x 37.75..39.35), centred on the north deck (x 37.3..39.8)
    L.cover(24, -22.5, 4.1, True, 'west mezzanine: covers both production lines')
    L.cover(38.5, -12, 4.1, True, 'north mezzanine: covers the racks and the N door')

    # production line A (presses = hide, conveyors = jump-on low cover)
    for x in (8, 12, 16, 20, 24, 28): L.p('K_Conveyor_4', x, -16)
    for x in (10, 20, 28): L.p('K_Machine_Press', x, -19.5)
    L.p('K_Machine_Lathe', 16, -12.5); L.p('K_Machine_Lathe', 28, -12.5)
    # production line B
    for x in (8, 12, 16, 20): L.p('K_Conveyor_4', x, -6)
    L.p('K_Machine_Generator', 26, -6, 0, 90); L.p('K_Machine_Generator', 14, -9.5)
    L.p('K_Machine_Press', 4.5, -6)
    # storage: racks (hide) with a gap, forklift, pallets
    L.p('K_Rack_8', 9, 4); L.p('K_Rack_8', 20, 4); L.p('K_Rack_8', 33, -14, 0, 90); L.p('K_Rack_8', 33, -3, 0, 90)
    L.p('K_Forklift', 27, 1.5, 0, 180)
    for x, y in ((31, 4.5), (36, 5), (14.5, 0.5), (4, 2), (4, -12), (36, -20)): L.p('K_PalletStack', x, y, 0, rnd.choice((0, 90)))
    L.cover(16, -12.5, 0, False, 'lathe between the lines'); L.cover(27, 1.5, 0, False, 'forklift by the racks')

    # ---- south yard: loading docks (1.2 m) with ramps and trucks; player enters here
    for y0 in (-10, 6):
        L.p('K_LoadingDock_8', 0, y0, 0, -90)                 # x -4..0
        L.p('K_DockRamp', -10, y0 - 0.5, 0)                   # rises east->north into the dock
    L.p('SM_Vehicle_DeliveryTruck_A', -8.6, -15.6, 0, 0); L.p('SM_Vehicle_DeliveryTruck_A', -8.6, 0.2, 0, 0)
    for y in (-6, -2, 2):
        L.p('K_JerseyBarrier', -30, y, 0, 90)
    L.p('K_JerseyBarrier', -36, -12, 0, 20); L.p('K_JerseyBarrier', -36, 12, 0, -20)
    L.p('K_PalletStack', -22, -4); L.p('K_PalletStack', -22, -2.8); L.p('SM_Prop_Crate_A', -21, 5); L.p('SM_Prop_Crate_A', -20, 6)
    L.cover(-30, 0, 0, False, 'jersey line in front of the gate')

    # ---- south-west tank farm under a pipe rack that runs to the hall
    for x, y in ((-30, -36), (-30, -29), (-23, -36)): L.p('K_Tank_Vertical', x, y)
    L.p('K_Tank_Horizontal', -40, -32, 0, 90)
    for x in (-14, -6): L.p('K_PipeRack_8', x, -30)
    L.p('K_Machine_Generator', -14, -38); L.p('K_Machine_Generator', -10, -42, 0, 90)
    L.run('K_ChainFence_4', 4, -44, -24, -18, -24)
    L.cover(-6, -30, 0, False, 'pipe rack legs')

    # ---- south-east yard: site office (roof perch 4.1 m, open +X edge) and stacked containers
    L.p('K_Office_8x12', -28, 30)
    L.p('K_StairSteel_4', -17.6, 28.0, 0, 180)                # rises west onto the office roof (x -24)
    L.cover(-28, 30, 4.1, True, 'site office roof: overlooks the gate road')
    L.stack(-12, 22, 90, '40', 1, ('Blue',)); L.stack(-12, 34, 90, '20', 2, ('Red', 'Green'))
    L.p('K_PalletStack', -14.5, 28.5); L.p('SM_Prop_Crate_A', -15.5, 27.6)   # crate (0.84) -> pallet (1.3): container is 2.6, double-jump
    L.stack(-36, 12, 0, '20', 1, ('Orange',))
    L.p('K_Forklift', -30, 42, 0, 90)

    # ---- east yard (y 8..50): scrap/coal area with containers and fences
    L.stack(10, 22, 0, '40', 2, ('Grey', 'Teal')); L.stack(10, 26, 0, '40', 1, ('Red',))
    L.p('K_StairSteel_2p6', -0.3, 27.2, 0, 0)                  # onto the single 40ft (top 2.59), then the 2-high is a double jump
    L.stack(28, 22, 90, '20', 1, ('Green',)); L.stack(28, 34, 90, '20', 1, ('Blue',))
    L.stack(36, 40, 0, '40', 1, ('Orange',))
    L.p('K_Machine_Generator', 20, 34, 0, 90); L.p('K_Tank_Horizontal', 22, 44, 0, 0)
    for x in (2, 6): L.p('K_JerseyBarrier', x, 38, 0, 0)
    L.run('K_ChainFence_4', 4, 44, 16, 44, 36)
    L.cover(10, 22, 5.18, True, 'two-high container stack (double-jump from the single)', jump=True)
    L.cover(20, 34, 0, False, 'generator in the east yard')

    # ---- west yard (y -50..-24, x 0..50): scrap containers and coil stores
    L.stack(14, -36, 0, '40', 1, ('Grey',)); L.stack(14, -38.44, 0, '40', 2, ('Red', 'Blue'))
    L.p('K_StairSteel_2p6', 3.8, -34.8, 0, 0)                 # onto the 1-high (y -37.2..-34.8)
    L.stack(32, -32, 90, '20', 2, ('Orange', 'Teal')); L.stack(36, -44, 0, '20', 1, ('Green',))
    L.p('K_Machine_Generator', 24, -44); L.p('K_Tank_Vertical', 44, -30)
    for x, y in ((6, -44), (22, -28), (28, -40), (42, -38)): L.p('K_PalletStack', x, y, 0, rnd.choice((0, 90)))
    for x in (2, 6): L.p('K_JerseyBarrier', x, -28, 0, 0)
    L.cover(14, -38.4, 5.18, True, 'scrap stack in the west yard (stair + double jump)', jump=True)
    L.cover(24, -44, 0, False, 'generator in the west yard')
    # ---- north alley between hall and wall
    for x, y in ((44, -40), (45, -30), (46, -12), (44, 2)): L.p('SM_Prop_Barrel_A', x, y)
    L.p('K_PalletStack', 45, -20); L.p('SM_Prop_Dumpster_A', 45, -4, 0, 90); L.p('K_Machine_Generator', 45, 22, 0, 90)

    for x, y in ((-42, -40), (-38, 32), (-2, 40), (42, -40), (-2, -46)): L.mast(x, y)
    L.notes += ['Mezzanines (4.1 m) are the only high ground; each has a stair and can be dropped from anywhere.',
                'Conveyors (0.75 m) and jersey barriers (0.8 m) are single-jump; lathes (1.1-1.6 m) are double-jump.']


# =============================================================================== L3 skyscraper street
def city(L):
    """Crossroads between four towers. A U-shaped 7 m skywalk links three podium roofs over the
    crossing: long avenue sightlines for snipers, abandoned traffic as the street-level cover."""
    rnd = random.Random(3)
    L.start = (-55.0, 0.0, 0.0)
    L.no_spawn.append((-55, 0, 18))
    for qx0, qy0, qx1, qy1 in ((-80, -80, -8, -10), (-80, 10, -8, 80), (8, -80, 80, -10), (8, 10, 80, 80)):
        L.tiles('K_Ground_Pavers_20', qx0, qy0, qx1, qy1, 0.15)
    L.tiles('K_Ground_Asphalt_20', -80, -10, 80, 10, 0.0)          # N-S avenue
    L.tiles('K_Ground_Asphalt_20', -8, -80, 8, -10, 0.0); L.tiles('K_Ground_Asphalt_20', -8, 10, 8, 80, 0.0)   # E-W street
    for x in range(-60, 60, 4):
        if -10 < x < 8: continue
        L.p('K_Mark_Yellow_4', x + 2, 0); L.p('K_Mark_Line_4', x + 2, -5); L.p('K_Mark_Line_4', x + 2, 5)
    for y in list(range(-60, -12, 4)) + list(range(12, 60, 4)): L.p('K_Mark_Line_4', 0, y + 2, 0, 90)
    for x in (-10, 10): L.p('K_Mark_Crosswalk_8', x, -6, 0, 0, (1, 0.75, 1)); L.p('K_Mark_Crosswalk_8', x, 6, 0, 0, (1, 0.75, 1))
    for y in (-12, 12): L.p('K_Mark_Crosswalk_8', -4, y, 0, 90, (1, 1, 1)); L.p('K_Mark_Crosswalk_8', 4, y, 0, 90)
    L.set_outline([(-60, -12), (-60, 12), (-49, 14), (-49, 48), (-24, 52), (-10, 52), (-8, 60), (8, 60), (12, 53), (26, 50), (50, 50),
                   (50, 26), (52, 13), (60, 11), (60, -12), (53, -14), (54, -46), (24, -50), (12, -52), (8, -60), (-8, -60), (-12, -52),
                   (-30, -50), (-50, -50), (-50, -20)],
                  dress='SM_Street_Hoarding_4m_A', length=4.1, gaps=[(-60, 0, 13), (60, 0, 13), (0, -60, 9), (0, 60, 9)])

    # towers (solid, full cover) and podiums (7 m roofs)
    L.p('K_Tower_A', -36, -36); L.p('K_Tower_B', -34, 34); L.p('K_Tower_B', 36, -34, 0, 90); L.p('K_Tower_A', 36, 36)
    for x, y, yaw in ((-90, -30, 0), (-90, 30, 0), (90, -20, 0), (95, 40, 0), (-20, 95, 0), (30, 92, 0), (-30, -92, 0), (25, -95, 0),
                      (-92, 0, 0), (92, 0, 0), (0, -95, 0), (0, 95, 0)):
        L.p('K_BackdropTower', x, y, 0, yaw, backdrop=True)
    pods = {'SW': (-18, -22), 'NW': (18, -18), 'NE': (16, 18), 'SE': (-16, 20)}
    for k, (x, y) in pods.items(): L.p('K_Podium_12x12', x, y)
    # skywalk: SW roof -> (across the E-W street) -> NW roof -> (across the avenue) -> NE roof
    L.p('K_Skybridge_24', 0, -19, 7.0, 0); L.p('K_Skybridge_24', 17, 0, 7.0, 90)
    for x in (-6, 6): L.p('K_ConcreteColumn_7', x, -19, 0, 0, (1, 1, 5.8 / 7))
    for y in (-6, 6): L.p('K_ConcreteColumn_7', 17, y, 0, 0, (1, 1, 5.8 / 7))
    # parapets with openings for the bridges and stairs
    L.parapet(-24, -28, -12, -16, 7.0, gaps=[('N', -21.5, -16.5), ('E', -24, -19.5)])
    L.parapet(12, -24, 24, -12, 7.0, gaps=[('S', -21.5, -16.5), ('N', -18, -12), ('E', 14.5, 19.5)])
    L.parapet(10, 12, 22, 24, 7.0, gaps=[('W', 14.5, 19.5)])
    L.parapet(-22, 14, -10, 26, 7.0, gaps=[('E', -22, -17.5)])
    # double-flight concrete stairs (2 x 3.5 m) running alongside the podium; the flights start 3 m before the face
    # and end in a 3 x 3 m landing level with the roof, so the top joins the roof along 3 m (through the parapet gap)
    def stair7(x, y, yaw):
        with L.at(x, y, yaw):
            L.p('K_StairConcrete_3', -3, 0); L.p('K_StairConcrete_3', 3, 0, 3.5)
            L.p('K_Deck_4', 9, 0, 7.0, 0, (0.75, 0.75, 1))
            L.p('K_ConcreteColumn_7', 6, -1.5, 0, 0, (1, 1, 0.45)); L.p('K_ConcreteColumn_7', 10.5, -1.5, 0, 0, (1, 1, 6.6 / 7))
    stair7(-12, -16, 180)     # SW: along the east face (y -16..-13), top at x -24
    stair7(24, -24, 90)        # NW: along the north face (x 24..27), top at y -12
    stair7(-10, 26, 180)       # SE: along the north side (y 26..29), top at x -22
    for k, (x, y) in pods.items():
        L.cover(x, y, 7.0, True, f'{k} podium roof')
    L.cover(0, -19, 7.0, True, 'skybridge over the E-W street')

    # scaffold on the NE tower (3 m deck) reached by dumpster -> double jump
    for y in (24, 28, 32): L.p('K_Scaffold_4', 22.4, y, 0, 90)  # along the tower's south face
    L.p('SM_Prop_Dumpster_A', 23.2, 21, 0.15, 90); L.p('SM_Prop_Crate_A', 23.2, 19.2, 0.15)

    # abandoned traffic: buses (hide, 3.25 m roof = double-jump from a car), cars (1.45), wrecks, taxis
    L.p('K_Bus', -30, 3.5, 0, 4); L.p('K_Bus', 28, -4, 0, 176); L.p('K_Bus', 2, 40, 0, 88)
    for x, y, yaw, m in ((-40, -4, 0, 'K_Car_Sedan'), (-22, -6, 12, 'K_Car_Wreck'), (-14, 5, 170, 'K_Car_Sedan'),
                         (14, 6, 180, 'SM_Vehicle_Taxi_A'), (40, 4, 185, 'K_Car_Wreck'), (46, -5, -10, 'K_Car_Sedan'),
                         (-3, -30, 90, 'SM_Vehicle_Taxi_A'), (3, -46, 95, 'K_Car_Wreck'), (-4, 26, -80, 'K_Car_Sedan'),
                         (-27, 3.6, 0, None), (-48, 6, 5, 'SM_Vehicle_DeliveryTruck_A'), (52, 6, 180, 'K_Car_Sedan')):
        if m: L.p(m, x, y, 0, yaw)
    L.p('K_Car_Sedan', -30, 7, 0, -6)                         # car beside the bus: car -> bus roof
    # police checkpoint across the avenue at x 32 (jersey barriers, gaps for flanking)
    for y in (-8, -6, 2, 4, 8): L.p('K_JerseyBarrier', 33, y, 0, 90)
    for y in (-14, -12): L.p('SM_Prop_Barricade_A', 34, y, 0, 90)
    # fountain roundabout in the crossing (rim 0.7 jump-on, plinth 2 m)
    L.p('K_Fountain', 0, 0)
    # sidewalks: subway entrances (hide), bus shelters, planters (jump-on), lamps, kiosks
    L.p('K_SubwayEntrance', -34, -13, 0, 90); L.p('K_SubwayEntrance', 34, 13, 0, 90)
    L.p('K_BusShelter', -44, -12.5, 0, 0); L.p('K_BusShelter', 46, 12.5, 0, 180)
    for x, y in ((-28, -12), (-50, 12), (-30, 14), (26, 12), (46, -12), (30, -14), (-12, -32), (12, 32), (-12, 44), (12, -44)):
        L.p('K_Planter', x, y)
    for x, y, yaw in ((-20, -11, 0), (-40, 11, 180), (20, 11, 180), (40, -11, 0), (-9.5, -40, 90), (9.5, 40, -90), (-9.5, 30, 90), (9.5, -30, -90)):
        L.p('SM_Prop_StreetLamp_A', x, y, 0.15, yaw); L.light(x, y, 4.4, 26, WHITE, 1400)
    L.p('SM_Prop_Newsstand_A', -50, -12.5, 0.15, 0); L.p('SM_Prop_PhoneBooth_A', 52, 12, 0.15)
    L.p('SM_Prop_Dumpster_A', -48, 14, 0.15, 0); L.p('SM_Prop_TrashBags_A', -46, 14.5, 0.15)
    for x, y in ((50, -14), (-14, -50), (14, 50)): L.p('K_JerseyBarrier', x, y, 0.15, 90)
    # block the avenue/street ends (enemies spawn inside, the city continues beyond as backdrop)
    for x, y, yaw in ((-60, -6, 90), (-60, 6, 90), (59, -6, 90), (59, 6, 90), (-4, -60, 0), (4, -60, 0), (-4, 59, 0), (4, 59, 0)):
        L.p('SM_Prop_Barricade_A', x, y, 0, yaw)
    for x, y in ((-52, -22), (-52, -52), (-20, -52), (52, 22), (52, -52), (20, 52), (-52, 30), (-52, 52), (52, 52), (-20, 34)):
        L.p('K_Planter', x, y, 0.0); L.p('K_Tree_A', x, y, 0.7, rnd.uniform(0, 360), 0.8)
    for x, y, yaw in ((-40, -18, 0), (-46, 20, 90), (40, 18, 0), (30, -50, 90), (-22, 50, 0)): L.p('SM_Prop_Bench_A', x, y, 0.15, yaw)
    for x, y in ((-56, -34), (-14, -56), (56, -14), (40, 56), (-56, 40)): L.p('SM_Prop_Newsstand_A', x, y, 0.15, rnd.choice((0, 90)))
    for x, y, yaw in ((-40, -26, 0), (44, 22, 90), (-30, 44, 0)): L.p('K_JerseyBarrier', x, y, 0.15, yaw)
    L.cover(-30, 0, 0, False, 'bus in the south avenue'); L.cover(33, -2, 0, False, 'checkpoint'); L.cover(-4, 0, 0, False, 'fountain')
    L.cover(-34, -9, 0, False, 'subway entrance')
    L.notes += ['Skywalk: SW roof -> bridge (E-W street) -> NW roof -> bridge (avenue) -> NE roof, all at 7 m.',
                'Stairs reach SW, NW and SE roofs; NE roof only via the skywalk. 7 m drops are the fast way down.']


# =============================================================================== L4 shipyard
def shipyard(L):
    """Container yard between the gate and a quay with a moored ship. N-S lanes are long and exposed
    to the ship deck (5.6 m) and bridge wings (9.6 m); E-W cross lanes and stacks break them up."""
    rnd = random.Random(4)
    L.start = (-64.0, 0.0, 0.0)
    L.no_spawn.append((-64, 0, 20))
    L.tiles('K_Ground_Concrete_20', -90, -90, 45, 90)
    L.tiles('K_Ground_Asphalt_20', -70, -6, 25, 6, 0.01)
    L.p('K_Water_120', 105, 0, 0, 0, (1, 1.6, 1)); L.p('K_Water_120', 105, 0, 0, 0, (1, 1, 1), backdrop=True)
    L.run('K_QuayEdge_8', 8, 45, -72, 45, 72, 0)                  # along +Y, kerb x 45..45.8 inside? (depth on -X)
    L.boundary(70.5); L.outline = [(-70.5, -70.5), (70.5, -70.5), (70.5, 70.5), (-70.5, 70.5)]
    L.blockers.append((45.6, -72, 45.6, -34, -2, 14)); L.blockers.append((45.6, 34, 45.6, 72, -2, 14))
    L.blockers.append((65.4, -34, 65.4, 34, -2, 20)); L.blockers.append((45.6, -34, 65.4, -34, -2, 20)); L.blockers.append((45.6, 34, 65.4, 34, -2, 20))
    L.run('K_PerimeterWall_4', 4, -70, -70, 45, -70); L.run('K_PerimeterWall_4', 4, 45, 70, -70, 70)
    L.run('K_PerimeterWall_4', 4, -70, 70, -70, 8); L.run('K_PerimeterWall_4', 4, -70, -8, -70, -70)
    for x, y in ((-95, 40), (-95, -40), (0, -95), (0, 95)): L.p('K_BackdropFactory', x, y, 0, 90 if abs(x) > 50 else 0, backdrop=True)

    # ---- ship: hull x 45.8..63.8 (centre 54.8), deck 5.6 m, two gangways from the quay
    SX = 55.6
    L.p('K_ShipHull', SX, 0, 0, 90)
    L.p('K_Gangway', 32.6, -2.5, 0.1, 0); L.p('K_Gangway', 32.6, 17.0, 0.1, 0)
    L.p('K_ShipBridge', SX, -22, 5.5, 90)
    L.p('K_StairSteel_4', 63.4, -11.6, 5.6, -90)                # deck -> bridge wing (9.75 m)
    for y, c in ((-6, 'Blue'), (8, 'Red'), (22, 'Green')):
        L.stack(SX - 4, y, 90, '40', 1, (c,), z=5.6); L.stack(SX + 4, y + 3, 90, '20', 2 if y == 8 else 1, ('Orange', 'Grey'), z=5.6)
    L.cover(SX + 7, -22, 9.75, True, 'bridge wing (east strip, stair side): sees every N-S lane'); L.cover(SX - 4, 14, 5.6, True, 'ship deck behind deck cargo')
    L.light(SX, -22, 16, 50, WHITE, 3000); L.light(SX, 20, 10, 30, SODIUM, 2000)

    # ---- quay apron x 25..45: gantry cranes (legs = cover), bollards, straddle carriers
    for cy in (-36, 34): L.p('K_GantryCrane', 36, cy, 0, -90); L.light(36, cy, 28, 70, SODIUM, 4000)
    for y in range(-64, 66, 10): L.p('K_Bollard', 43.5, y + 3)
    L.p('K_StraddleCarrier', 30, -12, 0, 90); L.p('K_StraddleCarrier', 30, 46, 0, 90)
    L.stack(36, -4, 90, '20', 1, ('Teal',)); L.stack(36, 10, 90, '20', 1, ('Red',))
    L.p('K_PalletStack', 39, 2); L.p('SM_Prop_Crate_A', 39, 4); L.p('SM_Prop_Barrel_A', 40, 5)
    L.cover(36, 10, 0, False, 'single containers on the apron')

    # ---- container yard x -58..20: blocks of two 40ft rows (block 12.2 x 4.9 m). Rows every 16 m (3.8 m
    # alleys), columns every 14 m (9 m lanes); the main road y -6..6 stays open as the long sightline.
    cols = ['Red', 'Blue', 'Green', 'Orange', 'Grey', 'Teal']
    climbs = {(-52, -44), (-20, -16), (-36, 30), (12, 44)}
    skip = {(-4, -30), (-36, -58), (12, 16), (-20, 58), (-52, 16), (-52, 44), (-52, 58)}   # plazas + gate office
    for bx in (-52, -36, -20, -4, 12):
        for by in (-58, -44, -30, -16, 16, 30, 44, 58):
            if (bx, by) in skip: continue
            if (bx, by) in climbs: h = (1, 2)
            else: h = (rnd.choice((1, 1, 2, 2, 3)), rnd.choice((0, 1, 2, 2, 3)))
            for k, n in enumerate(h):
                if n: L.stack(bx, by - 1.22 + 2.44 * k, 0, '40', n, [cols[rnd.randrange(6)] for _ in range(n)])
            if (bx, by) in climbs:
                # stair from the open lane (rising north onto the 1-high row's side), then a second stair on its top
                # that tops out beside the 2-high row (the 3.8 m alleys between blocks are too short for a stair)
                L.p('K_StairSteel_2p6', bx - 6.1, by - 2.44 - 4.2, 0, 90); L.p('K_StairSteel_2p6', bx - 4.0, by, 2.59, 0)
                # 2 m landing at 5.18 beside the 2-high row: the stair runs alongside it, so without a landing it only
                # meets the row's top at its last tread (no walkable join for the navmesh)
                L.p('K_Deck_4', bx + 0.2, by, 5.2, 0, (0.5, 0.5, 0.3)); L.p('K_CatwalkLeg_4', bx + 2.0, by - 1.0, 2.59, 0, (1, 1, 2.5 / 4))
                L.cover(bx + 2, by + 1.22, 5.18, True, f'climbable stack ({bx},{by})')
            elif max(h) >= 2 and rnd.random() < 0.35:
                L.p('K_PalletStack', bx - 6.9, by - 1.8)                     # pallet (1.3) -> 1-high top is a double jump
    # lane dressing: single 20ft boxes, pallets, crates, forklifts, straddle carrier, barriers
    for x, y, yaw in ((-44, -51, 90), (-28, 37, 90), (-12, -37, 90), (4, 23, 90), (-44, 9, 0), (-12, 9, 0), (4, -9, 0), (-28, -23, 90)):
        L.stack(x, y, yaw, '20', 1, (cols[rnd.randrange(6)],))
    L.p('K_StraddleCarrier', -28, -51, 0, 90); L.p('K_StraddleCarrier', 4, 51, 0, 90)
    for x, y in ((-34, 3), (-34, -4), (-14, 4), (-14, -3), (4, 3), (-52, -3)): L.p('K_JerseyBarrier', x, y, 0, 90 if y > 0 else 70)
    for i in range(14):
        x = rnd.choice((-44, -28, -12, 4)) + rnd.uniform(-1.2, 1.2); y = rnd.uniform(-62, 62)
        if abs(y) < 8: continue
        L.p(rnd.choice(('K_PalletStack', 'SM_Prop_Crate_A', 'SM_Prop_Barrel_A', 'K_Pallet')), x, y, 0, rnd.choice((0, 90)))
    L.p('K_Forklift', -44, 20, 0, 90); L.p('K_Forklift', -12, -20, 0, -90)
    L.cover(-34, 0, 0, False, 'jersey barriers on the main lane'); L.cover(-44, 9, 0, False, 'single 20ft by the road')
    L.cover(4, -9, 0, False, 'single 20ft near the apron'); L.cover(-12, -37, 0, False, 'single 20ft in a lane')
    # gatehouse corner: site office perch
    L.p('K_Office_8x12', -60, 50, 0, 0); L.p('K_StairSteel_4', -49.6, 48, 0, 180)
    L.cover(-60, 50, 4.1, True, 'site office roof at the gate')
    L.p('K_GateHouse', -66, 12, 0, 0)
    for x, y in ((-60, -60), (-60, 30), (0, -60), (0, 60), (25, -60), (25, 0), (-30, 0)): L.mast(x, y)
    L.notes += ['Ship deck 5.6 m (gangways), bridge wing 9.6 m (stair from deck). Container tops 2.59 / 5.18 / 7.77 m.',
                'Climb routes: stairs at the SW, centre, NE and apron-side blocks; double jump reaches any 1-high top from a pallet stack (1.3 m).']


# =============================================================================== L5 field
def field(L):
    """Open farmland with few hard blockers. Movement is the defence: berms, walls and hay are low
    cover, bushes and tall grass only hide you. Two knolls and a barn loft are the sniper perches."""
    rnd = random.Random(5)
    L.start = (-68.0, 0.0, 0.0)
    L.no_spawn.append((-68, 0, 22))
    L.tiles('K_Ground_Grass_20', -110, -110, 110, 110)
    # dirt track from the start across the field to the barn
    for (ax, ay), (bx, by) in (((-75, 0), (-30, 4)), ((-30, 4), (10, -14)), ((10, -14), (40, -30)), ((10, -14), (30, 40))):
        d = math.hypot(bx - ax, by - ay); yaw = math.degrees(math.atan2(by - ay, bx - ax)); n = math.ceil(d / 20)
        for i in range(n):
            t = (i + 0.5) / n
            sx, sy = d / n / 20 * 1.05, 0.2; c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            cx, cy = ax + (bx - ax) * t, ay + (by - ay) * t; lx, ly = 10 * sx, -10 * sy     # tile centre in local space
            L.p('K_Ground_Dirt_20', cx - (lx * c - ly * sn), cy - (lx * sn + ly * c), 0.02, yaw, (sx, sy, 1), ground=True)
    blob = {0: 72, 30: 86, 60: 90, 90: 72, 120: 82, 150: 90, 180: 76, 210: 92, 240: 84, 270: 74, 300: 90, 330: 86}
    wob = random.Random(55)
    pts = []
    for a in range(0, 360, 15):
        r0 = blob.get(a) or (blob[a - 15] + blob[(a + 15) % 360]) / 2 + wob.uniform(-5, 3)
        pts.append((round(r0 * math.cos(math.radians(a)), 1), round(r0 * math.sin(math.radians(a)), 1)))
    def trees(ax, ay, bx, by, nx, ny):
        L.p('K_TreeLine_20', (ax + bx) / 2 + nx * 9, (ay + by) / 2 + ny * 9, 0, math.degrees(math.atan2(by - ay, bx - ax)), backdrop=True)
        L.p('K_TreeLine_20', (ax + bx) / 2 + nx * 17, (ay + by) / 2 + ny * 17, 0, math.degrees(math.atan2(by - ay, bx - ax)) + 7, backdrop=True)
    L.set_outline(pts, dress='K_Fence_Wood_4', outside=trees, gaps=[(-76, 0, 6)])

    # perches: barn loft (2.8 m, inside cover), two knolls (3 m)
    L.p('K_Barn_Ruin', 38, -32, 0, 0)
    L.cover(40, -32, 2.8, True, 'barn loft'); L.p('K_HayStack', 31, -30, 0, 90); L.p('K_HayBale_Round', 44, -26)
    L.p('K_Knoll', 24, 30); L.p('K_Knoll', -34, -40)
    L.p('K_Rock_B', 24, 31.5, 3.0); L.p('K_Bush_A', 22.5, 28, 3.0)                 # some cover on the knoll tops
    L.p('K_Rock_A', -35, -38, 3.0, 40)
    L.cover(24, 29, 3.0, True, 'east knoll'); L.cover(-33, -41.5, 3.0, True, 'south knoll')
    L.p('K_Windpump', 2, 48)

    # field walls (1.0 m, shoot over), some broken; fences block movement only
    def wall(ax, ay, bx, by, broken_every=3, seed=0):
        r = random.Random(seed)
        L.run(lambda i: 'K_StoneWall_Broken_4' if (i % broken_every == broken_every - 1) else (None if r.random() < 0.18 else 'K_StoneWall_4'), 4, ax, ay, bx, by)
    wall(-20, -60, -20, -12, 3, 1); wall(-50, 20, -4, 20, 4, 2); wall(10, 0, 46, 0, 3, 3); wall(-56, -24, -36, -24, 2, 4)
    wall(50, 20, 50, 60, 3, 5)
    L.run('K_Fence_Wood_4', 4, 30, -50, 56, -50); L.run('K_Fence_Wood_4', 4, 56, -50, 56, -16)
    L.run('K_Fence_Wood_4', 4, -60, 40, -60, 64)
    # berms (1.1 / 1.4 m), rocks, logs, hay
    for x, y, yaw, m in ((-50, -8, 80, 'K_GrassBlock_8'), (-38, 10, 10, 'K_GrassBlock_4'), (-8, -30, 60, 'K_GrassBlock_8'),
                         (-2, 8, 0, 'K_GrassBlock_4'), (16, -22, 100, 'K_GrassBlock_4'), (28, 10, 30, 'K_GrassBlock_8'),
                         (56, -4, 90, 'K_GrassBlock_8'), (-12, 50, 20, 'K_GrassBlock_8'), (40, 50, 0, 'K_GrassBlock_4'),
                         (-58, 46, 70, 'K_GrassBlock_4'), (64, 30, 0, 'K_GrassBlock_4'), (-40, -62, 20, 'K_GrassBlock_8')):
        L.p(m, x, y, 0, yaw)
    for x, y, yaw, m in ((-26, 34, 10, 'K_Rock_A'), (8, -46, 70, 'K_Rock_C'), (58, 12, 0, 'K_Rock_B'), (-60, -38, 30, 'K_Rock_B'),
                         (-8, 28, 50, 'K_Rock_B'), (36, -6, 20, 'K_Rock_A'), (-46, 56, 0, 'K_Rock_C'), (64, -56, 0, 'K_Rock_A'),
                         (12, 62, 0, 'K_Rock_B'), (-30, -10, 0, 'K_Rock_B')):
        L.p(m, x, y, 0, yaw)
    for x, y, yaw in ((-44, 30, 30), (20, -60, 80), (6, 26, -20), (60, 46, 10)): L.p('K_Log_Fallen', x, y, 0, yaw)
    for x, y, yaw in ((-24, 2, 0), (2, -20, 90), (18, 44, 30), (-52, -50, 0), (46, 34, 90)): L.p('K_HayStack', x, y, 0, yaw)
    for x, y in ((-30, 20), (10, -4), (-14, -46), (30, -14), (60, -36), (-64, 22), (-6, 62)): L.p('K_HayBale_Round', x, y, 0, rnd.uniform(0, 180))
    # trees: one copse (trunks = hard cover, canopies hide) and a few singles
    for x, y in ((-42, 40), (-38, 46), (-46, 47), (-36, 38), (40, 60), (62, -14), (-62, -14), (12, -36)): L.p('K_Tree_A', x, y, 0, rnd.uniform(0, 360))
    # concealment: bushes and tall grass patches (block sight, not movement)
    for x, y in ((-56, 4), (-44, -18), (-34, 6), (-26, -30), (-16, 14), (-4, -10), (4, 30), (14, 12), (22, -40), (34, 22),
                 (46, -12), (52, 40), (-50, 60), (-6, -58), (60, 60), (-64, -60), (28, -64), (-22, 44)):
        L.p(rnd.choice(('K_Bush_A', 'K_Bush_B')), x, y, 0, rnd.uniform(0, 180))
    for x, y in ((-46, -2), (-30, -16), (-12, 2), (-12, 36), (0, -40), (8, 18), (20, 0), (26, -28), (38, 40), (48, 8),
                 (-56, 30), (-36, 54), (12, 54), (56, -24), (-60, -28), (40, -46), (-20, -50), (64, 4)):
        L.p('K_TallGrass', x, y, 0, rnd.uniform(0, 180))
    for x, y in ((-70, -6), (-70, 6)): L.p('K_HayStack', x + 6, y, 0, 90)          # start cover
    L.cover(-50, -8, 0, False, 'berm west'); L.cover(-2, 8, 0, False, 'berm centre'); L.cover(36, -6, 0, False, 'boulder east')
    L.cover(-24, 2, 0, False, 'hay stack on the track')
    for x, y in ((-40, 0), (30, -32), (20, 30)): L.light(x, y, 6, 16, COOL, 3000)
    L.notes += ['Only knolls (3 m) and the barn loft (2.8 m) are high. Walls, berms and hay are 0.9-1.6 m.',
                'Bushes / tall grass block AI sight and hitscan traces only; pawns walk through them.']


# =============================================================================== L6 military base
def military(L):
    """Walled base: four 6 m watchtowers cover the whole interior, barracks roofs (4 m) and the
    bunker add mid-height perches, the open helipad / parade ground must be crossed at speed."""
    rnd = random.Random(6)
    L.start = (-66.0, 0.0, 0.0)
    L.no_spawn.append((-66, 0, 22))
    L.tiles('K_Ground_Dirt_20', -110, -110, 110, 110)
    L.tiles('K_Ground_ConcreteDark_20', -72, -72, 72, 72, 0.01)
    L.tiles('K_Ground_Asphalt_20', -72, -8, 30, 8, 0.02)
    L.p('K_Helipad', 10, 22, 0.02)                              # x 10..30, y 2..22
    W = 72
    L.set_outline([(-72, -14), (-70, -50), (-58, -70), (-20, -72), (-10, -62), (30, -64), (66, -70), (72, -36), (68, 0), (72, 34),
                   (62, 68), (20, 72), (-8, 66), (-40, 70), (-66, 56), (-72, 14)],
                  dress='K_PerimeterWall_4', gaps=[(-72, 0, 7.5)])
    L.p('K_GateHouse', -68, 11, 0, 0)
    for x, y in ((-62, -6), (-60, 4), (-58, -3)): L.p('K_TankTrap', x, y, 0, rnd.uniform(0, 90))
    # entry chicane of HESCO
    L.p('K_Hesco_4', -56, -6, 0, 90); L.p('K_Hesco_4', -56, 6, 0, 90); L.p('K_Hesco_Tall_4', -50, 0, 0, 90)
    L.cover(-56, 0, 0, False, 'gate chicane')
    # watchtowers in the corners (deck 6 m, sandbag rim; stair down toward the base interior)
    for x, y, yaw in ((-56, -62, 180), (-60, 50, 180), (60, -62, 0), (46, 64, 0)):
        L.p('K_Watchtower', x, y, 0, yaw); L.cover(x, y, 6.0, True, 'watchtower'); L.light(x, y, 8, 30, WHITE, 2200)
    # barracks with walkable roofs (stair at the +X end arrives through the parapet gap)
    for x, y, yaw in ((48, -40, 0), (48, -20, 0), (-36, -40, 0)):
        with L.at(x, y, yaw):
            L.p('K_Barracks', 0, 0); L.p('K_StairSteel_4W', 18.4, -3.75, 0, 180)   # y -3.75..-1.55 in the parapet gap
            L.cover(0, 0, 4.05, True, 'barracks roof')
    L.p('K_Hesco_4', 48, -30, 0, 0); L.p('K_Hesco_4', 40, -30, 0, 0); L.p('K_Sandbag_2', 30, -30, 0, 90)
    # command bunker (ramp from -X up to the 1.6 m roof, sandbag rim, 2.6 m block)
    L.p('K_Bunker', 0, -30, 0, 0); L.cover(2, -30, 1.6, True, 'bunker roof (1.6 m: double jump)', jump=True)
    # hangar (open front +X), trucks and crates inside
    L.p('K_Hangar', -20, 45, 0, 0)
    L.p('K_MilTruck', -24, 40, 0, 0); L.p('K_MilTruck', -14, 50, 0, 180)
    for x, y in ((-30, 50), (-30, 48.6), (-10, 38), (-6, 52)): L.p('K_AmmoCrate', x, y, 0, rnd.choice((0, 90)))
    L.cover(-24, 44, 0, False, 'trucks in the hangar')
    # motor pool (west): trucks, fuel tanks, camo nets
    for x, y, yaw in ((-46, 22, 90), (-40, 22, 90), (-34, 24, 80)): L.p('K_MilTruck', x, y, 0, yaw)
    L.p('K_Tank_Horizontal', -56, 30, 0, 0); L.p('K_CamoNet', -43, 22, 0, 0); L.p('K_CamoNet', -56, 40, 0, 90)
    L.cover(-40, 18, 0, False, 'motor pool')
    # tent city (south-west)
    for x, y in ((-50, -50), (-50, -28), (-30, -58), (-12, -48)): L.p('K_Tent', x, y, 0, rnd.choice((0, 90)))
    L.p('K_CamoNet', -40, -50, 0, 0)
    # central parade ground / helipad: sparse cover on purpose, sandbag nests and HESCO islands
    for x, y in ((-10, -10), (20, -6), (38, 20)): L.p('K_Sandbag_Ring', x, y, 0, rnd.uniform(0, 360))
    for x, y, yaw in ((-30, 0, 90), (0, 12, 0), (36, 0, 90), (-6, 30, 90), (20, 38, 0), (52, 10, 90)): L.p('K_Hesco_4', x, y, 0, yaw)
    for x, y, yaw in ((-20, -18, 0), (26, -18, 0), (56, 40, 90)): L.p('K_Hesco_Tall_4', x, y, 0, yaw)
    for x, y, yaw in ((-40, -10, 0), (-38, 8, 90), (8, -14, 90), (40, -8, 0), (30, 52, 0), (54, 26, 90)): L.p('K_Sandbag_2', x, y, 0, yaw)
    for x, y in ((-22, 12), (6, 44), (48, 0), (44, 52)): L.p('K_AmmoCrate', x, y)
    for x, y, yaw in ((44, 26, 0), (60, 14, 90), (30, 30, 90), (14, 58, 0), (-4, 48, 90)): L.p('K_Hesco_4', x, y, 0, yaw)
    L.p('K_MilTruck', 30, 62, 0, 0); L.p('K_CamoNet', 30, 62, 0, 0)
    L.cover(-10, -10, 0, False, 'sandbag nest'); L.cover(20, -6, 0, False, 'sandbag nest'); L.cover(36, 0, 0, False, 'HESCO')
    # north-east: radio mast, generator, comms
    L.p('K_RadioMast', 40, 40); L.p('K_Machine_Generator', 44, 36, 0, 90); L.p('K_Office_8x12', 58, 54, 0, 90)
    L.p('K_StairSteel_4', 60, 64.4, 0, -90)               # office yaw 90: open roof edge faces +Y (y 58); stair rises south onto it
    L.cover(58, 54, 4.1, True, 'comms office roof')
    for x, y in ((-60, 0), (0, -60), (0, 60), (60, 0), (-30, 30), (30, -50), (-4, 20)): L.mast(x, y, 0, WHITE, 55)
    L.notes += ['Watchtowers 6 m (4), barracks roofs 4.05 m (3), bunker roof 1.6/2.6 m, comms office 4.1 m.',
                'Helipad and parade ground are deliberately open: cross them with sprint/dash between HESCO islands.']


BUILDERS = {'factory': factory, 'city': city, 'shipyard': shipyard, 'field': field, 'military': military}


def build():
    out = {}
    for name, lvl, title, half, span, theme in LEVELS:
        L = Level(name, lvl, title, half, span, theme); BUILDERS[theme](L); out[name] = L.data()
    return out


if __name__ == '__main__':
    import json
    d = build()
    print(json.dumps({k: dict(items=len(v['items']), covers=len(v['covers']), lights=len(v['lights'])) for k, v in d.items()}, indent=1))
