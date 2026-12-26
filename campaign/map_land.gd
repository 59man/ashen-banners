class_name MapLand
extends RefCounted
## The land of a generated map in large regions (owner note 73): each region is one kind of CampaignData.MAP_TERRAIN laid in one mass with
## a frayed edge, small patches as before in between. `map.land` (a CampaignData.MAP_LANDS key, drawn by MapGen) says which kinds
## the regions draw from. A map without `land` (a save from before) keeps the small patches only: MapGrid never calls this for it.
## Works on a MapGrid whose small patches are laid; deterministic from the map's seed.

const REGION := 24 # cells between two regions' middles, before they are shifted by lot
const WARP := 9.0 # cells a region's border swings
const MAIN_SHARE := 0.6 # of the regions are the map's main kind, when it has one
const HOME_PLAIN := 5.0 # cells of plain round every home
const TOWN_OPEN := 2.5 # cells round every other town without woods to get lost in or mountains
const VALLEY := 2.0 # cells a river keeps clear of mountains
const CROSS := 8.0 # what a mountain cell costs a road that looks for its way: it goes round unless that is far
const POCKET := 40 # cells: land shut in by mountains smaller than this becomes mountain itself, larger gets a pass
const HILL_LIFT := 9.0 # metres a hill region stands higher
const PEAK := [0.0, 18.0, 36.0, 54.0, 68.0] # metres a mountain cell stands higher by its cells from the edge


static func lay(g: MapGrid, map: Dictionary) -> void:
	var seed := int(map.get("seed", 0))
	var rng := RandomNumberGenerator.new()
	rng.seed = hash("land %d" % seed)
	var spec: Dictionary = CampaignData.MAP_LANDS[map.land]
	var across := Vector2i(ceili(float(g.size.x) / REGION), ceili(float(g.size.y) / REGION))
	var spots: Array[Vector2] = []
	var kinds: Array[String] = []
	for y in across.y:
		for x in across.x:
			spots.append(Vector2(x + rng.randf_range(0.15, 0.85), y + rng.randf_range(0.15, 0.85)) * REGION)
			var from: Dictionary = spec.kinds if spec.has("kinds") and rng.randf() < MAIN_SHARE else CampaignData.MAP_LANDS.mix.kinds
			kinds.append(draw(rng, from))
	var bend := _noise(seed + 31, 0.05)
	var mass := _noise(seed + 57, 0.06)
	for y in g.size.y:
		for x in g.size.x:
			var c := Vector2i(x, y)
			var p := Vector2(c) + Vector2(bend.get_noise_2d(x, y), bend.get_noise_2d(x + 500.0, y)) * WARP * 2.0
			var near := -1
			var best := INF
			var home := Vector2i((p / REGION).floor())
			for ry in range(maxi(home.y - 1, 0), mini(home.y + 2, across.y)): # the nearest middle is in this square or beside it
				for rx in range(maxi(home.x - 1, 0), mini(home.x + 2, across.x)):
					var d := spots[ry * across.x + rx].distance_squared_to(p)
					if d < best:
						best = d
						near = ry * across.x + rx
			if near < 0:
				continue
			var cover := float(CampaignData.MAP_TERRAIN[kinds[near]].get("cover", 0.0))
			if mass.get_noise_2d(x, y) < (cover - 0.5) * 0.8:
				_put(g, c, kinds[near])
	for line: PackedVector2Array in map.get("rivers", []):
		for k in line.size() - 1:
			var steps := maxi(1, ceili(line[k].distance_to(line[k + 1]) / CampaignData.MAP_CELL))
			for s in steps + 1:
				_open(g, g.cell_of(line[k].lerp(line[k + 1], float(s) / steps)), VALLEY, ["mountains"])
	for i in map.nodes.size():
		_open(g, g.town_cell(map, i), TOWN_OPEN, ["mountains", "deep_forest", "jungle"])
	for h: int in map.homes:
		_open(g, g.town_cell(map, h), HOME_PLAIN, [])


## Passes through the mountains: on every road link's way, to every camp, and to any larger piece of land they shut in. Called once the
## rivers lie on the grid and before the roads.
static func passes(g: MapGrid, map: Dictionary) -> void:
	var probe := g.probe()
	for link: Array in map.roads:
		g.carve(g.search(probe, g.town_cell(map, link[0]), g.town_cell(map, link[1])), probe)
	for camp: Dictionary in map.get("camps", []):
		_open(g, camp.cell, 1.0, ["mountains"])
		var town := g.town_cell(map, 0)
		for i in map.nodes.size():
			var t := g.town_cell(map, i)
			if t.distance_squared_to(camp.cell) < town.distance_squared_to(camp.cell):
				town = t
		g.carve(g.search(probe, camp.cell, town), probe)
	for piece: Array in shut_in(g, map):
		if piece.size() <= POCKET:
			for c: Vector2i in piece:
				_put(g, c, "mountains")
	for piece: Array in shut_in(g, map): # after the small ones are gone, so that no pass leads through one of them
		g.carve(g.search(probe, piece[0], g.town_cell(map, 0)), probe)


## Pieces of open land with no town in them whose border is mountain only (rivers count as open here: a bridge or ford may cross them).
static func shut_in(g: MapGrid, map: Dictionary) -> Array:
	var seen := { }
	var out := []
	var starts: Array[Vector2i] = []
	for i in map.nodes.size():
		starts.append(g.town_cell(map, i))
	for y in g.size.y:
		for x in g.size.x:
			starts.append(Vector2i(x, y))
	for n in starts.size():
		if seen.has(starts[n]) or g.ground_at(starts[n]) == "mountains":
			continue
		var piece: Array[Vector2i] = [starts[n]]
		seen[starts[n]] = true
		var at := 0
		while at < piece.size():
			for d: Vector2i in [Vector2i.RIGHT, Vector2i.LEFT, Vector2i.UP, Vector2i.DOWN]:
				var o := piece[at] + d
				if g.inside(o) and not seen.has(o) and g.ground_at(o) != "mountains":
					seen[o] = true
					piece.append(o)
			at += 1
		if n >= map.nodes.size():
			out.append(piece)
	return out


## Lifts hill regions and mountains; the passes stay low between them.
static func lift(g: MapGrid, map: Dictionary) -> void:
	var crag := _noise(int(map.get("seed", 0)) + 83, 0.09)
	var n := g.size.x * g.size.y
	var depth := PackedInt32Array()
	depth.resize(n)
	var rock: Array[Vector2i] = []
	for y in g.size.y:
		for x in g.size.x:
			if g.ground[y * g.size.x + x] == g.kind_index("mountains"):
				rock.append(Vector2i(x, y))
				depth[y * g.size.x + x] = 1
	for step in range(2, PEAK.size()):
		var inner := rock.filter(func(c: Vector2i) -> bool:
			return [c + Vector2i.RIGHT, c + Vector2i.LEFT, c + Vector2i.UP, c + Vector2i.DOWN].all(
				func(o: Vector2i) -> bool: return not g.inside(o) or depth[g.idx(o)] >= step - 1))
		for c: Vector2i in inner:
			depth[g.idx(c)] = step
		rock.assign(inner)
	var up := PackedFloat32Array()
	up.resize(n)
	for i in n:
		@warning_ignore("integer_division")
		var ridge := 1.0 - absf(crag.get_noise_2d(i % g.size.x, i / g.size.x)) * 2.2 # sharp crests, not one round loaf
		up[i] = PEAK[depth[i]] * clampf(ridge, 0.35, 1.0)
		if g.ground[i] == g.kind_index("hills"):
			up[i] = HILL_LIFT
	var w := g.size.x
	for y in g.size.y:
		for x in w:
			var i := y * w + x # the mean with its four neighbours: no steps
			g.height[i] += (up[i] + up[i - 1 if x > 0 else i] + up[i + 1 if x < w - 1 else i] + up[i - w if y > 0 else i] + up[i + w if y < g.size.y - 1 else i]) / 5.0


static func _put(g: MapGrid, c: Vector2i, kind: String) -> void:
	g.ground[g.idx(c)] = g.kind_index(kind)


## Makes the cells round `c` plain that hold one of `kinds` (an empty list: any kind).
static func _open(g: MapGrid, c: Vector2i, radius: float, kinds: Array) -> void:
	for o in g.circle(c, radius):
		if kinds.is_empty() or g.ground_at(o) in kinds:
			_put(g, o, "plain")


static func draw(rng: RandomNumberGenerator, weights: Dictionary) -> String:
	var total := 0.0
	for k: String in weights:
		total += weights[k]
	var pick := rng.randf() * total
	for k: String in weights:
		pick -= weights[k]
		if pick < 0.0:
			return k
	return weights.keys()[0]


static func _noise(seed: int, frequency: float) -> FastNoiseLite:
	var n := FastNoiseLite.new()
	n.seed = seed
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.frequency = frequency
	n.fractal_type = FastNoiseLite.FRACTAL_FBM
	n.fractal_octaves = 3
	return n
