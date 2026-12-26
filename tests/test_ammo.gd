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
