class_name Rig
extends Node3D
## Игрок: в шлеме — XR, на ПК — обычная камера с «виртуальными» руками (для проверки и ботов).
## ВАЖНО: левый стик нигде не читается. Управление — только правый стик (поворот по 45°).

var vr := false
var xr: XRInterface
var origin: XROrigin3D
var cam: Camera3D
var ctrl: Array = [null, null]        # 0 — левая рука, 1 — правая
var sim_xf: Array = [Transform3D(), Transform3D()]
var sim_grip: Array = [0.0, 0.0]
var sim_trig: Array = [0.0, 0.0]
var sim_btn := {}
var sim_turn := 0.0
var _turn_latch := false
var _btn_prev := {}
const SNAP_DEG := 45.0
const HAND_TILT := [0.0, -15.0, -30.0, 15.0, 30.0]   # калибровка наклона оружия (кнопка B/Y)
var tilt_i := 0

func setup(want_xr: bool) -> void:
	xr = XRServer.find_interface("OpenXR")
	if xr != null and not xr.is_initialized() and want_xr:
		xr.initialize()
	vr = xr != null and xr.is_initialized()
	origin = XROrigin3D.new()
	add_child(origin)
	if vr:
		cam = XRCamera3D.new()
		origin.add_child(cam)
		for i in 2:
			var c := XRController3D.new()
			c.tracker = "left_hand" if i == 0 else "right_hand"
			origin.add_child(c)
			ctrl[i] = c
		get_viewport().use_xr = true
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.physics_ticks_per_second = 72
		Engine.max_fps = 0
		xr.set("display_refresh_rate", 72.0)
		xr.set("render_target_size_multiplier", 1.0)
	else:
		cam = Camera3D.new()
		cam.fov = 80.0
		cam.current = true
		origin.add_child(cam)
		cam.position = Vector3(0, 1.6, 0)
		sim_xf[0] = Transform3D(Basis(), Vector3(-0.25, 1.2, -0.35))
		sim_xf[1] = Transform3D(Basis(), Vector3(0.25, 1.2, -0.35))

func head_pos() -> Vector3:
	return cam.global_position

func head_basis() -> Basis:
	return cam.global_basis

func hand_xform(i: int) -> Transform3D:
	if vr:
		return (ctrl[i] as XRController3D).global_transform
	return sim_xf[i]

func grip(i: int) -> float:
	if vr:
		return (ctrl[i] as XRController3D).get_float("grip")
	return sim_grip[i]

func trigger(i: int) -> float:
	if vr:
		return (ctrl[i] as XRController3D).get_float("trigger")
	return sim_trig[i]

## Кнопки: "a" (правая A), "b" (правая B), "x", "y" (левые), "menu" (левое меню).
func button(nm: String) -> bool:
	if vr:
		match nm:
			"a": return (ctrl[1] as XRController3D).is_button_pressed("ax_button")
			"b": return (ctrl[1] as XRController3D).is_button_pressed("by_button")
			"x": return (ctrl[0] as XRController3D).is_button_pressed("ax_button")
			"y": return (ctrl[0] as XRController3D).is_button_pressed("by_button")
			"menu": return (ctrl[0] as XRController3D).is_button_pressed("menu_button")
		return false
	return sim_btn.get(nm, false)

func button_pressed(nm: String) -> bool:
	var now := button(nm)
	var was: bool = _btn_prev.get(nm, false)
	_btn_prev[nm] = now
	return now and not was

## Горизонтальная ось ПРАВОГО стика. Левый не используется.
func turn_axis() -> float:
	if vr:
		return (ctrl[1] as XRController3D).get_vector2("primary").x
	return sim_turn

func haptic(i: int, amp: float, dur: float) -> void:
	if vr:
		(ctrl[i] as XRController3D).trigger_haptic_pulse("haptic", 0.0, clampf(amp, 0.0, 1.0), dur, 0.0)

func update_turn() -> void:
	var a := turn_axis()
	if absf(a) > 0.7 and not _turn_latch:
		_turn_latch = true
		turn(-signf(a) * SNAP_DEG)
	elif absf(a) < 0.3:
		_turn_latch = false

func turn(deg: float) -> void:
	var pivot := cam.global_position
	var t := origin.global_transform
	t.origin -= pivot
	t = Transform3D(Basis(Vector3.UP, deg_to_rad(deg)), Vector3.ZERO) * t
	t.origin += pivot
	origin.global_transform = t

func tilt() -> float:
	return HAND_TILT[tilt_i]
