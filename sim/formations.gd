class_name Formations
extends RefCounted
## Slots for a side's bands (phase E: a band is a regiment). A man of a holding or following band who stands in ranks
## (in_ranks) has a rank and a file: index i of its band's `ranks`, rank i / width, file i % width; his slot is that place
## behind the band's moving anchor, turned with its facing (rank_slots, from BattleSim._march every step the band moves).
## FOLLOW: the following bands' goals are laid out round the hero (lay_bands). HOLD: the order lays out the goals. CHARGE:
## BattleSim._aim sets the goal at its target band (in ranks when BattleSim.charges_in_ranks, else loose). Every loose man
## (a wall-top, a ladder, the stairs, the town below, a rout): no rank. A ladder column is a file out
## from its ladder's foot. assign runs once per think cycle, not per unit.


const TURN_ABOUT := 1.75 # rad (100 degrees): a turn over this is no wheel, the regiment forms up anew (turn_to); under it wheeling is as quick
const TURN_SKEW := 0.25


## Units per rank for a block of `n`: about sqrt(n x aspect) wide, never narrower than a phase 0 rank (12).
static func rank_width(n: int) -> int:
	return clampi(
		ceili(sqrt(n * GameData.FORMATION_ASPECT)),
		GameData.FORMATION_RANK,
		GameData.FORMATION_RANK_MAX,
	)


## True when `u` of band `band` stands in ranks: its band holds or follows (or charges in ranks:
## BattleSim.charges_in_ranks), and not inside a town (the town behind its
## gate, the gateway, a breach: BattleSim.in_town), nor holds there; `u` is living, not routed, on the ground and on no
## siege errand (not on a wall or a ladder, on the stairs or on the way up them, come down into the town, or waiting in a
## ladder column). The rest of the band stands loose, as before phase E.
static func in_ranks(sim: BattleSim, u: SimUnit, band: Band) -> bool:
	return sim.crowd.in_block(u, band)


static func assign(sim: BattleSim, side: SimSide) -> void:
	var hero := side.hero
	if hero == null or hero.dead: # nobody to follow: each following band holds where it stands
		for b: int in side.bands.keys():
			if side.bands[b].order == BattleSim.Order.FOLLOW:
				sim.halt_units(side.index, _members(sim, side.index, b))
	var by := { } # band id to its living men, in id order
	for b: int in side.bands:
		var alive := sim.crowd.living(side.bands[b])
		if not alive.is_empty():
			by[b] = alive
	var columns := sim.crowd.columns(side.index) # ladder to the men waiting in its column
	var follow: Array[int] = []
	var men := { }
	for b: int in side.bands:
		if by.has(b) and side.bands[b].order == BattleSim.Order.FOLLOW:
			follow.append(b)
			men[b] = sim.crowd.ranked_men(side.bands[b])
	if not follow.is_empty() and hero != null and not hero.dead: # (a band all up on the wall-top stays following)
		var t := sim.nearest_enemy(side.index, hero.pos)
		if t != null:
			var f := side.facing.lerp(hero.pos.direction_to(t.pos), GameData.FORMATION_TURN)
			if f != Vector2.ZERO:
				side.facing = f.normalized()
		lay_bands(sim, side, follow, men, hero.pos, side.facing, 0, true)
	for b: int in side.bands:
		if by.has(b):
			sync(sim, side, b, by[b])
			if side.bands[b].dirty and not side.bands[b].ranks.is_empty(): # fresh slots at once (orders, deaths, shapes)
				rank_slots(sim, side, b)
	for k: int in columns: # a file straight out from the foot, the first at it, in the order the men stand from the foot
		# (a newcomer joins at the back, nobody walks back past another)
		var list: Array = columns[k]
		var foot := sim._foot(k)
		var out := sim.out_at(foot)
		list.sort_custom(
			func(a: SimUnit, b: SimUnit) -> bool:
				var da := a.pos.distance_squared_to(foot)
				var db := b.pos.distance_squared_to(foot)
				return da < db or (da == db and a.id < b.id),
		)
		for i in list.size():
			var back := i
			var aside := 0.0
			if i >= GameData.AI_LADDER_COLUMN: # a whole regiment sent up one ladder (BattleSim.climb): rows behind the file
				var j := i - GameData.AI_LADDER_COLUMN
				@warning_ignore("integer_division")
				back = GameData.AI_LADDER_COLUMN + j / GameData.LADDER_WAIT_ROW
				aside = j % GameData.LADDER_WAIT_ROW - (GameData.LADDER_WAIT_ROW - 1) / 2.0
			list[i].slot = foot + (out * back + out.orthogonal() * aside) * GameData.LADDER_QUEUE_GAP


## Band `b` (living men `list`, in id order) brings its ranks up to date: under a loose CHARGE (not
## BattleSim.charges_in_ranks) nobody stands in them; else the men
## who left them (in_ranks) are dropped, the man behind stepping up (_drop), and the men who came back join at the end.
## A band that forms afresh lines its men up by where they stand, front rank first, its anchor where its front is. Men
## of a holding or following band who stand loose on the ground (in a town) stand as a block at its goal, as before
## phase E. Its pace is its slowest ranked man's speed.
static func sync(sim: BattleSim, side: SimSide, b: int, list: Array) -> void:
	var band: Band = side.bands[b]
	if band.order == BattleSim.Order.CHARGE and not sim.charges_in_ranks(band):
		sim.crowd.loosen(band)
		return
	var loose := sim.crowd.keep_ranks(band, list, _spacing(band).row) # in a town: a block at the goal, as before phase E
	band.via = via(sim, side.index, band)
	if not loose.is_empty():
		_block(loose, band.goal, band.goal_facing, band.width)
		_keep_inside(sim, loose, band.goal)
		_off_houses(sim, side.index, band, loose)


## Band `b` forms afresh from its men of `list` who stand in ranks, in id order (deployment: they are put on their slots).
static func form(sim: BattleSim, side: SimSide, b: int, list: Array) -> void:
	var band: Band = side.bands[b]
	sim.crowd.form(band, list)
	sync(sim, side, b, list)


## Where `band`'s anchor heads for next on its way to its goal round blocked ground (a river, a wall): the nav grid's
## waypoint; Vector2.INF without blocked ground, at the goal, or with no way there (it then walks straight).
static func via(sim: BattleSim, side: int, band: Band) -> Vector2:
	var g := sim.nav_for(side)
	if g == null or band.anchor == band.goal:
		return Vector2.INF
	return g.waypoint(band.anchor, band.goal)


## A regiment out of a melee goes on from where its men stand, towards its goal. Its anchor stood still while they fought, and they walked back to
## it first (owner note 199).
static func line_up(sim: BattleSim, band: Band) -> void:
	var sh := _spacing(band)
	if sh.get("figure", "") == "":
		sim.crowd.turn_about(band, band.goal_facing, sh.row, TURN_SKEW)
		band.via = via(sim, sim.units[band.ranks[0]].side, band)


## A regiment told to face another way takes its new front at once, each man the nearest place in it, where it would else swing round its middle like
## a gate: a line of 60 took 17 s to turn about, its last man walked 160 m (owner note 173). Only for a turn over TURN_ABOUT.
static func turn_to(sim: BattleSim, band: Band, facing: Vector2) -> void:
	var sh := _spacing(band)
	if not band.ranks.is_empty() and sh.get("figure", "") == "" and absf(band.facing.angle_to(facing)) > TURN_ABOUT:
		sim.crowd.turn_about(band, facing, sh.row, TURN_SKEW)


## The formation shape `band` stands in (its shape if its troop takes it, else the line): file and row spacing,
## and `figure` for a wedge.
static func _spacing(band: Band) -> Dictionary:
	return spacing_of(band.shape if GameData.takes_shape(band.key, band.shape) else "line", band.key)


static var _roomy := { } # [shape, troop] to its spacing, for the troops with `room`


## SHAPES[shape] with the file and row that troop `key` needs (`room` of its block, else of its class: riders and steam carts
## stand wider and deeper).
static func spacing_of(shape: String, key: String) -> Dictionary:
	var sh: Dictionary = GameData.SHAPES[shape]
	var d: Dictionary = GameData.UNITS[key]
	var room: Vector2 = d.get("room", GameData.CLASSES.get(d.cls, { }).get("room", Vector2.ONE))
	if room == Vector2.ONE:
		return sh
	var k := [shape, key]
	if not _roomy.has(k):
		_roomy[k] = sh.merged({ file = sh.file * room.x, row = sh.row * room.y }, true)
	return _roomy[k]


## Slots of the ranked men of band `b`, from its anchor and facing (BattleSim._march, every step it moves or its ranks
## changed): each man's place in the grid of ranks and files, the last rank centred (a figure shape lays its men out round
## the anchor in rank order instead). Sets each man's rank_face, and the band's `slack`: true while a man not fighting is
## more than RANK_SLACK_MAX from his slot (the anchor waits for him), unless a slot is on blocked ground (crossing a river
## by a bridge, the men waiting at the bank would block the laggers: the anchor walks on). Per man O(1).
static func rank_slots(sim: BattleSim, side: SimSide, b: int) -> void:
	var band: Band = side.bands[b]
	var r: Array[int] = band.ranks
	var n := r.size()
	var a: Vector2 = band.anchor
	var f: Vector2 = band.facing
	var sh := _spacing(band)
	var fig: String = sh.get("figure", "")
	var units := sim.units
	if fig != "":
		var list := []
		for id in r:
			list.append(units[id])
		_wedge(list, a, f, sh)
	var inside := sim.inner.has_point(a) # a formation inside the walls keeps its slots inside them (see _keep_inside)
	var room := sim.inner.grow(-BattleSim.PLACE_EDGE)
	var lag := false
	var slack2 := GameData.RANK_SLACK_MAX * GameData.RANK_SLACK_MAX
	var g := sim.nav_for(side.index)
	var wet := false # a slot on blocked ground (a river crossing): the band walks on, its men stream after it
	if fig == "":
		if band.dirty or band.offs.size() != n:
			band.offs = offsets(n, band.width, sh)
		sim.crowd.line_slots(band, room if inside else Rect2(), g)
		return
	else:
		for id in r:
			var u := units[id]
			u.slot = u.slot.clamp(sim.units[id].lo, sim.units[id].hi)
			if inside:
				u.slot = u.slot.clamp(room.position, room.end)
			u.rank_face = f
			if not lag and u.target == null and not u.routed and u.pos.distance_squared_to(u.slot) > slack2:
				lag = true
			if g != null and not wet:
				wet = g.is_blocked(u.slot)
	band.dirty = false
	band.slack = lag and not wet


## Local offsets of `n` men `w` files wide (x across, y along the facing: 0 for the first rank, negative behind it), `sh`
## spacing; each rank centred on the anchor's line, the last one too.
static func offsets(n: int, w: int, sh: Dictionary) -> PackedVector2Array:
	var out := PackedVector2Array()
	out.resize(n)
	if n == 0:
		return out
	@warning_ignore("integer_division")
	var last := (n - 1) / w
	var last_count := n - last * w
	for i in n:
		@warning_ignore("integer_division")
		var rank := i / w
		var count := w if rank < last else last_count
		out[i] = Vector2((i % w - (count - 1) * 0.5) * sh.file, -rank * sh.row)
	return out


## The goals of the bands `bs` of `side` (`men`: band id to its men in ranks) for one order at `c` facing `f`: each class's
## bands side by side, BAND_GAP apart, in a row centred on `c` plus the class's offset along `f`, in id order; flank classes'
## bands outside the widest row, by turns right and left. The offsets apply when the bands are of more than one class or
## `offsets` (the follow formation round the hero); one class alone stands centred on `c`. `width` > 0: the files of each
## class's row (its gaps taken off), shared by men; 0: each keeps its own. Sets each band's goal, goal_facing, point (`c`) and width.
static func lay_bands(
	sim: BattleSim,
	side: SimSide,
	bs: Array[int],
	men: Dictionary,
	c: Vector2,
	f: Vector2,
	width := 0,
	offsets_on := false,
) -> void:
	var rows := { }
	var total := { } # class to its men
	for g: String in GameData.GROUPS:
		rows[g] = []
		total[g] = 0
	for b in bs:
		var g: String = GameData.UNITS[side.bands[b].key].cls
		rows[g].append(b)
		total[g] += men[b]
	var classes := 0
	for g: String in GameData.GROUPS:
		classes += 0 if rows[g].is_empty() else 1
	var multi := offsets_on or classes > 1
	var front := { } # band id to the width its first rank takes
	for g: String in GameData.GROUPS:
		var row: Array = rows[g]
		# `width` files for each class's row (as one block of it stood before phase E), less the gaps between its bands,
		# shared by men
		var files := maxi(width - roundi((row.size() - 1) * GameData.BAND_GAP / GameData.FORMATION_FILE), row.size())
		for b: int in row:
			var band: Band = side.bands[b]
			if width > 0:
				sim.crowd.set_width(band, roundi(files * men[b] / float(maxi(total[g], 1))) if row.size() > 1 else width)
			front[b] = mini(maxi(men[b], 1), band.width) * _spacing(band).file
	var half_w := 0.0
	for g: String in GameData.GROUPS:
		if not multi or not GameData.CLASSES[g].get("flank", false):
			half_w = maxf(half_w, _row_width(rows[g], front) * 0.5)
	half_w += GameData.FLANK_MARGIN
	var across := f.orthogonal()
	var m := Vector2(GameData.HOLD_MARGIN, GameData.HOLD_MARGIN)
	var lo := sim.arena.position + m
	var hi := sim.arena.end - m
	if sim.inner.has_point(c): # an order inside the walls: a band beside it does not stand beyond them
		lo = sim.inner.position + m
		hi = sim.inner.end - m
	for g: String in GameData.GROUPS:
		var row: Array = rows[g]
		if row.is_empty():
			continue
		var gc: Vector2 = c + f * GameData.CLASSES[g].offset if multi else c
		var goals: Array[Vector2] = []
		if multi and GameData.CLASSES[g].get("flank", false):
			var cur := [half_w, half_w]
			for i in row.size():
				var lr := i % 2
				goals.append(gc + across * (cur[lr] + front[row[i]] * 0.5) * (1.0 if lr == 0 else -1.0))
				cur[lr] += front[row[i]] + GameData.BAND_GAP
		else:
			var x := -_row_width(row, front) * 0.5
			for b: int in row:
				goals.append(gc + across * (x + front[b] * 0.5))
				x += front[b] + GameData.BAND_GAP
		for i in row.size():
			var band: Band = side.bands[row[i]]
			band.goal = goals[i].clamp(lo, hi) if bs.size() > 1 else goals[i]
			band.goal_facing = f
			band.point = c


static func _row_width(row: Array, front: Dictionary) -> float:
	var w := 0.0
	for b: int in row:
		w += front[b]
	return w + GameData.BAND_GAP * maxi(row.size() - 1, 0)


## `list` as a wedge turned along `f`: one unit at `c` (the point), each rank behind it one wider (`file` apart, `row`
## behind), the last rank centred. Returns how far it reaches behind `c`.
static func _wedge(list: Array, c: Vector2, f: Vector2, sh: Dictionary) -> float:
	var across := f.orthogonal()
	var i := 0
	var rank := 0
	while i < list.size():
		var count := mini(rank + 1, list.size() - i)
		for j in count:
			list[i + j].slot = c + across * (j - (count - 1) / 2.0) * sh.file - f * rank * sh.row
		i += count
		rank += 1
	return (rank - 1) * sh.row


## A formation centred inside the walls keeps its slots inside them: a slot beyond a wall would send its unit out
## through a gate its side may pass (and round the outside) instead of to the wall's inner face.
static func _keep_inside(sim: BattleSim, list: Array, c: Vector2) -> void:
	if not sim.inner.has_point(c):
		return
	var room := sim.inner.grow(-BattleSim.PLACE_EDGE)
	for u: SimUnit in list:
		u.slot = u.slot.clamp(room.position, room.end)


## The slots of the loose men `list` of `band` that lie in a house or a wall go to the nearest free spots, as at deployment
## (BattleSim._deploy_spots): their men stood pressed against the wall. Found once for a block (its goal, facing, width and number of
## men), kept in `band.spots`.
static func _off_houses(sim: BattleSim, side: int, band: Band, list: Array) -> void:
	var g := sim.nav_for(side)
	if g == null:
		return
	var want := PackedVector2Array()
	for u: SimUnit in list:
		want.append(u.slot)
	if band.spots_of != want:
		band.spots_of = want
		band.spots = want
		if Array(want).any(func(p: Vector2) -> bool: return g.is_blocked(p)):
			band.spots = sim._deploy_spots(want, sim.inner.grow(-BattleSim.PLACE_EDGE) if sim.inner.has_point(band.goal) else sim.arena, Rect2(), { })
	for i in list.size():
		list[i].slot = band.spots[i]


## Living units of `side` in band `b`, in id order.
static func _members(sim: BattleSim, side: int, b: int) -> Array[int]:
	var out: Array[int] = []
	for u: SimUnit in sim.sides[side].bands[b].men:
		if not u.dead:
			out.append(u.id)
	return out


## One block centred on `c` (its first rank's middle), turned along `f`, `w` units per rank (0 = rank_width(n)).
static func _block(list: Array, c: Vector2, f: Vector2, w := 0) -> void:
	var across := f.orthogonal()
	var rw := w if w > 0 else rank_width(list.size())
	var sh := _shape(list)
	for i in list.size():
		var rank := floori(i / float(rw))
		var count := mini(rw, list.size() - rank * rw)
		list[i].slot = c + across * ((i % rw) - (count - 1) / 2.0) * sh.file - f * rank * sh.row


## The shape the units of one class block stand in (all of them share their band's): its file and row spacing.
static func _shape(list: Array) -> Dictionary:
	return spacing_of(list[0].shape, list[0].key) if not list.is_empty() else GameData.SHAPES.line
