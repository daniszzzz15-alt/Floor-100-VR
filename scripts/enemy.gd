class_name Enemy
extends Node3D
## Обычные враги: шестерёнка, жужжалка, сварщик, громила и двойник.
## Мозги простые: состояние + таймер. Анимация — поворот суставов из .glb.

var kind := "gearling"
var game
var hp := 30.0
var max_hp := 30.0
var dmg_mul := 1.0
var alive := true
var state := "walk"
var st := 0.0
var stun := 0.0
var slow := 0.0
var bleed := 0.0
var bleed_dps := 0.0
var knock := Vector3.ZERO
var model: Node3D
var spd := 2.0
var flying := false
var phase := 0.0
var cd := 1.0
var lock_dir := Vector3.FORWARD
var lock_pos := Vector3.ZERO
var did_hit := false
var hit_cd := {}
var sph: Array = []
var j := {}                       # суставы
var _mats: Array = []
var _flash := 0.0
var _glow := 0.0
var _glow_col := Color(1, 0.2, 0.1)
var weapon: Weapon = null         # у двойника
var weapon_spec: Dictionary = {}
var zone: Dictionary = {}
var target_spot := Vector3.ZERO
var radius := 0.4
var uid := 0
var windup_t := 0.5
var _shield_dir := Vector3.FORWARD
var shots := 0

func setup(g, k: String, floor_n: int, spec := {}) -> void:
	game = g
	kind = k
	var d: Dictionary = Data.ENEMIES[k]
	max_hp = d["hp"] * (1.0 + floor_n * 0.045)
	dmg_mul = 1.0 + floor_n * 0.02
	hp = max_hp
	spd = d["speed"] * (1.0 + minf(floor_n, 60) * 0.004)
	sph = d["spheres"]
	model = U.inst(d["model"], true)
	add_child(model)
	for mi in U.meshes(model):
		for i in (mi as MeshInstance3D).mesh.get_surface_count():
			var m := (mi as MeshInstance3D).get_surface_override_material(i)
			if m is StandardMaterial3D and not (m as StandardMaterial3D).emission_enabled:
				_mats.append(m)
	for nm in ["Wheel", "Head", "ArmL", "ArmR", "Turret", "Barrel", "Muzzle", "Rotor0", "Rotor1", "Rotor2", "Rotor3", "Saw",
			"LegL", "LegR", "Torso", "Hand", "Core"]:
		var n := U.find_exact(model, nm)
		if n != null:
			j[nm] = n
	phase = randf() * 6.0
	uid = randi()
	flying = k == "buzzer"
	radius = 0.35 if k == "gearling" else (0.5 if k == "brute" else 0.4)
	cd = randf_range(0.4, 1.4)
	match k:
		"buzzer":
			position.y = 1.6
		"welder":
			radius = 0.6
		"echo":
			weapon_spec = spec
			if not spec.is_empty() and j.has("Hand"):
				weapon = Weapon.make(spec.duplicate(true))
				(j["Hand"] as Node3D).add_child(weapon)
				weapon.rotation = Vector3(deg_to_rad(-12), 0, 0)
			hp = max_hp
	state = "approach"
	st = 0.0

func hit_spheres() -> Array:
	var out: Array = []
	for s in sph:
		out.append({"c": global_transform * (s[0] as Vector3), "r": s[1], "m": s[2], "sh": s[3], "e": self})
	return out

func _face(dir: Vector3, dt: float, rate := 8.0) -> void:
	dir.y = 0.0
	if dir.length() < 0.001:
		return
	var want := atan2(-dir.x, -dir.z)
	rotation.y = lerp_angle(rotation.y, want, minf(1.0, dt * rate))

func _glow_set(a: float, c := Color(1, 0.2, 0.1)) -> void:
	_glow = a
	_glow_col = c

func _apply_mat(dt: float) -> void:
	_flash = maxf(0.0, _flash - dt)
	var a := maxf(_flash * 8.0, _glow)
	var col := Color(1, 0.95, 0.85) if _flash > 0.0 else _glow_col
	for m in _mats:
		var sm := m as StandardMaterial3D
		if a > 0.01:
			sm.emission_enabled = true
			sm.emission = col
			sm.emission_energy_multiplier = a * (0.45 if _flash > 0.0 else 0.7)
		elif sm.emission_enabled:
			sm.emission_enabled = false

func body_pos() -> Vector3:
	return global_position + Vector3(0, 0.8 if kind != "buzzer" else 0.0, 0)

func _target() -> Vector3:
	return game.head

func _flat_to(p: Vector3) -> Vector3:
	var d := p - global_position
	d.y = 0.0
	return d

## Куда идти, если игрок в кабине, а я снаружи: через дверной проём.
func _route(target: Vector3) -> Vector3:
	var p := global_position
	if target.z > -1.2 and p.z < -1.5:
		if p.z < -2.4 or absf(p.x) > 0.6:
			if absf(p.x) > 0.5 or p.z < -2.9:
				return Vector3(0, 0, -2.5)
		return Vector3(0, 0, -0.7)
	return target

func _move(dir: Vector3, speed: float, dt: float) -> void:
	dir.y = 0.0
	if dir.length() < 0.001:
		return
	var v := dir.normalized() * speed * _speed_mul()
	global_position += v * dt
	_separate(dt)
	_bounds()

func _speed_mul() -> float:
	var m := 1.0
	if slow > 0.0:
		m *= 0.4
	if game.time_slow > 0.0:
		m *= 0.7
	return m

func _separate(dt: float) -> void:
	for e in game.enemies:
		if e == self or not e.alive:
			continue
		var d: Vector3 = global_position - e.global_position
		d.y = 0.0
		var l := d.length()
		var need: float = radius + e.radius
		if l < need and l > 0.001:
			global_position += d / l * (need - l) * minf(1.0, dt * 6.0)

func _bounds() -> void:
	var p := global_position
	if p.z > -1.45:       # внутри кабины
		p.x = clampf(p.x, -1.2, 1.2)
		p.z = minf(p.z, 1.2)
		if p.z < -1.2:
			p.z = -1.2
	else:
		p.x = clampf(p.x, -8.8, 8.8)
		p.z = maxf(p.z, -21.0)
		if p.z > -1.7 and absf(p.x) > 0.65:          # стена рядом с дверью
			p.z = -1.7
	global_position = p

## Попадание оружием: учитывает щит и «точность».
func take_weapon_hit(s: Dictionary, info: Dictionary) -> void:
	var amount: float = info["dmg"] * float(s["m"])
	var tags: Array = info.get("tags", [])
	if float(s["m"]) > 1.0 and tags.has("precise"):
		amount *= 1.6
	if s["sh"]:
		var f := -global_basis.z
		var rel: Vector3 = info["pos"] - global_position
		rel.y = 0.0
		if rel.length() > 0.01 and rel.normalized().dot(f) > 0.25:
			amount *= 0.45 if tags.has("pierce") else 0.12
			game.fx.spark(info["pos"], Color(0.7, 0.9, 1.0), 10, 1.0)
			game.sfx.play("hit_shield", info["pos"], 0.0)
			game.fx.text(info["pos"] + Vector3(0, 0.3, 0), "ЩИТ", Color(0.6, 0.85, 1.0), 0.8)
	damage(amount, info["pos"], info["dir"], info)

func damage(amount: float, pos: Vector3, dir: Vector3, info := {}) -> void:
	if not alive:
		return
	hp -= amount
	_flash = 0.1
	if info.get("stun", 0.0) > 0.0:
		stun = maxf(stun, info["stun"])
	var kb: float = info.get("kb", 1.0)
	if kind != "brute" and kind != "welder":
		knock += dir.normalized() * (2.0 + amount * 0.06) * kb
		knock.y = 0.0
	elif kb > 1.5:
		knock += dir.normalized() * 1.0
		knock.y = 0.0
	if state == "wind" and amount > max_hp * 0.25 and kind != "brute":
		state = "recover"
		st = 0.0
		_glow_set(0.0)
	game.fx.text(pos + Vector3(0, 0.25, 0), "%d" % int(round(amount)), Color(1, 0.9, 0.5) if amount < 25 else Color(1, 0.5, 0.3), 1.0)
	if hp <= 0.0:
		die(dir)

func die(dir: Vector3) -> void:
	if not alive:
		return
	alive = false
	var c := body_pos()
	game.fx.spark(c, Color(1, 0.75, 0.3), 14, 1.4)
	game.fx.gibs(c, 5 if kind != "brute" else 12, 1.0 if kind != "brute" else 1.6)
	game.fx.ring(c, Color(1, 0.6, 0.2), 1.2, 0.35)
	game.sfx.play("death" if kind != "brute" else "boom", c, 0.0)
	game.on_enemy_died(self)
	queue_free()

func _physics_process(dt: float) -> void:
	if not alive or game.paused:
		return
	if stun > 0.0:
		stun -= dt
		_apply_mat(dt)
		return
	slow = maxf(0.0, slow - dt)
	if bleed > 0.0:
		bleed -= dt
		hp -= bleed_dps * dt
		if hp <= 0.0:
			die(Vector3.UP)
			return
	if knock.length() > 0.05:
		global_position += knock * dt
		knock *= maxf(0.0, 1.0 - dt * 6.0)
		_bounds()
	st += dt
	cd -= dt
	phase += dt * 6.0
	call("_ai_" + kind, dt)
	_apply_mat(dt)

func _rot(n: String, v: Vector3) -> void:
	if j.has(n):
		(j[n] as Node3D).rotation = v

# ------------------------------ Шестерёнка ------------------------------
func _ai_gearling(dt: float) -> void:
	var tp := _target()
	var to := _flat_to(tp)
	var dist := to.length()
	var wheel: Node3D = j.get("Wheel")
	match state:
		"approach":
			_face(to, dt)
			var goal := _route(tp)
			var gd := _flat_to(goal)
			if goal == tp and dist < 1.25:
				state = "wind"
				st = 0.0
				lock_dir = to.normalized()
				game.sfx.play("windup", global_position, -8.0, 1.3)
			else:
				_move(gd, spd, dt)
				if wheel:
					wheel.rotation.x -= spd * 3.5 * dt
				_rot("ArmL", Vector3(sin(phase) * 0.4, 0, 0))
				_rot("ArmR", Vector3(-sin(phase) * 0.4, 0, 0))
		"wind":
			_glow_set(0.6 + sin(st * 40.0) * 0.4)
			_rot("ArmL", Vector3(-1.4, 0, 0.3))
			_rot("ArmR", Vector3(-1.4, 0, -0.3))
			_face(to, dt, 14.0)
			if st > 0.45:
				state = "lunge"
				st = 0.0
				did_hit = false
				lock_dir = _flat_to(tp).normalized()
		"lunge":
			_glow_set(0.0)
			global_position += lock_dir * 5.2 * dt * _speed_mul()
			_bounds()
			if wheel:
				wheel.rotation.x -= 30.0 * dt
			if not did_hit and global_position.distance_to(game.body_center()) < 0.7:
				did_hit = true
				game.hurt(9.0 * dmg_mul, global_position, global_position + Vector3(0, 0.6, 0) + lock_dir * 0.2)
			if st > 0.32:
				state = "recover"
				st = 0.0
		"recover":
			_rot("ArmL", Vector3(0.2, 0, 0))
			_rot("ArmR", Vector3(0.2, 0, 0))
			if st > 0.9:
				state = "approach"

# ------------------------------ Жужжалка ------------------------------
func _ai_buzzer(dt: float) -> void:
	for i in 4:
		_rot("Rotor%d" % i, Vector3(0, phase * 6.0 * (1 if i % 2 == 0 else -1), 0))
	if j.has("Saw"):
		(j["Saw"] as Node3D).rotation.y += 30.0 * dt
	var tp := _target()
	var inside := global_position.z > -1.45
	match state:
		"approach":
			var goal := _route(tp)
			goal.y = tp.y
			var d := goal - global_position
			if goal == tp and _flat_to(tp).length() < 2.4:
				state = "orbit"
				st = 0.0
				cd = randf_range(1.2, 2.2)
			else:
				_face(d, dt, 6.0)
				global_position += d.normalized() * spd * _speed_mul() * dt
				_bounds_fly()
		"orbit":
			var a := phase * 0.18 + float(uid % 7)
			var want := tp + Vector3(cos(a) * 1.15, 0.15 + sin(phase * 0.2) * 0.2, sin(a) * 1.15)
			var d := want - global_position
			global_position += d.limit_length(spd * _speed_mul() * dt)
			_face(tp - global_position, dt, 8.0)
			_bounds_fly()
			if cd <= 0.0:
				state = "wind"
				st = 0.0
				lock_pos = tp + Vector3(0, -0.12, 0)
				game.sfx.play("windup", global_position, -6.0, 1.6)
		"wind":
			_glow_set(0.6 + sin(st * 50.0) * 0.4)
			rotation.x = lerpf(rotation.x, 0.5, minf(1.0, dt * 10.0))
			global_position.y += 0.4 * dt
			_face(game.head - global_position, dt, 12.0)
			if st > 0.55:
				state = "dive"
				st = 0.0
				did_hit = false
				lock_dir = (game.head + Vector3(0, -0.1, 0) - global_position).normalized()
				game.sfx.play("buzz_dive", global_position, -4.0)
		"dive":
			_glow_set(0.0)
			global_position += lock_dir * 6.8 * dt * _speed_mul()
			_bounds_fly()
			if not did_hit and global_position.distance_to(game.head + Vector3(0, -0.15, 0)) < 0.5:
				did_hit = true
				game.hurt(11.0 * dmg_mul, global_position, global_position)
			if st > 0.55:
				state = "retreat"
				st = 0.0
		"retreat":
			rotation.x = lerpf(rotation.x, 0.0, minf(1.0, dt * 6.0))
			global_position += Vector3(0, 0.8, 0) * dt - lock_dir * 1.5 * dt
			_bounds_fly()
			if st > 0.9:
				state = "orbit"
				cd = randf_range(1.6, 2.8)
	if state != "wind" and state != "dive":
		rotation.x = lerpf(rotation.x, 0.0, minf(1.0, dt * 6.0))

func _bounds_fly() -> void:
	var p := global_position
	p.y = clampf(p.y, 0.5, 2.25)
	if p.z > -1.45:
		p.x = clampf(p.x, -1.1, 1.1)
		p.z = minf(p.z, 1.1)
		if p.z < -1.2:
			p.z = -1.2
	else:
		if p.z > -1.7 and absf(p.x) > 0.65:
			p.z = -1.7
		p.x = clampf(p.x, -8.5, 8.5)
	global_position = p

# ------------------------------ Сварщик ------------------------------
func _ai_welder(dt: float) -> void:
	var tp := _target()
	var to := _flat_to(tp)
	_face(to, dt, 3.0)
	var turret: Node3D = j.get("Turret")
	var barrel: Node3D = j.get("Barrel")
	if turret:
		var dir_w := (tp - turret.global_position)
		var local := global_basis.inverse() * dir_w
		turret.rotation.y = lerp_angle(turret.rotation.y, atan2(-local.x, -local.z), minf(1.0, dt * 6.0))
		if barrel:
			var flat := Vector2(local.x, local.z).length()
			barrel.rotation.x = lerpf(barrel.rotation.x, atan2(local.y, flat), minf(1.0, dt * 6.0))
	match state:
		"approach":
			if target_spot == Vector3.ZERO:
				target_spot = Vector3(randf_range(-1.8, 1.8), 0, randf_range(-4.8, -3.2))
			var d := target_spot - global_position
			d.y = 0.0
			if d.length() < 0.4:
				state = "idle"
				st = 0.0
				cd = randf_range(0.6, 1.4)
			else:
				_move(d, spd, dt)
		"idle":
			if cd <= 0.0:
				state = "wind"
				st = 0.0
				game.sfx.play("windup", global_position, -6.0, 0.8)
		"wind":
			_glow_set(0.3 + st * 0.9, Color(1, 0.6, 0.15))
			if st > 0.85:
				var mz: Node3D = j.get("Muzzle")
				var from := mz.global_position if mz else global_position + Vector3(0, 1.2, 0)
				var dirv := (tp + Vector3(0, -0.15, 0) - from).normalized()
				game.spawn_proj(from, dirv * 6.5, 12.0 * dmg_mul)
				game.sfx.play("shot", from, -2.0)
				_glow_set(0.0)
				state = "idle"
				cd = randf_range(2.0, 3.2)
				shots += 1
				if shots == 3:
					target_spot = Vector3(clampf(global_position.x, -0.5, 0.5), 0, -2.4)   # подходит вплотную
					state = "approach"
				elif shots < 3 and randf() < 0.4:
					target_spot = Vector3.ZERO
					state = "approach"

# ------------------------------ Громила ------------------------------
func _ai_brute(dt: float) -> void:
	var tp := _target()
	var to := _flat_to(tp)
	var dist := to.length()
	var legl: Node3D = j.get("LegL")
	var legr: Node3D = j.get("LegR")
	match state:
		"approach":
			_face(to, dt, 3.5)
			var goal := _route(tp)
			var gd := _flat_to(goal)
			if goal == tp and dist < 1.9:
				state = "wind"
				st = 0.0
				lock_pos = global_position + (-global_basis.z) * 1.3
				game.sfx.play("windup", global_position, -2.0, 0.6)
				zone = game.cab.add_zone_circle(Vector2(lock_pos.x, lock_pos.z), 1.35) if lock_pos.z > -1.3 else {}
			else:
				_move(gd, spd, dt)
				var s := sin(phase * 0.8) * 0.5
				if legl: legl.rotation.x = s
				if legr: legr.rotation.x = -s
				_rot("ArmL", Vector3(-s * 0.3, 0, 0))
		"wind":
			_face(to, dt, 2.0)
			var k := clampf(st / 1.15, 0.0, 1.0)
			_rot("ArmR", Vector3(-2.3 * k, 0, 0))
			_glow_set(0.25 + 0.3 * sin(st * 18.0) * 0.5 + k * 0.4)
			if st > 1.15:
				state = "slam"
				st = 0.0
				did_hit = false
		"slam":
			var k2 := clampf(st / 0.12, 0.0, 1.0)
			_rot("ArmR", Vector3(lerpf(-2.3, 0.7, k2), 0, 0))
			_glow_set(0.0)
			if not did_hit and st > 0.1:
				did_hit = true
				game.sfx.play("slam", lock_pos, 2.0)
				game.fx.ring(Vector3(lock_pos.x, 0.05, lock_pos.z), Color(1, 0.6, 0.3), 1.6, 0.4)
				game.fx.spark(Vector3(lock_pos.x, 0.1, lock_pos.z), Color(1, 0.7, 0.3), 14, 1.2)
				game.cab.clear_zone(zone)
				zone = {}
				var bc: Vector3 = game.body_center()
				if Vector2(bc.x - lock_pos.x, bc.z - lock_pos.z).length() < 1.35 and bc.y < 2.2:
					game.hurt(24.0 * dmg_mul, global_position, bc, false)
			if st > 0.9:
				state = "recover"
				st = 0.0
		"recover":
			_rot("ArmR", Vector3(lerpf(0.7, 0.0, minf(1.0, st / 1.0)), 0, 0))
			if st > 1.2:
				state = "approach"

# ------------------------------ Двойник ------------------------------
func _ai_echo(dt: float) -> void:
	var tp := _target()
	var to := _flat_to(tp)
	var dist := to.length()
	var rc := 0.9
	if weapon != null:
		rc = 0.35 + float(weapon.stats()["reach"])
	var legl: Node3D = j.get("LegL")
	var legr: Node3D = j.get("LegR")
	match state:
		"approach":
			_face(to, dt, 6.0)
			var goal := _route(tp)
			var gd := _flat_to(goal)
			if goal == tp and dist < rc + 0.55:
				state = "wind"
				st = 0.0
				game.sfx.play("windup", global_position, -6.0, 0.9)
			else:
				_move(gd, spd, dt)
				var s := sin(phase * 0.9) * 0.6
				if legl: legl.rotation.x = s
				if legr: legr.rotation.x = -s
				_rot("ArmL", Vector3(-s * 0.4, 0, 0))
				_rot("ArmR", Vector3(0.3 + s * 0.3, 0, 0))
		"wind":
			_face(to, dt, 10.0)
			var k := clampf(st / windup_t, 0.0, 1.0)
			_rot("ArmR", Vector3(-1.9 * k, 0, -0.3 * k))
			_glow_set(0.3 + k * 0.5, Color(0.4, 0.9, 1.0))
			if st > windup_t:
				state = "swing"
				st = 0.0
				did_hit = false
				game.sfx.play("swing", global_position + Vector3(0, 1.4, 0), -2.0)
		"swing":
			_glow_set(0.0)
			var k2 := clampf(st / 0.16, 0.0, 1.0)
			_rot("ArmR", Vector3(lerpf(-1.9, 0.5, k2), 0, lerpf(-0.3, 0.0, k2)))
			if not did_hit and st > 0.08:
				did_hit = true
				var f := -global_basis.z
				var bc: Vector3 = game.body_center()
				var rel: Vector3 = bc - global_position
				rel.y = 0.0
				if rel.length() < rc + 0.45 and rel.normalized().dot(f) > 0.3:
					var wd := 16.0
					if weapon != null:
						wd = clampf(float(weapon.stats()["dmg"]) * 0.7, 9.0, 40.0)
					game.hurt(wd * dmg_mul, global_position, global_position + f * 0.8 + Vector3(0, 1.3, 0))
			if st > 0.35:
				state = "recover"
				st = 0.0
		"recover":
			_rot("ArmR", Vector3(lerpf(0.5, 0.3, minf(1.0, st / 0.6)), 0, 0))
			if st > 0.75:
				state = "approach"
