extends RefCounted
## Owner notes 69 and 84: the rules that came with the 18 new troops, each read from its data field (GameData.UNITS undoes, inflicts, hunts,
## breaks "never", remains; EFFECTS burn, clears).


var tree: SceneTree


func needs_tree() -> bool:
	return true


func u(key: String, side := 0, at := Vector2.ZERO) -> SimUnit:
	return SimUnit.from_data(key, side, at, 0)


func _field(mine: Dictionary, foe: Dictionary, gap := 30.0) -> BattleSim:
	var st := BattleSetup.new()
	st.arena = Rect2(0, 0, 200, 120)
	st.sides.append({ faction = "humans", controller = "ai", hero = "", units = mine, at = Vector2(80, 60) })
	st.sides.append({ faction = "dead", controller = "ai", hero = "", units = foe, at = Vector2(80 + gap, 60) })
	return BattleSim.new(st)


func test_an_axe_undoes_the_shield_wall_and_a_buckler_the_spears() -> void:
	for c: Array in [["axe_lord", "gorehorn", "wall"], ["buckler_man", "recruit", "spears"]]:
		var t := u("ossuary_guard", 1, Vector2(2, 0))
		t.facing = Vector2.LEFT
		var a := u(c[0])
		var other := u(c[1])
		var bare := [Combat.hit_multiplier(a, t, Combat.FRONT, true), Combat.hit_multiplier(other, t, Combat.FRONT, true)]
		t.shape = c[2]
		T.near(Combat.hit_multiplier(a, t, Combat.FRONT, true), bare[0], 0.001, "%s: no protection from the %s" % [c[0], c[2]])
		T.ok(Combat.hit_multiplier(other, t, Combat.FRONT, true) < bare[1], "%s is held off by the %s" % [c[1], c[2]])


func test_a_buckler_is_worth_more_against_braced_spears() -> void:
	var b := u("buckler_man")
	T.near(Combat.hit_multiplier(b, u("spearman", 1)) / Combat.hit_multiplier(b, u("recruit", 1)), GameData.UNITS.buckler_man.vs.brace, 0.001, "his `vs` brace")


func test_fire_burns_on_and_kills_for_the_one_who_lit_it() -> void:
	var s := _field({ ash_arbalest = 1 }, { swarm = 1 }, 60.0)
	var a := s.units[0]
	var t := s.units[1]
	s._afflict(a, t)
	T.eq(s.events.filter(func(e: Dictionary) -> bool: return e.kind == "lit").size(), 1, "the view is told once")
	s._afflict(a, t)
	T.eq(s.events.filter(func(e: Dictionary) -> bool: return e.kind == "lit").size(), 1, "not again while he burns")
	var hp := t.hp
	for i in 20:
		s._fx_step()
	T.near(hp - t.hp, GameData.EFFECTS.burning.burn * GameData.TROOP_DMG_SCALE * 20 * BattleSim.STEP, 0.01, "so much a second")
	t.hp = 0.001
	s._fx_step()
	T.ok(t.dead, "it kills")


func test_a_longshot_looks_for_the_mage_first() -> void:
	var s := _field({ longshot = 1 }, { swarm = 1, corpse_candle = 1 }, 30.0)
	var a := s.units[0]
	var near := s.units.filter(func(o: SimUnit) -> bool: return o.key == "swarm")[0] as SimUnit
	var mage := s.units.filter(func(o: SimUnit) -> bool: return o.key == "corpse_candle")[0] as SimUnit
	near.pos = a.pos + Vector2(20, 0)
	mage.pos = a.pos + Vector2(28, 4)
	s.step()
	T.eq(s._quarry(a, near), mage, "the mage behind him")
	mage.pos = a.pos + Vector2(a.reach + 20.0, 0)
	s.step()
	T.eq(s._quarry(a, near), near, "out of reach: whoever is there")


func test_chained_men_never_run() -> void:
	T.eq(u("chained_penitent").max_morale, 0.0, "no morale to lose")


func test_guards_rise_from_a_fallen_bone_giant() -> void:
	var s := _field({ recruit = 4 }, { bone_giant = 1 }, 60.0)
	var g := s.units.filter(func(o: SimUnit) -> bool: return o.key == "bone_giant")[0] as SimUnit
	g.hp = 0.0
	s._die(g)
	for i in ceili(GameData.RAISE_DELAY / BattleSim.STEP) + 3:
		s.step()
	T.eq(s.winner(), -1, "the battle goes on")
	T.eq(s.units.filter(func(o: SimUnit) -> bool: return o.side == 1 and not o.dead and o.key == "ossuary_guard").size(), int(GameData.UNITS.bone_giant.remains.count), "they stand up")


func test_lamplight_gives_back_a_part_of_what_fog_takes() -> void:
	var a := u("archer")
	var clear := a.reach
	var s := _field({ archer = 1 }, { swarm = 1 })
	s.weather = GameData.WEATHER.fog
	s.apply_weather(a)
	T.ok(a.reach < clear, "fog hides")
	a.fx.lamplight = 99.0
	a.refresh_fx()
	T.near(a.reach * a.fx_reach, a.reach + (clear - a.reach) * GameData.EFFECTS.lamplight.clears, 0.05, "half of it back")


## Every new troop that strikes or shoots is seen doing it: a real battle through BattleView.sync, looked up in the real renderer.
func test_their_blows_and_shots_are_seen() -> void:
	for c: Array in [["thorn_thrower", 12.0], ["ash_arbalest", 30.0], ["longshot", 40.0], ["mortar", 40.0], ["boiler_wagon", 20.0], ["ember_censer", 40.0], ["axe_lord", 3.0], ["buckler_man", 3.0], ["boar_pack", 3.0], ["bone_giant", 4.0], ["well_thing", 4.0]]:
		var key: String = c[0]
		var s := _field({ key: 1 }, { colossus = 1 }, c[1])
		var v := BattleView.new()
		tree.root.add_child(v)
		v.setup(s, [Color.BLUE, Color.RED] as Array[Color])
		var id: int = s.units.filter(func(o: SimUnit) -> bool: return o.key == key)[0].id
		var want := GameData.clip_for(GameData.rig_of(key), GameData.attack_clip_of(key))
		var ids := [want]
		for alt: String in GameData.ANIM[want].get("alts", []):
			ids.append(alt)
		if want == "sword":
			ids.append("strike_up") # the foe here is a giant (note 203)
		var seen := false
		for i in 900:
			s.step()
			v.sync(1.0, BattleSim.STEP)
			if v.renderer.man(id).get("clip", "") in ids:
				seen = true
				break
		T.ok(seen, "%s plays %s in a battle" % [key, want])
		v.free()
