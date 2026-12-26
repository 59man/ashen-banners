extends RefCounted
## What a player reads off his regiments in battle: damage and kills (note 114), shots left (95), how far a volley cart fires (86, 113).


func test_the_tally_counts_foes_only_and_no_more_than_they_had() -> void:
	var s := BattleSim.new(Presets.make("field", 1))
	var own: Array = s.units.filter(func(u: SimUnit) -> bool: return u.side == 0 and u.band != -1)
	var foes: Array = s.units.filter(func(u: SimUnit) -> bool: return u.side == 1 and u.band != -1)
	var k := BattleSim.band_key(own[0])
	var hp: float = foes[0].hp
	s._tally(own[0], foes[0], hp * 0.5)
	T.eq(s.tally[k], Vector2(hp * 0.5, 0), "a wound")
	s._tally(own[0], foes[0], hp * 3.0)
	T.ok(s.tally[k].is_equal_approx(Vector2(hp * 1.5, 1)), "a killing blow counts what he had left, and the man")
	s._tally(own[0], own[1], 50.0)
	T.ok(s.tally[k].is_equal_approx(Vector2(hp * 1.5, 1)), "an own man hit is no merit")


func test_a_fought_battle_fills_the_tally() -> void:
	var s := BattleSim.new(Presets.make("skirmish", 1))
	for i in 2400:
		s.step()
	var killed := [0, 0]
	for k: int in s.tally:
		killed[0 if k < BattleSim.BAND_KEY - 1 else 1] += int(s.tally[k].y)
	for side in 2:
		var dead := s.units.filter(func(u: SimUnit) -> bool: return u.side != side and u.dead and not u.structure).size()
		T.ok(killed[side] > 0 and killed[side] <= dead, "side %d: %d kills told, %d foes dead" % [side, killed[side], dead])


func test_banners_tell_the_viewer_his_own_shots() -> void:
	var s := BattleSim.new(Presets.make("field", 1))
	var shooters: Array = s.units.filter(func(u: SimUnit) -> bool: return u.side == 0 and u.ammo > 0)
	var k := BattleSim.band_key(shooters[0])
	for u: SimUnit in shooters:
		if BattleSim.band_key(u) == k:
			u.ammo = 0
	for d in s.band_banners(0):
		if d.key == k:
			T.eq(d.ammo, 0.0, "an empty regiment")
		elif d.side == 1:
			T.eq(d.ammo, -1.0, "the foe's shots stay hidden")


func test_a_name_panel_never_leaves_the_screen_or_covers_its_card() -> void:
	var room := Vector2(1422, 800)
	for size: Vector2 in [Vector2(200, 60), Vector2(300, 460), Vector2(300, 640)]:
		for x in range(0, 1340, 60):
			for y in range(0, 700, 50):
				var card := Rect2(x, y, 72, 96)
				var panel := Rect2(UnitCard.panel_place(card, size, room), size)
				if not Rect2(Vector2.ZERO, room).encloses(panel) or panel.intersects(card):
					T.ok(false, "card %s, panel %s" % [card, panel])
					return
	T.ok(true, "at every place")


func test_the_panel_names_shots_damage_and_kills() -> void:
	var words := func(d: Dictionary) -> String: return str(CommandBar.panel_rows(d))
	var text: String = words.call({ key = "archer", men = 10, full = 10, shots = 3, shots_full = 20, tally = Vector2(1234.4, 7) })
	for w in ["3 / 20 shots", "1234 damage", "7 killed"]:
		T.ok(w in text, w)
	T.ok(not "shots" in words.call({ key = "spearman", men = 10, full = 10 }), "no shots on a spearman")
	T.eq([CommandBar.ammo_level(0, 20), CommandBar.ammo_level(4, 20), CommandBar.ammo_level(5, 20)], [0, 1, 2], "empty, low, enough")
