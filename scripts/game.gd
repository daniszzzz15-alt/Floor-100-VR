extends Node3D
## «Этаж −100»: VR-рогалик. Ты стоишь в падающем грузовом лифте.
## Двери открываются, роботы лезут в кабину. Пока лифт едет вниз, собираешь оружие из хлама.
## Управление: хват — боковая кнопка, курок — особый удар головы оружия,
## ПРАВЫЙ стик — поворот по 45°. Левый стик не используется вообще.

enum S { TITLE, DESCEND, FIGHT, CLEAR, DEAD, WIN }

const SAVE_PATH := "user://floor100.json"
const CAB_MIN := Vector2(-1.2, -1.15)
const CAB_MAX := Vector2(1.2, 1.2)

var state: int = S.TITLE
var rig: Rig
var hands: Array = []
var cab: Cab
var hall: Hall
var fx: Fx
var sfx: Sfx
var env: Environment
var items: Array = []
var enemies: Array = []
var boss: Boss = null
var projs: Array = []
var floor_n := 0
var hp := 100.0
var max_hp := 100.0
var head := Vector3(0, 1.6, 0)
var paused := false
var time_slow := 0.0
var buff_t := 0.0
var parry_t := 0.0
var invuln := 0.0
var next_kind := -1
var cur_kind := 0
var timer := 0.0
var waves: Array = []
var wave_i := 0
var wave_t := 0.0
var rng := RandomNumberGenerator.new()
var best_floor := 0
var ghost: Dictionary = {}
var args := {}
var wrist: Label3D
var vignette: MeshInstance3D
var fade: MeshInstance3D
var _vig_mat: StandardMaterial3D
var _fade_mat: StandardMaterial3D
var toast: Label3D
var _toast_t := 0.0
var _press_cd := {}
var _hud_t := 0.0
var _scr_t := 0.0
var _tgame := 0.0
var _hurt_flash := 0.0
var _swing_t := [0.0, 0.0]
var _bot: Bot = null
var _shot_path := ""
var _shot_at := 0.0
var _stop_floor := 0
var _quit_t := -1.0
var _clear_phase := 0
var kills := 0
var _floor_started_hp := 100.0
var _death_text := ""
var _desk_yaw := 0.0
var _desk_pitch := 0.0
var _desk_swing := 0.0
var stats_hits := 0
var stats_floors_cleared := 0
var log_events := false

func _ready() -> void:
	for a in OS.get_cmdline_user_args() + OS.get_cmdline_args():
		if a.begins_with("--"):
			var kv := a.substr(2).split("=", true, 1)
			args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	rng.randomize()
	Engine.physics_ticks_per_second = 72
	if args.has("speed"):
		Engine.time_scale = float(args["speed"])
		Engine.max_physics_steps_per_frame = 32
	rig = Rig.new()
	add_child(rig)
	rig.setup(OS.has_feature("android") or args.has("xr"))
	_make_environment()
	fx = Fx.new()
	add_child(fx)
	fx.floor_y = 0.02
	sfx = Sfx.new()
	add_child(sfx)
	hall = Hall.new()
	add_child(hall)
	hall.setup(env)
	cab = Cab.new()
	add_child(cab)
	cab.setup()
	for i in 2:
		var h := Hand.new()
		add_child(h)
		h.setup(rig, i, self)
		hands.append(h)
	rig.origin.global_position = Vector3(0, 0, 0.25)
	_desk_yaw = deg_to_rad(float(args.get("yaw", "0")))
	_desk_pitch = deg_to_rad(float(args.get("pitch", "0")))
	_make_hud()
	_load_save()
	if args.has("silent"):
		sfx.enabled = false
	if args.has("bot"):
		_bot = Bot.new()
		add_child(_bot)
		_bot.setup(self)
	if args.has("shot"):
		_shot_path = args["shot"]
		_shot_at = float(args.get("shot-at", "3"))
	if args.has("floors"):
		_stop_floor = int(args["floors"])
	if args.has("start-floor"):
		pass
	log_events = args.has("log")
	_refresh_screens()
	sfx.set_music("music_calm")
	if args.has("autostart"):
		call_deferred("start_run")
	hall.build(1)
	_place_starter_idle()

func _make_environment() -> void:
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.02, 0.02, 0.03)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.4, 0.38, 0.36)
	env.ambient_light_energy = 1.0
	env.fog_enabled = true
	env.fog_light_color = Color(0.15, 0.15, 0.15)
	env.fog_density = 0.03
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_white = 6.0
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

func _make_hud() -> void:
	wrist = Label3D.new()
	wrist.font_size = 44
	wrist.pixel_size = 0.0007
	wrist.outline_size = 8
	wrist.shaded = false
	wrist.no_depth_test = true
	wrist.render_priority = 5
	wrist.visible = false
	add_child(wrist)
	toast = Label3D.new()
	toast.font_size = 48
	toast.pixel_size = 0.0011
	toast.outline_size = 10
	toast.shaded = false
	toast.no_depth_test = true
	toast.render_priority = 6
	toast.visible = false
	add_child(toast)
	# красная виньетка и затемнение прямо перед глазами
	var g := Gradient.new()
	g.set_color(0, Color(1, 0, 0, 0))
	g.set_color(1, Color(1, 0.05, 0.02, 1))
	g.add_point(0.55, Color(1, 0, 0, 0))
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.5)
	gt.fill_to = Vector2(1.0, 0.5)
	gt.width = 128
	gt.height = 128
	var q := QuadMesh.new()
	q.size = Vector2(0.9, 0.9)
	vignette = MeshInstance3D.new()
	vignette.mesh = q
	_vig_mat = U.unlit_mat(Color(1, 1, 1, 0))
	_vig_mat.albedo_texture = gt
	_vig_mat.no_depth_test = true
	_vig_mat.render_priority = 10
	vignette.material_override = _vig_mat
	vignette.position = Vector3(0, 0, -0.25)
	vignette.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	rig.cam.add_child(vignette)
	var q2 := QuadMesh.new()
	q2.size = Vector2(1.6, 1.6)
	fade = MeshInstance3D.new()
	fade.mesh = q2
	_fade_mat = U.unlit_mat(Color(0, 0, 0, 0))
	_fade_mat.no_depth_test = true
	_fade_mat.render_priority = 11
	fade.material_override = _fade_mat
	fade.position = Vector3(0, 0, -0.2)
	fade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	rig.cam.add_child(fade)

# ------------------------------ сохранение ------------------------------
func _load_save() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		return
	var f := FileAccess.open(SAVE_PATH, FileAccess.READ)
	if f == null:
		return
	var d = JSON.parse_string(f.get_as_text())
	if d is Dictionary:
		best_floor = int(d.get("best", 0))
		var g = d.get("ghost", {})
		if g is Dictionary and g.has("floor") and g.has("spec"):
			ghost = {"floor": int(g["floor"]), "spec": _fix_spec(g["spec"])}

func _fix_spec(sp: Dictionary) -> Dictionary:
	var out := {}
	for k in sp:
		var p: Dictionary = sp[k]
		if Data.PARTS.has(p.get("id", "")):
			out[k] = {"id": p["id"], "rar": int(p["rar"]), "dur": float(p["dur"]), "max": float(p["max"])}
	return out

func _save() -> void:
	if args.has("nosave"):
		return
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f == null:
		return
	f.store_string(JSON.stringify({"best": best_floor, "ghost": ghost}))

# ------------------------------ Поверхности для предметов ------------------------------
func surface_y(p: Vector3, prev_y: float) -> float:
	var h := 0.02
	if p.x > 0.62 and p.z > -1.0 and p.z < 1.0 and prev_y > 0.8:
		h = 0.96
	elif p.x < -0.62 and p.z > -1.1 and p.z < 1.1 and prev_y > 0.8:
		h = 0.93
	return h

func clamp_in_cab(p: Vector3) -> Vector3:
	p.x = clampf(p.x, CAB_MIN.x, CAB_MAX.x)
	p.z = clampf(p.z, CAB_MIN.y, CAB_MAX.y)
	p.y = minf(p.y, 2.3)
	return p

func item_should_wake(it: Item) -> bool:
	var p := it.global_position
	return surface_y(p, p.y + 0.05) < p.y - 0.12

func rescue_item(it: Item) -> void:
	# предмет долго лежал на полу — возвращаем на верстак
	it.global_position = Vector3(0.95, 1.1, randf_range(-0.8, 0.6))
	it.resting = false
	it.vel = Vector3.ZERO
	it.rest_t = 0.0
	sfx.play("pickup", it.global_position, -8.0)

func body_center() -> Vector3:
	return head - Vector3(0, 0.4, 0)

# ------------------------------ Предметы ------------------------------
func add_item(it: Item, pos: Vector3, vel := Vector3.ZERO) -> Item:
	add_child(it)
	it.global_position = pos
	it.vel = vel
	items.append(it)
	return it

func spawn_part(p: Dictionary, pos: Vector3, vel := Vector3.ZERO) -> Item:
	var it := Item.part(self, p)
	add_item(it, pos, vel)
	it.global_rotation = Vector3(0, randf() * TAU, 0)
	return it

func spawn_loot(id: String, pos: Vector3, vel := Vector3.ZERO) -> Item:
	var it := Item.loot(self, id)
	return add_item(it, pos, vel)

func remove_item(it: Item) -> void:
	if it.holder != null:
		it.holder.held = null
		it.holder = null
	if it.snapped != null:
		it.snapped.occupant = null
		it.snapped = null
	items.erase(it)
	it.queue_free()

func loose_count() -> int:
	var n := 0
	for it in items:
		if it.kind != Item.K.WEAPON and it.snapped == null and it.holder == null:
			n += 1
	return n

func _trim_items() -> void:
	# чтобы кабина не превратилась в свалку: старый хлам на переплавку
	while loose_count() > 22:
		var worst: Item = null
		for it in items:
			if it.kind == Item.K.PART and it.snapped == null and it.holder == null:
				if worst == null or it.spec["rar"] < worst.spec["rar"] or (it.spec["rar"] == worst.spec["rar"] and it.age > worst.age):
					worst = it
		if worst == null:
			break
		fx.spark(worst.global_position, Color(1, 0.6, 0.2), 8)
		remove_item(worst)

func fly_in(it: Item, pos: Vector3) -> void:
	# добыча падает через люк на потолке
	it.global_position = pos
	it.vel = Vector3(randf_range(-0.2, 0.5), 0.0, randf_range(-0.3, 0.3))
	sfx.play("pickup", pos, -4.0)

func hatch_pos() -> Vector3:
	return Vector3(randf_range(0.7, 1.05), 2.25, randf_range(-0.7, 0.6))

# ------------------------------ Ввод рук ------------------------------
func hand_grab(h: Hand) -> void:
	if h.held != null:
		return
	var best: Item = null
	var bd := 0.15
	for it in items:
		var d: float = it.grab_dist(h.xf.origin)
		if d < bd:
			bd = d
			best = it
	if best == null:
		return
	if best.holder != null:
		best.holder.held = null
	if best.snapped != null:
		best.snapped.occupant = null
		best.snapped = null
	best.holder = h
	h.held = best
	best.resting = false
	best.rest_t = 0.0
	best.refresh_label()
	if best.kind == Item.K.WEAPON:
		best.weapon.prev_head = []
		best.weapon.prev_shaft = []
	sfx.play("pickup", best.global_position, -6.0)
	rig.haptic(h.idx, 0.35, 0.06)
	_update_bench_screen()

func hand_release(h: Hand) -> void:
	var it := h.held
	if it == null:
		return
	h.held = null
	it.holder = null
	var v := h.vel.limit_length(5.5)
	var p := it.global_position
	# расходник у головы — использовать
	if it.kind == Item.K.LOOT and p.distance_to(head) < 0.38:
		_use_loot(it)
		return
	if it.kind == Item.K.PART:
		for s in cab.docks:
			if s.kind == it.spec["id"].substr(0, 1) and s.occupant == null and p.distance_to(s.pos) < s.radius:
				_snap(it, s)
				return
	elif it.kind == Item.K.WEAPON:
		for s in cab.racks:
			if s.occupant == null and p.distance_to(s.pos) < s.radius:
				_snap(it, s)
				return
		for s in cab.docks:
			if p.distance_to(s.pos + Vector3(0, 0.12, 0)) < 0.17 and v.length() < 1.2:
				dismantle(it)
				return
	it.throw(v)
	_update_bench_screen()

func _snap(it: Item, s: Item.Snap) -> void:
	it.snapped = s
	s.occupant = it
	it.vel = Vector3.ZERO
	sfx.play("snap", s.pos, 0.0)
	fx.spark(s.pos, Color(0.6, 0.9, 1.0), 6, 0.6)
	_update_bench_screen()

func _use_loot(it: Item) -> void:
	var id: String = it.spec["id"]
	match id:
		"repair_kit":
			hp = minf(max_hp, hp + 45.0)
			toast_msg("+45 здоровья", Color(0.5, 1, 0.6))
		"battery":
			buff_t = 25.0
			toast_msg("Заряд! Урон ×1,5 на 25 секунд", Color(1, 0.9, 0.4))
		"loot_core":
			max_hp += 10.0
			hp = minf(max_hp, hp + 25.0)
			toast_msg("+10 к максимальному здоровью", Color(0.6, 0.9, 1))
	sfx.play("heal", head, -2.0)
	fx.ring(head + Vector3(0, -0.3, 0), Color(0.5, 1, 0.7), 0.8, 0.5)
	remove_item(it)

func dismantle(it: Item) -> void:
	var p := it.global_position
	var sp: Dictionary = it.spec
	remove_item(it)
	var i := 0
	for k in ["h", "s", "d"]:
		if sp.has(k) and sp[k] != null:
			var dock: Item.Snap = cab.docks[["h", "s", "d"].find(k)]
			var part := spawn_part(sp[k], p + Vector3(0, 0.1 * i, 0))
			if dock.occupant == null:
				part.global_position = dock.pos + Vector3(0, 0.15, 0)
				_snap(part, dock)
			else:
				part.vel = Vector3(randf_range(-0.3, 0.3), 1.0, randf_range(-0.4, 0.4))
			i += 1
	sfx.play("break", p, -4.0, 1.4)
	fx.spark(p, Color(0.8, 0.9, 1.0), 10)
	_update_bench_screen()

func on_part_broke(it: Item, k: String) -> void:
	var p := it.global_position
	fx.gibs(p, 5, 1.2)
	fx.spark(p, Color(1, 0.7, 0.3), 14, 1.2)
	sfx.play("break", p, 0.0)
	toast_msg("%s сломалась!" % {"h": "Рукоять", "s": "Древко", "d": "Голова"}[k], Color(1, 0.5, 0.4))
	if k == "h":
		# без рукояти оружие разваливается на то, что осталось
		var h: Hand = it.holder
		var sp := it.spec.duplicate()
		remove_item(it)
		for kk in sp:
			if sp[kk] != null:
				spawn_part(sp[kk], p + Vector3(0, 0.1, 0), Vector3(randf_range(-0.5, 0.5), 1.0, randf_range(-0.5, 0.5)))
		if h != null:
			rig.haptic(h.idx, 0.8, 0.2)
	else:
		it.refresh_label()

func try_assemble() -> void:
	var parts := {}
	for i in 3:
		var s: Item.Snap = cab.docks[i]
		if s.occupant == null:
			var miss: String = ["рукоять", "древко", "голову"][i]
			toast_msg("Не хватает: %s" % miss, Color(1, 0.7, 0.4))
			sfx.play("tick", cab.assemble_button_pos(), -2.0)
			return
		parts[["h", "s", "d"][i]] = s.occupant.spec
	var from: Vector3 = cab.docks[1].pos
	for i in 3:
		var occ: Item = (cab.docks[i] as Item.Snap).occupant
		remove_item(occ)
	var w := Item.weapon_item(self, parts)
	add_item(w, Vector3(0.95, 1.25, 0.32), Vector3(0, 0.3, 0.1))
	w.global_basis = Basis.looking_at(Vector3(0, 0, -1))
	sfx.play("assemble", from, 2.0)
	fx.spark(from + Vector3(0, 0.3, 0), Color(1, 0.9, 0.5), 20, 1.4)
	fx.ring(from + Vector3(0, 0.2, 0), Color(0.5, 1, 0.7), 0.7, 0.4)
	toast_msg("Оружие собрано! Урон %d" % int(round(w.weapon.stats()["dmg"])), Color(0.7, 1, 0.7))
	_update_bench_screen()

func hand_trigger(h: Hand) -> void:
	var it := h.held
	if it == null or it.kind != Item.K.WEAPON:
		return
	use_special(h, it.weapon)

func hand_trigger_end(_h: Hand) -> void:
	pass

# ------------------------------ Особые удары голов ------------------------------
func head_tip(w: Weapon) -> Vector3:
	if w.head_out != null:
		return w.head_out.global_position
	if w.shaft_out != null:
		return w.shaft_out.global_position
	return w.global_position

func _enemy_list() -> Array:
	var out: Array = []
	for e in enemies:
		if e.alive:
			out.append(e)
	return out

func use_special(h: Hand, w: Weapon) -> void:
	var st: Dictionary = w.stats()
	var sp: String = st["sp"]
	if sp == "" or w.head_n == null:
		return
	if w.cd > 0.0:
		sfx.play("tick", w.global_position, -6.0)
		rig.haptic(h.idx, 0.15, 0.04)
		return
	var tip := head_tip(w)
	var dirv: Vector3 = -w.head_n.global_basis.z
	var dm: float = st["dmg"]
	match sp:
		"parry":
			parry_t = 0.7
			fx.ring(tip, Color(1, 0.9, 0.5), 1.2, 0.4)
			sfx.play("hit_shield", tip, 0.0, 1.2)
			for e in _enemy_list():
				if e.global_position.distance_to(tip) < 2.0:
					e.stun = maxf(e.stun, 0.9)
					e.knock += (e.global_position - tip).normalized() * 3.0
					e.knock.y = 0.0
			for p in projs:
				if not p["friendly"] and p["node"].global_position.distance_to(tip) < 2.0:
					_reflect(p, dirv)
		"pull":
			fx.ring(tip, Color(0.7, 0.6, 1.0), 2.5, 0.5)
			sfx.play("magnet", tip, 0.0)
			for e in _enemy_list():
				if e.kind in ["gearling", "buzzer"] and e.global_position.distance_to(head) < 7.0:
					var d: Vector3 = (head - e.global_position)
					d.y = 0.0
					e.knock += d.normalized() * 7.0
					e.stun = maxf(e.stun, 0.35)
					fx.bolt(tip, e.body_pos(), Color(0.7, 0.6, 1.0), 0.2)
		"slow":
			fx.ring(head - Vector3(0, 1.0, 0), Color(0.5, 0.8, 1.0), 6.0, 0.9)
			sfx.play("tick", tip, 2.0, 0.7)
			for e in _enemy_list():
				if e.global_position.distance_to(head) < 9.0:
					e.slow = 4.0
		"smash":
			w.charged = true
			fx.ring(tip, Color(1, 0.6, 0.2), 0.9, 0.4)
			sfx.play("windup", tip, 0.0, 1.1)
			toast_msg("Следующий удар усилен!", Color(1, 0.7, 0.3))
		"taser":
			var best: Enemy = null
			var bd := 3.2
			for e in _enemy_list():
				var d: float = e.body_pos().distance_to(tip)
				if d < bd:
					bd = d
					best = e
			if best != null:
				fx.bolt(tip, best.body_pos(), Color(0.7, 0.9, 1.0), 0.25)
				best.damage(20.0 + dm * 0.5, best.body_pos(), best.global_position - tip, {"stun": 1.1, "kb": 0.3})
				fx.spark(best.body_pos(), Color(0.7, 0.9, 1), 14)
				sfx.play("zap", tip, 0.0)
			else:
				fx.bolt(tip, tip + dirv * 1.3, Color(0.7, 0.9, 1.0), 0.15)
				sfx.play("zap", tip, -6.0)
		"chain":
			var from := tip
			var done := {}
			for i in 4:
				var best2: Enemy = null
				var bd2 := 5.0
				for e in _enemy_list():
					if done.has(e):
						continue
					var d2: float = e.body_pos().distance_to(from)
					if d2 < bd2:
						bd2 = d2
						best2 = e
				if best2 == null:
					break
				done[best2] = true
				fx.bolt(from, best2.body_pos(), Color(0.8, 0.7, 1.0), 0.3)
				best2.damage(14.0 + dm * 0.35, best2.body_pos(), best2.global_position - from, {"stun": 0.6, "kb": 0.2})
				from = best2.body_pos()
			sfx.play("zap", tip, 0.0, 0.9)
		"bleed":
			w.rev_t = 3.0
			sfx.play("rev", tip, 0.0)
		"foam":
			fx.spark(tip, Color(0.9, 1, 1), 24, 1.5)
			fx.ring(tip + dirv * 1.0, Color(0.9, 1.0, 1.0), 1.8, 0.5)
			sfx.play("foam", tip, 0.0)
			for e in _enemy_list():
				var rel: Vector3 = e.body_pos() - tip
				if rel.length() < 3.6 and rel.normalized().dot(dirv) > 0.4:
					e.slow = 4.5
					e.knock += rel.normalized() * 1.5
					e.knock.y = 0.0
	w.cd = st["cd"]
	rig.haptic(h.idx, 0.5, 0.12)

# ------------------------------ Попадания оружием ------------------------------
func process_weapon(h: Hand, it: Item, dt: float) -> void:
	var w := it.weapon
	if w == null or w.dead:
		return
	w.cd = maxf(0.0, w.cd - dt)
	w.rev_t = maxf(0.0, w.rev_t - dt)
	var st: Dictionary = w.stats()
	var segs := w.segments()
	var prev_ok := w.prev_head.size() == segs.size()
	var speed_boost := 1.0
	var tags: Array = st["tags"]
	if tags.has("fast"):
		speed_boost *= 1.15
	if tags.has("whip"):
		speed_boost *= 1.35
	var all_targets: Array = []
	for e in enemies:
		if e.alive:
			all_targets.append(e)
	if boss != null and is_instance_valid(boss) and boss.alive:
		all_targets.append(boss)
	var max_speed := 0.0
	var new_prev: Array = []
	for si in segs.size():
		var sg: Dictionary = segs[si]
		new_prev.append([sg["a"], sg["b"]])
		if not prev_ok:
			continue
		var pa: Vector3 = w.prev_head[si][0]
		var pb: Vector3 = w.prev_head[si][1]
		var best_pt_speed := 0.0
		for t in [0.3, 0.65, 1.0]:
			var p1: Vector3 = (sg["a"] as Vector3).lerp(sg["b"], t)
			var p0: Vector3 = pa.lerp(pb, t)
			var sp := ((p1 - p0) / dt).length() * speed_boost
			best_pt_speed = maxf(best_pt_speed, sp)
		max_speed = maxf(max_speed, best_pt_speed)
		var revving: bool = w.rev_t > 0.0 and sg["kind"] == "d"
		if best_pt_speed < 1.2 and not revving:
			continue
		var kind_char: String = sg["kind"]
		for e in all_targets:
			for s in e.hit_spheres():
				var R: float = float(s["r"]) + float(sg["r"])
				var hit := false
				var hit_pt := Vector3.ZERO
				var dirv := Vector3.ZERO
				for t in [0.3, 0.65, 1.0]:
					var p1b: Vector3 = (sg["a"] as Vector3).lerp(sg["b"], t)
					var p0b: Vector3 = pa.lerp(pb, t)
					if U.seg_dist2(s["c"], p0b, p1b) < R * R:
						hit = true
						hit_pt = U.closest_on_seg(s["c"], p0b, p1b)
						dirv = (p1b - p0b)
						break
				# хвост отрезка тоже проверяем (если древко проходит сквозь врага)
				if not hit and U.seg_dist2(s["c"], sg["a"], sg["b"]) < R * R and best_pt_speed > 2.0:
					hit = true
					hit_pt = U.closest_on_seg(s["c"], sg["a"], sg["b"])
					dirv = ((sg["a"] as Vector3).lerp(sg["b"], 1.0) - pa.lerp(pb, 1.0))
				if not hit:
					continue
				var key := "%d_%d_%d" % [h.idx, si, int(s.get("w", 0))]
				var last: float = e.hit_cd.get(key, -10.0)
				var cdv := 0.12 if revving else 0.3
				if _tgame - last < cdv:
					continue
				e.hit_cd[key] = _tgame
				var f := clampf((best_pt_speed - 1.0) / maxf(0.5, float(st["vneed"]) - 1.0), 0.0, 1.6)
				if revving:
					f = maxf(f, 0.7) * 0.4
				if f < 0.12:
					continue
				var dmg: float = float(st["dmg"]) * f * float(sg["m"])
				if buff_t > 0.0:
					dmg *= 1.5
				var info := {"dmg": dmg, "pos": hit_pt, "dir": dirv.normalized() if dirv.length() > 0.001 else (hit_pt - head).normalized(),
					"tags": tags, "stun": 0.0, "kb": 1.0}
				if tags.has("heavy"):
					info["stun"] = 0.4
				if tags.has("bounce"):
					info["kb"] = 2.0
				if w.charged and kind_char == "d":
					info["dmg"] = dmg * 2.2
					info["stun"] = 1.0
					info["kb"] = 2.5
					w.charged = false
					fx.ring(hit_pt, Color(1, 0.6, 0.2), 1.4, 0.35)
					sfx.play("slam", hit_pt, 0.0)
				if st["sp"] == "bleed" and e is Enemy and kind_char == "d":
					(e as Enemy).bleed = 4.0
					(e as Enemy).bleed_dps = minf(14.0, 4.0 + dmg * 0.12)
				e.take_weapon_hit(s, info)
				stats_hits += 1
				var heavy: bool = float(st["wt"]) > 0.9
				sfx.play_hit(heavy, hit_pt, f)
				fx.spark(hit_pt, Color(1, 0.85, 0.5), 8 + int(f * 6))
				rig.haptic(h.idx, 0.25 + 0.35 * f, 0.07)
				var wear_mul := 2.0 if revving else 1.0
				w.wear("d", 1.0 * wear_mul)
				if not w.dead:
					w.wear("s", 0.5)
				if not w.dead:
					w.wear("h", 0.25)
				if w.dead:
					return
	w.prev_head = new_prev
	# звук взмаха
	if max_speed > 4.5 and _tgame - float(w.get_meta("swing_t", -1.0)) > 0.35:
		w.set_meta("swing_t", _tgame)
		sfx.play("swing", head_tip(w), -8.0 + minf(max_speed, 10.0) * 0.5, 0.9 + max_speed * 0.02)
	# снаряды: отбить
	for p in projs:
		if p["friendly"]:
			continue
		var pp: Vector3 = (p["node"] as Node3D).global_position
		for sg in segs:
			var R2: float = 0.14 + float(sg["r"])
			if U.seg_dist2(pp, sg["a"], sg["b"]) < R2 * R2 and (max_speed > 1.5 or parry_t > 0.0):
				var dd := (head_tip(w) - w.global_position).normalized()
				_reflect(p, (-dd if false else dd))
				sfx.play("hit_shield", pp, 0.0, 1.3)
				rig.haptic(h.idx, 0.6, 0.1)
				break

func _reflect(p: Dictionary, dirv: Vector3) -> void:
	p["friendly"] = true
	var from: Vector3 = (p["node"] as Node3D).global_position
	var target := Vector3.ZERO
	var best := 99.0
	for e in _enemy_list():
		var d: float = e.body_pos().distance_to(from)
		if e.kind == "welder":
			d -= 3.0
		if d < best:
			best = d
			target = e.body_pos()
	var v: Vector3 = (target - from).normalized() if best < 98.0 else (Vector3(0, 0, -1))
	p["vel"] = v * 13.0
	p["dmg"] = 38.0
	fx.ring(from, Color(1, 0.9, 0.5), 0.6, 0.25)
	fx.spark(from, Color(1, 0.9, 0.5), 10)

# ------------------------------ Снаряды ------------------------------
func spawn_proj(pos: Vector3, vel: Vector3, dmg: float) -> void:
	var n := U.inst("res://models/misc/bolt_proj.glb")
	add_child(n)
	n.global_position = pos
	n.look_at(pos + vel, Vector3.UP)
	projs.append({"node": n, "vel": vel, "dmg": dmg, "friendly": false, "life": 7.0})

func _update_projs(dt: float) -> void:
	for i in range(projs.size() - 1, -1, -1):
		var p: Dictionary = projs[i]
		var n: Node3D = p["node"]
		var vel: Vector3 = p["vel"]
		n.global_position += vel * dt
		if vel.length() > 0.01:
			n.look_at(n.global_position + vel, Vector3.UP)
		p["life"] -= dt
		var pos := n.global_position
		var kill: bool = p["life"] <= 0.0
		if not kill and p["friendly"]:
			for e in _enemy_list() + ([boss] if boss != null and is_instance_valid(boss) and boss.alive else []):
				for s in e.hit_spheres():
					if float(s["m"]) <= 0.0 and e is Boss:
						continue
					if pos.distance_to(s["c"]) < float(s["r"]) + 0.1:
						var info := {"dmg": p["dmg"], "pos": pos, "dir": vel.normalized(), "tags": [], "stun": 0.5, "kb": 1.5}
						e.take_weapon_hit(s, info)
						fx.spark(pos, Color(1, 0.8, 0.4), 12)
						sfx.play("boom", pos, -6.0)
						kill = true
						break
				if kill:
					break
		elif not kill:
			if pos.distance_to(body_center()) < 0.42 or pos.distance_to(head) < 0.28:
				hurt(p["dmg"], pos - vel.normalized() * 2.0, pos)
				fx.spark(pos, Color(1, 0.6, 0.3), 10)
				kill = true
			elif pos.z > -1.43 and absf(pos.x) > 0.75 and pos.z < 1.3:
				fx.spark(pos, Color(1, 0.6, 0.3), 8)
				kill = true
		if kill or pos.y < -0.1 or pos.z > 3.0:
			n.queue_free()
			projs.remove_at(i)

# ------------------------------ Урон игроку ------------------------------
func hurt(amount: float, origin: Vector3, point: Vector3, blockable := true) -> bool:
	if state == S.DEAD or state == S.WIN or invuln > 0.0 or args.has("god"):
		return false
	if blockable:
		var mulb := 1.0
		var blocked := false
		for h in hands:
			if h.held != null and h.held.kind == Item.K.WEAPON and not h.held.weapon.dead:
				var w: Weapon = h.held.weapon
				for sg in w.segments():
					var line_d := sqrt(U.seg_dist2(point, sg["a"], sg["b"]))
					var ho: Vector3 = (head + point) * 0.5
					var mid_d := sqrt(U.seg_dist2(ho, sg["a"], sg["b"]))
					if line_d < 0.42 or mid_d < 0.3:
						blocked = true
						var guard: bool = (w.stats()["tags"] as Array).has("guard")
						mulb = minf(mulb, 0.12 if guard else 0.4)
						w.wear("d", 2.0)
						if not w.dead:
							w.wear("s", 1.0)
						rig.haptic(h.idx, 0.8, 0.15)
		if parry_t > 0.0:
			blocked = true
			mulb = 0.0
		if blocked:
			amount *= mulb
			sfx.play("hit_shield", point, 2.0)
			fx.spark(point, Color(0.8, 0.9, 1.0), 14)
			fx.text(point + Vector3(0, 0.3, 0), "БЛОК", Color(0.7, 0.9, 1), 1.0)
			if amount < 1.0:
				return false
	hp -= amount
	invuln = 0.35
	_hurt_flash = 1.0
	sfx.play("hurt", head, 2.0)
	for i in 2:
		rig.haptic(i, 1.0, 0.25)
	if log_events:
		print("[hurt] ", int(amount), " hp=", int(hp))
	if hp <= 0.0:
		die_player()
	return true

func die_player() -> void:
	if state == S.DEAD:
		return
	state = S.DEAD
	timer = 9.0
	sfx.play("lose", head, 2.0)
	sfx.set_music("")
	sfx.set_lift(false)
	# двойник: самое сильное оружие
	var best: Item = null
	for it in items:
		if it.kind == Item.K.WEAPON and not it.weapon.dead:
			var d: float = it.weapon.stats()["dmg"]
			if it.holder != null:
				d += 1000.0
			if best == null or d > best_dmg(best):
				best = it
	if best != null and floor_n >= 2:
		ghost = {"floor": floor_n, "spec": best.spec.duplicate(true)}
	best_floor = maxi(best_floor, floor_n)
	_save()
	_death_text = "Ты пал на этаже −%d\nЛучший спуск: −%d" % [floor_n, best_floor]
	cab.clear_all_zones()
	cab.flicker(1.5)
	for e in enemies:
		e._glow_set(0.0)
	toast_msg("ЛИФТ РАЗБИТ", Color(1, 0.4, 0.3))

func best_dmg(it: Item) -> float:
	var d: float = it.weapon.stats()["dmg"]
	if it.holder != null:
		d += 1000.0
	return d

# ------------------------------ Ход забега ------------------------------
func _place_starter_idle() -> void:
	# на экране-заставке: стартовые детали уже лежат на верстаке
	_clear_all()
	_spawn_starter_kit()

func _clear_all() -> void:
	for it in items.duplicate():
		remove_item(it)
	for e in enemies:
		if is_instance_valid(e):
			e.queue_free()
	enemies.clear()
	if boss != null and is_instance_valid(boss):
		boss.queue_free()
	boss = null
	for p in projs:
		(p["node"] as Node).queue_free()
	projs.clear()
	cab.clear_all_zones()

func _spawn_starter_kit() -> void:
	var kit := [["h_wrench", 0], ["s_pipe", 0], ["d_hammer", 0], ["h_bikegrip", 0], ["s_mop", 0], ["d_pan", 0], ["d_fork", 1]]
	var z := -0.7
	for k in kit:
		var it := spawn_part(Data.make_part(k[0], k[1]), Vector3(randf_range(0.8, 1.1), 1.3 + z * 0.1, z), Vector3.ZERO)
		z += 0.25

func start_run() -> void:
	_clear_all()
	floor_n = 0
	hp = 100.0
	max_hp = 100.0
	buff_t = 0.0
	kills = 0
	stats_floors_cleared = 0
	_spawn_starter_kit()
	_fade_mat.albedo_color.a = 0.0
	if args.has("start-floor"):
		floor_n = int(args["start-floor"]) - 1
		if args.has("test-ghost"):
			ghost = {"floor": floor_n + 1, "spec": {"h": Data.make_part("h_drill", 2), "s": Data.make_part("s_chain", 1), "d": Data.make_part("d_saw", 3)}}
	begin_descend()

func descend_time() -> float:
	if args.has("fast"):
		return 3.0
	if floor_n == 1:
		return 30.0
	return maxf(16.0, 24.0 - floor_n * 0.08)

func begin_descend() -> void:
	state = S.DESCEND
	floor_n += 1
	cab.close_doors()
	sfx.play("door_close", Vector3(0, 1.2, -1.2), 0.0)
	sfx.set_lift(true)
	sfx.set_music("music_calm")
	timer = descend_time()
	next_kind = -1
	cab.select_button(-1)
	hall.build(floor_n)
	_clear_phase = 0
	if log_events:
		print("[floor] descend to ", floor_n)
	_refresh_screens()
	_update_bench_screen()

func arrive() -> void:
	state = S.FIGHT
	sfx.set_lift(false)
	sfx.set_music("music_fight")
	if Data.boss_for(floor_n) != "":
		cur_kind = 1
	elif next_kind >= 0:
		cur_kind = next_kind
	else:
		cur_kind = rng.randi() % 2
	cab.open_doors()
	sfx.play("door_open", Vector3(0, 1.2, -1.2), 2.0)
	_ensure_weapon()
	plan_floor()
	_floor_started_hp = hp
	hp = minf(max_hp, hp)
	if log_events:
		print("[floor] arrive ", floor_n, " kind=", cur_kind, " enemies=", _planned_count())
	_refresh_screens()

func _planned_count() -> int:
	var n := 0
	for w in waves:
		n += (w as Array).size()
	return n

func _ensure_weapon() -> void:
	var has_w := false
	for it in items:
		if it.kind == Item.K.WEAPON:
			has_w = true
	if has_w:
		return
	if (cab.docks[0] as Item.Snap).occupant != null and (cab.docks[1] as Item.Snap).occupant != null and (cab.docks[2] as Item.Snap).occupant != null:
		try_assemble()
		return
	var sp := {"h": Data.make_part("h_wrench", 0), "s": Data.make_part("s_pipe", 0), "d": Data.make_part("d_hammer", 0)}
	var w := Item.weapon_item(self, sp)
	add_item(w, Vector3(0.95, 1.25, 0.3))
	toast_msg("Запасной лом на верстаке!", Color(1, 0.8, 0.5))

func plan_floor() -> void:
	waves.clear()
	wave_i = 0
	wave_t = 0.0
	var fk: Dictionary = Data.FLOOR_KINDS[cur_kind]
	var budget: float = (3.0 + floor_n * 0.42) * fk["mul"]
	var bk := Data.boss_for(floor_n)
	if bk != "":
		budget = 1.5 + floor_n * 0.05
		boss = Boss.new()
		add_child(boss)
		boss.setup(self, bk, floor_n)
	var pool: Array = []
	for k in ["gearling", "buzzer", "welder", "brute"]:
		var d: Dictionary = Data.ENEMIES[k]
		if floor_n >= d["first"]:
			pool.append(k)
	var list: Array = []
	var guard := 0
	while budget > 0.5 and guard < 60:
		guard += 1
		var k: String = pool[rng.randi() % pool.size()]
		var c: float = Data.ENEMIES[k]["cost"]
		if k == "gearling" and rng.randf() < 0.4:
			c = 1.0
		if c <= budget + 0.4:
			list.append(k)
			budget -= c
		elif rng.randf() < 0.3:
			list.append("gearling")
			budget -= 1.0
	if list.size() > 14:
		list.resize(14)
	if ghost.has("floor") and ghost["floor"] == floor_n and bk == "":
		list.append("echo")
	var nw := 1 if list.size() < 3 else (2 if list.size() < 7 else 3)
	for w in nw:
		waves.append([])
	for i in list.size():
		var wi := mini(i * nw / maxi(1, list.size()), nw - 1)
		if list[i] == "echo":
			wi = nw - 1
		(waves[wi] as Array).append(list[i])
	if bk != "":
		waves.clear()
		waves.append(list.slice(0, mini(list.size(), 3)))
	_spawn_wave()

func _spawn_wave() -> void:
	if wave_i >= waves.size():
		return
	var wv: Array = waves[wave_i]
	wave_i += 1
	wave_t = 0.0
	var i := 0
	for k in wv:
		var pos := Vector3(randf_range(-5.0, 5.0), 0, randf_range(-14.0, -9.0))
		if k == "welder":
			pos = Vector3(randf_range(-4.0, 4.0), 0, randf_range(-12.0, -8.0))
		spawn_enemy(k, pos)
		i += 1

func spawn_enemy(k: String, pos: Vector3) -> Enemy:
	var e := Enemy.new()
	add_child(e)
	var spec := {}
	if k == "echo":
		spec = ghost.get("spec", {})
	e.setup(self, k, floor_n, spec)
	e.global_position = pos
	if k == "buzzer":
		e.global_position.y = 1.6
	enemies.append(e)
	e.rotation.y = 0.0
	return e

func on_enemy_died(e: Enemy) -> void:
	enemies.erase(e)
	kills += 1
	var p := e.body_pos()
	var chance: float = {"gearling": 0.22, "buzzer": 0.25, "welder": 0.5, "brute": 0.9, "echo": 0.0}[e.kind]
	if e.kind == "echo":
		# двойник отдаёт твоё старое оружие
		if not e.weapon_spec.is_empty():
			var w := Item.weapon_item(self, e.weapon_spec.duplicate(true))
			for k in w.spec:
				w.spec[k]["dur"] = maxf(w.spec[k]["dur"], w.spec[k]["max"] * 0.6)
			add_item(w, p)
			w.fly_to(cab.tray_pos + Vector3(0, 1.0, 0.3), 0.9)
			toast_msg("Двойник отдаёт твоё старое оружие!", Color(0.6, 0.95, 1))
		ghost = {}
		_save()
	elif rng.randf() < chance:
		var part := Data.random_part(rng, floor_n, cur_kind)
		var it := spawn_part(part, p)
		it.fly_to(cab.tray_pos + Vector3(rng.randf_range(-0.1, 0.1), 1.0, rng.randf_range(-0.1, 0.4)), 0.9)
	if rng.randf() < 0.12:
		var ids := ["repair_kit", "repair_kit", "battery", "loot_core"]
		var l := spawn_loot(ids[rng.randi() % ids.size()], p)
		l.fly_to(cab.tray_pos + Vector3(rng.randf_range(-0.1, 0.1), 1.0, rng.randf_range(0.0, 0.5)), 0.9)
	_trim_items()

func on_boss_died(b: Boss) -> void:
	toast_msg("БОСС ПОВЕРЖЕН!", Color(1, 0.85, 0.4))
	for i in 3:
		var part := Data.random_part(rng, floor_n, 2)
		var it := spawn_part(part, hatch_pos())
		it.vel = Vector3(0, -1, 0)
	spawn_loot("loot_core", hatch_pos())
	spawn_loot("repair_kit", hatch_pos())
	sfx.play("win", head, -2.0)

func _floor_cleared() -> void:
	state = S.CLEAR
	timer = 3.2
	stats_floors_cleared += 1
	var fk: Dictionary = Data.FLOOR_KINDS[cur_kind]
	var n: int = fk["parts"]
	for i in n:
		var part := Data.random_part(rng, floor_n, fk["rar"])
		spawn_part(part, hatch_pos())
	if cur_kind == 2:
		spawn_loot("repair_kit", hatch_pos())
		spawn_loot("battery", hatch_pos())
	elif rng.randf() < 0.25:
		spawn_loot("loot_core", hatch_pos())
	if n > 0 or cur_kind == 2:
		sfx.play("pickup", Vector3(0.9, 2.0, 0), 0.0)
		toast_msg("Этаж −%d зачищен. Добыча упала в кабину" % floor_n, Color(0.7, 1.0, 0.8))
	hp = minf(max_hp, hp + 8.0)
	if floor_n > best_floor:
		best_floor = floor_n
		_save()
	_trim_items()
	if log_events:
		print("[floor] cleared ", floor_n, " hp=", int(hp), " items=", items.size())
	_refresh_screens()

func toast_msg(s: String, c := Color.WHITE) -> void:
	toast.text = s
	toast.modulate = c
	toast.visible = true
	_toast_t = 3.0

# ------------------------------ Экраны ------------------------------
func _update_bench_screen() -> void:
	_refresh_bench()

func _refresh_screens() -> void:
	var fnum := "−%d" % maxi(floor_n, 1)
	cab.scr_sign.text = fnum
	match state:
		S.TITLE:
			cab.scr_door.text = "ЭТАЖ −100\nЖМИ КНОПКУ"
			cab.scr_door.modulate = Color(1, 0.8, 0.3)
			var best := "Лучший спуск: −%d" % best_floor if best_floor > 0 else "Ещё ни разу не спускался"
			var gh := ""
			if ghost.has("floor"):
				gh = "\nНа этаже −%d тебя ждёт Двойник с твоим оружием" % ghost["floor"]
			cab.scr_floor.text = "ЭТАЖ −100\nЛифт падает. Собери оружие из хлама, пока едешь вниз. Отбивайся от роботов, дойди до дна.\n%s%s" % [best, gh]
			cab.scr_floor.modulate = Color(0.6, 1.0, 0.8)
		S.DESCEND:
			cab.scr_door.text = "СПУСК −%d   %d с" % [floor_n, int(ceil(timer))]
			cab.scr_door.modulate = Color(1, 0.8, 0.3)
			var boss_floor := Data.boss_for(floor_n) != ""
			if boss_floor:
				cab.scr_floor.text = "НА ЭТАЖЕ −%d БОСС\nГотовь оружие.\nСлабые места босса открываются на несколько секунд после его ударов.\n" % floor_n
			else:
				var t := "ВЫБЕРИ ЭТАЖ −%d\n" % floor_n
				for i in 3:
					var k: Dictionary = Data.FLOOR_KINDS[i]
					t += "%s%d  %s\n    %s\n" % [">" if i == next_kind else " ", i + 1, k["n"], k["d"]]
				cab.scr_floor.text = t
			cab.scr_floor.modulate = Color(0.7, 1.0, 0.85)
		S.FIGHT:
			var left := enemies.size()
			var bf := ""
			if boss != null and is_instance_valid(boss) and boss.alive:
				bf = "\nБОСС: %d%%" % int(round(boss.hp_frac() * 100.0))
			cab.scr_door.text = "ЭТАЖ −%d   врагов: %d%s" % [floor_n, left + _wave_left(), bf.replace("\n", "  ")]
			cab.scr_door.modulate = Color(1, 0.4, 0.3)
			cab.scr_floor.text = "БОЙ\nУбей всех. Добыча сама прилетит в кабину.\n\nЗдоровье %d/%d" % [int(hp), int(max_hp)]
			cab.scr_floor.modulate = Color(1, 0.6, 0.5)
		S.CLEAR:
			cab.scr_door.text = "ЭТАЖ −%d ЗАЧИЩЕН" % floor_n
			cab.scr_door.modulate = Color(0.4, 1, 0.6)
			cab.scr_floor.text = "Хорошая работа.\nЗаберись в добыче, пока двери не закрылись."
			cab.scr_floor.modulate = Color(0.7, 1, 0.8)
		S.DEAD:
			cab.scr_door.text = "ЛИФТ РАЗБИТ"
			cab.scr_door.modulate = Color(1, 0.3, 0.2)
			cab.scr_floor.text = "%s\nНажми любую кнопку, чтобы начать заново." % _death_text
			cab.scr_floor.modulate = Color(1, 0.6, 0.5)
		S.WIN:
			cab.scr_door.text = "ДНО! ЭТАЖ −100"
			cab.scr_door.modulate = Color(1, 0.9, 0.3)
			cab.scr_floor.text = "Ты дошёл до дна и сломал Прораба. Лифт цел. Пока что.\nНажми любую кнопку, чтобы спуститься снова."
			cab.scr_floor.modulate = Color(1, 0.95, 0.6)
	_refresh_bench()

func _wave_left() -> int:
	var n := 0
	for i in range(wave_i, waves.size()):
		n += (waves[i] as Array).size()
	return n

func _refresh_bench() -> void:
	var sp := {}
	var names := ["Рукоять", "Древко", "Голова"]
	var keys := ["h", "s", "d"]
	var lines := "ВЕРСТАК\n"
	for i in 3:
		var occ: Item = (cab.docks[i] as Item.Snap).occupant
		if occ != null:
			sp[keys[i]] = occ.spec
			lines += "%s: есть\n" % names[i]
		else:
			lines += "%s: —\n" % names[i]
	var hint := ""
	if sp.size() == 3:
		var st := Weapon.calc(sp, 0.0)
		lines += "Урон %d  вес %.1f" % [int(round(st["dmg"])), st["wt"]]
		hint = "Готово: нажми зелёную кнопку\n" + String(Data.PARTS[sp["d"]["id"]]["desc"])
	else:
		hint = "Ставь детали в гнёзда по цвету колец:\nоранжевое — рукоять, голубое — древко,\nфиолетовое — голова. Потом зелёная кнопка.\nГотовое оружие, брошенное на кольцо, разбирается."
	cab.scr_bench.text = lines
	cab.scr_bench.modulate = Color(0.75, 1.0, 0.8)
	cab.scr_hint.text = hint
	cab.scr_hint.modulate = Color(1.0, 0.95, 0.75)

# ------------------------------ Главный цикл ------------------------------
func _physics_process(dt: float) -> void:
	_tgame += dt
	rig.update_turn()
	head = rig.head_pos()
	if not rig.vr:
		_desktop(dt)
	if rig.button_pressed("b") or rig.button_pressed("y"):
		rig.tilt_i = (rig.tilt_i + 1) % Rig.HAND_TILT.size()
		toast_msg("Наклон оружия: %d°" % int(rig.tilt()), Color(0.8, 0.9, 1))
	if rig.button_pressed("a") or rig.button_pressed("x"):
		_recall(1 if rig.button("a") else 0)
	if rig.button_pressed("menu"):
		toast_msg("Хват — взять. Курок — особый удар. Правый стик — поворот.\nB или Y — наклон оружия. A или X — вернуть оружие в руку.", Color(1, 1, 1))
		_toast_t = 7.0
	invuln = maxf(0.0, invuln - dt)
	parry_t = maxf(0.0, parry_t - dt)
	buff_t = maxf(0.0, buff_t - dt)
	for it in items.duplicate():
		if is_instance_valid(it):
			it.tick(dt)
	_poke_buttons(dt)
	for h in hands:
		if h.held != null and h.held.kind == Item.K.WEAPON:
			process_weapon(h, h.held, dt)
	_update_projs(dt)
	_state_tick(dt)
	_update_ui(dt)
	_debug_tick(dt)

func _recall(i: int) -> void:
	# вернуть любое оружие в руку, если оно улетело
	var h: Hand = hands[i]
	if h.held != null:
		return
	var best: Item = null
	for it in items:
		if it.kind == Item.K.WEAPON and it.holder == null:
			best = it
			break
	if best == null:
		return
	if best.snapped != null:
		best.snapped.occupant = null
		best.snapped = null
	best.holder = h
	h.held = best
	sfx.play("pickup", h.xf.origin, -4.0)

func _poke_buttons(dt: float) -> void:
	for k in _press_cd.keys():
		_press_cd[k] = maxf(0.0, _press_cd[k] - dt)
	for h in hands:
		var tip: Vector3 = h.xf.origin + (-h.xf.basis.z) * 0.06
		var btns: Array = []
		for i in 3:
			btns.append(["f%d" % i, cab.floor_button_pos(i)])
		btns.append(["asm", cab.assemble_button_pos()])
		for b in btns:
			var key: String = b[0]
			if _press_cd.get(key, 0.0) > 0.0:
				continue
			var near: bool = tip.distance_to(b[1]) < 0.085 or h.xf.origin.distance_to(b[1]) < 0.075
			if not near:
				continue
			if h.held != null and h.held.kind == Item.K.WEAPON and h.vel.length() > 2.5:
				continue
			_press_cd[key] = 0.8
			_on_button(key, h)

func _on_button(key: String, h: Hand) -> void:
	rig.haptic(h.idx, 0.5, 0.08)
	if key == "asm":
		cab.press_anim(cab.btn_assemble)
		sfx.play("button", cab.assemble_button_pos(), 0.0)
		if state == S.TITLE or state == S.DEAD or state == S.WIN:
			_start_from_menu()
			return
		try_assemble()
		return
	var i := int(key.substr(1))
	cab.press_anim(cab.btn_floor[i])
	sfx.play("button", cab.floor_button_pos(i), 0.0)
	if state == S.TITLE or state == S.DEAD or state == S.WIN:
		_start_from_menu()
	elif state == S.DESCEND and Data.boss_for(floor_n) == "":
		next_kind = i
		cab.select_button(i)
		_refresh_screens()
		toast_msg("Этаж −%d: %s" % [floor_n, Data.FLOOR_KINDS[i]["n"]], Data.FLOOR_KINDS[i]["c"])

func _start_from_menu() -> void:
	if state == S.DEAD and timer > 5.0:
		return
	start_run()

func _state_tick(dt: float) -> void:
	match state:
		S.TITLE:
			cab.select_button(-1)
		S.DESCEND:
			timer -= dt
			_scr_t -= dt
			if _scr_t <= 0.0:
				_scr_t = 0.25
				_refresh_screens()
			if timer <= 0.0:
				arrive()
		S.FIGHT:
			wave_t += dt
			var alive := 0
			for e in enemies:
				if e.alive:
					alive += 1
			var boss_alive := boss != null and is_instance_valid(boss) and boss.alive
			if wave_i < waves.size() and (alive <= 1 or wave_t > 16.0) and cab.is_open():
				_spawn_wave()
			_scr_t -= dt
			if _scr_t <= 0.0:
				_scr_t = 0.4
				_refresh_screens()
			if log_events and boss_alive and int(_tgame * 2.0) != int((_tgame - dt) * 2.0) and int(_tgame) % 4 == 0:
				print("[boss] t=%.0f state=%s exposed=%s hp=%d%% z=%.1f enemies=%d" % [_tgame, boss.state, boss.exposed, int(boss.hp_frac() * 100.0), boss.position.z, alive])
			var done := alive == 0 and wave_i >= waves.size() and not boss_alive
			if boss != null and is_instance_valid(boss) and boss.state == "dying":
				done = false
			if done:
				_floor_cleared()
		S.CLEAR:
			timer -= dt
			if timer <= 0.0 and _clear_phase == 0:
				_clear_phase = 1
				if floor_n >= Data.MAX_FLOOR:
					state = S.WIN
					if log_events:
						print("[floor] WIN")
					sfx.play("win", head, 2.0)
					best_floor = Data.MAX_FLOOR
					_save()
					_refresh_screens()
					return
				cab.close_doors()
				timer = 1.6
				sfx.play("door_close", Vector3(0, 1.2, -1.2), 0.0)
			elif timer <= 0.0 and _clear_phase == 1:
				if boss != null and is_instance_valid(boss):
					boss.queue_free()
				boss = null
				begin_descend()
		S.DEAD:
			timer -= dt
			if timer <= 0.0:
				state = S.TITLE
				_clear_all()
				_spawn_starter_kit()
				hp = max_hp
				floor_n = 0
				cab.close_doors()
				sfx.set_music("music_calm")
				_refresh_screens()
		S.WIN:
			cab.select_button(-1)

func _update_ui(dt: float) -> void:
	# красная виньетка при ударе
	_hurt_flash = maxf(0.0, _hurt_flash - dt * 2.0)
	var low := clampf((35.0 - hp) / 35.0, 0.0, 1.0) * 0.35
	_vig_mat.albedo_color.a = clampf(_hurt_flash * 0.8 + low, 0.0, 0.85)
	if _toast_t > 0.0:
		_toast_t -= dt
		var pos := head + (-rig.head_basis().z) * 1.1 + Vector3(0, 0.22, 0)
		toast.global_position = pos
		toast.look_at(2.0 * pos - head, Vector3.UP)
		if _toast_t <= 0.0:
			toast.visible = false
	# часы на левой руке: показываются, когда поднимаешь руку к лицу
	var hl: Hand = hands[0]
	var d := hl.xf.origin.distance_to(head)
	wrist.visible = d < 0.5 and hl.xf.origin.y > head.y - 0.32
	if wrist.visible:
		var wp := hl.xf.origin + Vector3(0, 0.09, 0)
		wrist.global_position = wp
		wrist.look_at(2.0 * wp - head, Vector3.UP)
		_hud_t -= dt
		if _hud_t <= 0.0:
			_hud_t = 0.2
			_refresh_wrist()
	# затемнение смерти
	if state == S.DEAD:
		_fade_mat.albedo_color.a = clampf((9.0 - timer) / 4.0, 0.0, 0.85)
	else:
		_fade_mat.albedo_color.a = maxf(0.0, _fade_mat.albedo_color.a - dt * 2.0)

func _refresh_wrist() -> void:
	var t := "ЗДОРОВЬЕ %d/%d\nЭТАЖ −%d" % [int(hp), int(max_hp), maxi(floor_n, 1)]
	if buff_t > 0.0:
		t += "\nЗАРЯД %d с" % int(buff_t)
	for h in hands:
		if h.held != null and h.held.kind == Item.K.WEAPON:
			var w: Weapon = h.held.weapon
			t += "\nПрочность %d%%" % int(w.durability_frac() * 100.0)
			var st: Dictionary = w.stats()
			if st["sp"] != "":
				t += "  особый: %s" % ("готов" if w.cd <= 0.0 else "%d с" % int(ceil(w.cd)))
			break
	wrist.text = t
	wrist.modulate = Color(0.7, 1.0, 0.8) if hp > 35.0 else Color(1, 0.5, 0.4)

# ------------------------------ Режим для ПК ------------------------------
func _input(ev: InputEvent) -> void:
	if rig.vr:
		return
	if ev is InputEventMouseButton and ev.pressed and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and not args.has("bot"):
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if ev is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_desk_yaw -= ev.relative.x * 0.003
		_desk_pitch = clampf(_desk_pitch - ev.relative.y * 0.003, -1.2, 1.2)
	if ev is InputEventKey and ev.pressed and ev.keycode == KEY_ESCAPE:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func _desktop(dt: float) -> void:
	if _bot != null:
		return
	rig.origin.rotation.y = _desk_yaw
	rig.cam.rotation.x = _desk_pitch
	var mv := Vector3.ZERO
	if Input.is_key_pressed(KEY_W): mv.z -= 1
	if Input.is_key_pressed(KEY_S): mv.z += 1
	if Input.is_key_pressed(KEY_A): mv.x -= 1
	if Input.is_key_pressed(KEY_D): mv.x += 1
	rig.origin.global_position += rig.origin.global_basis * mv * 1.4 * dt
	var p := rig.origin.global_position
	p.x = clampf(p.x, -1.1, 1.1)
	p.z = clampf(p.z, -0.9, 1.1)
	rig.origin.global_position = p
	var base := rig.cam.global_position
	_desk_swing = maxf(0.0, _desk_swing - dt * 3.0)
	if Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and _desk_swing <= 0.0:
		_desk_swing = 1.0
	var sw := sin(_desk_swing * PI)
	var yaw := Basis(Vector3.UP, rig.origin.rotation.y)
	var aim := yaw * Basis(Vector3.RIGHT, _desk_pitch)
	var r_off := Vector3(0.28, -0.42, -0.35) + Vector3(-0.35 * sw, 0.25 * sw, -0.2 * sw)
	var l_off := Vector3(-0.28, -0.42, -0.35)
	rig.sim_xf[1] = Transform3D(aim * Basis(Vector3.RIGHT, deg_to_rad(10.0 - 70.0 * sw)), base + aim * r_off)
	rig.sim_xf[0] = Transform3D(aim, base + aim * l_off)
	rig.sim_grip[1] = 1.0 if Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT) else 0.0
	rig.sim_grip[0] = 1.0 if Input.is_key_pressed(KEY_Q) else 0.0
	rig.sim_trig[1] = 1.0 if Input.is_key_pressed(KEY_SPACE) else 0.0
	rig.sim_trig[0] = 1.0 if Input.is_key_pressed(KEY_E) else 0.0

# ------------------------------ Отладка и автотесты ------------------------------
func _debug_tick(_dt: float) -> void:
	if _shot_path != "" and _tgame > _shot_at:
		var img := get_viewport().get_texture().get_image()
		img.save_png(_shot_path)
		print("[shot] saved ", _shot_path)
		_shot_path = ""
		if args.has("quit-after-shot"):
			get_tree().quit()
	if _stop_floor > 0 and floor_n >= _stop_floor and state == S.DESCEND:
		print("[test] reached floor ", floor_n, " best=", best_floor, " hits=", stats_hits, " kills=", kills, " hp=", int(hp))
		get_tree().quit()
	if args.has("kill-boss") and boss != null and is_instance_valid(boss) and boss.alive and boss.state == "idle" and _tgame > float(args["kill-boss"]):
		for w in boss.weak:
			w["alive"] = false
			(w["glow"] as Node3D).visible = false
		boss.die()
	if args.has("max-time") and _tgame > float(args["max-time"]):
		print("[test] time over: floor=", floor_n, " state=", state, " hits=", stats_hits, " kills=", kills, " hp=", int(hp), " items=", items.size())
		get_tree().quit()
