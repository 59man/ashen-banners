class_name MapPreview
extends Control
## The generated map (MapGen.make) as an old hand-drawn one, for the new campaign screen (owner note 76): woods, mountains, hills and
## marshes where the war map has them, rivers, the roads as they run, huts and walled towns, and a castle under its banner for each
## faction's home. Drawn with the ink kit (ui/ink.gd). Not the war map: no names, no camps, no armies.

const MARGIN := 18.0
const RIVER_WIDTH := 9.0 # the picture is small, so its rivers are thinner than the war map's
const STEP := 17.0 # pixels between two drawn trees, hills or peaks
const LEAF := { forest = Color("#6f7d3c"), deep_forest = Color("#46592f"), jungle = Color("#5c7a2c") }

var _map := { }
var _colours: Array[Color] = []
var _grid: MapGrid
var _roads: Array[PackedVector2Array] = [] # map units


func _init() -> void:
	clip_contents = true


## `map` is a MapGen.make result; `colours[i]` the colour of the faction whose home is map.homes[i].
func show_map(map: Dictionary, colours: Array[Color]) -> void:
	if not is_same(map, _map):
		_map = map
		_grid = MapGrid.of(map) if not map.is_empty() else null
		_roads.clear()
		for road: Array in map.get("roads", []):
			var cells := _grid.path(_grid.town_cell(map, road[0]), _grid.town_cell(map, road[1]))
			var line := PackedVector2Array()
			for i in cells.size():
				if i % 3 == 0 or i == cells.size() - 1: # every third cell: a hand draws no stairs
					line.append(_grid.centre(cells[i]))
			_roads.append(line)
	_colours = colours
	queue_redraw()


func _draw() -> void:
	var edge := Rect2(Vector2.ZERO, size).grow(-5.0)
	draw_rect(edge, Ink.INK, false, 1.6)
	draw_rect(edge.grow(-4.0), Ink.FADED, false, 1.0)
	if _map.is_empty():
		return
	var rect: Rect2 = _map.rect
	var k := minf((size.x - 2 * MARGIN) / rect.size.x, (size.y - 2 * MARGIN) / rect.size.y)
	var origin := (size - rect.size * k) / 2.0 - rect.position * k
	var at := func(p: Vector2) -> Vector2:
		return origin + p * k
	var seed: int = int(_map.get("seed", 0))
	for i in _map.rivers.size():
		Ink.river_line(self, PackedVector2Array(Array(_map.rivers[i]).map(at)), seed + i * 11, RIVER_WIDTH)
	for i in _roads.size():
		Ink.dotted(self, PackedVector2Array(Array(_roads[i]).map(at)), Color("#7a4a2c"), seed + 100 + i, 2.2, 7.0, 5.0)
	_land(origin, k, seed)
	for i in _map.nodes.size():
		var home: int = _map.homes.find(i)
		var p: Vector2 = at.call(_map.nodes[i].pos)
		if home >= 0:
			_castle(p, _colours[home] if home < _colours.size() else CampaignData.UNOWNED)
		else:
			_huts(p)


## The ground in signs, far ones first, none on a town, a road or a river.
func _land(origin: Vector2, k: float, seed: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	var towns: Array = _map.nodes.map(func(n: Dictionary) -> Vector2: return origin + n.pos * k)
	var rect: Rect2 = _map.rect
	var y := origin.y + rect.position.y * k + STEP * 0.8
	var odd := false
	while y < origin.y + rect.end.y * k:
		var x := origin.x + rect.position.x * k + STEP * (1.0 if odd else 0.5)
		while x < origin.x + rect.end.x * k - 4.0:
			var p := Vector2(x + rng.randf_range(-5.0, 5.0), y + rng.randf_range(-4.0, 4.0))
			var dice := rng.randf()
			var s := rng.randi()
			x += STEP
			var c := _grid.cell_of((p - origin) / k)
			var kind := _grid.ground_at(c)
			if kind == "plain" or kind == "" or _crossed(c) or towns.any(func(t: Vector2) -> bool: return absf(t.x - p.x) < 26.0 and p.y > t.y - 30.0 and p.y < t.y + 18.0):
				continue
			match kind:
				"mountains", "mountain_pass":
					if dice < 0.5:
						_peak(p, 11.0 + dice * 12.0)
				"hills":
					if dice < 0.55:
						_hill(p, 8.0 + dice * 8.0)
				"marsh":
					_reeds(p)
				_:
					if LEAF.has(kind) and (kind != "forest" or dice < 0.8):
						_tree(p, 5.0 + dice * 2.5, LEAF[kind], s)
		y += STEP * 0.72
		odd = not odd


## A river, road or crossing runs through the cell or beside it.
func _crossed(c: Vector2i) -> bool:
	for d: Vector2i in [Vector2i.ZERO, Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
		if _grid.has(c + d, MapGrid.RIVER) or _grid.has(c + d, MapGrid.ROAD):
			return true
	return false


func _tree(foot: Vector2, r: float, leaf: Color, s: int) -> void:
	draw_line(foot, foot + Vector2(0, -r * 0.7), Ink.INK, 1.6, true)
	var top := foot + Vector2(0, -r * 2.4)
	var poly := PackedVector2Array([top, foot + Vector2(r * 0.8, -r * 0.6), foot + Vector2(-r * 0.8, -r * 0.6)])
	draw_colored_polygon(poly, leaf.darkened(0.12 * (s % 3)))
	poly.append(top)
	draw_polyline(poly, Ink.INK, 1.2, true)


func _peak(foot: Vector2, r: float) -> void:
	var top := foot + Vector2(0, -r * 1.5)
	var a := foot + Vector2(-r, 0)
	var b := foot + Vector2(r, 0)
	draw_colored_polygon(PackedVector2Array([a, top, b]), Color("#c9b68c"))
	draw_colored_polygon(PackedVector2Array([top, b, foot + Vector2(r * 0.15, 0)]), Color("#9a8763"))
	draw_colored_polygon(PackedVector2Array([top, top.lerp(b, 0.28), top.lerp(a, 0.2) + Vector2(r * 0.12, r * 0.1), top.lerp(a, 0.28)]), Color("#ece4cf"))
	for t: float in [0.35, 0.55, 0.75]:
		var h := top.lerp(b, t)
		draw_line(h, h + Vector2(-r * 0.2, r * 0.4) * (1.0 - t * 0.6), Ink.FADED, 1.1, true)
	draw_polyline(PackedVector2Array([a, top, b]), Ink.INK, 1.7, true)


func _hill(foot: Vector2, r: float) -> void:
	draw_arc(foot, r, PI * 1.05, PI * 1.95, 12, Ink.INK, 1.5, true)
	draw_arc(foot + Vector2(r * 0.25, 0), r * 0.7, PI * 1.55, PI * 1.9, 6, Ink.FADED, 1.1, true)


func _reeds(foot: Vector2) -> void:
	draw_line(foot + Vector2(-6, 1), foot + Vector2(6, 1), Color("#5f7f86"), 1.4, true)
	for d: float in [-3.0, 0.0, 3.0]:
		draw_line(foot + Vector2(d, 0), foot + Vector2(d * 1.5, -7.0 + absf(d) * 0.5), Color("#4d6238"), 1.3, true)


## A free place: a few huts.
func _huts(p: Vector2) -> void:
	for d: Vector2 in [Vector2(-1, -5), Vector2(-11, 2), Vector2(9, 3)]:
		var q := p + d
		draw_rect(Rect2(q - Vector2(5, 6), Vector2(10, 7)), Color("#efe3c2"))
		draw_rect(Rect2(q - Vector2(5, 6), Vector2(10, 7)), Ink.INK, false, 1.3)
		var roof := PackedVector2Array([q + Vector2(-7, -6), q + Vector2(0, -13), q + Vector2(7, -6)])
		draw_colored_polygon(roof, Color("#a4513a"))
		roof.append(roof[0])
		draw_polyline(roof, Ink.INK, 1.3, true)


## A stretch of wall with merlons and a gate, its foot at `p`.
func _wall(p: Vector2, half: float, stone: Color) -> void:
	draw_rect(Rect2(p + Vector2(-half, -8), Vector2(half * 2, 8)), stone)
	draw_rect(Rect2(p + Vector2(-half, -8), Vector2(half * 2, 8)), Ink.INK, false, 1.4)
	var x := -half + 1.0
	while x < half - 2.0:
		draw_rect(Rect2(p + Vector2(x, -11), Vector2(3, 3)), Ink.INK)
		x += 6.0
	draw_rect(Rect2(p + Vector2(-3, -6), Vector2(6, 6)), Ink.INK)


## A faction's home: a keep behind a wall between two towers, its banner over it.
func _castle(p: Vector2, colour: Color) -> void:
	var stone := Color("#e3d6b3")
	draw_rect(Rect2(p + Vector2(-8, -24), Vector2(16, 20)), stone)
	draw_rect(Rect2(p + Vector2(-8, -24), Vector2(16, 20)), Ink.INK, false, 1.5)
	var roof := PackedVector2Array([p + Vector2(-11, -24), p + Vector2(0, -34), p + Vector2(11, -24)])
	draw_colored_polygon(roof, Color("#a4513a"))
	draw_polyline(roof, Ink.INK, 1.5, true)
	_wall(p + Vector2(0, 6), 18.0, stone)
	for side: float in [-1.0, 1.0]:
		var tower := Rect2(p + Vector2(side * 20.0 - 5.0, -12), Vector2(10, 19))
		draw_rect(tower, stone)
		draw_rect(tower, Ink.INK, false, 1.5)
	var pole := p + Vector2(0, -33)
	draw_line(pole, pole + Vector2(0, -22), Ink.INK, 2.0, true)
	var flag := PackedVector2Array([pole + Vector2(1, -22), pole + Vector2(24, -16), pole + Vector2(1, -9)])
	draw_colored_polygon(flag, colour)
	flag.append(flag[0])
	draw_polyline(flag, Ink.INK, 1.4, true)
