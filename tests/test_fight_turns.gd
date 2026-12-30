extends RefCounted
## Note 201: men take turns in a fight (rust/src/men.rs, MenView.exchange): the answer, the blood and the fall wait until the weapon lands, and two
## blows do not land on a man at once. Needs the tree.

const DT := 1.0 / 60.0
const STEP := 1.0 / 30.0

var tree: SceneTree
var r: UnitRenderer


func needs_tree() -> bool:
	return true


func setup() -> void:
	r = UnitRenderer.new()
	tree.root.add_child(r)
	r.setup([Color.BLUE, Color.RED] as Array[Color])


func teardown() -> void:
	r.free()


func unit(id: int, key: String, pos: Vector2) -> SimUnit:
	return SimUnit.from_data(key, 0, pos, id)


func frame(us: Array[SimUnit], step: int) -> void:
	r.sync(us, 1.0, DT, step * STEP)


## Runs `n` frames, a hit event of each pair of `blows` [frame, by, on]. Returns [frame, on] of all that land.
func fight(us: Array[SimUnit], blows: Array, n: int) -> Array:
	var out := []
	for i in n:
		frame(us, i)
		for id: int in r.landed:
			out.append([i, id])
		for b: Array in blows:
			if b[0] == i:
				r.play({ kind = "hit", attacker = b[1], target = b[2] })
	return out


func test_two_who_strike_at_once_take_turns() -> void:
	var us: Array[SimUnit] = [unit(1, "swordsman", Vector2(0, 0)), unit(2, "swordsman", Vector2(1, 0))]
	var home := fight(us, [[1, 1, 2], [1, 2, 1]], 60)
	T.eq(home.size(), 2, "both blows land")
	T.eq(home[0][1], 2, "his who was first")
	T.ok((home[1][0] - home[0][0]) * DT >= 0.24, "the answer comes after it: %d frames" % (home[1][0] - home[0][0]))


func test_a_crowd_lands_one_after_the_other_and_nobody_waits_for_ever() -> void:
	var us: Array[SimUnit] = [unit(0, "swordsman", Vector2(0, 0))]
	var blows := []
	for id in range(1, 7):
		us.append(unit(id, "swordsman", Vector2(cos(id), sin(id))))
		for k in 6:
			blows.append([1 + 48 * k, id, 0])
	var by := { }
	var most := 0
	for i in 330:
		frame(us, i)
		most = maxi(most, r.landed.size())
		for k in range(0, r.men.landed().size(), 2):
			by.get_or_add(r.men.landed()[k], []).append(i)
		for b: Array in blows:
			if b[0] == i:
				r.play({ kind = "hit", attacker = b[1], target = b[2] })
	T.eq(by.size(), 6, "each of the six strikes")
	for id: int in by:
		var last := 0
		for i: int in by[id]:
			T.ok(i - last <= 48 * 3 + 30, "%d strikes again after %d frames" % [id, i - last])
			last = i


func test_a_sweep_is_one_swing_and_all_answer() -> void:
	var us: Array[SimUnit] = [unit(1, "colossus", Vector2(0, 0)), unit(2, "swordsman", Vector2(1, 0)), unit(3, "swordsman", Vector2(1, 1))]
	var home := fight(us, [[1, 1, 2], [1, 1, 3]], 60)
	T.eq(home.size(), 2, "it strikes both")
	T.eq(home[0][0], home[1][0], "at the same moment")


func test_a_killed_man_falls_when_the_blow_lands() -> void:
	var us: Array[SimUnit] = [unit(1, "swordsman", Vector2(0, 0)), unit(2, "swordsman", Vector2(1, 0))]
	frame(us, 0)
	us[1].dead = true
	frame(us, 1)
	r.play({ kind = "hit", attacker = 1, target = 2 })
	r.play({ kind = "death", id = 2 })
	frame(us, 2)
	T.ok(r.man(2).dying < 0.0, "he stands while the weapon comes")
	var fell := -1
	for i in 40:
		frame(us, 3 + i)
		if fell < 0 and r.man(2).dying >= 0.0:
			fell = i
			T.ok(r.landed.has(2), "he falls in the frame it lands")
	T.ok(fell > 8, "after %d frames" % fell)


func test_who_dies_of_no_blow_falls_at_once() -> void:
	var us: Array[SimUnit] = [unit(1, "swordsman", Vector2(0, 0)), unit(2, "swordsman", Vector2(1, 0))]
	frame(us, 0)
	us[1].dead = true
	us[0].dead = true
	frame(us, 1)
	r.play({ kind = "death", id = 2 })
	T.ok(r.man(2).dying >= 0.0, "with his death event")
	frame(us, 2)
	T.ok(r.man(1).dying >= 0.0, "and a frame later when the event was missed")


## The answer of `on` to one blow of `by`; `more` = further keys of the hit event.
func answer(by: String, on: String, more := { }) -> String:
	var us: Array[SimUnit] = [unit(1, by, Vector2(0, 0)), unit(2, on, Vector2(1, 0))]
	r.free()
	setup()
	frame(us, 0)
	r.play(({ kind = "hit", attacker = 1, target = 2 } as Dictionary).merged(more))
	for i in 60:
		frame(us, 1 + i)
		if r.landed.has(2):
			return r.man(2).once
	return ""


func test_the_answer_fits_the_blow() -> void:
	T.ok(answer("recruit", "swordsman") in ["block", "block_2"], "a shield blocks")
	T.eq(answer("recruit", "spearman"), "parry_spear", "a shaft parries")
	T.ok(answer("recruit", "swarm") in ["dodge", "dodge_2"], "a Ghoul steps aside")
	T.ok(answer("recruit", "swordsman", { side = Combat.REAR }) in ["flinch", "flinch_2"], "nobody blocks a blow from behind")
	T.ok(answer("halberdier", "swordsman") in ["stagger", "stagger_2"], "an axe staggers him, shield or not")
	T.ok(answer("rider", "swordsman", { charged = true }) in ["stagger", "stagger_2"], "so does a charge")
	T.ok(answer("colossus", "swordsman") in ["duck", "stagger"], "under a giant's blow he gets down")
	T.eq(answer("recruit", "colossus"), "giant_flinch", "a man does not stagger a giant")
	T.eq(answer("bone_giant", "colossus"), "giant_stagger", "a giant does")


func test_a_heavy_blow_throws_him_back_and_he_returns() -> void:
	var us: Array[SimUnit] = [unit(1, "halberdier", Vector2(0, 0)), unit(2, "swordsman", Vector2(1, 0))]
	frame(us, 0)
	r.play({ kind = "hit", attacker = 1, target = 2 })
	var far := 1.0
	for i in 120:
		frame(us, 1 + i)
		far = maxf(far, r.man(2).pos.x)
	T.ok(far > 1.25 and far < 1.4, "thrown back to %.2f" % far)
	T.near(r.man(2).pos.x, 1.0, 0.001, "and back in his place")


## `by` kills a swordsman; returns what the renderer says of the dead man while he falls (`more` = further keys of the hit event).
func kill(by: String, on: String, id := 1, more := { }) -> Dictionary:
	var us: Array[SimUnit] = [unit(id, by, Vector2(0, 0)), unit(id + 1, on, Vector2(1, 0))]
	r.free()
	setup()
	frame(us, 0)
	us[1].dead = true
	frame(us, 1)
	r.play(({ kind = "hit", attacker = id, target = id + 1 } as Dictionary).merged(more))
	r.play({ kind = "death", id = id + 1 })
	var blow := ""
	for i in 60:
		frame(us, 2 + i)
		if r.man(id).once != "" and blow == "":
			blow = r.man(id).once
		if r.landed.has(id + 1):
			frame(us, 3 + i)
			return (r.man(id + 1) as Dictionary).merged({ blow = blow })
	return { }


func test_a_kill_is_a_finishing_blow_and_its_own_fall() -> void:
	Settings.gore = false
	for c: Array in [
		["swordsman", ["finish", "finish_2"], ["die_through", "die_cut"]],
		["spearman", ["finish_spear"], ["die_through"]],
		["halberdier", ["finish_pole"], ["die_knees"]],
		["sun_guard", ["finish_great"], ["die_cut"]],
	]:
		var m := kill(c[0], "swordsman")
		T.ok(m.blow in c[1], "%s ends it with %s" % [c[0], m.blow])
		T.ok(m.once in c[2], "of which he falls: %s" % m.once)
	T.eq(kill("rider", "swordsman", 1, { charged = true }).once, "die_thrown", "ridden down he is thrown")
	T.eq(kill("colossus", "swordsman").once, "die_thrown", "by a giant too")
	Settings.gore = true


func test_a_blade_takes_off_a_head_or_an_arm_now_and_then() -> void:
	var cut := { }
	for id in range(1, 601, 3):
		var m := kill("swordsman", "recruit", id)
		cut[m.cut] = cut.get(m.cut, 0) + 1
	var share: float = (cut.get(1, 0) + cut.get(3, 0)) / 200.0
	T.ok(share > 0.05 and share < 0.16, "about one kill in ten (%.2f)" % share)
	T.ok(cut.get(1, 0) > cut.get(3, 0) and cut.has(3), "heads more than arms: %s" % cut)
	for id in range(1, 121, 2):
		T.eq(kill("spearman", "recruit", id).cut, 0, "never with a spear")
		T.ok(kill("swordsman", "swarm", id).cut != 1, "a Ghoul keeps his bent head")
	Settings.gore = false
	for id in range(1, 121, 2):
		T.eq(kill("swordsman", "recruit", id).cut, 0, "nor with the switch off")
	Settings.gore = true
