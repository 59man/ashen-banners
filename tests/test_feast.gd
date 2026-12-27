extends RefCounted
## The Coiled Throne in battle (owner note 71): they eat the fallen (GameData.UNITS feeds, FEAST_*), a spell pays with a body (SPELLS bodies), poison
## that only the living feel (EFFECTS living), and mounts no wood or marsh slows (sure_foot).


func _field(mine: Dictionary, foe: Dictionary, gap := 30.0) -> BattleSim:
	var st := BattleSetup.new()
	st.arena = Rect2(0, 0, 200, 120)
	st.sides.append({ faction = "throne", controller = "ai", hero = "", units = mine, at = Vector2(80, 60) })
	st.sides.append({ faction = "humans", controller = "ai", hero = "", units = foe, at = Vector2(80 + gap, 60) })
	return BattleSim.new(st)


func _of(s: BattleSim, key: String) -> Array[SimUnit]:
	return s.units.filter(func(u: SimUnit) -> bool: return u.key == key)


func _kill(s: BattleSim, u: SimUnit, at: Vector2) -> void:
	u.pos = at
	s._die(u)


func test_a_hurt_man_eats_the_body_beside_him_once() -> void:
	var s := _field({ flayer = 2 }, { spearman = 3 }, 60.0)
	var f := _of(s, "flayer")
	_kill(s, _of(s, "spearman")[0], f[0].pos + Vector2(1, 0))
	f[1].pos = f[0].pos + Vector2(0, 1)
	s._feast()
	T.eq(s.events.filter(func(e: Dictionary) -> bool: return e.kind == "feast").size(), 0, "a whole man does not eat")
	for u in f:
		u.hp = u.max_hp * 0.3
	s._feast()
	T.eq(s.events.filter(func(e: Dictionary) -> bool: return e.kind == "feast").size(), 1, "one body feeds one")
	T.near(maxf(f[0].hp, f[1].hp), f[0].max_hp * (0.3 + GameData.UNITS.flayer.feeds), 0.01, "his share of full health")
	T.near(minf(f[0].hp, f[1].hp), f[0].max_hp * 0.3, 0.01, "the other goes hungry")


func test_bones_and_machines_feed_nobody_and_a_fighter_has_no_time() -> void:
	var s := _field({ flayer = 1 }, { swarm = 1, ram = 1, spearman = 2 }, 60.0)
	var f := _of(s, "flayer")[0]
	f.hp = f.max_hp * 0.3
	_kill(s, _of(s, "swarm")[0], f.pos)
	_kill(s, _of(s, "ram")[0], f.pos)
	T.eq(s._body_near(f.pos, 5.0), -1, "nothing there to eat")
	var spears := _of(s, "spearman")
	_kill(s, spears[0], f.pos)
	spears[1].pos = f.pos + Vector2(1, 0)
	f.target = spears[1]
	s._feast()
	T.near(f.hp, f.max_hp * 0.3, 0.01, "not with a foe on him")


func test_a_meal_frightens_the_foes_who_see_it() -> void:
	var s := _field({ flayer = 1 }, { spearman = 60, hunter = 40 }, 60.0)
	var f := _of(s, "flayer")[0]
	f.hp = f.max_hp * 0.3
	var spears := _of(s, "spearman")
	_kill(s, spears[0], f.pos)
	spears[1].pos = f.pos + Vector2(6, 0)
	s._build_grids()
	var near: Dictionary = s.sides[1].bands[spears[1].band]
	var far: Dictionary = s.sides[1].bands[_of(s, "hunter")[0].band]
	var was := [near.morale, far.morale]
	s._feast()
	T.near(was[0] - near.morale, GameData.FEAST_FEAR * GameData.MORALE.loss_scale, 0.001, "who stands near loses heart")
	T.eq(far.morale, was[1], "who is far does not")


func test_the_priestess_needs_a_body() -> void:
	var s := _field({ blood_priestess = 1, fangling = 1 }, { spearman = 2 }, 60.0)
	var p := _of(s, "blood_priestess")[0]
	var f := _of(s, "fangling")[0]
	f.pos = p.pos + Vector2(3, 0)
	f.hp = f.max_hp * 0.2
	s._build_grids()
	T.ok(not s._cast(p), "no body, no blood")
	_kill(s, _of(s, "spearman")[0], p.pos + Vector2(5, 0))
	T.ok(s._cast(p), "with one she heals")
	T.ok(f.hp > f.max_hp * 0.2, "the hurt man is better")
	f.hp = f.max_hp * 0.2
	T.ok(not s._cast(p), "the body is used up")


func test_poison_is_for_the_living() -> void:
	var s := _field({ dartman = 1 }, { swarm = 1, spearman = 1 }, 30.0)
	var d := _of(s, "dartman")[0]
	s._afflict(d, _of(s, "swarm")[0])
	T.ok(_of(s, "swarm")[0].fx.is_empty(), "not for bones")
	var t := _of(s, "spearman")[0]
	s._afflict(d, t)
	T.ok(t.fx.has("poisoned") and t.fx_speed < 1.0 and t.fx_burn > 0.0, "it slows and hurts")
	T.eq(s.events.filter(func(e: Dictionary) -> bool: return e.kind == "lit").size(), 0, "and does not burn")


func test_a_spider_does_not_mind_the_marsh() -> void:
	var s := _field({ spider_rider = 1 }, { rider = 1 }, 30.0)
	for u: SimUnit in s.units:
		u.mods = GameData.TERRAIN.marsh
		s._set_mods(u)
	var sp := _of(s, "spider_rider")[0]
	var r := _of(s, "rider")[0]
	T.near(s._speed[sp.id], sp.speed, 0.001, "as fast as on grass")
	T.ok(s._speed[r.id] < r.speed * 0.8, "a horse is slowed")


## A rider who dies on a spear wall in his own blow used to move on in that step: his body was filed in one place and lay in another, and the eater's search
## for it ended in an error.
func test_he_who_dies_in_his_own_blow_lies_where_he_fell() -> void:
	var s := _field({ flayer = 1, scaleguard = 1 }, { knight = 1 })
	var guard := _of(s, "scaleguard")[0]
	var rider := _of(s, "knight")[0]
	s.step()
	guard.shape = "spears"
	guard.facing = Vector2.RIGHT
	rider.pos = guard.pos + Vector2(s._reach[rider.id] + guard.radius - 0.05, 0) # just in reach, so he strikes and still rides on
	s._pos[rider.id] = rider.pos
	s._build_grids()
	rider.target = guard
	rider.run = 99.0
	rider.rest = 0.0
	rider.cooldown = 0.0
	rider.hp = 1.0
	rider.knock = Vector2(4, 0) # the press moves him as well
	var at := rider.pos
	s._update(rider)
	T.ok(rider.dead, "the points killed him")
	T.eq(rider.pos, at, "he lies where he fell")
