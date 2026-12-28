class_name HeroPanel
extends HBoxContainer
## The hero of an army (owner note 175): he himself in 3D (HeroStage) between his six gear slots, his pack below, and beside them his name, type,
## level, an xp bar, what his type, skills and gear add up to as symbols and numbers (Heroes.effect, never "strong"/"weak"), his skills and
## what his stories left him. Pointing at an item of the pack shows him wearing it.
## A click on a pack item puts it on (swapping with a worn one); a click on a worn item takes it off into the pack; an item
## can also be dragged between a slot and the pack. The panel only reads the campaign and changes it through
## Campaign.equip / Campaign.unequip; the map shows it in an overlay.
##
## `dismiss_pressed` asks the screen to confirm dismissing the hero (the map owns the dialog); `level_up_pressed` asks it
## to open the level-up panel when the hero has a level pending (the gold dot marks it).

signal dismiss_pressed
signal level_up_pressed

const GAP := 10.0
const ICON := 36.0
const TEXT_W := 380.0
const STAGE := Vector2(400, 480)
const LEFT_SLOTS: Array[String] = ["weapon", "shield", "trinket"] # beside him, the others on his other side


## One gear slot (a slot name) or one pack item (an index), drawing the item's ink icon or an empty frame. The press and
## release it gets drive the click / drag of `_item_input`.
class GearButton:
	extends Button
	const SIDE := 68.0
	var slot := "" # a Heroes.SLOTS key, "" for a pack item
	var index := -1 # the pack index, -1 for a slot
	var item := "" # the item key, "" when empty
	var kind := "" # the InkIcons kind of the item


	func _init() -> void:
		custom_minimum_size = Vector2(SIDE, SIDE)
		focus_mode = Control.FOCUS_ALL
		for s in [&"normal", &"hover", &"pressed", &"hover_pressed", &"disabled", &"focus"]:
			add_theme_stylebox_override(s, StyleBoxEmpty.new())
		focus_entered.connect(queue_redraw) # the focus frame is drawn in _draw, not by a stylebox
		focus_exited.connect(queue_redraw)


	## A drop this slot refuses (the item belongs in slot `wanted`): the slot flashes red and its tooltip says why.
	func refuse(wanted: String) -> void:
		tooltip_text = "%s slot: that item goes in the %s slot." % [slot.capitalize(), wanted]
		modulate = Color(1.0, 0.45, 0.4)
		if is_inside_tree():
			create_tween().tween_property(self, "modulate", Color.WHITE, 0.5)


	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		draw_rect(r, Ink.PAPER_DARK if item == "" else Ink.PAPER)
		if item != "":
			InkIcons.draw(self, r.grow(-11.0), kind, Ink.INK)
		elif slot != "": # an empty slot shows faintly what it takes: the icon under a veil of the slot's own paper
			InkIcons.draw(self, r.grow(-14.0), InkIcons.SLOT_ICONS.get(slot, ""), Ink.INK)
			draw_rect(r, Color(Ink.PAPER_DARK, 0.65))
		draw_rect(r.grow(-1.0), Ink.INK_SOFT, false, 2.0)
		if has_focus(): # the keyboard's place: a heavy ink frame with a light edge inside it
			draw_rect(r.grow(-2.0), Ink.INK, false, 3.0)
			draw_rect(r.grow(-5.0), Ink.PAPER, false, 1.0)


## The xp bar under the level: ink on dark parchment, the level's share filled.
class XpBar:
	extends Control
	var share := 0.0


	func _init() -> void:
		custom_minimum_size = Vector2(0, 10)
		mouse_filter = Control.MOUSE_FILTER_IGNORE


	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		draw_rect(r, Ink.PAPER_DARK)
		draw_rect(Rect2(Vector2.ZERO, Vector2(size.x * share, size.y)), Ink.INK)


## The gold dot beside the level while a pick waits (the map's "level dot").
class LevelDot:
	extends Control
	var lit := false


	func _init() -> void:
		custom_minimum_size = Vector2(14, 14)
		mouse_filter = Control.MOUSE_FILTER_IGNORE


	func _draw() -> void:
		if lit:
			draw_circle(Vector2(size.x, size.y) * 0.5, 5.0, UiTheme.GOLD)


var c: Campaign
var army := -1

var _icon: Ink.Symbol
var _name: Label
var _type: Label
var _level: Label
var _dot: LevelDot
var _bar: XpBar
var _xp: Label
var _stats: GridContainer
var _effect: VBoxContainer
var _effect_words := ""
var _stage: HeroStage
var _skills: HFlowContainer
var _skills_sig := 0
var _wound: Label
var _traits: VBoxContainer
var _pack: HBoxContainer
var _actions: VBoxContainer
var _level_button: Button
var _dismiss: Button
var _slot_buttons := { } # slot key to its GearButton
var _pack_buttons: Array[GearButton] = []
var _drag: GearButton = null


func _init() -> void:
	theme = UiTheme.make()
	add_theme_constant_override("separation", 28)
	var man := VBoxContainer.new()
	man.add_theme_constant_override("separation", int(GAP))
	add_child(man)
	var middle := HBoxContainer.new()
	middle.add_theme_constant_override("separation", int(GAP))
	man.add_child(middle)
	var sides: Array[VBoxContainer] = []
	for i in 2:
		var col := VBoxContainer.new()
		col.alignment = BoxContainer.ALIGNMENT_CENTER
		col.add_theme_constant_override("separation", 34)
		sides.append(col)
	_stage = HeroStage.new()
	_stage.custom_minimum_size = STAGE
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", UiTheme.box(Color("#15170f"), UiTheme.INK, 3))
	frame.add_child(_stage)
	for n: Control in [sides[0], frame, sides[1]]:
		middle.add_child(n)
	_pack = HBoxContainer.new()
	_pack.alignment = BoxContainer.ALIGNMENT_CENTER
	_pack.add_theme_constant_override("separation", int(GAP))
	man.add_child(_pack)
	_build_gear(sides)
	var words := VBoxContainer.new()
	words.custom_minimum_size.x = TEXT_W
	words.add_theme_constant_override("separation", 8)
	add_child(words)
	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", 8)
	words.add_child(head)
	_icon = Ink.Symbol.new("", Ink.INK, 28.0)
	head.add_child(_icon)
	_name = UiTheme.heading(head, "", 32)
	_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_name.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	var rank := HBoxContainer.new() # under the name, which needs the whole line
	rank.add_theme_constant_override("separation", 6)
	words.add_child(rank)
	_type = UiTheme.label(rank, "", 20, UiTheme.INK_DIM)
	_type.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_level = UiTheme.label(rank, "", 22, UiTheme.BLOOD)
	_level.add_theme_font_override("font", UiTheme.font("bold"))
	_dot = LevelDot.new()
	rank.add_child(_dot)
	_bar = XpBar.new()
	words.add_child(_bar)
	_xp = UiTheme.label(words, "", 18, UiTheme.INK_DIM)
	_wound = UiTheme.label(words, "", 20, UiTheme.BLOOD)
	_wound.name = "Wound"
	_stats = GridContainer.new() # his own numbers in battle (owner note 191)
	_stats.name = "Stats"
	_stats.columns = 3
	_stats.add_theme_constant_override("h_separation", 8)
	_stats.add_theme_constant_override("v_separation", 4)
	words.add_child(_stats)
	_effect = VBoxContainer.new()
	_effect.add_theme_constant_override("separation", 4)
	words.add_child(_effect)
	_skills = HFlowContainer.new()
	_skills.add_theme_constant_override("h_separation", 10)
	_skills.add_theme_constant_override("v_separation", 6)
	words.add_child(_skills)
	_traits = VBoxContainer.new() # what the hero's story moments gave him, each under its title
	_traits.name = "Traits"
	_traits.add_theme_constant_override("separation", 2)
	words.add_child(_traits)
	_actions = VBoxContainer.new()
	_actions.add_theme_constant_override("separation", 6)
	_actions.size_flags_vertical = Control.SIZE_EXPAND | Control.SIZE_SHRINK_END
	words.add_child(_actions)
	_level_button = UiTheme.button(_actions, "Level up", Vector2(0, 44))
	_level_button.pressed.connect(func() -> void: level_up_pressed.emit())
	_dismiss = UiTheme.button(_actions, "Dismiss hero", Vector2(0, 44))
	_dismiss.pressed.connect(func() -> void: dismiss_pressed.emit())
	visible = false


## Shows army `id` of campaign `camp` (nothing when it has no champion). The map calls it for every own army it lists.
func show_army(camp: Campaign, id: int) -> void:
	c = camp
	army = id
	_refresh()


## The hero card as plain words (the numbers of Heroes.effect, the level and the xp).
func card_text() -> String:
	return " ".join([_name.text, _type.text, _level.text, _xp.text, effect_text()])


## "Hero: +15% damage. All own troops: +1 armour" from Heroes.effect: the numbers only, no strong / weak words.
func effect_text() -> String:
	var rec := _rec()
	if rec.is_empty():
		return ""
	return effect_words(Heroes.effect(rec))


## One line per trait the hero took in a story moment ("Unpaid wages. All own troops: +10% morale"), "" with none.
func traits_text() -> String:
	var lines: Array[String] = []
	for t: Dictionary in _rec().get("traits", []):
		lines.append(_story_of(t) + ". " + effect_words(t))
	return "\n".join(lines)


## The title of the moment trait `t` comes from; a save from before it was kept has none.
static func _story_of(t: Dictionary) -> String:
	return t.get("story", "From a story")


## "Wounded n" while the hero is hurt, else "".
func wound_text() -> String:
	return _wound.text if _wound.visible else ""


## The same words for a hero type's own starting strength (the hire panel's card, `start` in its data block).
static func start_text(type: String) -> String:
	var vs := UnitStats.vs_icons(GameData.UNITS[type].get("vs", { })).map(func(r: Array) -> String: return r[1])
	return effect_words(GameData.UNITS[type].get("start", { })) + (". Own damage: " + ", ".join(vs) if not vs.is_empty() else "")


## Whom each field of an effect touches (owner note 96: a trait must say it): who, then field to its words. "%" is a share, "-" one where
## less is better for him (the sign follows the value), "+" a plain number.
const EFFECT_WHO := [
	["Hero", { hero_dmg = "% damage", hero_hp = "% health" }],
	["All own troops", { army_dmg = "% damage", army_armour = "+ armour", army_speed = "% speed", army_morale = "% morale" }],
	["Own mages", { spell_power = "% spell power" }],
	["Own summoners", { summon_max = "+ called troops alive each" }],
	["Army on the map", { points = "+ movement points", sight = "+ sight", upkeep = "-% upkeep", loot = "% gold from camps" }],
]


const EFFECT_ICONS := {
	hero_dmg = "sword", hero_hp = "heart", army_dmg = "sword", army_armour = "armour", army_speed = "run", army_morale = "banner",
	spell_power = "flame", summon_max = "up", points = "march", sight = "eye", upkeep = "food", loot = "coin",
}


## What field `f` of effect `e` is, by its words in EFFECT_WHO: ["+15%", "damage"].
static func _amount(e: Dictionary, f: String, how: String) -> Array[String]:
	var v := float(e[f]) * (-1.0 if how.begins_with("-") else 1.0)
	return ["%+d" % int(v) if how.begins_with("+") else "%+d%%" % roundi(v * 100.0), how.substr(how.find(" ") + 1)]


## An effect Dictionary as plain numbers under whom they touch ("Hero: +15% damage. All own troops: +1 armour"); never strong / weak words.
static func effect_words(e: Dictionary) -> String:
	var out: Array[String] = []
	for who: Array in EFFECT_WHO:
		var parts: Array[String] = []
		for f: String in who[1]:
			if not is_zero_approx(float(e.get(f, 0.0))):
				parts.append(" ".join(_amount(e, f, who[1][f])))
		if not parts.is_empty():
			out.append("%s: %s" % [who[0], ", ".join(parts)])
	if e.get("deathless", false):
		out.append("Hero: never dies when beaten, goes home wounded")
	for k: String in e.get("ability", []):
		out.append("Ability: %s" % GameData.ABILITIES[k].name)
	return ". ".join(out)


## The same for the eye: a line for each of whom it touches, with a symbol and a number for each field; the words are the tooltips.
static func _draw_effect(box: VBoxContainer, e: Dictionary) -> void:
	for who: Array in EFFECT_WHO:
		var fields: Array = who[1].keys().filter(func(f: String) -> bool: return not is_zero_approx(float(e.get(f, 0.0))))
		if fields.is_empty():
			continue
		var row := HBoxContainer.new()
		box.add_child(row)
		var whom := UiTheme.label(row, who[0], 18, UiTheme.INK_DIM)
		whom.custom_minimum_size.x = 140.0
		whom.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		var line := HFlowContainer.new()
		line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		line.add_theme_constant_override("h_separation", 12)
		row.add_child(line)
		for f: String in fields:
			var how := _amount(e, f, who[1][f])
			var chip := HBoxContainer.new()
			chip.add_theme_constant_override("separation", 4)
			chip.tooltip_text = "%s: %s" % [who[0], " ".join(how)]
			chip.mouse_filter = Control.MOUSE_FILTER_STOP
			line.add_child(chip)
			chip.add_child(Ink.Symbol.new(EFFECT_ICONS[f], Ink.INK, 22.0))
			UiTheme.label(chip, how[0], 20, UiTheme.BLOOD if how[0].begins_with("-") != (f == "upkeep") else UiTheme.INK)
	if e.get("deathless", false):
		UiTheme.label(box, "Never dies when beaten", 18, UiTheme.INK).tooltip_text = "Beaten, he goes home wounded"


func level_text() -> String:
	var rec := _rec()
	if rec.is_empty():
		return ""
	var lvl := int(rec.get("level", 1))
	return "Level %d%s" % [lvl, " (max)" if lvl >= CampaignData.HERO_XP.size() else ""]


func xp_share() -> float:
	var rec := _rec()
	if rec.is_empty():
		return 0.0
	var lvl := int(rec.get("level", 1))
	var top := CampaignData.HERO_XP.size()
	var lo := int(CampaignData.HERO_XP[mini(lvl - 1, top - 1)])
	var hi := int(CampaignData.HERO_XP[mini(lvl, top - 1)])
	if hi <= lo:
		return 1.0
	return clampf(float(int(rec.get("xp", 0)) - lo) / float(hi - lo), 0.0, 1.0)


## The worn item of `slot` ("" when empty).
func worn(slot: String) -> String:
	var rec := _rec()
	return String(rec.get("gear", { }).get(slot, "")) if not rec.is_empty() else ""


## The pack items, in order.
func pack_items() -> Array[String]:
	var out: Array[String] = []
	var rec := _rec()
	for item: String in rec.get("pack", []):
		out.append(item)
	return out


## The number of skill icons the card shows (skills and abilities).
func skill_count() -> int:
	return _skills.get_child_count()


func stage() -> HeroStage:
	return _stage


func slot_button(slot: String) -> GearButton:
	return _slot_buttons.get(slot)


func pack_button(i: int) -> GearButton:
	return _pack_buttons[i] if i >= 0 and i < _pack_buttons.size() else null


func level_button() -> Button:
	return _level_button


func dismiss_button() -> Button:
	return _dismiss


## The gold dot is lit while a level pick waits (the map's "level dot").
func level_pending() -> bool:
	return _dot.lit


func level_dot_visible() -> bool:
	return _dot.lit


# ---- the gear ----

func _build_gear(sides: Array[VBoxContainer]) -> void:
	for slot: String in Heroes.SLOTS:
		var b := GearButton.new()
		b.slot = slot
		b.tooltip_text = slot.capitalize()
		b.gui_input.connect(_item_input.bind(b))
		sides[0 if slot in LEFT_SLOTS else 1].add_child(b)
		_slot_buttons[slot] = b
	for i in CampaignData.HERO_PACK:
		var b := GearButton.new()
		b.index = i
		b.tooltip_text = "Pack"
		b.gui_input.connect(_item_input.bind(b))
		b.mouse_entered.connect(_try_on.bind(b))
		b.mouse_exited.connect(_stand)
		_pack.add_child(b)
		_pack_buttons.append(b)


## A press remembers the item; a release resolves it: on the same control it is a click (a swap), on another control a
## drag (a drop). Released on nothing, nothing happens.
func _item_input(e: InputEvent, b: GearButton) -> void:
	if e.is_action_pressed(&"ui_accept", false, true): # Enter or the pad's A on the focused item: the same as a click
		_activate(b)
		b.accept_event()
		return
	if not (e is InputEventMouseButton):
		return
	var m := e as InputEventMouseButton
	if m.button_index != MOUSE_BUTTON_LEFT:
		return
	if m.pressed:
		_drag = b
		return
	var from := _drag
	_drag = null
	if from == null:
		from = b
	var target := _item_at(m.global_position)
	if target == from:
		_activate(from)
	elif target != null:
		_drop_on(from, target)


## The gear or pack button under `pos` (screen coordinates), null when none.
func _item_at(pos: Vector2) -> GearButton:
	for b: GearButton in _slot_buttons.values() + _pack_buttons:
		if b.get_global_rect().has_point(pos):
			return b
	return null


## A click on an item: a pack item goes into its own slot (swapping with a worn one), a worn item comes off into the pack.
func _activate(b: GearButton) -> void:
	if b.item == "":
		return
	if b.index >= 0:
		if c.equip(army, b.index, String(GameData.ITEMS[b.item].slot)):
			_refresh()
	elif c.unequip(army, b.slot):
		_refresh()


## A drag: a pack item dropped on a slot goes there (the slot must match its own), a worn item dropped on the pack comes off.
func _drop_on(from: GearButton, target: GearButton) -> void:
	if from.item == "":
		return
	if from.index >= 0 and target.slot != "":
		if c.equip(army, from.index, target.slot):
			_refresh()
		else: # the wrong slot: say so on the slot, not silently
			target.refuse(String(GameData.ITEMS[from.item].slot))
	elif from.slot != "" and target.index >= 0:
		if c.unequip(army, from.slot):
			_refresh()


## He stands there as he is.
func _stand() -> void:
	var rec := _rec()
	if not rec.is_empty():
		_stage.show_hero(rec, c.faction_colour(c.state.armies[c.army_index(army)].faction))
		_draw_stats(rec)


## He shows himself with the item of pack button `b` on.
func _try_on(b: GearButton) -> void:
	if b.item == "":
		return
	var rec: Dictionary = _rec().duplicate(true)
	rec.gear[GameData.ITEMS[b.item].slot] = b.item
	_stage.show_hero(rec, c.faction_colour(c.state.armies[c.army_index(army)].faction))
	_draw_stats(rec)


## The hero's own numbers as `rec` goes into battle, a symbol and a number each. What `rec` changes against the hero as he stands now (an item
## of the pack pointed at) is green when it is better for him and red when it is worse.
func _draw_stats(rec: Dictionary) -> void:
	for ch in _stats.get_children():
		_stats.remove_child(ch)
		ch.queue_free()
	var smithy := c.armour(c.state.armies[c.army_index(army)].faction)
	var now := UnitStats.hero_numbers(_rec().type, smithy, Heroes.effect(_rec()))
	var then := UnitStats.hero_numbers(rec.type, smithy, Heroes.effect(rec))
	for i in then.size():
		var chip := HBoxContainer.new()
		chip.add_theme_constant_override("separation", 5)
		chip.custom_minimum_size.x = (TEXT_W - 16.0) / 3.0
		chip.tooltip_text = then[i][1]
		chip.mouse_filter = Control.MOUSE_FILTER_STOP
		_stats.add_child(chip)
		chip.add_child(Ink.Symbol.new(then[i][0], Ink.INK, 24.0))
		var gain: float = (then[i][2] - now[i][2]) * (-1.0 if then[i][0] == "clock" else 1.0)
		var colour: Color = UiTheme.INK if is_zero_approx(gain) else (UnitCard.GOOD if gain > 0.0 else UnitCard.RED)
		UiTheme.label(chip, then[i][3], 22, colour).add_theme_font_override("font", UiTheme.font("bold"))


func _refresh() -> void:
	var rec := _rec()
	visible = not rec.is_empty()
	if rec.is_empty():
		return
	_name.text = String(rec.get("name", ""))
	var type_key := String(rec.get("type", ""))
	_type.text = String(GameData.UNITS[type_key].get("name", ""))
	_icon.kind = String(GameData.UNITS[type_key].get("icon", "banner"))
	_icon.queue_redraw()
	_level.text = level_text()
	var lvl := int(rec.get("level", 1))
	var top := CampaignData.HERO_XP.size()
	var lo := int(CampaignData.HERO_XP[mini(lvl - 1, top - 1)])
	var hi := int(CampaignData.HERO_XP[mini(lvl, top - 1)])
	_xp.text = "Max level" if hi <= lo else "xp %d / %d" % [int(rec.get("xp", 0)), hi]
	_bar.share = xp_share()
	_bar.queue_redraw()
	var hurt := int(rec.get("wounded", 0))
	_wound.text = "Wounded %d" % hurt
	_wound.visible = hurt > 0
	var said := effect_text() + "|" + traits_text()
	if said != _effect_words: # the same numbers keep their symbols
		_effect_words = said
		for box: VBoxContainer in [_effect, _traits]:
			for ch in box.get_children():
				box.remove_child(ch)
				ch.queue_free()
		_draw_effect(_effect, Heroes.effect(rec))
		for t: Dictionary in rec.get("traits", []):
			UiTheme.label(_traits, _story_of(t), 20, UiTheme.BLOOD)
			_draw_effect(_traits, t)
	_stand()
	_dot.lit = int(rec.get("pending", 0)) > 0
	_dot.queue_redraw()
	_level_button.visible = _dot.lit
	var a: Dictionary = c.state.armies[c.army_index(army)]
	_dismiss.visible = a.regiments.is_empty() and not bool(a.champion.get("main", false)) # the main hero stays
	_actions.visible = _level_button.visible or _dismiss.visible
	_skills.visible = skill_count() > 0 or not rec.get("skills", []).is_empty() or not rec.get("gear", { }).is_empty()
	_fill_skills(rec)
	_fill_gear(rec)


func _fill_skills(rec: Dictionary) -> void:
	var kinds: Array[String] = []
	var tooltips: Array[String] = []
	for key: String in rec.get("skills", []):
		var s: Dictionary = GameData.HERO_SKILLS[key]
		kinds.append(String(s.icon))
		tooltips.append("%s: %s" % [s.name, s.desc])
	var type_key := String(rec.get("type", ""))
	var shown: Array[String] = [] # an ability the type already has and a skill or item grants again shows once
	for ability: String in GameData.UNITS[type_key].get("abilities", []) + Heroes.effect(rec).get("ability", []):
		if ability in shown:
			continue
		shown.append(ability)
		kinds.append(String(GameData.ABILITIES[ability].icon))
		tooltips.append("%s: %s" % [GameData.ABILITIES[ability].name, GameData.ABILITIES[ability].desc])
	var sig := hash([kinds, tooltips])
	if sig == _skills_sig: # the same skills and abilities keep their icons (OPT-35)
		return
	_skills_sig = sig
	for ch in _skills.get_children():
		_skills.remove_child(ch)
		ch.queue_free()
	for i in kinds.size():
		var sym := Ink.Symbol.new(kinds[i], Ink.INK, ICON)
		sym.tooltip_text = tooltips[i]
		sym.mouse_filter = Control.MOUSE_FILTER_STOP # a symbol lets the mouse through, and its tooltip never showed
		_skills.add_child(sym)
	_skills.visible = not kinds.is_empty()


func _fill_gear(rec: Dictionary) -> void:
	var gear: Dictionary = rec.get("gear", { })
	for slot: String in Heroes.SLOTS:
		var b: GearButton = _slot_buttons[slot]
		b.item = String(gear.get(slot, ""))
		b.kind = String(GameData.ITEMS[b.item].icon) if b.item != "" else ""
		b.tooltip_text = (
			"%s: %s" % [GameData.ITEMS[b.item].name, GameData.ITEMS[b.item].desc]
			if b.item != ""
			else "%s slot (empty)" % slot.capitalize()
		)
		b.queue_redraw()
	var pack: Array = rec.get("pack", [])
	for i in _pack_buttons.size():
		var b: GearButton = _pack_buttons[i]
		b.item = String(pack[i]) if i < pack.size() else ""
		b.kind = String(GameData.ITEMS[b.item].icon) if b.item != "" else ""
		b.tooltip_text = (
			"%s: %s" % [GameData.ITEMS[b.item].name, GameData.ITEMS[b.item].desc]
			if b.item != ""
			else "Empty pack slot"
		)
		b.queue_redraw()


# ---- helpers ----

func _rec() -> Dictionary:
	if c == null or army < 0:
		return { }
	var i := c.army_index(army)
	if i < 0:
		return { }
	return c.state.armies[i].get("champion", { })
