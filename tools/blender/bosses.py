"""Три босса: Страж шахты, Крутилка, Хозяин фабрики. Смотрят в +Y, начало — на земле под центром."""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import kit
from kit import *
import mats  # noqa
from robolib import *
import cab as _cab

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'models', 'enemies')
BLEND = os.path.join(os.path.dirname(__file__), '..', '..', 'blender')


def weak(name, pos, parent, r=0.11, axis=(-90, 0, 0)):
    """Светящийся болт-уязвимость (отдельный меш Glow*, вокруг него анкер)."""
    b = B('Glow' + name)
    b.cyl(r * 1.5, 0.05, (0, 0, 0), axis, 'dark_steel', 6, bevel=0.004)
    b.cyl(r, 0.06, (0, 0.012, 0), axis, 'emit_yellow', 6)
    o = b.build(bevel=False)
    o.location = Vector(pos) - parent.matrix_world.translation
    o.parent = parent
    o.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    anchor(name, pos, parent)
    return o


# ---------------------------------------------------------------- Страж шахты
def warden():
    root = root_empty('Warden')
    parts = []
    b = B('Body')
    # ноги-колонны
    for sx in (-1, 1):
        b.cyl(0.32, 1.3, (sx * 0.85, 0.2, 0.65), (0, 0, 0), 'iron', 18, bevel=0.01)
        b.box((0.9, 1.1, 0.26), (sx * 0.85, 0.3, 0.13), m='rust_dark', bevel=0.02)
        for i in range(3):
            b.cyl(0.35, 0.06, (sx * 0.85, 0.2, 0.25 + i * 0.4), (0, 0, 0), 'dark_steel', 18)
    # корпус
    b.box((2.8, 1.8, 0.7), (0, 0, 1.5), m='dark_steel', bevel=0.03)
    prof = [(0.0, 0.0), (1.15, 0.0), (1.3, 0.2), (1.25, 0.8), (1.0, 1.3), (0.6, 1.55), (0.0, 1.62)]
    b.lathe(prof, (0, 0, 1.6), (0, 0, 0), 32, 'rust', sc=(1.15, 0.95, 1.0))
    # бронепояса
    for z in (1.9, 2.4):
        b.lathe([(1.2 - (z - 1.9) * 0.28, 0), (1.27 - (z - 1.9) * 0.28, 0), (1.27 - (z - 1.9) * 0.28, 0.1),
                 (1.2 - (z - 1.9) * 0.28, 0.1)], (0, 0, z), (0, 0, 0), 32, 'iron', sc=(1.15, 0.95, 1))
    # заклёпки пояса
    for i in range(24):
        a = 2 * math.pi * i / 24
        b.sph(0.03, (math.cos(a) * 1.4, math.sin(a) * 1.18, 1.95), 'chrome', 6, 4)
    # шипы
    for sx in (-1, 1):
        for k, z in enumerate((2.25, 2.55)):
            b.cyl(0.14 - k * 0.03, 0.55, (sx * (1.0 - k * 0.2), -0.15, z + 0.1), (0, sx * 55, 0), 'dark_steel', 10, r2=0.0)
    # табличка и ржавые заплатки
    b.box((0.7, 0.05, 0.4), (0.0, 1.0, 2.0), m='yellow_paint', bevel=0.005) if False else None
    b.box((0.5, 0.03, 0.35), (0.9, 1.06, 1.75), m='yellow_paint', bevel=0.005)
    for poly in _cab.stripe_polys(0.65, 1.15, 1.58, 1.64, 0.08):
        b.prism_xz(poly, 0.034, 1.062, m='hazard_black')
    # трубы на спине
    for sx in (-0.5, 0.5):
        b.tube([(sx, -0.9, 1.4), (sx, -1.1, 2.0), (sx, -0.95, 2.9)], 0.09, 'copper', 10)
    b.cyl(0.18, 0.4, (0.0, -1.0, 3.0), (0, 0, 0), 'iron', 14)
    parts.append(b.build())
    rebase(parts[-1], (0, 0, 0), root)

    # глаз
    ej = joint('Eye', (0, 1.05, 2.15), root)
    eb = B('EyeMesh')
    eb.cyl(0.5, 0.2, (0, 1.02, 2.15), (-90, 0, 0), 'dark_steel', 28, bevel=0.01)
    eb.cyl(0.4, 0.12, (0, 1.1, 2.15), (-90, 0, 0), 'steel', 28)
    eb.cyl(0.3, 0.1, (0, 1.17, 2.15), (-90, 0, 0), 'plastic_black', 28)
    eb.sph(0.22, (0, 1.2, 2.15), 'emit_red', 22, 12, (1, 0.45, 1))
    eb.sph(0.08, (0, 1.29, 2.15), 'emit_white', 10, 6, (1, 0.4, 1))
    for i in range(8):
        a = 2 * math.pi * i / 8
        eb.cyl(0.045, 0.04, (math.cos(a) * 0.45, 1.1, 2.15 + math.sin(a) * 0.45), (-90, 0, 0), 'chrome', 8)
    eb.box((1.1, 0.2, 0.18), (0, 1.0, 2.62), (-20, 0, 0), m='rust', bevel=0.02)
    eo = eb.build()
    rebase(eo, (0, 1.05, 2.15), ej)
    parts.append(eo)

    for sgn, nm in ((-1, 'ClawL'), (1, 'ClawR')):
        sh = (sgn * 1.55, 0.2, 2.0)
        aj = joint(nm, sh, root)
        ab = B(nm + 'Mesh')
        ab.sph(0.38, sh, 'dark_steel', 16, 10)
        el = (sgn * 2.0, 0.5, 1.5)
        limb(ab, sh, el, 0.28, 0.24, 'rust', 14)
        ab.sph(0.28, el, 'iron', 14, 8)
        wr = (sgn * 2.1, 1.3, 1.0)
        limb(ab, el, wr, 0.25, 0.22, 'rust', 14)
        piston(ab, (sgn * 1.6, 0.0, 2.4), (sgn * 2.0, 0.6, 1.7), 0.07)
        # палец-пинцет
        for k, dz in enumerate((-0.2, 0.2)):
            ab.prism_yz([(wr[1], wr[2] + dz * 0.5), (wr[1] + 0.7, wr[2] + dz * 1.2 + (0.2 if dz > 0 else -0.2)),
                         (wr[1] + 0.8, wr[2] + dz * 0.8), (wr[1] + 0.1, wr[2] + dz * 0.2)] if dz > 0 else
                        [(wr[1] + 0.1, wr[2] + dz * 0.2), (wr[1] + 0.8, wr[2] + dz * 0.8),
                         (wr[1] + 0.7, wr[2] + dz * 1.2 - 0.2), (wr[1], wr[2] + dz * 0.5)],
                        0.28, x=wr[0], m='steel', bevel=0.02)
        ao = ab.build()
        rebase(ao, sh, aj)
        parts.append(ao)
    anchor('Hit', (0, 1.0, 2.0), root)
    weaks = []
    for i, (x, z) in enumerate(((-0.9, 1.75), (0.9, 1.75), (0.0, 2.65))):
        weaks.append(weak(f'Weak{i}', (x, 1.1 if i < 2 else 0.8, z), root, 0.1))
    parts += weaks
    return root, parts


# ---------------------------------------------------------------- Крутилка
def sawcrab():
    root = root_empty('Sawcrab')
    parts = []
    b = B('Body')
    # ноги (6)
    for i, (sx, sy) in enumerate(((-1, 0.9), (1, 0.9), (-1, 0.0), (1, 0.0), (-1, -0.9), (1, -0.9))):
        hip = (sx * 0.9, sy * 0.55, 0.95)
        knee = (sx * 1.9, sy * 0.9, 1.35)
        ft = (sx * 2.4, sy * 1.15, 0.05)
        limb(b, hip, knee, 0.14, 0.12, 'dark_steel', 10)
        b.sph(0.16, knee, 'steel', 10, 8)
        limb(b, knee, ft, 0.12, 0.07, 'iron', 10)
        b.cyl(0.14, 0.06, (ft[0], ft[1], 0.03), (0, 0, 0), 'rubber', 12)
    # корпус-панцирь
    b.lathe([(0.0, 0.0), (1.5, 0.0), (1.55, 0.2), (1.35, 0.7), (0.8, 1.0), (0.0, 1.1)], (0, 0, 0.95), (0, 0, 0), 32,
            'red_paint', sc=(1.1, 0.95, 1.0))
    b.lathe([(1.52, 0), (1.62, 0), (1.62, 0.1), (1.52, 0.1)], (0, 0, 1.2), (0, 0, 0), 32, 'yellow_paint', sc=(1.1, 0.95, 1.0))
    b.torus(1.0, 0.06, (0, 0, 2.0), (0, 0, 0), 'chrome', 32, 8) if False else None
    for i in range(14):
        a = 2 * math.pi * i / 14
        b.sph(0.035, (math.cos(a) * 1.65, math.sin(a) * 1.4, 1.25), 'chrome', 6, 4)
    # люк ядра сверху
    b.cyl(0.55, 0.2, (0, 0, 2.05), (0, 0, 0), 'dark_steel', 24, bevel=0.01)
    for sx in (-1, 1):
        b.cyl(0.2, 0.6, (sx * 0.7, -0.8, 2.15), (0, 0, 0), 'iron', 14, bevel=0.01)
        b.sph(0.14, (sx * 0.7, -0.8, 2.5), 'emit_orange', 8, 6, (1, 1, 0.4))
    parts.append(b.build())
    rebase(parts[-1], (0, 0, 0), root)
    # ядро-глаз
    cj = joint('Core', (0, 0.0, 2.2), root)
    cb = B('CoreMesh')
    cb.sph(0.38, (0, 0.0, 2.2), 'dark_steel', 20, 12, (1, 1, 0.7))
    cb.sph(0.28, (0, 0.05, 2.28), 'emit_red', 18, 10, (1, 1, 0.5))
    cb.sph(0.1, (0, 0.1, 2.36), 'emit_white', 10, 6, (1, 1, 0.5))
    co = cb.build()
    rebase(co, (0, 0.0, 2.2), cj)
    parts.append(co)
    # руки с пилами
    for sgn, nm in ((-1, 'SawL'), (1, 'SawR')):
        sh = (sgn * 1.45, 0.5, 1.5)
        aj = joint('Arm' + nm[3], sh, root)
        ab = B('ArmMesh' + nm[3])
        ab.sph(0.3, sh, 'dark_steel', 14, 8)
        el = (sgn * 2.2, 1.2, 1.3)
        limb(ab, sh, el, 0.2, 0.18, 'red_paint', 12)
        ab.sph(0.2, el, 'steel', 12, 8)
        ab.cyl(0.24, 0.5, (el[0], el[1] + 0.25, el[2]), (-90, 0, 0), 'iron', 14, bevel=0.01)
        piston(ab, (sgn * 1.5, 0.3, 2.1), (sgn * 2.2, 1.2, 1.5), 0.06)
        ao = ab.build()
        rebase(ao, sh, aj)
        parts.append(ao)
        pv = (sgn * 2.2, 1.55, 1.3)
        sj = joint(nm, pv, aj)
        sb = B(nm + 'Mesh')
        gear_x(sb, 22, 0.95, 0.8, 0.07, pv, m='chrome', bevel=0.006)
        sb.cyl(0.9, 0.05, (pv[0] + sgn * 0.0, pv[1], pv[2]), (0, 90, 0), 'dark_steel', 32)
        sb.cyl(0.25, 0.14, pv, (0, 90, 0), 'rust', 16, bevel=0.01)
        for i in range(8):
            a = 2 * math.pi * i / 8
            sb.cyl(0.05, 0.09, (pv[0], pv[1] + math.cos(a) * 0.55, pv[2] + math.sin(a) * 0.55), (0, 90, 0), 'yellow_paint', 6)
        so = sb.build()
        rebase(so, pv, sj)
        parts.append(so)
    anchor('Hit', (0, 0.6, 1.5), root)
    for i, (x, y, z) in enumerate(((-0.9, 1.05, 1.7), (0.9, 1.05, 1.7), (0.0, -0.2, 2.62))):
        parts.append(weak(f'Weak{i}', (x, y, z), root, 0.1, axis=(-90, 0, 0) if i < 2 else (0, 0, 0)))
    return root, parts


# ---------------------------------------------------------------- Хозяин фабрики
def foreman():
    root = root_empty('Foreman')
    parts = []
    b = B('Body')
    # гусеничная база
    for sx in (-1, 1):
        b.box((0.7, 2.4, 0.7), (sx * 1.0, 0.0, 0.35), m='dark_steel', bevel=0.04)
        for k in range(5):
            b.cyl(0.3, 0.72, (sx * 1.0, -0.9 + k * 0.45, 0.38), (0, 90, 0), 'iron', 18, bevel=0.01)
        for k in range(10):
            b.box((0.74, 0.12, 0.05), (sx * 1.0, -1.1 + k * 0.24, 0.74), m='rust_dark', bevel=0.005)
    b.box((2.2, 1.6, 0.5), (0, 0, 1.0), m='yellow_paint', bevel=0.04)
    for poly in _cab.stripe_polys(-1.0, 1.0, 0.8, 0.95, 0.2):
        b.prism_xz(poly, 0.02, 0.81, m='hazard_black')
    # торс
    b.box((2.0, 1.3, 1.5), (0, 0, 2.0), m='yellow_paint', bevel=0.06)
    b.box((1.5, 0.08, 0.9), (0, 0.68, 2.0), m='dark_steel', bevel=0.01)
    b.box((1.4, 0.02, 0.8), (0, 0.725, 2.0), m='emit_orange')
    for i in range(9):
        b.box((1.42, 0.03, 0.04), (0, 0.735, 1.65 + i * 0.09), m='dark_steel')
    for i in range(12):
        b.sph(0.035, (-0.9 + i * 0.165, 0.66, 2.7), 'chrome', 6, 4)
    for sx in (-0.7, 0.7):
        b.cyl(0.14, 1.1, (sx, -0.5, 2.9), (0, 0, 0), 'rust_dark', 14, bevel=0.01)
        b.cyl(0.18, 0.08, (sx, -0.5, 3.5), (0, 0, 0), 'iron', 14)
        b.sph(0.12, (sx, -0.5, 3.55), 'emit_orange', 8, 6, (1, 1, 0.3))
    b.box((1.3, 0.1, 0.4), (0, -0.64, 2.2), m='rust', bevel=0.01)
    parts.append(b.build())
    rebase(parts[-1], (0, 0, 0), root)
    hj = joint('Head', (0, 0.1, 2.85), root)
    hb = B('HeadMesh')
    hb.cyl(0.35, 0.3, (0, 0.1, 2.95), (0, 0, 0), 'iron', 20, bevel=0.01)
    hb.sph(0.5, (0, 0.1, 3.35), 'orange_paint', 24, 12, (1, 1, 0.65))      # каска
    hb.box((1.1, 0.55, 0.08), (0, 0.45, 3.2), m='orange_paint', bevel=0.02)  # козырёк
    hb.box((0.7, 0.14, 0.2), (0, 0.42, 3.06), m='plastic_black', bevel=0.02)
    hb.box((0.6, 0.015, 0.06), (0, 0.5, 3.06), m='emit_red')
    hb.cyl(0.12, 0.14, (0, 0.5, 3.45), (-90, 0, 0), 'steel', 14)
    hb.cyl(0.09, 0.04, (0, 0.58, 3.45), (-90, 0, 0), 'emit_white', 14)
    ho = hb.build()
    rebase(ho, (0, 0.1, 2.85), hj)
    parts.append(ho)
    # правая рука: гигантский гаечный ключ
    sh = (1.3, 0.0, 2.6)
    aj = joint('ArmR', sh, root)
    ab = B('ArmRMesh')
    ab.sph(0.4, sh, 'dark_steel', 16, 10)
    el = (1.65, 0.3, 1.8)
    limb(ab, sh, el, 0.3, 0.26, 'yellow_paint', 14)
    ab.sph(0.3, el, 'iron', 14, 8)
    wr = (1.7, 1.1, 1.3)
    limb(ab, el, wr, 0.26, 0.22, 'dark_steel', 14)
    # ключ
    ab.prism_yz([(1.1, 1.3), (1.9, 1.31), (1.9, 1.38), (1.1, 1.38)], 0.0, x=1.7) if False else None
    ab.box((0.3, 1.4, 0.2), (1.7, 1.65, 1.3), m='steel', bevel=0.03)
    ab.prism_yz([(2.2, 1.0), (2.75, 1.0), (2.75, 1.25), (2.55, 1.25), (2.55, 1.35), (2.75, 1.35), (2.75, 1.6),
                 (2.2, 1.6)], 0.22, x=1.7, m='steel', bevel=0.02)
    piston(ab, (1.2, -0.2, 3.1), (1.65, 0.5, 1.9), 0.09)
    ao = ab.build()
    rebase(ao, sh, aj)
    parts.append(ao)
    # левая рука: кран-крюк
    shl = (-1.3, 0.0, 2.6)
    aj2 = joint('ArmL', shl, root)
    ab2 = B('ArmLMesh')
    ab2.sph(0.4, shl, 'dark_steel', 16, 10)
    el2 = (-1.65, 0.3, 1.9)
    limb(ab2, shl, el2, 0.3, 0.26, 'yellow_paint', 14)
    ab2.sph(0.3, el2, 'iron', 14, 8)
    limb(ab2, el2, (-1.7, 0.9, 1.7), 0.24, 0.2, 'dark_steel', 14)
    ab2.tube([(-1.7, 0.9, 1.7), (-1.7, 1.2, 1.2), (-1.7, 1.2, 0.6)], 0.05, 'chrome', 8)
    ab2.box((0.5, 0.5, 0.5), (-1.7, 1.2, 0.45), m='yellow_paint', bevel=0.03)
    ab2.torus(0.34, 0.09, (-1.7, 1.2, 0.1), (0, 90, 0), 'dark_steel', 28, 10, arc=250)
    ab2.cyl(0.1, 0.4, (-1.7, 1.2, 0.8), (0, 90, 0), 'iron', 12)
    piston(ab2, (-1.2, -0.2, 3.1), (-1.65, 0.5, 2.0), 0.09)
    ao2 = ab2.build()
    rebase(ao2, shl, aj2)
    parts.append(ao2)
    anchor('Hit', (0, 0.6, 2.0), root)
    for i, (x, y, z) in enumerate(((-0.55, 0.8, 2.0), (0.55, 0.8, 2.0), (0.0, -0.7, 2.7))):
        parts.append(weak(f'Weak{i}', (x, y, z), root, 0.1, axis=(-90, 0, 0) if i < 2 else (90, 0, 0)))
    return root, parts


BOSSES = {'warden': warden, 'sawcrab': sawcrab, 'foreman': foreman}


def build_one(name, export=True):
    reset()
    root, parts = BOSSES[name]()
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    emis = [o for o in meshes if o.name.startswith('Glow')]
    paint([o for o in meshes if o not in emis], ao_rays=16, ao_dist=0.9, ao_strength=0.85,
          wear_amount=1.0, seed=sum(ord(c) for c in name) % 97, grime_scale=3.0, ground_dark=0.3)
    paint(emis)
    if export:
        os.makedirs(OUT, exist_ok=True)
        export_glb(os.path.join(OUT, f'boss_{name}.glb'), list(bpy.context.scene.objects))
    return meshes


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if a in BOSSES] or list(BOSSES)
    pngs = [a for a in sys.argv[1:] if a.endswith('.png')]
    for n in names:
        meshes = build_one(n)
        print(n, 'meshes', len(meshes), 'polys', sum(len(o.data.polygons) for o in meshes))
        if pngs:
            preview(pngs[0].replace('.png', f'_{n}.png'), meshes, angles=((25, 12), (155, 12)),
                    size=(520, 520), samples=16, fov=35)
    save_blend(os.path.join(BLEND, 'bosses.blend'))
