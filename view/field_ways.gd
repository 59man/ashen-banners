class_name FieldWays
extends RefCounted
## What people made of the land a battle is fought on (owner note 70): the road the armies came by, the town beyond the field's edge
## and the ploughed plots round it, from the setup's `land` (keys `road` and `town`, Campaign.battle_place). Looks only. The ground
## shader reads both as pictures of one texel a metre; the view asks `is_free` before it stands a tree or a stone somewhere.

const REACH := 5.0 # metres from the road's middle to where nothing of it is left
const STEP := 6.0 # metres of road between two points of its line
const BEND := 9.0 # metres the road swings out, twice that at the most
const PLOT := Vector2(26.0, 18.0)
const PLOTS_FROM := 9.0 # metres from the town's edge
const PLOTS_TO := 62.0
const FALLOW := 0.3 # share of the plots nobody ploughed

var area := Rect2() ## what the pictures cover: the field and the land drawn beyond it
var roads: Array[PackedVector2Array] = []
var town := { } ## BattleLand.town_place
var _size := Vector2i.ZERO
var _road := PackedByteArray()
var _plots := PackedByteArray()


func _init(sim: BattleSim, margin: float) -> void:
	area = sim.arena.grow(margin)
	town = BattleLand.town_place(sim.arena, sim.ground)
	if not sim.ground.get("road", false) and town.is_empty():
		return
	_size = Vector2i(area.size.ceil())
	_road.resize(_size.x * _size.y)
	_plots.resize(_size.x * _size.y)
	if sim.ground.get("road", false):
		_lay_road(sim)
		for line in roads:
			_draw(line)
	if not town.is_empty():
		_plough(sim)


## How much of the road is at `p`: 1 on its middle, 0 beside it.
func road_at(p: Vector2) -> float:
	return _at(_road, p) / 255.0


## May something that grew or fell there by itself stand at `p`: not on the road, a ploughed plot or in the town.
func is_free(p: Vector2) -> bool:
	return _road.is_empty() or (_at(_road, p) < 60 and _at(_plots, p) == 0 and (town.is_empty() or not (town.rect as Rect2).grow(6.0).has_point(p)))


func show_on(m: ShaderMaterial) -> void:
	if _road.is_empty():
		return
	m.set_shader_parameter(&"ways", _picture(_road))
	m.set_shader_parameter(&"plots", _picture(_plots))
	m.set_shader_parameter(&"ways_area", Vector4(area.position.x, area.position.y, _size.x, _size.y))


func _picture(bytes: PackedByteArray) -> ImageTexture:
	return ImageTexture.create_from_image(Image.create_from_data(_size.x, _size.y, false, Image.FORMAT_R8, bytes))


func _at(bytes: PackedByteArray, p: Vector2) -> int:
	var c := Vector2i((p - area.position).floor())
	return bytes[c.y * _size.x + c.x] if not bytes.is_empty() and Rect2i(Vector2i.ZERO, _size).has_point(c) else 0


## The road runs the way the armies march, over the bridge or through the middle of the pass if there is one, and ends at the gate of a
## town ahead or behind; to a town at the side a second one branches off.
func _lay_road(sim: BattleSim) -> void:
	var a := sim.arena
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([sim.land.battle_seed, "road"])
	var over := a.get_center() + Vector2(0.0, rng.randf_range(-0.12, 0.12) * a.size.y)
	for c in sim.crossings:
		if c.kind == "bridge":
			over = c.rect.get_center()
	if sim.land.is_pass():
		over.y = sim.land.pass_middle(over.x)
	var swing := BEND * (1.0 if rng.randf() < 0.5 else -1.0)
	var y_at := func(x: float) -> float: return over.y + swing * (1.0 - cos((x - over.x) * 0.02))
	var from := area.position.x
	var to := area.end.x
	var side: Vector2 = town.get("side", Vector2.ZERO)
	if side.x > 0.0:
		to = a.end.x + STEP
	elif side.x < 0.0:
		from = a.position.x - STEP
	var line := PackedVector2Array()
	for i in ceili((to - from) / STEP) + 1:
		var x := minf(from + i * STEP, to)
		line.append(Vector2(x, y_at.call(x)))
	if side.x > 0.0:
		line.append_array(_to_gate(line[-1]))
	elif side.x < 0.0:
		var way := _to_gate(line[0])
		way.reverse()
		way.append_array(line)
		line = way
	roads.append(line)
	if side.y != 0.0:
		var x: float = town.gate.x
		roads.append(_to_gate(Vector2(x, y_at.call(x)), true))


## The way from `p` to the town's gate, which it reaches straight on.
func _to_gate(p: Vector2, with_start := false) -> PackedVector2Array:
	var gate: Vector2 = town.gate
	var before := gate - Vector2(town.side) * 20.0
	var out := PackedVector2Array([p]) if with_start else PackedVector2Array()
	for i in range(1, 9):
		out.append(p.bezier_interpolate(p + Vector2(town.side) * 20.0, before, gate, i / 8.0))
	return out


func _draw(line: PackedVector2Array) -> void:
	for i in line.size() - 1:
		var a := line[i] - area.position
		var b := line[i + 1] - area.position
		var box := Rect2(a, Vector2.ZERO).expand(b).grow(REACH)
		for y in range(maxi(floori(box.position.y), 0), mini(ceili(box.end.y), _size.y)):
			for x in range(maxi(floori(box.position.x), 0), mini(ceili(box.end.x), _size.x)):
				var q := Vector2(x + 0.5, y + 0.5)
				var v := int(255.0 * maxf(1.0 - q.distance_to(Geometry2D.get_closest_point_to_segment(q, a, b)) / REACH, 0.0))
				if v > _road[y * _size.x + x]:
					_road[y * _size.x + x] = v


## Plots in rows round the town, each with its own number (1 to 255): the shader makes its crop and the way of its furrows from it.
func _plough(sim: BattleSim) -> void:
	var rect: Rect2 = town.rect
	var out := rect.grow(PLOTS_TO)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(rect)
	for j in floori(out.size.y / PLOT.y):
		for i in floori(out.size.x / PLOT.x):
			var plot := Rect2(out.position + Vector2(i, j) * PLOT, PLOT).grow(-0.8)
			var id := rng.randi_range(1, 255)
			if rng.randf() < FALLOW or not area.encloses(plot) or plot.intersects(rect.grow(PLOTS_FROM)) or plot.intersects(sim.arena.grow(4.0)):
				continue
			if sim.river.has_area() and absf(plot.get_center().x - sim.river.get_center().x) < sim.river.size.x + PLOT.x:
				continue
			if sim.land.slope(plot.get_center()).length() > 0.3:
				continue
			var c := Rect2i(plot.position - area.position, plot.size)
			for y in range(c.position.y, c.end.y):
				for x in range(c.position.x, c.end.x):
					_plots[y * _size.x + x] = id
