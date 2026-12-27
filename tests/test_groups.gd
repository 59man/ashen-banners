extends RefCounted
## Phase 7 Task 9 (Ruling 16): control groups up to eight. Slots 1 to 6 start from GameData.CLASSES (4 is All), 7 to 9 empty;
## a card shows only for a slot with men.
## Review Focus 5: D-pad 1 to 4 unchanged, Ctrl+N over a default slot.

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


## A battle (deployment over) in which side 0 has `units`; the other side is the roster's.
func start(units: Dictionary) -> Battle:
	var setup := Presets.make("roster", 1)
	setup.sides[0].units = units
	var b: Battle = load("res://game/battle.tscn").instantiate()
	vp.add_child(b)
	b.start(setup)
	b._deploy_done()
	b.hud.refresh_bar()
	return b


## Phase D2 Task 9: groups start empty; these tests need class-following groups (as the old defaults), so they set them.
func classes(b: Battle) -> void:
	b.group_slots = { 1: "inf", 2: "rng", 3: "cav", 4: "all", 5: "mage", 6: "siege" }
	b.hud.refresh_bar()


func press(key: Key, ctrl := false) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = key
		e.keycode = key
		e.ctrl_pressed = ctrl
		e.pressed = down
		vp.push_input(e, true)


func shown(b: Battle) -> Array:
	b.hud.refresh_bar()
	var out := []
	for i in range(1, Controls.GROUP_SLOTS + 1):
		if b.hud.bar.regiment_cards().any(func(c: UnitCard) -> bool: return c.group_number == i):
			out.append(i)
	return out


func test_groups_start_empty_and_the_cards_are_ungrouped() -> void:
	var b := start({ recruit = 10, hunter = 10, squire = 10, lamp_sister = 4, ram = 2 })
	T.eq(shown(b), [], "no numbered box in a new battle")
	T.ok(b.group_slots.is_empty(), "no group at all")
	T.ok(b.hud.bar.regiment_cards().all(func(c: UnitCard) -> bool: return c.group_number == 0), "every regiment is ungrouped")


func test_a_class_group_has_no_box_for_a_class_with_no_men() -> void:
	var b := start({ recruit = 10, spearman = 10 })
	classes(b)
	T.eq(shown(b), [1], "no box for a class with no men")


func test_dpad_keeps_the_first_four() -> void:
	for i in 9:
		var pads := InputMap.action_get_events(Controls.SELECT[i]).filter(func(e: InputEvent) -> bool: return e is InputEventJoypadButton)
		T.eq(pads.size(), 1 if i < 4 else 0, "select_%d pad buttons" % (i + 1))




func test_ctrl_number_over_a_default_slot_replaces_it() -> void:
	var b := start({ recruit = 20, hunter = 10, lamp_sister = 3 })
	classes(b)
	var ids: Array[int] = b.sim.group_ids(0, "inf").slice(0, 4)
	b.select_units(ids)
	press(KEY_5, true)
	T.eq(b.group_slots[5], ids, "Ctrl+5 saved four infantry over the mages")
	b.select_units([] as Array[int])
	press(KEY_5)
	T.eq(b.selection, ids, "5 selects them")
	b.hud.refresh_bar()
	T.eq(shown(b), [2, 5], "the badge 5 sits on them, 1 has no regiment left")


## Owner note 62: Ctrl + A takes the whole army with engines and the Captain, Ctrl + a class's key that class; Shift adds, and the
## same letter without Ctrl still does its own thing.
func test_ctrl_keys_and_buttons_select_all_of_a_kind() -> void:
	var b := start({ spearman = 20, archer = 20, rider = 10, ram = 1 })
	var press := func(k: Key, ctrl: bool, shift := false) -> void:
		var e := InputEventKey.new()
		e.physical_keycode = k
		e.pressed = true
		e.ctrl_pressed = ctrl
		e.shift_pressed = shift
		b._unhandled_input(e)
	var hero: SimUnit = b.sim.sides[0].hero
	press.call(KEY_A, true)
	T.ok(hero.id in b.selection, "the Captain too")
	T.eq(b.selection.size(), b.sim.group_ids(0, "all", true).size() + 1, "the whole army")
	for c: String in ["inf", "rng", "cav", "siege"]:
		press.call(GameData.CLASSES[c].pick, true)
		T.eq(b.selection, b.sim.group_ids(0, c, true), "only " + c)
		T.ok(not b.selection.is_empty(), c + " are there")
	press.call(GameData.CLASSES.inf.pick, true)
	press.call(GameData.CLASSES.rng.pick, true, true)
	T.eq(b.selection.size(), b.sim.group_ids(0, "inf", true).size() + b.sim.group_ids(0, "rng", true).size(), "Shift adds")
	var before := b.selection.duplicate()
	press.call(GameData.CLASSES.mage.pick, true)
	T.eq(b.selection, before, "no mages: nothing changes")
	T.eq(b.blades_of(b.selection), 0, "Ctrl + R did not draw blades")
	var shown := {}
	for p: Button in b.hud._picks.get_children():
		if p.visible:
			shown[p.get_meta(&"class")] = p
	T.eq(shown.keys(), ["all", "inf", "rng", "cav", "siege"], "a button for each kind in the army")
	shown.cav.pressed.emit()
	T.eq(b.selection, b.sim.group_ids(0, "cav", true), "the button does the same")


## Owner notes 17 and 63: one click on the Captain's portrait selects him and brings the camera to him; Shift only adds him.
func test_the_captains_portrait_selects_him_and_brings_the_camera() -> void:
	var b := start({ recruit = 20 })
	var hero: SimUnit = b.sim.sides[0].hero
	b.camera.focus = hero.pos + Vector2(60, 20)
	var far: Vector2 = b.camera.focus
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	var face: Control = b.hud._captain._portrait
	face.gui_input.emit(click)
	T.eq(b.selection, [hero.id] as Array[int], "he is selected")
	T.eq(b.camera.focus, hero.pos, "the camera comes to him")
	b.camera.focus = far
	b.select_units(b.sim.group_ids(0, "inf"))
	var n: int = b.selection.size()
	click.shift_pressed = true
	face.gui_input.emit(click)
	T.eq(b.selection.size(), n + 1, "Shift adds him")
	T.eq(b.camera.focus, far, "and leaves the camera")


## Owner note 22: bow or blade by key and plate, only for shooters, with a mark on the card.
func test_shooters_change_between_bow_and_blade() -> void:
	var b := start({ recruit = 10, archer = 20 })
	b.select_units(b.sim.group_ids(0, "inf"))
	b.hud.refresh_bar()
	T.eq(b.blades_of(b.selection), -1, "no shooter selected")
	var ids: Array[int] = b.sim.group_ids(0, "rng")
	b.select_units(ids)
	b.hud.refresh_bar()
	T.ok(not b.hud.bar.plate(&"blades").disabled, "the plate works for shooters")
	var u: SimUnit = b.sim.units[ids[0]]
	var was := [u.dmg, u.reach, u.min_reach, u.attack_time]
	press(KEY_R)
	T.ok(ids.all(func(id: int) -> bool: return not b.sim.units[id].ranged), "R draws the blades of the regiment")
	T.eq([u.dmg, u.reach, u.attack_time], [u.melee_dmg, GameData.SHOOTER_MELEE_REACH, GameData.BLADE_TIME], "a melee man")
	b.hud.refresh_bar()
	T.eq(b.hud.bar.plate(&"blades").kind, "bow", "the plate offers the bow")
	var card: Dictionary = b.hud.cards().filter(func(c: Dictionary) -> bool: return c.key == "archer")[0]
	T.ok("sword" in card.marks, "a mark on the card")
	b.hud.bar.plate(&"blades").pressed.emit()
	T.eq([u.dmg, u.reach, u.min_reach, u.attack_time], was, "the bow again, as before")
	T.ok(u.ranged, "and he shoots")
	b.select_units(b.sim.group_ids(0, "inf"))
	b.hud.refresh_bar()
	var plate := b.hud.bar.plate(&"blades")
	T.ok(plate.visible and plate.disabled, "grey without shooters, in its place")
	T.ok(b.hud.bar.plate(&"free_fire").visible and b.hud.bar.plate(&"free_fire").disabled, "free fire too")


## Note 127: the run plate is a switch: lit, they run on every order until it is put out.
func test_run_plate() -> void:
	var b := start({ spearman = 20 })
	b.select_units(b.sim.group_ids(0, "inf"))
	var band: Dictionary = b.sim.sides[0].bands[b.sim.units[b.selection[0]].band]
	b.sim.order_units(0, b.selection, BattleSim.Order.HOLD, Vector2(10, 0))
	b.hud.refresh_bar()
	T.ok(not b.hud.bar.plate(&"run").lit, "they walk")
	b.hud.bar.plate(&"run").pressed.emit()
	b.hud.refresh_bar()
	T.ok(band.run and b.hud.bar.plate(&"run").lit, "lit: they run")
	b.sim.order_units(0, b.selection, BattleSim.Order.HOLD, Vector2(20, 0))
	T.ok(band.run, "on the next order too")
	b.hud.bar.plate(&"run").pressed.emit()
	b.hud.refresh_bar()
	T.ok(not band.run and not b.hud.bar.plate(&"run").lit, "out: they walk")
	b.sim.order_units(0, b.selection, BattleSim.Order.HOLD, Vector2(30, 0))
	T.ok(not band.run, "and keep walking")


## Owner note 133: the plate of the shape they stand in is lit, the banner on the field shows it, a second press puts them back in a line.
func test_shape_plates_show_what_is_on() -> void:
	var b := start({ spearman = 20, halberdier = 20 })
	var spears: Array[int] = b.sim.group_ids(0, "inf").filter(func(id: int) -> bool: return b.sim.units[id].key == "spearman")
	var all: Array[int] = b.sim.group_ids(0, "inf")
	b.sim.halt_units(0, all)
	b.select_units(all)
	var lit := func() -> Array:
		b.hud.refresh_bar()
		return GameData.SHAPES.keys().filter(func(k: String) -> bool: return b.hud.bar.plate(Controls.shape_action(k)).lit)
	var press := func(k: String) -> void: b.hud.bar.plate(Controls.shape_action(k)).pressed.emit()
	T.eq(lit.call(), ["line"], "all in line")
	press.call("spears")
	T.eq(lit.call(), ["spears"], "both kinds hold the spear wall")
	T.ok(b.sim.band_banners(0).any(func(d: Dictionary) -> bool: return d.side == 0 and d.shape == "spears"), "the banner knows it")
	b.select_units(spears)
	press.call("wall")
	T.eq(lit.call(), ["wall"], "the spearmen change to the shield wall")
	b.select_units(all)
	T.eq(lit.call(), ["wall"], "all who can take the shield wall stand in it; the spear wall is only half on")
	press.call("wall")
	T.eq(b.sim.units[spears[0]].shape, "line", "the second press: back to the line")
	b.select_units(all.filter(func(id: int) -> bool: return not id in spears))
	T.eq(lit.call(), ["spears"], "the halberdiers kept theirs")


func test_blades_close_in_and_the_computer_draws_them() -> void:
	var b := start({ archer = 20 })
	var s: BattleSim = b.sim
	var ids: Array[int] = s.group_ids(0, "rng")
	for id in ids:
		s.units[id].ammo = 0
	SideAI._blades(s, 0)
	T.ok(not s.units[ids[0]].ranged, "no shot left: the computer draws the blades")
	s.order_units(0, ids, BattleSim.Order.CHARGE)
	var foe := SideAI._nearest_foe(s, 0, s.units[ids[0]].pos)
	var far := foe.pos.distance_to(s.units[ids[0]].pos)
	var melee := 0
	for i in 30 * 60:
		s.step()
		for e in s.events:
			if e.kind == "hit" and e.attacker in ids:
				T.ok(not e.ranged, "never a shot") if e.ranged else null
				melee += 1
		if melee > 20:
			break
	T.ok(melee > 20, "they close from %.0f m and strike: %d blows" % [far, melee])
	for id in ids:
		s.units[id].ammo = 5
	for u in s.units:
		if u.side != 0:
			u.dead = true
	SideAI._blades(s, 0)
	T.ok(s.units.filter(func(u: SimUnit) -> bool: return u.id in ids and not u.dead and not u.routed).all(func(u: SimUnit) -> bool: return u.ranged), "shots and no foe near: the bows again")
