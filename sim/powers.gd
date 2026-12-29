class_name Powers
extends RefCounted
## What the abilities of a hero do (GameData.ABILITIES, BattleSim.use_ability): the calls on his own troops, and by `kind` the skills and
## spells of owner note 110. Something that flies first or lasts waits in `BattleSim.powers` for `step`. Each use adds one `power` event
## {kind, power (the ABILITIES key), side, caster, from, at, radius, time (until it lands, or how long it lasts), points (a chain's or a
## line's men, in order), dir (the way he faces or the wind blows)} for the view.

const SHOT_AIM := 6.0 # metres round the pointer in which an aimed shot or a chain finds its foe
const TRIES := 24 # places the computer weighs up for one use
const MIN_FOES := 6 # fewer foes than this under it: the computer keeps a spell for later
const CORPSES := 5 # the computer raises the dead for this many


## Uses ability `key` of `side`'s hero at `at` (INF: where `pick` says). False when there is nothing to do.
static func use(sim: BattleSim, side: int, key: String, at: Vector2) -> bool:
	var a: Dictionary = GameData.ABILITIES[key]
	var h := sim.sides[side].hero
	if at == Vector2.INF:
		at = pick(sim, side, key)
		if at == Vector2.INF:
			return false
	if a.has("range"):
		at = h.pos + (at - h.pos).limit_length(a.range)
	var e := { kind = "power", power = key, side = side, caster = h.id, from = h.pos, at = at, radius = a.get("radius", 0.0), time = a.get("time", 0.0), points = PackedVector2Array(), dir = h.facing }
	match a.get("kind", "call"):
		"call":
			for u in sim.units:
				if u.side == side and not u.dead and u.pos.distance_squared_to(h.pos) < a.radius * a.radius:
					if (u.powder or not a.get("guns", false)) and (u.cls == "cav" or u == h or not a.get("cavalry", false)):
						sim.apply_effect(u, a.effect, a.get("guns", false))
			if not a.has("look"): # the calls of old have a sound only
				return true
		"shot":
			var t := _mark(sim, h, at)
			if t == null:
				return false
			e.at = t.pos
			e.points.append(t.pos)
			_hurt(sim, h, t, a, 1.0)
		"chain":
			var t := _mark(sim, h, at)
			if t == null:
				return false
			var hit := { }
			var k := 1.0
			while t != null and hit.size() < a.jumps:
				hit[t.id] = true
				e.points.append(t.pos)
				var from := t.pos
				_hurt(sim, h, t, a, k)
				_shake(sim, t, a, { })
				k *= a.falloff
				t = null
				for i in sim._spell_ids(from, a.jump, side, -1):
					if not hit.has(i) and (t == null or from.distance_squared_to(sim.units[i].pos) < from.distance_squared_to(t.pos)):
						t = sim.units[i]
			e.at = e.points[0]
		"line":
			var men := _in_line(sim, h, at, a)
			if men.is_empty():
				return false
			for t in men:
				e.points.append(t.pos)
				_hurt(sim, h, t, a, 1.0)
			e.at = men[-1].pos
		"strike":
			var ids := _round(sim, h, at, a)
			if ids.is_empty():
				return false
			e.at = h.pos
			for i in ids:
				var t := sim.units[i]
				if not (t.engine or t.structure or t.giant or t.cls in ["cav", "hero"]):
					t.knock = h.pos.direction_to(t.pos) * a.knock
				_hurt(sim, h, t, a, 1.0)
		"duel":
			var f := _foe_hero(sim, h, a.range)
			if f == null:
				return false
			f.duel = h.id
			f.duel_until = sim.time + a.time
			h.duel = f.id
			h.duel_until = f.duel_until
			e.at = f.pos
		"gale":
			var any := false
			for u in sim.units:
				if u.side != side and not u.dead and u.ranged and not u.mage and not u.engine and not u.structure:
					e.dir = h.pos.direction_to(u.pos)
					sim.apply_effect(u, a.effect)
					any = true
			if not any:
				return false
			e.at = h.pos
		"raise":
			var men := _fallen(sim, at, a.radius)
			if men.is_empty():
				return false
			for i in mini(men.size(), a.count):
				sim.risen[men[i].id] = true
				sim._raises.append({ key = a.unit, side = side, rk = sim._raiser_key(h), pos = men[i].pos, of = men[i].id, at = sim.time + GameData.RAISE_DELAY * (0.5 + 0.04 * i) })
		"heal", "ward":
			for i in sim._spell_ids(at, a.radius, side, 1):
				var t := sim.units[i]
				if a.has("effect"):
					sim.apply_effect(t, a.effect)
				elif not t.machine:
					t.hp = minf(t.hp + a.power * GameData.TROOP_HP_SCALE * _might(sim, side, a), t.max_hp)
		"area":
			e.time = h.pos.distance_to(at) / a.flight if a.flight > 0.0 else 0.0
			var p := { key = key, side = side, by = h.id, at = at, next = sim.time + e.time, until = -1.0 }
			if a.flight > 0.0:
				sim.powers.append(p)
			else:
				_land(sim, p)
		"zone":
			sim.powers.append({ key = key, side = side, by = h.id, at = at, next = sim.time + a.every, until = sim.time + a.time })
	sim.events.append(e)
	return true


## Everything under way: what flies lands when its time is up, a place under a spell gets its next blow.
static func step(sim: BattleSim) -> void:
	var left: Array[Dictionary] = []
	for p in sim.powers:
		if sim.time < p.next:
			left.append(p)
			continue
		_land(sim, p)
		p.next += GameData.ABILITIES[p.key].get("every", 0.0)
		if p.next <= p.until + BattleSim.STEP:
			left.append(p)
	sim.powers = left


## One blow of `p` on everyone within its radius.
static func _land(sim: BattleSim, p: Dictionary) -> void:
	var a: Dictionary = GameData.ABILITIES[p.key]
	var h := sim.units[p.by]
	var shaken := { }
	for i in sim._spell_ids(p.at, a.radius, p.side, 0 if a.get("friendly", 0.0) > 0.0 else -1):
		var t := sim.units[i]
		if t.dead: # a boiler that burst in this blow took him
			continue
		var foe: bool = t.side != p.side
		if a.power > 0.0:
			_hurt(sim, h, t, a, 1.0 if foe else a.friendly)
		if foe and not t.dead:
			if a.has("effect"):
				t.lit_by = p.by # who a fire or a poison is counted for
				sim.apply_effect(t, a.effect)
			_shake(sim, t, a, shaken)


static func _shake(sim: BattleSim, t: SimUnit, a: Dictionary, shaken: Dictionary) -> void:
	if a.has("morale") and sim.morale_on and not t.dead and not shaken.has(BattleSim.band_key(t)): # each regiment once a blow
		shaken[BattleSim.band_key(t)] = true
		sim._shake(t, a.morale)


## `t` takes the ability's power times `k`.
static func _hurt(sim: BattleSim, h: SimUnit, t: SimUnit, a: Dictionary, k: float) -> void:
	var d := Combat.spell_damage(h, t, a.power * GameData.TROOP_HP_SCALE * _might(sim, h.side, a) * k)
	if a.get("magic", false):
		d *= t.fx_magic
	sim._tally(h, t, d)
	t.hp -= d
	if t.hp <= 0.0:
		sim._die(t)


## How much stronger the side's hero makes a spell (the Ash Prophet's spell_power); 1 for a skill.
static func _might(sim: BattleSim, side: int, a: Dictionary) -> float:
	return 1.0 + float(sim.sides[side].bonus.get("spell_power", 0.0)) if a.get("magic", false) else 1.0


## The foe an aimed shot or a chain takes near `at`: a hero, then a mage, then the nearest; one that hero `h` can shoot at.
static func _mark(sim: BattleSim, h: SimUnit, at: Vector2) -> SimUnit:
	var best: SimUnit = null
	var best_d := INF
	for i in sim._spell_ids(at, SHOT_AIM, h.side, -1):
		var t := sim.units[i]
		if sim.over_wall(h, t):
			continue
		var d := t.pos.distance_to(at) - (200.0 if t.cls == "hero" else 100.0 if t.mage else 0.0)
		if d < best_d:
			best_d = d
			best = t
	return best


## The foes a spear thrown from `h` towards `at` goes through, the nearest first.
static func _in_line(sim: BattleSim, h: SimUnit, at: Vector2, a: Dictionary) -> Array[SimUnit]:
	var dir := h.pos.direction_to(at)
	var out: Array[SimUnit] = []
	for i in sim._spell_ids(h.pos, a.range, h.side, -1):
		var t := sim.units[i]
		var to := t.pos - h.pos
		if to.dot(dir) > 0.0 and absf(to.cross(dir)) <= a.width + t.radius and not sim.over_wall(h, t):
			out.append(t)
	out.sort_custom(func(x: SimUnit, y: SimUnit) -> bool: return x.pos.distance_squared_to(h.pos) < y.pos.distance_squared_to(h.pos))
	return out.slice(0, a.through)


## The foes round `h` that a blow of his whole body reaches; with `front` only those before him.
static func _round(sim: BattleSim, h: SimUnit, _at: Vector2, a: Dictionary) -> Array[int]:
	return sim._spell_ids(h.pos, a.radius, h.side, -1).filter(
		func(i: int) -> bool:
			var t := sim.units[i]
			return t.on_wall == h.on_wall and (not a.get("front", false) or h.facing.dot(h.pos.direction_to(t.pos)) > 0.3),
	)


static func _foe_hero(sim: BattleSim, h: SimUnit, r: float) -> SimUnit:
	for s in sim.sides:
		if s.index != h.side and s.hero != null and not s.hero.dead and s.hero.pos.distance_to(h.pos) <= r:
			return s.hero
	return null


## The fallen within `r` of `at` that nothing has raised yet, the nearest first.
static func _fallen(sim: BattleSim, at: Vector2, r: float) -> Array[SimUnit]:
	var out: Array[SimUnit] = []
	for u in sim.units:
		if u.dead and not (u.structure or u.machine or u.summoned or u.raised or u.giant or u.cls == "hero") and u.pos.distance_to(at) <= r and not sim.risen.has(u.id):
			out.append(u)
	out.sort_custom(func(x: SimUnit, y: SimUnit) -> bool: return x.pos.distance_squared_to(at) < y.pos.distance_squared_to(at))
	return out


## Where the computer (or a hero who fights by himself) uses ability `key` now; INF: not worth it yet. A call and a blow round him: where he stands.
static func pick(sim: BattleSim, side: int, key: String) -> Vector2:
	var a: Dictionary = GameData.ABILITIES[key]
	var h := sim.sides[side].hero
	match a.get("kind", "call"):
		"call":
			return h.pos
		"strike":
			return h.pos if _round(sim, h, h.pos, a).size() >= 3 else Vector2.INF
		"duel": # a hero whom a person steers does not listen
			var f := _foe_hero(sim, h, a.range)
			return h.pos if f != null and not (sim.sides[f.side].controller == "human" and not sim.sides[f.side].hero_auto) else Vector2.INF
		"gale":
			var n := 0
			for u in sim.units:
				n += 1 if u.side != side and not u.dead and u.ranged and u.target != null else 0
			return h.pos if n >= MIN_FOES * 3 else Vector2.INF
		"ward":
			if not sim.units.any(func(u: SimUnit) -> bool: return u.side != side and not u.dead and u.mage and u.target != null):
				return Vector2.INF
	var near: Array[Vector2] = []
	for u in sim.units:
		if u.structure or u.pos.distance_to(h.pos) > a.range:
			continue
		var fits := false
		match a.kind:
			"raise":
				fits = u.dead and not u.raised and not sim.risen.has(u.id)
			"heal":
				fits = u.side == side and not u.dead and u.hp < u.max_hp * 0.6
			"ward":
				fits = u.side == side and not u.dead
			_:
				fits = u.side != side and not u.dead and not u.routed
		if fits:
			near.append(u.pos)
	var best := Vector2.INF
	var best_n := 0.0
	for j in mini(near.size(), TRIES): # evenly over all of them, so nothing is drawn by lot
		var p := near[j * near.size() / mini(near.size(), TRIES)]
		var n := 0.0
		match a.kind:
			"raise":
				n = _fallen(sim, p, a.radius).size() + MIN_FOES - CORPSES
			"heal":
				for i in sim._spell_ids(p, a.radius, side, 1):
					n += 1.0 if sim.units[i].hp < sim.units[i].max_hp * 0.6 else 0.0
			"ward":
				n = sim._spell_ids(p, a.radius, side, 1).size()
			"shot", "chain":
				var t := _mark(sim, h, p)
				n = 0.0 if t == null else (MIN_FOES * (3.0 if t.cls == "hero" else 2.0 if t.mage or t.giant else 1.0))
			"line":
				n = _in_line(sim, h, p, a).size() + MIN_FOES - 3.0
			_:
				for i in sim._spell_ids(p, a.radius, side, 0):
					n += 1.0 if sim.crowd.side(i) != side else (-2.0 if a.get("friendly", 0.0) > 0.0 else 0.0)
				if a.radius < 4.0: # a small place: no crowd fits into it
					n += MIN_FOES - 3.0
		if n > best_n:
			best_n = n
			best = p
	return best if best_n >= MIN_FOES else Vector2.INF
