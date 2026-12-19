"""Враги «Этажа −100»: Шестерёнка, Сварщик, Жужжик, Кувалда, Двойник.

Каждый робот — иерархия узлов с суставами (Wheel, Head, ArmL ...), которые Godot вращает кодом.
Робот смотрит в +Y. Начало координат — на земле под центром (Жужжик — центр корпуса).
"""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import kit
from kit import *
import mats  # noqa
from robolib import *

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'models', 'enemies')
BLEND = os.path.join(os.path.dirname(__file__), '..', '..', 'blender')


def spawn(nm):
    return kit.B(nm)


# ============================================================ ШЕСТЕРЁНКА
def gearling():
    root = root_empty('Gearling')
    parts = []
    b = B('Body')
    # вилка колеса
    for sx in (-1, 1):
        b.box((0.035, 0.3, 0.36), (sx * 0.118, 0.0, 0.31), m='dark_steel', bevel=0.007)
        b.cyl(0.05, 0.04, (sx * 0.138, 0.0, 0.26), (0, 90, 0), 'steel', 14, bevel=0.003)
    b.cyl(0.03, 0.34, (0, 0, 0.26), (0, 90, 0), 'chrome', 12)
    # шасси
    b.cyl(0.17, 0.26, (0, 0, 0.52), (0, 0, 0), 'brass', 22, r2=0.15, bevel=0.006)
    b.cyl(0.185, 0.05, (0, 0, 0.395), (0, 0, 0), 'dark_steel', 22, bevel=0.004)
    b.cyl(0.165, 0.035, (0, 0, 0.62), (0, 0, 0), 'dark_steel', 22, bevel=0.004)
    # пластины, ржавые вставки
    b.box((0.22, 0.04, 0.12), (0, -0.14, 0.5), (0, 0, 0), m='rust', bevel=0.006)
    b.box((0.1, 0.03, 0.14), (0.12, 0.12, 0.5), (0, 0, -35), m='rust_dark', bevel=0.004)
    for i in range(6):
        a = math.radians(60 * i + 20)
        b.sph(0.0085, (math.cos(a) * 0.166, math.sin(a) * 0.166, 0.43), 'chrome', 6, 4)
    # выхлоп
    b.cyl(0.03, 0.16, (-0.1, -0.12, 0.68), (0, 0, 0), 'iron', 10, bevel=0.003)
    b.cyl(0.036, 0.02, (-0.1, -0.12, 0.76), (0, 0, 0), 'dark_steel', 10)
    # лампа на спине
    b.sph(0.02, (0.1, -0.14, 0.66), 'emit_orange', 8, 6)
    parts.append(b.build())
    rebase(parts[-1], (0, 0, 0), root)

    # колесо
    wj = joint('Wheel', (0, 0, 0.26), root)
    wb = B('WheelMesh')
    gear_x(wb, 14, 0.27, 0.235, 0.10, (0, 0, 0.26), m='brass', bevel=0.004)
    wb.cyl(0.19, 0.12, (0, 0, 0.26), (0, 90, 0), 'dark_steel', 28, bevel=0.004)
    wb.torus(0.2, 0.03, (0, 0, 0.26), (0, 90, 0), 'rubber', 32, 8)
    for sx in (-0.058, 0.058):
        wb.cyl(0.15, 0.012, (sx, 0, 0.26), (0, 90, 0), 'rust', 24, bevel=0.002)
        for i in range(6):
            a = math.radians(60 * i)
            wb.cyl(0.011, 0.012, (sx * 1.1, math.cos(a) * 0.115, 0.26 + math.sin(a) * 0.115), (0, 90, 0), 'chrome', 6)
    wo = wb.build()
    rebase(wo, (0, 0, 0.26), wj)
    parts.append(wo)

    # голова
    hj = joint('Head', (0, 0, 0.66), root)
    hb = B('HeadMesh')
    hb.sph(0.135, (0, 0, 0.7), 'brass', 22, 12, (1, 1, 0.82))
    hb.cyl(0.14, 0.03, (0, 0, 0.665), (0, 0, 0), 'dark_steel', 22, bevel=0.003)
    eye(hb, (0, 0.105, 0.71), 0.052, 'emit_red')
    hb.box((0.17, 0.05, 0.03), (0, 0.095, 0.77), (-25, 0, 0), m='rust', bevel=0.005)   # бровь
    hb.tube([(0.05, -0.03, 0.8), (0.08, -0.04, 0.95)], 0.0042, 'steel', 6)
    hb.sph(0.016, (0.08, -0.04, 0.96), 'emit_orange', 8, 6)
    hb.cyl(0.02, 0.05, (-0.12, 0.0, 0.72), (0, 90, 0), 'dark_steel', 10)
    hb.cyl(0.02, 0.05, (0.12, 0.0, 0.72), (0, 90, 0), 'dark_steel', 10)
    ho = hb.build()
    rebase(ho, (0, 0, 0.66), hj)
    parts.append(ho)

    # руки
    for sgn, nm in ((-1, 'ArmL'), (1, 'ArmR')):
        sh = (sgn * 0.19, 0.0, 0.52)
        aj = joint(nm, sh, root)
        ab = B(nm + 'Mesh')
        el = (sgn * 0.26, 0.07, 0.38)
        hd = (sgn * 0.24, 0.2, 0.34)
        ab.sph(0.035, sh, 'steel', 10, 6)
        limb(ab, sh, el, 0.024, 0.02, 'dark_steel')
        ab.sph(0.027, el, 'steel', 10, 6)
        limb(ab, el, hd, 0.02, 0.018, 'brass')
        if sgn > 0:   # пила
            gear_x(ab, 10, 0.1, 0.075, 0.012, (hd[0], hd[1] + 0.03, hd[2]), m='chrome', bevel=0.0015)
            ab.cyl(0.025, 0.03, (hd[0], hd[1] + 0.03, hd[2]), (0, 90, 0), 'dark_steel', 10)
        else:         # клешня
            for dz in (-1, 1):
                ab.prism_yz([(hd[1], hd[2] + dz * 0.012), (hd[1] + 0.09, hd[2] + dz * 0.012 + dz * 0.035),
                             (hd[1] + 0.1, hd[2] + dz * 0.03), (hd[1] + 0.02, hd[2] + dz * 0.004)]
                            if dz > 0 else
                            [(hd[1] + 0.02, hd[2] + dz * 0.004), (hd[1] + 0.1, hd[2] + dz * 0.03),
                             (hd[1] + 0.09, hd[2] + dz * 0.012 + dz * 0.035), (hd[1], hd[2] + dz * 0.012)],
                            0.016, x=hd[0], m='steel', bevel=0.002)
        ao = ab.build()
        rebase(ao, sh, aj)
        parts.append(ao)
    return root, parts


# ============================================================ СВАРЩИК
def welder():
    root = root_empty('Welder')
    parts = []
    b = B('Body')
    # треножник
    feet = [(-0.5, 0.42), (0.5, 0.42), (0.0, -0.58)]
    for (fx, fy) in feet:
        hip = (fx * 0.28, fy * 0.28, 0.66)
        knee = (fx * 0.95, fy * 0.95, 0.52)
        foot = (fx, fy, 0.03)
        limb(b, hip, knee, 0.05, 0.04, 'dark_steel', 10)
        b.sph(0.052, knee, 'steel', 10, 8)
        limb(b, knee, foot, 0.036, 0.028, 'iron', 10)
        b.cyl(0.07, 0.04, (fx, fy, 0.02), (0, 0, 0), 'rubber', 14, r2=0.06, bevel=0.003)
        b.cyl(0.032, 0.025, (fx * 0.28, fy * 0.28, 0.66), (0, 0, 0), 'steel', 10)
    # корпус-барабан
    prof = [(0.0, 0.0), (0.2, 0.0), (0.23, 0.05), (0.235, 0.4), (0.21, 0.44), (0.0, 0.44)]
    b.lathe(prof, (0, 0, 0.6), (0, 0, 0), 28, 'olive_paint')
    for z0 in (0.67, 0.93):
        b.lathe([(0.234, 0), (0.242, 0), (0.242, 0.045), (0.234, 0.045)], (0, 0, z0), (0, 0, 0), 28, 'yellow_paint')
    b.lathe([(0.0, 0), (0.18, 0), (0.18, 0.03), (0.0, 0.03)], (0, 0, 1.03), (0, 0, 0), 24, 'dark_steel')
    # люк-решётка
    for i in range(6):
        b.box((0.1, 0.012, 0.014), (0, 0.232, 0.68 + i * 0.03), (0, 0, 0), m='dark_steel')
    # баллоны сзади
    for sx, mm in ((-0.13, 'blue_paint'), (0.13, 'red_paint')):
        b.cyl(0.07, 0.46, (sx, -0.27, 0.84), (0, 0, 0), mm, 16, bevel=0.004)
        b.sph(0.07, (sx, -0.27, 1.07), mm, 14, 8, (1, 1, 0.6))
        b.cyl(0.02, 0.05, (sx, -0.27, 1.12), (0, 0, 0), 'brass', 10)
        b.cyl(0.074, 0.02, (sx, -0.27, 0.78), (0, 0, 0), 'steel', 16)
    # бирка-предупреждение
    b.box((0.14, 0.012, 0.1), (0.0, 0.236, 0.82), m='yellow_paint', bevel=0.003)
    parts.append(b.build())
    rebase(parts[-1], (0, 0, 0), root)

    tj = joint('Turret', (0, 0, 1.06), root)
    tb = B('TurretMesh')
    tb.sph(0.21, (0, 0, 1.14), 'olive_paint', 26, 14, (1, 1, 0.78))
    tb.cyl(0.21, 0.04, (0, 0, 1.08), (0, 0, 0), 'dark_steel', 26, bevel=0.003)
    # маска сварщика: забрало
    tb.box((0.3, 0.07, 0.12), (0, 0.16, 1.17), (-8, 0, 0), m='plastic_black', bevel=0.012)
    tb.box((0.22, 0.012, 0.03), (0, 0.2, 1.175), (-8, 0, 0), m='emit_orange')
    tb.box((0.34, 0.03, 0.03), (0, 0.15, 1.245), (-8, 0, 0), m='steel', bevel=0.004)
    # боковые «уши»-радиаторы
    for sx in (-1, 1):
        tb.cyl(0.05, 0.05, (sx * 0.2, 0.0, 1.13), (0, 90, 0), 'dark_steel', 12, bevel=0.003)
        for i in range(3):
            tb.box((0.012, 0.09, 0.012 + 0.0), (sx * 0.232, 0.0, 1.1 + i * 0.03), m='iron')
    tb.tube([(0.0, -0.17, 1.2), (0.0, -0.2, 1.38)], 0.006, 'steel', 6)
    tb.sph(0.02, (0.0, -0.2, 1.39), 'emit_red', 8, 6)
    # шланги от баллонов
    tb.tube([(-0.13, -0.27, 1.12), (-0.12, -0.25, 1.22), (-0.06, -0.12, 1.2)], 0.012, 'rubber', 6)
    tb.tube([(0.13, -0.27, 1.12), (0.12, -0.25, 1.22), (0.06, -0.12, 1.2)], 0.012, 'rubber', 6)
    to = tb.build()
    rebase(to, (0, 0, 1.06), tj)
    parts.append(to)

    bj = joint('Barrel', (0, 0.12, 1.06), tj)
    bb = B('BarrelMesh')
    bb.cyl(0.055, 0.34, (0, 0.3, 1.06), (-90, 0, 0), 'dark_steel', 16, bevel=0.003)
    bb.cyl(0.075, 0.05, (0, 0.2, 1.06), (-90, 0, 0), 'steel', 16, bevel=0.003)
    bb.cyl(0.068, 0.035, (0, 0.46, 1.06), (-90, 0, 0), 'chrome', 16, bevel=0.003)
    bb.cyl(0.032, 0.02, (0, 0.485, 1.06), (-90, 0, 0), 'emit_orange', 14)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        bb.box((0.012, 0.16, 0.012), (math.cos(a) * 0.06, 0.34, 1.06 + math.sin(a) * 0.06), (0, 0, 0), m='iron')
    bo = bb.build()
    rebase(bo, (0, 0.12, 1.06), bj)
    parts.append(bo)
    anchor('Muzzle', (0, 0.5, 1.06), bj)
    return root, parts


# ============================================================ ЖУЖЖИК
def buzzer():
    root = root_empty('Buzzer')
    parts = []
    b = B('Body')
    b.sph(0.22, (0, 0, 0), 'white_paint', 26, 14, (1, 1.05, 0.62))
    b.torus(0.21, 0.018, (0, 0, 0.0), (0, 0, 0), 'blue_paint', 32, 8)
    b.sph(0.12, (0, 0, 0.09), 'white_paint', 20, 10, (1, 1, 0.55))
    eye(b, (0, 0.2, 0.02), 0.07, 'emit_red')
    b.box((0.2, 0.05, 0.02), (0, 0.19, 0.085), (-25, 0, 0), m='blue_paint', bevel=0.004)
    # опоры
    for sx in (-1, 1):
        for sy in (-1, 1):
            hub = (sx * 0.15, sy * 0.15, 0.02)
            mot = (sx * 0.33, sy * 0.31, 0.07)
            limb(b, hub, mot, 0.026, 0.02, 'steel', 8)
            b.cyl(0.055, 0.065, mot, (0, 0, 0), 'dark_steel', 16, bevel=0.004)
            b.cyl(0.012, 0.06, (mot[0], mot[1], mot[2] + 0.055), (0, 0, 0), 'chrome', 8)
            limb(b, (sx * 0.12, sy * 0.12, -0.1), (sx * 0.17, sy * 0.19, -0.3), 0.012, 0.01, 'dark_steel', 6)
            b.sph(0.016, (sx * 0.17, sy * 0.19, -0.3), 'rubber', 8, 6)
    # хвостовой огонёк и датчики
    b.sph(0.022, (0, -0.22, 0.03), 'emit_red', 8, 6)
    b.box((0.04, 0.03, 0.04), (0.13, 0.12, -0.12), m='dark_steel', bevel=0.004)
    b.cyl(0.07, 0.05, (0, 0, -0.14), (0, 0, 0), 'dark_steel', 16, bevel=0.003)
    parts.append(b.build())
    rebase(parts[-1], (0, 0, 0), root)
    # роторы
    idx = 0
    for sx in (-1, 1):
        for sy in (-1, 1):
            piv = (sx * 0.33, sy * 0.31, 0.115)
            rj = joint(f'Rotor{idx}', piv, root)
            rb = B(f'RotorMesh{idx}')
            rb.box((0.46, 0.045, 0.008), (piv[0], piv[1], piv[2] + 0.01), (0, 0, 0), m='dark_steel', bevel=0.002)
            rb.box((0.045, 0.46, 0.008), (piv[0], piv[1], piv[2] + 0.01), (0, 0, 0), m='dark_steel', bevel=0.002)
            rb.cyl(0.02, 0.03, (piv[0], piv[1], piv[2] + 0.015), (0, 0, 0), 'chrome', 8)
            ro = rb.build()
            rebase(ro, piv, rj)
            parts.append(ro)
            idx += 1
    # пила снизу
    sj = joint('Saw', (0, 0.0, -0.2), root)
    sb = B('SawMesh')
    gear(sb, 14, 0.17, 0.14, 0.012, (0, 0, -0.2), m='chrome', bevel=0.0015)
    sb.cyl(0.05, 0.02, (0, 0, -0.2), (0, 0, 0), 'dark_steel', 12)
    so = sb.build()
    rebase(so, (0, 0, -0.2), sj)
    parts.append(so)
    return root, parts


# ============================================================ КУВАЛДА
def brute():
    root = root_empty('Brute')
    parts = []
    b = B('Body')
    # таз
    b.box((0.62, 0.42, 0.28), (0, 0, 1.0), m='dark_steel', bevel=0.012)
    # торс
    b.box((0.95, 0.62, 0.78), (0, 0.0, 1.55), m='orange_paint', bevel=0.02)
    b.box((0.7, 0.05, 0.4), (0, 0.33, 1.55), m='dark_steel', bevel=0.006)    # топка
    b.box((0.6, 0.01, 0.3), (0, 0.358, 1.55), m='emit_orange')
    for i in range(5):
        b.box((0.62, 0.02, 0.016), (0, 0.364, 1.43 + i * 0.06), m='dark_steel')
    # полосы опасности на груди
    for poly in __import__('cab').stripe_polys(-0.4, 0.4, 1.28, 1.38, 0.1):
        b.prism_xz(poly, 0.012, 0.318, m='hazard_black')
    b.box((0.8, 0.012, 0.1), (0, 0.318, 1.33), m='yellow_paint', bevel=0.002) if False else None
    # воротник
    b.box((0.7, 0.45, 0.1), (0, 0.0, 1.96), m='iron', bevel=0.012)
    # труба-выхлоп
    for sx in (-0.26, 0.26):
        b.cyl(0.07, 0.6, (sx, -0.3, 1.9), (0, 0, 0), 'rust_dark', 14, bevel=0.004)
        b.cyl(0.085, 0.05, (sx, -0.3, 2.2), (0, 0, 0), 'iron', 14)
        b.sph(0.06, (sx, -0.3, 2.25), 'emit_orange', 8, 6, (1, 1, 0.3))
    # заклёпки по плечам
    for i in range(8):
        a = i * 0.11
        b.sph(0.018, (-0.4 + a, 0.31, 1.89), 'chrome', 6, 4)
    # ржавые пятна
    b.box((0.3, 0.02, 0.3), (-0.25, 0.318, 1.7), m='rust', bevel=0.004)
    b.box((0.2, 0.02, 0.22), (0.3, -0.318, 1.5), m='rust', bevel=0.004)
    # шланги
    b.tube([(-0.3, 0.2, 1.2), (-0.38, 0.1, 1.08), (-0.36, 0.0, 1.2)], 0.02, 'rubber', 6)
    parts.append(b.build())
    rebase(parts[-1], (0, 0, 0), root)

    hj = joint('Head', (0, 0.04, 2.0), root)
    hb = B('HeadMesh')
    hb.sph(0.2, (0, 0.04, 2.1), 'orange_paint', 20, 10, (1.1, 1, 0.7))
    hb.box((0.34, 0.08, 0.07), (0, 0.2, 2.12), m='plastic_black', bevel=0.01)
    hb.box((0.28, 0.012, 0.022), (0, 0.246, 2.12), m='emit_red')
    hb.box((0.3, 0.1, 0.04), (0, 0.15, 2.2), (-20, 0, 0), m='yellow_paint', bevel=0.006)
    ho = hb.build()
    rebase(ho, (0, 0.04, 2.0), hj)
    parts.append(ho)

    for sgn, nm in ((-1, 'LegL'), (1, 'LegR')):
        hip = (sgn * 0.26, 0, 0.98)
        lj = joint(nm, hip, root)
        lb = B(nm + 'Mesh')
        lb.sph(0.18, hip, 'dark_steel', 14, 8)
        limb(lb, hip, (sgn * 0.27, 0.02, 0.5), 0.17, 0.14, 'iron', 14)
        lb.sph(0.15, (sgn * 0.27, 0.02, 0.5), 'steel', 12, 8)
        limb(lb, (sgn * 0.27, 0.02, 0.5), (sgn * 0.27, 0.0, 0.14), 0.14, 0.16, 'dark_steel', 14)
        lb.box((0.3, 0.5, 0.14), (sgn * 0.27, 0.07, 0.07), m='orange_paint', bevel=0.014)
        lb.box((0.24, 0.12, 0.06), (sgn * 0.27, 0.34, 0.03), m='rubber', bevel=0.008)
        piston(lb, (sgn * 0.14, 0.12, 0.92), (sgn * 0.17, 0.2, 0.58), 0.03)
        lo = lb.build()
        rebase(lo, hip, lj)
        parts.append(lo)

    # правая рука — кувалда
    sh = (0.62, 0.0, 1.78)
    aj = joint('ArmR', sh, root)
    ab = B('ArmRMesh')
    ab.sph(0.17, sh, 'dark_steel', 14, 8)
    limb(ab, sh, (0.74, 0.08, 1.35), 0.13, 0.11, 'orange_paint', 14)
    ab.sph(0.115, (0.74, 0.08, 1.35), 'steel', 12, 8)
    limb(ab, (0.74, 0.08, 1.35), (0.72, 0.4, 1.0), 0.11, 0.1, 'iron', 14)
    ab.cyl(0.06, 0.32, (0.72, 0.52, 0.95), (-80, 0, 0), 'wood_dark', 10)
    # головка молота
    ab.box((0.46, 0.3, 0.3), (0.72, 0.68, 0.9), m='dark_steel', bevel=0.018)
    ab.box((0.5, 0.2, 0.22), (0.72, 0.68, 0.9), m='iron', bevel=0.01)
    for sx in (-1, 1):
        ab.box((0.03, 0.26, 0.26), (0.72 + sx * 0.245, 0.68, 0.9), m='steel', bevel=0.006)
    ab.box((0.5, 0.012, 0.1), (0.72, 0.83, 0.9), m='yellow_paint')
    piston(ab, (0.56, 0.0, 1.9), (0.74, 0.2, 1.42), 0.035)
    ao = ab.build()
    rebase(ao, sh, aj)
    parts.append(ao)

    # левая рука — щит
    shl = (-0.62, 0.0, 1.78)
    aj2 = joint('ArmL', shl, root)
    ab2 = B('ArmLMesh')
    ab2.sph(0.17, shl, 'dark_steel', 14, 8)
    limb(ab2, shl, (-0.74, 0.08, 1.35), 0.13, 0.11, 'orange_paint', 14)
    ab2.sph(0.115, (-0.74, 0.08, 1.35), 'steel', 12, 8)
    limb(ab2, (-0.74, 0.08, 1.35), (-0.74, 0.3, 1.05), 0.11, 0.1, 'iron', 14)
    ab2.box((0.1, 0.1, 0.9), (-0.84, 0.36, 1.05), (0, 0, 0), m='dark_steel', bevel=0.02)
    ab2.prism_yz([(0.3, 0.55), (0.42, 0.62), (0.52, 0.45), (0.56, 0.0), (0.45, -0.2), (0.3, -0.25), (0.22, 0.0)], 0.05,
                 x=-0.84, m='steel', bevel=0.008) if False else None
    ab2.box((0.07, 0.45, 1.0), (-0.9, 0.5, 1.0), m='steel', bevel=0.012)
    for poly in __import__('cab').stripe_polys(-0.28, 0.28, 0.6, 0.72, 0.12):
        ab2.prism_yz([(0.5 + x, 1.0 + (z - 0.65)) for x, z in poly][::1] if False else [(0.5 + p[0], 0.66 + (p[1] - 0.6)) for p in poly], 0.012, x=-0.94, m='hazard_black')
    ab2.box((0.012, 0.44, 0.9), (-0.94, 0.5, 1.0), m='yellow_paint', bevel=0.004)
    for z in (0.7, 0.85, 1.0, 1.15, 1.3):
        ab2.sph(0.016, (-0.948, 0.5, z), 'chrome', 6, 4)
    piston(ab2, (-0.56, 0.0, 1.9), (-0.74, 0.2, 1.42), 0.035)
    ao2 = ab2.build()
    rebase(ao2, shl, aj2)
    parts.append(ao2)
    anchor('Core', (0, 0.34, 1.55), root)
    return root, parts


# ============================================================ ДВОЙНИК
def echo():
    root = root_empty('Echo')
    parts = []
    # таз и ноги
    b = B('Body')
    b.box((0.34, 0.22, 0.16), (0, 0, 0.95), m='purple_paint', bevel=0.012)
    b.box((0.3, 0.2, 0.06), (0, 0, 0.86), m='dark_steel', bevel=0.006)
    parts.append(b.build())
    rebase(parts[-1], (0, 0, 0), root)
    # торс
    tj = joint('Torso', (0, 0, 1.03), root)
    tb = B('TorsoMesh')
    tb.box((0.44, 0.26, 0.5), (0, 0, 1.33), m='purple_paint', bevel=0.02)
    tb.box((0.3, 0.02, 0.22), (0, 0.14, 1.38), m='dark_steel', bevel=0.004)
    tb.box((0.2, 0.012, 0.012), (0, 0.153, 1.38), m='emit_purple')
    tb.box((0.012, 0.012, 0.16), (0, 0.153, 1.38), m='emit_purple')
    tb.cyl(0.07, 0.04, (0, 0.14, 1.22), (-90, 0, 0), 'emit_purple', 16)
    tb.box((0.46, 0.18, 0.1), (0, -0.02, 1.6), m='dark_steel', bevel=0.012)
    tb.box((0.2, 0.12, 0.28), (0, -0.16, 1.36), m='iron', bevel=0.01)       # ранец
    tb.cyl(0.03, 0.12, (-0.06, -0.24, 1.58), (0, 0, 0), 'chrome', 8)
    tb.cyl(0.03, 0.12, (0.06, -0.24, 1.58), (0, 0, 0), 'chrome', 8)
    tb.cyl(0.07, 0.08, (0, 0, 1.68), (0, 0, 0), 'steel', 14, bevel=0.004)      # шея
    # линии цепей
    for z in (1.25, 1.45):
        tb.box((0.44, 0.27, 0.008), (0, 0, z), m='emit_purple')
    to = tb.build()
    rebase(to, (0, 0, 1.03), tj)
    parts.append(to)
    hj = joint('Head', (0, 0, 1.7), tj)
    hb = B('HeadMesh')
    hb.sph(0.15, (0, 0, 1.82), 'purple_paint', 22, 12, (1, 1, 0.95))
    hb.box((0.24, 0.09, 0.09), (0, 0.11, 1.83), m='plastic_black', bevel=0.014)
    hb.box((0.2, 0.012, 0.03), (0, 0.158, 1.835), m='emit_purple')
    hb.cyl(0.03, 0.06, (-0.16, 0, 1.83), (0, 90, 0), 'dark_steel', 10)
    hb.cyl(0.03, 0.06, (0.16, 0, 1.83), (0, 90, 0), 'dark_steel', 10)
    hb.tube([(0.1, -0.05, 1.95), (0.16, -0.08, 2.1)], 0.005, 'steel', 6)
    hb.sph(0.016, (0.16, -0.08, 2.11), 'emit_purple', 8, 6)
    ho = hb.build()
    rebase(ho, (0, 0, 1.7), hj)
    parts.append(ho)
    # руки
    for sgn, nm in ((-1, 'ArmL'), (1, 'ArmR')):
        sh = (sgn * 0.3, 0.0, 1.58)
        aj = joint(nm, sh, tj)
        ab = B(nm + 'Mesh')
        el = (sgn * 0.36, 0.04, 1.28)
        hd = (sgn * 0.34, 0.2, 1.12)
        ab.sph(0.075, sh, 'dark_steel', 12, 8)
        limb(ab, sh, el, 0.055, 0.045, 'purple_paint', 12)
        ab.sph(0.05, el, 'steel', 10, 8)
        limb(ab, el, hd, 0.045, 0.04, 'iron', 12)
        ab.sph(0.055, hd, 'dark_steel', 10, 8)
        ab.tube([(sh[0], sh[1], sh[2] - 0.05), (el[0] + sgn * 0.03, el[1], el[2] + 0.1)], 0.006, 'emit_purple', 4)
        ao = ab.build()
        rebase(ao, sh, aj)
        parts.append(ao)
        if sgn > 0:
            anchor('Hand', hd, aj)
    # ноги
    for sgn, nm in ((-1, 'LegL'), (1, 'LegR')):
        hip = (sgn * 0.12, 0, 0.9)
        lj = joint(nm, hip, root)
        lb = B(nm + 'Mesh')
        kn = (sgn * 0.12, 0.04, 0.48)
        ft = (sgn * 0.12, 0.0, 0.06)
        lb.sph(0.07, hip, 'dark_steel', 12, 8)
        limb(lb, hip, kn, 0.065, 0.05, 'purple_paint', 12)
        lb.sph(0.055, kn, 'steel', 10, 8)
        limb(lb, kn, ft, 0.05, 0.04, 'iron', 12)
        lb.box((0.12, 0.26, 0.08), (sgn * 0.12, 0.07, 0.04), m='dark_steel', bevel=0.012)
        lb.box((0.008, 0.2, 0.008), (sgn * 0.185, 0.0, 0.65), m='emit_purple')
        lo = lb.build()
        rebase(lo, hip, lj)
        parts.append(lo)
    return root, parts


ROBOTS = {'gearling': gearling, 'welder': welder, 'buzzer': buzzer, 'brute': brute, 'echo': echo}
PREV = {'gearling': (0.0, 0.0, 0.4), 'welder': (0, 0, 0.7), 'buzzer': (0, 0, 0), 'brute': (0, 0, 1.1), 'echo': (0, 0, 1.0)}


def build_one(name, export=True):
    reset()
    root, parts = ROBOTS[name]()
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    paint(meshes, ao_rays=20, ao_dist=0.5, ao_strength=0.85, wear_amount=1.0,
          seed=sum(ord(c) for c in name) % 97, grime_scale=8.0, ground_dark=0.3)
    everything = list(bpy.context.scene.objects)
    if export:
        os.makedirs(OUT, exist_ok=True)
        export_glb(os.path.join(OUT, f'{name}.glb'), everything)
    return meshes


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if a in ROBOTS] or list(ROBOTS)
    pngs = [a for a in sys.argv[1:] if a.endswith('.png')]
    for n in names:
        meshes = build_one(n)
        tris = sum(len(o.data.polygons) for o in meshes)
        print(n, 'meshes', len(meshes), 'polys', tris)
        if pngs:
            preview(pngs[0].replace('.png', f'_{n}.png'), meshes, angles=((30, 15), (150, 15)),
                    size=(520, 520), samples=16, fov=35)
    save_blend(os.path.join(BLEND, 'enemies.blend'))
