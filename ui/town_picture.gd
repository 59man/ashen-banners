class_name TownPicture
extends Control
## The painted town over the whole town screen (owner note 12). tools/blender/town.py draws each faction's town once and
## cuts it into layers: the land, the houses of a town and a city, every building at every level, its plot and its
## scaffold, each by daylight and by the light of its own fires. This control lays them over one another, back to front,
## and moves what moves: the hour (day and night go by while one looks), the weather, flames, smoke, flags, people and
## animals, and a new building that rises behind its scaffold. Each building is a Button with the outline of its picture
## (`spots`); CityScreen decides what a click does. Places are in pixels of the 2560 x 1440 picture (places.json).

signal hovered(key: String) # "" when the mouse leaves

const ART := "res://assets/ui/town/%s/"
const FOLK := "res://assets/ui/town/folk/%s.webp"
const SAFE := 0.94 # the middle part of the picture's width that always shows
const DAY_SECONDS := 300.0 # a day and a night, while one looks
const START_HOURS: Array[float] = [8.0, 12.5, 17.8, 21.5] # by the turn
## Hour, the light's colour, how strong the lamps are.
const LIGHT := [
	[0.0, Color(0.36, 0.43, 0.62), 1.0], # a moonlit night: every building can still be told apart (owner note 117; 0.13 before)
	[4.5, Color(0.37, 0.44, 0.62), 1.0],
	[6.3, Color(0.72, 0.55, 0.52), 0.7],
	[8.0, Color(1.0, 0.94, 0.86), 0.12],
	[12.0, Color(1.06, 1.05, 1.0), 0.0],
	[16.5, Color(1.05, 0.96, 0.82), 0.05],
	[18.6, Color(0.95, 0.62, 0.42), 0.55],
	[20.0, Color(0.52, 0.45, 0.56), 0.95],
	[21.5, Color(0.38, 0.44, 0.63), 1.0],
	[24.0, Color(0.36, 0.43, 0.62), 1.0],
]
const WEATHER := { # how the weather dims the day, how thick the clouds are, what falls
	clear = { dim = Color(1, 1, 1), cloud = 0.35, fall = 0, mist = 0.0 },
	rain = { dim = Color(0.62, 0.68, 0.74), cloud = 0.95, fall = 700, mist = 0.12 },
	storm = { dim = Color(0.46, 0.52, 0.60), cloud = 1.0, fall = 1300, mist = 0.2 },
	fog = { dim = Color(0.74, 0.77, 0.78), cloud = 0.9, fall = 0, mist = 0.55 },
}
const BEHIND := ["wall", "towers"]
const COLD := Color(0.28, 1.5, 2.6) # the Dead's corpse-light: what turns a flame green
const CELL := 128.0 # one drawing of a walker's sheet, 2.4 m high and wide
const GOWNED := ["townswoman", "shroud", "penitent", "pilgrim"] # they take short steps (tools/make_folk.gd)
const WALKERS := { village = 9, town = 15, city = 22 } # how many are out by day
const INDOORS := Vector2(4.0, 22.0) # seconds somebody stays in a house or out of the picture
const WATCH := { humans = "spearman", crown = "sun_guard", throne = "scaleguard", dead = "ossuary_guard", cult = "ashguard", beasts = "bramblehide" } # who stands guard where no foot troop lies in garrison
const TALL := 1.2 # people are drawn this much larger than the houses' measure, to be made out
const STRIDE := 1.9 # metres somebody covers in one round of his strip; short steps are the gowned ones' and the small animals'
const SHORT_STRIDE := 0.8
const RISE := 2.4 # seconds one of the dead takes out of his grave
const SMALL := ["dog", "sheep", "rat"]

## Has the troop a picture of its own for the streets (tools/make_folk.gd)? Men, riders and beasts; no engines, giants and heroes.
static func walks(key: String) -> bool:
	var u: Dictionary = GameData.UNITS[key]
	return u.cls in ["inf", "rng", "cav", "mage"] and u.radius <= 1.0 and GameData.rig_of(key) in ["man", "rider", "beast"] and u.has("faction")


## A building's or a plot's place: a Button that is as large as its picture and takes the mouse only on its outline.
class Spot:
	extends Button
	var key := ""
	var outline := PackedVector2Array()


	func _init(k: String) -> void:
		key = k
		for state in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]:
			add_theme_stylebox_override(state, StyleBoxEmpty.new())


	func _has_point(p: Vector2) -> bool:
		return Geometry2D.is_point_in_polygon(p, outline)


var spots := { } # building key to its Spot
var hour := 12.0
var weather := "clear"
var snow := false
var colour := Color.WHITE
var troops := { } # troop key to men: who lies here (Regiments.counts), set before lay_out
var _kind := ""
var _places := { }
var _view: Control # everything placed in pixels of the picture
var _sky: ShaderMaterial
var _days: Array[CanvasItem] = [] # lit by the hour
var _lamps: Array[CanvasItem] = [] # shine by the hour
var _lit := { } # building key to its layer, to brighten under the mouse
var _walkers: Array[Dictionary] = []
var _acts: Array[Dictionary] = [] # those who do something in one place (guards too)
var _roads := AStar2D.new() # the town's roads, `net` of places.json
var _doors: Array[Dictionary] = [] # {at, node}: the ways from the doors of what stands to the roads
var _here := { } # layer name to its place in the order of the picture
var _posts: Array[Dictionary] = [] # the guards at the gate and the keep
var _gaps: Array[Control] = [] # people behind the n-th building are drawn in the n-th of these
var _behind: Control # people behind the fires of the land
var _clock := 0.0
var _fall: CPUParticles2D
var _mist: ColorRect
var _hot := ""
var _noise: NoiseTexture2D
var _rng := RandomNumberGenerator.new()


## The folder of a faction's town ("" and a kind without pictures of its own: the Lantern Holds').
static func art_of(kind: String) -> String:
	return ART % (kind if ResourceLoader.exists(ART % kind + "places.json") else "humans")


static func places_of(kind: String) -> Dictionary:
	return (load(art_of(kind) + "places.json") as JSON).data


## A building's painted picture at a level, for lists and panels.
static func picture(kind: String, key: String, level: int) -> Texture2D:
	var path := art_of(kind) + "%s_%d.webp" % [key, level]
	return load(path) if ResourceLoader.exists(path) else null


func _init() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	clip_contents = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE


## Lays the town out. `size_class`: village, town or city (more houses); `buildings`: key to level; `work`: {key, turns_left}
## of the building going up ({} for none); `open_plots`: whether what is not built shows its plot.
func lay_out(kind: String, size_class: String, buildings: Dictionary, work: Dictionary, turns: int, open_plots: bool) -> void:
	_kind = kind
	_places = places_of(kind)
	for ch in get_children():
		remove_child(ch)
		ch.queue_free()
	for list: Array in [_days, _lamps, _walkers, _acts, _doors, _posts, _gaps]:
		list.clear()
	_here.clear()
	spots.clear()
	_lit.clear()
	_rng.seed = hash(kind + size_class)
	_noise = NoiseTexture2D.new()
	_noise.seamless = true
	_noise.noise = FastNoiseLite.new()
	_noise.noise.frequency = 0.012
	_view = Control.new()
	_view.size = Vector2(_places.size[0], _places.size[1])
	_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_view)
	var sky := ColorRect.new()
	sky.size = Vector2(_view.size.x, _view.size.y * 0.55)
	sky.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_sky = ShaderMaterial.new()
	_sky.shader = load("res://assets/ui/town/sky.gdshader")
	_sky.set_shader_parameter(&"noise", _noise)
	sky.material = _sky
	_view.add_child(sky)
	_layer("base")
	_roads.clear()
	for i in _places.net.at.size():
		_roads.add_point(i, Vector2(_places.net.at[i][0], _places.net.at[i][1]))
	for l: Array in _places.net.links:
		_roads.connect_points(int(l[0]), int(l[1]))
	var housed := false
	for key: String in _places.order:
		if not housed and not BEHIND.has(key): # the houses stand before the wall and behind everything else
			housed = true
			for n in { "village": 0, "town": 1, "city": 2 }[size_class]:
				if _places.layers.has("houses_%d" % (n + 1)):
					_stand("houses_%d" % (n + 1))
		var level: int = buildings.get(key, 0)
		var name := "%s_%d" % [key, level]
		var rising: bool = work.get("key", "") == key
		if _places.layers.has(name) and (level > 0 or rising or open_plots):
			_lit[key] = _stand(name)
			_spot(key, name)
		if rising:
			_rise(key, level + 1, 1.0 - float(work.get("turns_left", 1)) / float(maxi(turns, 1) + 1))
	_gap()
	for post in _posts: # only now it is known what stands before them
		_act(post)
	for i in WALKERS[size_class]:
		_walker(i)
	for scene: Dictionary in _places.scenes:
		_scene(scene)
	_weather_nodes()
	_fit()
	_light()


func _ready() -> void:
	resized.connect(_fit)


func _fit() -> void:
	if _view == null:
		return
	var k := minf(maxf(size.x / _view.size.x, size.y / _view.size.y), size.x / (_view.size.x * SAFE))
	_view.scale = Vector2(k, k)
	_view.position = (size - _view.size * k) * 0.5


static func _rect(a: Array) -> Rect2:
	return Rect2(a[0], a[1], a[2], a[3])


func _image(tex: Texture2D, at: Rect2, parent: Control) -> TextureRect:
	var t := TextureRect.new()
	t.texture = tex
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.position = at.position
	t.size = at.size
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(t)
	return t


## One layer by day with its lamplight over it, and what moves on it.
func _layer(name: String, parent: Control = null, off := Vector2.ZERO) -> TextureRect:
	var on := _view if parent == null else parent
	var info: Dictionary = _places.layers[name]
	var at := _rect(info.rect)
	at.position -= off
	var art := art_of(_kind) + name
	var day := _image(load(art + ".webp"), at, on)
	day.material = _material("day")
	_days.append(day)
	var lamp := _image(load(art + "_lamp.webp"), at, on)
	lamp.material = _material("lamp")
	_lamps.append(lamp)
	if name == "base":
		_behind = _sheet(on)
	for p: Array in info.get("smoke", []):
		_smoke(Vector2(p[0], p[1]) - off, p[2], on)
	for p: Array in info.get("flag", []):
		_flag(Vector2(p[0], p[1]) - off, p[2], on)
	for p: Array in info.get("fire", []):
		_fire(Vector2(p[0], p[1]) - off, p[2], on)
	for p: Array in info.get("torch", []): # lit at dusk, out by day
		_lamps.append(_fire(Vector2(p[0], p[1]) - off, p[2], on))
	return day


static var _materials := { }


static func _material(name: String) -> ShaderMaterial:
	if not _materials.has(name):
		_materials[name] = ShaderMaterial.new()
		_materials[name].shader = load("res://assets/ui/town/%s.gdshader" % name)
	return _materials[name]


## The next level rises out of the ground behind its scaffold: `done` (0 to 1) of its height shows.
func _rise(key: String, level: int, done: float) -> void:
	var name := "%s_%d" % [key, level]
	if not _places.layers.has(name):
		return
	var full := _rect(_places.layers[name].rect)
	var cut := full.size.y * (1.0 - clampf(done, 0.12, 0.9))
	var window := Control.new()
	window.clip_contents = true
	window.mouse_filter = Control.MOUSE_FILTER_IGNORE
	window.position = full.position + Vector2(0, cut)
	window.size = full.size - Vector2(0, cut)
	_view.add_child(window)
	var t := _image(load(art_of(_kind) + name + ".webp"), Rect2(Vector2(0, -cut), full.size), window)
	t.material = _material("day")
	_days.append(t)
	if _places.layers.has(key + "_work"):
		_layer(key + "_work")
	if not spots.has(key):
		_spot(key, name)


func _spot(key: String, name: String) -> void:
	var s := Spot.new(key)
	var pts := PackedVector2Array()
	for p: Array in _places.hit[name]:
		pts.append(Vector2(p[0], p[1]))
	var box := Rect2(pts[0], Vector2.ZERO)
	for p in pts:
		box = box.expand(p)
	for i in pts.size():
		pts[i] -= box.position
	s.outline = pts
	s.position = box.position
	s.size = box.size
	s.mouse_entered.connect(_point_at.bind(key))
	s.mouse_exited.connect(_point_at.bind(""))
	_view.add_child(s)
	spots[key] = s


func _point_at(key: String) -> void:
	_hot = key
	hovered.emit(key)


## The place of a building in the coordinates of this control ("" size when it has none).
func rect_of(key: String) -> Rect2:
	if not spots.has(key):
		return Rect2()
	var s: Spot = spots[key]
	return Rect2(_view.position + s.position * _view.scale, s.size * _view.scale)


# ---- what moves ----

func _fire(foot: Vector2, w: float, on: Control) -> CanvasItem:
	var flame := ColorRect.new()
	var m := ShaderMaterial.new()
	m.shader = load("res://assets/ui/menu/flame.gdshader")
	m.set_shader_parameter(&"noise", _noise)
	m.set_shader_parameter(&"seed", _rng.randf())
	flame.material = m
	flame.size = Vector2(w * 2.0, w * 2.6)
	flame.position = foot - Vector2(flame.size.x * 0.5, flame.size.y * 0.92)
	flame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	flame.modulate = COLD if _kind == "dead" else Color.WHITE
	on.add_child(flame)
	var glow := Sprite2D.new()
	glow.texture = MainMenu._round(64, [Color(1.0, 0.5, 0.18), Color(0.3, 0.1, 0.02), Color.BLACK], [0.0, 0.4, 1.0])
	glow.position = foot - Vector2(0, w * 0.6)
	glow.scale = Vector2.ONE * w * 7.0 / 64.0
	glow.material = CanvasItemMaterial.new()
	glow.material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	glow.modulate = COLD if _kind == "dead" else Color.WHITE
	on.add_child(glow)
	_lamps.append(glow)
	var tw := glow.create_tween().set_loops().set_trans(Tween.TRANS_SINE)
	for f in [0.8, 1.05, 0.7, 1.0, 0.86]: # it flickers by its size, its strength belongs to the hour
		tw.tween_property(glow, "scale", Vector2.ONE * w * 7.0 / 64.0 * f, _rng.randf_range(0.09, 0.2))
	return flame


func _smoke(from: Vector2, metre: float, on: Control) -> void:
	var p := puffs(from, metre)
	on.add_child(p)
	_days.append(p)


## Smoke that rises from `from` (the main menu's chimneys and fires too); `metre`: the pixels of a metre there.
static func puffs(from: Vector2, metre: float) -> CPUParticles2D:
	var p := CPUParticles2D.new()
	p.amount = 16
	p.lifetime = 7.0
	p.preprocess = 7.0
	p.position = from
	p.direction = Vector2(0.45, -1)
	p.spread = 9.0
	p.gravity = Vector2(1.5, -1.5)
	p.initial_velocity_min = metre * 0.55
	p.initial_velocity_max = metre * 0.9
	p.texture = MainMenu._round(32, [Color(1, 1, 1, 0.75), Color(1, 1, 1, 0.3), Color(1, 1, 1, 0)], [0.0, 0.5, 1.0])
	p.scale_amount_min = metre / 32.0 * 0.9
	p.scale_amount_max = metre / 32.0 * 1.5
	p.scale_amount_curve = Curve.new()
	p.scale_amount_curve.max_value = 3.0
	p.scale_amount_curve.add_point(Vector2(0, 0.5))
	p.scale_amount_curve.add_point(Vector2(1, 2.8))
	p.color = Color(0.62, 0.61, 0.6, 0.5)
	p.color_ramp = Gradient.new()
	p.color_ramp.colors = PackedColorArray([Color(1, 1, 1, 0), Color.WHITE, Color(1, 1, 1, 0)])
	p.color_ramp.offsets = PackedFloat32Array([0.0, 0.18, 1.0])
	return p


func _flag(top: Vector2, w: float, on: Control) -> void:
	var f := ColorRect.new()
	var m := ShaderMaterial.new()
	m.shader = load("res://assets/ui/town/flag.gdshader")
	m.set_shader_parameter(&"seed", _rng.randf() * 9.0)
	f.material = m
	f.color = colour
	f.size = Vector2(w, w * 0.75)
	f.position = top - Vector2(0, w * 0.05)
	f.mouse_filter = Control.MOUSE_FILTER_IGNORE
	on.add_child(f)
	_days.append(f)


static func _sheet(on: Control) -> Control:
	var layer := Control.new()
	layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	on.add_child(layer)
	return layer


## People who stand behind all that is laid down after this.
func _gap() -> void:
	_gaps.append(_sheet(_view))


## A layer that people walk behind and before: its doors, its guards, its place in the order.
func _stand(name: String) -> TextureRect:
	_gap()
	_here[name] = _gaps.size() - 1
	var t := _layer(name)
	var info: Dictionary = _places.layers[name]
	for d: Dictionary in info.get("doors", []):
		_doors.append(d)
	var guard := _soldier(true)
	if guard == "":
		guard = WATCH.get(_kind, WATCH.humans)
	var pics := [guard + "_post", guard]
	var beats: Array = info.get("beats", [])
	if not beats.is_empty():
		var walk := _sheet(_view) # on the wall: before it, behind the towers and all else
		for beat: Array in beats:
			var n := maxi(1, beat.size() / 6)
			for i in n:
				_rounds(beat.slice(i * beat.size() / n, (i + 1) * beat.size() / n), pics, walk)
	for p: Array in info.get("guards", []):
		_posts.append({ pic = pics[0], at = p, pace = 0.12 })
	return t


## The sheet a point's people are drawn in: under the first building that stands before them.
func _sheet_at(p: Array) -> Control:
	var at := _gaps.size() - 1
	if p.size() > 3:
		for name: String in p[3]:
			at = mini(at, _here.get(name, at))
	return _gaps[at]


func _figure(pic: String, on: Control) -> Sprite2D:
	var s := Sprite2D.new()
	s.centered = false
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS # drawn at a third of their size
	_wear(s, pic)
	on.add_child(s)
	_days.append(s)
	return s


## The strip `pic` on a figure: square cells side by side, the feet at 94 % of one.
static func _wear(s: Sprite2D, pic: String) -> void:
	s.frame = 0
	s.texture = load(FOLK % pic)
	var cell := s.texture.get_height()
	s.hframes = s.texture.get_width() / cell
	s.offset = Vector2(-cell * 0.5, -cell * 0.94)


static func _stride(pic: String) -> float:
	return SHORT_STRIDE if pic in GOWNED or pic in SMALL else STRIDE


## One of the troops that lie in this town, by lot, the many more often than the few; on_foot: a man for the wall or a gate. "" for none.
func _soldier(on_foot := false) -> String:
	var keys := troops.keys().filter(
		func(k: String) -> bool:
			return walks(k) and (not on_foot or GameData.rig_of(k) == "man")
	)
	var all := 0
	for k: String in keys:
		all += int(troops[k])
	var lot := _rng.randi_range(1, maxi(1, all))
	for k: String in keys:
		lot -= int(troops[k])
		if lot <= 0:
			return k
	return ""


## Who goes out next: a soldier the more often the more men lie here, else one of the town's own people.
func _dress(w: Dictionary) -> void:
	var men := 0
	for k: String in troops:
		men += int(troops[k])
	var pic := _soldier() if _rng.randf() < clampf(men / 600.0, 0.15, 0.45) else ""
	var sort := { pic = pic, pace = 1.1 }
	if pic == "":
		var sorts: Array = _places.folk
		sort = sorts[_rng.randi() % sorts.size()]
	w.pic = sort.pic
	w.risen = false
	w.pace = float(sort.pace) * _rng.randf_range(0.85, 1.15)
	w.night = w.late and sort.get("night", true)
	w.indoors = pic == "" or GameData.rig_of(pic) == "man" # a rider goes from gate to gate, not into a house
	_wear(w.node, w.pic)


## Somebody of the town's people: he comes out of a door or in by a road, goes to another place chosen by lot, and is gone for a while.
func _walker(i: int) -> void:
	if _places.get("folk", []).is_empty():
		return
	var w := { node = _figure(_places.folk[0].pic, _gaps[-1]), side = _rng.randf_range(-0.8, 0.8), step = _rng.randf(), late = i % 3 == 0, wait = 0.0, way = [], up = 1.0, risen = false }
	_errand(w)
	if not w.way.is_empty(): # at the first look they are under way already
		w.far = _rng.randf_range(0.0, w.way.size() - 1.01)
	_walkers.append(w)


## A new way for a walker, from where he went in to another door or the end of a road.
func _errand(w: Dictionary) -> void:
	_dress(w)
	var from: Variant = w.get("to")
	if from == null or not w.indoors and not from.at.is_empty():
		from = _goal(w.indoors)
	var to: Dictionary = _goal(w.indoors)
	if to.node == from.node:
		w.wait = 1.0
		return
	w.to = to
	w.way = from.at.duplicate()
	for id in _roads.get_id_path(from.node, to.node):
		w.way.append(_places.net.at[id])
	var last: Array = to.at.duplicate()
	last.reverse()
	w.way.append_array(last)
	w.far = 0.0
	if w.way.size() < 2:
		w.wait = 1.0


func _goal(indoors := true) -> Dictionary:
	var exits: Array = _places.net.exits
	if _doors.is_empty() or not indoors or _rng.randf() < 0.3:
		return { at = [], node = int(exits[_rng.randi() % exits.size()]) }
	var d: Dictionary = _doors[_rng.randi() % _doors.size()]
	return { at = d.at, node = int(d.node) }


## Puts a figure at `far` points along `way`; returns the pixels of a metre there.
func _put(w: Dictionary, way: Array, facing: float) -> float:
	var i := clampi(int(w.far), 0, way.size() - 2)
	var a: Array = way[i]
	var b: Array = way[i + 1]
	var t := clampf(w.far - i, 0.0, 1.0)
	var metre := lerpf(a[2], b[2], t)
	var s: Sprite2D = w.node
	s.position = Vector2(lerpf(a[0], b[0], t), lerpf(a[1], b[1], t) + w.get("side", 0.0) * metre * minf(1.0, minf(w.far, way.size() - 1 - w.far) * 0.5))
	if absf(b[0] - a[0]) > 0.8:
		s.flip_h = (b[0] - a[0]) * facing < 0
	s.scale = Vector2.ONE * metre * TALL * 2.4 / CELL
	return metre


func _walk(w: Dictionary, dt: float, dark: bool) -> void:
	var s: Sprite2D = w.node
	if w.wait > 0.0:
		w.wait -= dt
		s.visible = false
		if w.wait <= 0.0:
			if dark and not w.night: # few are out at night
				w.wait = 5.0
			else:
				_errand(w)
		return
	var way: Array = w.way
	var metre := _put(w, way, 1.0)
	var i := clampi(int(w.far), 0, way.size() - 2)
	var sheet := _sheet_at(way[i] if w.far - i < 0.5 else way[i + 1])
	if s.get_parent() != sheet:
		s.reparent(sheet, false)
	s.visible = true
	s.modulate.a = clampf(minf(INF if w.risen else w.far, way.size() - 1 - w.far) * 1.6, 0.0, 1.0) # into the door, out of the door
	if w.up < 1.0: # he stays where he is until he is out
		w.up += dt / RISE
		s.frame = mini(int(w.up * s.hframes), s.hframes - 1)
		if w.up >= 1.0:
			_wear(s, w.pic)
			w.step = 0.0
		return
	w.far += w.pace * metre * dt / maxf(1.0, Vector2(way[i][0], way[i][1]).distance_to(Vector2(way[i + 1][0], way[i + 1][1])))
	w.step = fposmod(w.step + dt * w.pace / _stride(w.pic), 1.0)
	s.frame = int(w.step * s.hframes)
	if w.far >= way.size() - 1:
		w.wait = _rng.randf_range(INDOORS.x, INDOORS.y)


## A guard on a stretch of the wall: he goes along it, stops and looks out, and goes back.
func _rounds(beat: Array, pics: Array, on: Control) -> void:
	if beat.size() < 2:
		return
	_acts.append({ do = "rounds", node = _figure(pics[1], on), pics = pics, way = beat, far = _rng.randf_range(0.0, beat.size() - 1.0), facing = 1.0 if _rng.randf() < 0.5 else -1.0, rest = 0.0, step = _rng.randf() })


# ---- what one sees them do (owner note 119) ----

## Somebody who does one thing in one place: {pic, at, flip, hours, pace, rest}.
func _act(a: Dictionary) -> Dictionary:
	var act := { do = "act", node = _figure(a.pic, _sheet_at(a.at)), way = [a.at, a.at], far = 0.0, pace = a.get("pace", 0.4), step = _rng.randf(), hours = a.get("hours", []), rest = a.get("rest", []) }
	_put(act, act.way, 1.0)
	act.node.flip_h = a.get("flip", false)
	_acts.append(act)
	return act


func _scene(a: Dictionary) -> void:
	match a.do:
		"act":
			_act(a)
		"ring", "route":
			var n := int(a.n)
			for i in n:
				var on_ring: bool = a.do == "ring"
				_acts.append({
					do = a.do, pic = a.pic, node = _figure(a.pic, _gaps[-1]), way = a.at, back = a.get("back", []), pace = float(a.pace), step = _rng.randf(), hours = a.get("hours", []),
					gone = float(i) / n if on_ring else -float(a.gap) * (i / 2), side = 0.0 if on_ring else (i % 2 - 0.5) * 1.5,
				})
		"climb":
			_acts.append({ do = "climb", node = null, who = a.who, spots = a.spots, every = float(a.every), t = 0.0 })
		"puff":
			var smoke := puffs(Vector2(a.at[0], a.at[1]), a.at[2])
			smoke.one_shot = true
			smoke.emitting = false
			smoke.explosiveness = 0.9
			smoke.preprocess = 0.0
			smoke.lifetime = 4.0
			_gaps[-1].add_child(smoke)
			_days.append(smoke)
			_acts.append({ do = "puff", node = smoke, every = float(a.every), when = float(a.when), shot = false })


static func _in_hours(h: float, hours: Array) -> bool:
	return hours.is_empty() or h >= hours[0] and h <= hours[1]


func _play(a: Dictionary, dt: float) -> void:
	var n: Node2D = a.node # a Sprite2D, but for the smoke of "puff"
	match a.do:
		"act":
			n.visible = _in_hours(hour, a.hours)
			var cycle := fposmod(_clock, a.rest[1]) if not a.rest.is_empty() else 0.0
			if a.rest.is_empty() or cycle < a.rest[0]:
				a.step = fposmod(a.step + dt * a.pace, 1.0)
				n.frame = int(a.step * n.hframes)
			else:
				n.frame = 0
		"rounds":
			if a.rest > 0.0:
				a.rest -= dt
				a.step = fposmod(a.step + dt * 0.12, 1.0)
				if a.rest <= 0.0:
					_wear(n, a.pics[1])
			else:
				var metre := _put(a, a.way, a.facing)
				var i := clampi(int(a.far), 0, a.way.size() - 2)
				a.far += a.facing * 0.8 * metre * dt / maxf(1.0, Vector2(a.way[i][0], a.way[i][1]).distance_to(Vector2(a.way[i + 1][0], a.way[i + 1][1])))
				a.step = fposmod(a.step + dt * 0.8 / _stride(a.pics[1]), 1.0)
				if a.far <= 0.0 or a.far >= a.way.size() - 1:
					a.far = clampf(a.far, 0.0, a.way.size() - 1.0)
					a.facing = -a.facing
					a.rest = _rng.randf_range(5.0, 14.0)
					_wear(n, a.pics[0])
					n.flip_h = false
			n.frame = int(a.step * n.hframes)
		"ring":
			a.gone = fposmod(a.gone + dt * a.pace / 27.0, 1.0) # 27 m round
			a.far = a.gone * (a.way.size() - 1)
			_put(a, a.way, 1.0)
			var sheet: Control = _behind if a.back[int(a.far)] == 1 else _sheet_at(a.way[int(a.far)])
			if n.get_parent() != sheet:
				n.reparent(sheet, false)
			a.step = fposmod(a.step + dt * a.pace * 0.6, 1.0)
			n.frame = int(a.step * n.hframes)
		"route": # two by two from the start of the evening, seen only on their way
			var since: float = (hour - a.hours[0]) * DAY_SECONDS / 24.0
			var steps: float = since * a.pace + a.gone # metres, a point of the way every 1.2
			a.far = steps / 1.2
			n.visible = _in_hours(hour, a.hours) and a.far > 0.0 and a.far < a.way.size() - 1
			if n.visible:
				_put(a, a.way, 1.0)
				n.position.y += a.side * a.way[int(a.far)][2] * 0.5
				var on := _sheet_at(a.way[int(a.far)])
				if n.get_parent() != on:
					n.reparent(on, false)
				a.step = fposmod(a.step + dt * a.pace / _stride(a.pic), 1.0)
				n.frame = int(a.step * n.hframes)
		"climb": # one after another out of the graves, then off into the town
			a.t += dt
			if a.t > a.every and _climb_out(a.who, a.spots[_rng.randi() % a.spots.size()]):
				a.t = 0.0
		"puff":
			var due: bool = fposmod(_clock, a.every) > a.when
			if due and not a.shot:
				(n as CPUParticles2D).restart()
			a.shot = due


## One of the dead climbs out of the grave `p` and walks to a door or out of the town, the same figure all the way: a walker who is out of sight
## takes the part. False when nobody is, or no way leads there.
func _climb_out(pic: String, p: Array) -> bool:
	for w in _walkers:
		if w.wait > 0.0:
			var to := _goal()
			var way := [p]
			for id in _roads.get_id_path(int(_roads.get_closest_point(Vector2(p[0], p[1]))), to.node):
				way.append(_places.net.at[id])
			var last: Array = to.at.duplicate()
			last.reverse()
			way.append_array(last)
			if way.size() < 2:
				return false
			w.merge({ to = to, way = way, far = 0.0, wait = 0.0, pic = pic, pace = 0.9, up = 0.0, risen = true }, true)
			_wear(w.node, pic + "_rise")
			return true
	return false


func _weather_nodes() -> void:
	_mist = ColorRect.new()
	_mist.size = _view.size
	_mist.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = load("res://assets/ui/town/mist.gdshader")
	m.set_shader_parameter(&"noise", _noise)
	_mist.material = m
	_view.add_child(_mist)
	_fall = CPUParticles2D.new()
	_fall.emitting = false
	_fall.position = Vector2(_view.size.x * 0.5, -40)
	_fall.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	_fall.emission_rect_extents = Vector2(_view.size.x * 0.62, 30)
	_fall.gravity = Vector2.ZERO
	_view.add_child(_fall)


## The weather over the town, `is_snow` for a winter's.
func set_weather(kind: String, is_snow: bool) -> void:
	weather = kind if WEATHER.has(kind) else "clear"
	snow = is_snow
	var n: int = WEATHER[weather].fall
	_fall.emitting = n > 0
	if n > 0:
		var speed := 190.0 if snow else 1500.0
		_fall.amount = n
		_fall.lifetime = _view.size.y / speed * 1.15
		_fall.preprocess = _fall.lifetime
		_fall.direction = Vector2(0.25 if weather == "rain" else 0.6, 1.0).normalized()
		_fall.spread = 14.0 if snow else 2.0
		_fall.initial_velocity_min = speed * 0.85
		_fall.initial_velocity_max = speed * 1.2
		_fall.scale_amount_min = 0.5
		_fall.scale_amount_max = 1.2
		_fall.particle_flag_align_y = not snow
		_fall.texture = MainMenu._round(10, [Color.WHITE, Color.WHITE, Color(1, 1, 1, 0)], [0.0, 0.4, 1.0]) if snow else _streak()
		_fall.color = Color(0.95, 0.96, 1.0, 0.85) if snow else Color(0.75, 0.82, 0.92, 0.32)
		_fall.restart() # so that the air is full of it at once, not only from the top down
	_light()


static func _streak() -> GradientTexture2D:
	var g := GradientTexture2D.new()
	g.width = 3
	g.height = 44
	g.fill_to = Vector2(0, 1)
	g.gradient = Gradient.new()
	g.gradient.colors = PackedColorArray([Color(1, 1, 1, 0), Color.WHITE])
	return g


## The light of an hour: [colour, how strong the lamps are].
static func light_at(h: float) -> Array:
	for i in range(1, LIGHT.size()):
		if h <= LIGHT[i][0]:
			var t: float = inverse_lerp(LIGHT[i - 1][0], LIGHT[i][0], h)
			return [LIGHT[i - 1][1].lerp(LIGHT[i][1], t), lerpf(LIGHT[i - 1][2], LIGHT[i][2], t)]
	return [LIGHT[0][1], LIGHT[0][2]]


func _light() -> void:
	if _view == null:
		return
	var now := light_at(hour)
	var w: Dictionary = WEATHER[weather]
	var day: Color = now[0] * w.dim
	day.a = 1.0
	var lamps: float = maxf(now[1], (1.0 - w.dim.g) * 0.8)
	for n in _days:
		n.self_modulate = day
	for n in _lamps:
		n.self_modulate = Color(lamps, lamps, lamps)
	if _lit.has(_hot):
		(_lit[_hot] as CanvasItem).self_modulate = Color(day.r * 1.3 + 0.08, day.g * 1.26 + 0.07, day.b * 1.15 + 0.04)
	_sky.set_shader_parameter(&"light", day)
	_sky.set_shader_parameter(&"cloud", w.cloud)
	_sky.set_shader_parameter(&"night", smoothstep(0.6, 1.0, now[1]) * (1.0 - w.cloud * 0.8))
	(_mist.material as ShaderMaterial).set_shader_parameter(&"amount", w.mist)
	_mist.color = Color(day.r * 0.8, day.g * 0.84, day.b * 0.86)


func _process(dt: float) -> void:
	if _view == null or not is_visible_in_tree():
		return
	hour = fposmod(hour + dt * 24.0 / DAY_SECONDS, 24.0)
	_clock += dt
	_light()
	var dark: bool = light_at(hour)[1] >= 0.8
	for w in _walkers:
		_walk(w, dt, dark)
	for a in _acts:
		_play(a, dt)
