class_name Fx
extends Node3D
## Лёгкие эффекты без частиц-GPU: искры, обломки, кольца, молнии, всплывающий текст.

class Gib:
	var node: MeshInstance3D
	var vel: Vector3
	var spin: Vector3
	var life: float
	var rest := false

var _gibs: Array = []
var _bolts: Array = []
var _rings: Array = []
var _texts: Array = []
var _sparks: Array[CPUParticles3D] = []
var _spark_i := 0
var _mat_ring: StandardMaterial3D
var _gib_models: Array[Mesh] = []
var rng := RandomNumberGenerator.new()
var floor_y := 0.0

func _ready() -> void:
	_mat_ring = U.unlit_mat(Color.WHITE, true)
	for nm in ["gib_gear", "gib_bolt", "gib_plate", "gib_spring"]:
		var n := U.inst("res://models/misc/%s.glb" % nm)
		for m in U.meshes(n):
			_gib_models.append((m as MeshInstance3D).mesh)
		n.free()
	var sm := QuadMesh.new()
	sm.size = Vector2(0.03, 0.03)
	var mat := U.unlit_mat(Color(1, 0.8, 0.4), true)
	mat.vertex_color_use_as_albedo = true
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.billboard_keep_scale = true
	sm.material = mat
	for i in 10:
		var p := CPUParticles3D.new()
		p.emitting = false
		p.one_shot = true
		p.explosiveness = 1.0
		p.amount = 14
		p.lifetime = 0.5
		p.mesh = sm
		p.direction = Vector3.UP
		p.spread = 180.0
		p.initial_velocity_min = 1.5
		p.initial_velocity_max = 4.5
		p.gravity = Vector3(0, -9.0, 0)
		p.scale_amount_min = 0.6
		p.scale_amount_max = 1.4
		p.color = Color(1, 0.8, 0.4)
		add_child(p)
		_sparks.append(p)

func spark(pos: Vector3, col := Color(1.0, 0.8, 0.35), n := 14, spd := 1.0) -> void:
	var p := _sparks[_spark_i]
	_spark_i = (_spark_i + 1) % _sparks.size()
	p.global_position = pos
	p.color = col
	p.amount = n
	p.initial_velocity_min = 1.5 * spd
	p.initial_velocity_max = 4.5 * spd
	p.restart()
	p.emitting = true

func gibs(pos: Vector3, n := 6, scale := 1.0, power := 4.0) -> void:
	if _gib_models.is_empty():
		return
	for i in n:
		if _gibs.size() > 60:
			break
		var g := Gib.new()
		var mi := MeshInstance3D.new()
		mi.mesh = _gib_models[rng.randi() % _gib_models.size()]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.scale = Vector3.ONE * scale * rng.randf_range(0.7, 1.3)
		add_child(mi)
		mi.global_position = pos
		mi.rotation = Vector3(rng.randf() * 6, rng.randf() * 6, rng.randf() * 6)
		g.node = mi
		g.vel = Vector3(rng.randf_range(-1, 1), rng.randf_range(0.4, 1.4), rng.randf_range(-1, 1)) * power * rng.randf_range(0.5, 1.0)
		g.spin = Vector3(rng.randf_range(-8, 8), rng.randf_range(-8, 8), rng.randf_range(-8, 8))
		g.life = rng.randf_range(2.0, 3.2)
		_gibs.append(g)

func ring(pos: Vector3, col: Color, radius := 1.5, dur := 0.45, vertical := false) -> void:
	var mi := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 0.92
	tm.outer_radius = 1.0
	tm.rings = 24
	tm.ring_segments = 6
	mi.mesh = tm
	var m := _mat_ring.duplicate() as StandardMaterial3D
	m.albedo_color = col
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	mi.global_position = pos
	if vertical:
		mi.rotation.x = PI / 2
	mi.scale = Vector3.ONE * 0.05
	_rings.append({"n": mi, "t": 0.0, "d": dur, "r": radius, "m": m, "c": col})

func bolt(a: Vector3, b: Vector3, col := Color(0.6, 0.85, 1.0), dur := 0.18, width := 0.03) -> void:
	var mi := MeshInstance3D.new()
	var im := ImmediateMesh.new()
	var d := b - a
	var segs := maxi(3, int(d.length() / 0.25))
	var side := d.cross(Vector3.UP)
	if side.length() < 0.01:
		side = Vector3.RIGHT
	side = side.normalized()
	var up := d.cross(side).normalized()
	im.surface_begin(Mesh.PRIMITIVE_LINE_STRIP)
	for i in segs + 1:
		var t := float(i) / segs
		var off := Vector3.ZERO
		if i != 0 and i != segs:
			off = (side * rng.randf_range(-1, 1) + up * rng.randf_range(-1, 1)) * 0.09
		im.surface_add_vertex(a.lerp(b, t) + off)
	im.surface_end()
	mi.mesh = im
	var m := U.unlit_mat(col, true)
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	_bolts.append({"n": mi, "t": 0.0, "d": dur, "m": m, "c": col})

func text(pos: Vector3, s: String, col := Color.WHITE, size := 1.0) -> void:
	var l := Label3D.new()
	l.text = s
	l.modulate = col
	l.font_size = 48
	l.pixel_size = 0.0035 * size
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.no_depth_test = true
	l.outline_size = 10
	l.outline_modulate = Color(0, 0, 0, 0.9)
	l.fixed_size = false
	add_child(l)
	l.global_position = pos
	_texts.append({"n": l, "t": 0.0})

func _process(dt: float) -> void:
	for i in range(_gibs.size() - 1, -1, -1):
		var g: Gib = _gibs[i]
		g.life -= dt
		if g.life <= 0.0:
			g.node.queue_free()
			_gibs.remove_at(i)
			continue
		if not g.rest:
			g.vel.y -= 9.0 * dt
			var p := g.node.global_position + g.vel * dt
			if p.y < floor_y + 0.03:
				p.y = floor_y + 0.03
				g.vel.y = -g.vel.y * 0.35
				g.vel.x *= 0.6
				g.vel.z *= 0.6
				g.spin *= 0.6
				if g.vel.length() < 0.6:
					g.rest = true
			g.node.global_position = p
			g.node.rotation += g.spin * dt
		if g.life < 0.5:
			g.node.scale = g.node.scale * (1.0 - dt * 3.0)
	for i in range(_bolts.size() - 1, -1, -1):
		var b = _bolts[i]
		b["t"] += dt
		var k: float = b["t"] / b["d"]
		if k >= 1.0:
			(b["n"] as Node).queue_free()
			_bolts.remove_at(i)
		else:
			var c: Color = b["c"]
			c.a = 1.0 - k
			(b["m"] as StandardMaterial3D).albedo_color = c
	for i in range(_rings.size() - 1, -1, -1):
		var r = _rings[i]
		r["t"] += dt
		var k: float = r["t"] / r["d"]
		if k >= 1.0:
			(r["n"] as Node).queue_free()
			_rings.remove_at(i)
		else:
			(r["n"] as Node3D).scale = Vector3.ONE * (0.05 + k * float(r["r"]))
			var c: Color = r["c"]
			c.a = (1.0 - k) * 0.9
			(r["m"] as StandardMaterial3D).albedo_color = c
	for i in range(_texts.size() - 1, -1, -1):
		var x = _texts[i]
		x["t"] += dt
		var l := x["n"] as Label3D
		l.position.y += dt * 0.5
		var a := 1.0 - maxf(0.0, x["t"] - 0.6) / 0.5
		l.modulate.a = clampf(a, 0.0, 1.0)
		if x["t"] > 1.1:
			l.queue_free()
			_texts.remove_at(i)
