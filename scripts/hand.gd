class_name Hand
extends Node3D
## Рука игрока: перчатка, хват, скорость взмаха, курок.

var idx := 0
var rig: Rig
var game
var xf := Transform3D()
var vel := Vector3.ZERO
var held: Item = null
var grip_v := 0.0
var trig_v := 0.0
var glove: Node3D
var _gp := false
var _tp := false
var _prev := Vector3.ZERO
var _hist: Array[Vector3] = []
var _first := true
var tip_prev := Vector3.ZERO

func setup(r: Rig, i: int, g) -> void:
	rig = r
	idx = i
	game = g
	process_physics_priority = -20
	glove = U.inst("res://models/misc/glove.glb")
	add_child(glove)
	if idx == 0:
		glove.scale = Vector3(-1, 1, 1)
	glove.position = Vector3(0, -0.01, 0.02)

func palm() -> Vector3:
	return xf.origin

func _physics_process(dt: float) -> void:
	xf = rig.hand_xform(idx)
	global_transform = xf
	grip_v = rig.grip(idx)
	trig_v = rig.trigger(idx)
	var p := xf.origin
	if _first:
		_prev = p
		_first = false
	_hist.append((p - _prev) / maxf(dt, 0.0001))
	if _hist.size() > 4:
		_hist.pop_front()
	_prev = p
	var s := Vector3.ZERO
	for v in _hist:
		s += v
	vel = s / _hist.size()
	if grip_v > 0.65 and not _gp:
		_gp = true
		game.hand_grab(self)
	elif grip_v < 0.35 and _gp:
		_gp = false
		game.hand_release(self)
	if trig_v > 0.6 and not _tp:
		_tp = true
		game.hand_trigger(self)
	elif trig_v < 0.3 and _tp:
		_tp = false
		game.hand_trigger_end(self)
	if held != null:
		var hb := held.hold_basis(rig.tilt())
		held.global_transform = Transform3D(xf.basis * hb, xf.origin)
		held.vel = Vector3.ZERO
	glove.visible = true

func trigger_held() -> bool:
	return trig_v > 0.5
