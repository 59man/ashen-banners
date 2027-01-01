class_name BattleReport
## What both screens after a battle share (owner note 204): a side's line of numbers, its cards and the row of what was won, as
## symbols with their number; the sentence is the tooltip. The same signs as on the cards: a helmet the men left, a red number the
## men lost, a sword the damage dealt, a skull the foes killed.

const MAX_CARDS := 200 # regiments a side lists one by one (12 000 men); past it they share a card per type: thousands of cards flood the engine
const NAME_W := 300.0 # the numbers of both sides stand under each other
const CHIP_W := 104.0
const SYMBOLS := { gold = "coin", xp = "up", scattered = "broken", recruits = "helm" } # the gains no resource and no item slot has a symbol for


## The heading's plate by `tone`: gold for "victory", blood for "defeat", iron for "draw", else a bare heading.
static func tone_plate(panel: PanelContainer, title: Label, tone: String) -> void:
	var plate := UiTheme.box(Color.TRANSPARENT, Color.TRANSPARENT, 0, false)
	var ink := UiTheme.BLOOD
	match tone:
		"victory":
			plate = UiTheme.box(TopBar.IRON, UiTheme.GOLD, 3)
			ink = UiTheme.GOLD
		"defeat":
			plate = UiTheme.box(UiTheme.BLOOD, UnitCard.RED, 3)
			ink = UiTheme.TEXT
		"draw":
			plate = UiTheme.box(TopBar.IRON, TopBar.IRON_EDGE, 3)
			ink = UiTheme.TEXT
	plate.set_content_margin_all(8)
	panel.add_theme_stylebox_override(&"panel", plate)
	title.add_theme_color_override(&"font_color", ink)


## The line over a side's cards after a battle. `regs` and `heroes` are {key, men, lost, damage?, kills?}; heroes count in no sum of men.
static func fill_head(
	head: HBoxContainer,
	role: String,
	name: String,
	colour: Color,
	regs: Array,
	heroes: Array = [],
) -> void:
	_name_line(head, name, colour)
	var men := 0
	var lost := 0
	var kills := 0
	var damage := 0.0
	var counted := false # a calculated battle knows neither damage nor kills
	for g: Dictionary in regs:
		men += g.men
		lost += g.get("lost", 0)
	for g: Dictionary in regs + heroes:
		kills += g.get("kills", 0)
		damage += g.get("damage", 0.0)
		counted = counted or g.has("damage")
	chip(head, "helm", "%d / %d" % [men - lost, men]).custom_minimum_size.x = CHIP_W * 1.5
	var gone := UiTheme.label(head, "-%d" % lost if lost > 0 else "", 24, UnitCard.RED)
	gone.add_theme_font_override("font", UiTheme.font("bold"))
	gone.custom_minimum_size.x = CHIP_W * 0.75
	if counted:
		chip(head, "sword", UnitCard.short_number(damage)).custom_minimum_size.x = CHIP_W
		chip(head, "skull", str(kills)).custom_minimum_size.x = CHIP_W
	head.tooltip_text = "%s%s: lost %s" % [
		role + ": " if role != "" else "",
		name,
		"%d of %d troops" % [lost, men] if lost > 0 else "nobody of %d" % men,
	]
	if counted:
		head.tooltip_text += ", dealt %d damage, killed %d" % [roundi(damage), kills]


## The same line before a battle: who attacks and with how many.
static func fill_strength(
	head: HBoxContainer,
	role: String,
	name: String,
	colour: Color,
	troops: int,
) -> void:
	_name_line(head, "%s: %s" % [role, name], colour)
	chip(head, "helm", str(troops))
	head.tooltip_text = "%s: %s, %d troops" % [role, name, troops]


static func _name_line(head: HBoxContainer, text: String, colour: Color) -> void:
	_empty(head)
	head.add_theme_constant_override("separation", 10)
	head.mouse_filter = Control.MOUSE_FILTER_STOP # for the sentence
	var sw := ColorRect.new()
	sw.color = colour
	sw.custom_minimum_size = Vector2(20, 20)
	sw.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	sw.mouse_filter = Control.MOUSE_FILTER_IGNORE
	head.add_child(sw)
	var l := UiTheme.label(head, text, 24)
	l.add_theme_font_override("font", UiTheme.font("bold"))
	l.custom_minimum_size.x = NAME_W


## The regiments of one side as they get cards: engines and giants, one to a regiment, share a card for each type (a dozen guns
## were a dozen equal cards); everybody else has his own (note 134), but past MAX_CARDS.
static func shown(regs: Array) -> Array:
	if regs.size() > MAX_CARDS:
		return by_type(regs)
	var single := func(g: Dictionary) -> bool:
		return GameData.UNITS[g.key].cls != "hero" and Regiments.size_of(g.key) == 1
	var out := regs.filter(
		func(g: Dictionary) -> bool:
			return not single.call(g),
	)
	out.append_array(by_type(regs.filter(single)))
	return out


## `regs` ({key, men, lost?}) with the regiments of one type added up, in the order of GameData.UNITS.
static func by_type(regs: Array) -> Array:
	var out: Array = []
	for k: String in GameData.UNITS:
		var sum := { key = k, men = 0, lost = 0 }
		if regs.any(
			func(g: Dictionary) -> bool:
				return g.has("damage"),
		):
			sum.merge({ damage = 0.0, kills = 0 })
		for g: Dictionary in regs:
			if g.key == k:
				sum.men += g.men
				sum.lost += g.get("lost", 0)
				if sum.has("damage"):
					sum.damage += g.get("damage", 0.0)
					sum.kills += g.get("kills", 0)
		if sum.men > 0:
			out.append(sum)
	return out


## What was won: `gains` are Campaign.gain rows; those of one kind are added up in one chip that names them all.
static func fill_gains(row: HBoxContainer, gains: Array) -> void:
	_empty(row)
	row.add_theme_constant_override("separation", 34)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	var sums := { } # kind and word or troop -> the chip's {kind, n, word, unit, text}
	for g: Dictionary in gains:
		var key: String = g.kind + g.get("word", "") + g.get("unit", "")
		var s: Dictionary = sums.get_or_add(
			key,
			{
				kind = g.kind,
				n = 0,
				word = g.get("word", ""),
				unit = g.get("unit", ""),
				text = PackedStringArray(),
			},
		)
		s.n += g.n
		s.text.append(g.text)
	for key: String in sums:
		var s: Dictionary = sums[key]
		var h := chip(
			row,
			symbol_of(s.kind),
			s.word if s.word != "" else ("+%d" % s.n if s.n > 0 else ""),
			36.0,
			28,
			s.unit,
		)
		h.tooltip_text = "\n".join(s.text)
		h.mouse_filter = Control.MOUSE_FILTER_STOP
	row.visible = not sums.is_empty()


## The Ink.symbol of a gain's kind.
static func symbol_of(kind: String) -> String:
	return SYMBOLS.get(kind, MapScreen.RES_SYMBOL.get(kind, InkIcons.SLOT_ICONS.get(kind, kind)))


## How long the battle took, beside a clock.
static func fill_time(row: HBoxContainer, time: String) -> void:
	_empty(row)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	chip(row, "clock", time)
	row.mouse_filter = Control.MOUSE_FILTER_STOP
	row.tooltip_text = "Battle time " + time


## A symbol (or the picture of troop `unit`) and its number.
static func chip(
	parent: Node,
	icon: String,
	text: String,
	side := 26.0,
	font := 24,
	unit := "",
) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 6)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if unit != "":
		var face := TextureRect.new()
		face.texture = UnitCard.portrait_of(unit)
		face.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		face.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		face.custom_minimum_size = Vector2.ONE * side * 1.4
		face.mouse_filter = Control.MOUSE_FILTER_IGNORE
		h.add_child(face)
	else:
		var s := Ink.Symbol.new(icon, Ink.INK, side)
		s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(s)
	if text != "":
		UiTheme.label(h, text, font).add_theme_font_override("font", UiTheme.font("bold"))
	parent.add_child(h)
	return h


static func _empty(box: Node) -> void:
	for c in box.get_children():
		box.remove_child(c)
		c.queue_free()
