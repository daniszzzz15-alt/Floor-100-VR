class_name Weapon
extends Node3D
## Оружие, собранное из трёх деталей: рукоять -> древко -> голова.
## Все детали вытянуты вдоль -Z; у каждой есть узел «Out» на дальнем конце.

signal part_broke(kind: String)

var spec: Dictionary = {}          # "h", "s", "d" -> {id, rar, dur, max}
var handle_n: Node3D
var shaft_n: Node3D
var head_n: Node3D
var head_out: Node3D
var shaft_out: Node3D
var cd := 0.0                      # перезарядка особого удара
var charged := false               # молоток: следующий удар усилен
var rev_t := 0.0                   # пила: время раскрутки
var reach := 0.5
var _joints: Array[Node3D] = []
var _ang: Array[Vector2] = []
var _pv := Vector3.ZERO
var _pp := Vector3.ZERO
var _first := true
var prev_head: Array = []          # [a, b] прошлого кадра
var prev_shaft: Array = []
var stat_cache := {}
var dead := false

static func make(sp: Dictionary) -> Weapon:
	var w := Weapon.new()
	w.spec = sp
	w.rebuild()
	return w

func rebuild() -> void:
	for c in get_children():
		remove_child(c)
		c.queue_free()
	_joints.clear()
	_ang.clear()
	handle_n = null
	shaft_n = null
	head_n = null
	head_out = null
	shaft_out = null
	var parent: Node3D = self
	for k in ["h", "s", "d"]:
		if not spec.has(k) or spec[k] == null:
			continue
		var part: Dictionary = spec[k]
		var n := U.inst("res://models/parts/%s.glb" % part["id"])
		parent.add_child(n)
		if parent != self:
			n.transform = Transform3D.IDENTITY
		var out := U.find(n, "Out")
		match k:
			"h": handle_n = n
			"s":
				shaft_n = n
				shaft_out = out
			"d":
				head_n = n
				head_out = out
		if out != null:
			parent = out
	if spec.has("s") and spec["s"] != null and spec["s"]["id"] == "s_chain" and shaft_n != null:
		for i in 7:
			var j := U.find_exact(shaft_n, "J%d" % i)
			if j != null:
				_joints.append(j)
				_ang.append(Vector2.ZERO)
	_first = true
	stat_cache = _stats()
	reach = stat_cache["reach"]

func _stats() -> Dictionary:
	return Weapon.calc(spec, _model_len())

## Характеристики по набору деталей (используется и для предпросмотра на верстаке).
static func calc(sp: Dictionary, length: float) -> Dictionary:
	var h = sp.get("h")
	var s = sp.get("s")
	var d = sp.get("d")
	var base := 5.0
	var radius := 0.045
	var mult := 1.0
	var wt := 0.1
	var tags: Array = []
	var spc := ""
	var cdm := 0.0
	if d != null:
		var pd: Dictionary = Data.PARTS[d["id"]]
		base = pd["dmg"] * Data.rarity_mult(d["rar"])
		radius = pd["r"]
		wt += pd["wt"]
		spc = pd["sp"]
		cdm = pd["cd"] * (1.0 - 0.05 * d["rar"])
	for p in [s, h]:
		if p == null:
			continue
		var pp: Dictionary = Data.PARTS[p["id"]]
		mult *= pp["dmg"] * (1.0 + (Data.rarity_mult(p["rar"]) - 1.0) * 0.5)
		wt += pp["wt"]
		tags.append(pp["tag"])
	if tags.has("sweep"):
		radius += 0.06
	if tags.has("grab"):
		radius += 0.04
	var dmg := base * mult
	if d == null:
		dmg = 4.0 * mult
	return {"dmg": dmg, "radius": radius, "wt": wt, "tags": tags, "sp": spc, "cd": cdm,
		"reach": length, "vneed": 1.8 + 1.4 * wt}

## Длина оружия: сумма смещений узлов Out (у деталей нет поворотов).
func _model_len() -> float:
	var pos := Vector3.ZERO
	for n in [handle_n, shaft_n, head_n]:
		if n == null:
			continue
		var o := U.find(n, "Out")
		if o == null:
			continue
		var q: Node = o
		while q != null and q != n:
			pos += (q as Node3D).position
			q = q.get_parent()
	return maxf(pos.length(), 0.15)

func stats() -> Dictionary:
	return stat_cache

func has_tag(t: String) -> bool:
	return (stat_cache["tags"] as Array).has(t)

func total_dmg_text() -> String:
	return "%d" % int(round(stat_cache["dmg"]))

## Возвращает отрезки для проверки попаданий: [{a, b, r, m}]
func segments() -> Array:
	var out: Array = []
	var st := stat_cache
	if head_n != null:
		var a := head_n.global_position
		var b := head_out.global_position if head_out != null else a - head_n.global_basis.z * 0.2
		out.append({"a": a, "b": b, "r": st["radius"], "m": 1.0, "kind": "d"})
	if shaft_n != null:
		var a2 := shaft_n.global_position
		var b2 := shaft_out.global_position if shaft_out != null else a2 - shaft_n.global_basis.z * 0.3
		out.append({"a": a2, "b": b2, "r": 0.04, "m": 0.35 if head_n != null else 1.0, "kind": "s"})
	elif head_n == null and handle_n != null:
		var a3 := handle_n.global_position
		out.append({"a": a3, "b": a3 - handle_n.global_basis.z * 0.12, "r": 0.05, "m": 0.6, "kind": "h"})
	return out

## Износ: возвращает true, если какая-то деталь сломалась
func wear(kind: String, amt: float) -> bool:
	if not spec.has(kind) or spec[kind] == null:
		return false
	var p: Dictionary = spec[kind]
	p["dur"] -= amt
	if p["dur"] <= 0.0:
		spec.erase(kind)
		part_broke.emit(kind)
		if kind == "h":
			dead = true
		else:
			rebuild()
		return true
	return false

func durability_frac() -> float:
	var lo := 1.0
	for k in ["h", "s", "d"]:
		if spec.has(k) and spec[k] != null:
			lo = minf(lo, float(spec[k]["dur"]) / float(spec[k]["max"]))
	return lo

func _process(dt: float) -> void:
	if _joints.is_empty() or dt <= 0.0:
		return
	var p := global_position
	if _first:
		_pp = p
		_pv = Vector3.ZERO
		_first = false
		return
	var v := (p - _pp) / dt
	var a := (v - _pv) / dt
	_pp = p
	_pv = v
	var d := (Vector3(0, -9.8, 0) - a).limit_length(60.0)
	var dl := global_basis.inverse() * d
	var tx := clampf(dl.y * 0.012, -0.55, 0.55)
	var ty := clampf(-dl.x * 0.012, -0.55, 0.55)
	var k := _joints.size()
	for i in k:
		var lag := minf(1.0, dt * (22.0 - i * 2.2))
		_ang[i] = _ang[i].lerp(Vector2(tx, ty) / k * 1.4, lag)
		_joints[i].rotation = Vector3(_ang[i].x, _ang[i].y, 0.0)
