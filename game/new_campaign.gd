class_name NewCampaign
extends Control
## New campaign menu, opened from the main menu (owner note 76): a row of faction cards that scrolls sideways (each steps You /
## Computer / Absent), the shown faction's story, strong and weak sides, how to play it, its special troops and its heroes to
## choose from (GameData.FACTIONS `about`), and the drawn map with its size, the difficulty and a new map. Start builds the campaign with
## Campaign.setup. Dev: `-- --seed=<n> --size=<key> --difficulty=<key> --plan=<key:controller:hero,...> --show=<key> --start` set the
## choices, `--start` starts at once.

const CAMPAIGN_SCENE := "res://game/campaign_scene.tscn"
const MAIN_MENU := "res://game/main_menu.tscn"
const EDGE := 24.0
const CARD := Vector2(214, 170)
const PICTURE := Vector2(62, 62)
const CONTROLLERS: Array[String] = ["human", "ai", "absent"]
const CONTROLLER_NAMES := { human = "You", ai = "Computer", absent = "Absent" }

var seed_value := 0
var size_key := "medium"
var difficulty := "normal"
var rows: Array[Dictionary] = [] # one per campaign faction: {key, controller ("human"|"ai"|"absent"), hero}
var _buttons := { }
var _preview: MapPreview
var _shown := "" # the faction the page tells about
var _cards := { } # faction key -> its card (Button)
var _page: VBoxContainer


func _ready() -> void:
	UiSound.ensure(self, "menu_music")
	Controls.ensure()
	seed_value = randi() % 100000 # menu only; the campaign has its own seeded generator
	_default_rows()
	var start := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.get_slice("=", 1))
		elif a.begins_with("--size=") and CampaignData.MAP_SIZES.has(a.get_slice("=", 1)):
			size_key = a.get_slice("=", 1)
		elif a.begins_with("--difficulty=") and CampaignData.AI_LEVELS.has(a.get_slice("=", 1)):
			difficulty = a.get_slice("=", 1)
		elif a.begins_with("--plan="):
			rows = _parse_plan(a.get_slice("=", 1))
		elif a.begins_with("--show="):
			_shown = a.get_slice("=", 1)
		elif a == "--start":
			start = true
	_cap_rows()
	if not rows.any(func(row: Dictionary) -> bool: return row.key == _shown):
		_shown = rows[0].key
	_build()
	_refresh()
	if start:
		_start.call_deferred()


func button(key: String) -> Button:
	return _buttons[key]


## The campaign these choices make.
func make() -> CampaignState:
	return Campaign.setup(seed_value, size_key, plan(), difficulty)


## The plan Campaign.setup reads: one entry a row, in home order, {key, controller, hero}.
func plan() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for row in _seats():
		out.append({ key = row.key, controller = row.controller, hero = row.hero })
	return out


## The rows that get a home on the map, in row order: all of them while the size has room, else without the last Absent
## ones, so that any factions may share a small map (playtest round 3: the Cult, the fourth row, could not).
func _seats() -> Array[Dictionary]:
	var out := rows.duplicate()
	for i in range(rows.size() - 1, -1, -1):
		if out.size() <= _top():
			break
		if not _present(rows[i]):
			out.remove_at(i)
	return out


## How many factions are present (a person's or the computer's): the map size's top count at most.
func present_count() -> int:
	return rows.filter(_present).size()


## How many of the present factions a person plays.
func human_count() -> int:
	return rows.filter(func(row: Dictionary) -> bool: return row.controller == "human").size()


## Start is on when at least two factions are present and at least one of them is a person.
func can_start() -> bool:
	return present_count() >= 2 and human_count() >= 1


## The map size's most factions: the range caps how many rows may be switched on at once, whichever they are.
func _top() -> int:
	return CampaignData.MAP_SIZES[size_key].factions[1]


static func _present(row: Dictionary) -> bool:
	return row.controller == "human" or row.controller == "ai"


## The faction's starting hero type: its `hero` when it is one of `heroes`, else the first (what a champion falls back to).
static func _default_hero(key: String) -> String:
	if not GameData.FACTIONS.has(key):
		return ""
	var heroes: Array = GameData.FACTIONS[key].heroes
	var hero: String = GameData.FACTIONS[key].get("hero", "")
	if hero != "" and hero in heroes:
		return hero
	return String(heroes[0]) if not heroes.is_empty() else ""


## The default rows: every campaign faction, the first a person's and the rest the computer's, at its starting hero.
func _default_rows() -> void:
	rows.clear()
	for key: String in GameData.campaign_factions():
		rows.append({ key = key, controller = "absent", hero = "" })
		_set_controller(rows.size() - 1, "human" if rows.size() == 1 else "ai")


## More factions than the size takes: the last of the computer's become Absent, a person's only when none is left.
func _cap_rows() -> void:
	for controller: String in ["ai", "human"]:
		for i in range(rows.size() - 1, -1, -1):
			if present_count() > _top() and rows[i].controller == controller:
				_set_controller(i, "absent")


## The map is full: an Absent row cannot be switched on until another one is Absent.
func _shut_out(i: int) -> bool:
	return not _present(rows[i]) and present_count() >= _top()


## `--plan=key:controller:hero,...` into rows. A bad controller is the computer's; a person's faction keeps its given
## hero when it is a hero type, else its starting hero.
func _parse_plan(text: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for part: String in text.split(",", false):
		var bits := part.split(":")
		if bits.size() == 0 or bits[0] == "":
			continue
		var key: String = bits[0]
		var controller: String = bits[1] if bits.size() > 1 and bits[1] in CONTROLLERS else "ai"
		var hero: String = bits[2] if bits.size() > 2 else ""
		out.append({
			key = key,
			controller = controller,
			hero = (hero if hero != "" else _default_hero(key)) if controller == "human" else "",
		})
	return out


func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed(&"ui_cancel", false):
		_back()
		get_viewport().set_input_as_handled()


func _build() -> void:
	theme = UiTheme.make()
	UiTheme.backdrop(self)
	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, int(EDGE if side in ["left", "right"] else 8.0))
	add_child(margin)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 8)
	margin.add_child(col)
	UiTheme.label(col, "New campaign", 34, UiTheme.GOLD).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var scroll := ScrollContainer.new() # more factions than fit: the row scrolls sideways
	scroll.name = "Cards"
	scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	col.add_child(scroll)
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 10)
	scroll.add_child(line)
	for i in rows.size():
		_card(line, i)
	var lower := HBoxContainer.new()
	lower.size_flags_vertical = Control.SIZE_EXPAND_FILL
	lower.add_theme_constant_override("separation", 14)
	col.add_child(lower)
	var left := PanelContainer.new()
	left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	lower.add_child(left)
	var pages := ScrollContainer.new()
	pages.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	left.add_child(pages)
	_page = VBoxContainer.new()
	_page.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_page.add_theme_constant_override("separation", 0)
	pages.add_child(_page)
	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 8)
	lower.add_child(right)
	var frame := PanelContainer.new()
	frame.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right.add_child(frame)
	_preview = MapPreview.new()
	frame.add_child(_preview)
	var choices := HBoxContainer.new()
	choices.add_theme_constant_override("separation", 8)
	right.add_child(choices)
	_stepper(choices, "size", _step_size)
	_stepper(choices, "difficulty", _step_difficulty)
	_buttons.seed = UiTheme.button(choices, "Draw a new map")
	_buttons.seed.pressed.connect(_reroll)
	for key: String in ["size", "difficulty", "seed"]:
		_buttons[key].size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var foot := HBoxContainer.new()
	col.add_child(foot)
	_buttons.back = UiTheme.button(foot, "Back", Vector2(220, 48))
	_buttons.back.pressed.connect(_back)
	var gap := Control.new()
	gap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	foot.add_child(gap)
	_buttons.start = UiTheme.button(foot, "Start the campaign", Vector2(320, 48))
	_buttons.start.pressed.connect(_start)
	_buttons.start.grab_focus.call_deferred()


## Row `i`'s card: its colour, its hero and its name (a click shows the faction's page) and under them who plays it.
func _card(parent: Node, i: int) -> void:
	var key: String = rows[i].key
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 4)
	parent.add_child(box)
	var b := Button.new()
	b.name = "Card_" + key
	b.custom_minimum_size = Vector2(CARD.x, CARD.y - 48)
	b.clip_contents = true
	b.pressed.connect(show_faction.bind(key))
	box.add_child(b)
	_cards[key] = b
	var flag := ColorRect.new()
	flag.color = GameData.FACTIONS[key].colour
	flag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	flag.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE, Control.PRESET_MODE_MINSIZE, 5)
	flag.offset_bottom = 13.0
	b.add_child(flag)
	var face := _picture(b, _default_hero(key))
	face.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	face.offset_top = 16.0
	face.offset_bottom = -30.0
	var nm := UiTheme.label(b, GameData.FACTIONS[key].name, UiTheme.FONT, UiTheme.INK)
	nm.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	nm.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	nm.offset_top = -32.0
	nm.offset_bottom = -4.0
	_stepper(box, "row:%s" % key, func(dir: int) -> void: _step_row(i, dir), Vector2(CARD.x, 44))


static func _picture(parent: Node, unit: String) -> TextureRect:
	var t := TextureRect.new()
	t.texture = UnitCard.portrait_of(unit)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(t)
	return t


## Shows faction `key` on the page.
func show_faction(key: String) -> void:
	_shown = key
	_refresh()


func _row_of(key: String) -> int:
	for i in rows.size():
		if rows[i].key == key:
			return i
	return -1


## The page of the shown faction, from its `about` block.
func _refresh_page() -> void:
	for ch in _page.get_children():
		_page.remove_child(ch)
		ch.queue_free()
	var i := _row_of(_shown)
	var f: Dictionary = GameData.FACTIONS[_shown]
	var head := HBoxContainer.new()
	_page.add_child(head)
	UiTheme.heading(head, f.name).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if rows[i].controller != "human":
		_buttons.play = UiTheme.button(head, "Play this faction", Vector2(200, 40))
		_buttons.play.pressed.connect(_play_shown)
	var about: Dictionary = f.about
	_words(_page, about.story)
	var sides := HBoxContainer.new()
	_page.add_child(sides)
	for side: Array in [["Strong", about.strong, Color("#3d5f24")], ["Weak", about.weak, UiTheme.BLOOD]]:
		var list := VBoxContainer.new()
		list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		list.add_theme_constant_override("separation", 0)
		sides.add_child(list)
		UiTheme.label(list, side[0], 21, side[2])
		for text: String in side[1]:
			_words(list, "• " + text)
	UiTheme.label(_page, "How to play", 21, UiTheme.INK)
	_words(_page, "In battle: " + about.battle)
	_words(_page, "On the map: " + about.campaign)
	var low := HBoxContainer.new()
	low.add_theme_constant_override("separation", 24)
	_page.add_child(low)
	var row := _pictures(low, "Special troops")
	for unit: String in about.special:
		_pick(row, unit, false).tooltip_text = _unit_words(unit)
	var mine: bool = rows[i].controller == "human"
	row = _pictures(low, "Choose your hero" if mine else "Heroes")
	for hero: String in f.heroes:
		var b := _pick(row, hero, mine and rows[i].hero == hero)
		_buttons["hero:%s" % hero] = b
		b.tooltip_text = _unit_words(hero)
		if mine:
			b.pressed.connect(_pick_hero.bind(i, hero))
	if mine:
		_words(_page, _unit_words(rows[i].hero))


static func _words(parent: Node, text: String) -> void:
	var l := UiTheme.label(parent, text, 18, UiTheme.INK)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_constant_override("line_spacing", -4)
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL


static func _pictures(parent: Node, title: String) -> HBoxContainer:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 2)
	parent.add_child(box)
	UiTheme.label(box, title, 21, UiTheme.INK)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	box.add_child(row)
	return row


## A small framed picture of `unit`, in a gold frame when `chosen`.
static func _pick(parent: Node, unit: String, chosen: bool) -> Button:
	var b := Button.new()
	b.name = "Pick_" + unit
	b.custom_minimum_size = PICTURE
	_frame(b, chosen)
	parent.add_child(b)
	var t := _picture(b, unit)
	t.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 4)
	return b


## A parchment plate for a picture button: gold round the chosen one.
static func _frame(b: Button, chosen: bool) -> void:
	for state: String in ["normal", "hover", "pressed", "disabled"]:
		var edge := UiTheme.GOLD if chosen or state == "hover" else UiTheme.INK_DIM
		b.add_theme_stylebox_override(state, UiTheme.box(Color("#d8c8a0"), edge, 4 if chosen else 2))


## A troop or hero in one line: its name and what its spell or skill does.
static func _unit_words(unit: String) -> String:
	var u: Dictionary = GameData.UNITS[unit]
	for a: String in u.get("abilities", []):
		return "%s: %s, %s" % [u.name, GameData.ABILITIES[a].name, GameData.ABILITIES[a].desc]
	return u.name


## The shown faction becomes the person's; the one played before goes to the computer.
func _play_shown() -> void:
	for i in rows.size():
		if rows[i].controller == "human":
			_set_controller(i, "ai")
	_set_controller(_row_of(_shown), "human")
	_refresh()


func _pick_hero(i: int, hero: String) -> void:
	rows[i].hero = hero
	_refresh()


## A button that steps a setting: a click steps on, left / right step either way (focus stays up and down).
func _stepper(parent: Node, key: String, step: Callable, min_size := Vector2(0, 48)) -> Button:
	var b := UiTheme.button(parent, "", min_size)
	b.pressed.connect(step.bind(1))
	b.focus_neighbor_left = b.get_path()
	b.focus_neighbor_right = b.get_path()
	b.gui_input.connect(
		func(e: InputEvent) -> void:
			var dir := int(e.is_action_pressed(&"ui_right")) - int(e.is_action_pressed(&"ui_left"))
			if dir != 0:
				b.accept_event()
				step.call(dir),
	)
	_buttons[key] = b
	return b


func _step_size(dir: int) -> void:
	var keys := CampaignData.MAP_SIZES.keys()
	size_key = keys[posmod(keys.find(size_key) + dir, keys.size())]
	_cap_rows()
	_refresh()


func _step_difficulty(dir: int) -> void:
	var keys := CampaignData.AI_LEVELS.keys()
	difficulty = keys[posmod(keys.find(difficulty) + dir, keys.size())]
	_refresh()


## Steps row `i`'s controller; on a full map an Absent row stays Absent.
func _step_row(i: int, dir: int) -> void:
	if _shut_out(i):
		return
	var next: String = CONTROLLERS[posmod(CONTROLLERS.find(rows[i].controller) + dir, CONTROLLERS.size())]
	_set_controller(i, next)
	show_faction(rows[i].key)


## Sets a row's controller and its hero (a person's faction takes its starting hero; the others have no hero of choice).
func _set_controller(i: int, controller: String) -> void:
	rows[i].controller = controller
	rows[i].hero = _default_hero(rows[i].key) if controller == "human" else ""


func _reroll() -> void:
	seed_value = randi() % 100000
	_refresh()


func _refresh() -> void:
	_cap_rows()
	_buttons.size.text = "Map: %s" % CampaignData.MAP_SIZES[size_key].name
	_buttons.difficulty.text = "Difficulty: %s" % CampaignData.AI_LEVELS[difficulty].name
	for i in rows.size():
		var key: String = rows[i].key
		var b: Button = _buttons["row:%s" % key]
		b.text = CONTROLLER_NAMES.get(rows[i].controller, "Absent")
		b.disabled = _shut_out(i)
		b.tooltip_text = "This map size takes %d factions: set another one to Absent first." % _top() if b.disabled else ""
		_frame(_cards[key], key == _shown)
		_cards[key].modulate = Color.WHITE if _present(rows[i]) or key == _shown else Color(0.62, 0.62, 0.62)
	_buttons.start.disabled = not can_start()
	_buttons.seed.tooltip_text = "This is map %d." % seed_value
	_refresh_page()
	_refresh_preview()


var _map_key: Array = []
var _map: Dictionary = { }


func _refresh_preview() -> void:
	var seats := _seats()
	var n := seats.size()
	var colours: Array[Color] = []
	for row in seats:
		colours.append(GameData.FACTIONS[row.key].colour if _present(row) else CampaignData.UNOWNED)
	var key := [seed_value, size_key, n]
	if key != _map_key: # toggling difficulty or a hero does not make the map again (OPT-34)
		_map_key = key
		_map = MapGen.make(seed_value, size_key, n)
	_preview.show_map(_map, colours)


func _start() -> void:
	if not can_start():
		return
	CampaignScene.current = Campaign.from_state(make())
	CampaignScene.current.open_campaign()
	get_tree().change_scene_to_file(CAMPAIGN_SCENE)


func _back() -> void:
	get_tree().change_scene_to_file(MAIN_MENU)
