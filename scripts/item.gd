class_name Item
extends Node3D
## Всё, что можно взять рукой: деталь, собранное оружие или расходник.
## Физика упрощённая и своя: падение на пол/верстак, скольжение, стены кабины.

enum K { PART, WEAPON, LOOT }

class Snap:
	var pos: Vector3
	var basis: Basis
	var kind := ""          # "h", "s", "d" — для деталей; "w" — для оружия
	var occupant: Item = null
	var radius := 0.2
	var name := ""

var kind: int = K.PART
var spec: Dictionary = {}
var weapon: Weapon
var model: Node3D
var vel := Vector3.ZERO
var holder: Hand = null
var snapped: Snap = null
var game
var glow: MeshInstance3D
var label: Label3D
var age := 0.0
var rest_t := 0.0
var resting := false
var _len := 0.2
var _label_t := 0.0
var _flying := false

static func part(g, p: Dictionary) -> Item:
	var it := Item.new()
	it.game = g
	it.kind = K.PART
	it.spec = p
	it.model = U.inst("res://models/parts/%s.glb" % p["id"])
	it.add_child(it.model)
	it._len = it._measure()
	it._finish(p["rar"])
	return it

static func weapon_item(g, sp: Dictionary) -> Item:
	var it := Item.new()
	it.game = g
	it.kind = K.WEAPON
	it.spec = sp
	it.weapon = Weapon.make(sp)
	it.add_child(it.weapon)
	it.model = it.weapon
	it._len = it.weapon.reach
	it.weapon.part_broke.connect(it._on_broke)
	var best := 0
	for k in sp:
		best = maxi(best, int(sp[k]["rar"]))
	it._finish(best)
	return it

static func loot(g, id: String) -> Item:
	var it := Item.new()
	it.game = g
	it.kind = K.LOOT
	it.spec = {"id": id}
	it.model = U.inst(Data.LOOT[id]["model"])
	it.add_child(it.model)
	it._len = 0.1
	it._finish(2)
	return it

func _measure() -> float:
	var o := U.find(model, "Out")
	if o == null:
		return 0.2
	var pos := Vector3.ZERO
	var q: Node = o
	while q != null and q != model:
		pos += (q as Node3D).position
		q = q.get_parent()
	return maxf(pos.length(), 0.1)

func _finish(rar: int) -> void:
	label = Label3D.new()
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.font_size = 40
	label.pixel_size = 0.0018
	label.outline_size = 8
	label.no_depth_test = true
	label.position = Vector3(0, 0.15, 0)
	label.visible = false
	label.top_level = true
	add_child(label)
	refresh_label()
	if rar >= 1 or kind == K.LOOT:
		glow = MeshInstance3D.new()
		var q := QuadMesh.new()
		q.size = Vector2(0.3, 0.3)
		var m := U.unlit_mat(Color(1, 1, 1, 0.35), true)
		m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		m.albedo_texture = Item.glow_tex()
		m.albedo_color = Data.rarity_color(rar)
		m.albedo_color.a = 0.55
		q.material = m
		glow.mesh = q
		glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		glow.position = Vector3(0, 0.0, -minf(_len * 0.4, 0.2))
		add_child(glow)

static var _gtex: GradientTexture2D
static func glow_tex() -> Texture2D:
	if _gtex == null:
		_gtex = GradientTexture2D.new()
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 1))
		g.set_color(1, Color(1, 1, 1, 0))
		_gtex.gradient = g
		_gtex.fill = GradientTexture2D.FILL_RADIAL
		_gtex.fill_from = Vector2(0.5, 0.5)
		_gtex.fill_to = Vector2(1.0, 0.5)
		_gtex.width = 64
		_gtex.height = 64
	return _gtex

func title() -> String:
	match kind:
		K.PART:
			return Data.part_title(spec)
		K.WEAPON:
			var st := weapon.stats()
			return "Оружие  урон %d" % int(round(st["dmg"]))
		_:
			return Data.LOOT[spec["id"]]["n"]

func refresh_label() -> void:
	match kind:
		K.PART:
			var pd: Dictionary = Data.PARTS[spec["id"]]
			label.text = "%s\n%s  %d/%d" % [Data.part_title(spec), pd["desc"].substr(0, 42), int(spec["dur"]), int(spec["max"])]
			label.modulate = Data.rarity_color(spec["rar"])
		K.WEAPON:
			var st := weapon.stats()
			label.text = "Оружие: урон %d  вес %.1f\n%s" % [int(round(st["dmg"])), st["wt"], _weapon_parts_text()]
			label.modulate = Color(1, 0.95, 0.8)
		_:
			label.text = "%s\n%s" % [Data.LOOT[spec["id"]]["n"], Data.LOOT[spec["id"]]["desc"]]
			label.modulate = Color(0.7, 1.0, 0.85)

func _weapon_parts_text() -> String:
	var a: Array = []
	for k in ["h", "s", "d"]:
		if spec.has(k) and spec[k] != null:
			a.append(Data.PARTS[spec[k]["id"]]["n"])
	return " + ".join(a)

func _on_broke(k: String) -> void:
	game.on_part_broke(self, k)

## Расстояние от точки до «хватательной» зоны предмета.
func grab_dist(p: Vector3) -> float:
	var o := global_position
	var f := -global_basis.z
	match kind:
		K.WEAPON:
			return sqrt(U.seg_dist2(p, o - f * 0.04, o + f * 0.13))
		K.PART:
			return sqrt(U.seg_dist2(p, o, o + f * minf(_len, 0.4))) + 0.02
		_:
			return o.distance_to(p + Vector3(0, -0.06, 0)) - 0.03

func hold_basis(tilt_deg: float) -> Basis:
	if kind == K.LOOT:
		return Basis()
	return Basis(Vector3.RIGHT, deg_to_rad(tilt_deg))

func tick(dt: float) -> void:
	age += dt
	# подпись: видна, когда рядом рука
	_label_t -= dt
	if _label_t <= 0.0:
		_label_t = 0.12
		var near := false
		if holder == null:
			for h in game.hands:
				if h.xf.origin.distance_to(global_position) < 0.4:
					near = true
		label.visible = near
	if label.visible:
		label.global_position = global_position + Vector3(0, 0.17, 0)
	if holder != null or _flying:
		return
	if snapped != null:
		var t := Transform3D(snapped.basis, snapped.pos)
		global_transform = global_transform.interpolate_with(t, minf(1.0, dt * 18.0))
		return
	if resting:
		if age > 0.0 and game.item_should_wake(self):
			resting = false
		else:
			rest_t += dt
			if rest_t > 10.0 and global_position.y < 0.4:
				game.rescue_item(self)
			return
	vel.y -= 9.8 * dt
	var p := global_position + vel * dt
	p = game.clamp_in_cab(p)
	var h: float = game.surface_y(p, global_position.y)
	var lift := 0.03 if kind != K.LOOT else 0.0
	if p.y < h + lift:
		p.y = h + lift
		if vel.y < -0.8:
			vel.y = -vel.y * 0.22
			game.sfx.play("drop", p, -6.0)
		else:
			vel.y = 0.0
		vel.x *= maxf(0.0, 1.0 - dt * 7.0)
		vel.z *= maxf(0.0, 1.0 - dt * 7.0)
		if vel.length() < 0.15:
			vel = Vector3.ZERO
			resting = true
			rest_t = 0.0
	global_position = p
	# выравнивание: лежит горизонтально
	var f := -global_basis.z
	var fl := Vector3(f.x, 0.0, f.z)
	if kind == K.LOOT:
		fl = Vector3(0, 0, -1)
		fl = -global_basis.z
		fl.y = 0.0
	if fl.length() < 0.05:
		fl = Vector3(0, 0, -1)
	var tb := Basis.looking_at(fl.normalized(), Vector3.UP)
	global_basis = global_basis.orthonormalized().slerp(tb, minf(1.0, dt * 9.0))

func throw(v: Vector3) -> void:
	vel = v
	resting = false
	rest_t = 0.0
	holder = null
	snapped = null

## Лёгкий полёт по дуге (добыча залетает в кабину)
func fly_to(target: Vector3, dur: float) -> void:
	_flying = true
	var start := global_position
	var tw := create_tween()
	tw.tween_method(func(t: float):
		var p := start.lerp(target, t)
		p.y += sin(t * PI) * 1.1
		global_position = p
		rotate_y(0.2), 0.0, 1.0, dur)
	tw.tween_callback(func():
		_flying = false
		vel = Vector3.ZERO
		resting = false)
