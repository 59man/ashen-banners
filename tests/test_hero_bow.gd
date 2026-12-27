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


## Owner note 164: every hero is good against something and bad against something, and the words say it.
func test_every_hero_has_a_bonus_and_a_weakness() -> void:
	for k: String in GameData.UNITS:
		if GameData.UNITS[k].cls != "hero":
			continue
		var vs: Dictionary = GameData.UNITS[k].get("vs", { })
		T.ok(vs.values().any(func(m: float) -> bool: return m > 1.0) and vs.values().any(func(m: float) -> bool: return m < 1.0), k + " has both")
		for c: String in vs:
			T.ok(HeroPanel.start_text(k).contains("on " + GameData.GROUP_NAMES[c].to_lower()), "%s: the card names %s" % [k, c])
	var sim := led({ swordsman = 60 }, "human")
	var h: SimUnit = sim.sides[0].hero
	T.near(Combat.hit_multiplier(h, sim.units[sim.group_ids(1, "all")[0]]), GameData.UNITS.ranger.vs.inf, 0.001, "and it counts in the blow")


## Owner note 165: the result tells what every unit did, the hero too.
func test_the_result_tells_damage_and_kills() -> void:
	var sim := led({ swordsman = 60 })
	sim.sides[0].hero.ammo = 60
	F.run(sim, 40.0)
	var r := sim.result()
	var hero: Dictionary = r.regiments[0].filter(func(g: Dictionary) -> bool: return g.key == "ranger")[0]
	T.ok(hero.damage > 0.0 and hero.kills > 0, "the Ranger: %d damage, %d killed" % [hero.damage, hero.kills])
	var killed := 0
	for g: Dictionary in r.regiments[0]:
		killed += g.kills
	var fell: int = r.regiments[1].reduce(func(n: int, g: Dictionary) -> int: return n + g.lost, 0)
	T.ok(killed > 0 and killed <= fell, "no more killed (%d) than fell (%d)" % [killed, fell])
	var c := UnitCard.of_result(hero, Color.BLUE, 3)
	T.eq(c.tally_text(), "%s %d" % [UnitCard.short_number(hero.damage), hero.kills], "and the card shows both")
	c.free()
