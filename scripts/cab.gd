class_name Cab
extends Node3D
## Кабина лифта: двери, кнопки, верстак с тремя гнёздами, экраны, свет, зоны опасности.

var model: Node3D
var doors: Array[Node3D] = []
var door_x0 := [0.0, 0.0]
var door_open_t := 0.0             # 0 закрыта, 1 открыта
var door_goal := 0.0
var btn_floor: Array[Node3D] = []
var btn_assemble: Node3D
var dock_rings: Array[Node3D] = []
var snaps: Array = []              # Item.Snap
var docks: Array = []              # 3 гнезда деталей
var racks: Array = []
var tray_pos := Vector3.ZERO
var lights: Array[OmniLight3D] = []
var light_base: Array[float] = []
var flicker_t := 0.0
var scr_door: Label3D
var scr_floor: Label3D
var scr_bench: Label3D
var scr_hint: Label3D
var scr_sign: Label3D
var _btn_mats: Array[StandardMaterial3D] = []
var _btn_sel := -1
var _asm_mat: StandardMaterial3D
var _zones: Array = []
var _t := 0.0
var _zone_mat: StandardMaterial3D

func setup() -> void:
	model = U.inst("res://models/cab.glb", false, true)
	add_child(model)
	for nm in ["DoorL", "DoorR"]:
		var d := U.find_exact(model, nm)
		doors.append(d)
	door_x0 = [doors[0].position.x, doors[1].position.x]
	for i in 3:
		var b := U.find_exact(model, "BtnFloor%d" % i)
		btn_floor.append(b)
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(0.1, 0.1, 0.1)
		m.emission_enabled = true
		m.emission = Data.FLOOR_KINDS[i]["c"]
		m.emission_energy_multiplier = 0.4
		(b as MeshInstance3D).material_override = m
		_btn_mats.append(m)
		dock_rings.append(U.find_exact(model, "DockRing%d" % i))
	btn_assemble = U.find_exact(model, "BtnAssemble")
	_asm_mat = StandardMaterial3D.new()
	_asm_mat.albedo_color = Color(0.1, 0.1, 0.1)
	_asm_mat.emission_enabled = true
	_asm_mat.emission = Color(0.3, 1.0, 0.5)
	_asm_mat.emission_energy_multiplier = 0.5
	(btn_assemble as MeshInstance3D).material_override = _asm_mat
	var kinds := ["h", "s", "d"]
	for i in 3:
		var s := Item.Snap.new()
		var p := U.find_exact(model, "DockPos%d" % i).position
		s.pos = p + Vector3(0, -0.005, 0)
		s.basis = Basis(Vector3.RIGHT, deg_to_rad(90))     # деталь стоит вертикально
		s.kind = kinds[i]
		s.radius = 0.2
		s.name = "dock%d" % i
		docks.append(s)
		snaps.append(s)
	for nm in ["RackA", "RackB"]:
		var s2 := Item.Snap.new()
		s2.pos = U.find_exact(model, nm).position + Vector3(-0.1, 0, 0)
		s2.basis = Basis()
		s2.kind = "w"
		s2.radius = 0.2
		s2.name = nm
		racks.append(s2)
		snaps.append(s2)
	tray_pos = U.find_exact(model, "TrayPos").position
	# экраны
	scr_door = _label(U.find_exact(model, "ScreenDoor").position, 0.0, 0.0017, 300, 40)
	scr_floor = _label(U.find_exact(model, "ScreenFloor").position + Vector3(0.012, 0, 0), 90.0, 0.0015, 340, 22)
	scr_bench = _label(U.find_exact(model, "ScreenBench").position + Vector3(-0.012, 0, 0), -90.0, 0.0013, 230, 22)
	scr_hint = _label(Vector3(1.26, 1.9, 0.05), -90.0, 0.0021, 420, 28)
	scr_hint.shaded = false
	scr_hint.no_depth_test = false
	scr_sign = _label(U.find_exact(model, "LabelFloor").position + Vector3(0.05, 0, 0), 90.0, 0.012, 200, 52)
	# свет
	for nm in ["LightMain", "LightBench", "LightConsole"]:
		var a := U.find_exact(model, nm)
		var l := OmniLight3D.new()
		l.position = a.position
		l.shadow_enabled = false
		match nm:
			"LightMain":
				l.light_energy = 1.7
				l.omni_range = 5.5
				l.light_color = Color(1.0, 0.93, 0.8)
			"LightBench":
				l.light_energy = 0.9
				l.omni_range = 2.6
				l.light_color = Color(1.0, 0.85, 0.65)
			_:
				l.light_energy = 0.8
				l.omni_range = 2.6
				l.light_color = Color(0.6, 1.0, 0.8)
		add_child(l)
		lights.append(l)
		light_base.append(l.light_energy)
	_zone_mat = U.unlit_mat(Color(1, 0.15, 0.1, 0.45))
	_zone_mat.no_depth_test = false

func _label(p: Vector3, yaw_deg: float, px: float, w: int, fs := 52) -> Label3D:
	var l := Label3D.new()
	l.position = p
	l.rotation_degrees.y = yaw_deg
	l.pixel_size = px
	l.width = w
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.font_size = fs
	l.outline_size = 4
	l.outline_modulate = Color(0, 0, 0, 0.8)
	l.shaded = false
	l.double_sided = false
	add_child(l)
	return l

func open_doors() -> void:
	door_goal = 1.0

func close_doors() -> void:
	door_goal = 0.0

func is_open() -> bool:
	return door_open_t > 0.95

func is_closed() -> bool:
	return door_open_t < 0.02

func select_button(i: int) -> void:
	_btn_sel = i

func press_anim(n: Node3D) -> void:
	var y0 := n.position.y
	var tw := create_tween()
	tw.tween_property(n, "position:y", y0 - 0.012, 0.05)
	tw.tween_property(n, "position:y", y0, 0.12)

func floor_button_pos(i: int) -> Vector3:
	return btn_floor[i].global_position + Vector3(0.05, 0.02, 0)

func assemble_button_pos() -> Vector3:
	return btn_assemble.global_position + Vector3(0, 0.04, 0)

func flicker(t: float) -> void:
	flicker_t = maxf(flicker_t, t)

func add_zone_rect(x0: float, x1: float, z0: float, z1: float) -> Dictionary:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(x1 - x0, 0.02, z1 - z0)
	mi.mesh = bm
	mi.material_override = _zone_mat.duplicate()
	mi.position = Vector3((x0 + x1) * 0.5, 0.035, (z0 + z1) * 0.5)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	var z := {"n": mi, "rect": Rect2(x0, z0, x1 - x0, z1 - z0), "circle": false}
	_zones.append(z)
	return z

func add_zone_circle(c: Vector2, r: float) -> Dictionary:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = r
	cm.bottom_radius = r
	cm.height = 0.02
	cm.radial_segments = 24
	cm.rings = 1
	mi.mesh = cm
	mi.material_override = _zone_mat.duplicate()
	mi.position = Vector3(c.x, 0.035, c.y)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	var z := {"n": mi, "c": c, "r": r, "circle": true}
	_zones.append(z)
	return z

func clear_zone(z: Dictionary) -> void:
	if z.is_empty():
		return
	var n: Node = z.get("n")
	if n != null and is_instance_valid(n):
		n.queue_free()
	_zones.erase(z)

func clear_all_zones() -> void:
	for z in _zones.duplicate():
		clear_zone(z)

func in_zone(z: Dictionary, p: Vector3) -> bool:
	if z.is_empty():
		return false
	if z["circle"]:
		return Vector2(p.x - z["c"].x, p.z - z["c"].y).length() < z["r"]
	var r: Rect2 = z["rect"]
	return p.x >= r.position.x and p.x <= r.end.x and p.z >= r.position.y and p.z <= r.end.y

func _process(dt: float) -> void:
	_t += dt
	var k := 1.0 - pow(0.001, dt)
	door_open_t = move_toward(door_open_t, door_goal, dt / 1.3)
	var e := smoothstep(0.0, 1.0, door_open_t)
	doors[0].position.x = door_x0[0] - 0.78 * e
	doors[1].position.x = door_x0[1] + 0.78 * e
	for i in 3:
		var base := 0.35
		if i == _btn_sel:
			base = 2.4 + sin(_t * 8.0) * 0.8
		elif _btn_sel < 0:
			base = 1.1 + sin(_t * 3.0 + i) * 0.5
		_btn_mats[i].emission_energy_multiplier = base
	_asm_mat.emission_energy_multiplier = 0.9 + sin(_t * 4.0) * 0.4
	if flicker_t > 0.0:
		flicker_t -= dt
		for i in lights.size():
			lights[i].light_energy = light_base[i] * (0.15 + randf() * 0.85 if randf() < 0.6 else 1.0)
	else:
		for i in lights.size():
			lights[i].light_energy = lerpf(lights[i].light_energy, light_base[i], k)
	for z in _zones:
		var m := (z["n"] as MeshInstance3D).material_override as StandardMaterial3D
		m.albedo_color.a = 0.28 + (sin(_t * 14.0) * 0.5 + 0.5) * 0.3
