extends RefCounted
## The faults the searches of 2026-12-27 found (owner notes 137 to 139) and their rules since: battle orders first, then the campaign.

const HOLD := BattleSim.Order.HOLD
const CHARGE := BattleSim.Order.CHARGE


## Two armies with no hero on bare flat ground, every side ordered by hand.
static func duel(
	a: Dictionary,
	b: Dictionary,
	fa := "humans",
	fb := "dead",
	weather := "clear",
) -> BattleSim:
	var sides: Array[Dictionary] = [
		{ faction = fa, controller = "human", units = a, hero = "" },
		{ faction = fb, controller = "human", units = b, hero = "" },
	]
	var st := Presets.built(sides, "plain", { }, 1)
	st.sides[1].controller = "human" # Presets.built gives a person one side at most
	st.terrain.clear()
	st.land = { }
	st.weather = weather
	return BattleSim.new(st)


static func run(sim: BattleSim, secs: float) -> void:
	var end := sim.time + secs
	while sim.time < end:
		sim.step()


static func mean(sim: BattleSim, side: int) -> Vector2:
	var s := Vector2.ZERO
	var n := 0
	for u in sim.units:
		if u.side == side and not u.dead:
			s += u.pos
			n += 1
	return s / maxi(n, 1)


func test_archers_sent_at_a_foe_shoot_in_rain_and_fog() -> void:
	for w: String in ["rain", "fog"]:
		var sim := duel({ archer = 60 }, { swordsman = 60 }, "humans", "dead", w)
		var mine := sim.group_ids(0, "all")
		sim.halt_units(1, sim.group_ids(1, "all"))
		sim.attack(0, mine, BattleSim.BAND_KEY)
		var full: int = sim.units[mine[0]].ammo
		run(sim, 45.0)
		var shot := 0
		for id in mine:
			shot += full - sim.units[id].ammo
		T.ok(shot > 60, "in %s they walk up until they can shoot (%d arrows)" % [w, shot])


func test_foot_sent_away_pulls_back_out_of_a_melee() -> void:
	var sim := duel({ spearman = 60 }, { swarm = 80 })
	var mine := sim.group_ids(0, "all")
	sim.attack(0, mine, BattleSim.BAND_KEY)
	sim.attack(1, sim.group_ids(1, "all"), 0)
	while sim.sides[0].bands[0].melee < 0 and sim.time < 60.0:
		sim.step()
	run(sim, 3.0)
	var at := mean(sim, 0)
	var back := mean(sim, 1).direction_to(at)
	sim.order_units(0, mine, HOLD, at + back * 40.0, -back)
	run(sim, 14.0)
	var gone := (mean(sim, 0) - at).dot(back)
	T.ok(gone > 10.0, "they walk off, the foe at their heels (%.0f m)" % gone)


func test_a_regiment_that_rallies_waits_for_an_order() -> void:
	var sim := duel({ spearman = 60 }, { swarm = 80 })
	sim.halt_units(1, sim.group_ids(1, "all"))
	sim.attack(0, sim.group_ids(0, "all"), BattleSim.BAND_KEY)
	run(sim, 2.0)
	sim._break_band(0, 0)
	run(sim, 1.0)
	sim._rally_band(0, 0)
	T.ok(sim.sides[0].bands[0].order != CHARGE, "the attack is over")
	var at := mean(sim, 0)
	run(sim, 10.0)
	T.ok(
		mean(sim, 0).distance_to(at) < 12.0,
		"it forms up where it is (%.0f m)" % mean(sim, 0).distance_to(at),
	)


func test_mounted_shooters_keep_away_as_one_regiment() -> void:
	var sim := duel({ centaur_bow = 30 }, { swordsman = 60 }, "beasts")
	sim.halt_units(1, sim.group_ids(1, "all"))
	sim.attack(0, sim.group_ids(0, "all"), BattleSim.BAND_KEY)
	run(sim, 10.0)
	sim.attack(1, sim.group_ids(1, "all"), 0)
	var worst := 0.0
	for i in 40:
		run(sim, 0.5)
		worst = maxf(worst, mean(sim, 0).distance_to(sim.sides[0].bands[0].anchor))
	T.ok(worst < 25.0, "the riders stay by their regiment's mark (%.0f m off at most)" % worst)


func test_no_defender_has_his_place_inside_a_house() -> void:
	var st := Presets.make("defence", 1, 1.0, "town", 2)
	for d in st.sides:
		d.controller = "ai"
	var sim := BattleSim.new(st)
	run(sim, 10.0)
	var g := sim.nav_for(sim.defender)
	var inside := 0
	for u in sim.units:
		if (
			u.side == sim.defender and not u.dead and not u.structure and not u.on_wall
			and u.cls != "hero" and u.rank < 0 and g.is_blocked(u.slot)
		):
			inside += 1
	T.eq(inside, 0, "every place is on open ground")


static func game(kind: String) -> Campaign:
	return Campaign.from_state(Campaign.generated(3, "medium", kind, 3))


static func army_of(c: Campaign, f: int) -> Dictionary:
	return c.state.armies.filter(
		func(x: Dictionary) -> bool:
			return x.faction == f,
	)[0]


static func town_of(c: Campaign, f: int) -> int:
	for i in c.state.cities.size():
		if c.state.cities[i].owner == f:
			return i
	return -1


func test_an_army_takes_twenty_regiments_from_a_garrison_and_no_more() -> void:
	var c := game("humans")
	var town: Dictionary = c.state.cities[town_of(c, 0)]
	var a := army_of(c, 0)
	a.cell = town.cell
	for i in 30:
		town.garrison_regiments.append_array(c.state.new_regiments({ "spearman": 20 }))
	for r: Dictionary in town.garrison_regiments.duplicate():
		c.transfer(a.id, r.id, true)
	T.eq(a.regiments.size(), CampaignData.ARMY_CAP, "full")
	T.ok(c.transfer(a.id, a.regiments[0].id, false), "one may still leave")


func test_converts_fill_an_army_to_twenty_regiments() -> void:
	var c := game("cult")
	var a := army_of(c, 0)
	a.cell = c.state.cities[town_of(c, 0)].cell
	a.regiments.clear()
	for i in CampaignData.ARMY_LIMIT:
		a.regiments.append_array(c.state.new_regiments({ "zealot": 20 }))
	c.state.factions[0].converts = 5000
	T.ok(c.place_converts({ army = a.id }, 5000) > 0, "past eight regiments too")
	T.eq(a.regiments.size(), CampaignData.ARMY_CAP, "up to the most an army holds")


func test_a_won_field_battle_on_a_town_does_not_put_the_army_inside() -> void:
	var c := game("humans")
	var mine := army_of(c, 0)
	var foe := army_of(c, 1)
	mine.regiments.assign(c.state.new_regiments({ "knight": 200, "spearman": 300 }))
	foe.regiments.assign(c.state.new_regiments({ "swarm": 30 }))
	for ct: Dictionary in c.state.cities:
		if ct.owner >= 0 or ct.garrison_regiments.is_empty():
			continue
		for n: Vector2i in [Vector2i(-1, 0), Vector2i(1, 0), Vector2i(0, -1), Vector2i(0, 1)]:
			if c.grid.cost(ct.cell + n) == INF:
				continue
			mine.cell = ct.cell + n
			foe.cell = ct.cell
			c.move_army(mine.id, ct.cell)
			if c.state.pending_battle.is_empty():
				continue
			c.auto_resolve()
			T.ok(
				c.state.armies[c.army_index(mine.id)].cell != ct.cell,
				"it stands before the town, whose garrison is untouched",
			)
			return
	T.ok(false, "no town for the battle")


func test_coal_spent_after_a_march_does_not_make_the_march_free() -> void:
	var c := game("crown")
	var a := army_of(c, 0)
	a.regiments.append_array(c.state.new_regiments(
			{ "ribauldequin": Regiments.size_of("ribauldequin") }
		))
	c.state.factions[0].coal = c.coal_need(0) + 1
	a.points = c.army_points(a)
	a.fresh = a.points
	a.points *= 0.75
	var burnt := c._burnt(0)
	T.ok(burnt > 0, "it marched a quarter of its points")
	c.state.factions[0].coal = 0
	T.eq(c._burnt(0), burnt, "and burns the same with an empty store")


func test_the_beaten_do_not_flee_into_a_besieged_town() -> void:
	var c := game("humans")
	var home := c.state.city_at(c._rally_node(0))
	var foe := army_of(c, 1)
	c.state.cities[home].siege = { army = foe.id, armies = [foe.id], faction = 1, turns = 1 }
	foe.cell = c.state.cities[home].cell # besiegers stand on the town's cell
	var a := army_of(c, 0)
	a.cell = c.state.cities[home].cell + Vector2i(6, 0)
	c._retreat([a.id], [foe.id])
	T.ok(a.cell != c.state.cities[home].cell, "not through the besiegers' lines")


## Owner note 166: the town had no garrison, only an army in it; a click on that army was a field battle, and the won town stayed the foe's.
func test_an_army_attacked_in_its_own_town_is_fought_for_the_town() -> void:
	for wall in [0, 1]:
		var c := game("humans")
		var i := town_of(c, 1)
		var town: Dictionary = c.state.cities[i]
		town.buildings.wall = wall
		town.garrison_regiments.clear()
		var foe := army_of(c, 1)
		foe.regiments.assign(c.state.new_regiments({ "swarm": 30 }))
		foe.cell = town.cell
		var mine := army_of(c, 0)
		mine.regiments.assign(c.state.new_regiments({ "knight": 200, "spearman": 300 }))
		var beside := c.grid.circle(town.cell, 1.0).filter(
			func(x: Vector2i) -> bool:
				return x != town.cell and c.grid.cost(x) < INF,
		)
		mine.cell = beside[0]
		mine.points = c.army_points(mine)
		var id: int = mine.id
		var out := c.attack_army(id, foe.id)
		if wall == 1:
			T.eq(out.get("kind"), "siege_started", "a walled town is besieged")
			continue
		T.eq(c.state.pending_battle.get("kind"), "siege", "a fight for the town")
		c.auto_resolve()
		T.eq(town.owner, 0, "the winner holds it")
		T.eq(c.state.armies[c.army_index(id)].cell, town.cell, "and stands in it")


## Owner note 173: a wide line sent somewhere with its front the other way does not swing round its middle like a gate.
func test_a_wide_line_turns_about_without_a_long_way_round() -> void:
	for deg: float in [90.0, 180.0]:
		var sim := duel({ zealot = 60 }, { spearman = 20 }, "cult", "humans")
		var ids := sim.group_ids(0, "all")
		for u in sim.units:
			u.dead = u.side == 1 and u.id != sim.group_ids(1, "all")[0]
		var c: Vector2 = sim.arena.get_center()
		sim.order_units(0, ids, HOLD, c, Vector2.RIGHT, 60)
		run(sim, 30.0)
		var was := { }
		var way := { }
		for id in ids:
			was[id] = sim.units[id].pos
			way[id] = 0.0
		var f := Vector2.RIGHT.rotated(deg_to_rad(deg))
		sim.order_units(0, ids, HOLD, c + f * 25.0, f)
		var bent := 0.0
		for i in 30 * 14:
			sim.step()
			for id in ids:
				var u := sim.units[id]
				way[id] += u.pos.distance_to(was[id])
				was[id] = u.pos
				bent = maxf(bent, u.pos.distance_to(u.slot)) if i > 30 else bent
		var most: float = way.values().max()
		T.ok(most < (100.0 if deg < 100.0 else 45.0), "turned by %d: the longest way is %.0f m" % [deg, most])
		T.ok(bent < 6.0, "and the line stays a line: at most %.1f m out of it" % bent)
		T.ok(ids.all(func(id: int) -> bool: return sim.units[id].pos.distance_to(sim.units[id].slot) < 1.5), "all have arrived")


## Owner note 188: musketeers fired as they walked. On foot nobody shoots on the march; standing they do.
func test_a_shooter_on_foot_stands_to_shoot() -> void:
	for key: String in ["musketeer", "archer"]:
		var sim := duel({ key: 60 }, { spearman = 60 }, "crown", "humans")
		var foe: Vector2 = sim.units[sim.group_ids(1, "all")[0]].pos
		var ids := sim.group_ids(0, "all")
		for u in sim.units:
			if u.side == 1:
				u.hp = 1.0e9 # the mark stays
		sim.order_units(0, ids, HOLD, foe + Vector2(-20.0, 0.0), Vector2.RIGHT)
		sim.order_units(1, sim.group_ids(1, "all"), HOLD, foe, Vector2.LEFT)
		var walking := 0
		var standing := 0
		for i in 30 * 40:
			sim.step()
			for e: Dictionary in sim.events:
				if e.get("ranged", false) and e.get("attacker", -1) >= 0 and sim.units[e.attacker].side == 0:
					if sim.units[e.attacker].speed_now > 2.5:
						walking += 1
					else:
						standing += 1
			sim.events.clear()
		T.eq(walking, 0, "%s: no shot on the march" % key)
		T.ok(standing > 0, "%s: %d shots standing" % [key, standing])
