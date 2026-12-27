extends RefCounted
## The Ranger shoots (owner note 163): from far with the bow, near a foe with the blade, by himself.

const F := preload("res://tests/test_findings.gd")


func led(foes: Dictionary, controller := "ai") -> BattleSim:
	var sides: Array[Dictionary] = [
		{ faction = "humans", controller = "human", units = { spearman = 20 }, hero = "ranger" },
		{ faction = "dead", controller = "human", units = foes, hero = "" },
	]
	var st := Presets.built(sides, "plain", { }, 1)
	for d in st.sides:
		d.controller = controller
	st.terrain.clear()
	st.land = { }
	return BattleSim.new(st)


func test_he_shoots_from_afar_and_draws_the_blade_near() -> void:
	var sim := led({ swordsman = 60 }, "human")
	var h: SimUnit = sim.sides[0].hero
	T.ok(h.ranged, "he starts with the bow")
	sim.halt_units(1, sim.group_ids(1, "all"))
	var foe := F.mean(sim, 1)
	h.pos = foe - Vector2(60.0, 0.0)
	h.slot = h.pos
	var full := h.ammo
	F.run(sim, 5.0)
	T.ok(h.ammo < full, "60 m off he shoots (%d arrows)" % (full - h.ammo))
	h.pos = foe - Vector2(8.0, 0.0)
	h.slot = h.pos
	F.run(sim, 1.0)
	T.ok(not h.ranged and h.reach == GameData.UNITS.ranger.blade.reach, "near them he has the blade")
	h.pos = foe - Vector2(60.0, 0.0)
	h.slot = h.pos
	F.run(sim, 0.5)
	T.ok(h.ranged, "and the bow again when they are far")


func test_without_arrows_he_fights_on_with_the_blade() -> void:
	var sim := led({ swordsman = 60 }, "human")
	var h: SimUnit = sim.sides[0].hero
	h.ammo = 0
	F.run(sim, 0.5)
	T.ok(not h.ranged, "no shot left: the blade")


func test_his_blade_keeps_the_heros_bonus() -> void:
	var sim := led({ swordsman = 60 }, "human")
	var h: SimUnit = sim.sides[0].hero
	sim._take_arms(h, true)
	T.near(h.dmg, h.melee_dmg, 0.001, "the blow of his own, scaled as he is")
