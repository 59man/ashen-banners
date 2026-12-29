extends RefCounted
## Formation shapes (phase 3 Task 4): line, shield wall, loose; phase 4 Task 6: hollow square, ring, wedge. Spacing,
## speed, the damage rules, orders on bands, the keys, the command bar plates and the help text.

var tree: SceneTree
var vp: SubViewport


func needs_tree() -> bool:
	return true


func setup() -> void:
	Controls.ensure()
	vp = SubViewport.new()
	vp.size = Vector2i(1280, 800)
	tree.root.add_child(vp)


func teardown() -> void:
	vp.free()


func side(controller: String, units: Dictionary, at: Vector2) -> Dictionary:
	return { faction = "humans", controller = controller, hero = "", units = units, at = at }


func army(spears: int, archers := 0) -> BattleSim:
	var st := BattleSetup.new()
	st.seed = 5
	st.sides.append(side("human", { spearman = spears, archer = archers }, Vector2(60, 50)))
	st.sides.append(side("ai", { }, Vector2(150, 50)))
	return BattleSim.new(st)


## Hold every unit of `ids` at (60, 50) facing +x, `width` to a rank.
func hold(s: BattleSim, ids: Array[int], width := 10) -> void:
	s.order_units(0, ids, BattleSim.Order.HOLD, Vector2(60, 50), Vector2.RIGHT, width)
	s._orders_phase()


## Width (across the facing, y) and depth (x) of the slots of `ids`.
func extent(s: BattleSim, ids: Array[int]) -> Vector2:
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for id in ids:
		lo = lo.min(s.units[id].slot)
		hi = hi.max(s.units[id].slot)
	return Vector2(hi.y - lo.y, hi.x - lo.x)


func speed_of(s: BattleSim, u: SimUnit) -> float:
	s._build_grids()
	s._think(u)
	return s._speed[u.id]


func unit(key: String, shape := "line") -> SimUnit:
	var u := SimUnit.from_data(key, 0, Vector2.ZERO, 0)
	u.shape = shape
	return u


## Owner note 109: four formations; a shield for the wall, a long weapon for the spear wall, a horse for the wedge.
func test_who_takes_which_shape() -> void:
	T.eq(GameData.SHAPES.keys(), ["line", "wall", "spears", "wedge"], "the key order (F5 to F8)")
	for r: Array in [
		["spearman", ["line", "wall", "spears"]],
		["swordsman", ["line", "wall"]],
		["halberdier", ["line", "spears"]],
		["pikeman", ["line", "spears"]],
		["recruit", ["line"]],
		["archer", ["line"]],
		["knight", ["line", "wedge"]],
	]:
		T.eq(GameData.SHAPES.keys().filter(func(k: String) -> bool: return GameData.takes_shape(r[0], k)), r[1], r[0])
	for u: String in GameData.UNITS:
		for k: String in GameData.UNITS[u].get("forms", []):
			T.ok(GameData.SHAPES.has(k), "%s: %s is a shape" % [u, k])


func test_a_wall_stands_narrower_and_shallower_than_a_line() -> void:
	var s := army(40)
	var ids := s.group_ids(0, "inf")
	hold(s, ids)
	var line := extent(s, ids)
	T.near(line.x, 9 * GameData.SHAPES.line.file, 0.01, "line width: 10 files")
	T.near(line.y, 3 * GameData.SHAPES.line.row, 0.01, "line depth: 4 ranks")
	s.set_shape(0, ids, "wall")
	s._orders_phase()
	var wall := extent(s, ids)
	T.near(wall.x, 9 * GameData.SHAPES.wall.file, 0.01, "wall width")
	T.near(wall.y, 3 * GameData.SHAPES.wall.row, 0.01, "wall depth")
	T.ok(wall.x < line.x and wall.y < line.y, "narrower and shallower")


func test_a_wall_walks_at_six_tenths() -> void:
	var s := army(12)
	var ids := s.group_ids(0, "inf")
	hold(s, ids)
	var u := s.units[ids[0]]
	var base := speed_of(s, u)
	s.set_shape(0, ids, "wall")
	T.near(speed_of(s, u), base * GameData.SHAPES.wall.speed, 0.0001, "walking speed x0.6")
	s.set_shape(0, ids, "line")
	T.near(speed_of(s, u), base, 0.0001, "line: normal again")


func test_an_archer_in_the_selection_stays_in_line() -> void:
	var s := army(12, 6)
	var all := s.group_ids(0, "all")
	hold(s, all)
	s.set_shape(0, all, "wall")
	for id in all:
		var u := s.units[id]
		T.eq(u.shape, "wall" if u.cls == "inf" else "line", "%s of class %s" % [u.key, u.cls])
	T.eq(s.shape_of(0, "inf"), "wall", "the spearmen are in a wall")
	T.eq(s.shape_of(0, "rng"), "line", "the archers are in a line")
	T.eq(s.shape_of(0, "all"), "", "a mixed group has no one shape")
	T.eq(s.shape_of(0, "cav"), "", "no cavalry: no shape")


func test_a_wall_takes_half_an_arrow() -> void:
	var a := unit("archer")
	var t := unit("spearman")
	var line := Combat.damage(a, t)
	t.shape = "wall"
	T.near(Combat.damage(a, t), line * GameData.SHAPES.wall.ranged_in, 0.0001, "x0.5")


## A charge multiplier `c` (after the shapes) as Combat.damage applies it: its extra is scaled by the battle pace.
func charged(c: float) -> float:
	return 1.0 + (c - 1.0) * GameData.BATTLE_PACE * GameData.CHARGE_MIGHT


## `t` at the origin facing +x, `a` hits it from `from`, having run. (Not a Spearman: it has `brace`, so a charge into its front never lands.)
func charge_into(t: SimUnit, from: Vector2, charge := 2.6) -> float:
	var a := unit("charger")
	a.charge = charge
	a.run = 10.0
	a.pos = from
	t.facing = Vector2.RIGHT
	t.run = 2.0 # moving: infantry that stands still would brace
	var side := Combat.hit_side(a, t)
	T.ok(Combat.charge_applies(a, t, side), "the charge lands")
	return Combat.damage(a, t, side)


func test_a_wall_halves_the_charge_bonus_from_the_front_only() -> void:
	var line := unit("recruit")
	var wall := unit("recruit", "wall")
	var front := Vector2(2, 0)
	var flank := Vector2(0, 2)
	var rear := Vector2(-2, 0)
	var base := Combat.hit_multiplier(unit("charger"), line) # same for both
	var dmg: float = unit("charger").dmg
	T.near(charge_into(line, front), dmg * base * charged(2.6), 0.0001, "line, front: x2.6")
	T.near(charge_into(wall, front), dmg * base * charged(1.3) * GameData.SHAPES.wall.melee_in, 0.0001, "wall, front: x1.3")
	T.near(charge_into(wall, flank), charge_into(line, flank), 0.0001, "wall, flank: unprotected")
	T.near(charge_into(wall, rear), charge_into(line, rear), 0.0001, "wall, rear: unprotected")
	T.near(charge_into(wall, front, 1.4), dmg * base * GameData.SHAPES.wall.melee_in, 0.0001, "never below x1: max(1, c x 0.5)")


func test_a_wall_takes_and_gives_less_in_melee() -> void:
	var line := unit("swordsman")
	var wall := unit("swordsman", "wall")
	var a := unit("swarm")
	for t: SimUnit in [line, wall]:
		t.facing = Vector2.RIGHT
	a.pos = Vector2(1, 0)
	var sh: Dictionary = GameData.SHAPES.wall
	T.near(Combat.damage(wall, a), Combat.damage(line, a) * sh.dmg_out, 0.0001, "gives less")
	T.near(Combat.damage(a, wall), Combat.damage(a, line) * sh.melee_in, 0.0001, "takes less in front")
	a.pos = Vector2(-1, 0)
	T.near(Combat.damage(a, wall), Combat.damage(a, line), 0.0001, "and nothing less from behind")


func test_who_runs_onto_a_spear_wall_is_run_through() -> void:
	var lost := {}
	for shape: String in ["line", "spears"]:
		var s := army(1)
		var t := s.units[s.group_ids(0, "inf")[0]]
		var r := s.spawn("charger", 1, t.pos + Vector2(2, 0))
		t.shape = shape
		t.facing = Vector2.RIGHT
		t.rank_face = Vector2.RIGHT
		r.run = 20.0
		var was := r.hp
		s._hit(r, t)
		var first := was - r.hp
		s._hit(r, t) # stopped: no run any more
		T.near(was - r.hp, first, 0.0001, shape + ": only who comes running")
		lost[shape] = first
	T.eq(lost.line, 0.0, "a line has only its own blows")
	T.ok(lost.spears > 0.0, "the points take him")


func test_the_shape_reaches_the_hit_through_the_sim() -> void:
	var st := BattleSetup.new()
	st.seed = 3
	st.sides.append(side("human", { spearman = 1, archer = 1 }, Vector2(40, 50)))
	st.sides.append(side("ai", { }, Vector2(150, 50)))
	var s := BattleSim.new(st)
	var sp: SimUnit
	var ar: SimUnit
	for u in s.units:
		if u.key == "spearman":
			sp = u
		elif u.key == "archer":
			ar = u
	sp.pos = Vector2(40, 50)
	ar.pos = Vector2(60, 50)
	sp.hp = 1000.0
	sp.max_hp = 1000.0
	sp.shape = "wall"
	var plain := 0.0
	ar.cooldown = 0.0
	var before := sp.hp
	s._hit(ar, sp)
	var walled := before - sp.hp
	sp.shape = "line"
	before = sp.hp
	s._hit(ar, sp)
	plain = before - sp.hp
	T.near(walled, plain * 0.5, 0.0001, "the sim's hit applies the wall's half")


func test_a_charge_order_after_a_wall_puts_the_band_back_in_line() -> void:
	var s := army(12)
	var ids := s.group_ids(0, "inf")
	hold(s, ids)
	s.set_shape(0, ids, "wall")
	T.eq(s.shape_of(0, "inf"), "wall", "set")
	s.order_units(0, ids, BattleSim.Order.CHARGE)
	T.eq(s.shape_of(0, "inf"), "line", "charge: line")
	hold(s, ids)
	s.set_shape(0, ids, "loose")
	s.order_units(0, ids, BattleSim.Order.FOLLOW)
	T.eq(s.shape_of(0, "inf"), "line", "follow: line")
	hold(s, ids)
	s.set_shape(0, ids, "wall")
	s.halt_units(0, ids)
	T.eq(s.shape_of(0, "inf"), "line", "halt: line")


func test_a_new_hold_keeps_the_shape() -> void:
	var s := army(12, 6)
	var all := s.group_ids(0, "all")
	hold(s, all)
	s.set_shape(0, all, "wall")
	var inf := s.group_ids(0, "inf")
	s.order_units(0, inf, BattleSim.Order.HOLD, Vector2(90, 30), Vector2.LEFT, 6) # a reposition
	T.eq(s.shape_of(0, "inf"), "wall", "moved: still a wall")
	s.order_units(0, all, BattleSim.Order.HOLD, Vector2(70, 60), Vector2.RIGHT) # the whole army, mixed classes
	T.eq(s.shape_of(0, "inf"), "wall", "the army moved: the spearmen are still a wall")
	T.eq(s.shape_of(0, "rng"), "line", "and the archers still a line")
	s.set_shape(0, s.group_ids(0, "inf"), "spears")
	s.order_units(0, inf, BattleSim.Order.HOLD, Vector2(50, 50), Vector2.RIGHT)
	T.eq(s.shape_of(0, "inf"), "spears", "a spear wall is kept too")


## Phase E Task 2: a band is a regiment and a Hold merges nothing: two regiments of different shapes keep them.
func test_a_hold_given_to_bands_of_different_shapes_keeps_each() -> void:
	var s := army(120)
	var ids := s.group_ids(0, "inf")
	hold(s, ids)
	var wall: Array[int] = s.band_ids(0, ids[0])
	T.eq(wall.size(), 60, "two regiments of 60")
	s.set_shape(0, wall, "wall")
	T.eq(s.shape_of(0, "inf"), "", "a wall and a line")
	s.order_units(0, ids, BattleSim.Order.HOLD, Vector2(70, 50), Vector2.RIGHT)
	T.eq(s.shape_of(0, "inf"), "", "one Hold for both: each keeps its own")
	T.eq(s.units[wall[0]].shape, "wall", "the wall stays a wall")


func test_the_deployment_line_keeps_the_shape() -> void:
	var s := army(12)
	var ids := s.group_ids(0, "inf")
	hold(s, ids)
	s.set_shape(0, ids, "wall")
	var z := s.deploy_zone(0)
	T.ok(s.deploy_line(0, ids, z.get_center() + Vector2(0, -6), z.get_center() + Vector2(0, 6)), "placed")
	T.eq(s.shape_of(0, "inf"), "wall", "deployed again: still a wall")


## Phase E Task 2: a shape given to part of a band reaches the whole band (a regiment is never split).
func test_a_shape_on_part_of_a_band_shapes_all_of_it() -> void:
	var s := army(12)
	var ids := s.group_ids(0, "inf")
	s.order_units(0, ids, BattleSim.Order.HOLD, Vector2(70, 40), Vector2(0, -1), 6)
	var old: int = s.units[ids[0]].band
	var next: int = s.sides[0].next_band
	var before: Band = s.sides[0].bands[old].copy()
	s.set_shape(0, ids.slice(0, 6), "wall")
	T.eq(s.sides[0].next_band, next, "no new band")
	for id in ids:
		T.eq(s.units[id].band, old, "unit %d stays in its band" % id)
		T.eq(s.units[id].shape, "wall", "unit %d stands in the wall" % id)
	var b: Band = s.sides[0].bands[old]
	T.eq(b.order, BattleSim.Order.HOLD, "order kept")
	T.eq(b.goal, before.goal, "goal kept")
	T.eq(b.goal_facing, before.goal_facing, "facing kept")
	T.eq(b.width, before.width, "width kept")
	T.eq(s.shape_of(0, "inf"), "wall", "the group is one wall")


func test_a_whole_band_changes_in_place_and_a_routed_member_stays_in_it() -> void:
	var s := army(12)
	var ids := s.group_ids(0, "inf")
	hold(s, ids)
	var band: int = s.units[ids[0]].band
	var next: int = s.sides[0].next_band
	s.units[ids[0]].routed = true # a routed unit ignores the order and stays in its band
	s.set_shape(0, ids, "wall")
	T.eq(s.sides[0].next_band, next, "no new band: every unit still under orders was selected")
	T.eq(s.sides[0].bands[band].shape, "wall", "the band is a wall")
	T.eq(s.units[ids[0]].band, band, "the routed unit is still in its band")
	# part of the band selected, the routed one with them: the whole band changes, nobody moves (phase E Task 2)
	var s2 := army(12)
	var ids2 := s2.group_ids(0, "inf")
	hold(s2, ids2)
	var band2: int = s2.units[ids2[0]].band
	var next2: int = s2.sides[0].next_band
	s2.units[ids2[0]].routed = true
	s2.set_shape(0, ids2.slice(0, 6), "wall")
	T.eq(s2.units[ids2[0]].band, band2, "routed and selected: not moved")
	T.eq(s2.sides[0].next_band, next2, "no new band")
	T.eq(s2.units[ids2[11]].shape, "wall", "an unselected man of the band takes the wall too")


func test_a_routed_unit_drops_the_shape_and_takes_it_again_when_it_rallies() -> void:
	var s := army(12)
	var ids := s.group_ids(0, "inf")
	hold(s, ids)
	s.set_shape(0, ids, "wall")
	var u := s.units[ids[0]]
	var band: int = u.band
	var wall_speed := speed_of(s, u)
	s._rout(u)
	T.eq(u.shape, "line", "a routed unit is in no shape")
	T.eq(u.band, band, "it stays in its band")
	T.near(s._speed[u.id], wall_speed / GameData.SHAPES.wall.speed, 0.0001, "it runs at the line's speed")
	var a := unit("archer")
	T.near(Combat.damage(a, u), Combat.damage(a, unit("spearman")), 0.0001, "an arrow does full damage to it")
	s.set_shape(0, ids, "loose") # the order changes the band; the runner stays out of it
	T.eq(u.shape, "line", "a shape order does not put it back in a shape")
	s.set_shape(0, ids, "wall")
	u.routed = false # rallied: the next think puts it back in its band's shape
	s._think(u)
	T.eq(u.shape, "wall", "rallied: back in the wall")
	T.near(s._speed[u.id], wall_speed, 0.0001, "at the wall's speed again")


func test_a_shape_on_a_band_that_does_not_hold_halts_it_first() -> void:
	var s := army(12)
	var ids := s.group_ids(0, "inf") # new units are in a FOLLOW band
	T.eq(s.order_of(0, "inf"), BattleSim.Order.FOLLOW, "following")
	s.set_shape(0, ids, "wall")
	T.eq(s.order_of(0, "inf"), BattleSim.Order.HOLD, "holds where it stands")
	T.eq(s.shape_of(0, "inf"), "wall", "as a wall")


func test_nothing_happens_for_an_unknown_shape_an_empty_or_a_dead_selection() -> void:
	var s := army(12)
	var ids := s.group_ids(0, "inf")
	hold(s, ids)
	var bands := T.bands_of(s.sides[0])
	var next: int = s.sides[0].next_band
	s.set_shape(0, ids, "phalanx")
	s.set_shape(0, [] as Array[int], "wall")
	for id in ids:
		s.units[id].dead = true
	s.set_shape(0, ids, "wall")
	T.eq(bands[bands.keys()[0]].size(), 52, "every entry is looked at")
	T.eq(T.bands_of(s.sides[0]), bands, "bands unchanged")
	T.eq(s.sides[0].next_band, next, "no band made")
	for id in ids:
		T.eq(s.units[id].shape, "line", "still line")


func test_the_shape_keys_are_keyboard_only() -> void:
	var keys := [KEY_F5, KEY_F6, KEY_F7, KEY_F8]
	var i := 0
	for k: String in GameData.SHAPES:
		var a := "shape_" + k
		T.ok(InputMap.has_action(a), a + " exists")
		var evs := InputMap.action_get_events(a)
		T.eq(evs.size(), 1, a + " has one event")
		T.ok(evs[0] is InputEventKey, a + " is a key, no gamepad event")
		T.eq((evs[0] as InputEventKey).physical_keycode, keys[i], a + " key")
		i += 1


func _press(key: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = key
		e.keycode = key
		e.pressed = down
		vp.push_input(e, true)


func _battle() -> Battle:
	var b: Battle = load("res://game/battle.tscn").instantiate()
	vp.add_child(b)
	var st := Presets.make("skirmish", 1)
	st.sides[0].units = { spearman = 10, hunter = 5, squire = 5 } # a troop that takes both walls
	b.start(st)
	b._deploy_done()
	return b


func test_f5_to_f8_set_the_shape_of_the_selection() -> void:
	var b := _battle()
	b.select_group("inf")
	b.order(BattleSim.Order.HOLD, b.sim.units[b.selection[0]].pos)
	_press(KEY_F6)
	T.eq(b.sim.shape_of(0, "inf"), "wall", "F6: shield wall")
	_press(KEY_F7)
	T.eq(b.sim.shape_of(0, "inf"), "spears", "F7: spear wall")
	_press(KEY_F8)
	T.eq(b.sim.shape_of(0, "inf"), "line", "F8: a wedge is for riders")
	_press(KEY_F5)
	T.eq(b.sim.shape_of(0, "inf"), "line", "F5: line")
	T.eq(b.sim.order_of(0, "inf"), BattleSim.Order.HOLD, "still holding")


func test_the_help_names_the_shapes_with_their_numbers() -> void:
	var pages := BattleHud.help_pages()
	var page := ""
	var table := ""
	for p in pages:
		if p.begins_with("FIELD RULES (continued)"):
			page = p
		elif p.begins_with("FORMATIONS"):
			table = p
	T.ok(page.contains("SHAPES"), "a SHAPES paragraph on the field rules page")
	for k: String in GameData.SHAPES:
		T.ok(page.contains(GameData.SHAPES[k].name), "names " + k)
	var sh: Dictionary = GameData.SHAPES
	for k: String in ["wall", "spears", "wedge"]:
		T.ok(page.contains(CommandBar.shape_effect(k).get_slice(": ", 1)), k + ": its numbers")
		T.ok(page.contains(sh[k].who), k + ": who takes it")
	T.ok(not table.contains("A Hold order"), "a Hold does not reset the shape")
	T.ok(
		table.contains("a new") and table.contains("Hold order")
		and table.contains("keeps its shape"),
		"the Hold rule",
	)
	for k: String in GameData.SHAPES: # the Formations page names the key the action is bound to
		var ev := InputMap.action_get_events(Controls.shape_action(k))[0] as InputEventKey
		T.ok(
			table.contains("%s: %s" % [sh[k].name, OS.get_keycode_string(ev.physical_keycode)]),
			"key of " + k,
		)


## A band of `units` (spearman, archer, charger counts) for side 0, every unit held at (100, 60) facing +x in `shape`,
## slots laid out.
func shaped(units: Dictionary, shape: String) -> BattleSim:
	var st := BattleSetup.new()
	st.seed = 5
	st.sides.append(side("human", units, Vector2(100, 60)))
	st.sides.append(side("ai", { }, Vector2(250, 60)))
	var s := BattleSim.new(st)
	var all := s.group_ids(0, "all")
	s.order_units(0, all, BattleSim.Order.HOLD, Vector2(100, 60), Vector2.RIGHT)
	s.set_shape(0, all, shape)
	s._orders_phase()
	return s


## Every slot of side 0 is finite and at least `gap` m from every other.
func check_slots(s: BattleSim, what: String, gap := 1.0) -> void:
	var ids := s.group_ids(0, "all")
	for i in ids.size():
		var a := s.units[ids[i]]
		T.ok(a.slot.is_finite(), "%s: unit %d slot is a number" % [what, a.id])
		for j in range(i + 1, ids.size()):
			var d := a.slot.distance_to(s.units[ids[j]].slot)
			if d < gap:
				T.ok(false, "%s: slots of %d and %d are %.2f m apart" % [what, a.id, ids[j], d])
				return


func test_a_wedge_stands_point_first() -> void:
	var s := shaped({ charger = 30 }, "wedge") # one regiment
	var ids := s.group_ids(0, "cav")
	var front := -INF
	var ahead: Array[int] = []
	for id in ids:
		front = maxf(front, s.units[id].slot.x)
	for id in ids:
		if s.units[id].slot.x > front - 0.01:
			ahead.append(id)
	T.eq(ahead.size(), 1, "one man at the point")
	T.ok(s.units[ahead[0]].slot.distance_to(Vector2(100, 60)) < 0.01, "the point stands at the hold point")
	var w := extent(s, ids)
	T.ok(w.y > 10.0 and w.x > 10.0, "a triangle, not a file: %s" % w)
	var near_point := 0 # the first 3 m behind the point hold few men; the wide back many
	for id in ids:
		near_point += 1 if s.units[id].slot.x > front - 3.0 else 0
	T.ok(near_point <= 6, "narrow at the point: %d" % near_point)


func test_small_wedges() -> void:
	for n in range(1, 8):
		check_slots(shaped({ charger = n }, "wedge"), "wedge of %d" % n)
	var mixed := shaped({ spearman = 5, archer = 3, charger = 4 }, "wedge")
	check_slots(mixed, "mixed")
	for id in mixed.group_ids(0, "all"):
		T.eq(mixed.units[id].shape, "wedge" if mixed.units[id].cls == "cav" else "line", mixed.units[id].key)


func test_a_wedge_charges_harder_and_takes_more_in_the_flank() -> void:
	var wedge: Dictionary = GameData.SHAPES.wedge
	var t := unit("swarm")
	t.facing = Vector2.RIGHT
	t.run = 2.0
	var hit := func(a: SimUnit, from: Vector2) -> float:
		a.pos = from
		return Combat.damage(a, t)
	var line := unit("charger")
	line.run = 10.0
	var wedged := unit("charger", "wedge")
	wedged.run = 10.0
	T.near(
		hit.call(wedged, Vector2(2, 0)),
		hit.call(line, Vector2(2, 0)) / charged(line.charge) * charged(line.charge * wedge.charge_out),
		0.0001,
		"charge multiplier x1.25",
	)
	wedged.run = 0.0
	line.run = 0.0
	T.near(
		hit.call(wedged, Vector2(2, 0)),
		hit.call(line, Vector2(2, 0)),
		0.0001,
		"no charge: no bonus",
	)
	var a := unit("swarm")
	var flat := unit("spearman")
	flat.facing = Vector2.RIGHT
	var wt := unit("spearman", "wedge")
	wt.facing = Vector2.RIGHT
	for from: Vector2 in [Vector2(2, 0), Vector2(0, 2), Vector2(-2, 0)]:
		a.pos = from
		var m: float = wedge.flank_taken if Combat.hit_side(a, wt) == Combat.FLANK else 1.0
		T.near(
			Combat.damage(a, wt),
			Combat.damage(a, flat) * m,
			0.0001,
			"hit from %s on a wedge x%.1f" % [from, m],
		)


func test_a_wedge_keeps_its_shape_in_a_charge_a_spear_wall_does_not() -> void:
	var s := shaped({ spearman = 6, charger = 6 }, "wedge")
	var cav := s.group_ids(0, "cav")
	s.order_units(0, cav, BattleSim.Order.CHARGE)
	T.eq(s.shape_of(0, "cav"), "wedge", "the riders charge in a wedge")
	s.order_units(0, cav, BattleSim.Order.FOLLOW)
	T.eq(s.shape_of(0, "cav"), "line", "follow: line")
	var sq := shaped({ spearman = 8 }, "spears")
	sq.order_units(0, sq.group_ids(0, "inf"), BattleSim.Order.CHARGE)
	T.eq(sq.shape_of(0, "inf"), "line", "a spear wall breaks up in a charge")


func test_a_spear_wall_walks_slower() -> void:
	var s := army(12)
	var ids := s.group_ids(0, "inf")
	hold(s, ids)
	var base := speed_of(s, s.units[ids[0]])
	s.set_shape(0, ids, "spears")
	T.near(speed_of(s, s.units[ids[0]]), base * GameData.SHAPES.spears.speed, 0.0001, "speed")


func test_the_command_bar_has_a_plate_per_shape() -> void:
	var bar := CommandBar.new()
	vp.add_child(bar)
	for k: String in GameData.SHAPES:
		var p := bar.plate(Controls.shape_action(k))
		T.ok(p != null, k + " has a plate")
		T.ok(
			InkIcons.has("shape_" + k) and "shape_" + k in InkIcons.ORDERS,
			k + " has an order icon",
		)
		T.ok(p.tooltip_text.begins_with(GameData.SHAPES[k].name), k + " plate tooltip names it")
	bar.free()
