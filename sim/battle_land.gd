class_name BattleLand
extends RefCounted
## The height of a battlefield (owner note 68), from the battle's seed and the kind of land: rolling ground, one large form
## (a ridge, a valley or a slope), the hills on top of it. Flat at 0 along a river, in a marsh and round a town. The sim
## stays a plane of Vector2 and looks a height up; the view draws and stands everything on it. A setup without `land`
## (tests, small presets) is flat but for its hills. Never below 0.

const CELL := 3.0 # metres between two heights of the field, at most
const FORMS: Array[String] = ["rolling", "ridge", "valley", "slope"]
const WAVE := 100.0 # metres from one swell of the ground to the next
const RIVER_BANK := Vector2(6.0, 45.0) # metres from the water where the ground begins to rise, and where it is the land's own
const TOWN_EDGE := Vector2(12.0, 55.0) # the same from a town's outermost block
const MARSH_EDGE := 70.0 # metres from a marsh where the ground is the land's own
const HILL_HEIGHT := Vector2(2.0, 12.0) # metres at the middle of a hill: the least and the most
const CLIFF_SHARE := Vector2(0.27, 0.35) # of the field's width: how far each side of a mountain pass comes in
const CLIFF_OUT := 40.0 # metres outside the field its foot lies where the armies form up
const CLIFF_HIGH := 40.0 # metres its steep part climbs, CLIFF_RUN metres deep; behind it the mountain goes on at CLIFF_BACK metres a metre
const CLIFF_RUN := 42.0
const CLIFF_BACK := 0.35
const TOWN_OUT := 62.0 # metres from the field to a town that stands beyond it
const PEAK_FROM := Vector2(45.0, 190.0) # metres outside the field a mountain on the horizon begins, and stands in full
const PEAK_HIGH := 95.0
const STEEPEST := 0.3 # but no higher than this share of its narrowest half: a man can walk up any side
const HILL_RISE := 0.11 # and between them this share of its r: a long ridge stands higher than a knoll

var arena := Rect2()
var form := "rolling"
var _roll := 0.0 # metres between the lowest and the highest swell
var _rise := 0.0 # metres the large form stands over the rest
var _along := Vector2.RIGHT # the way across the large form
var _noise := FastNoiseLite.new()
var _river := Rect2()
var _town := Rect2()
var _hills: Array[Dictionary] = [] # {pos, r, edge, h}
var _marshes: Array[Dictionary] = [] # {pos, r, edge}
var _h := PackedFloat32Array() # the heights at the corners of the cells, made at the first look
var _nx := 0
var _ny := 0
var _step := Vector2.ONE
var _flat := false
var battle_seed := 0
var _cliffs := false
var _peaks: Array = [] # directions from the field's middle in which mountains stand beyond it
var _depth := { } # x to the two depths there (cliff_depth), kept while the heights are made


func _init(seed: int, land: Dictionary, field: Rect2, terrain: Array[Dictionary], river: Rect2, blocks: Array[Dictionary]) -> void:
	arena = field
	battle_seed = seed
	_cliffs = land.get("cliffs", false)
	_peaks = land.get("peaks", [])
	_town = town_place(field, land).get("rect", Rect2())
	_river = river
	for b in blocks:
		if not natural(b.piece):
			_town = b.rect if not _town.has_area() else _town.merge(b.rect)
	for f in terrain:
		if f.kind == "hill":
			var edge := TerrainShape.outline(f)
			var narrow: float = Array(edge).min()
			_hills.append({ pos = f.pos, r = f.r, edge = edge, h = minf(hill_height(f.r), maxf(narrow * STEEPEST, HILL_HEIGHT.x * 0.5)) })
		elif f.kind == "marsh":
			_marshes.append({ pos = f.pos, r = f.r, edge = TerrainShape.outline(f) })
	_roll = land.get("roll", 0.0)
	_rise = land.get("rise", 0.0)
	_flat = _hills.is_empty() and _roll == 0.0 and _rise == 0.0 and _peaks.is_empty()
	var rng := RandomNumberGenerator.new() # its own: the battle's draws stay as they were
	rng.seed = hash([seed, "land"])
	form = FORMS[rng.randi() % FORMS.size()]
	_along = Vector2.from_angle(rng.randf() * TAU)
	_noise.seed = rng.randi() & 0x7fffffff
	_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_noise.frequency = 1.0 / WAVE
	_noise.fractal_octaves = 2
	_nx = ceili(arena.size.x / CELL)
	_ny = ceili(arena.size.y / CELL)
	_step = arena.size / Vector2(_nx, _ny)


## True for a piece of the setup's `blocks` that is land or water, not built.
static func natural(piece: String) -> bool:
	return piece == "river" or piece == "cliff"


## How far a mountain pass's side reaches into the field at `x`, metres from its long edge (`south`: the far one): below 0,
## so outside the field, where the armies form up, most in the middle, with an uneven foot.
static func cliff_depth(seed: int, field: Rect2, x: float, south: bool) -> float:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([seed, "pass", south])
	var share := rng.randf_range(CLIFF_SHARE.x, CLIFF_SHARE.y)
	var half := field.size.x * 0.2 - GameData.DEPLOY_DEPTH * 0.5 - 4.0 # the armies stand at 0.3 and 0.7 of the field
	var k := 1.0 - smoothstep(0.4, 1.0, absf(x - field.get_center().x) / half)
	return lerpf(-CLIFF_OUT, share * field.size.y, k) + 7.0 * sin(x * 0.05 + rng.randf() * TAU) + 4.0 * sin(x * 0.13 + rng.randf() * TAU)


func is_pass() -> bool:
	return _cliffs


## The middle of the way through a pass at `x`.
func pass_middle(x: float) -> float:
	return arena.get_center().y + (cliff_depth(battle_seed, arena, x, false) - cliff_depth(battle_seed, arena, x, true)) * 0.5


## Where the town of `land` ({dir, size, kind}: which way it lies from the field's middle) stands beyond `field`: { rect, side: the way from
## the field to it (one of four), gate: the middle of the side that faces the field }. { } without one.
static func town_place(field: Rect2, land: Dictionary) -> Dictionary:
	var t: Dictionary = land.get("town", { })
	if t.is_empty():
		return { }
	var d: Vector2 = t.dir
	if land.get("river", false) or land.get("cliffs", false):
		d = Vector2(-1.0 if d.x < 0.0 else 1.0, 0.0) # not in the water, not on the rock
	var ahead := absf(d.x) * field.size.y >= absf(d.y) * field.size.x
	var side := Vector2(signf(d.x), 0.0) if ahead else Vector2(0.0, signf(d.y))
	var size: Vector2 = CityLayouts.BY_SIZE[t.size].size
	if not ahead:
		size = Vector2(size.y, size.x) # turned: its western gate faces the field
	var reach := field.size * 0.5 + size * 0.5 + Vector2.ONE * TOWN_OUT
	var at := field.get_center() + d * (reach.x / absf(d.x) if ahead else reach.y / absf(d.y))
	return { rect = Rect2(at - size * 0.5, size), side = side, gate = at - side * size * 0.5 }


static func hill_height(r: float) -> float:
	return clampf(r * HILL_RISE, HILL_HEIGHT.x, HILL_HEIGHT.y)


## Height in metres at `p`; on the field exactly the drawn triangle's.
func at(p: Vector2) -> float:
	if _flat:
		return 0.0
	var x := (p.x - arena.position.x) / _step.x
	var y := (p.y - arena.position.y) / _step.y
	if x < 0.0 or y < 0.0 or x > _nx or y > _ny:
		return _raw(p)
	if _h.is_empty():
		_bake()
	var ix := mini(int(x), _nx - 1)
	var iy := mini(int(y), _ny - 1)
	x -= ix
	y -= iy
	var i := iy * (_nx + 1) + ix
	var b := _h[i + 1]
	var c := _h[i + _nx + 1]
	if x + y < 1.0:
		var a := _h[i]
		return a + x * (b - a) + y * (c - a)
	var d := _h[i + _nx + 2]
	return d + (1.0 - x) * (c - d) + (1.0 - y) * (b - d)


## The height at `p` (x) and how the ground there rises along `way`, metres up per metre (y): one look-up for both, as every man asks
## each time he thinks.
func stand(p: Vector2, way: Vector2) -> Vector2:
	if _flat:
		return Vector2.ZERO
	var x := (p.x - arena.position.x) / _step.x
	var y := (p.y - arena.position.y) / _step.y
	if x < 0.0 or y < 0.0 or x > _nx or y > _ny:
		var h := _raw(p)
		return Vector2(h, (_raw(p + way * 2.0) - h) * 0.5)
	if _h.is_empty():
		_bake()
	var ix := mini(int(x), _nx - 1)
	var iy := mini(int(y), _ny - 1)
	x -= ix
	y -= iy
	var i := iy * (_nx + 1) + ix
	var b := _h[i + 1]
	var c := _h[i + _nx + 1]
	if x + y < 1.0:
		var a := _h[i]
		return Vector2(a + x * (b - a) + y * (c - a), way.x * (b - a) / _step.x + way.y * (c - a) / _step.y)
	var d := _h[i + _nx + 2]
	return Vector2(d + (1.0 - x) * (c - d) + (1.0 - y) * (b - d), way.x * (d - c) / _step.x + way.y * (d - b) / _step.y)


## The heights of the field's cells and how they lie, for the core (rust/src/ground.rs).
func baked() -> Dictionary:
	if _h.is_empty() and not _flat:
		_bake()
	return { flat = _flat, heights = _h, nx = _nx, ny = _ny, origin = arena.position, step = _step }


## Metres the highest swell and the large form reach together, hills left out.
func top() -> float:
	return _roll + _rise


## How the ground leans at `p`: metres up per metre towards +x and +y.
func slope(p: Vector2) -> Vector2:
	if _flat:
		return Vector2.ZERO
	return Vector2(at(p + Vector2(1, 0)) - at(p - Vector2(1, 0)), at(p + Vector2(0, 1)) - at(p - Vector2(0, 1))) * 0.5


## The lines of the field's cells between `from` and `to` along x (or y), both ends included.
func lines(from: float, to: float, along_y := false) -> PackedFloat32Array:
	var start := arena.position.y if along_y else arena.position.x
	var step := _step.y if along_y else _step.x
	var out := PackedFloat32Array([from])
	for i in range(floori((from - start) / step) + 1, ceili((to - start) / step)):
		if start + i * step > from + 0.01 and start + i * step < to - 0.01:
			out.append(start + i * step)
	out.append(to)
	return out


func _bake() -> void:
	_h.resize((_nx + 1) * (_ny + 1))
	for y in _ny + 1:
		for x in _nx + 1:
			_h[y * (_nx + 1) + x] = _raw(arena.position + Vector2(x, y) * _step)
	_depth.clear()


func _raw(p: Vector2) -> float:
	var h := 0.0
	if _roll > 0.0 or _rise > 0.0 or not _peaks.is_empty():
		h = _roll * clampf(0.5 + 0.75 * _noise.get_noise_2dv(p), 0.0, 1.0) + _rise * _form_at(p) + _peak_at(p)
		if _river.has_area():
			h *= smoothstep(RIVER_BANK.x, RIVER_BANK.y, absf(p.x - _river.get_center().x) - _river.size.x * 0.5)
		if _town.has_area():
			h *= smoothstep(TOWN_EDGE.x, TOWN_EDGE.y, p.distance_to(p.clamp(_town.position, _town.end)))
		for m in _marshes:
			var d2 := p.distance_squared_to(m.pos)
			if d2 < (m.r + MARSH_EDGE) * (m.r + MARSH_EDGE):
				h *= smoothstep(0.0, MARSH_EDGE, sqrt(d2) - TerrainShape.radius(m.edge, p - m.pos))
	if _cliffs:
		if not _depth.has(p.x):
			_depth[p.x] = [cliff_depth(battle_seed, arena, p.x, false), cliff_depth(battle_seed, arena, p.x, true)]
		for south in 2:
			var in_it: float = _depth[p.x][south] - (arena.end.y - p.y if south else p.y - arena.position.y)
			if in_it > 0.0: # its top is as broken as its foot
				h += (CLIFF_HIGH * smoothstep(0.0, CLIFF_RUN, in_it) + CLIFF_BACK * maxf(in_it - CLIFF_RUN * 0.5, 0.0)) * (0.75 + 0.9 * absf(_noise.get_noise_2dv(p * 1.6)))
	var dome := 0.0
	for f in _hills:
		var d2 := p.distance_squared_to(f.pos)
		if d2 < f.r * f.r:
			var e := TerrainShape.radius(f.edge, p - f.pos)
			if d2 < e * e:
				dome = maxf(dome, f.h * pow(1.0 - d2 / (e * e), 1.5)) # flat at the top and at the foot
	return h + dome


## Metres the mountains beyond the field stand at `p`: nothing on the field itself.
func _peak_at(p: Vector2) -> float:
	if _peaks.is_empty():
		return 0.0
	var out := p.distance_to(p.clamp(arena.position, arena.end))
	if out <= PEAK_FROM.x:
		return 0.0
	var way := arena.get_center().direction_to(p)
	var most := -1.0
	for d: Vector2 in _peaks:
		most = maxf(most, d.dot(way))
	return PEAK_HIGH * smoothstep(PEAK_FROM.x, PEAK_FROM.y, out) * smoothstep(0.72, 0.97, most) * (0.45 + 1.1 * absf(_noise.get_noise_2dv(p * 1.3)))


## The large form at `p`, 0 to 1.
func _form_at(p: Vector2) -> float:
	var reach := absf(_along.x) * arena.size.x * 0.5 + absf(_along.y) * arena.size.y * 0.5
	var t := (p - arena.get_center()).dot(_along) / reach # -1 to 1 over the field
	match form:
		"ridge":
			return 1.0 - smoothstep(0.0, 0.6, absf(t))
		"valley":
			return smoothstep(0.1, 0.8, absf(t))
		"slope":
			return smoothstep(-0.9, 0.9, t)
	return 0.0
