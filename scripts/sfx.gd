class_name Sfx
extends Node3D
## Звуки: пул 3D-проигрывателей и две зацикленные дорожки (музыка и гул лифта).

var _pool: Array[AudioStreamPlayer3D] = []
var _next := 0
var _cache := {}
var _last := {}
var music: AudioStreamPlayer
var lift: AudioStreamPlayer
var _music_name := ""
var enabled := true

func _ready() -> void:
	for i in 14:
		var p := AudioStreamPlayer3D.new()
		p.unit_size = 4.0
		p.max_distance = 40.0
		p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
		add_child(p)
		_pool.append(p)
	music = AudioStreamPlayer.new()
	music.volume_db = -13.0
	add_child(music)
	lift = AudioStreamPlayer.new()
	lift.volume_db = -14.0
	add_child(lift)
	lift.stream = _loop("lift_loop")

func _stream(nm: String) -> AudioStream:
	if not _cache.has(nm):
		var path := "res://audio/%s.wav" % nm
		_cache[nm] = load(path) if ResourceLoader.exists(path) else null
	return _cache[nm]

func _loop(nm: String) -> AudioStream:
	var s := _stream(nm)
	if s is AudioStreamWAV:
		var w := s as AudioStreamWAV
		w.loop_mode = AudioStreamWAV.LOOP_FORWARD
		w.loop_begin = 0
		w.loop_end = w.data.size() / 2
	return s

func play(nm: String, pos = null, vol := 0.0, pitch := 1.0) -> void:
	if not enabled:
		return
	var now := Time.get_ticks_msec()
	if _last.has(nm) and now - _last[nm] < 45:
		return
	_last[nm] = now
	var s := _stream(nm)
	if s == null:
		return
	var p := _pool[_next]
	_next = (_next + 1) % _pool.size()
	p.stream = s
	p.volume_db = vol
	p.pitch_scale = pitch * randf_range(0.96, 1.04)
	if pos is Vector3:
		p.global_position = pos
	else:
		p.global_position = Vector3(0, 1.4, 0)
	p.play()

func play_hit(heavy: bool, pos: Vector3, power: float) -> void:
	var nm := "hit_heavy%d" % (randi() % 2) if heavy else "hit_light%d" % (randi() % 3)
	play(nm, pos, linear_to_db(clampf(0.5 + power * 0.4, 0.3, 1.2)))

func set_music(nm: String) -> void:
	if nm == _music_name:
		return
	_music_name = nm
	if nm == "":
		music.stop()
		return
	music.stream = _loop(nm)
	music.play()

func set_lift(on: bool) -> void:
	if on and not lift.playing:
		lift.play()
	elif not on and lift.playing:
		lift.stop()
