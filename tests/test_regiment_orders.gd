extends RefCounted
## Phase E Task 8: regiment orders.


func test_line_slots_split() -> void:
	var men: Array[int] = [60, 30]
	var a := Vector2(0, 0)
	var b := Vector2(45, 0)
	var slots := Battle.line_slots(men, a, b)
	T.eq(slots.size(), 2, "one slot per regiment")
	T.eq(slots[0].width, 20, "the larger regiment takes two thirds of the line")
	T.eq(slots[1].width, 10, "the smaller one takes one third")
	T.near(slots[0].anchor.x, 15.0, 0.001, "first anchor x")
	T.near(slots[0].anchor.y, 0.0, 0.001, "first anchor y")
	T.near(slots[1].anchor.x, 37.5, 0.001, "second anchor x")
	T.near(slots[1].anchor.y, 0.0, 0.001, "second anchor y")
	var want := (b - a).orthogonal().normalized()
	T.near(slots[0].facing.x, want.x, 0.001, "first facing x")
	T.near(slots[0].facing.y, want.y, 0.001, "first facing y")
	T.near(slots[1].facing.x, want.x, 0.001, "second facing x")
	T.near(slots[1].facing.y, want.y, 0.001, "second facing y")


func test_line_slots_point() -> void:
	var men: Array[int] = [60, 4]
	var p := Vector2(3, 4)
	var slots := Battle.line_slots(men, p, p)
	T.eq(slots.size(), 2, "one slot per regiment")
	for s: Dictionary in slots:
		T.eq(s.anchor, p, "a point: every regiment at it")
		T.eq(s.width, 1, "one rank wide")
		T.eq(s.facing, Vector2.ZERO, "no facing")


func test_line_slots_empty() -> void:
	var men: Array[int] = []
	var slots := Battle.line_slots(men, Vector2(0, 0), Vector2(10, 0))
	T.eq(slots.size(), 0, "no regiments, no slots")


## Phase E Task 8: a person's shooting engine takes the structure they click as its mark until it falls.
func test_engine_aims_clicked_section() -> void:
	var st := BattleSetup.new()
	st.seed = 3
	st.sides = [
		{ faction = "humans", controller = "ai", hero = "", units = { mangonel = 1 }, at = Vector2.ZERO },
		{ faction = "dead", controller = "ai", hero = "", units = { }, at = Vector2.ZERO },
	]
	st.add_city(CityLayouts.TOWN, 1, 1, CampaignData.BUILDINGS.wall.gate_hp[1], 2)
	var s := BattleSim.new(st)
	var m: SimUnit = null
	for u in s.units:
		if u.key == "mangonel":
			m = u
			break
	T.ok(m != null, "a mangonel")
	var far: SimUnit = null # the standing section farthest from the mangonel: the default mark takes a tower first
	for w in s.sections:
		if not w.dead and (far == null or m.pos.distance_squared_to(w.pos) > m.pos.distance_squared_to(far.pos)):
			far = w
	T.ok(far != null, "a standing section")
	T.ok(s.aim(0, [m.id] as Array[int], far), "the engine takes the picked section")
	for i in 120:
		s.step()
	T.eq(m.target, far, "it aims at the picked section although towers stand")
	T.ok(not s.aim(0, [m.id] as Array[int], null), "a null mark changes nothing")
	T.ok(not s.aim(0, [m.id] as Array[int], m), "a unit of its own side changes nothing")
	far.hp = 0.0
	far.dead = true
	s.step()
	T.ok(m.target != far, "its mark is gone")
	T.eq(m.target.key, "tower", "back to the default mark, a tower")



## Phase E Task 8: no pad binding moved; the new controls are keyboard / mouse only.
func test_pad_bindings_unchanged() -> void:
	Controls.ensure()
	var want := {
		&"hold": JOY_BUTTON_RIGHT_SHOULDER,
		&"follow": JOY_BUTTON_LEFT_SHOULDER,
		&"pick": JOY_BUTTON_X,
		&"pick_add": JOY_BUTTON_Y,
		&"clear_pick": JOY_BUTTON_B,
		&"ability": JOY_BUTTON_A,
	}
	for action: StringName in want:
		var e := InputEventJoypadButton.new()
		e.button_index = want[action]
		T.ok(InputMap.action_has_event(action, e), "%s keeps its pad button" % action)
	for action: StringName in [&"run", &"show_range"]:
		for e in InputMap.action_get_events(action):
			T.ok(not (e is InputEventJoypadButton or e is InputEventJoypadMotion), "%s has no pad path yet" % action)


func _sixty(key: String) -> BattleSim:
	var st := Presets.built(
		[
			{ faction = "humans", controller = "human", units = { key: 60 } },
			{ faction = "dead", controller = "human", units = { swarm = 10 } },
		],
		"plain",
		{ },
		3,
	)
	st.terrain = []
	return BattleSim.new(st)


## Note 116: sent off along a drawn line of another width, a regiment waited up to 3.9 s for its men to take their new places before it
## walked. It sets off as it stands and has the new width when it arrives.
func test_a_drawn_line_sets_off_at_once() -> void:
	var s := _sixty("spearman")
	for i in 30:
		s.step()
	var ids := s.group_ids(0, "inf")
	var band: Dictionary = s.sides[0].bands[s.units[ids[0]].band]
	var mid := func() -> Vector2:
		var sum := Vector2.ZERO
		for id in ids:
			sum += s.units[id].pos
		return sum / ids.size()
	var from: Vector2 = mid.call()
	var goal := from + Vector2(-40, 0) if from.x > 60.0 else from + Vector2(40, 0)
	var stood: int = band.width
	s.order_units(0, ids, BattleSim.Order.HOLD, goal, Vector2.RIGHT, 30)
	T.eq(band.width, stood, "it marches as it stood")
	T.eq(band.then, 30, "and knows its new width")
	for i in 30:
		s.step()
	T.ok(from.distance_to(mid.call()) > 1.0, "a second later it is on its way: %.2f m" % from.distance_to(mid.call()))
	for i in 30 * 30:
		s.step()
	T.eq(band.width, 30, "there it stands 30 wide")
	T.eq(band.then, 0, "nothing left to take")
	T.near(band.anchor.distance_to(goal), 0.0, 0.01, "at its goal")
	s.order_units(0, ids, BattleSim.Order.HOLD, goal + Vector2(0, 5), Vector2.RIGHT, 12)
	T.eq(band.width, 12, "a short way: at once")


## Note 115: a drawn line faces by the way it was drawn, wherever the nearest foe stands.
func test_a_drawn_line_faces_as_it_was_drawn() -> void:
	var s := _sixty("spearman")
	var foe: Vector2 = s.nearest_enemy(0, Vector2.ZERO).pos
	for off: Vector2 in [Vector2(0, 30), Vector2(0, -30)]: # the foe on either side of the line
		var a := foe + off + Vector2(-10, 0)
		var b := foe + off + Vector2(10, 0)
		T.near(s.line_facing(0, a, b).y, -1.0, 0.001, "left to right: away from the camera")
		T.near(s.line_facing(0, b, a).y, 1.0, 0.001, "right to left: towards it")
