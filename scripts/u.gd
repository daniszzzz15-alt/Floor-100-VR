class_name U
extends RefCounted
## Небольшие общие помощники: загрузка моделей, подстройка материалов, поиск узлов.

static var _scenes := {}
static var _mats := {}
static var _merged := {}
static var emit_scale := 0.38

static func scene(path: String) -> PackedScene:
	if not _scenes.has(path):
		_scenes[path] = load(path)
	return _scenes[path]

## Экземпляр модели из .glb с подправленными материалами.
## unique=true — материалы свои у каждого экземпляра (для вспышек у врагов).
static func inst(path: String, unique := false, merge := false) -> Node3D:
	var n: Node3D = scene(path).instantiate()
	tune(n, unique, merge, path)
	return n

static func tune(root: Node, unique := false, merge := false, key := "") -> void:
	var stack: Array = [root]
	while not stack.is_empty():
		var x: Node = stack.pop_back()
		for c in x.get_children():
			stack.append(c)
		if x is MeshInstance3D:
			var mi := x as MeshInstance3D
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if mi.mesh == null:
				continue
			if merge:
				var mk := key + ":" + mi.name
				if not _merged.has(mk):
					_merged[mk] = _merge_mesh(mi.mesh)
				mi.mesh = _merged[mk]
			for i in mi.mesh.get_surface_count():
				var src := mi.mesh.surface_get_material(i)
				if src is StandardMaterial3D:
					mi.set_surface_override_material(i, _tuned(src as StandardMaterial3D, unique))

static func _tuned(src: StandardMaterial3D, unique: bool) -> Material:
	var k := src.resource_name + ("#%d" % src.get_instance_id())
	if not unique and _mats.has(k):
		return _mats[k]
	var m := src.duplicate() as StandardMaterial3D
	if m.emission_enabled:
		m.emission_energy_multiplier = src.emission_energy_multiplier * emit_scale
	if m.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.metallic = minf(m.metallic, 0.8)
	m.metallic_specular = 0.4
	if not unique:
		_mats[k] = m
	return m

## Склеивает поверхности с похожим материалом: меньше вызовов отрисовки на Quest.
static func _merge_mesh(mesh: Mesh) -> Mesh:
	var groups := {}
	var order: Array = []
	for i in mesh.get_surface_count():
		var m := mesh.surface_get_material(i) as StandardMaterial3D
		var key := "x%d" % i
		if m != null and not m.emission_enabled and m.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED:
			var metal := "M" if m.metallic > 0.6 else "m"
			var rough := "s" if m.roughness < 0.3 else ("r" if m.roughness > 0.65 else "n")
			key = metal + rough
		if not groups.has(key):
			groups[key] = []
			order.append(key)
		groups[key].append(i)
	var out := ArrayMesh.new()
	for key in order:
		var ids: Array = groups[key]
		var first := mesh.surface_get_material(ids[0]) as StandardMaterial3D
		var verts := PackedVector3Array()
		var norms := PackedVector3Array()
		var cols := PackedColorArray()
		var idx := PackedInt32Array()
		for s in ids:
			var a := mesh.surface_get_arrays(s)
			var base := verts.size()
			verts.append_array(a[Mesh.ARRAY_VERTEX])
			if a[Mesh.ARRAY_NORMAL] != null:
				norms.append_array(a[Mesh.ARRAY_NORMAL])
			if a[Mesh.ARRAY_COLOR] != null:
				cols.append_array(a[Mesh.ARRAY_COLOR])
			var ia: PackedInt32Array = a[Mesh.ARRAY_INDEX]
			for v in ia:
				idx.append(v + base)
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = verts
		if norms.size() == verts.size():
			arrays[Mesh.ARRAY_NORMAL] = norms
		if cols.size() == verts.size():
			arrays[Mesh.ARRAY_COLOR] = cols
		arrays[Mesh.ARRAY_INDEX] = idx
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var mat: StandardMaterial3D = first.duplicate()
		if ids.size() > 1 and not first.emission_enabled and first.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED:
			var met := 0.0
			var rou := 0.0
			for s in ids:
				var mm := mesh.surface_get_material(s) as StandardMaterial3D
				met += mm.metallic
				rou += mm.roughness
			mat.metallic = met / ids.size()
			mat.roughness = rou / ids.size()
		out.surface_set_material(out.get_surface_count() - 1, mat)
	return out

static func find(root: Node, prefix: String) -> Node3D:
	if root.name.begins_with(prefix) and root is Node3D:
		return root as Node3D
	for c in root.get_children():
		var r := find(c, prefix)
		if r != null:
			return r
	return null

static func find_exact(root: Node, nm: String) -> Node3D:
	if String(root.name) == nm and root is Node3D:
		return root as Node3D
	for c in root.get_children():
		var r := find_exact(c, nm)
		if r != null:
			return r
	return null

static func find_all(root: Node, prefix: String, out: Array = []) -> Array:
	if root.name.begins_with(prefix) and root is Node3D:
		out.append(root)
	for c in root.get_children():
		find_all(c, prefix, out)
	return out

static func meshes(root: Node, out: Array = []) -> Array:
	if root is MeshInstance3D:
		out.append(root)
	for c in root.get_children():
		meshes(c, out)
	return out

static func unlit_mat(color: Color, additive := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = color
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	if additive:
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m

static func seg_dist2(p: Vector3, a: Vector3, b: Vector3) -> float:
	var ab := b - a
	var l2 := ab.length_squared()
	var t := 0.0 if l2 < 0.000001 else clampf((p - a).dot(ab) / l2, 0.0, 1.0)
	return p.distance_squared_to(a + ab * t)

static func closest_on_seg(p: Vector3, a: Vector3, b: Vector3) -> Vector3:
	var ab := b - a
	var l2 := ab.length_squared()
	var t := 0.0 if l2 < 0.000001 else clampf((p - a).dot(ab) / l2, 0.0, 1.0)
	return a + ab * t

static func rand_in(r: RandomNumberGenerator, a: float, b: float) -> float:
	return r.randf_range(a, b)
