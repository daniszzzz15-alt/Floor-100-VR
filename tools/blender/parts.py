"""18 деталей оружия: 4 рукояти, 6 середин, 8 наконечников.

Начало детали — точка стыковки с предыдущей, деталь растёт вдоль +Y, пустышка «Out» —
точка, куда крепится следующая деталь. У рукоятей начало — центр ладони.
Запуск: python3.13 parts.py [превью.png]
"""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import kit
from kit import *
import mats  # noqa

YR = (-90, 0, 0)
SIDE = 'side' in sys.argv
OUT_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'models', 'parts')
BLEND_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'blender')


def cy(b, r, y0, y1, x=0.0, z=0.0, m='steel', seg=16, r2=None, bevel=0.0, caps=True):
    b.cyl(r, y1 - y0, (x, (y0 + y1) / 2, z), YR, m, seg, r2, bevel, caps)


def lat(b, prof, y0, x=0.0, z=0.0, m='steel', seg=20, bevel=0.0):
    b.lathe(prof, (x, y0, z), YR, seg, m, bevel)


def lat_x(b, prof, x0, y=0.0, z=0.0, m='steel', seg=24):
    """Тело вращения с осью вдоль X (профиль (r, t), t вдоль +X)."""
    b.lathe(prof, (x0, y, z), (0, 90, 0), seg, m)


def out(y, x=0.0, z=0.0, parent=None):
    o = bpy.data.objects.new('Out', None)
    o.empty_display_type = 'ARROWS'
    o.empty_display_size = 0.03
    bpy.context.scene.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.location = Vector((x, y, z)) - parent.matrix_world.translation
    else:
        o.location = (x, y, z)
    bpy.context.view_layer.update()
    return o


def bolt_x(b, y, z, x, r=0.004, m='chrome', side=1):
    b.cyl(r, 0.004, (x, y, z), (0, 90, 0), m, 8)


def hexbolts_y(b, y, rad, n, r, h, m='chrome'):
    for i in range(n):
        a = 2 * math.pi * i / n
        b.cyl(r, h, (math.cos(a) * rad, y, math.sin(a) * rad), YR, m, 6)


# =============================================================== РУКОЯТИ

def h_bikegrip():
    b = B('h_bikegrip')
    prof = [(0.0, 0.0), (0.030, 0.0), (0.0315, 0.004), (0.024, 0.011), (0.0185, 0.02)]
    t = 0.02
    for i in range(10):
        prof += [(0.0178, t + 0.004), (0.0192, t + 0.007), (0.0192, t + 0.011), (0.0178, t + 0.014)]
        t += 0.0145
    prof += [(0.0178, 0.17), (0.0, 0.17)]
    lat(b, prof, -0.085, m='rubber_red', seg=20)
    lat(b, [(0.0, 0), (0.0215, 0), (0.0225, 0.004), (0.0225, 0.014), (0.0215, 0.018), (0.0, 0.018)],
        0.08, m='steel', seg=20, bevel=0.0)
    b.box((0.012, 0.012, 0.012), (0.0, 0.089, 0.0235), m='chrome', bevel=0.002)
    b.cyl(0.004, 0.012, (0.0, 0.089, 0.0245), (0, 0, 0), 'dark_steel', 8)
    lat(b, [(0.0, 0), (0.026, 0), (0.026, 0.004), (0.0, 0.004)], -0.0875, m='plastic_black', seg=20)
    o = b.build()
    out(0.1, parent=o)
    return [o]


def h_pot():
    b = B('h_pot')
    prof = [(-0.082, -0.016), (-0.074, -0.026), (-0.05, -0.029), (0.0, -0.023), (0.06, -0.017),
            (0.085, -0.013), (0.085, 0.013), (0.06, 0.017), (0.0, 0.023), (-0.05, 0.029),
            (-0.074, 0.026), (-0.082, 0.016)]
    b.prism_yz(prof, 0.031, m='bakelite', bevel=0.007)
    b.prism_yz([(-0.07, -0.006), (-0.04, -0.008), (-0.04, 0.008), (-0.07, 0.006)], 0.033,
               m='plastic_black')
    b.torus(0.012, 0.0042, (0.0, -0.058, 0.0), (0, 90, 0), 'chrome', seg=18, rseg=8)
    b.box((0.04, 0.034, 0.05), (0.0, 0.092, 0.0), m='steel', bevel=0.004)
    for z in (-0.014, 0.014):
        b.cyl(0.0055, 0.046, (0.0, 0.098, z), (0, 90, 0), 'chrome', 10, bevel=0.0015)
    b.box((0.043, 0.006, 0.054), (0.0, 0.073, 0.0), m='dark_steel', bevel=0.002)
    o = b.build()
    out(0.11, parent=o)
    return [o]


def h_drill():
    b = B('h_drill')
    # корпус мотора
    b.box((0.056, 0.125, 0.056), (0.0, 0.025, 0.03), m='orange_paint', bevel=0.010)
    b.box((0.058, 0.07, 0.03), (0.0, 0.0, 0.052), m='plastic_black', bevel=0.007)
    # рукоять (наклонена)
    b.box((0.036, 0.042, 0.118), (0.0, -0.018, -0.04), (14, 0, 0), m='plastic_black', bevel=0.008)
    for i in range(5):
        b.box((0.039, 0.0046, 0.014), (0.0, -0.007 - 0.0005 * i, -0.05 - 0.017 * i + 0.034),
              (14, 0, 0), m='rubber', bevel=0.0015)
    # батарея
    b.box((0.056, 0.082, 0.04), (0.0, 0.004, -0.108), m='dark_steel', bevel=0.007)
    b.box((0.05, 0.05, 0.012), (0.0, 0.004, -0.083), m='yellow_paint', bevel=0.003)
    for i in range(3):
        b.box((0.006, 0.004, 0.003), (-0.014 + i * 0.014, 0.047, -0.104), m='emit_green')
    # курок
    b.box((0.014, 0.014, 0.036), (0.0, 0.026, -0.016), (-18, 0, 0), m='steel', bevel=0.003)
    b.box((0.018, 0.026, 0.01), (0.0, 0.022, -0.034), m='dark_steel', bevel=0.002)
    # переключатель направления и светодиод
    b.box((0.04, 0.012, 0.007), (0.0, 0.035, 0.0), m='steel', bevel=0.002)
    b.sph(0.005, (0.0, 0.07, 0.058), 'emit_yellow', 8, 6)
    # патрон
    lat(b, [(0.0, 0), (0.026, 0), (0.026, 0.01), (0.022, 0.014), (0.022, 0.028), (0.0, 0.028)],
        0.088, z=0.03, m='dark_steel', seg=16)
    lat(b, [(0.0, 0), (0.0245, 0), (0.0245, 0.01), (0.0, 0.01)], 0.1, z=0.03, m='chrome', seg=16)
    for i in range(10):
        a = 2 * math.pi * i / 10
        b.box((0.004, 0.012, 0.004), (math.cos(a) * 0.022, 0.096, 0.03 + math.sin(a) * 0.022),
              (0, 0, 0), m='dark_steel')
    o = b.build()
    out(0.128, z=0.03, parent=o)
    return [o]


def h_wrench():
    b = B('h_wrench')
    prof = [(-0.12, -0.012), (-0.06, -0.015), (0.03, -0.0135), (0.10, -0.012), (0.105, 0.012),
            (0.03, 0.0135), (-0.06, 0.015), (-0.12, 0.012)]
    b.prism_yz(prof, 0.01, m='steel', bevel=0.003)
    # накладки (изолента)
    for (y0, y1) in ((-0.07, -0.0), (0.0, 0.06)):
        b.box((0.016, y1 - y0, 0.034), (0.0, (y0 + y1) / 2, 0.0), m='rubber_red', bevel=0.004)
    # кольцевой зев сзади
    b.torus(0.019, 0.0078, (0.0, -0.138, 0.0), (0, 90, 0), 'steel', seg=20, rseg=8)
    for i in range(6):
        a = math.pi / 3 * i
        b.cyl(0.0045, 0.012, (0.0, -0.138 + math.cos(a) * 0.0195, math.sin(a) * 0.0195),
              (0, 90, 0), 'dark_steel', 6)
    # губки спереди
    b.prism_yz([(0.10, 0.012), (0.10, 0.034), (0.15, 0.034), (0.15, 0.018), (0.125, 0.018),
                (0.125, 0.012)], 0.011, m='steel', bevel=0.002)
    b.prism_yz([(0.10, -0.012), (0.125, -0.012), (0.125, -0.018), (0.15, -0.018), (0.15, -0.034),
                (0.10, -0.034)], 0.011, m='steel', bevel=0.002)
    # червяк
    b.cyl(0.0095, 0.035, (0.0, 0.113, 0.0), (0, 90, 0), 'dark_steel', 12)
    b.cyl(0.0125, 0.008, (0.011, 0.113, 0.0), (0, 90, 0), 'chrome', 12)
    b.box((0.012, 0.024, 0.01), (0.0, 0.14, 0.0), m='chrome')  # шток
    o = b.build()
    out(0.175, parent=o)
    return [o]


# =============================================================== СЕРЕДИНЫ

def s_mop():
    b = B('s_mop')
    cy(b, 0.0125, 0.03, 0.5, m='wood', seg=14)
    lat(b, [(0.0, 0), (0.0148, 0), (0.0155, 0.004), (0.0155, 0.03), (0.0125, 0.034), (0.0, 0.034)],
        0.0, m='brass', seg=14, bevel=0.0)
    # изолента на середине
    lat(b, [(0.0125, 0), (0.0135, 0), (0.0135, 0.024), (0.0125, 0.024)], 0.18, m='tape', seg=14)
    lat(b, [(0.0125, 0), (0.0136, 0), (0.0136, 0.018), (0.0125, 0.018)], 0.36, m='yellow_paint', seg=14)
    # резьбовой конец швабры
    prof = [(0.0, 0), (0.016, 0), (0.016, 0.004)]
    for i in range(6):
        prof += [(0.0155, 0.006 + i * 0.006), (0.019, 0.008 + i * 0.006), (0.019, 0.010 + i * 0.006),
                 (0.0155, 0.0125 + i * 0.006)]
    prof += [(0.016, 0.046), (0.0, 0.046)]
    lat(b, prof, 0.504, m='blue_paint', seg=14)
    b.torus(0.01, 0.0025, (0.0, 0.4, 0.0), (0, 0, 0), 'dark_steel', 12, 6)
    o = b.build()
    out(0.55, parent=o)
    return [o]


def s_spring():
    b = B('s_spring')
    turns, per = 11, 14
    R, pitch = 0.021, 0.0265
    pts = []
    for i in range(turns * per + 1):
        a = 2 * math.pi * i / per
        pts.append((R * math.cos(a), 0.027 + i * pitch / per, R * math.sin(a)))
    b.tube(pts, 0.0036, 'steel', 6, caps=True)
    for y0, y1 in ((0.0, 0.028), (0.326, 0.354)):
        cy(b, 0.028, y0, y1, m='dark_steel', seg=16, bevel=0.003)
    for y in (0.014, 0.34):
        hexbolts_y(b, y, 0.0, 1, 0.0, 0.0)
        b.cyl(0.011, 0.006, (0.0, y, 0.0), (0, 0, 0), 'chrome', 6)
    cy(b, 0.011, 0.0, 0.03, m='steel', seg=10)
    cy(b, 0.011, 0.326, 0.354, m='steel', seg=10)
    cy(b, 0.0055, 0.01, 0.34, m='dark_steel', seg=8)   # стержень внутри
    o = b.build()
    out(0.354, parent=o)
    return [o]


def s_chain():
    objs = []
    base = B('s_chain')
    cy(base, 0.022, 0.0, 0.03, m='dark_steel', seg=14, bevel=0.003)
    cy(base, 0.012, 0.03, 0.05, m='steel', seg=12)
    base.torus(0.008, 0.003, (0.0, 0.052, 0.0), (0, 90, 0), 'steel', 12, 6)
    root = base.build()
    objs.append(root)
    parent = root
    n = 7
    step = 0.047
    for i in range(n):
        piv = (0.0, 0.056 + i * step, 0.0)
        j = joint(f'J{i}', piv, parent)
        lb = B(f'link{i}')
        rot = (0, 0 if i % 2 == 0 else 90, 0)
        lb.torus(0.0105, 0.0034, (0.0, 0.056 + i * step + 0.0205 - 0.0, 0.0), rot, 'steel',
                 seg=20, rseg=8, sc=(1, 1.8, 1))
        lo = lb.build()
        rebase(lo, piv, j)
        objs.append(lo)
        parent = j
    ball = B('chain_end')
    y_end = 0.056 + n * step
    cy(ball, 0.014, y_end - 0.004, y_end + 0.02, m='dark_steel', seg=12, bevel=0.002)
    eo = ball.build()
    rebase(eo, (0.0, y_end, 0.0), parent)
    objs.append(eo)
    out(y_end + 0.02, parent=parent)
    return objs


def s_rod():
    b = B('s_rod')
    # пробковая рукоять
    lat(b, [(0.0, 0), (0.0168, 0), (0.017, 0.004), (0.017, 0.1), (0.0145, 0.106), (0.0, 0.106)],
        0.0, m='cork', seg=14)
    lat(b, [(0.0, 0), (0.019, 0), (0.019, 0.006), (0.0, 0.006)], 0.0, m='dark_steel', seg=14)
    # хлыст
    pts = [(0, 0.1, 0), (0, 0.22, 0.002), (0, 0.34, 0.004), (0, 0.46, 0.006), (0, 0.56, 0.008),
           (0, 0.62, 0.01)]
    rad = [0.0125, 0.0105, 0.0085, 0.0065, 0.0048, 0.0035]
    b.tube(pts, 0.01, 'plastic_black', 10, radii=rad)
    for y, z in ((0.16, 0.001), (0.28, 0.003), (0.4, 0.005), (0.52, 0.007)):
        lat(b, [(0.0, 0), (0.0125, 0), (0.0125, 0.012), (0.0, 0.012)], y, z=z, m='red_paint', seg=10)
    # катушка
    b.box((0.016, 0.07, 0.028), (0.0, 0.052, -0.03), m='dark_steel', bevel=0.003)
    b.cyl(0.036, 0.026, (0.0, 0.06, -0.047), (0, 90, 0), 'chrome', 20, bevel=0.002)
    b.cyl(0.027, 0.034, (0.0, 0.06, -0.047), (0, 90, 0), 'dark_steel', 18)
    b.cyl(0.006, 0.05, (0.0, 0.06, -0.047), (0, 90, 0), 'steel', 8)
    b.tube([(0.028, 0.06, -0.047), (0.044, 0.06, -0.047), (0.044, 0.08, -0.047)], 0.003, 'steel', 6)
    b.sph(0.009, (0.044, 0.084, -0.047), 'rubber', 8, 6)
    # леска с кольцами
    for y, z in ((0.19, 0.012), (0.31, 0.012), (0.43, 0.012), (0.54, 0.01), (0.61, 0.007)):
        b.torus(0.0058, 0.0012, (0.0, y, z + 0.004), (90, 0, 0), 'chrome', 14, 6)
        b.box((0.0025, 0.004, 0.012), (0.0, y, z - 0.0), m='steel')
    b.tube([(0, 0.62, 0.011), (0.0, 0.40, 0.022), (0.0, 0.18, 0.03), (0.0, 0.08, -0.03),
            (0.0, 0.06, -0.047)], 0.0008, 'emit_white', 4, caps=False)
    o = b.build(bevel=True)
    out(0.625, z=0.01, parent=o)
    return [o]


def s_pipe():
    b = B('s_pipe')
    cy(b, 0.0215, 0.03, 0.45, m='iron', seg=16)
    cy(b, 0.047, 0.0, 0.03, m='dark_steel', seg=18, bevel=0.003)
    hexbolts_y(b, 0.0, 0.0, 1, 0.0, 0.0)
    for i in range(6):
        a = math.pi / 3 * i
        b.cyl(0.0055, 0.01, (math.cos(a) * 0.035, 0.0275, math.sin(a) * 0.035), YR, 'chrome', 6)
    # муфта
    cy(b, 0.029, 0.2, 0.245, m='steel', seg=16, bevel=0.003)
    cy(b, 0.031, 0.2, 0.208, m='dark_steel', seg=16)
    cy(b, 0.031, 0.237, 0.245, m='dark_steel', seg=16)
    # вентиль сбоку
    b.cyl(0.011, 0.04, (0.036, 0.3, 0.0), (0, 90, 0), 'brass', 10)
    b.torus(0.024, 0.0042, (0.055, 0.3, 0.0), (0, 90, 0), 'red_paint', 22, 8)
    for i in range(4):
        b.cyl(0.0032, 0.046, (0.055, 0.3, 0.0), (0, 0, 0) if False else (i * 45, 0, 0), 'red_paint', 6)
    b.cyl(0.008, 0.01, (0.058, 0.3, 0.0), (0, 90, 0), 'brass', 10)
    # резьба на конце
    for i in range(7):
        cy(b, 0.0235, 0.4 + i * 0.0068, 0.4 + i * 0.0068 + 0.0035, m='dark_steel', seg=16)
    o = b.build()
    out(0.455, parent=o)
    return [o]


def s_cue():
    b = B('s_cue')
    n = 8
    prof = []
    segs = [(0.0, 0.0165), (0.25, 0.0125), (0.32, 0.0105), (0.70, 0.0062)]
    # плавный конус: профиль по y
    def rr(y):
        for (y0, r0), (y1, r1) in zip(segs, segs[1:]):
            if y0 <= y <= y1:
                return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
        return 0.006
    ys = [i * 0.7 / 28 for i in range(29)]
    prof = [(0.0, 0.0)] + [(rr(y), y) for y in ys] + [(0.0, 0.7)]
    lat(b, [(r, t) for (r, t) in prof if t <= 0.3] + [(0.0, 0.3)], 0.0, m='wood_dark', seg=14)
    lat(b, [(0.0, 0.3)] + [(rr(y), y) for y in ys if y >= 0.3] + [(0.0, 0.7)], 0.0, m='cork', seg=14)
    # кольца
    for y in (0.06, 0.09, 0.2):
        lat(b, [(rr(y) + 0.0, 0.0), (rr(y) + 0.0017, 0.0), (rr(y) + 0.0017, 0.01), (rr(y), 0.01)],
            y, m='brass' if y != 0.2 else 'white_paint', seg=14)
    lat(b, [(0.0, 0.0), (0.0114, 0.0), (0.0114, 0.02), (0.0, 0.02)], 0.29, m='brass', seg=14)
    # резиновая нога
    lat(b, [(0.0, 0), (0.0185, 0), (0.0185, 0.012), (0.0165, 0.018), (0.0, 0.018)], 0.0,
        m='rubber', seg=14)
    # наклейка-метка
    lat(b, [(rr(0.14) + 0.0, 0.0), (rr(0.14) + 0.0012, 0.0), (rr(0.14) + 0.0012, 0.05),
            (rr(0.14), 0.05)], 0.14, m='red_paint', seg=14)
    # наконечник
    lat(b, [(0.0, 0), (0.0062, 0), (0.0064, 0.012), (0.0, 0.012)], 0.69, m='white_paint', seg=12)
    b.sph(0.0058, (0.0, 0.704, 0.0), 'blue_paint', 10, 6, (1, 0.8, 1))
    o = b.build()
    out(0.71, parent=o)
    return [o]


# =============================================================== НАКОНЕЧНИКИ

def d_pan():
    b = B('d_pan')
    lat(b, [(0.0, 0), (0.021, 0), (0.021, 0.026), (0.0, 0.026)], 0.0, m='dark_steel', seg=14)
    # ручка
    b.prism_yz([(0.02, -0.014), (0.1, -0.017), (0.1, 0.017), (0.02, 0.014)], 0.012, m='steel', bevel=0.003)
    b.prism_yz([(0.03, -0.0135), (0.09, -0.0165), (0.09, 0.0165), (0.03, 0.0135)], 0.016,
               m='bakelite', bevel=0.005)
    b.torus(0.005, 0.0022, (0.0, 0.0425, 0.0), (0, 90, 0), 'chrome', 10, 6)
    # чаша (ось вдоль X)
    cy_ = 0.225
    lat_x(b, [(0.0, -0.012), (0.105, -0.012), (0.123, -0.002), (0.132, 0.022), (0.1275, 0.025),
              (0.119, 0.008), (0.0, 0.0)], -0.0, y=cy_, m='dark_steel', seg=36)
    lat_x(b, [(0.0, 0.0006), (0.118, 0.0006), (0.1195, 0.003), (0.0, 0.003)], 0.0, y=cy_, m='plastic_black', seg=36)
    # заклёпки
    for z, x in ((0.016, 0.0), (-0.016, 0.0)):
        b.cyl(0.0075, 0.006, (-0.014, 0.1, z), (0, 90, 0), 'chrome', 10)
    # вмятина-царапина (светлая риска) и жир
    b.box((0.002, 0.07, 0.004), (0.004, cy_ + 0.01, 0.04), (0, 0, 25), m='steel')
    o = b.build()
    out(cy_ + 0.13, parent=o)
    return [o]


def d_magnet():
    b = B('d_magnet')
    lat(b, [(0.0, 0), (0.021, 0), (0.021, 0.028), (0.0, 0.028)], 0.0, m='dark_steel', seg=14)
    b.box((0.04, 0.05, 0.03), (0.0, 0.058, 0.0), m='steel', bevel=0.004)
    yc, R, r = 0.125, 0.057, 0.0205
    b.torus(R, r, (0.0, yc, 0.0), (0, 0, 180), 'red_paint', 28, 12, arc=180)
    for sx in (-1, 1):
        x = sx * R
        cy(b, r, yc, 0.205, x=x, m='red_paint', seg=12)
        cy(b, r + 0.0006, 0.205, 0.238, x=x, m='chrome', seg=12, bevel=0.0015)
        cy(b, r + 0.001, 0.2, 0.205, x=x, m='dark_steel', seg=12)
    # лёгкие следы стружки
    for (x, y, z) in ((0.04, 0.236, 0.004), (-0.07, 0.24, -0.006), (0.075, 0.241, 0.0)):
        b.box((0.004, 0.003, 0.002), (x, y, z), (0, 20, 30), m='iron')
    o = b.build()
    out(0.238, parent=o)
    return [o]


def d_clock():
    b = B('d_clock')
    lat(b, [(0.0, 0), (0.02, 0), (0.02, 0.028), (0.0, 0.028)], 0.0, m='dark_steel', seg=12)
    cyc = 0.12
    # корпус
    lat_x(b, [(0.0, -0.034), (0.066, -0.034), (0.077, -0.024), (0.079, 0.0), (0.077, 0.024),
              (0.07, 0.034), (0.0, 0.034)], 0.0, y=cyc, m='chrome', seg=32)
    lat_x(b, [(0.0, 0.0), (0.062, 0.0), (0.062, 0.002), (0.0, 0.002)], 0.0328, y=cyc, m='ceramic', seg=32)
    lat_x(b, [(0.0, 0.0), (0.066, 0.0), (0.066, 0.002), (0.0, 0.002)], 0.0345, y=cyc, m='glass_clear', seg=32)
    for i in range(12):
        a = math.pi * 2 * i / 12
        yy, zz = math.cos(a) * 0.052, math.sin(a) * 0.052
        s = 0.007 if i % 3 == 0 else 0.0045
        b.box((0.002, 0.0025 if i % 3 else 0.004, s), (0.0343, cyc + yy, zz), (-math.degrees(a) + 0, 0, 0),
              m='plastic_black')
    b.box((0.002, 0.003, 0.034), (0.0348, cyc, 0.017), m='plastic_black')
    b.box((0.002, 0.003, 0.046), (0.0352, cyc + 0.012, -0.012), (0, 0, 0), m='red_paint')
    b.box((0.002, 0.04, 0.003), (0.0352, cyc + 0.012, 0.0), m='plastic_black')
    lat_x(b, [(0.0, 0.0), (0.005, 0.0), (0.005, 0.003), (0.0, 0.003)], 0.0348, y=cyc, m='brass', seg=10)
    # звонки
    for sy in (-1, 1):
        b.sph(0.034, (0.0, cyc + sy * 0.037, 0.082), 'brass', 18, 8, (1, 1, 0.7), rot=(0, 0, 0))
        b.cyl(0.004, 0.02, (0.0, cyc + sy * 0.026, 0.07), (sy * -26, 0, 0), 'steel', 6)
        b.sph(0.005, (0.0, cyc + sy * 0.037, 0.113), 'steel', 8, 6)
    b.cyl(0.0035, 0.05, (0.0, cyc, 0.104), (0, 90, 0) if False else (90, 0, 0) if False else (0, 0, 0), 'steel', 6)
    b.box((0.004, 0.014, 0.034), (0.0, cyc, 0.088), m='steel')    # молоточек
    b.sph(0.007, (0.0, cyc + 0.012, 0.104), 'steel', 8, 6)
    # ножки
    for sy in (-1, 1):
        b.cyl(0.0045, 0.03, (0.0, cyc + sy * 0.05, -0.08), (sy * 35, 0, 0), 'steel', 8)
    # заводные ключики на спине
    b.cyl(0.004, 0.02, (-0.044, cyc, 0.0), (0, 90, 0), 'brass', 8)
    b.box((0.003, 0.02, 0.006), (-0.056, cyc, 0.0), m='brass')
    o = b.build()
    out(cyc + 0.085, parent=o)
    return [o]


def d_hammer():
    b = B('d_hammer')
    lat(b, [(0.0, 0), (0.021, 0), (0.021, 0.026), (0.0, 0.026)], 0.0, m='dark_steel', seg=12)
    cy(b, 0.02, 0.02, 0.05, m='steel', seg=12)
    # головка
    b.box((0.11, 0.07, 0.07), (0.0, 0.075, 0.0), m='dark_steel', bevel=0.005)
    for sx in (-1, 1):
        b.box((0.03, 0.082, 0.082), (sx * 0.068, 0.075, 0.0), m='iron', bevel=0.007)
        b.box((0.004, 0.066, 0.066), (sx * 0.085, 0.075, 0.0), m='steel', bevel=0.002)
    b.box((0.116, 0.074, 0.01), (0.0, 0.075, 0.0), m='yellow_paint', bevel=0.002)
    b.box((0.06, 0.02, 0.074), (0.0, 0.075, 0.0), m='rust', bevel=0.002)
    # клин
    b.box((0.014, 0.034, 0.012), (0.0, 0.075, 0.038), m='steel', bevel=0.002)
    # заклёпки
    for sx in (-1, 1):
        for dy in (-0.022, 0.022):
            b.cyl(0.004, 0.006, (sx * 0.0555, 0.075 + dy, 0.0), (0, 90, 0), 'chrome', 8)
    o = b.build()
    out(0.123, parent=o)
    return [o]


def d_fork():
    b = B('d_fork')
    lat(b, [(0.0, 0), (0.02, 0), (0.02, 0.026), (0.0, 0.026)], 0.0, m='dark_steel', seg=12)
    cy(b, 0.011, 0.026, 0.07, m='steel', seg=10, r2=0.014)
    b.prism_xy([(-0.065, 0.065), (-0.065, 0.086), (0.065, 0.086), (0.065, 0.065), (0.02, 0.05),
                (-0.02, 0.05)], 0.007, m='chrome', bevel=0.002)
    for x, L in ((-0.058, 0.25), (0.0, 0.29), (0.058, 0.25)):
        poly = [(x - 0.0075, 0.084), (x + 0.0075, 0.084), (x + 0.0075, L - 0.035), (x, L),
                (x - 0.0075, L - 0.035)]
        b.prism_xy(poly, 0.006, m='chrome', bevel=0.0012)
        b.prism_xy([(x - 0.0033, 0.09), (x + 0.0033, 0.09), (x + 0.0033, L - 0.06),
                    (x - 0.0033, L - 0.06)], 0.0085, m='steel')
    b.box((0.012, 0.014, 0.012), (0.0, 0.06, 0.0), m='brass', bevel=0.002)
    o = b.build()
    out(0.29, parent=o)
    return [o]


def d_plug():
    b = B('d_plug')
    cy(b, 0.0075, 0.0, 0.026, m='chrome', seg=10)
    b.cyl(0.011, 0.01, (0.0, 0.026, 0.0), YR, 'steel', 6)
    # керамика с рёбрами
    prof = [(0.0, 0.0), (0.016, 0.0), (0.0185, 0.004)]
    for i in range(4):
        prof += [(0.0185, 0.01 + i * 0.012), (0.0215, 0.012 + i * 0.012), (0.0215, 0.016 + i * 0.012),
                 (0.0185, 0.018 + i * 0.012)]
    prof += [(0.0185, 0.062), (0.0165, 0.07), (0.0, 0.07)]
    lat(b, prof, 0.03, m='ceramic', seg=18)
    b.cyl(0.0265, 0.028, (0.0, 0.115, 0.0), YR, 'steel', 6, bevel=0.002)
    cy(b, 0.0215, 0.1, 0.105, m='dark_steel', seg=18)
    # резьба
    for i in range(7):
        cy(b, 0.0155, 0.129 + i * 0.0072, 0.129 + i * 0.0072 + 0.0042, m='dark_steel', seg=14)
    cy(b, 0.0082, 0.175, 0.19, m='chrome', seg=10)
    # боковой электрод
    b.tube([(0.0125, 0.168, 0.0), (0.0125, 0.195, 0.0), (0.0, 0.205, 0.0)], 0.0035, 'chrome', 6)
    # разряд
    pts = [(0.0, 0.19, 0.0), (0.004, 0.194, 0.003), (-0.003, 0.198, -0.002), (0.004, 0.2, 0.002),
           (0.0, 0.204, 0.0)]
    b.tube(pts, 0.0011, 'emit_cyan', 4)
    b.sph(0.005, (0.0, 0.197, 0.0), 'emit_cyan', 8, 6, (1.6, 1, 1.6))
    o = b.build()
    out(0.205, parent=o)
    return [o]


def d_saw():
    b = B('d_saw')
    lat(b, [(0.0, 0), (0.021, 0), (0.021, 0.026), (0.0, 0.026)], 0.0, m='dark_steel', seg=12)
    b.box((0.03, 0.05, 0.05), (0.0, 0.045, 0.0), m='yellow_paint', bevel=0.006)
    # полотно
    y0, y1 = 0.065, 0.42
    pts = []
    n = int((y1 - y0) / 0.0095)
    for i in range(n):
        y = y0 + i * (y1 - y0) / n
        zb = -0.03 - 0.0004 * (i / n) * 0 + 0.012 * (i / n)
        pts += [(y, zb), (y + 0.0045, zb - 0.0065), (y + 0.0094, zb)]
    pts += [(y1, 0.0), (y1 - 0.01, 0.012), (y0, 0.042)]
    b.prism_yz(pts, 0.0028, m='steel', bevel=0.0)
    b.prism_yz([(y0, 0.042), (y1 - 0.01, 0.012), (y1 - 0.01, 0.003), (y0, 0.03)], 0.006, m='dark_steel')
    for y in (0.1, 0.16):
        b.cyl(0.0042, 0.007, (0.0, y, 0.014), (0, 90, 0), 'chrome', 8)
    # ржавчина
    b.box((0.0032, 0.06, 0.02), (0.0, 0.26, -0.012), m='rust', bevel=0.0)
    o = b.build()
    out(y1, parent=o)
    return [o]


def d_extinguisher():
    b = B('d_extinguisher')
    lat(b, [(0.0, 0), (0.024, 0), (0.024, 0.016), (0.0, 0.016)], 0.0, m='dark_steel', seg=14)
    prof = [(0.0, 0.0), (0.03, 0.0), (0.048, 0.012), (0.0565, 0.03), (0.0575, 0.05), (0.0575, 0.2),
            (0.05, 0.235), (0.028, 0.252), (0.02, 0.256), (0.0, 0.256)]
    lat(b, prof, 0.016, m='red_paint', seg=24)
    lat(b, [(0.0577, 0), (0.0584, 0), (0.0584, 0.075), (0.0577, 0.075)], 0.1, m='white_paint', seg=24)
    lat(b, [(0.0584, 0), (0.0588, 0), (0.0588, 0.012), (0.0584, 0.012)], 0.14, m='plastic_black', seg=24)
    for dy in (0.045, 0.19):
        lat(b, [(0.0577, 0), (0.0597, 0), (0.0597, 0.008), (0.0577, 0.008)], dy, m='dark_steel', seg=24)
    # вентиль
    b.box((0.042, 0.048, 0.056), (0.0, 0.29, 0.0), m='brass', bevel=0.005)
    b.cyl(0.0125, 0.07, (0.0, 0.272, 0.0), YR, 'brass', 12)
    # манометр
    b.cyl(0.018, 0.01, (0.036, 0.29, 0.0), (0, 90, 0), 'chrome', 16)
    b.cyl(0.0145, 0.004, (0.0415, 0.29, 0.0), (0, 90, 0), 'ceramic', 16)
    b.box((0.002, 0.012, 0.0026), (0.0438, 0.292, 0.004), (0, 0, 35), m='red_paint')
    b.box((0.002, 0.0035, 0.01), (0.0438, 0.283, 0.002), m='emit_green')
    # рычаг
    b.box((0.012, 0.075, 0.006), (0.0, 0.285, 0.033), (0, 0, 0), m='dark_steel', bevel=0.002)
    b.box((0.012, 0.085, 0.006), (0.0, 0.272, 0.052), (-8, 0, 0), m='steel', bevel=0.002)
    b.cyl(0.004, 0.02, (0.0, 0.318, 0.045), (0, 90, 0), 'chrome', 8)
    # сопло
    cy(b, 0.014, 0.314, 0.332, m='rubber', seg=14, bevel=0.0)
    lat(b, [(0.0, 0), (0.0145, 0), (0.019, 0.02), (0.034, 0.064), (0.036, 0.075), (0.0295, 0.075),
            (0.0275, 0.065), (0.0, 0.04)], 0.332, m='plastic_black', seg=20)
    # шланг, прижатый к корпусу
    b.tube([(0.03, 0.30, 0.0), (0.062, 0.3, 0.0), (0.075, 0.2, 0.012), (0.068, 0.1, 0.01),
            (0.06, 0.06, 0.0)], 0.0075, 'rubber', 8)
    o = b.build()
    out(0.405, parent=o)
    return [o]


PARTS = [
    ('h_bikegrip', h_bikegrip), ('h_pot', h_pot), ('h_drill', h_drill), ('h_wrench', h_wrench),
    ('s_mop', s_mop), ('s_spring', s_spring), ('s_chain', s_chain), ('s_rod', s_rod),
    ('s_pipe', s_pipe), ('s_cue', s_cue),
    ('d_pan', d_pan), ('d_magnet', d_magnet), ('d_clock', d_clock), ('d_hammer', d_hammer),
    ('d_fork', d_fork), ('d_plug', d_plug), ('d_saw', d_saw), ('d_extinguisher', d_extinguisher),
]


def build_all(only=None, export=True, sheet=True):
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    allobjs = []
    col, row = 0, 0
    for name, fn in PARTS:
        if only and name not in only:
            continue
        before = set(bpy.context.scene.objects)
        objs = fn()
        newo = [o for o in bpy.context.scene.objects if o not in before]
        meshes = [o for o in newo if o.type == 'MESH']
        paint(meshes, ao_rays=24, ao_dist=0.12, ao_strength=0.9, wear_amount=1.0,
              seed=sum(ord(c) for c in name) % 97, grime_scale=22.0)
        for o in newo:
            if o.type == 'MESH':
                o.name = o.name if name in o.name else f'{name}_{o.name}'
        if export:
            roots = [o for o in newo if o.parent is None]
            export_glb(os.path.join(OUT_DIR, f'{name}.glb'), newo)
        # раскладка для общего превью
        if sheet:
            kind = name[0]
            sel = [n for n, _ in PARTS if (not only or n in only) and n[0] == kind]
            idx = sel.index(name)
            for o in newo:
                if o.parent is None:
                    if SIDE:
                        sp = {'h': 0.3, 's': 0.8, 'd': 0.55}[kind]
                        o.location += Vector((0.0, idx * sp, 0.0))
                    else:
                        o.location += Vector((idx * (0.34 if kind != 's' else 0.22), 0.0, 0.0))
        allobjs += newo
    return allobjs


if __name__ == '__main__':
    only = None
    args = [a for a in sys.argv[1:] if not a.endswith('.png') and a != 'side']
    pngs = [a for a in sys.argv[1:] if a.endswith('.png')]
    if args:
        only = args
    objs = build_all(only)
    if pngs:
        meshes = [o for o in objs if o.type == 'MESH']
        # детали повёрнуты в стойку: лежат вдоль Y, смотрим сбоку-сверху
        res = preview(pngs[0], meshes, angles=((270, 8),) if SIDE else ((0, 68),), size=(1800, 700), samples=24, fov=30)
        print(res)
    save_blend(os.path.join(BLEND_DIR, 'parts.blend'))
