"""Набор для этажей: ящики, бочки, колонны, лампы, стеллажи, конвейер, стойки, баки, стены..."""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import kit
from kit import *
import mats  # noqa
import cab as _cab
from robolib import gear, gear_x

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'models', 'env')
BLEND = os.path.join(os.path.dirname(__file__), '..', '..', 'blender')
M('crate_wood', '#9a7440', rough=0.8, wear='#d1ab72', noise_amp=0.2, grime=1.4)
M('crate_dark', '#5d4426', rough=0.85, wear='#8c6a3c', noise_amp=0.2, grime=1.4)


def crate(w, d, h):
    def f(b):
        b.box((w, d, h), (0, 0, h / 2), m='crate_wood', bevel=0.012)
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.box((0.07, 0.07, h + 0.02), (sx * (w / 2 - 0.035), sy * (d / 2 - 0.035), h / 2), m='dark_steel', bevel=0.006)
        for z in (0.1, h - 0.1):
            b.box((w + 0.012, d + 0.012, 0.06), (0, 0, z), m='crate_dark', bevel=0.004)
        # планки
        n = max(2, int(h / 0.22))
        for i in range(n):
            z = 0.06 + i * (h - 0.12) / (n - 1)
            b.box((w + 0.008, d - 0.12, 0.012), (0, 0, z), m='crate_dark')
        b.box((w * 0.4, 0.012, h * 0.25), (0, d / 2 + 0.004, h * 0.6), m='white_paint', bevel=0.002)
        b.box((w * 0.3, 0.006, h * 0.06), (0, d / 2 + 0.01, h * 0.6), m='plastic_black')
    return f


def barrel(mc):
    def f(b):
        prof = [(0.0, 0.0), (0.27, 0.0), (0.29, 0.03), (0.3, 0.1), (0.3, 0.8), (0.29, 0.87), (0.27, 0.9), (0.0, 0.9)]
        b.lathe(prof, (0, 0, 0), (0, 0, 0), 20, mc)
        for z in (0.12, 0.45, 0.78):
            b.lathe([(0.298, 0), (0.312, 0), (0.312, 0.035), (0.298, 0.035)], (0, 0, z), (0, 0, 0), 20, 'dark_steel')
        b.cyl(0.05, 0.03, (0.12, 0.1, 0.915), (0, 0, 0), 'steel', 10)
        b.cyl(0.035, 0.03, (-0.14, -0.08, 0.915), (0, 0, 0), 'chrome', 10)
        b.box((0.16, 0.01, 0.18), (0, 0.3, 0.5), (0, 0, 0), m='yellow_paint', bevel=0.002)
        b.box((0.1, 0.004, 0.1), (0, 0.306, 0.5), m='plastic_black')
    return f


def pillar(b):
    b.box((0.9, 0.9, 0.16), (0, 0, 0.08), m='dark_steel', bevel=0.02)
    b.box((0.6, 0.6, 5.0), (0, 0, 2.5), m='concrete', bevel=0.02)
    b.box((0.8, 0.8, 0.2), (0, 0, 4.9), m='dark_steel', bevel=0.02)
    for z0 in (0.2, 3.0):
        for sx, sy, w, d in ((0, 0.3, 0.6, 0.0), (0, -0.3, 0.6, 0.0), (0.3, 0, 0.0, 0.6), (-0.3, 0, 0.0, 0.6)):
            pass
    for poly in _cab.stripe_polys(-0.3, 0.3, 0.2, 0.55, 0.12):
        b.prism_xz(poly, 0.62, 0.0, m='hazard_black')
    b.box((0.6, 0.62, 0.35), (0, 0, 0.375), m='yellow_paint', bevel=0.004) if False else None
    for sx in (-0.3, 0.3):
        b.box((0.02, 0.62, 0.05), (sx, 0, 2.5), m='steel', bevel=0.004)
    b.box((0.62, 0.62, 0.05), (0, 0, 2.5), m='steel', bevel=0.004)
    b.tube([(0.31, 0.2, 0.3), (0.34, 0.2, 2.2), (0.34, 0.2, 4.6)], 0.05, 'copper', 8)


def lamp(b):
    b.tube([(0, 0, 0), (0, 0, 1.2)], 0.012, 'rubber', 6)
    b.cyl(0.04, 0.08, (0, 0, 1.22), (0, 0, 0), 'dark_steel', 10)
    b.lathe([(0.0, 0.0), (0.38, 0.0), (0.3, 0.14), (0.12, 0.3), (0.05, 0.32), (0.0, 0.32)], (0, 0, 0.82), (0, 0, 0), 22, 'olive_paint')
    b.lathe([(0.37, 0), (0.4, 0), (0.4, 0.02), (0.37, 0.02)], (0, 0, 0.82), (0, 0, 0), 22, 'dark_steel')
    b.sph(0.13, (0, 0, 0.82), 'emit_white', 14, 8, (1, 1, 0.6))


def shelf(b):
    for sx in (-0.98, 0.98):
        for sy in (-0.28, 0.28):
            b.box((0.05, 0.05, 2.2), (sx, sy, 1.1), m='blue_paint', bevel=0.004)
    for z in (0.15, 0.8, 1.45, 2.1):
        b.box((2.0, 0.64, 0.04), (0, 0, z), m='steel', bevel=0.004)
    for sx, z, w, h in ((-0.6, 0.17, 0.5, 0.4), (0.2, 0.17, 0.6, 0.3), (-0.4, 0.82, 0.4, 0.35), (0.5, 0.82, 0.5, 0.45),
                        (-0.2, 1.47, 0.5, 0.3), (0.6, 1.47, 0.35, 0.4)):
        b.box((w, 0.45, h), (sx, 0, z + h / 2), m='crate_wood', bevel=0.008)
        b.box((w * 0.6, 0.01, h * 0.4), (sx, 0.226, z + h / 2), m='white_paint')
    for i in range(4):
        b.cyl(0.07, 0.17, (-0.8 + i * 0.16, 0.05, 1.55 - 0.02), (0, 0, 0), ('red_paint', 'green_paint', 'yellow_paint', 'blue_paint')[i], 10)


def conveyor(b):
    b.box((3.0, 0.8, 0.14), (0, 0, 0.7), m='dark_steel', bevel=0.01)
    b.box((2.96, 0.64, 0.04), (0, 0, 0.78), m='rubber', bevel=0.004)
    for i in range(12):
        b.box((0.03, 0.64, 0.012), (-1.4 + i * 0.255, 0, 0.805), m='plastic_black')
    for sx in (-1.3, 0, 1.3):
        for sy in (-0.36, 0.36):
            b.box((0.08, 0.08, 0.7), (sx, sy, 0.35), m='yellow_paint', bevel=0.005)
    for sx in (-1.5, 1.5):
        b.cyl(0.14, 0.82, (sx, 0, 0.75), (90, 0, 0), 'steel', 14, bevel=0.004)
    for sy in (-0.42, 0.42):
        b.box((3.0, 0.04, 0.1), (0, sy, 0.8), m='yellow_paint', bevel=0.004)
    b.box((0.3, 0.3, 0.4), (1.0, -0.5, 0.95), m='orange_paint', bevel=0.01)


def rack(b):
    b.box((0.8, 0.8, 2.2), (0, 0, 1.1), m='dark_steel', bevel=0.012)
    b.box((0.7, 0.02, 2.0), (0, 0.41, 1.1), m='plastic_black', bevel=0.004)
    for i in range(10):
        z = 0.22 + i * 0.185
        b.box((0.66, 0.04, 0.14), (0, 0.4, z), m='iron', bevel=0.005)
        for k in range(6):
            mm = ('emit_green', 'emit_green', 'emit_yellow', 'emit_cyan', 'emit_green', 'emit_red')[(i + k) % 6]
            b.box((0.02, 0.01, 0.02), (-0.25 + k * 0.045, 0.425, z + 0.03), m=mm)
        b.box((0.2, 0.01, 0.04), (0.18, 0.425, z - 0.02), m='steel')
    b.tube([(0.3, -0.35, 2.2), (0.3, -0.5, 2.6), (0.9, -0.5, 2.6)], 0.04, 'plastic_black', 8)


def tank(b):
    b.lathe([(0.0, 0.0), (1.1, 0.0), (1.2, 0.1), (1.2, 3.3), (1.0, 3.7), (0.0, 3.9)], (0, 0, 0.3), (0, 0, 0), 28, 'green_paint')
    for z in (0.9, 1.9, 2.9):
        b.lathe([(1.19, 0), (1.26, 0), (1.26, 0.1), (1.19, 0.1)], (0, 0, z), (0, 0, 0), 28, 'dark_steel')
    for i in range(6):
        a = math.pi * 2 * i / 6
        b.box((0.2, 0.2, 0.3), (math.cos(a) * 1.0, math.sin(a) * 1.0, 0.15), m='dark_steel', bevel=0.01)
    # лестница
    for sx in (-0.2, 0.2):
        b.box((0.05, 0.05, 3.4), (sx, 1.28, 2.0), m='steel', bevel=0.004)
    for i in range(14):
        b.cyl(0.015, 0.4, (0, 1.28, 0.5 + i * 0.24), (0, 90, 0), 'steel', 6)
    b.tube([(0.6, 1.1, 0.6), (1.5, 1.6, 0.6), (1.5, 1.6, 2.0)], 0.1, 'copper', 10)
    b.cyl(0.35, 0.12, (0, 0, 4.25), (0, 0, 0), 'dark_steel', 16)
    b.box((0.6, 0.02, 0.25), (0, 1.21, 1.5), m='yellow_paint')


def fan(b):
    b.box((1.8, 0.3, 1.8), (0, 0, 0.9), m='dark_steel', bevel=0.03)
    b.cyl(0.78, 0.1, (0, 0.17, 0.9), (-90, 0, 0), 'iron', 28)
    b.cyl(0.78, 0.02, (0, 0.22, 0.9), (-90, 0, 0), 'plastic_black', 28)
    for i in range(7):
        b.box((1.5, 0.02, 0.03), (0, 0.24, 0.9 - 0.6 + i * 0.2), m='steel')
    for sx in (-0.82, 0.82):
        for sz in (0.1, 1.7):
            b.cyl(0.04, 0.05, (sx, 0.17, sz), (-90, 0, 0), 'chrome', 8)


def wall_seg(b):
    _cab.wall_common(b, -2.0, 2.0, 0.0, 5.0, paint='concrete', kick=0.5, panel_w=1.0)
    for z in (1.2, 3.5):
        b.box((4.0, 0.06, 0.12), (0, 0.04, z), m='dark_steel', bevel=0.01)
    _cab.hazard_wall(b, -2.0, 2.0, 0.0, 0.22, 0.03, w=0.2)
    b.tube([(-2.0, 0.2, 2.5), (2.0, 0.2, 2.5)], 0.08, 'iron', 10)
    b.tube([(-2.0, 0.2, 2.85), (2.0, 0.2, 2.85)], 0.05, 'copper', 10)
    for x in (-1.5, 0, 1.5):
        b.cyl(0.11, 0.06, (x, 0.2, 2.5), (90, 0, 0), 'steel', 12)
    for x in (-1.2, 1.3):
        b.box((0.5, 0.01, 0.35), (x, 0.045, 1.9), m='yellow_paint')


def floor_tile(b):
    b.box((4.0, 4.0, 0.1), (0, 0, -0.05), m='concrete_dark', bevel=0.01)
    for i in range(4):
        for j in range(4):
            m = 'floor_a' if (i + j) % 2 == 0 else 'floor_b'
            b.box((0.96, 0.96, 0.012), (-1.5 + i, -1.5 + j, 0.006), m=m, bevel=0.004)
            for a in range(3):
                for c in range(3):
                    b.box((0.18, 0.03, 0.005), (-1.5 + i - 0.3 + a * 0.3, -1.5 + j - 0.3 + c * 0.3, 0.0145),
                          (0, 0, 45 if (a + c) % 2 else -45), m=m)
    _cab.hazard_floor(b, -2.0, 2.0, 1.8, 2.0, 0.004, w=0.2)


def door_big(b):
    b.box((3.6, 0.3, 0.4), (0, 0, 3.6), m='dark_steel', bevel=0.02)
    for sx in (-1.7, 1.7):
        b.box((0.4, 0.3, 3.6), (sx, 0, 1.8), m='dark_steel', bevel=0.02)
    b.box((3.0, 0.06, 3.4), (0, -0.05, 1.7), m='plastic_black')
    _cab.hazard_wall(b, -1.5, 1.5, 3.4, 3.6, 0.16, w=0.2)
    for sx in (-1.7, 1.7):
        b.cyl(0.14, 0.2, (sx, 0.2, 3.4), (-90, 0, 0), 'amber_dummy' if False else 'glass_amber', 14)
        b.sph(0.09, (sx, 0.28, 3.4), 'emit_orange', 8, 6)


def jersey(b):
    b.prism_yz([(-0.3, 0.0), (0.3, 0.0), (0.22, 0.42), (0.1, 0.8), (-0.1, 0.8), (-0.22, 0.42)], 1.8, m='concrete', bevel=0.02)
    for poly in _cab.stripe_polys(-0.9, 0.9, 0.3, 0.6, 0.3):
        pass
    for i in range(4):
        b.box((0.18, 0.5, 0.34), (-0.7 + i * 0.47, 0.0, 0.5), m='yellow_paint', bevel=0.003) if i % 2 == 0 else \
            b.box((0.18, 0.5, 0.34), (-0.7 + i * 0.47, 0.0, 0.5), m='hazard_black', bevel=0.003)


def pipes(b):
    for i, (y, z, r, m) in enumerate(((-0.4, 0.4, 0.16, 'iron'), (0.0, 0.34, 0.1, 'copper'), (0.35, 0.3, 0.14, 'green_paint'))):
        b.tube([(-2.0, y, z), (2.0, y, z)], r, m, 14)
        for x in (-1.6, -0.2, 1.4):
            b.cyl(r * 1.2, 0.08, (x, y, z), (0, 90, 0), 'dark_steel', 14)
        b.box((0.1, 0.1, z), (-1.0, y, z / 2), m='dark_steel')
        b.box((0.1, 0.1, z), (1.0, y, z / 2), m='dark_steel')


def wreck(b):
    import random
    rnd = random.Random(5)
    for i in range(10):
        x, y = rnd.uniform(-0.6, 0.6), rnd.uniform(-0.4, 0.4)
        b.box((rnd.uniform(0.2, 0.5), rnd.uniform(0.2, 0.4), rnd.uniform(0.05, 0.12)), (x, y, 0.06 + i * 0.03),
              (rnd.uniform(-20, 20), rnd.uniform(-20, 20), rnd.uniform(0, 180)), m=rnd.choice(['rust', 'rust_dark', 'iron', 'steel']), bevel=0.006)
    b.sph(0.22, (0.1, 0.0, 0.32), 'steel', 14, 8, (1, 1, 0.8))
    b.sph(0.06, (0.1, 0.2, 0.36), 'emit_red', 8, 6)
    b.tube([(-0.4, 0.1, 0.1), (-0.5, 0.3, 0.5), (-0.2, 0.2, 0.7)], 0.02, 'copper', 6)
    gear(b, 12, 0.25, 0.2, 0.05, (-0.4, -0.2, 0.2), (30, 20, 0), 'brass')
    b.cyl(0.08, 0.5, (0.5, -0.1, 0.12), (0, 90, 25), 'dark_steel', 10)


def cable_reel(b):
    for sy in (-0.3, 0.3):
        b.cyl(0.55, 0.06, (0, sy, 0.55), (90, 0, 0), 'crate_wood', 24, bevel=0.005)
    b.cyl(0.25, 0.6, (0, 0, 0.55), (90, 0, 0), 'copper', 20)
    b.cyl(0.1, 0.72, (0, 0, 0.55), (90, 0, 0), 'iron', 10)


def gear_deco(b):
    gear(b, 24, 1.0, 0.86, 0.12, (0, 0, 1.2), (90, 0, 0), 'brass')
    b.cyl(0.7, 0.14, (0, 0, 1.2), (90, 0, 0), 'rust', 28)
    b.cyl(0.25, 0.2, (0, 0, 1.2), (90, 0, 0), 'dark_steel', 14)
    for i in range(6):
        a = math.pi / 3 * i
        b.cyl(0.05, 0.16, (math.cos(a) * 0.45, 0, 1.2 + math.sin(a) * 0.45), (90, 0, 0), 'chrome', 8)


def beam(b):
    b.box((4.0, 0.3, 0.06), (0, 0, 0.0), m='dark_steel', bevel=0.005)
    b.box((4.0, 0.06, 0.4), (0, 0, -0.2), m='dark_steel', bevel=0.005)
    b.box((4.0, 0.3, 0.06), (0, 0, -0.4), m='dark_steel', bevel=0.005)
    for i in range(9):
        b.cyl(0.015, 0.07, (-1.8 + i * 0.45, 0.1, 0.0), (0, 0, 0), 'chrome', 6)


ITEMS = [
    ('crate_s', crate(0.6, 0.6, 0.6)), ('crate_m', crate(1.0, 1.0, 0.8)), ('crate_l', crate(1.6, 1.2, 1.2)),
    ('barrel_red', barrel('red_paint')), ('barrel_yellow', barrel('yellow_paint')), ('barrel_blue', barrel('blue_paint')),
    ('pillar', pillar), ('lamp', lamp), ('shelf', shelf), ('conveyor', conveyor), ('rack', rack), ('tank', tank),
    ('fan', fan), ('wall_seg', wall_seg), ('floor_tile', floor_tile), ('door_big', door_big), ('jersey', jersey),
    ('pipes', pipes), ('wreck', wreck), ('cable_reel', cable_reel), ('gear_deco', gear_deco), ('beam', beam),
]


def build_all(only=None, export=True, sheet=True):
    reset()
    os.makedirs(OUT, exist_ok=True)
    allm = []
    x = 0.0
    for name, fn in ITEMS:
        if only and name not in only:
            continue
        before = set(bpy.context.scene.objects)
        b = B(name)
        fn(b)
        o = b.build()
        if name == 'floor_tile' or name == 'wall_seg' or name == 'door_big':
            subdivide_long(o, 0.5)
        emis = o.name in ()
        bpy.context.view_layer.update()
        paint([o], ao_rays=18, ao_dist=0.8, ao_strength=0.85, wear_amount=1.0,
              seed=sum(ord(c) for c in name) % 97, grime_scale=4.0, ground_dark=0.25)
        o.name = name
        if export:
            export_glb(os.path.join(OUT, f'{name}.glb'), [o])
        if sheet:
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            w = max(p.x for p in bb) - min(p.x for p in bb)
            o.location.x = x + w / 2
            x += w + 0.6
        allm.append(o)
    return allm


if __name__ == '__main__':
    only = [a for a in sys.argv[1:] if not a.endswith('.png')] or None
    pngs = [a for a in sys.argv[1:] if a.endswith('.png')]
    objs = build_all(only)
    print('items', len(objs), 'polys', {o.name: len(o.data.polygons) for o in objs})
    if pngs:
        preview(pngs[0], objs, angles=((20, 25),), size=(1800, 560), samples=16, fov=40)
    save_blend(os.path.join(BLEND, 'env.blend'))
