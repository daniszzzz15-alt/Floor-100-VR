"""Общая библиотека моделирования для «Этаж −100».

Всё делается в Blender (bpy): примитивы собираются через bmesh, края скругляются,
нормали сглаживаются по углу, а цвет рисуется в вершинах: базовый цвет материала,
затенение от соседних деталей (AO), износ кромок и грязь. Так модели выглядят
«плёночно-металлическими» без текстур и дёшево рисуются на Quest 2.

Договорённости (координаты Blender):
  * +Y модели = «вперёд» (в Godot это -Z, то есть вперёд по взгляду);
  * +Z = вверх;
  * детали оружия: начало в основании, вытянуты вдоль +Y, пустышка «Out» на дальнем конце.
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------- цвета

def srgb(h):
    """'#RRGGBB' -> линейный (r,g,b)."""
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


PAL = {}   # имя материала -> параметры


def M(name, color, metal=0.0, rough=0.55, wear=None, emit=None, estr=0.0,
      alpha=1.0, grime=1.0, noise_amp=0.10):
    """Описать материал. color/wear/emit — '#RRGGBB'."""
    PAL[name] = dict(color=srgb(color), metal=metal, rough=rough,
                     wear=srgb(wear) if wear else None,
                     emit=srgb(emit) if emit else None, estr=estr,
                     alpha=alpha, grime=grime, noise=noise_amp)
    return name


_mat_cache = {}


def get_material(name):
    if name in _mat_cache:
        return _mat_cache[name]
    p = PAL[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Metallic'].default_value = p['metal']
    bsdf.inputs['Roughness'].default_value = p['rough']
    if p['emit'] is not None and p['estr'] > 0:
        bsdf.inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1)
        bsdf.inputs['Emission Color'].default_value = (*p['emit'], 1)
        bsdf.inputs['Emission Strength'].default_value = p['estr']
    else:
        bsdf.inputs['Base Color'].default_value = (1, 1, 1, 1)
        ca = nt.nodes.new('ShaderNodeVertexColor')
        ca.layer_name = 'Col'
        nt.links.new(ca.outputs['Color'], bsdf.inputs['Base Color'])
    if p['alpha'] < 1.0:
        bsdf.inputs['Alpha'].default_value = p['alpha']
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    _mat_cache[name] = m
    return m


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mat_cache.clear()


# ---------------------------------------------------------------- построитель

class B:
    """Собирает один меш из примитивов. Все размеры в метрах."""

    GW = 0.02   # ширина фаски при весе 1.0

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []
        self.bw = self.bm.edges.layers.float.new('bevel_weight_edge')
        self.recalc = True
        self.created = []   # вершины в порядке создания (порядок bm.verts ненадёжен)

    # -- служебное
    def _mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _place(self, verts, m, loc, rot, scale, bevel):
        mat = Matrix.LocRotScale(Vector(loc), Euler([math.radians(a) for a in rot], 'XYZ'),
                                 Vector(scale))
        bmesh.ops.transform(self.bm, matrix=mat, verts=verts)
        self.created.extend(verts)
        mi = self._mi(m)
        faces = set()
        for v in verts:
            for f in v.link_faces:
                faces.add(f)
        for f in faces:
            if f.material_index == 0 and not getattr(f, '_set', False):
                pass
        for f in faces:
            f.material_index = mi
            if bevel > 0:
                for e in f.edges:
                    e[self.bw] = min(1.0, bevel / self.GW)
        return faces

    # -- примитивы
    def box(self, size, loc=(0, 0, 0), rot=(0, 0, 0), m='steel', bevel=0.0):
        r = bmesh.ops.create_cube(self.bm, size=1.0)
        return self._place(r['verts'], m, loc, rot, size, bevel)

    def cyl(self, r, h, loc=(0, 0, 0), rot=(0, 0, 0), m='steel', seg=16, r2=None,
            bevel=0.0, caps=True, sc=(1, 1, 1)):
        """Цилиндр/конус вдоль локальной Z, центр в loc."""
        r2 = r if r2 is None else r2
        res = bmesh.ops.create_cone(self.bm, cap_ends=caps, cap_tris=False, segments=seg,
                                    radius1=r, radius2=r2, depth=h)
        return self._place(res['verts'], m, loc, rot, sc, bevel)

    def sph(self, r, loc=(0, 0, 0), m='steel', seg=16, rings=10, sc=(1, 1, 1),
            rot=(0, 0, 0)):
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=rings, radius=r)
        return self._place(res['verts'], m, loc, rot, sc, 0.0)

    def lathe(self, prof, loc=(0, 0, 0), rot=(0, 0, 0), seg=24, m='steel', bevel=0.0,
              sc=(1, 1, 1), close=True):
        """Тело вращения. prof — список (радиус, z) снизу вверх. Ось — локальная Z."""
        bm = self.bm
        rings = []
        for (rad, z) in prof:
            if rad < 1e-7:
                v = bm.verts.new((0.0, 0.0, z))
                rings.append([v] * seg)
                continue
            ring = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                ring.append(bm.verts.new((rad * math.cos(a), rad * math.sin(a), z)))
            rings.append(ring)
        allv = list({id(v): v for r_ in rings for v in r_}.values())
        for k in range(len(rings) - 1):
            for i in range(seg):
                quad = [rings[k][i], rings[k][(i + 1) % seg],
                        rings[k + 1][(i + 1) % seg], rings[k + 1][i]]
                uniq = []
                for v in quad:
                    if not any(v is u for u in uniq):
                        uniq.append(v)
                if len(uniq) >= 3:
                    try:
                        bm.faces.new(uniq)
                    except ValueError:
                        pass
        if close:
            for ring, up in ((rings[0], False), (rings[-1], True)):
                if prof[0 if not up else -1][0] > 1e-6:
                    try:
                        bm.faces.new(ring if up else list(reversed(ring)))
                    except ValueError:
                        pass
        return self._place(allv, m, loc, rot, sc, bevel)

    def prism(self, pts, depth, loc=(0, 0, 0), rot=(0, 0, 0), m='steel', bevel=0.0,
              center=True, sc=(1, 1, 1)):
        """Многоугольник (список (x,y), против часовой) выдавлен вдоль Z на depth."""
        bm = self.bm
        z0 = -depth / 2 if center else 0.0
        z1 = depth / 2 if center else depth
        lo = [bm.verts.new((x, y, z0)) for x, y in pts]
        hi = [bm.verts.new((x, y, z1)) for x, y in pts]
        n = len(pts)
        try:
            bm.faces.new(list(reversed(lo)))
            bm.faces.new(hi)
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
            except ValueError:
                pass
        return self._place(lo + hi, m, loc, rot, sc, bevel)

    def prism_yz(self, pts, depth, x=0.0, m='steel', bevel=0.0):
        """Многоугольник в плоскости YZ (список (y,z), против часовой, если смотреть с +X),
        выдавлен по X на depth, центр по X = x."""
        return self.prism([(-z, y) for (y, z) in pts], depth, loc=(x, 0, 0), rot=(0, 90, 0),
                          m=m, bevel=bevel)

    def prism_xz(self, pts, depth, y=0.0, m='steel', bevel=0.0):
        """Многоугольник в плоскости XZ (список (x,z), против часовой, если смотреть с -Y),
        выдавлен по Y на depth, центр по Y = y."""
        return self.prism([(x, -z) for (x, z) in reversed(pts)], depth, loc=(0, y, 0),
                          rot=(-90, 0, 0), m=m, bevel=bevel)

    def group_start(self):
        return len(self.created)

    def group_xform(self, n0, loc=(0, 0, 0), rotz=0.0):
        """Повернуть вокруг Z и сдвинуть всё, что создано после group_start."""
        vs = [v for v in self.created[n0:] if v.is_valid]
        mat = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(rotz), 4, 'Z')
        bmesh.ops.transform(self.bm, matrix=mat, verts=vs)

    def prism_xy(self, pts, depth, z=0.0, m='steel', bevel=0.0):
        """Многоугольник в плоскости XY, выдавлен по Z."""
        return self.prism(pts, depth, loc=(0, 0, z), rot=(0, 0, 0), m=m, bevel=bevel)

    def tube(self, pts, r, m='steel', seg=8, loc=(0, 0, 0), rot=(0, 0, 0), caps=True,
             radii=None, bevel=0.0):
        """Труба по ломаной (список точек). radii — необязательные радиусы по точкам."""
        bm = self.bm
        pts = [Vector(p) for p in pts]
        rings = []
        for i, p in enumerate(pts):
            if i == 0:
                t = pts[1] - pts[0]
            elif i == len(pts) - 1:
                t = pts[-1] - pts[-2]
            else:
                t = (pts[i + 1] - pts[i - 1])
            t.normalize()
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.95 else Vector((1, 0, 0))
            u = t.cross(ref).normalized()
            w = t.cross(u).normalized()
            rr = radii[i] if radii else r
            ring = []
            for k in range(seg):
                a = 2 * math.pi * k / seg
                ring.append(bm.verts.new(p + (u * math.cos(a) + w * math.sin(a)) * rr))
            rings.append(ring)
        for k in range(len(rings) - 1):
            for i in range(seg):
                a, b = rings[k][i], rings[k][(i + 1) % seg]
                c, d = rings[k + 1][(i + 1) % seg], rings[k + 1][i]
                try:
                    bm.faces.new((a, b, c, d))
                except ValueError:
                    pass
        if caps:
            for ring, rev in ((rings[0], True), (rings[-1], False)):
                try:
                    bm.faces.new(list(reversed(ring)) if rev else ring)
                except ValueError:
                    pass
        allv = [v for r_ in rings for v in r_]
        return self._place(allv, m, loc, rot, (1, 1, 1), bevel)

    def torus(self, R, r, loc=(0, 0, 0), rot=(0, 0, 0), m='steel', seg=24, rseg=10,
              arc=360.0, sc=(1, 1, 1)):
        """Тор (или его дуга) в плоскости XY."""
        bm = self.bm
        rings = []
        full = arc >= 359.9
        n = seg if full else seg + 1
        for i in range(n):
            a = math.radians(arc) * i / seg
            cx, cy = math.cos(a), math.sin(a)
            ring = []
            for k in range(rseg):
                b = 2 * math.pi * k / rseg
                rad = R + r * math.cos(b)
                ring.append(bm.verts.new((rad * cx, rad * cy, r * math.sin(b))))
            rings.append(ring)
        cnt = seg if full else seg
        for i in range(cnt):
            r0, r1 = rings[i], rings[(i + 1) % n]
            for k in range(rseg):
                try:
                    bm.faces.new((r0[k], r0[(k + 1) % rseg], r1[(k + 1) % rseg], r1[k]))
                except ValueError:
                    pass
        if not full:
            for ring, rev in ((rings[0], True), (rings[-1], False)):
                try:
                    bm.faces.new(list(reversed(ring)) if rev else ring)
                except ValueError:
                    pass
        allv = [v for r_ in rings for v in r_]
        return self._place(allv, m, loc, rot, sc, 0.0)

    def mesh(self, verts, faces, m='steel', loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1),
             bevel=0.0):
        bm = self.bm
        vs = [bm.verts.new(v) for v in verts]
        for f in faces:
            try:
                bm.faces.new([vs[i] for i in f])
            except ValueError:
                pass
        return self._place(vs, m, loc, rot, sc, bevel)

    def grid_floor(self, w, d, nx, ny, loc=(0, 0, 0), m='steel', z_fn=None):
        """Плоская сетка w×d, нормаль вверх."""
        bm = self.bm
        vs = []
        for j in range(ny + 1):
            row = []
            for i in range(nx + 1):
                x = -w / 2 + w * i / nx
                y = -d / 2 + d * j / ny
                z = z_fn(x, y) if z_fn else 0.0
                row.append(bm.verts.new((x, y, z)))
            vs.append(row)
        for j in range(ny):
            for i in range(nx):
                try:
                    bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
                except ValueError:
                    pass
        allv = [v for r_ in vs for v in r_]
        return self._place(allv, m, loc, (0, 0, 0), (1, 1, 1), 0.0)

    # -- итог
    def build(self, bevel=True, bevel_segs=2, smooth_angle=38.0, collection=None):
        bm = self.bm
        if self.recalc:
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        mesh = bpy.data.meshes.new(self.name)
        for mname in self.mats:
            mesh.materials.append(get_material(mname))
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        (collection or bpy.context.scene.collection).objects.link(obj)
        if bevel and any(True for _ in mesh.attributes if _.name == 'bevel_weight_edge'):
            mod = obj.modifiers.new('bev', 'BEVEL')
            mod.width = self.GW
            mod.segments = bevel_segs
            mod.limit_method = 'WEIGHT'
            mod.profile = 0.6
            mod.harden_normals = False
            apply_modifiers(obj)
        smooth_by_angle(obj, smooth_angle)
        return obj


def apply_modifiers(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    new = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
    old = obj.data
    mats = [s for s in old.materials]
    obj.modifiers.clear()
    obj.data = new
    if len(new.materials) != len(mats):
        for s in mats:
            new.materials.append(s)
    bpy.data.meshes.remove(old)


def smooth_by_angle(obj, deg):
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    lim = math.radians(deg)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.calc_face_angle(0.0) < lim
        else:
            e.smooth = False
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me)
    bm.free()


def subdivide_long(obj, max_len):
    """Разрезать длинные рёбра, чтобы вершинный AO был достаточно подробным."""
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    for _ in range(4):
        long_e = [e for e in bm.edges if e.calc_length() > max_len and len(e.link_faces) >= 1]
        if not long_e:
            break
        bmesh.ops.subdivide_edges(bm, edges=long_e, cuts=1, use_grid_fill=True)
    bm.to_mesh(me)
    bm.free()


# ---------------------------------------------------------------- сочленения / иерархия

def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.empty_display_type = 'PLAIN_AXES'
    o.empty_display_size = 0.05
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]
    if parent is not None:
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
        # положение задано в мировых координатах модели
        o.location = Vector(loc) - parent.location if parent.type == 'EMPTY' or True else loc
    return o


def rebase(obj, pivot, parent=None):
    """Сдвинуть начало объекта в точку pivot (мировые координаты модели), прицепить к parent."""
    pv = Vector(pivot)
    me = obj.data
    me.transform(Matrix.Translation(-pv))
    obj.location = pv
    if parent is not None:
        obj.parent = parent
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.location = pv - parent.matrix_world.translation
    return obj


def joint(name, pivot, parent=None):
    """Пустышка-сустав в мировых координатах модели. Дети задаются через rebase(obj, pivot, joint)."""
    o = bpy.data.objects.new(name, None)
    o.empty_display_type = 'ARROWS'
    o.empty_display_size = 0.04
    bpy.context.scene.collection.objects.link(o)
    o.location = Vector(pivot) - (parent.matrix_world.translation if parent else Vector())
    if parent is not None:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    return o


# ---------------------------------------------------------------- раскраска вершин

_hemi = []


def _hemisphere(n=24):
    global _hemi
    if len(_hemi) == n:
        return _hemi
    out = []
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = (i + 0.5) / n
        r = math.sqrt(max(0.0, 1 - z * z))
        a = ga * i
        out.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    _hemi = out
    return out


def paint(objs, ao_rays=20, ao_dist=0.6, ao_strength=0.85, wear_amount=1.0, seed=1,
          grime_scale=5.0, ground_dark=0.0):
    """Нарисовать цвет в вершинах: материал × AO × износ × грязь."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    # общий BVH в мировых координатах
    verts, tris = [], []
    for o in objs:
        me = o.data
        mw = o.matrix_world
        base = len(verts)
        verts.extend([mw @ v.co for v in me.vertices])
        me.calc_loop_triangles()
        for t in me.loop_triangles:
            tris.append((base + t.vertices[0], base + t.vertices[1], base + t.vertices[2]))
    bvh = BVHTree.FromPolygons(verts, tris, epsilon=1e-5)
    hemi = _hemisphere(ao_rays)
    rnd = random.Random(seed)
    for o in objs:
        me = o.data
        mw = o.matrix_world
        nmat = mw.to_3x3().inverted().transposed()
        # выпуклость рёбер по вершинам
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        edge_amt = [0.0] * len(bm.verts)
        for e in bm.edges:
            if len(e.link_faces) == 2:
                ang = e.calc_face_angle(0.0)
                if e.is_convex and ang > math.radians(8):
                    amt = min(1.0, ang / math.radians(75))
                    for v in e.verts:
                        edge_amt[v.index] = max(edge_amt[v.index], amt)
        bm.free()
        mats = [m.name if m else None for m in me.materials]
        attr = me.color_attributes.get('Col')
        if attr is not None:
            me.color_attributes.remove(attr)
        attr = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
        cols = [0.0] * (len(me.loops) * 4)
        polys = me.polygons
        for poly in polys:
            mname = mats[poly.material_index] if poly.material_index < len(mats) else None
            p = PAL.get(mname)
            if p is None:
                continue
            for li in poly.loop_indices:
                loop = me.loops[li]
                vi = loop.vertex_index
                co = mw @ me.vertices[vi].co
                n = (nmat @ loop.normal).normalized() if loop.normal.length > 0 else \
                    (nmat @ poly.normal).normalized()
                # AO
                if p['emit'] is not None and p['estr'] > 0:
                    cols[li * 4:li * 4 + 4] = (0.02, 0.02, 0.02, 1.0)
                    continue
                q = Quaternion_track(n)
                hit = 0.0
                org = co + n * 0.004
                for d in hemi:
                    dirv = q @ d
                    res = bvh.ray_cast(org, dirv, ao_dist)
                    if res[0] is not None:
                        hit += 1.0 - res[3] / ao_dist
                ao = 1.0 - ao_strength * hit / len(hemi)
                ao = max(0.12, ao)
                # лёгкая тень снизу (земля/пол)
                ao *= 1.0 - ground_dark * max(0.0, -n.z) * 0.5
                col = Vector(p['color'])
                # износ кромок
                w = edge_amt[vi] * wear_amount
                if w > 0:
                    nz = noise.noise(co * 18.0 + Vector((seed * 3.1, 0, 0)))
                    w = max(0.0, min(1.0, w * (0.55 + 0.9 * (nz + 0.5))))
                    wc = Vector(p['wear']) if p['wear'] else (col * 1.8 + Vector((0.06, 0.06, 0.06)))
                    col = col.lerp(wc, w * 0.85)
                # грязь и пятна
                g = noise.fractal(co * grime_scale + Vector((seed * 7.7, 1.3, 2.1)), 1.0, 2.0, 3)
                gk = 1.0 - p['noise'] * p['grime'] * (0.5 + g)
                streak = noise.noise(Vector((co.x * 9.0, co.y * 9.0, co.z * 1.4 + seed)))
                gk *= 1.0 - 0.06 * p['grime'] * max(0.0, streak)
                col = col * ao * max(0.4, min(1.15, gk))
                cols[li * 4:li * 4 + 4] = (col.x, col.y, col.z, 1.0)
        attr.data.foreach_set('color', cols)
        me.color_attributes.active_color = attr
        me.color_attributes.render_color_index = list(me.color_attributes.keys()).index('Col')


def Quaternion_track(n):
    """Кватернион, переводящий +Z в направление n (без вырождения у осей)."""
    up = 'X' if abs(n.y) > 0.9 else 'Y'
    return n.to_track_quat('Z', up)


# ---------------------------------------------------------------- экспорт и превью

def export_glb(path, objs=None, selected_only=True):
    bpy.ops.object.select_all(action='DESELECT')
    targets = objs if objs is not None else list(bpy.context.scene.objects)
    for o in targets:
        o.select_set(True)
    bpy.context.view_layer.objects.active = targets[0]
    kw = dict(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
              export_yup=True, export_cameras=False, export_lights=False,
              export_texcoords=False, export_normals=True, export_image_format='NONE')
    for name, val in (('export_vertex_color', 'ACTIVE'),
                      ('export_active_vertex_color_when_no_material', True),
                      ('export_all_vertex_colors', False),
                      ('export_animations', False),
                      ('export_skins', False),
                      ('export_morph', False),
                      ('export_extras', False)):
        try:
            if name in bpy.ops.export_scene.gltf.get_rna_type().properties:
                kw[name] = val
        except Exception:
            pass
    bpy.ops.export_scene.gltf(**kw)


def save_blend(path):
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)


def preview(path, objs=None, angles=((35, 25), (215, 25)), size=(640, 480), dist=None,
            target=None, samples=24, bg=(0.07, 0.08, 0.10), fov=40, light_energy=700,
            cams=None, lights=None):
    """Отрендерить превью Cycles (CPU). angles — список (азимут°, возвышение°)."""
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    try:
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'Filmic' if 'Filmic' in \
        sc.view_settings.bl_rna.properties['view_transform'].enum_items.keys() else 'AgX'
    sc.view_settings.look = 'None'
    world = bpy.data.worlds.new('w')
    world.use_nodes = True
    nt = world.node_tree
    bgn = nt.nodes['Background']
    bgn.inputs['Color'].default_value = (*bg, 1)
    bgn.inputs['Strength'].default_value = 1.0
    sc.world = world
    targets = objs if objs is not None else [o for o in sc.objects if o.type == 'MESH']
    pts = []
    for o in targets:
        if o.type == 'MESH':
            for c in o.bound_box:
                pts.append(o.matrix_world @ Vector(c))
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = Vector(target) if target else (mn + mx) / 2
    rad = (mx - mn).length / 2
    d = dist or rad / math.tan(math.radians(fov) / 2) * 1.05
    cam_data = bpy.data.cameras.new('cam')
    cam_data.angle = math.radians(fov)
    cam = bpy.data.objects.new('cam', cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    # свет
    for nm, loc, en, col in (('key', (4, -4, 6), light_energy, (1.0, 0.95, 0.88)),
                              ('fill', (-5, -2, 3), light_energy * 0.35, (0.7, 0.8, 1.0)),
                              ('rim', (0, 5, 4), light_energy * 0.5, (1.0, 0.9, 0.8))):
        ld = bpy.data.lights.new(nm, 'AREA')
        ld.energy = en * (rad / 1.2) ** 2
        ld.size = 4
        lo = bpy.data.objects.new(nm, ld)
        lo.location = ctr + Vector(loc) * (rad / 1.5)
        sc.collection.objects.link(lo)
        tr = (ctr - lo.location).to_track_quat('-Z', 'Y')
        lo.rotation_euler = tr.to_euler()
    outs = []
    if cams is not None:
        for nm in ('key', 'fill', 'rim'):
            bpy.data.objects.remove(bpy.data.objects[nm])
        for li, (loc, en, col) in enumerate(lights or []):
            ld = bpy.data.lights.new(f'pl{li}', 'POINT')
            ld.energy = en
            ld.color = col
            ld.shadow_soft_size = 0.15
            lo = bpy.data.objects.new(f'pl{li}', ld)
            lo.location = loc
            sc.collection.objects.link(lo)
        for i, (loc, tgt, cfov) in enumerate(cams):
            cam_data.angle = math.radians(cfov)
            cam.location = Vector(loc)
            cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
            fn = path.replace('.png', f'_{i}.png')
            sc.render.filepath = fn
            bpy.ops.render.render(write_still=True)
            outs.append(fn)
        return outs
    for i, (az, el) in enumerate(angles):
        a, e = math.radians(az), math.radians(el)
        cam.location = ctr + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e),
                                     math.sin(e))) * d
        cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
        fn = path.replace('.png', f'_{i}.png')
        sc.render.filepath = fn
        bpy.ops.render.render(write_still=True)
        outs.append(fn)
    return outs
