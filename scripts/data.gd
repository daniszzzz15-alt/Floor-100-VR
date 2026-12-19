extends Node
## Все числа игры: детали, редкости, враги, этажи. Автозагрузка «Data».

const MAX_FLOOR := 100

const RARITY := [
	{"n": "Хлам", "c": Color(0.72, 0.72, 0.72), "m": 1.0},
	{"n": "Годное", "c": Color(0.35, 0.9, 0.4), "m": 1.22},
	{"n": "Редкое", "c": Color(0.35, 0.62, 1.0), "m": 1.5},
	{"n": "Эпическое", "c": Color(0.75, 0.4, 1.0), "m": 1.85},
	{"n": "Легендарное", "c": Color(1.0, 0.62, 0.15), "m": 2.4},
]

## k: h — рукоять, s — древко, d — голова.
## dmg — множитель (для головы — базовый урон), dur — прочность, wt — вес, r — радиус удара головы.
const PARTS := {
	"h_bikegrip": {"k": "h", "n": "Велоручка", "dmg": 1.0, "dur": 60, "wt": 0.15, "tag": "fast",
		"desc": "Лёгкая: замах кажется быстрее на 15%"},
	"h_pot": {"k": "h", "n": "Кастрюля-гарда", "dmg": 0.9, "dur": 110, "wt": 0.45, "tag": "guard",
		"desc": "Закрывает кулак: блок держит почти весь удар"},
	"h_drill": {"k": "h", "n": "Дрель", "dmg": 1.25, "dur": 40, "wt": 0.40, "tag": "power",
		"desc": "Мощная, но хрупкая"},
	"h_wrench": {"k": "h", "n": "Гаечный ключ", "dmg": 1.0, "dur": 90, "wt": 0.40, "tag": "grab",
		"desc": "Ударная зона шире на 4 см"},
	"s_mop": {"k": "s", "n": "Швабра", "dmg": 0.85, "dur": 50, "wt": 0.30, "tag": "sweep",
		"desc": "Широкий взмах: ударная зона шире на 6 см"},
	"s_spring": {"k": "s", "n": "Пружина", "dmg": 1.0, "dur": 70, "wt": 0.25, "tag": "bounce",
		"desc": "Отбрасывает врагов вдвое дальше"},
	"s_chain": {"k": "s", "n": "Цепь", "dmg": 1.15, "dur": 55, "wt": 0.45, "tag": "whip",
		"desc": "Хлыст: скорость конца выше на 35%"},
	"s_rod": {"k": "s", "n": "Арматура", "dmg": 1.05, "dur": 100, "wt": 0.55, "tag": "pierce",
		"desc": "Пробивает щиты: щит держит вдвое меньше"},
	"s_pipe": {"k": "s", "n": "Труба", "dmg": 1.3, "dur": 130, "wt": 0.85, "tag": "heavy",
		"desc": "Тяжёлая: оглушает цель на 0,4 с"},
	"s_cue": {"k": "s", "n": "Бильярдный кий", "dmg": 0.9, "dur": 40, "wt": 0.12, "tag": "precise",
		"desc": "Точность: удар в уязвимое место сильнее в 1,6 раза"},
	"d_pan": {"k": "d", "n": "Сковорода", "dmg": 14, "dur": 90, "wt": 0.6, "r": 0.13, "sp": "parry", "cd": 4.0,
		"desc": "Курок: парирование. Отбивает болты, оглушает врагов рядом"},
	"d_magnet": {"k": "d", "n": "Магнит", "dmg": 9, "dur": 80, "wt": 0.5, "r": 0.09, "sp": "pull", "cd": 6.0,
		"desc": "Курок: притягивает мелких врагов и всю добычу к тебе"},
	"d_clock": {"k": "d", "n": "Часы", "dmg": 10, "dur": 70, "wt": 0.3, "r": 0.09, "sp": "slow", "cd": 12.0,
		"desc": "Курок: замедляет всех врагов рядом на 4 секунды"},
	"d_hammer": {"k": "d", "n": "Молоток", "dmg": 26, "dur": 100, "wt": 1.0, "r": 0.10, "sp": "smash", "cd": 8.0,
		"desc": "Курок: следующий удар в 2,2 раза сильнее и оглушает"},
	"d_fork": {"k": "d", "n": "Вилка", "dmg": 17, "dur": 75, "wt": 0.3, "r": 0.08, "sp": "taser", "cd": 5.0,
		"desc": "Курок: электрическая дуга в ближайшего врага"},
	"d_plug": {"k": "d", "n": "Вилка от розетки", "dmg": 12, "dur": 70, "wt": 0.25, "r": 0.07, "sp": "chain", "cd": 9.0,
		"desc": "Курок: цепная молния по четырём врагам"},
	"d_saw": {"k": "d", "n": "Дисковая пила", "dmg": 15, "dur": 60, "wt": 0.55, "r": 0.17, "sp": "bleed", "cd": 7.0,
		"desc": "Рвёт броню: удары вызывают кровотечение. Курок: раскрутка, 3 секунды непрерывного урона"},
	"d_extinguisher": {"k": "d", "n": "Огнетушитель", "dmg": 6, "dur": 90, "wt": 0.7, "r": 0.10, "sp": "foam", "cd": 7.0,
		"desc": "Курок: облако пены, враги спереди замедлены на 4 секунды"},
}

const PART_ORDER := {
	"h": ["h_bikegrip", "h_pot", "h_drill", "h_wrench"],
	"s": ["s_mop", "s_spring", "s_chain", "s_rod", "s_pipe", "s_cue"],
	"d": ["d_pan", "d_magnet", "d_clock", "d_hammer", "d_fork", "d_plug", "d_saw", "d_extinguisher"],
}

const LOOT := {
	"repair_kit": {"n": "Аптечка", "model": "res://models/misc/repair_kit.glb", "desc": "К голове: +45 здоровья"},
	"battery": {"n": "Батарея", "model": "res://models/misc/battery.glb", "desc": "К голове: урон ×1,5 на 25 с"},
	"loot_core": {"n": "Ядро", "model": "res://models/misc/loot_core.glb", "desc": "К голове: +10 макс. здоровья и +25 здоровья"},
}

## Враги. hp — на нулевом этаже. spheres: [центр, радиус, множитель урона, под щитом].
const ENEMIES := {
	"gearling": {"n": "Шестерёнка", "model": "res://models/enemies/gearling.glb", "hp": 30, "cost": 1.0, "speed": 2.6,
		"spheres": [[Vector3(0, 0.42, 0), 0.30, 1.0, false], [Vector3(0, 0.82, 0), 0.20, 1.5, false]], "first": 1},
	"buzzer": {"n": "Жужжалка", "model": "res://models/enemies/buzzer.glb", "hp": 26, "cost": 1.5, "speed": 3.2,
		"spheres": [[Vector3(0, -0.05, 0), 0.42, 1.0, false]], "first": 3},
	"welder": {"n": "Сварщик", "model": "res://models/enemies/welder.glb", "hp": 70, "cost": 2.2, "speed": 1.4,
		"spheres": [[Vector3(0, 0.55, 0), 0.62, 1.0, false], [Vector3(0, 1.2, 0), 0.32, 1.4, false]], "first": 5},
	"brute": {"n": "Громила", "model": "res://models/enemies/brute.glb", "hp": 240, "cost": 3.8, "speed": 1.15,
		"spheres": [[Vector3(0, 1.5, 0), 0.62, 1.0, true], [Vector3(0, 0.55, 0), 0.40, 1.0, true],
			[Vector3(0, 2.1, -0.04), 0.28, 1.6, false]], "first": 8},
	"echo": {"n": "Двойник", "model": "res://models/enemies/echo.glb", "hp": 130, "cost": 0.0, "speed": 2.0,
		"spheres": [[Vector3(0, 1.2, 0), 0.34, 1.0, false], [Vector3(0, 1.82, 0), 0.22, 1.5, false],
			[Vector3(0, 0.55, 0), 0.26, 0.8, false]], "first": 99},
}

const BOSSES := {
	"warden": {"n": "Надзиратель", "model": "res://models/enemies/boss_warden.glb"},
	"sawcrab": {"n": "Пилокраб", "model": "res://models/enemies/boss_sawcrab.glb"},
	"foreman": {"n": "Прораб", "model": "res://models/enemies/boss_foreman.glb"},
}

## Типы этажей, которые выбираются кнопками на пульте.
const FLOOR_KINDS := [
	{"id": "calm", "n": "ТИХИЙ", "d": "Мало врагов, 1 деталь", "c": Color(0.3, 1.0, 0.5), "mul": 0.6, "parts": 1, "rar": 0},
	{"id": "danger", "n": "ОПАСНЫЙ", "d": "Много врагов, 2 детали лучше", "c": Color(1.0, 0.55, 0.15), "mul": 1.5, "parts": 2, "rar": 1},
	{"id": "repair", "n": "РЕМОНТ", "d": "Аптечка и батарея, мало врагов", "c": Color(1.0, 0.3, 0.2), "mul": 0.5, "parts": 0, "rar": 0},
]

## Оформление этажей: меняется каждые 10 этажей.
const THEMES := [
	{"n": "Склад", "fog": Color(0.16, 0.15, 0.14), "light": Color(1.0, 0.86, 0.66), "amb": Color(0.34, 0.31, 0.28),
		"tint": Color(1, 1, 1), "props": ["crate_s", "crate_m", "crate_l", "barrel_red", "barrel_yellow", "shelf", "pillar", "jersey"]},
	{"n": "Конвейеры", "fog": Color(0.12, 0.15, 0.17), "light": Color(0.7, 0.9, 1.0), "amb": Color(0.25, 0.31, 0.36),
		"tint": Color(0.85, 0.95, 1.05), "props": ["conveyor", "fan", "crate_m", "barrel_blue", "pillar", "pipes", "tank", "beam"]},
	{"n": "Котельная", "fog": Color(0.2, 0.09, 0.06), "light": Color(1.0, 0.55, 0.32), "amb": Color(0.42, 0.24, 0.18),
		"tint": Color(1.1, 0.88, 0.8), "props": ["tank", "pipes", "barrel_red", "gear_deco", "pillar", "fan", "beam", "crate_l"]},
	{"n": "Серверная", "fog": Color(0.07, 0.1, 0.2), "light": Color(0.5, 0.65, 1.0), "amb": Color(0.2, 0.27, 0.45),
		"tint": Color(0.8, 0.88, 1.1), "props": ["rack", "pillar", "cable_reel", "pipes", "shelf", "jersey", "beam", "rack"]},
	{"n": "Свалка", "fog": Color(0.08, 0.14, 0.09), "light": Color(0.75, 1.0, 0.7), "amb": Color(0.24, 0.35, 0.26),
		"tint": Color(0.9, 1.05, 0.9), "props": ["wreck", "cable_reel", "barrel_yellow", "crate_s", "gear_deco", "jersey", "pipes", "wreck"]},
]

const ROOF_TEXTS := ["Ремонт лифта: сегодня", "Не прислоняться", "Грузоподъёмность: 3 робота", "Осторожно, двери"]

func rarity_color(r: int) -> Color:
	return RARITY[clampi(r, 0, 4)]["c"]

func rarity_mult(r: int) -> float:
	return RARITY[clampi(r, 0, 4)]["m"]

func theme_for(floor_n: int) -> Dictionary:
	return THEMES[((floor_n - 1) / 10) % THEMES.size()]

func boss_for(floor_n: int) -> String:
	if floor_n % 10 != 0:
		return ""
	var order := ["warden", "sawcrab", "foreman"]
	return order[((floor_n / 10) - 1) % 3]

func make_part(id: String, rar: int) -> Dictionary:
	var p: Dictionary = PARTS[id]
	var mx: float = p["dur"] * rarity_mult(rar)
	return {"id": id, "rar": rar, "dur": mx, "max": mx}

func random_rarity(rng: RandomNumberGenerator, floor_n: int, bonus := 0) -> int:
	var w := [60.0, 28.0, 9.0, 2.5, 0.5]
	for i in 5:
		w[i] *= 1.0 + floor_n * 0.022 * i
	if bonus > 0:
		w[0] *= 0.25
		w[1] *= 0.8
		w[2] *= 1.6
		w[3] *= 2.0 * bonus
		w[4] *= 2.0 * bonus
	var total := 0.0
	for x in w:
		total += x
	var t := rng.randf() * total
	for i in 5:
		t -= w[i]
		if t <= 0.0:
			return i
	return 0

func random_part(rng: RandomNumberGenerator, floor_n: int, bonus := 0) -> Dictionary:
	var kinds := ["h", "s", "d", "d", "s"]
	var k: String = kinds[rng.randi() % kinds.size()]
	var ids: Array = PART_ORDER[k]
	return make_part(ids[rng.randi() % ids.size()], random_rarity(rng, floor_n, bonus))

func part_title(p: Dictionary) -> String:
	return "%s [%s]" % [PARTS[p["id"]]["n"], RARITY[p["rar"]]["n"]]
