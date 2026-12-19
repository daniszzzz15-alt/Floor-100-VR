class_name Boss
extends Node3D
## Босс этажа: бьёт по зонам на полу кабины, потом открывает три слабых места.

var kind := "warden"
var game
var floor_n := 10
var model: Node3D
var alive := true
var state := "enter"
var st := 0.0
var exposed := false
var weak: Array = []              # [{pos (локально), hp, max, alive, glow}]
var uid := 0
var hit_cd := {}
var radius := 1.2
var strikes := 0
var strikes_need := 2
var zones: Array = []
var pattern: Array = []
var anchors := {}
var _t := 0.0
var _mats: Array = []
var _flash := 0.0
var _summon := 0
var _fanfare := false
var dmg_mul := 1.0
var speed_mul := 1.0
var scl := 0.8
var _death_t := 0.0
const HOME_Z := -8.5
const LEAN_Z := -2.6
var total_hp := 1.0
var _ring_l: MeshInstance3D

func setup(g, k: String, fl: int) -> void:
	game = g
	kind = k
	floor_n = fl
	var final := fl >= Data.MAX_FLOOR
	model = U.inst(Data.BOSSES[k]["model"], true)
	add_child(model)
	scl = 0.95 if final else 0.8
	model.scale = Vector3.ONE * scl
	rotation.y = PI
	position = Vector3(0, 0, -15.0)
	uid = randi()
	dmg_mul = 1.0 + fl * 0.012 + (0.4 if final else 0.0)
	speed_mul = 1.0 + minf(fl, 100) * 0.004
	var each := (150.0 + fl * 8.0) * (1.8 if final else 1.0)
	var local: Array = {
		"warden": [Vector3(-0.9, 1.75, -1.1), Vector3(0.9, 1.75, -1.1), Vector3(0, 2.45, -1.0)],
		"sawcrab": [Vector3(-0.9, 1.7, -1.05), Vector3(0.9, 1.7, -1.05), Vector3(0, 2.15, -1.0)],
		"foreman": [Vector3(-0.55, 2.0, -0.8), Vector3(0.55, 2.0, -0.8), Vector3(0, 2.5, -0.95)],
	}[k]
	for i in 3:
		var gm := SphereMesh.new()
		gm.radius = 0.17
		gm.height = 0.34
		gm.radial_segments = 10
		gm.rings = 6
		var m := U.unlit_mat(Color(1.0, 0.55, 0.15, 1.0))
		m.cull_mode = BaseMaterial3D.CULL_BACK
		gm.material = m
		var mi := MeshInstance3D.new()
		mi.mesh = gm
		mi.position = local[i]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		model.add_child(mi)
		weak.append({"pos": local[i], "hp": each, "max": each, "alive": true, "glow": mi, "mat": m})
		var old := U.find_exact(model, "GlowWeak%d" % i)
		if old != null:
			old.visible = false
	total_hp = each * 3.0
	for nm in ["ClawL", "ClawR", "Eye", "ArmL", "ArmR", "SawL", "SawR", "Core", "Head"]:
		var n := U.find_exact(model, nm)
		if n != null:
			anchors[nm] = n
	for mi in U.meshes(model):
		for i in (mi as MeshInstance3D).mesh.get_surface_count():
			var mm := (mi as MeshInstance3D).get_surface_override_material(i)
			if mm is StandardMaterial3D and not (mm as StandardMaterial3D).emission_enabled:
				_mats.append(mm)
	strikes_need = 2
	game.sfx.play("roar", Vector3(0, 1.5, -10.0), 4.0, 0.8)

func hit_spheres() -> Array:
	var out: Array = []
	for i in 3:
		var w = weak[i]
		if w["alive"]:
			out.append({"c": model.global_transform * (w["pos"] as Vector3), "r": 0.34, "m": 1.0, "sh": false, "e": self, "w": i})
	out.append({"c": global_position + Vector3(0, 1.4, 0), "r": 1.3, "m": 0.0, "sh": false, "e": self, "w": -1})
	return out

func hp_frac() -> float:
	var s := 0.0
	for w in weak:
		if w["alive"]:
			s += w["hp"]
	return s / total_hp

func take_weapon_hit(s: Dictionary, info: Dictionary) -> void:
	if not alive or state == "enter" or state == "dying":
		return
	var wi: int = s["w"]
	if wi < 0 or not exposed:
		game.fx.spark(info["pos"], Color(0.8, 0.9, 1.0), 8, 0.8)
		game.sfx.play("hit_shield", info["pos"], -4.0)
		if info["dmg"] > 5.0:
			game.fx.text(info["pos"] + Vector3(0, 0.3, 0), "БРОНЯ", Color(0.7, 0.8, 1.0), 0.8)
		return
	var w = weak[wi]
	var amount: float = info["dmg"] * 1.2
	if (info.get("tags", []) as Array).has("precise"):
		amount *= 1.6
	w["hp"] -= amount
	_flash = 0.1
	game.fx.spark(info["pos"], Color(1, 0.6, 0.2), 16, 1.3)
	game.fx.text(info["pos"] + Vector3(0, 0.3, 0), "%d" % int(round(amount)), Color(1, 0.55, 0.25), 1.2)
	game.sfx.play("break", info["pos"], -4.0, 1.4)
	if w["hp"] <= 0.0:
		w["alive"] = false
		(w["glow"] as Node3D).visible = false
		var wp: Vector3 = model.global_transform * (w["pos"] as Vector3)
		game.fx.gibs(wp, 10, 1.8)
		game.fx.spark(wp, Color(1, 0.8, 0.4), 14, 2.0)
		game.fx.ring(wp, Color(1, 0.5, 0.2), 2.0, 0.5)
		game.sfx.play("boom", wp, 2.0)
		game.cab.flicker(0.5)
		var left := 0
		for x in weak:
			if x["alive"]:
				left += 1
		if left == 0:
			die()
		else:
			strikes_need = 2 if left == 3 else 1
			_set_state("retreat")

func damage(amount: float, pos: Vector3, dir: Vector3, info := {}) -> void:
	pass

func _set_state(s: String) -> void:
	state = s
	st = 0.0

func die() -> void:
	if not alive:
		return
	alive = false
	exposed = false
	_death_t = 0.0
	state = "dying"
	game.cab.clear_all_zones()
	zones.clear()
	game.on_boss_died(self)
	game.sfx.play("boom_big", global_position + Vector3(0, 1.5, 0), 6.0)

func _physics_process(dt: float) -> void:
	if game.paused:
		return
	_t += dt
	st += dt
	_flash = maxf(0.0, _flash - dt)
	var a := _flash * 8.0
	for m in _mats:
		var sm := m as StandardMaterial3D
		if a > 0.01:
			sm.emission_enabled = true
			sm.emission = Color(1, 0.9, 0.7)
			sm.emission_energy_multiplier = a
		elif sm.emission_enabled:
			sm.emission_enabled = false
	# слабые места светятся ярче, когда открыты
	for w in weak:
		if w["alive"]:
			var pulse := 0.5 + 0.5 * sin(_t * 9.0)
			var c := Color(1.0, 0.25 + pulse * 0.4, 0.1) if exposed else Color(0.35, 0.12, 0.08)
			(w["mat"] as StandardMaterial3D).albedo_color = c
			(w["glow"] as Node3D).scale = Vector3.ONE * (1.0 + (0.25 * pulse if exposed else 0.0))
	_idle_anim(dt)
	match state:
		"enter":
			position.z = lerpf(-15.0, HOME_Z, smoothstep(0.0, 1.0, st / 3.0))
			if int(st * 2.2) != int((st - dt) * 2.2):
				game.sfx.play("slam", global_position, -4.0, 0.7)
			if st > 3.0:
				_set_state("idle")
		"idle":
			position.z = lerpf(position.z, HOME_Z, minf(1.0, dt * 3.0))
			if st > 1.0 / speed_mul:
				_start_attack()
		"tele":
			var dur := maxf(1.1, 1.7 - floor_n * 0.006)
			_tele_pose(clampf(st / dur, 0.0, 1.0))
			if st > dur:
				_strike()
		"strike":
			_strike_pose(clampf(st / 0.2, 0.0, 1.0))
			if st > 0.7:
				strikes += 1
				game.cab.clear_all_zones()
				zones.clear()
				if strikes >= strikes_need:
					strikes = 0
					_set_state("expose")
					exposed = true
					game.sfx.play("alarm", global_position, -2.0, 0.7)
					game.fx.text(Vector3(0, 2.4, -2.2), "СЛАБЫЕ МЕСТА ОТКРЫТЫ!", Color(1, 0.7, 0.3), 1.6)
				else:
					_set_state("idle")
					_reset_pose(dt)
		"expose":
			position.z = lerpf(position.z, LEAN_Z, minf(1.0, dt * 4.0))
			_reset_pose(dt)
			if st > 6.0:
				exposed = false
				_set_state("retreat")
		"retreat":
			exposed = false
			position.z = lerpf(position.z, HOME_Z, minf(1.0, dt * 3.0))
			_reset_pose(dt)
			if st > 1.0:
				_summon += 1
				if _summon % 2 == 0:
					_do_summon()
				_set_state("idle")
		"dying":
			_death_t += dt
			position.y -= dt * 0.3
			if int(_death_t * 6.0) != int((_death_t - dt) * 6.0):
				var p := global_position + Vector3(randf_range(-1.2, 1.2), randf_range(0.5, 2.4), randf_range(-0.8, 0.8))
				game.fx.spark(p, Color(1, 0.7, 0.3), 14, 1.6)
				game.fx.gibs(p, 3, 1.4)
				game.sfx.play("boom", p, -2.0, randf_range(0.8, 1.2))
				game.cab.flicker(0.2)
			if _death_t > 2.2:
				game.fx.ring(global_position + Vector3(0, 1.2, 0), Color(1, 0.7, 0.3), 5.0, 0.8)
				queue_free()

func _idle_anim(dt: float) -> void:
	model.position.y = sin(_t * 1.6) * 0.04
	if anchors.has("SawL"):
		(anchors["SawL"] as Node3D).rotation.x += 20.0 * dt
		(anchors["SawR"] as Node3D).rotation.x -= 20.0 * dt
	if anchors.has("Eye"):
		(anchors["Eye"] as Node3D).rotation.y = sin(_t * 0.8) * 0.25

func _reset_pose(dt: float) -> void:
	var k := minf(1.0, dt * 5.0)
	for nm in ["ClawL", "ClawR"]:
		if anchors.has(nm):
			var n := anchors[nm] as Node3D
			n.rotation = n.rotation.lerp(Vector3.ZERO, k)
	for nm in ["ArmL", "ArmR"]:
		if anchors.has(nm):
			var n2 := anchors[nm] as Node3D
			n2.rotation = n2.rotation.lerp(Vector3.ZERO, k)

func _start_attack() -> void:
	var patterns := _patterns()
	var pick: Array = patterns[randi() % patterns.size()]
	pattern = pick
	zones.clear()
	if kind == "foreman" and randf() < 0.6:
		# молот по месту, где стоит игрок
		var c := Vector2(clampf(game.head.x, -1.0, 1.0), clampf(game.head.z, -1.0, 1.0))
		zones.append(game.cab.add_zone_circle(c, 0.95))
		pattern = [{"circle": c, "r": 0.95}]
	else:
		for r in pick:
			zones.append(game.cab.add_zone_rect(r[0], r[1], r[2], r[3]))
	game.sfx.play("alarm", Vector3(0, 1.8, -1.0), 0.0)
	game.sfx.play("windup", global_position, 0.0, 0.5)
	_set_state("tele")

func _patterns() -> Array:
	var W := 1.32
	match kind:
		"warden":
			return [[[-W, -0.1, -W, W]], [[0.1, W, -W, W]], [[-0.55, 0.55, -W, W]]]
		"sawcrab":
			return [[[-W, W, -W, 0.05]], [[-W, W, -0.05, W]], [[-W, 0.0, -W, 0.0], [0.0, W, 0.0, W]], [[0.0, W, -W, 0.0], [-W, 0.0, 0.0, W]]]
		_:
			return [[[-W, 0.0, -W, 0.0], [0.0, W, 0.0, W]], [[-W, -0.2, -W, W]], [[0.2, W, -W, W]]]

func _tele_pose(k: float) -> void:
	match kind:
		"warden":
			if anchors.has("ClawL"):
				(anchors["ClawL"] as Node3D).rotation.x = lerpf(0.0, 0.9, k)
				(anchors["ClawR"] as Node3D).rotation.x = lerpf(0.0, 0.9, k)
		"sawcrab":
			if anchors.has("ArmL"):
				(anchors["ArmL"] as Node3D).rotation.y = lerpf(0.0, -0.7, k)
				(anchors["ArmR"] as Node3D).rotation.y = lerpf(0.0, 0.7, k)
		"foreman":
			if anchors.has("ArmR"):
				(anchors["ArmR"] as Node3D).rotation.x = lerpf(0.0, 1.5, k)
	position.z = lerpf(position.z, -5.4, 0.05)

func _strike() -> void:
	_set_state("strike")
	var bc: Vector3 = game.body_center()
	var hit := false
	for z in zones:
		if game.cab.in_zone(z, bc):
			hit = true
	game.sfx.play("slam", Vector3(0, 0.5, -1.0), 6.0)
	game.hall.flash = 0.25
	game.cab.flicker(0.7)
	game.fx.spark(Vector3(0, 2.2, 0), Color(1, 0.8, 0.4), 14, 1.4)
	game.fx.spark(Vector3(bc.x, 0.1, bc.z), Color(1, 0.7, 0.3), 12, 1.0)
	for z in zones:
		var p := Vector3.ZERO
		if z["circle"]:
			p = Vector3(z["c"].x, 0.05, z["c"].y)
			game.fx.ring(p, Color(1, 0.5, 0.2), 1.8, 0.4)
		else:
			var r: Rect2 = z["rect"]
			p = Vector3(r.get_center().x, 0.05, r.get_center().y)
			game.fx.ring(p, Color(1, 0.5, 0.2), 1.6, 0.4)
			game.fx.spark(p, Color(1, 0.7, 0.3), 10, 1.0)
	if hit:
		game.hurt(28.0 * dmg_mul, global_position, bc, false)

func _strike_pose(k: float) -> void:
	match kind:
		"warden":
			if anchors.has("ClawL"):
				(anchors["ClawL"] as Node3D).rotation.x = lerpf(0.9, -0.7, k)
				(anchors["ClawR"] as Node3D).rotation.x = lerpf(0.9, -0.7, k)
		"sawcrab":
			if anchors.has("ArmL"):
				(anchors["ArmL"] as Node3D).rotation.y = lerpf(-0.7, 0.8, k)
				(anchors["ArmR"] as Node3D).rotation.y = lerpf(0.7, -0.8, k)
		"foreman":
			if anchors.has("ArmR"):
				(anchors["ArmR"] as Node3D).rotation.x = lerpf(1.5, -0.8, k)
	position.z = lerpf(position.z, -4.4, 0.25)

func _do_summon() -> void:
	var n := 2 + mini(floor_n / 25, 2)
	for i in n:
		game.spawn_enemy("gearling", Vector3(randf_range(-3.0, 3.0), 0, randf_range(-12.0, -8.5)))
	game.fx.text(Vector3(0, 2.0, -3.5), "ПОДМОГА!", Color(1, 0.5, 0.4), 1.2)
