extends RefCounted
## What makes big battles run smoothly (owner note 167): no step in which everybody thinks because the computer ordered, and men out of the
## picture are worked out less often, without ever standing somewhere else than the sim has them.

var tree: SceneTree


func needs_tree() -> bool:
	return true


func test_the_computers_orders_do_not_make_everybody_think_at_once() -> void:
	var st := Presets.make("field", 1)
	for d in st.sides:
		d.controller = "ai"
	var sim := BattleSim.new(st)
	sim.step() # the first step: all think
	for i in 150:
		sim._orders_dirty = false
		sim._orders_phase()
		T.ok(not sim._rethink, "step %d: nobody but those whose turn it is" % sim._step_index) if sim._rethink else null
		sim._step_index += 1
	T.ok(true, "150 steps with the computer's orders")
	sim.give_order(0, "all", BattleSim.Order.CHARGE) # as a person's click, between two steps
	sim.give_order(0, "all", BattleSim.Order.HOLD, Vector2(300, 100))
	sim._orders_phase()
	T.ok(sim._rethink, "a person's order is taken up at once")


func test_men_out_of_the_picture_are_where_they_should_be() -> void:
	var st := Presets.make("field", 1)
	for d in st.sides:
		d.controller = "ai"
	var sim := BattleSim.new(st)
	var r := UnitRenderer.new()
	r.multimesh = true
	tree.root.add_child(r)
	r.setup([Color.BLUE, Color.RED] as Array[Color])
	var cam := Camera3D.new()
	tree.root.add_child(cam)
	var at: Vector2 = sim.sides[0].start
	cam.look_at_from_position(Vector3(at.x, 25.0, at.y + 20.0), Vector3(at.x, 0.0, at.y))
	await tree.process_frame
	for i in 240: # two seconds of march at 120 frames... and four at 60: a frame for each half step
		if i % 2 == 0:
			sim.step()
		r.look(cam, 30.0)
		r.sync(sim.units, 1.0, 1.0 / 60.0, sim.time)
		for e in sim.events if i % 2 == 0 else []:
			r.play(e)
	var off := 0
	var worst := 0.0
	var places := { }
	for s: UnitRenderer.Slot in r._slots.values():
		off += 1 if s.off else 0
		if s.dying >= 0.0:
			continue
		var u := sim.units[s.id]
		worst = maxf(worst, Vector2(s.pos.x, s.pos.z).distance_to(u.pos))
		var k := "%s %d" % [s.group.get_instance_id(), s.at]
		T.ok(not places.has(k), "his own place in the buffer") if places.has(k) else null
		places[k] = true
		var x := s.group.buf[s.at * UnitRenderer.MM_STRIDE + 3]
		if absf(x - s.pos.x) > 0.01:
			T.ok(false, "what is drawn is his own pose (man %d)" % s.id)
	T.ok(off > 100, "%d men are out of the picture" % off)
	T.ok(worst < 1.5, "nobody is drawn far from where he is (%.2f m)" % worst)
	r.free()
	cam.free()
