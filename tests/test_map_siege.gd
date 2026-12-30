extends RefCounted
## The siege on the campaign map's army panel (phase 9 UI Task 3): the siege mark on the map, food / ladders / turns as
## icon chips, the Assault and Sally out buttons (shown for whichever faction a person controls and whose turn it is).

const SCREEN := Rect2(0, 0, 1280, 800)
const TOWN := 3 # Duskhallow: the Dead's walled town; the Humans' army (id 0) starts three steps away at node 9
const HOME := 0 # Harrowgate, the Humans' walled city; the Dead's army can be put on node 4 to besiege it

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


func _map(c: Campaign) -> MapScreen:
	var m := MapScreen.new()
	vp.add_child(m)
	m.open(c)
	return m


## The Humans' army besieges Duskhallow.
func _besieging() -> Campaign:
	var c := Campaign.create(1)
	c.state.armies[0].cell = c.node_cell(9)
	c.move_to_node(0, TOWN)
	return c


## A Dead army of 300 besieges Harrowgate (the Humans' own city), the Humans' turn.
func _besieged() -> Campaign:
	var c := Campaign.create(1)
	var id := c.add_army(1, 4, { swarm = 300 })
	c.state.armies[c.army_index(id)].points = CampaignData.ARMY_POINTS * 10.0
	c.move_to_node(id, HOME)
	return c


func _focus(m: MapScreen, node: int) -> void:
	m.focus_node(node)
	await tree.process_frame


func _chip_text(m: MapScreen, chip: String) -> String:
	var n := m.find_child(chip, true, false)
	return "" if n == null else (n.find_child("Count", true, false) as Label).text


func _widgets(root: Node, out: Array[Control] = []) -> Array[Control]:
	for ch in root.get_children():
		if (ch is Label or ch is Button) and (ch as Control).is_visible_in_tree():
			out.append(ch)
		_widgets(ch, out)
	return out


func test_a_besieged_city_shows_the_siege_mark() -> void:
	var c := _besieging()
	var m := _map(c)
	var city := c.besieged_city(0)
	for i: int in m._view._town_nodes:
		T.eq(m._view._town_nodes[i].node.has_node("Siege"), i == city, "town %d: only the besieged one has a camp round it" % i)
	var town: Node3D = m._view._town_nodes[city].node
	T.ok(m._view.army_node(0).position.distance_to(town.position) > 20.0, "the besieging hero stands before the town, not in it")
	T.eq(m._plates[city].siege_text, ArmyPanel.assault_text(c, city), "the plate says when the assault can be")
	T.ok(m._plates[city].siege_text.begins_with("Assault in "), "in so many turns: %s" % m._plates[city].siege_text)
	var row := m._ribbon.find_child("Siege%d" % city, true, false) as Button
	T.ok(row != null and row.tooltip_text.contains("Assault in "), "and so does the list at the left")
	c.state.cities[city].siege.ladder_points = CampaignData.LADDER_COST * CampaignData.LADDERS_TO_ASSAULT
	m.refresh()
	T.eq(m._plates[city].siege_text, "Assault ready", "two ladders stand")
	var quiet := _map(Campaign.create(1))
	T.ok(quiet._view._town_nodes.values().all(func(e: Dictionary) -> bool: return not e.node.has_node("Siege")), "no camp without a siege")


## Who is besieged sees it on the map; a faction that cannot see the town does not.
func test_the_besieged_sees_it_and_a_stranger_does_not() -> void:
	var c := _besieged()
	var m := _map(c)
	var city := c.state.city_at_cell(c.node_cell(HOME))
	T.eq(m._plates[city].siege_text, "Besieged", "the owner is told")
	T.ok(m._view._town_nodes[city].node.has_node("Siege"), "and sees the camp")
	var far := _besieging()
	var n := far.state.city_at_cell(far.node_cell(TOWN))
	T.ok(m.siege_seen(city, 0) and _map(far).siege_seen(n, 0), "owner and besieger know")
	T.ok(not _map(Campaign.create(1)).siege_seen(n, 0), "nothing to know without one")


func test_the_besieger_sees_food_ladders_and_assault() -> void:
	var c := _besieging()
	var m := _map(c)
	await _focus(m, TOWN)
	T.eq(_chip_text(m, "Food"), str(CampaignData.FOOD.town), "food left, as a number")
	T.eq(
		_chip_text(m, "Ladders"),
		"0 / %d" % CampaignData.LADDERS_TO_ASSAULT,
		"ladders built and needed",
	)
	T.eq(_chip_text(m, "Turns"), "0", "turns of siege")
	var b := m.assault_button()
	T.ok(b.is_visible_in_tree(), "Assault shows for the besieger")
	T.ok(b.disabled, "disabled below the ladders needed")
	T.ok(not m.sally_button().is_visible_in_tree(), "no Sally out for the besieger")
	c.state.cities[TOWN].siege.ladder_points = CampaignData.LADDER_COST * CampaignData.LADDERS_TO_ASSAULT
	m.refresh()
	T.ok(not b.disabled, "enabled at the ladders needed")
	T.eq(_chip_text(m, "Ladders"), "2 / 2", "two built")
	b.pressed.emit()
	T.eq(c.state.pending_battle.get("kind"), "siege", "Assault storms the city")


## Owner note 206: with no ladders an engine opens the assault, riders do not.
func test_a_ram_lets_the_besieger_assault_at_once_riders_do_not() -> void:
	for key: String in ["charger", "ram"]:
		var c := _besieging()
		c.state.armies[0].regiments = c.state.new_regiments({ key: 1 })
		var m := _map(c)
		await _focus(m, TOWN)
		T.eq(m.assault_button().disabled, key == "charger", "%s with no ladders" % key)


func test_starving_shows_zero_food() -> void:
	var c := _besieging()
	c.state.cities[TOWN].food = 0
	var m := _map(c)
	await _focus(m, TOWN)
	T.eq(_chip_text(m, "Food"), "0", "no food")
	T.ok(
		(m.find_child("Food", true, false) as Control).tooltip_text.contains("Starving"),
		"the tooltip says so",
	)


func test_the_besieged_owner_sees_sally_out_not_assault() -> void:
	var c := _besieged()
	var m := _map(c)
	await _focus(m, HOME)
	var b := m.sally_button()
	T.ok(b.is_visible_in_tree() and not b.disabled, "Sally out for the city's owner")
	T.ok(not m.assault_button().is_visible_in_tree(), "no Assault for the defender")
	T.eq(
		_chip_text(m, "Food"),
		str(CampaignData.FOOD[c.state.cities[HOME].size]),
		"its food shows too",
	)
	b.pressed.emit()
	T.ok(c.state.pending_battle.get("sally", false), "Sally out starts a sally")
	T.ok(not b.is_visible_in_tree() or b.disabled, "no second sally")


func test_no_siege_buttons_without_a_siege() -> void:
	var m := _map(Campaign.create(1))
	await _focus(m, HOME)
	T.ok(not m.assault_button().is_visible_in_tree(), "no Assault")
	T.ok(not m.sally_button().is_visible_in_tree(), "no Sally out")


## The besieger's army panel says how the ladders come on (the old "next step" box is gone, phase 9 UI Task 3).
func test_the_ladder_chip_explains_the_siege() -> void:
	var c := _besieging()
	var m := _map(c)
	m.select_army(0)
	await tree.process_frame
	var tips := ""
	for ch in (m.find_child("ArmyPanel", true, false) as ArmyPanel)._chips.find_children("*", "Control", true, false):
		tips += (ch as Control).tooltip_text + " "
	T.ok(tips.contains("Ladders built"), "the ladder chip explains itself: " + tips)


func test_every_unit_has_an_icon() -> void:
	for key: String in GameData.UNITS:
		var u: Dictionary = GameData.UNITS[key]
		if u.cls == "structure":
			continue
		T.ok(InkIcons.has(u.get("icon", "")), "unit '%s' has a drawn icon" % key)
	for k in ["food", "ladder", "banner", "march"]:
		T.ok(InkIcons.has(k), "symbol " + k)


func test_the_siege_panel_is_readable_and_on_screen() -> void:
	for case: Array in [[_besieging(), TOWN], [_besieged(), HOME]]:
		var m := _map(case[0])
		await _focus(m, case[1])
		var seen := 0
		var panel: Control = m.find_child("ArmyPanel", true, false)
		var box := panel.get_global_rect()
		var scroll := _first_scroll(panel)
		for w in _widgets(m):
			seen += 1
			T.ok(w.get_theme_font_size(&"font_size") >= 18, "font size of '%s'" % w.get("text"))
			if not scroll.is_ancestor_of(w): # what is in the list scrolls and may lie below the screen
				T.ok(SCREEN.encloses(w.get_global_rect()), "'%s' on screen" % w.get("text"))
		T.ok(seen > 0, "has text")
		for w in _widgets(panel):
			var r := w.get_global_rect()
			T.ok(
				r.position.x >= box.position.x
				and r.end.x <= box.end.x,
				"'%s' inside the panel's width: %s" % [w.get("text"), r],
			)
			if not scroll.is_ancestor_of(w): # what is in the list scrolls; the rest stays in the panel
				T.ok(
					box.encloses(r),
					"'%s' inside the panel: %s" % [w.get("text"), r],
				)
		T.ok(box.encloses(scroll.get_global_rect()), "the list is inside the panel")


func _first_scroll(root: Node) -> Control:
	for ch in root.get_children():
		if ch is ScrollContainer:
			return ch
		var f := _first_scroll(ch)
		if f != null:
			return f
	return null


func test_leave_siege_confirm() -> void:
	var c := _besieging()
	c.state.armies[0].points = CampaignData.ARMY_POINTS * 10.0
	c.siege_of(TOWN).ladder_points = CampaignData.LADDER_COST
	var m := _map(c)
	m.selected = 0
	m._activate(9)
	T.ok(m.confirm_open, "moving the only besieger off asks")
	T.eq(c.state.armies[0].cell, c.node_cell(TOWN), "nothing moved yet")
	m._no.pressed.emit()
	T.ok(not m.confirm_open, "Stay closes it")
	T.eq(c.state.armies[0].cell, c.node_cell(TOWN), "the army stays")
	T.ok(not c.siege_of(TOWN).is_empty(), "the siege goes on")
	m.selected = 0
	m._activate(9)
	m._yes.pressed.emit()
	T.eq(c.state.armies[0].cell, c.node_cell(9), "Leave marches")
	T.ok(c.siege_of(TOWN).is_empty(), "the siege and its ladders are gone")


func test_a_second_besieger_staying_asks_nothing() -> void:
	var c := _besieging()
	var id := c.add_army(0, 9, { swarm = 20 })
	c.move_to_node(id, TOWN)
	T.eq(c.siege_of(TOWN).armies.size(), 2, "setup: two besiegers")
	c.state.armies[0].points = CampaignData.ARMY_POINTS * 10.0
	var m := _map(c)
	m.selected = 0
	m._activate(9)
	T.ok(not m.confirm_open, "no confirm")
	T.eq(c.state.armies[0].cell, c.node_cell(9), "it left")
	T.ok(not c.siege_of(TOWN).is_empty(), "the siege goes on")


func test_ladder_chip_tooltip_and_eta_text() -> void:
	var c := _besieging()
	var m := _map(c)
	await _focus(m, TOWN)
	var tip := (m.find_child("Ladders", true, false) as Control).tooltip_text
	T.ok(tip.contains("per turn") and tip.contains("next in"), "the tooltip says how fast: " + tip)
	T.ok(ArmyPanel.ladder_eta_text(c, TOWN).contains("per turn"), "the siege line text")
