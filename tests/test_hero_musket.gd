extends RefCounted
## The Crown's Sharpshooter (owner note 187): a musket from far, loaded again before each shot, the hanger when a foe is near.

const F := preload("res://tests/test_findings.gd")


func test_he_shoots_far_and_strikes_near() -> void:
	var u: Dictionary = GameData.UNITS.navigator
	T.ok(GameData.ANIM[GameData.attack_clip_of("navigator")].length <= u.attack_time, "he has loaded before he fires again")
	var sides: Array[Dictionary] = [
		{ faction = "crown", controller = "human", units = { pikeman = 20 }, hero = "navigator" },
		{ faction = "dead", controller = "human", units = { swordsman = 60 }, hero = "" },
	]
	var st := Presets.built(sides, "plain", { }, 1)
	st.terrain.clear()
	st.land = { }
	var sim := BattleSim.new(st)
	var h: SimUnit = sim.sides[0].hero
	var foe: SimUnit = sim.units[sim.group_ids(1, "all")[0]]
	for x in sim.units:
		if x.side == 1:
			x.speed = 0.0 # the mark stays
	var before := _health(sim)
	h.pos = F.mean(sim, 1) - Vector2(80.0, 0.0)
	h.slot = h.pos
	var full := h.ammo
	F.run(sim, 20.0)
	T.ok(full - h.ammo in [4, 5], "80 m off he fires every 4.5 s: %d shots in 20 s" % (full - h.ammo))
	T.ok(_health(sim) < before, "and hits")
	h.pos = foe.pos - Vector2(6.0, 0.0)
	h.slot = h.pos
	F.run(sim, 1.0)
	T.ok(not h.ranged and h.reach == u.blade.reach, "near them he has the hanger")


func _health(sim: BattleSim) -> float:
	return sim.units.reduce(func(a: float, x: SimUnit) -> float: return a + (x.hp if x.side == 1 and not x.dead else 0.0), 0.0)


## The computer counted a foe hero's gun as a line that outranges it, and walked into the muskets: 12 lost of 12 (2026-12-27).
func test_one_shooting_hero_does_not_outrange_an_army() -> void:
	var stances := []
	for hero: String in ["captain_general", "navigator"]:
		var units := { pikeman = 40, musketeer = 40 }
		var st := Presets.built(
			[
				{ faction = "crown", controller = "ai", units = units, hero = "captain_general" },
				{ faction = "crown", controller = "ai", units = units, hero = hero },
			] as Array[Dictionary],
			"plain", { }, 1,
		)
		var sim := BattleSim.new(st)
		var seen := []
		for i in 25:
			F.run(sim, 1.0)
			seen.append(sim.sides[0].plan.get("stance", ""))
		stances.append(seen)
	T.eq(stances[1], stances[0], "the army opposite stands or goes as it does against a hero with a sword")
