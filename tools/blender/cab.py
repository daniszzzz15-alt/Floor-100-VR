"""Кабина лифта «Этаж −100»: оболочка, двери, пульт выбора этажа, верстак со стойкой для оружия.

Координаты кабины (Blender): центр пола — начало, +Y — к дверям (в Godot это -Z, «вперёд»),
+X — справа (там верстак), -X — слева (там пульт), +Z — вверх.
Салон 2.6 × 2.6 × 2.5 м.
"""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import kit
from kit import *
import mats  # noqa

HW, H = 1.3, 2.5
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'models')
BLEND = os.path.join(os.path.dirname(__file__), '..', '..', 'blender')


# ---------- помощники

def clip_poly(pts, x0, x1):
    def clip(pl, inside, inter):
        out = []
        for i in range(len(pl)):
            a, b = pl[i], pl[(i + 1) % len(pl)]
            ia, ib = inside(a), inside(b)
            if ia:
                out.append(a)
            if ia != ib:
                out.append(inter(a, b))
        return out
    pts = clip(pts, lambda p: p[0] >= x0,
               lambda a, b: (x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0])))
    if len(pts) < 3:
        return []
    pts = clip(pts, lambda p: p[0] <= x1,
               lambda a, b: (x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0])))
    return pts if len(pts) >= 3 else []


def stripe_polys(u0, u1, v0, v1, w):
    h = v1 - v0
    polys = []
    u = u0 - h
    while u < u1:
        poly = [(u, v0), (u + w / 2, v0), (u + w / 2 + h, v1), (u + h, v1)]
        c = clip_poly(poly, u0, u1)
        if c:
            polys.append(c)
        u += w
    return polys


def hazard_wall(b, x0, x1, z0, z1, y, w=0.12, d=0.012):
    b.box((x1 - x0, d, z1 - z0), ((x0 + x1) / 2, y, (z0 + z1) / 2), m='yellow_paint', bevel=0.002)
    for poly in stripe_polys(x0, x1, z0, z1, w):
        b.prism_xz(poly, d + 0.002, y, m='hazard_black')


def hazard_floor(b, x0, x1, y0, y1, z, w=0.12, d=0.012):
    b.box((x1 - x0, y1 - y0, d), ((x0 + x1) / 2, (y0 + y1) / 2, z), m='yellow_paint', bevel=0.002)
    for poly in stripe_polys(x0, x1, y0, y1, w):
        b.prism_xy(poly, d + 0.002, z, m='hazard_black')


def wall_common(b, x0, x1, z0, z1, paint='teal_paint', kick=0.26, ribs=True, panel_w=0.65):
    """Секция стены в каноническом виде: лицо смотрит в +Y, плоскость y=0, толща в -Y."""
    W = x1 - x0
    zc = (z0 + z1) / 2
    b.box((W + 0.02, 0.12, z1 - z0), ((x0 + x1) / 2, -0.06, zc), m='dark_steel')
    kk = min(kick, (z1 - z0) * 0.5)
    if z0 < 0.01:
        b.box((W, 0.03, kk), ((x0 + x1) / 2, 0.015, z0 + kk / 2), m='dark_steel', bevel=0.006)
        zb = z0 + kk
    else:
        zb = z0
    zt = z1 - 0.1 if z1 > 2.4 else z1
    n = max(1, round(W / panel_w))
    pw = W / n
    for i in range(n):
        cx = x0 + pw * (i + 0.5)
        b.box((pw - 0.05, 0.022, zt - zb - 0.04), (cx, 0.011, (zb + zt) / 2), m=paint, bevel=0.007)
        hh = zt - zb
        if hh > 1.2:
            b.box((pw - 0.22, 0.012, hh * 0.36), (cx, 0.028, zb + hh * 0.24), m=paint, bevel=0.005)
            b.box((pw - 0.22, 0.012, hh * 0.3), (cx, 0.028, zb + hh * 0.78), m=paint, bevel=0.005)
    if ribs:
        for i in range(n + 1):
            x = x0 + pw * i
            b.box((0.05, 0.04, zt - zb), (x, 0.02, (zb + zt) / 2), m='steel', bevel=0.006)
            k = max(1, int((zt - zb) / 0.24))
            for j in range(k):
                z = zb + 0.12 + j * 0.24
                if z < zt - 0.05:
                    b.cyl(0.0085, 0.008, (x, 0.044, z), (90, 0, 0), 'chrome', 6)
    if z1 > 2.4:
        b.box((W, 0.05, 0.1), ((x0 + x1) / 2, 0.025, z1 - 0.05), m='dark_steel', bevel=0.008)
    if z1 - z0 > 2.0:
        b.box((W, 0.045, 0.07), ((x0 + x1) / 2, 0.0225, 1.32), m='dark_steel', bevel=0.006)


def handrail(b, x0, x1, z=0.92, y=0.095, r=0.018):
    b.tube([(x0 + 0.1, y, z), (x1 - 0.1, y, z)], r, 'chrome', 10)
    n = max(2, int((x1 - x0) / 0.65))
    for i in range(n + 1):
        x = x0 + 0.25 + i * (x1 - x0 - 0.5) / n
        b.tube([(x, 0.04, z), (x, y, z)], 0.0095, 'steel', 8)
        b.cyl(0.02, 0.01, (x, 0.047, z), (90, 0, 0), 'dark_steel', 10)


def vent(b, x, z, w=0.7, h=0.34, y=0.0):
    b.box((w, 0.05, h), (x, y + 0.025, z), m='dark_steel', bevel=0.006)
    n = int(h / 0.04)
    for i in range(n):
        b.box((w - 0.08, 0.02, 0.014), (x, y + 0.045, z - h / 2 + 0.035 + i * 0.04), (-18, 0, 0),
              m='iron', bevel=0.002)


def pipe_v(b, x, y, z0, z1, r, m, brackets=3):
    b.cyl(r, z1 - z0, (x, y, (z0 + z1) / 2), (0, 0, 0), m, 14)
    for i in range(brackets):
        z = z0 + (z1 - z0) * (i + 0.5) / brackets
        b.box((r * 2.6, y + 0.02, 0.04), (x, (y + 0.02) / 2 - 0.0, z), m='dark_steel', bevel=0.004)
        b.cyl(r * 1.25, 0.03, (x, y, z), (0, 0, 0), 'steel', 14)


def valve_wheel(b, x, y, z, r=0.05, m='red_paint'):
    b.cyl(0.012, 0.05, (x, y, z), (90, 0, 0), 'brass', 10)
    b.torus(r, 0.0065, (x, y + 0.03, z), (90, 0, 0), m, 22, 8)
    for i in range(4):
        b.cyl(0.0045, r * 2 - 0.004, (x, y + 0.03, z), (90, 0, i * 45 + 0), m, 6)
    b.cyl(0.015, 0.012, (x, y + 0.034, z), (90, 0, 0), 'brass', 10)


def rusty_patch(b, x, z, w, h, y=0.0, d=0.004):
    b.box((w, d, h), (x, y + 0.03, z), m='rust', bevel=0.001)


# ---------- стены

def wall_back(b):
    n0 = b.group_start()
    wall_common(b, -HW, HW, 0.0, H)
    handrail(b, -HW, HW)
    # шкаф с пожарным топором
    b.box((0.62, 0.13, 0.95), (-0.35, 0.085, 1.5), m='red_paint', bevel=0.008)
    b.box((0.5, 0.02, 0.83), (-0.35, 0.155, 1.5), m='dark_steel')
    b.box((0.5, 0.006, 0.83), (-0.35, 0.168, 1.5), m='glass_clear')
    b.cyl(0.012, 0.62, (-0.35, 0.115, 1.5), (0, 0, 0), 'wood', 10)
    b.prism_xz([(-0.28, 1.72), (-0.16, 1.74), (-0.18, 1.86), (-0.3, 1.86)], 0.012, 0.115, m='red_paint')
    b.prism_xz([(-0.42, 1.7), (-0.53, 1.64), (-0.53, 1.78), (-0.42, 1.8)], 0.012, 0.115, m='steel')
    b.box((0.34, 0.012, 0.06), (-0.35, 0.145, 1.9), m='white_paint')
    b.box((0.3, 0.006, 0.018), (-0.35, 0.153, 1.9), m='plastic_black')
    # табличка
    b.box((0.58, 0.014, 0.4), (0.45, 0.03, 1.55), m='white_paint', bevel=0.004)
    for i, wv in enumerate((0.46, 0.4, 0.44, 0.3)):
        b.box((wv, 0.006, 0.026), (0.45 - (0.46 - wv) / 2, 0.04, 1.68 - i * 0.065), m='plastic_black')
    b.box((0.12, 0.007, 0.07), (0.66, 0.04, 1.4), m='red_paint')
    # вентиляция
    vent(b, 0.65, 2.1, 0.8, 0.36)
    # трубы
    pipe_v(b, -1.1, 0.07, 0.0, H, 0.035, 'copper', 4)
    pipe_v(b, -0.98, 0.06, 0.0, H, 0.05, 'iron', 3)
    valve_wheel(b, -0.98, 0.09, 1.25, 0.05)
    # блок предохранителей
    b.box((0.4, 0.12, 0.52), (0.93, 0.08, 1.22), m='grey_paint', bevel=0.008)
    b.box((0.34, 0.01, 0.44), (0.93, 0.145, 1.22), m='dark_steel', bevel=0.003)
    for i, mm in enumerate(('emit_green', 'emit_yellow', 'emit_red')):
        b.cyl(0.0085, 0.006, (0.83 + i * 0.1, 0.152, 1.37), (90, 0, 0), mm, 10)
    for i in range(3):
        b.box((0.07, 0.014, 0.1), (0.83 + i * 0.1, 0.152, 1.2), m='plastic_black', bevel=0.003)
        b.box((0.03, 0.02, 0.05), (0.83 + i * 0.1, 0.16, 1.2 + (0.02 if i != 1 else -0.02)), m='red_paint')
    # пятна ржавчины и потёки
    rusty_patch(b, 0.1, 0.5, 0.5, 0.18)
    rusty_patch(b, -0.7, 0.9, 0.12, 0.5)
    rusty_patch(b, 1.0, 0.45, 0.3, 0.14)
    b.group_xform(n0, (0, -HW, 0), 0)


def wall_left(b):
    """Стена с пультом выбора этажа."""
    n0 = b.group_start()
    wall_common(b, -HW, HW, 0.0, H, paint='teal_paint')
    # экран над пультом
    b.box((1.3, 0.09, 0.75), (0.0, 0.07, 1.95), m='dark_steel', bevel=0.01)
    b.box((1.18, 0.012, 0.64), (0.0, 0.118, 1.95), m='screen_dark')
    for sx in (-0.6, 0.6):
        for sz in (1.62, 2.28):
            b.cyl(0.011, 0.008, (sx, 0.118, sz), (90, 0, 0), 'chrome', 6)
    # корпус пульта
    b.box((1.8, 0.42, 0.9), (0.0, 0.21, 0.45), m='dark_steel', bevel=0.008)
    b.box((1.76, 0.02, 0.82), (0.0, 0.43, 0.45), m='grey_paint', bevel=0.005)
    # наклонная панель
    b.box((1.8, 0.6, 0.07), (0.0, 0.28, 1.08), (-30, 0, 0), m='grey_paint', bevel=0.008)
    b.box((1.8, 0.04, 0.2), (0.0, 0.07, 1.34), m='dark_steel', bevel=0.006)
    # рамки под кнопки
    ang = math.radians(-30)
    v = Vector((0, math.cos(ang), math.sin(ang)))       # вдоль панели к игроку
    nrm = Vector((0, -math.sin(ang), math.cos(ang)))
    cen = Vector((0, 0.28, 1.08))
    for i, x in enumerate((-0.55, 0.0, 0.55)):
        p = cen + Vector((x, 0, 0)) + v * 0.05 + nrm * 0.036
        b.cyl(0.1, 0.02, tuple(p), (-30, 0, 0), 'dark_steel', 20, bevel=0.003)
        b.cyl(0.105, 0.006, tuple(p + nrm * 0.011), (-30, 0, 0), 'steel', 20)
        # подпись-табличка
        pl = p + v * 0.15 + nrm * 0.004
        b.box((0.28, 0.07, 0.006), tuple(pl), (-30, 0, 0), m='white_paint', bevel=0.001)
        b.box((0.22, 0.016, 0.004), tuple(pl + nrm * 0.004), (-30, 0, 0), m='plastic_black')
    # мелкие индикаторы по верхнему краю
    for i in range(7):
        x = -0.78 + i * 0.26
        p = cen + Vector((x, 0, 0)) - v * 0.2 + nrm * 0.036
        mm = ('emit_green', 'emit_yellow', 'emit_red', 'emit_cyan', 'emit_green', 'emit_orange', 'emit_blue')[i]
        b.cyl(0.011, 0.01, tuple(p), (-30, 0, 0), mm, 10)
    # рубильник
    p = cen + Vector((0.78, 0, 0)) + v * 0.12 + nrm * 0.036
    b.box((0.07, 0.1, 0.02), tuple(p), (-30, 0, 0), m='dark_steel', bevel=0.003)
    b.cyl(0.008, 0.1, tuple(p + nrm * 0.05), (-30 + 25, 0, 0), 'steel', 8)
    b.sph(0.02, tuple(p + nrm * 0.1 + v * 0.02), 'red_paint', 10, 8)
    # потёртости
    rusty_patch(b, -0.9, 0.6, 0.3, 0.14, y=0.42)
    # ограждение
    handrail(b, -HW, -0.95)
    handrail(b, 0.95, HW)
    b.group_xform(n0, (-HW, 0, 0), -90)


def wall_right(b):
    """Стена с верстаком. Верстак идёт вдоль стены; ось X канонического вида — это мировой Y."""
    n0 = b.group_start()
    wall_common(b, -HW, HW, 0.0, H, paint='teal_paint')
    # доска с инструментами
    b.box((2.0, 0.03, 1.1), (-0.0, 0.05, 1.75), m='grey_paint', bevel=0.008)
    for i in range(10):
        for j in range(5):
            b.cyl(0.0065, 0.006, (-0.9 + i * 0.2, 0.066, 1.35 + j * 0.2), (90, 0, 0), 'dark_steel', 6)
    # силуэты инструментов
    def hook(x, z):
        b.cyl(0.004, 0.06, (x, 0.09, z), (90, 0, 0), 'steel', 6)
    # молоток
    hook(-0.82, 2.0); hook(-0.82, 1.7)
    b.cyl(0.012, 0.42, (-0.82, 0.12, 1.84), (0, 0, 0), 'wood', 8)
    b.box((0.1, 0.03, 0.045), (-0.82, 0.12, 2.05), m='dark_steel', bevel=0.005)
    # разводные ключи
    for k, x in enumerate((-0.45, -0.3)):
        b.box((0.035, 0.01, 0.38 - 0.06 * k), (x, 0.11, 1.86), m='steel', bevel=0.003)
        b.box((0.06, 0.012, 0.05), (x, 0.11, 2.07 - 0.06 * k), m='steel', bevel=0.003)
    # мотки: изолента и провода
    b.torus(0.04, 0.012, (0.0, 0.1, 1.95), (90, 0, 0), 'rubber_red', 20, 8)
    b.torus(0.04, 0.012, (0.1, 0.1, 1.95), (90, 0, 0), 'tape', 20, 8)
    b.torus(0.05, 0.018, (0.42, 0.11, 1.9), (90, 0, 0), 'copper', 20, 8)
    # ножовка на крючках
    b.prism_xz([(0.58, 2.02), (1.0, 2.02), (1.0, 2.1), (0.58, 2.1)], 0.01, 0.11, m='steel')
    b.box((0.12, 0.03, 0.1), (0.52, 0.11, 2.06), m='yellow_paint', bevel=0.005)
    # настольная лампа на гибкой ноге
    b.tube([(-0.55, 0.2, 1.0), (-0.55, 0.26, 1.35), (-0.5, 0.34, 1.65), (-0.38, 0.4, 1.82)], 0.012, 'chrome', 8)
    b.cyl(0.06, 0.08, (-0.38, 0.44, 1.78), (-35, 0, 0), 'orange_paint', 18, r2=0.03)
    b.sph(0.02, (-0.38, 0.47, 1.74), 'emit_white', 10, 8)

    # ----- верстак (канонически: вдоль X, глубина по +Y от стены)
    bx0, bx1, bd, bz = -1.0, 1.0, 0.72, 0.95
    cx = (bx0 + bx1) / 2
    # ножки
    for (x, y) in ((bx0 + 0.05, 0.08), (bx1 - 0.05, 0.08), (bx0 + 0.05, bd - 0.05), (bx1 - 0.05, bd - 0.05)):
        b.box((0.08, 0.08, bz - 0.04), (x, y, (bz - 0.04) / 2 + 0.0), m='steel', bevel=0.006)
        b.box((0.11, 0.11, 0.03), (x, y, 0.015), m='dark_steel', bevel=0.004)
    # рамы
    for z in (0.15, 0.55):
        b.box((bx1 - bx0 - 0.1, 0.05, 0.05), (cx, bd - 0.05, z), m='steel', bevel=0.004)
        b.box((bx1 - bx0 - 0.1, 0.05, 0.05), (cx, 0.08, z), m='steel', bevel=0.004)
        b.box((0.05, bd - 0.12, 0.05), (bx0 + 0.05, bd / 2 + 0.0, z), m='steel', bevel=0.004)
        b.box((0.05, bd - 0.12, 0.05), (bx1 - 0.05, bd / 2, z), m='steel', bevel=0.004)
    b.box((bx1 - bx0 - 0.1, bd - 0.1, 0.03), (cx, bd / 2, 0.55), m='wood_dark', bevel=0.004)  # полка
    # ящики под столом
    b.box((0.5, 0.42, 0.3), (-0.55, 0.36, 0.7), m='olive_paint', bevel=0.008)
    b.box((0.44, 0.02, 0.04), (-0.55, 0.575, 0.76), m='dark_steel')
    b.box((0.5, 0.34, 0.2), (0.15, 0.35, 0.18), m='wood', bevel=0.008)
    b.cyl(0.11, 0.3, (0.65, 0.35, 0.18), (0, 0, 0), 'orange_paint', 16, bevel=0.004)  # бочка
    b.box((0.28, 0.1, 0.34), (0.95, 0.32, 0.25), m='orange_paint', bevel=0.01)       # канистра
    b.box((0.08, 0.05, 0.05), (0.95, 0.32, 0.44), m='dark_steel', bevel=0.005)
    # столешница
    for i in range(6):
        y = 0.06 + i * (bd - 0.04) / 6 + (bd - 0.04) / 12
        b.box((bx1 - bx0, (bd - 0.04) / 6 - 0.006, 0.05), (cx, y, bz - 0.025), m='wood', bevel=0.004)
    b.box((bx1 - bx0 + 0.04, 0.035, 0.06), (cx, bd + 0.0, bz - 0.03), m='dark_steel', bevel=0.005)
    b.box((bx1 - bx0 + 0.04, 0.04, 0.12), (cx, 0.03, bz + 0.03), m='dark_steel', bevel=0.005)  # борт у стены
    for i in range(3):
        b.box((0.04, bd - 0.05, 0.062), (bx0 + 0.02 + i * 0.99, bd / 2 + 0.01, bz - 0.03), m='dark_steel', bevel=0.004)
    # следы: пятна масла
    b.box((0.2, 0.15, 0.002), (-0.2, 0.5, bz + 0.001), (0, 0, 20), m='hazard_black')
    b.box((0.12, 0.1, 0.002), (0.7, 0.2, bz + 0.001), (0, 0, -10), m='hazard_black')
    # тиски
    b.box((0.18, 0.14, 0.09), (-0.88, 0.5, bz + 0.045), m='dark_steel', bevel=0.008)
    b.box((0.2, 0.05, 0.06), (-0.88, 0.60, bz + 0.1), m='steel', bevel=0.005)
    b.box((0.2, 0.05, 0.05), (-0.88, 0.40, bz + 0.095), m='steel', bevel=0.005)
    b.cyl(0.008, 0.2, (-0.88, 0.62, bz + 0.07), (0, 0, 0) if False else (90, 0, 0), 'chrome', 8)
    b.tube([(-0.99, 0.66, bz + 0.07), (-0.77, 0.66, bz + 0.07)], 0.008, 'chrome', 6)
    # пять гнёзд: три дока (рукоять, середина, наконечник) + лоток
    for x in (-0.5, -0.12, 0.26):
        b.cyl(0.085, 0.03, (x, 0.34, bz + 0.015), (0, 0, 0), 'dark_steel', 24, bevel=0.004)
        b.cyl(0.058, 0.04, (x, 0.34, bz + 0.03), (0, 0, 0), 'iron', 24, bevel=0.003)
        b.cyl(0.034, 0.05, (x, 0.34, bz + 0.035), (0, 0, 0), 'rubber', 18)
        for k in range(3):
            a = math.radians(120 * k + 30)
            b.box((0.02, 0.012, 0.06), (x + math.cos(a) * 0.07, 0.34 + math.sin(a) * 0.07, bz + 0.07),
                  (0, 0, math.degrees(a)), m='steel', bevel=0.002)
    # лоток для деталей (у двери)
    tx, ty = 0.74, 0.37
    b.box((0.36, 0.5, 0.018), (tx, ty, bz + 0.009), m='dark_steel', bevel=0.003)
    for (w, d, ox, oy) in ((0.36, 0.02, 0, 0.24), (0.36, 0.02, 0, -0.24), (0.02, 0.5, 0.17, 0), (0.02, 0.5, -0.17, 0)):
        b.box((w, d, 0.05), (tx + ox, ty + oy, bz + 0.035), m='yellow_paint', bevel=0.004)
    # стойка-кронштейны под оружие (над верстаком)
    for x in (-0.65, 0.45):
        b.box((0.05, 0.1, 0.05), (x, 0.06, 1.38), m='dark_steel', bevel=0.004)
        b.prism_yz([(0.1, 0.0), (0.3, 0.0), (0.3, 0.07), (0.25, 0.09), (0.2, 0.05), (0.15, 0.05), (0.1, 0.09)],
                   0.045, x=x, m='steel', bevel=0.003) if False else None
        b.box((0.05, 0.03, 0.12), (x, 0.17, 1.36), m='steel', bevel=0.004)
        b.box((0.05, 0.2, 0.03), (x, 0.17, 1.3), m='steel', bevel=0.004)
        b.box((0.05, 0.03, 0.12), (x, 0.28, 1.36), m='steel', bevel=0.004)
    # экранчик характеристик
    b.box((0.62, 0.08, 0.38), (-0.05, 0.1, 1.68), (-12, 0, 0), m='dark_steel', bevel=0.008)
    b.box((0.54, 0.01, 0.3), (-0.05, 0.145, 1.68), (-12, 0, 0), m='screen_green')
    # кнопка сборки сидит в наклонной коробке
    b.box((0.34, 0.26, 0.12), (0.62, 0.62, bz + 0.06), m='grey_paint', bevel=0.007) if False else None
    b.group_xform(n0, (HW, 0, 0), 90)


def wall_front(b):
    n0 = b.group_start()
    for (x0, x1) in ((-HW, -0.72), (0.72, HW)):
        wall_common(b, x0, x1, 0.0, 2.1, paint='teal_paint', panel_w=0.58, ribs=False)
    # притолока над дверью
    wall_common(b, -HW, HW, 2.1, H, paint='teal_paint', ribs=True)
    # дверная рама
    for x in (-0.745, 0.745):
        b.box((0.07, 0.1, 2.12), (x, 0.045, 1.06), m='dark_steel', bevel=0.006)
    b.box((1.56, 0.1, 0.08), (0.0, 0.045, 2.1), m='dark_steel', bevel=0.006)
    # порог с направляющей
    b.box((1.5, 0.12, 0.035), (0.0, 0.06, 0.0175), m='steel', bevel=0.004)
    b.box((1.46, 0.01, 0.018), (0.0, 0.103, 0.04), m='iron')
    # табло этажа
    b.box((0.86, 0.06, 0.3), (0.0, 0.06, 2.32), m='dark_steel', bevel=0.008)
    b.box((0.78, 0.01, 0.22), (0.0, 0.094, 2.32), m='screen_dark')
    # стрелки и лампы по краям
    for sx in (-0.56, 0.56):
        b.cyl(0.04, 0.02, (sx, 0.07, 2.32), (90, 0, 0), 'dark_steel', 16, bevel=0.002)
        b.cyl(0.032, 0.01, (sx, 0.083, 2.32), (90, 0, 0), 'amber_dummy' if False else 'glass_amber', 16)
    # сигнальный маячок
    # гофры по бокам
    hazard_wall(b, -HW + 0.02, -0.78, 0.0, 0.2, 0.02)
    hazard_wall(b, 0.78, HW - 0.02, 0.0, 0.2, 0.02)
    handrail(b, -HW, -0.8)
    handrail(b, 0.8, HW)
    b.group_xform(n0, (0, HW, 0), 180)


def floor_ceiling(b):
    b.box((2.82, 2.82, 0.14), (0, 0, -0.07), m='dark_steel')
    for i in range(5):
        for j in range(5):
            x, y = -1.04 + i * 0.52, -1.04 + j * 0.52
            m = 'floor_a' if (i + j) % 2 == 0 else 'floor_b'
            b.box((0.5, 0.5, 0.016), (x, y, 0.008), m=m, bevel=0.004)
            for a in range(3):
                for c in range(3):
                    b.box((0.12, 0.018, 0.005), (x - 0.14 + a * 0.14, y - 0.14 + c * 0.14, 0.0185),
                          (0, 0, 45 if (a + c) % 2 else -45), m=m)
    # порог-полоса безопасности
    hazard_floor(b, -0.72, 0.72, 1.0, 1.26, 0.0185)
    b.box((1.5, 0.03, 0.01), (0, 0.99, 0.02), m='steel')
    # дренажная решётка
    b.box((0.5, 0.5, 0.01), (0, 0, 0.021), m='plastic_black') if False else None
    # потолок
    b.box((2.82, 2.82, 0.14), (0, 0, H + 0.07), m='dark_steel')
    for i in range(3):
        for j in range(3):
            x, y = -0.86 + i * 0.86, -0.86 + j * 0.86
            b.box((0.8, 0.8, 0.02), (x, y, H - 0.01), m='grey_paint', bevel=0.006)
    for i in range(4):
        b.box((0.04, 2.6, 0.03), (-1.29 + i * 0.86, 0, H - 0.015), m='steel', bevel=0.004)
        b.box((2.6, 0.04, 0.03), (0, -1.29 + i * 0.86, H - 0.015), m='steel', bevel=0.004)
    # плафон
    b.box((1.3, 0.62, 0.05), (0, 0, H - 0.025), m='dark_steel', bevel=0.007)
    # люк (рамка)
    b.box((0.86, 0.86, 0.04), (0.0, -0.86, H - 0.02), m='dark_steel', bevel=0.006)
    # камера и динамик
    b.sph(0.07, (-1.1, 1.0, H - 0.05), 'dark_steel', 14, 8, (1, 1, 0.7))
    b.sph(0.03, (-1.1, 1.06, H - 0.07), 'emit_red', 8, 6)
    b.cyl(0.11, 0.03, (1.05, -0.45, H - 0.015), (0, 0, 0), 'iron', 18, bevel=0.003)
    for k in range(3):
        b.torus(0.03 + k * 0.028, 0.004, (1.05, -0.45, H - 0.032), (0, 0, 0), 'dark_steel', 16, 5)
    # трубы по углам потолка
    b.tube([(-1.2, -1.2, H - 0.06), (-1.2, 0.6, H - 0.06)], 0.025, 'copper', 10)
    b.tube([(1.2, -1.2, H - 0.06), (1.2, 0.2, H - 0.06)], 0.03, 'iron', 10)


def make_doors():
    objs = []
    for name, cx in (('DoorL', -0.37), ('DoorR', 0.37)):
        b = B(name)
        sgn = -1 if cx < 0 else 1
        b.box((0.76, 0.07, 2.1), (0, 0, 0), m='dark_steel', bevel=0.004)
        b.box((0.68, 0.075, 1.98), (0, 0.003, 0.0), m='steel', bevel=0.006)
        b.box((0.62, 0.08, 0.88), (0, 0.004, 0.62), m='grey_paint', bevel=0.006)
        b.box((0.62, 0.08, 0.7), (0, 0.004, -0.56), m='grey_paint', bevel=0.006)
        b.box((0.62, 0.08, 0.2), (0, 0.004, 0.02), m='grey_paint', bevel=0.004) if False else None
        # окно-иллюминатор
        b.torus(0.12, 0.018, (0, 0.044, 0.55), (90, 0, 0), 'dark_steel', 26, 8)
        b.cyl(0.12, 0.012, (0, 0.04, 0.55), (90, 0, 0), 'glass_clear', 26)
        # полоса опасности внизу
        for poly in stripe_polys(-0.3, 0.3, -1.02, -0.72, 0.12):
            b.prism_xz(poly, 0.082, 0.004, m='hazard_black')
        b.box((0.6, 0.08, 0.04), (0, 0.004, -0.72), m='yellow_paint', bevel=0.002) if False else None
        # ручка/упор
        b.box((0.03, 0.04, 0.4), (-sgn * 0.3, 0.06, 0.0), m='chrome', bevel=0.006)
        # заклёпки
        for k in range(9):
            for sx in (-0.33, 0.33):
                b.cyl(0.0085, 0.008, (sx, 0.04, -0.95 + k * 0.23), (90, 0, 0), 'chrome', 6)
        o = b.build()
        o.location = (cx, HW - 0.09, 1.05)
        objs.append(o)
    return objs


def make_button(name, loc, rot, mat, r=0.075, h=0.05):
    b = B(name)
    b.cyl(r, h, (0, 0, h / 2), (0, 0, 0), mat, 22, bevel=0.004)
    b.cyl(r * 0.8, 0.01, (0, 0, h + 0.003), (0, 0, 0), mat, 22)
    o = b.build()
    o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


def make_glow_ring(name, loc, mat, r=0.095):
    b = B(name)
    b.torus(r, 0.007, (0, 0, 0), (0, 0, 0), mat, 32, 6)
    o = b.build()
    o.location = loc
    return o


def canon_to_world(kind, p):
    x, y, z = p
    if kind == 'right':
        return (-y + HW, x, z)
    if kind == 'left':
        return (y - HW, -x, z)
    if kind == 'back':
        return (x, y - HW, z)
    return (-x, -y + HW, z)


def make_hatch():
    b = B('RoofHatch')
    b.box((0.8, 0.8, 0.035), (0, 0, 0), m='steel', bevel=0.006)
    b.box((0.7, 0.7, 0.012), (0, 0, -0.02), m='dark_steel', bevel=0.004)
    b.box((0.4, 0.04, 0.03), (0, 0.3, -0.03), m='yellow_paint', bevel=0.005)
    for sx in (-0.34, 0.34):
        for sy in (-0.34, 0.34):
            b.cyl(0.015, 0.01, (sx, sy, -0.02), (0, 0, 0), 'chrome', 8)
    for k in range(5):
        b.box((0.012, 0.6, 0.012), (-0.2 + k * 0.1, 0, -0.04), (0, 0, 0), m='iron')
    o = b.build()
    o.location = (0.0, -0.86, H - 0.02)
    return o


def make_lamp():
    b = B('CeilLamp')
    b.box((1.1, 0.46, 0.012), (0, 0, 0), m='emit_white')
    o = b.build(bevel=False)
    o.location = (0, 0, H - 0.052)
    return o


def build_cab(ao_rays=18):
    reset()
    shell = B('CabShell')
    floor_ceiling(shell)
    wall_back(shell)
    wall_left(shell)
    wall_right(shell)
    wall_front(shell)
    sh = shell.build()
    subdivide_long(sh, 0.34)
    objs = [sh]
    objs += make_doors()
    objs.append(make_hatch())
    objs.append(make_lamp())
    # кнопки пульта
    ang = math.radians(-30)
    v = Vector((0, math.cos(ang), math.sin(ang)))
    nrm = Vector((0, -math.sin(ang), math.cos(ang)))
    cen = Vector((0, 0.28, 1.08))
    btn_mats = ('emit_green', 'emit_orange', 'emit_red')
    for i, x in enumerate((-0.55, 0.0, 0.55)):
        p = cen + Vector((x, 0, 0)) + v * 0.05 + nrm * 0.044
        w = canon_to_world('left', tuple(p))
        objs.append(make_button(f'BtnFloor{i}', w, (-30, 0, -90), btn_mats[i], r=0.075))
    # кнопка сборки: на верстаке, у лотка
    bpos = canon_to_world('right', (0.45, 0.62, 0.95))
    bb = B('BtnAssembleBase')
    bb.cyl(0.11, 0.05, (0, 0, 0.025), (0, 0, 0), 'dark_steel', 24, bevel=0.004)
    bb.cyl(0.095, 0.02, (0, 0, 0.06), (0, 0, 0), 'yellow_paint', 24, bevel=0.003)
    bbo = bb.build()
    bbo.location = bpos
    objs.append(bbo)
    objs.append(make_button('BtnAssemble', (bpos[0], bpos[1], bpos[2] + 0.07), (0, 0, 0), 'emit_green', r=0.075, h=0.045))
    # кольца-подсветка доков
    ring_mats = ('emit_orange', 'emit_cyan', 'emit_purple')
    for i, x in enumerate((-0.5, -0.12, 0.26)):
        w = canon_to_world('right', (x, 0.34, 0.95 + 0.032))
        objs.append(make_glow_ring(f'DockRing{i}', w, ring_mats[i], r=0.092))
    # якорные пустышки (положения для игры)
    def anchor(name, loc):
        o = bpy.data.objects.new(name, None)
        o.empty_display_type = 'PLAIN_AXES'
        o.location = loc
        bpy.context.scene.collection.objects.link(o)
        return o
    anchors = []
    for i, x in enumerate((-0.5, -0.12, 0.26)):
        anchors.append(anchor(f'DockPos{i}', canon_to_world('right', (x, 0.34, 0.95 + 0.06))))
    anchors.append(anchor('TrayPos', canon_to_world('right', (0.74, 0.37, 0.95 + 0.06))))
    anchors.append(anchor('RackA', canon_to_world('right', (-0.65, 0.2, 1.36))))
    anchors.append(anchor('RackB', canon_to_world('right', (0.45, 0.2, 1.36))))
    anchors.append(anchor('ScreenBench', canon_to_world('right', (-0.05, 0.152, 1.68))))
    anchors.append(anchor('ScreenFloor', canon_to_world('left', (0.0, 0.126, 1.95))))
    anchors.append(anchor('ScreenDoor', canon_to_world('front', (0.0, 0.1, 2.32))))
    anchors.append(anchor('LightMain', (0, 0, H - 0.15)))
    anchors.append(anchor('LightBench', canon_to_world('right', (-0.1, 0.45, 1.6))))
    anchors.append(anchor('LightConsole', canon_to_world('left', (0, 0.4, 1.6))))
    anchors.append(anchor('FloorSpawn', (0, 0, 0)))
    anchors.append(anchor('LabelFloor', canon_to_world('left', (0.0, 0.2, 2.45))))
    meshes = [o for o in objs if o.type == 'MESH']
    # цвета вершин: один общий BVH для правильного затенения между деталями
    emis = [o for o in meshes if o.name in ('CeilLamp',)]
    paint([o for o in meshes if o not in emis], ao_rays=ao_rays, ao_dist=0.9, ao_strength=0.8,
          wear_amount=1.0, seed=7, grime_scale=3.0, ground_dark=0.2)
    paint(emis)
    return objs + anchors


if __name__ == '__main__':
    objs = build_cab(ao_rays=int(os.environ.get('AO', '18')))
    export_glb(os.path.join(OUT, 'cab.glb'), objs)
    save_blend(os.path.join(BLEND, 'cab.blend'))
    meshes = [o for o in objs if o.type == 'MESH']
    print('tris', sum(len(o.data.polygons) for o in meshes))
    pngs = [a for a in sys.argv[1:] if a.endswith('.png')]
    if pngs:
        res = preview(pngs[0], meshes, cams=[((-0.2, -1.0, 1.65), (0.9, 0.3, 1.0), 85),
                                             ((0.0, -0.9, 1.6), (-1.3, 0.1, 1.2), 85),
                                             ((0.0, 0.2, 1.6), (0.3, -1.3, 1.1), 85),
                                             ((0.0, -0.4, 1.6), (0.0, 1.3, 1.1), 80)],
                      size=(720, 540), samples=16,
                      lights=[((0, 0, 2.3), 1800, (1.0, 0.92, 0.8)), ((1.0, 0.2, 1.8), 250, (1.0, 0.8, 0.6)),
                              ((-1.0, 0.0, 1.8), 250, (0.7, 0.9, 1.0))], bg=(0.35, 0.37, 0.4))
        print(res)
