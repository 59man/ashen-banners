extends RefCounted
## What a hero looks like (HeroLook, owner note 175): every item, rank and kind of effect has its piece, and the battle and the map draw it.

func _types() -> Array:
	return GameData.UNITS.keys().filter(func(k: String) -> bool: return GameData.UNITS[k].cls == "hero" and HeroLook.has(k))


func test_every_item_rank_and_mark_has_a_piece() -> void:
	for faction: String in GameData.FACTIONS:
		for type: String in GameData.FACTIONS[faction].heroes:
			T.ok(type in _types(), type + " is made of pieces")
	for type: String in _types():
		var bare := HeroLook.pieces(Heroes.new_record(type, ""))
		for item: String in GameData.ITEMS:
			var slot: String = GameData.ITEMS[item].slot
			var rec := Heroes.new_record(type, "")
			rec.gear[slot] = item
			var seen := HeroLook.pieces(rec).filter(func(p: String) -> bool: return p.ends_with(item) and p.begins_with(slot))
			T.eq(seen.size(), 1, "%s shows his %s" % [type, item])
		for i in HeroLook.RANKS.size():
			var rec := Heroes.new_record(type, "")
			rec.level = HeroLook.RANKS[i]
			T.ok("rank_%d" % (i + 1) in HeroLook.pieces(rec), "%s at level %d" % [type, rec.level])
		for key in Heroes.EFFECT_KEYS:
			var rec := Heroes.new_record(type, "")
			rec.traits = [{ key: 0.1 }]
			T.ok("mark_" + key in HeroLook.pieces(rec), "%s is marked by %s" % [type, key])
			if key == "ability":
				continue # a name, there is no less of it
			rec.traits = [{ key: -0.1 }]
			T.eq(HeroLook.pieces(rec), bare, "%s: nothing to show off for less %s" % [type, key])
		var hurt := Heroes.new_record(type, "")
		hurt.wounded = 2
		T.ok("mark_wounded" in HeroLook.pieces(hurt), type + " wears a bandage")


## However he is dressed: one trunk, one pair of arms, one weapon, one helmet, at most one shield, all in the file.
func test_whatever_he_wears_he_is_whole() -> void:
	var by := { }
	for item: String in GameData.ITEMS:
		by.get_or_add(GameData.ITEMS[item].slot, [""]).append(item)
	for type: String in _types():
		for weapon: String in by.weapon:
			for armour: String in by.armour:
				for shield: String in by.shield:
					var rec := Heroes.new_record(type, "")
					for slot: Array in [["weapon", weapon], ["armour", armour], ["shield", shield]]:
						if slot[1] != "":
							rec.gear[slot[0]] = slot[1]
					var n := { }
					for p in HeroLook.pieces(rec):
						var kind := p.get_slice("_", 0)
						n[kind] = n.get(kind, 0) + 1
					var what := "%s with %s, %s, %s" % [type, weapon, armour, shield]
					T.eq(n.get("arms", 0), 2 if HeroLook.shoots(rec) else 1, what + ": his arms, a shooter's twice")
					for kind: String in ["head", "armour", "weapon", "helmet", "rank"]:
						T.eq(n.get(kind, 0), 1, "%s: one %s" % [what, kind])
					T.ok(n.get("shield", 0) + n.get("shieldback", 0) <= 1, what + ": one shield")


func test_a_shield_goes_on_the_back_when_both_hands_are_needed() -> void:
	var rec := Heroes.new_record("hero", "")
	rec.gear = { shield = "iron_wall", weapon = "oathbreaker_axe" }
	T.ok("shieldback_iron_wall" in HeroLook.pieces(rec) and not HeroLook.guarded(rec), "behind a two-handed axe")
	rec.gear.weapon = "rusted_falchion"
	T.ok("shield_iron_wall" in HeroLook.pieces(rec) and HeroLook.guarded(rec), "on the arm beside a one-handed blade")


## The shader takes a missing layer of bones for "bone 0 moves this": such a piece stands stiff while he strikes (the snakes, note 175).
func test_every_piece_of_a_figure_with_a_skeleton_knows_its_bones() -> void:
	for type: String in _types():
		if GameData.bones_of(type) == "":
			continue
		var all := HeroLook._meshes(type)
		var bare := all.keys().filter(func(p: String) -> bool: return not all[p].surface_get_format(0) & Mesh.ARRAY_FORMAT_CUSTOM1)
		T.eq(bare, [], type + ": pieces without bones")


## Every weapon he can carry has a blow of his own rig, or he would strike with the bare arm.
func test_a_rider_has_a_blow_for_every_weapon() -> void:
	for type: String in _types():
		for item: String in [""] + GameData.ITEMS.keys().filter(func(k: String) -> bool: return GameData.ITEMS[k].slot == "weapon"):
			var rec := Heroes.new_record(type, "")
			if item != "":
				rec.gear.weapon = item
			T.ok(GameData.clip_for(GameData.rig_of(type), HeroLook.clip(rec)) != "", "%s with %s" % [type, item])


func test_the_battle_draws_what_the_record_says() -> void:
	var c := Campaign.create(1)
	var a: Dictionary = c.state.armies[0]
	a.champion.gear = { weapon = "warden_glaive", banner = "blood_banner" }
	var setup := BattleSetup.new()
	setup.sides = [
		{ faction = "humans", hero = "hero", units = { recruit = 5 }, at = Vector2(40, 40), champion = a.champion },
		{ faction = "humans", hero = "hero", units = { recruit = 5 }, at = Vector2(60, 40) },
	]
	var sim := BattleSim.new(setup)
	var r := UnitRenderer.new()
	r.multimesh = true
	r.champions = sim.sides.map(func(s: SimSide) -> Dictionary: return s.champion)
	r.setup([Color.BLUE, Color.RED] as Array[Color])
	r.sync(sim.units, 1.0, 0.03, sim.time)
	var slots := sim.sides.map(func(s: SimSide) -> Object: return r._slots[s.hero.id])
	T.eq(slots[0].attack, "chop", "the glaive's own blow")
	for k in 2: # he rides (note 192): the blow is the rider's, and the hit of the simulation starts it
		r.play({ kind = "hit", attacker = sim.sides[k].hero.id, target = -1 })
		T.eq(slots[k].once, ["rider_chop", "rider_cleave"][k], "struck from the saddle")
	T.eq(slots[1].attack, "cleave", "no record: the Captain's sword")
	T.eq(slots[0].group.mm.mesh.get_surface_count(), HeroLook.pieces(a.champion).size(), "all his pieces")
	T.ok(slots[0].group != slots[1].group, "two Captains, two looks")
	r.free()


func test_he_stands_as_what_he_has_become() -> void:
	var rec := Heroes.new_record("hero", "")
	T.eq(HeroLook.stance(rec), "", "a new man stands as everybody")
	rec.traits = [{ army_morale = 0.1 }]
	T.eq(HeroLook.stance(rec), "proud", "a leader")
	rec.traits = [{ army_morale = 0.1 }, { hero_dmg = 0.1, hero_hp = 0.1 }]
	T.eq(HeroLook.stance(rec), "shoulder", "more of a fighter")
	rec.wounded = 1
	T.eq(HeroLook.stance(rec), "hurt", "before all else")
	for name: String in GameData.HERO_STANCES:
		var s: Dictionary = GameData.HERO_STANCES[name]
		for keys: Dictionary in [s.keys] + s.grips.values():
			for part: String in keys:
				T.ok(GameData.PARTS.has(part), "%s moves %s" % [name, part])
				T.eq(keys[part][0].slice(1), keys[part][-1].slice(1), "%s: %s ends as it begins" % [name, part])


## Every hero of every faction can stand in the panel, with pieces or without.
func test_every_hero_can_stand_in_the_panel() -> void:
	for type: String in GameData.UNITS:
		if GameData.UNITS[type].cls != "hero":
			continue
		var rec := Heroes.new_record(type, "")
		var f := HeroLook.figure(rec, Color.RED)
		T.ok(f.multimesh.mesh != null and f.multimesh.mesh.get_surface_count() > 0, type + " has a body")
		T.ok(HeroLook.seconds(rec, "blow") > 0.0 and HeroLook.seconds(rec, "idle") > 0.0, type + " stands and strikes")
		f.free()
