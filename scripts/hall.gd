class_name Hall
extends Node3D
## Зал за дверями лифта: пол, стены, реквизит и свет под тему этажа.

var floor_mm: MultiMeshInstance3D
var wall_mm: MultiMeshInstance3D
var props: Node3D
var sun: DirectionalLight3D
var lamps: Array[OmniLight3D] = []
var env: Environment
var _built := false
var _mat_floor: Material
var _mat_wall: Material
var _tile_mesh: Mesh
var _wall_mesh: Mesh
var _rng := RandomNumberGenerator.new()
var flash := 0.0

func setup(environment: Environment) -> void:
	env = environment
	var t := U.inst("res://models/env/floor_tile.glb")
	var w := U.inst("res://models/env/wall_seg.glb")
	_tile_mesh = (U.meshes(t)[0] as MeshInstance3D).mesh
	_wall_mesh = (U.meshes(w)[0] as MeshInstance3D).mesh
	_mat_floor = (U.meshes(t)[0] as MeshInstance3D).get_surface_override_material(0)
	_mat_wall = (U.meshes(w)[0] as MeshInstance3D).get_surface_override_material(0)
	t.free()
	w.free()
	floor_mm = _make_mm(_tile_mesh)
	var tr: Array = []
	for r in 6:
		for c in 5:
			tr.append(Transform3D(Basis(), Vector3(-8.0 + c * 4.0, 0, -3.43 - r * 4.0)))
	_fill(floor_mm, tr)
	wall_mm = _make_mm(_wall_mesh)
	var wt: Array = []
	# стена с кабиной, слева и справа от проёма
	for s in [-1, 1]:
		for i in 2:
			wt.append(Transform3D(Basis(), Vector3(s * (3.45 + i * 4.0), 0, -1.43 + 0.28)))
	# боковые стены
	for s in [-1, 1]:
		for i in 6:
			wt.append(Transform3D(Basis(Vector3.UP, deg_to_rad(90 * -s)), Vector3(s * 9.6, 0, -3.4 - i * 4.0)))
	# задняя
	for i in 5:
		wt.append(Transform3D(Basis(Vector3.UP, deg_to_rad(180)), Vector3(-8.0 + i * 4.0, 0, -23.4)))
	_fill(wall_mm, wt)
	props = Node3D.new()
	add_child(props)
	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-55, 0, 0)
	sun.light_energy = 0.8
	sun.shadow_enabled = false
	add_child(sun)
	for z in [-7.0, -15.0]:
		var l := OmniLight3D.new()
		l.position = Vector3(0, 4.2, z)
		l.omni_range = 13.0
		l.light_energy = 1.9
		l.shadow_enabled = false
		add_child(l)
		lamps.append(l)

func _make_mm(mesh: Mesh) -> MultiMeshInstance3D:
	var mmi := MultiMeshInstance3D.new()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mmi.multimesh = mm
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mmi)
	return mmi

func _fill(mmi: MultiMeshInstance3D, ts: Array) -> void:
	mmi.multimesh.instance_count = ts.size()
	for i in ts.size():
		mmi.multimesh.set_instance_transform(i, ts[i])

func build(floor_n: int) -> void:
	var th: Dictionary = Data.theme_for(floor_n)
	_rng.seed = floor_n * 7919 + 13
	for c in props.get_children():
		c.queue_free()
	# цвет стен и пола
	var tint: Color = th["tint"]
	for pair in [[floor_mm, _mat_floor], [wall_mm, _mat_wall]]:
		var mm: MultiMeshInstance3D = pair[0]
		var src: StandardMaterial3D = pair[1]
		var m := src.duplicate() as StandardMaterial3D
		m.albedo_color = tint
		mm.material_override = m
	env.fog_light_color = th["fog"]
	env.ambient_light_color = th["amb"]
	sun.light_color = th["light"]
	for l in lamps:
		l.light_color = th["light"]
	var names: Array = th["props"]
	var count := 16 + int(minf(floor_n, 60) * 0.1)
	var tries := 0
	var placed: Array = []
	while placed.size() < count and tries < 200:
		tries += 1
		var side := -1.0 if _rng.randf() < 0.5 else 1.0
		var x := side * _rng.randf_range(2.3, 8.4)
		var z := _rng.randf_range(-21.5, -3.2)
		if absf(x) < 3.0 and z > -8.0:
			continue
		var ok := true
		for p in placed:
			if Vector2(p.x - x, p.y - z).length() < 2.2:
				ok = false
				break
		if not ok:
			continue
		placed.append(Vector2(x, z))
		var nm: String = names[_rng.randi() % names.size()]
		var n := U.inst("res://models/env/%s.glb" % nm)
		n.position = Vector3(x, 0, z)
		n.rotation.y = _rng.randf() * TAU
		if nm in ["pillar", "tank", "fan", "beam", "pipes"]:
			n.rotation.y = 0 if nm == "pillar" else _rng.randf() * TAU
		props.add_child(n)
	# большая дверь в дальней стене
	var door := U.inst("res://models/env/door_big.glb")
	door.position = Vector3(0, 0, -23.1)
	door.rotation.y = PI
	props.add_child(door)

func _process(dt: float) -> void:
	if flash > 0.0:
		flash = maxf(0.0, flash - dt)
		for l in lamps:
			l.light_energy = 1.9 + flash * 6.0
	else:
		for l in lamps:
			l.light_energy = 1.9
