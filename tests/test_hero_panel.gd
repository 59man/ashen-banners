extends RefCounted
## Phase D Part 2 Task 7: the hero card (ui/hero_panel.gd) and the campaign's equip / unequip rules. Needs the tree: a
## real click and drag go through the viewport.

var tree: SceneTree
var vp: SubViewport


func needs_tree() -> bool:
	return true


func setup() -> void:
	Controls.ensure()
	vp = SubViewport.new()
	vp.size = Vector2i(1280, 800)
	tree.root.add_child(vp)


func teardown() -> void:
	vp.free()


## A panel on the Humans' start army (Campaign.create builds the champion).
func _panel(c: Campaign) -> HeroPanel:
	var p := HeroPanel.new()
	vp.add_child(p)
	p.show_army(c, c.state.armies[0].id)
	return p


func _click(control: Control) -> void:
	var at := control.get_global_rect().get_center()
	for down in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = down
		e.position = at
		e.global_position = at
		vp.push_input(e, true)


## A press on `from` and a release on `to` (a drag).
func _drag(from: Control, to: Control) -> void:
	var a := from.get_global_rect().get_center()
	var b := to.get_global_rect().get_center()
	for e: Array in [[a, true], [b, false]]:
		var m := InputEventMouseButton.new()
		m.button_index = MOUSE_BUTTON_LEFT
		m.pressed = e[1]
		m.position = e[0]
		m.global_position = e[0]
		vp.push_input(m, true)


func test_hero_card_numbers_from_effect() -> void:
	var c := Campaign.create(1)
	var rec: Dictionary = c.state.armies[0].champion
	Heroes.wear(rec, "iron_wall") # shield: army_armour 1, army_morale 0.1
	rec.skills.append("forced_march") # points 2
	var p := _panel(c)
	var e := Heroes.effect(rec)
	var t := p.effect_text()
	T.ok(t.contains("Hero: +%d%% damage" % roundi(float(e.hero_dmg) * 100.0)), "the type's own start: " + t)
	T.ok(t.contains("+%d armour" % int(e.army_armour)), "the gear's armour: " + t)
	T.ok(t.contains("+%d%% morale" % roundi(float(e.army_morale) * 100.0)), "the gear's morale: " + t)
	T.ok(t.contains("+%d movement points" % int(e.points)), "the skill's movement: " + t)
	T.ok(not t.contains("strong") and not t.contains("weak"), "plain numbers, no strong / weak words: " + t)
	T.eq(p.level_text(), "Level 1", "the level")
	T.near(p.xp_share(), 0.0, 0.001, "no experience yet")
	T.eq(p.worn("shield"), "iron_wall", "the shield is worn")
	T.eq(p.skill_count(), 2, "the skill and the Captain's ability icons")
	p.free()


func test_equip_and_unequip() -> void:
	var c := Campaign.create(1)
	var id: int = c.state.armies[0].id
	var rec: Dictionary = c.state.armies[0].champion
	Heroes.wear(rec, "oathbreaker_axe") # a weapon: the weapon slot is empty, so it is worn
	Heroes.wear(rec, "warden_glaive") # another weapon: to the pack
	T.ok(not c.equip(id, 0, "helmet"), "a weapon does not go into the helmet slot")
	T.ok(c.equip(id, 0, "weapon"), "the pack weapon goes into the weapon slot")
	T.eq(rec.gear.weapon, "warden_glaive", "the new weapon is worn")
	T.eq(rec.pack[0], "oathbreaker_axe", "the old one swapped into the pack")
	T.ok(c.unequip(id, "weapon"), "and comes off again")
	T.eq(rec.gear.has("weapon"), false, "the slot is empty")
	T.ok(rec.pack.has("warden_glaive"), "the worn item went to the pack")
	T.ok(not c.unequip(id, "helmet"), "an empty slot has nothing to take off")
	T.ok(not c.equip(id, 99, "weapon"), "no such pack index")
	T.ok(not c.equip(9999, 0, "weapon"), "no such army")


func test_a_full_pack_keeps_the_item_worn() -> void:
	var c := Campaign.create(1)
	var id: int = c.state.armies[0].id
	var rec: Dictionary = c.state.armies[0].champion
	Heroes.wear(rec, "oathbreaker_axe") # weapon worn
	Heroes.wear(rec, "oaken_targe") # shield worn
	Heroes.wear(rec, "warden_glaive") # weapon slot full: to the pack
	Heroes.wear(rec, "rusted_falchion") # and a third
	Heroes.wear(rec, "iron_wall") # shield slot full: to the pack
	Heroes.wear(rec, "tower_shield") # and a fourth
	T.eq(rec.pack.size(), CampaignData.HERO_PACK, "the pack is full")
	T.ok(not c.unequip(id, "weapon"), "a full pack keeps the worn item on")
	T.ok(c.equip(id, 0, "weapon"), "but a pack item may still swap into a slot")
	T.eq(rec.gear.weapon, "warden_glaive", "the swapped-in weapon is worn")
	T.eq(rec.pack.size(), CampaignData.HERO_PACK, "the pack stays full (a swap)")


func test_a_click_moves_an_item_between_the_pack_and_a_slot() -> void:
	var c := Campaign.create(1)
	var rec: Dictionary = c.state.armies[0].champion
	Heroes.wear(rec, "oathbreaker_axe") # worn
	Heroes.wear(rec, "warden_glaive") # to the pack
	var p := _panel(c)
	await tree.process_frame
	_click(p.pack_button(0))
	await tree.process_frame
	T.eq(p.worn("weapon"), "warden_glaive", "a click on a pack item wears it")
	T.eq(p.pack_items(), ["oathbreaker_axe"] as Array[String], "the worn one swapped into the pack")
	_click(p.slot_button("weapon"))
	await tree.process_frame
	T.eq(p.worn("weapon"), "", "a click on a worn item takes it off")
	T.eq(p.pack_items().size(), 2, "both items are in the pack")
	p.free()


func test_a_drag_from_the_pack_to_a_slot() -> void:
	var c := Campaign.create(1)
	var rec: Dictionary = c.state.armies[0].champion
	Heroes.wear(rec, "oathbreaker_axe") # worn
	Heroes.wear(rec, "warden_glaive") # to the pack
	var p := _panel(c)
	await tree.process_frame
	_drag(p.pack_button(0), p.slot_button("weapon"))
	await tree.process_frame
	T.eq(p.worn("weapon"), "warden_glaive", "the dragged weapon is worn")
	T.eq(p.pack_items(), ["oathbreaker_axe"] as Array[String], "the old one is in the pack")
	p.free()


func test_the_card_marks_a_pending_level() -> void:
	var c := Campaign.create(1)
	var rec: Dictionary = c.state.armies[0].champion
	var p := _panel(c)
	T.ok(not p.level_pending(), "nothing pending")
	T.ok(not p.level_button().visible, "no Level up plate")
	rec.pending = 1
	p.show_army(c, c.state.armies[0].id)
	T.ok(p.level_pending(), "the gold dot is lit")
	T.ok(p.level_button().visible, "and the Level up plate shows")
	p.free()


## BUG-15: Enter on a focused gear or pack button does what a click does; the focus shows (drawn, not a stylebox).
func test_enter_equips_and_unequips() -> void:
	var c := Campaign.create(1)
	var rec: Dictionary = c.state.armies[0].champion
	Heroes.wear(rec, "oathbreaker_axe")
	Heroes.wear(rec, "warden_glaive") # to the pack
	var p := _panel(c)
	await tree.process_frame
	var pack := p.pack_button(0)
	T.eq(pack.focus_mode, Control.FOCUS_ALL, "a pack button takes the focus")
	pack.grab_focus()
	_enter()
	T.eq(p.worn("weapon"), "warden_glaive", "Enter on a pack item wears it")
	var slot := p.slot_button("weapon")
	slot.grab_focus()
	_enter()
	T.eq(p.worn("weapon"), "", "Enter on a worn item takes it off")
	p.free()


func _enter() -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = KEY_ENTER
		e.keycode = KEY_ENTER
		e.pressed = down
		vp.push_input(e, true)


## BUG-51: an ability the hero type has and a skill grants again shows once.
func test_a_repeated_ability_shows_once() -> void:
	var c := Campaign.create(1)
	var rec: Dictionary = c.state.armies[0].champion
	rec.type = "cairn_lord" # blows the war horn already
	rec.skills.append("horn_blast") # and the skill grants the war horn
	var p := _panel(c)
	await tree.process_frame
	T.eq(p.skill_count(), 2, "the skill's icon and the war horn once")
	p.free()


## BUG-51: dropping an item on a slot it does not fit says so on the slot.
func test_a_wrong_slot_drop_says_why() -> void:
	var c := Campaign.create(1)
	var rec: Dictionary = c.state.armies[0].champion
	Heroes.wear(rec, "oathbreaker_axe")
	Heroes.wear(rec, "warden_glaive") # to the pack
	var p := _panel(c)
	await tree.process_frame
	_drag(p.pack_button(0), p.slot_button("helmet"))
	T.ok("weapon" in p.slot_button("helmet").tooltip_text, "the helmet slot's tooltip names the right slot")
	p.free()


## Owner note 96: every field a hero's effect can have says whom it touches.
func test_every_effect_names_whom_it_touches() -> void:
	for f: String in Heroes.EFFECT_KEYS:
		if f in ["ability", "deathless"]:
			continue
		var words := HeroPanel.effect_words({ f: 1.0 })
		T.ok(HeroPanel.EFFECT_WHO.any(func(w: Array) -> bool: return words.begins_with(w[0] + ": +") or words.begins_with(w[0] + ": -")), "%s: %s" % [f, words])
	T.eq(HeroPanel.effect_words({ upkeep = 0.1, hero_dmg = 0.15 }), "Hero: +15% damage. Army on the map: -10% upkeep", "grouped, the discount as less")


## Owner note 175: he stands there in 3D; pointing at an item of the pack shows him with it on, a click on him plays his blow, a drag turns him.
func test_the_hero_himself() -> void:
	var c := Campaign.create(1)
	var rec: Dictionary = c.state.armies[0].champion
	Heroes.wear(rec, "oathbreaker_axe")
	Heroes.wear(rec, "warden_glaive") # to the pack
	var p := _panel(c)
	await tree.process_frame
	var s := p.stage()
	T.eq(s.rec.gear.weapon, "oathbreaker_axe", "he holds what he wears")
	_move(p.pack_button(0).get_global_rect().get_center())
	T.eq(s.rec.gear.weapon, "warden_glaive", "tries on what one points at")
	T.eq(rec.gear.weapon, "oathbreaker_axe", "only for the eye")
	_move(s.get_global_rect().get_center())
	T.eq(s.rec.gear.weapon, "oathbreaker_axe", "and stands as he is again")
	T.ok(not s.striking(), "at rest")
	_click(s)
	T.ok(s.striking(), "a click: his blow")
	var before := s.yaw
	var at := s.get_global_rect().get_center()
	s.strike()
	s._process(5.0)
	T.ok(not s.striking(), "once")
	_press(at, true)
	_move(at + Vector2(60, 0), Vector2(60, 0))
	_press(at + Vector2(60, 0), false)
	T.near(s.yaw - before, 60 * HeroStage.TURN, 0.001, "a drag turns him")
	T.ok(not s.striking(), "and is no click")
	p.free()


func test_every_effect_has_a_symbol() -> void:
	for who: Array in HeroPanel.EFFECT_WHO:
		for f: String in who[1]:
			T.ok(HeroPanel.EFFECT_ICONS[f] == "coin" or HeroPanel.EFFECT_ICONS[f] in InkIcons.KINDS, f)


func _press(at: Vector2, down: bool) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_LEFT
	e.pressed = down
	e.position = at
	e.global_position = at
	vp.push_input(e, true)


func _move(at: Vector2, by := Vector2.ZERO) -> void:
	var e := InputEventMouseMotion.new()
	e.position = at
	e.global_position = at
	e.relative = by
	vp.push_input(e, true)


## The hero's own numbers in the panel (owner note 191) are those he has in the battle, with level, skills and items; pointing at an item of
## the pack shows what it would change.
func test_his_own_numbers_are_those_of_the_battle() -> void:
	var c := Campaign.create(1)
	var rec: Dictionary = c.state.armies[0].champion
	rec.skills.append("blade_master")
	Heroes.wear(rec, "grave_plate")
	var st := BattleSetup.new()
	st.sides = [
		{ faction = "humans", controller = "ai", units = { spearman = 10 }, hero = rec.type, at = Vector2(20, 30), smithy = 1, bonus = c._hero_bonus(rec) },
		{ faction = "dead", controller = "ai", units = { spearman = 10 }, hero = "", at = Vector2(60, 30) },
	]
	st.arena = Rect2(0, 0, 80, 60)
	var hero: SimUnit = BattleSim.new(st).sides[0].hero
	var by := { }
	for r: Array in UnitStats.hero_numbers(rec.type, 1, Heroes.effect(rec)):
		by[r[0]] = r[2]
	T.eq([by.heart, by.sword, by.shield, by.boots], [hero.max_hp, hero.dmg, float(hero.armour), hero.speed], "health, damage, armour and speed as in the battle")
	T.ok(by.heart > SimUnit.from_data(rec.type, 0, Vector2.ZERO, 0).max_hp or by.sword > SimUnit.from_data(rec.type, 0, Vector2.ZERO, 0).dmg, "his skill counts")
	rec.gear.clear()
	rec.pack = ["iron_wall"]
	var p := _panel(c)
	var armour := func() -> Label: return p._stats.get_children().filter(func(n: Control) -> bool: return n.tooltip_text == "Armour")[0].get_child(1)
	var before := int(armour.call().text)
	p._try_on(p.pack_button(0))
	T.eq(int(armour.call().text), before + 1, "the shield in the pack would give one armour")
	T.eq(armour.call().get_theme_color("font_color"), UnitCard.GOOD, "shown as a gain")
	p._stand()
	T.eq(int(armour.call().text), before, "and he is as he was")
	p.free()
