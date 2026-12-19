"""Мелочи: перчатка, обломки, батарея, ремкомплект, болт-снаряд, диск-пила."""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import kit
from kit import *
import mats  # noqa
from robolib import gear, gear_x

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'models', 'misc')
BLEND = os.path.join(os.path.dirname(__file__), '..', '..', 'blender')
YR = (-90, 0, 0)


def glove(b):
    # манжета и запястье (назад по -Y)
    b.lathe([(0.0, 0), (0.036, 0), (0.04, 0.03), (0.04, 0.07), (0.036, 0.075), (0.0, 0.075)], (0, -0.12, 0), YR, 18, 'dark_steel', bevel=0.002)
    b.lathe([(0.0, 0), (0.033, 0), (0.033, 0.06), (0.0, 0.06)], (0, -0.06, 0), YR, 18, 'rubber')
    b.lathe([(0.0, 0), (0.041, 0), (0.041, 0.012), (0.0, 0.012)], (0, -0.09, 0), YR, 18, 'orange_paint')
    # ладонь
    b.box((0.085, 0.07, 0.04), (0, -0.03, -0.008), m='plastic_black', bevel=0.012)
    b.box((0.07, 0.05, 0.012), (0, -0.03, -0.034), m='rubber_red', bevel=0.004)
    # пальцы, обхватывающие рукоять (вокруг оси Y)
    for i in range(4):
        y = -0.006 + i * 0.022
        b.torus(0.027, 0.0105, (0, y, 0.0), (90, 0, 0), 'plastic_black', 16, 8, arc=235, sc=(1, 1, 1))
        b.sph(0.0108, (0.0, y, 0.0), 'orange_paint', 6, 4) if False else None
    # накладки на костяшках
    for i in range(4):
        b.box((0.028, 0.016, 0.012), (0.0, -0.006 + i * 0.022, 0.039), m='orange_paint', bevel=0.003)
    # большой палец
    b.tube([(-0.032, -0.05, 0.008), (-0.036, -0.008, 0.02), (-0.02, 0.03, 0.03)], 0.0115, 'plastic_black', 8)
    b.sph(0.012, (-0.02, 0.03, 0.03), 'orange_paint', 8, 6)
    # светодиод на тыле
    b.box((0.012, 0.03, 0.004), (0, -0.045, 0.026), m='emit_cyan')


def gib_gear(b):
    gear(b, 10, 0.06, 0.045, 0.015, (0, 0, 0), (0, 0, 0), 'brass', bevel=0.0015)
    b.cyl(0.015, 0.02, (0, 0, 0), (0, 0, 0), 'dark_steel', 8)


def gib_bolt(b):
    b.cyl(0.012, 0.05, (0, 0, 0), (0, 0, 0), 'steel', 6)
    b.cyl(0.02, 0.015, (0, 0, 0.032), (0, 0, 0), 'chrome', 6)


def gib_plate(b):
    b.prism([(-0.05, -0.035), (0.05, -0.03), (0.04, 0.04), (-0.045, 0.03)], 0.012, (0, 0, 0), (0, 0, 0), 'rust', bevel=0.002)
    b.sph(0.006, (0.03, 0.02, 0.008), 'chrome', 6, 4)


def gib_spring(b):
    pts = []
    for i in range(41):
        a = 2 * math.pi * i / 10
        pts.append((0.02 * math.cos(a), 0.02 * math.sin(a), i * 0.004))
    b.tube(pts, 0.004, 'steel', 5)


def battery(b):
    b.cyl(0.05, 0.14, (0, 0, 0.07), (0, 0, 0), 'green_paint', 16, bevel=0.003)
    b.cyl(0.02, 0.025, (0, 0, 0.15), (0, 0, 0), 'chrome', 10)
    b.box((0.04, 0.002, 0.06), (0, 0.051, 0.07), m='emit_green')
    b.lathe([(0.05, 0), (0.052, 0), (0.052, 0.014), (0.05, 0.014)], (0, 0, 0.04), (0, 0, 0), 16, 'dark_steel')
    b.lathe([(0.05, 0), (0.052, 0), (0.052, 0.014), (0.05, 0.014)], (0, 0, 0.11), (0, 0, 0), 16, 'dark_steel')


def repair_kit(b):
    b.box((0.2, 0.12, 0.1), (0, 0, 0.05), m='red_paint', bevel=0.012)
    b.box((0.04, 0.125, 0.1), (0, 0, 0.05), m='white_paint', bevel=0.004)
    b.box((0.1, 0.125, 0.04), (0, 0, 0.05), m='white_paint', bevel=0.004)
    b.box((0.08, 0.03, 0.02), (0, 0, 0.11), m='steel', bevel=0.004)
    b.tube([(-0.04, 0, 0.11), (0, 0, 0.14), (0.04, 0, 0.11)], 0.008, 'steel', 6)


def bolt_proj(b):
    b.cyl(0.03, 0.2, (0, 0.0, 0), YR, 'emit_orange', 10)
    b.cyl(0.0, 0.1, (0, 0.15, 0), YR, 'emit_yellow', 10, r2=0.0) if False else None
    b.cyl(0.03, 0.1, (0, 0.15, 0), YR, 'emit_yellow', 10, r2=0.0)
    b.cyl(0.045, 0.03, (0, -0.1, 0), YR, 'emit_yellow', 10)


def loot_core(b):
    b.sph(0.07, (0, 0, 0), 'emit_cyan', 12, 8)
    b.torus(0.11, 0.008, (0, 0, 0), (0, 0, 0), 'chrome', 20, 6)
    b.torus(0.11, 0.008, (0, 0, 0), (90, 0, 0), 'chrome', 20, 6)


ITEMS = [('glove', glove), ('gib_gear', gib_gear), ('gib_bolt', gib_bolt), ('gib_plate', gib_plate),
         ('gib_spring', gib_spring), ('battery', battery), ('repair_kit', repair_kit), ('bolt_proj', bolt_proj),
         ('loot_core', loot_core)]

if __name__ == '__main__':
    reset()
    os.makedirs(OUT, exist_ok=True)
    objs = []
    x = 0
    for name, fn in ITEMS:
        b = B(name)
        fn(b)
        o = b.build()
        bpy.context.view_layer.update()
        paint([o], ao_rays=16, ao_dist=0.15, ao_strength=0.85, wear_amount=1.0, seed=sum(ord(c) for c in name) % 97, grime_scale=20.0)
        o.name = name
        export_glb(os.path.join(OUT, f'{name}.glb'), [o])
        o.location.x = x
        x += 0.35
        objs.append(o)
    print({o.name: len(o.data.polygons) for o in objs})
    pngs = [a for a in sys.argv[1:] if a.endswith('.png')]
    if pngs:
        preview(pngs[0], objs, angles=((15, 35),), size=(1400, 480), samples=16, fov=30)
    save_blend(os.path.join(BLEND, 'misc.blend'))
