extends RefCounted
## Owner note 110: the skills and spells of the heroes (GameData.ABILITIES `kind`, sim/powers.gd).

const T := preload("res://tests/t.gd")


func _sim(hero: String, units := { }, foes := { recruit = 40 }) -> BattleSim:
	var st := BattleSetup.new()
	st.seed = 4
	st.arena = Rect2(0, 0, 200, 200)
	st.sides = [
		{ faction = GameData.UNITS[hero].faction, controller = "human", hero = hero, units = units, at = Vector2(60, 100), abilities = GameData.all_abilities(hero) },
		{ faction = "humans", controller = "human", hero = "", units = foes, at = Vector2(90, 100) },
	]
	var s := BattleSim.new(st)
	s._build_grids()
	return s


func _use(s: BattleSim, key: String, at := Vector2.INF) -> bool:
	return s.use_ability(0, s.hero_abilities(0).find(key), at)


func _hp(s: BattleSim, side: int) -> float:
	var n := 0.0
	for u in s.units:
		n += maxf(u.hp, 0.0) if u.side == side and u.cls != "hero" else 0.0
	return n


func _mid(s: BattleSim, side: int) -> Vector2:
	var c := Vector2.ZERO
	var n := 0
	for u in s.units:
		if u.side == side and u.cls != "hero":
			c += u.pos
			n += 1
	return c / n


## Every skill and spell of every hero does something when it is used well, says so to the view, and then has to wait.
func test_every_power_of_every_hero_works() -> void:
	var seen := { }
	for hero: String in GameData.UNITS:
		if GameData.UNITS[hero].cls != "hero":
			continue
		for key in GameData.all_abilities(hero):
			var a: Dictionary = GameData.ABILITIES[key]
			if seen.has(key) or not a.has("kind"):
				continue
			seen[key] = true
			var foes := { recruit = 30, archer = 10 }
			var s := _sim(hero, { swarm = 10 }, foes)
			var h := s.sides[0].hero
			var at := _mid(s, 1)
			h.pos = at - Vector2(12, 0)
			if a.kind == "strike":
				h.pos = at
			if a.kind == "duel":
				s.sides[1].hero = s.spawn("hero", 1, at)
				s.sides[1].controller = "ai"
			if a.kind == "raise":
				for u in s.units:
					if u.side == 1:
						s._die(u)
			if a.kind in ["heal", "ward"]:
				at = _mid(s, 0)
				for u in s.units:
					u.hp *= 0.5 if u.side == 0 else 1.0
			s._build_grids()
			var foe := _hp(s, 1)
			var own := _hp(s, 0)
			var n := s.units.size()
			s.events.clear()
			T.ok(_use(s, key, at), key + " is used")
			T.eq(s.events.filter(func(e: Dictionary) -> bool: return e.kind == "power" and e.power == key).size(), 1, key + ": one event for the view")
			T.ok(not _use(s, key, at), key + ": then it has to wait")
			s.morale_on = false
			var marked := s.units.any(func(u: SimUnit) -> bool: return a.has("effect") and u.fx.has(a.effect))
			for i in 150:
				s.step()
				marked = marked or s.units.any(func(u: SimUnit) -> bool: return a.has("effect") and u.fx.has(a.effect))
			if a.has("effect"):
				T.ok(marked, key + " puts its effect on them")
			match a.kind:
				"heal":
					T.ok(_hp(s, 0) > own, key + " heals")
				"raise":
					T.eq(s.units.size() - n, a.count, key + " raises as many as it may")
				"duel":
					T.eq(s.sides[1].hero.target, h, key + ": the enemy hero comes at him")
				_:
					if a.get("power", 0.0) > 0.0:
						T.ok(_hp(s, 1) < foe, key + " hurts")
	for hero: String in GameData.UNITS:
		if GameData.UNITS[hero].cls == "hero":
			T.ok(GameData.all_abilities(hero).size() <= Controls.ABILITIES.size(), hero + ": a key for each of his abilities")
	T.eq(seen.size(), GameData.ABILITIES.keys().filter(func(k: String) -> bool: return GameData.ABILITIES[k].has("kind")).size(), "some hero can learn each of them")


func test_a_spell_lands_no_farther_than_it_reaches() -> void:
	var s := _sim("ash_prophet")
	T.ok(_use(s, "fireball", Vector2(190, 100)), "used")
	T.near(s.sides[0].hero.pos.distance_to(s.powers[0].at), GameData.ABILITIES.fireball.range, 0.01, "at the end of its reach")
	T.eq(_hp(s, 1), _hp(_sim("ash_prophet"), 1), "a ball of fire flies first")


func test_a_ward_guards_against_spells() -> void:
	var s := _sim("ash_prophet")
	var t := s.units.filter(func(u: SimUnit) -> bool: return u.side == 1)[0] as SimUnit
	var a: Dictionary = GameData.ABILITIES.fireball
	var was := t.hp
	Powers._hurt(s, s.sides[0].hero, t, a, 0.1)
	var plain := was - t.hp
	s.apply_effect(t, "warded")
	was = t.hp
	Powers._hurt(s, s.sides[0].hero, t, a, 0.1)
	T.near(was - t.hp, plain * GameData.EFFECTS.warded.magic, 0.01, "less of it comes through")


## The computer waits for a good mark and uses its spells in a battle.
func test_the_computer_uses_them() -> void:
	var used := { }
	for hero: String in ["ash_prophet", "ranger", "sky_reader", "bone_reeve"]:
		var st := BattleSetup.new()
		st.seed = 2
		st.arena = Rect2(0, 0, 320, 200)
		var f: String = GameData.UNITS[hero].faction
		var men: Array = GameData.FACTIONS[f].recruits[0]
		st.sides = [
			{ faction = f, controller = "ai", hero = hero, units = { men[0]: 80 }, at = Vector2(90, 100), abilities = GameData.all_abilities(hero) },
			{ faction = "humans", controller = "ai", hero = "", units = { recruit = 60, archer = 40 }, at = Vector2(230, 100) },
		]
		var s := BattleSim.new(st)
		while not s.over() and s.time < 90.0:
			s.step()
			for e in s.events:
				if e.kind == "power":
					used[hero] = used.get(hero, 0) + 1
		T.ok(used.get(hero, 0) >= 2, "%s: used %d times" % [hero, used.get(hero, 0)])


## Heroes have no class block: a rider among them still charges home (it crashed on the way, note 126).
func test_a_mounted_hero_charges() -> void:
	var s := _sim("grand_lancer")
	T.ok(Combat.charge_extra(s.sides[0].hero) > 0.0 and Combat.impact_weight(s.sides[0].hero) == 1.0, "the Grand Lancer")
	s = _sim("marshal")
	T.eq(Combat.impact_weight(s.sides[0].hero), 0.0, "a hero on foot has none")
