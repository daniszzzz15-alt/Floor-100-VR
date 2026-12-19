class_name Bot
extends Node
## Автотест для ПК: «играет» через те же виртуальные руки, что и человек.
## Запуск: godot --path . -- --bot --floors=12 --max-time=600

var g
var rig: Rig
var _hand_pos := [Vector3(-0.3, 1.1, -0.2), Vector3(0.3, 1.1, -0.2)]
var _hand_basis := [Basis(), Basis()]
var _busy := false
var _t := 0.0
var _swing_phase := 0.0
var _target_pos := Vector3.ZERO

func setup(game) -> void:
	g = game
	rig = g.rig
	process_physics_priority = -30

func _physics_process(dt: float) -> void:
	_t += dt
	for i in 2:
		rig.sim_xf[i] = Transform3D(_hand_basis[i], _hand_pos[i])
	if _busy:
		return
	match g.state:
		0:   # TITLE
			if _t > 1.0:
				_busy = true
				await _press(0)
				_busy = false
		1:   # DESCEND
			_busy = true
			await _craft()
			_busy = false
		2:   # FIGHT
			_busy = true
			await _fight()
			_busy = false
		3:   # CLEAR
			_busy = true
			await _tidy()
			_busy = false
		4, 5:
			_busy = true
			await _press(1)
			_busy = false

func _frame() -> void:
	await get_tree().physics_frame

func _move(i: int, target: Vector3, speed: float, orient := Vector3.ZERO) -> void:
	var guard := 0
	while _hand_pos[i].distance_to(target) > 0.015 and guard < 400:
		guard += 1
		var d: Vector3 = target - _hand_pos[i]
		var step := speed * get_physics_process_delta_time()
		_hand_pos[i] += d.limit_length(step)
		if orient != Vector3.ZERO:
			_hand_basis[i] = Basis.looking_at(orient.normalized(), Vector3.UP)
		await _frame()

func _grip(i: int, v: float) -> void:
	rig.sim_grip[i] = v
	await _frame()
	await _frame()

func _press(btn: int) -> void:
	var p: Vector3 = g.cab.assemble_button_pos() if btn == 1 else g.cab.floor_button_pos(1)
	await _move(0, p + Vector3(0, 0.12, 0.0), 2.5)
	await _move(0, p + Vector3(0, 0.0, 0.0), 1.0)
	await _frame()
	await _move(0, Vector3(-0.3, 1.1, 0.0), 2.5)

func _grab_to(i: int, it: Item, dest: Vector3) -> void:
	if not is_instance_valid(it):
		return
	await _move(i, it.global_position + Vector3(0, 0.02, 0.0), 3.0)
	await _grip(i, 1.0)
	await _move(i, dest + Vector3(0, 0.08, 0), 2.5)
	await _grip(i, 0.0)
	await _move(i, dest + Vector3(0, 0.25, 0), 2.0)

func _score_part(it: Item) -> float:
	var pd: Dictionary = Data.PARTS[it.spec["id"]]
	var s := 0.0
	if pd["k"] == "d":
		s = pd["dmg"] * Data.rarity_mult(it.spec["rar"])
	else:
		s = pd["dmg"] * 10.0 * Data.rarity_mult(it.spec["rar"]) + float(pd["dur"]) * 0.05
	return s * (float(it.spec["dur"]) / float(it.spec["max"]) + 0.2)

func _craft() -> void:
	# если оружие уже есть и целое — выбираем этаж и ждём
	var has_good := false
	for it in g.items:
		if it.kind == Item.K.WEAPON and not it.weapon.dead and it.weapon.durability_frac() > 0.35:
			has_good = true
	if not has_good:
		await _assemble_best()
	else:
		# попробовать улучшить: если на верстаке лежат детали лучше
		pass
	if g.state == 1 and g.next_kind < 0 and Data.boss_for(g.floor_n) == "":
		var kind := 0 if g.hp < 45.0 else 1
		if g.hp < 45.0:
			kind = 2
		await _press_floor(kind)
	# взять оружие в правую руку, если не в руке
	await _hold_weapon()
	await _frame()
	await get_tree().create_timer(0.2).timeout

func _press_floor(i: int) -> void:
	var p: Vector3 = g.cab.floor_button_pos(i)
	await _move(0, p + Vector3(0, 0.1, 0), 2.5)
	await _move(0, p, 1.0)
	await _frame()
	await _move(0, Vector3(-0.3, 1.1, 0.0), 2.5)

func _hold_weapon() -> void:
	if g.hands[1].held != null and g.hands[1].held.kind == Item.K.WEAPON:
		return
	var w: Item = null
	for it in g.items:
		if it.kind == Item.K.WEAPON and not it.weapon.dead and it.holder == null:
			w = it
			break
	if w == null:
		return
	await _move(1, w.global_position + Vector3(0, 0.02, 0.0), 3.0)
	await _grip(1, 1.0)
	await _move(1, Vector3(0.25, 1.15, -0.2), 2.5, Vector3(0, 0, -1))

func _assemble_best() -> void:
	if g.hands[1].held != null:
		await _grip(1, 0.0)
	var best := {}
	for it in g.items:
		if it.kind != Item.K.PART or it.holder != null:
			continue
		var k: String = Data.PARTS[it.spec["id"]]["k"]
		if it.snapped != null:
			continue
		if not best.has(k) or _score_part(it) > _score_part(best[k]):
			best[k] = it
	for k in ["h", "s", "d"]:
		var i := ["h", "s", "d"].find(k)
		var dock: Item.Snap = g.cab.docks[i]
		if dock.occupant != null:
			continue
		if not best.has(k):
			continue
		await _grab_to(1, best[k], dock.pos)
	await _press_asm()

func _press_asm() -> void:
	var p: Vector3 = g.cab.assemble_button_pos()
	await _move(0, p + Vector3(0, 0.12, 0), 2.5)
	await _move(0, p, 1.0)
	await _frame()
	await _move(0, Vector3(-0.3, 1.1, 0.0), 2.5)

func _tidy() -> void:
	# между этажами: подобрать расходники и поднести к голове, лучшие детали — на верстак
	for it in g.items.duplicate():
		if not is_instance_valid(it) or it.kind != Item.K.LOOT or it.holder != null:
			continue
		var use: bool = (it.spec["id"] == "repair_kit" and g.hp < g.max_hp - 25.0) or it.spec["id"] != "repair_kit"
		if not use:
			continue
		await _move(0, it.global_position + Vector3(0, 0.02, 0), 3.0)
		await _grip(0, 1.0)
		await _move(0, g.head + Vector3(0, -0.15, -0.1), 3.0)
		await _grip(0, 0.0)
		await _move(0, Vector3(-0.3, 1.1, 0.0), 3.0)
	await get_tree().create_timer(0.3).timeout

func _fight() -> void:
	if g.hands[1].held == null:
		await _hold_weapon()
	var hr: Hand = g.hands[1]
	var targets: Array = []
	for e in g.enemies:
		if e.alive:
			targets.append(e)
	var tgt = null
	var bd := 1e9
	var boss_t = null
	if g.boss != null and is_instance_valid(g.boss) and g.boss.alive:
		boss_t = g.boss
	if boss_t != null and boss_t.exposed:
		# бьём по открытым слабым местам
		var ws: Array = boss_t.hit_spheres()
		for s in ws:
			if s["w"] >= 0:
				var d: float = (s["c"] as Vector3).distance_to(g.head)
				if d < bd:
					bd = d
					tgt = s["c"]
	if tgt == null:
		for e in targets:
			var d2: float = e.body_pos().distance_to(g.head)
			if d2 < bd:
				bd = d2
				tgt = e.body_pos()
	# уйти от красной зоны босса
	if boss_t != null and boss_t.zones.size() > 0:
		await _dodge()
	if tgt == null:
		await _frame()
		_hand_pos[1] = _hand_pos[1].lerp(Vector3(0.25, 1.15, -0.2), 0.1)
		return
	var tp: Vector3 = tgt
	var reach := 1.0
	var w: Weapon = null
	if hr.held != null and hr.held.kind == Item.K.WEAPON:
		w = hr.held.weapon
		reach = float(w.stats()["reach"])
	# тело стоит у двери, чтобы доставать
	var stand := Vector3(clampf(tp.x * 0.5, -0.5, 0.5), 0.0, clampf(tp.z + reach * 0.7 + 0.2, -0.9, 0.6))
	var po: Vector3 = rig.origin.global_position
	rig.origin.global_position = po.lerp(Vector3(stand.x, 0, stand.z), 0.08)
	var dirv: Vector3 = tp - g.head
	dirv.y = clampf(dirv.y, -0.5, 0.5)
	var side := Vector3.UP.cross(dirv.normalized()).normalized()
	var swing_from := tp - dirv.normalized() * reach * 0.6 + side * 0.45 + Vector3(0, 0.1, 0)
	var swing_to := tp - dirv.normalized() * reach * 0.6 - side * 0.45
	swing_from = _clamp_hand(swing_from)
	swing_to = _clamp_hand(swing_to)
	var look := (tp - swing_from)
	await _move(1, swing_from, 5.0, look)
	# особый удар иногда
	if randf() < 0.3:
		rig.sim_trig[1] = 1.0
		await _frame()
		await _frame()
		rig.sim_trig[1] = 0.0
	var steps := 0
	while _hand_pos[1].distance_to(swing_to) > 0.05 and steps < 60:
		steps += 1
		_hand_pos[1] += (swing_to - _hand_pos[1]).limit_length(7.0 / 72.0)
		_hand_basis[1] = Basis.looking_at(((tp - _hand_pos[1]).normalized() + (swing_to - swing_from).normalized() * 0.3).normalized(), Vector3.UP)
		await _frame()

func _clamp_hand(p: Vector3) -> Vector3:
	var o: Vector3 = rig.origin.global_position
	var d: Vector3 = p - (g.head - Vector3(0, 0.3, 0))
	d = d.limit_length(1.0)
	return g.head - Vector3(0, 0.3, 0) + d

func _dodge() -> void:
	var b = g.boss
	var bc: Vector3 = g.body_center()
	var danger := false
	for z in b.zones:
		if g.cab.in_zone(z, bc):
			danger = true
	if not danger:
		return
	# искать безопасную точку в кабине
	var best := Vector3.ZERO
	var found := false
	for tx in [-0.8, 0.0, 0.8]:
		for tz in [-0.7, 0.0, 0.7]:
			var p := Vector3(tx, 0, tz)
			var ok := true
			for z in b.zones:
				if g.cab.in_zone(z, p):
					ok = false
			if ok:
				best = p
				found = true
	if found:
		var o := rig.origin.global_position
		var cam_off: Vector3 = g.head - o
		var goal := Vector3(best.x - cam_off.x, 0, best.z - cam_off.z)
		var steps := 0
		while rig.origin.global_position.distance_to(goal) > 0.08 and steps < 60:
			steps += 1
			rig.origin.global_position += (goal - rig.origin.global_position).limit_length(2.5 / 72.0)
			await _frame()
