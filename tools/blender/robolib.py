"""Общие детали для роботов: шестерни, поршни, глаза, сегменты на суставах."""
import math
import kit
from kit import *

YR = (-90, 0, 0)


def gear_poly(teeth, r_out, r_in, fill=0.5):
    """Контур шестерёнки (против часовой)."""
    pts = []
    step = 2 * math.pi / teeth
    for i in range(teeth):
        a0 = i * step
        t = step * fill / 2
        pts.append((r_in * math.cos(a0 - step * 0.5 + t * 0.2), r_in * math.sin(a0 - step * 0.5 + t * 0.2)))
        pts.append((r_out * math.cos(a0 - t * 0.7), r_out * math.sin(a0 - t * 0.7)))
        pts.append((r_out * math.cos(a0 + t * 0.7), r_out * math.sin(a0 + t * 0.7)))
        pts.append((r_in * math.cos(a0 + step * 0.5 - t * 0.2), r_in * math.sin(a0 + step * 0.5 - t * 0.2)))
    return pts


def gear(b, teeth, r_out, r_in, thick, loc=(0, 0, 0), rot=(0, 0, 0), m='brass', hole=0.0, bevel=0.003):
    b.prism(gear_poly(teeth, r_out, r_in), thick, loc, rot, m, bevel)


def gear_x(b, teeth, r_out, r_in, thick, loc, m='brass', bevel=0.003):
    """Шестерня с осью вдоль X (плоскость YZ)."""
    b.prism(gear_poly(teeth, r_out, r_in), thick, loc, (0, 90, 0), m, bevel)


def piston(b, p0, p1, r=0.03, m_body='dark_steel', m_rod='chrome', seg=10):
    p0, p1 = Vector(p0), Vector(p1)
    mid = p0.lerp(p1, 0.5)
    b.tube([p0, mid], r, m_body, seg)
    b.tube([mid, p1], r * 0.55, m_rod, seg)
    b.sph(r * 1.2, tuple(p0), 'steel', 8, 6)
    b.sph(r * 0.9, tuple(p1), 'steel', 8, 6)


def limb(b, a, c, r0, r1, m='steel', seg=10):
    """Усечённый конус между точками a и c."""
    b.tube([a, c], r0, m, seg, radii=[r0, r1])


def eye(b, loc, r=0.05, m='emit_red', rim='dark_steel', axis_rot=(-90, 0, 0)):
    """Линза-глаз, смотрит вдоль +Y."""
    x, y, z = loc
    b.cyl(r * 1.35, r * 0.6, (x, y, z), axis_rot, rim, 18, bevel=0.003)
    b.cyl(r, r * 0.4, (x, y + r * 0.3, z), axis_rot, m, 18)
    b.sph(r * 0.45, (x, y + r * 0.45, z), 'emit_white' if m != 'emit_white' else m, 10, 6, (1, 0.4, 1))


def rivets_line(b, p0, p1, n, r=0.008, m='chrome', axis=(0, 0, 1)):
    p0, p1 = Vector(p0), Vector(p1)
    for i in range(n):
        p = p0.lerp(p1, i / max(1, n - 1))
        b.sph(r, tuple(p), m, 6, 4)


def part(name, pivot, parent, fn):
    b = B(name)
    fn(b)
    o = b.build()
    rebase(o, pivot, parent)
    return o


def root_empty(name='Root'):
    o = bpy.data.objects.new(name, None)
    o.empty_display_type = 'PLAIN_AXES'
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    return o


def anchor(name, pos, parent):
    return joint(name, pos, parent)


def all_meshes():
    return [o for o in bpy.context.scene.objects if o.type == 'MESH']


def finish(meshes, name, out_dir, seed=1, rays=20, dist=0.45, glow_mats=()):
    emis = [o for o in meshes if o.name.startswith('Glow')]
    paint([o for o in meshes if o not in emis], ao_rays=rays, ao_dist=dist, ao_strength=0.85,
          wear_amount=1.0, seed=seed, grime_scale=9.0, ground_dark=0.25)
    if emis:
        paint(emis)
