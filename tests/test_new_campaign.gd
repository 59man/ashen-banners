extends RefCounted
## The new campaign screen (phase 8 Part 1 Task 2): the size, one row a campaign faction (Person / Computer / Absent,
## the person's rows stepping the faction's starting hero types), the difficulty, the preview and legend of the present
## factions; Start's campaign carries the choices and no widget leaves the 1920x1080 screen.

const SCREEN := Rect2(0, 0, 1920, 1080)

var tree: SceneTree
var vp: SubViewport


func needs_tree() -> bool:
	return true


func setup() -> void:
	Controls.ensure()
	vp = SubViewport.new()
	vp.size = Vector2i(1920, 1080)
	tree.root.add_child(vp)


func teardown() -> void:
	vp.free()


func _screen() -> NewCampaign:
	var n: NewCampaign = load("res://game/new_campaign.tscn").instantiate()
	vp.add_child(n)
	return n


func test_defaults() -> void:
	var n := _screen()
	T.eq(n.size_key, "medium", "medium by default")
	T.eq(n.difficulty, "normal", "normal difficulty by default")
	T.eq(n.rows.size(), GameData.campaign_factions().size(), "one row a campaign faction")
	T.eq(n.rows[0].controller, "human", "the first faction is the person's")
	T.eq(n.rows[0].hero, NewCampaign._default_hero(n.rows[0].key), "at its starting hero")
	for i in range(1, n.rows.size()):
		T.eq(n.rows[i].controller, "ai" if i < n._top() else "absent", "the rest are the computer's, as many as the map takes")
	T.ok(n.can_start(), "two factions present and a person: Start is on")


func test_the_size_steps_and_wraps() -> void:
	var n := _screen()
	n.button("size").pressed.emit()
	T.eq(n.size_key, "large", "a click steps the size on")
	n._step_size(1)
	T.eq(n.size_key, "small", "the sizes wrap")


func test_left_and_right_keys_step() -> void:
	var n := _screen()
	var e := InputEventAction.new()
	e.action = &"ui_left"
	e.pressed = true
	n.button("size").gui_input.emit(e)
	T.eq(n.size_key, "small", "left steps the size back")
	e.action = &"ui_right"
	n.button("size").gui_input.emit(e)
	T.eq(n.size_key, "medium", "right steps it on")


func test_rows_step_and_the_start_guard() -> void:
	var n := _screen()
	n._step_row(0, 1)
	T.eq(n.rows[0].controller, "ai", "You steps to Computer")
	T.eq(n.human_count(), 0, "no person is left")
	T.ok(not n.can_start(), "Start is off with no person")
	n._step_row(0, 1)
	T.eq(n.rows[0].controller, "absent", "Computer steps to Absent")
	n._step_row(0, 1)
	T.eq(n.rows[0].controller, "human", "Absent steps back to You")
	T.ok(n.can_start(), "Start is on again")
	for r in range(1, n.rows.size()): # every other faction: Computer steps to Absent
		if n.rows[r].controller == "ai":
			n._step_row(r, 1)
	T.eq(n.rows[1].controller, "absent", "the second faction steps to Absent")
	T.eq(n.present_count(), 1, "one faction present")
	T.ok(not n.can_start(), "at least two factions are needed")


func test_a_click_on_a_picture_chooses_the_hero() -> void:
	var n := _screen()
	var heroes: Array = GameData.FACTIONS[n.rows[0].key].heroes
	T.eq(n.rows[0].hero, NewCampaign._default_hero(n.rows[0].key), "the starting hero")
	n.button("hero:%s" % heroes[1]).pressed.emit()
	T.eq(n.rows[0].hero, heroes[1], "the one clicked")
	n.show_faction(n.rows[1].key)
	n.button("hero:%s" % GameData.FACTIONS[n.rows[1].key].heroes[1]).pressed.emit()
	T.eq(n.rows[1].hero, "", "the computer's row keeps no hero of choice")


## Owner note 76: every faction tells what it is like, and one click makes it the person's.
func test_every_faction_has_a_page_and_can_be_picked() -> void:
	var n := _screen()
	n.size_key = "small"
	for row in n.rows:
		var key: String = row.key
		n._cards[key].pressed.emit()
		var a: Dictionary = GameData.FACTIONS[key].about
		for unit: String in a.special:
			T.eq(GameData.UNITS[unit].faction, key, "%s is a troop of %s" % [unit, key])
			T.ok(UnitCard.portrait_of(unit) != null, "%s has a picture" % unit)
		T.ok(a.strong.size() >= 3 and a.weak.size() >= 3 and a.battle != "" and a.campaign != "", "%s: a full page" % key)
		if row.controller != "human":
			n.button("play").pressed.emit()
		T.eq(row.controller, "human", "%s is played" % key)
		T.eq(n.human_count(), 1, "by the one person")
		T.ok(n.present_count() <= n._top() and n.can_start(), "and the map still holds them all")


func test_difficulty_steps_easy_normal_hard() -> void:
	var n := _screen()
	var seen := { }
	for _i in 5:
		seen[n.difficulty] = true
		n._step_difficulty(1)
	T.eq(seen.size(), CampaignData.AI_LEVELS.size(), "every level is reachable")
	T.eq(
		n.button("difficulty").text,
		"Difficulty: %s" % CampaignData.AI_LEVELS[n.difficulty].name,
		"the level shows",
	)


func test_preview_and_start_follow_the_choices() -> void:
	var n := _screen()
	n.seed_value = 42
	n.size_key = "medium"
	n._refresh()
	var m: Dictionary = n._preview._map
	T.eq(m.seed, 42, "the preview is the map of the seed")
	T.eq(m.size, "medium", "... and the size")
	T.eq(m.homes.size(), n.plan().size(), "... with a home for every row that has a seat")
	var s := n.make()
	T.eq(s.factions.size(), n.present_count(), "Start: one faction a present row")
	T.eq(s.factions[0].controller, "human", "Start: the person plays the first")
	T.eq(s.factions[0].key, n.rows[0].key, "Start: the first kind is the first row's")
	T.eq(s.difficulty, n.difficulty, "Start: the difficulty chosen")
	T.eq(s.map.homes, m.homes, "Start: the map is the one shown")
	n._reroll()
	T.eq(n._preview._map.seed, n.seed_value, "a new map shows its own seed")


func test_text_stays_on_the_screen() -> void:
	var n := _screen()
	n.rows[1].controller = "human"
	n.rows[1].hero = NewCampaign._default_hero(n.rows[1].key)
	n._refresh()
	n.get_viewport().size = Vector2i(1920, 1080)
	for i in 3:
		await tree.process_frame
	var all: Array[Node] = [n]
	while not all.is_empty():
		var c: Node = all.pop_back()
		all.append_array(c.get_children())
		if (c is Label or c is Button) and (c as Control).is_visible_in_tree():
			var r := (c as Control).get_global_rect()
			T.ok(SCREEN.encloses(r), "%s inside the screen: %s" % [c.name, r])
			if c is Label:
				T.ok((c as Label).get_theme_font_size("font_size") >= 18, "text is at least 18 px")


## Playtest round 2 (2026-12): every row's button stepped the second row, so only the Dead could be handed over.
func test_a_click_on_a_row_steps_that_row() -> void:
	var n := _screen()
	for i in n.rows.size():
		var before: Array = n.rows.map(func(r: Dictionary) -> String: return r.controller)
		n.button("row:%s" % n.rows[i].key).pressed.emit()
		for k in n.rows.size():
			T.eq(n.rows[k].controller != before[k], k == i, "a click on row %d, row %d" % [i, k])


## Playtest round 3 (2026-12): a small map takes three factions, but the fourth row (the Cult) could never be one of them.
func test_a_small_map_takes_any_factions() -> void:
	var n := _screen()
	n.size_key = "small"
	n._refresh()
	var last: int = n.rows.size() - 1
	var key: String = n.rows[last].key
	var row := n.button("row:%s" % key)
	T.eq(n.present_count(), n._top(), "the map is full")
	T.ok(row.disabled and row.tooltip_text != "", "the last row waits for a place and says why")
	n._set_controller(0, "absent")
	n._refresh()
	T.ok(not row.disabled, "a place is free: the last row can be switched on")
	row.pressed.emit()
	T.eq(n.rows[last].controller, "human", "a person plays it")
	T.ok(n.can_start(), "Start is on")
	T.ok(n.button("row:%s" % n.rows[0].key).disabled, "now the first row waits")
	var s := n.make()
	T.eq(s.factions.size(), n._top(), "a full small map")
	T.eq(s.factions[-1].key, key, "with the last row's faction in it")
	T.eq(n._preview._map.homes, s.map.homes, "on the map shown")


func test_a_smaller_map_drops_the_computer_not_the_person() -> void:
	var n := _screen()
	n._set_controller(0, "ai")
	n._set_controller(n.rows.size() - 1, "human")
	n.size_key = "small"
	n._refresh()
	T.eq(n.present_count(), n._top(), "as many as the map takes")
	T.eq(n.rows[-1].controller, "human", "the person's faction stays")
