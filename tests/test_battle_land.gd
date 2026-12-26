extends RefCounted
## BattleLand: the height of a battlefield, and what stands on it.

const Check := preload("res://tests/battlefield_check.gd")
var tree: SceneTree


func needs_tree() -> bool:
	return true


func _sim(ground: String, seed: int) -> BattleSim:
	return BattleSim.new(Check.field(ground, seed, 600))


func test_same_seed_same_land_and_every_form_comes_up() -> void:
	var a := _sim("hills", 4).land
	var b := _sim("hills", 4).land
	var c := _sim("hills", 5).land
	var other := false
	for i in 40:
		var p := a.arena.position + a.arena.size * Vector2(fmod(i * 0.37, 1.0), fmod(i * 0.61, 1.0))
		T.eq(a.at(p), b.at(p), "same seed at %s" % p)
		other = other or absf(a.at(p) - c.at(p)) > 0.5
	T.ok(other, "another seed, another land")
	var forms := { }
	for s in 30:
		forms[BattleLand.new(s, { }, Rect2(0, 0, 10, 10), [] as Array[Dictionary], Rect2(), [] as Array[Dictionary]).form] = true
	T.eq(forms.size(), BattleLand.FORMS.size(), "every form")


func test_heights_are_sane_on_every_ground() -> void:
	for ground: String in CampaignData.GROUND:
		for s in 4:
			var sim := _sim(ground, s)
			var l := sim.land
			var top := 0.0
			var steepest := 0.0
			for x in range(0, int(l.arena.size.x), 7):
				for y in range(0, int(l.arena.size.y), 7):
					var p := l.arena.position + Vector2(x, y)
					T.ok(l.at(p) >= 0.0, "%s %d: never below 0" % [ground, s])
					top = maxf(top, l.at(p))
					if sim.nav == null or not [Vector2(5, 0), Vector2(-5, 0), Vector2(0, 5), Vector2(0, -5)].any(func(o: Vector2) -> bool: return sim.nav.is_blocked(p + o)): # nobody walks on a pass's sides
						steepest = maxf(steepest, l.slope(p).length())
			T.ok(top > 1.0, "%s %d: not flat (%.1f m)" % [ground, s, top])
			T.ok(steepest < 0.95, "%s %d: nothing too steep to walk (%.2f)" % [ground, s, steepest])


func test_flat_by_water_in_a_marsh_and_round_a_town() -> void:
	var river := _sim("river", 2)
	for y in range(0, int(river.arena.size.y), 10):
		T.eq(river.land.at(Vector2(river.river.get_center().x, y)), 0.0, "in the river, y %d" % y)
	for f in _sim("marsh", 2).terrain:
		if f.kind == "marsh":
			T.near(_sim("marsh", 2).land.at(f.pos), 0.0, 0.01, "in the marsh at %s" % f.pos)
			break
	var town := BattleSim.new(Presets.built([{ faction = "humans", controller = "ai", units = { spearman = 100 } }, { faction = "dead", controller = "ai", units = { swarm = 60 } }] as Array[Dictionary], "siege", { wall = 1 }, 3))
	for b: Dictionary in town.blocks:
		for p in [b.rect.position, b.rect.end, b.rect.get_center()]:
			T.eq(town.land.at(p), 0.0, "a %s at %s" % [b.piece, p])


## The drawn corners are the heights the men stand at, and a pick through the lens lands on the same spot.
func test_mesh_and_picks_agree_with_the_heights() -> void:
	var sim := _sim("hills", 6)
	var view := BattleView.new()
	tree.root.add_child(view)
	view.setup(sim, [Color.BLUE, Color.RED] as Array[Color])
	var verts: PackedVector3Array = view.ground.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var worst := 0.0
	for i in range(0, verts.size(), 13):
		worst = maxf(worst, absf(verts[i].y - view.land_height_at(Vector2(verts[i].x, verts[i].z))))
	T.ok(worst < 0.01, "mesh against heights: %.3f m" % worst)
	var rig := CameraRig.new()
	tree.root.add_child(rig)
	rig.bounds = sim.arena
	rig.height_at = view.land_height_at
	var picks := 0
	for d in [20.0, 60.0]:
		rig.distance = d
		for k in 5:
			rig.focus = sim.arena.position + sim.arena.size * Vector2(0.2 + 0.15 * k, 0.5)
			T.ok(rig.centre_point().distance_to(rig.focus) < 0.2, "the middle of the picture is the focus")
			for off in [Vector2(6, 4), Vector2(-7, 3), Vector2(2, -6)]:
				var p: Vector2 = rig.focus + off
				var at := Vector3(p.x, view.land_height_at(p), p.y)
				var got: Vector2 = rig.ground_point(rig.camera.unproject_position(at))
				if got.distance_to(p) > 0.3: # only a crest in front of it may hide it
					var eye: Vector3 = rig.camera.global_position
					T.ok(Vector2(eye.x, eye.z).distance_to(got) < Vector2(eye.x, eye.z).distance_to(p), "a miss is nearer: %s for %s" % [got, p])
				else:
					picks += 1
	T.ok(picks >= 25, "picks land where they point (%d of 30)" % picks)
	rig.free()
	view.free()


## The rules read the height (GameData.SLOPE): slower uphill, faster downhill, a shooter over the foe reaches farther.
func test_slopes_change_pace_and_reach() -> void:
	var side := { faction = "humans", controller = "ai", units = { spearman = 30, archer = 30 } }
	var sim := BattleSim.new(Presets.built([side, side.duplicate(true)] as Array[Dictionary], "hills", { }, 3))
	var u: SimUnit = sim.units.filter(func(x: SimUnit) -> bool: return x.ranged and x.cls == "rng")[0]
	var best := Vector2.ZERO
	var steep := 0.0
	for x in range(20, int(sim.arena.size.x) - 20, 6):
		for y in range(20, int(sim.arena.size.y) - 20, 6):
			var p := Vector2(x, y)
			if sim.terrain_at(p) == "" and sim.land.slope(p).length() > steep:
				steep = sim.land.slope(p).length()
				best = p
	u.target = null
	u.facing = sim.land.slope(best).normalized()
	sim._teleport(u, best)
	T.ok(u.grade > 0.05, "it faces uphill (%.2f)" % u.grade)
	var up: float = sim._speed[u.id]
	u.facing = -u.facing
	sim._teleport(u, best)
	var down: float = sim._speed[u.id]
	T.ok(up < u.speed and down > u.speed, "%.2f uphill, %.2f level, %.2f down" % [up, u.speed, down])
	u.target = sim.units.filter(func(x: SimUnit) -> bool: return x.side != u.side)[0]
	u.target.high = u.high - GameData.SLOPE.drop
	sim._set_mods(u)
	T.near(sim._reach[u.id], u.reach * (1.0 + GameData.SLOPE.range), 0.01, "the full reach over a foe far below")
	u.target.high = u.high + 1.0
	sim._set_mods(u)
	T.near(sim._reach[u.id], u.reach, 0.01, "none against a higher one")


## A pass is narrow in the middle, open where the armies form up, and its sides are steep and closed to everyone.
func test_a_mountain_pass_leads_between_two_closed_sides() -> void:
	for s in 6:
		var st := Check.field("mountain_pass", s, 600)
		var sim := BattleSim.new(st)
		var mid := 0.0
		for y in range(0, int(sim.arena.size.y), 2):
			var p := Vector2(sim.arena.get_center().x, y + 1.0)
			if not sim.nav.is_blocked(p):
				mid += 2.0
		T.ok(mid > sim.arena.size.y * 0.2 and mid < sim.arena.size.y * 0.6, "seed %d: %.0f of %.0f m open in the middle" % [s, mid, sim.arena.size.y])
		T.ok(sim.land.at(Vector2(sim.arena.get_center().x, 1.0)) > 15.0, "seed %d: high sides" % s)
		for z in st.start_zones():
			T.ok(not st.blocks.any(func(b: Dictionary) -> bool: return b.rect.intersects(z)), "seed %d: free where the armies form up" % s)


## What lies round the field (road, town, mountains) changes nothing on it: the same heights, and the town and its plots are outside.
func test_the_land_beyond_does_not_reach_the_field() -> void:
	for ground: String in ["plain", "river", "mountain_pass"]:
		for dir in [Vector2.RIGHT, Vector2.UP, Vector2(-0.6, 0.8)]:
			var bare := Check.field(ground, 2, 600)
			for k in ["road", "town", "peaks"]:
				bare.land.erase(k)
			var st := Check.field(ground, 2, 600)
			st.land.merge({ road = true, peaks = [dir], town = { dir = dir, size = "city", kind = "humans" } }, true)
			var a := BattleSim.new(bare)
			var b := BattleSim.new(st)
			var same := true
			for y in range(0, int(a.arena.size.y), 9):
				for x in range(0, int(a.arena.size.x), 9):
					same = same and is_equal_approx(a.land.at(Vector2(x, y)), b.land.at(Vector2(x, y)))
			T.ok(same, "%s %s: the field's heights stay" % [ground, dir])
			var ways := FieldWays.new(b, 200.0)
			T.ok(not (ways.town.rect as Rect2).grow(20.0).intersects(b.arena), "%s %s: the town is outside" % [ground, dir])
			T.ok(ways.area.encloses(ways.town.rect), "%s %s: and on the drawn land" % [ground, dir])
			T.ok(b.land.at(ways.town.rect.get_center()) < 0.5, "%s %s: on level ground" % [ground, dir])
			T.ok(ways.road_at(ways.town.gate - Vector2(ways.town.side) * 6.0) > 0.5, "%s %s: the road leads to its gate" % [ground, dir])
			for c in b.crossings:
				if c.kind == "bridge":
					T.ok(ways.road_at(c.rect.get_center()) > 0.5, "the road goes over the bridge")
