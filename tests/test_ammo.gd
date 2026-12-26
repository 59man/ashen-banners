extends RefCounted
## Audit PLAY-07: a shooter's ammunition, shots spoiled by allies in the melee, mounted shooters riding away.


func field(units: Dictionary) -> BattleSim:
	var st := BattleSetup.new()
	st.seed = 3
	st.arena = Rect2(0, 0, 160, 100)
	st.sides.append({ faction = "humans", controller = "ai", hero = "", units = units, at = Vector2(40, 50) })
	st.sides.append({ faction = "humans", controller = "ai", hero = "", units = { spearman = 1 }, at = Vector2(120, 50) })
	return BattleSim.new(st)


func of(s: BattleSim, key: String, side_id: int) -> SimUnit:
	for u in s.units:
		if u.key == key and u.side == side_id:
			return u
	return null


func test_ammo_data() -> void:
	for k: String in GameData.UNITS:
		var d: Dictionary = GameData.UNITS[k]
		if d.has("min_reach") and not d.has("spell"):
			T.ok(int(d.get("ammo", 0)) > 0, k + " has ammo")
		else:
			T.ok(not d.has("ammo"), k + " has none")


func test_shots_run_out() -> void:
	var s := field({ archer = 1 })
	var a := of(s, "archer", 0)
	var t := of(s, "spearman", 1)
	s._teleport(a, Vector2(60, 50))
	s._teleport(t, Vector2(100, 50))
	s._build_grids()
	T.eq(a.ammo, GameData.UNITS.archer.ammo, "full quiver")
	s._hit(a, t)
	T.eq(a.ammo, GameData.UNITS.archer.ammo - 1, "one shot used")
	a.ammo = 1
	s._hit(a, t)
	T.eq(a.ammo, 0, "last arrow")
	s._set_mods(a)
	T.eq(s._reach[a.id], a.min_reach, "empty: only melee reach is left")


func test_defenders_have_no_limit() -> void:
	var s := BattleSim.new(Presets.make("siege", 1, 1.0))
	for u in s.units:
		if u.side == s.defender and u.ranged and not u.structure:
			T.eq(u.ammo, -1, "defender " + u.key)
			return
	T.ok(false, "no defender shooter found")


func test_friendly_fire() -> void:
	var s := field({ archer = 1, spearman = 3 })
	var a := of(s, "archer", 0)
	var t := of(s, "spearman", 1)
	s._teleport(a, Vector2(60, 50))
	s._teleport(t, Vector2(100, 50))
	s._build_grids()
	var hp := t.hp
	s._hit(a, t)
	var clear := hp - t.hp
	for u in s.units:
		if u.key == "spearman" and u.side == 0:
			s._teleport(u, Vector2(100.5, 50))
	s._build_grids()
	t.hp = hp
	a.ammo = 5
	s._hit(a, t)
	var spoiled := hp - t.hp
	var ff := GameData.FRIENDLY_FIRE
	T.near(spoiled, clear * (1.0 - 3 * ff.per_man * ff.arc), 0.001, "three allies round the foe: an arcing shot loses a share")


func test_centaur_rides_away() -> void:
	var s := field({ centaur = 1 })
	var c := of(s, "centaur", 0)
	var t := of(s, "spearman", 1)
	s._teleport(c, Vector2(80, 50))
	s._teleport(t, Vector2(80.0 + GameData.UNITS.centaur.reach * 0.3, 50))
	s._build_grids()
	s.order_units(0, [c.id], BattleSim.Order.CHARGE)
	var d0 := c.pos.distance_to(t.pos)
	for i in 30:
		s.step()
	T.ok(c.pos.distance_to(t.pos) > d0 + 1.0, "the centaur opened the gap: %.1f -> %.1f" % [d0, c.pos.distance_to(t.pos)])


## Owner note 103: in a town, where a regiment stands loose, the men without a shot walked up to the foe while the others still shot.
func test_empty_men_stay_with_their_regiment() -> void:
	var st := Presets.make("siege", 1, 1.0)
	for side: Dictionary in st.sides:
		side.controller = "idle"
	st.sides[1 - st.defender].units = { archer = 40 }
	var s := BattleSim.new(st)
	var me := 1 - s.defender
	var men: Array[SimUnit] = []
	var ids: Array[int] = []
	for u in s.units:
		if u.side == me and u.key == "archer":
			men.append(u)
			ids.append(u.id)
		elif u.side != me and not u.structure:
			u.hp = 1e6
	T.ok(men.size() >= 20, "archers before the town: %d" % men.size())
	s.order_units(me, ids, BattleSim.Order.CHARGE)
	var far := func(k: int) -> float: # the mean way to the nearest foe of every second man
		var sum := 0.0
		for i in range(k, men.size(), 2):
			sum += men[i].pos.distance_to(s._nearest(men[i], men[i].pos).pos)
		return sum / ceili((men.size() - k) / 2.0)
	for i in 1500:
		for k in men.size():
			men[k].hp = 1e6
			men[k].ammo = 9 if k % 2 == 0 or i < 300 else 0
		s.step()
	T.ok(far.call(1) > far.call(0) - 3.0, "the empty men stay with the rest: %.1f m from the foe, the others %.1f" % [far.call(1), far.call(0)])
	var before: float = far.call(1)
	for i in 900:
		for m in men:
			m.hp = 1e6
			m.ammo = 0
		s.step()
	T.ok(far.call(1) < before - 5.0, "with no shot left they all go in: %.1f m, before %.1f" % [far.call(1), before])


## Owner note 92: mounted shooters with their blades drawn charge like cavalry; without a shot left the blades stay.
func test_mounted_shooters_charge_with_their_blades() -> void:
	for key: String in ["centaur", "centaur_bow", "pistoleer"]:
		var s := field({ key: 20 })
		var ids: Array[int] = []
		for u in s.units:
			if u.side == 0:
				ids.append(u.id)
		var c := of(s, key, 0)
		var shot := c.dmg
		s.set_blades(0, ids, true)
		T.ok(not c.ranged and c.charge > 1.5 and c.kite == 0.0, key + " rides in")
		T.near(c.dmg, GameData.dmg_of(GameData.UNITS[key].blade), 0.001, key + " has a blow of his own")
		s.set_blades(0, ids, false)
		T.ok(c.ranged and c.charge == GameData.UNITS[key].get("charge", 1.0) and c.dmg == shot, key + " shoots again as before")
		for id in ids:
			s.units[id].ammo = 0
		s._emptied.append(c.id)
		s.step()
		T.ok(not c.ranged, key + ": the last shot is gone, the blades are out")
		s.set_blades(0, ids, false)
		T.ok(not c.ranged, key + ": and stay out")


## Owner note 88: with free fire off a shooter holds his fire until he is sent at somebody; hand to hand he defends himself.
func test_free_fire_is_a_switch() -> void:
	var s := field({ archer = 20 })
	var ids: Array[int] = []
	var foe: SimUnit = of(s, "spearman", 1)
	foe.hp = 1e6
	for u in s.units:
		if u.side == 0:
			ids.append(u.id)
	s.sides[1].controller = "human"
	s.sides[0].controller = "human"
	s.order_units(0, ids, BattleSim.Order.HOLD, Vector2(80, 50))
	var shots := func(seconds: float) -> int:
		var n := 0
		for i in roundi(seconds * 30):
			s.step()
			n += s.events.filter(func(e: Dictionary) -> bool: return e.kind == "hit" and s.units[e.attacker].side == 0).size()
		return n
	s.set_free_fire(0, ids, false)
	T.eq(shots.call(12.0), 0, "they hold their fire")
	s.set_free_fire(0, ids, true)
	T.ok(shots.call(8.0) > 0, "on: they shoot at what is in reach")
	s.set_free_fire(0, ids, false)
	T.ok(s.attack(0, ids, BattleSim.band_key(foe)), "sent at him")
	T.ok(shots.call(8.0) > 0, "they shoot at whom they are sent at")


## With arrows left, archers told to attack with their blades stood at bow range and did nothing.
func test_blades_close_in_on_an_attack() -> void:
	var s := field({ archer = 20 })
	var ids: Array[int] = []
	for u in s.units:
		if u.side == 0:
			ids.append(u.id)
		u.hp = 1e6
	s.sides[0].controller = "human"
	s.sides[1].controller = "human"
	s.set_blades(0, ids, true)
	s.attack(0, ids, BattleSim.band_key(of(s, "spearman", 1)))
	for i in 30 * 20:
		s.step()
	T.ok(of(s, "archer", 0).pos.distance_to(of(s, "spearman", 1).pos) < 8.0, "hand to hand: %.1f m" % of(s, "archer", 0).pos.distance_to(of(s, "spearman", 1).pos))
