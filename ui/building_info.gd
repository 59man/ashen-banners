class_name BuildingInfo
extends PanelContainer
## What a building of the town is for (owner note 91): a sentence or two, then every level with what it gives, its price and the
## troops it opens, the ones built ticked, and what stands in the way of the next. All of it from CampaignData.

const WIDE := 440.0
const TROOP := 56.0 # a troop's picture

var key := ""
var _col: VBoxContainer
var _shown := []


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size.x = WIDE
	visible = false
	_col = VBoxContainer.new()
	_col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_col.add_theme_constant_override("separation", 4)
	add_child(_col)


## Fills it for building `k` of faction `kind` at `level`; `reason`: why the next level cannot be built ("" it can), `work`: the turns
## left when it is being built (0 not), `gate`: the state of a damaged gate.
func show_building(k: String, kind: String, level: int, reason: String, work: int, gate: String) -> void:
	key = k
	visible = k != ""
	var now := [k, kind, level, reason, work, gate]
	if k == "" or now == _shown:
		return
	_shown = now
	for ch in _col.get_children():
		_col.remove_child(ch)
		ch.queue_free()
	var info: Dictionary = CampaignData.building(kind, k)
	UiTheme.heading(_col, info.name)
	_text(CampaignData.about_building(k), Ink.INK)
	for l in range(1, info.levels.size() + 1):
		_col.add_child(HSeparator.new())
		_level(info, k, kind, l, level)
	if gate != "":
		_text(gate, CityScreen.RED)
	if work > 0:
		_text("Being built: %s left" % UiTheme.turns(work), UiTheme.INK_DIM)
	elif level < info.levels.size() and reason != "":
		_text(reason, CityScreen.RED)
	for ch in _col.get_children():
		(ch as Control).mouse_filter = Control.MOUSE_FILTER_IGNORE
	reset_size()


func _level(info: Dictionary, k: String, kind: String, l: int, level: int) -> void:
	var step: Dictionary = info.levels[l - 1]
	var built := l <= level
	var head := HBoxContainer.new()
	_col.add_child(head)
	var name_l := UiTheme.label(head, "Level %d" % l, UiTheme.FONT, Ink.INK if l <= level + 1 else UiTheme.INK_DIM)
	name_l.add_theme_font_override("font", UiTheme.font("bold"))
	name_l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if built:
		UiTheme.label(head, "Built", 18, UnitCard.GOOD)
	else:
		head.add_child(Ink.Symbol.new("coin", Ink.INK, 20.0))
		UiTheme.label(head, str(step.cost), 18, Ink.INK)
		head.add_child(Ink.Symbol.new("hourglass", Ink.INK, 20.0))
		UiTheme.label(head, UiTheme.turns(step.turns), 18, Ink.INK)
	_text(CampaignData.effect_text(k, l, kind), Ink.INK if l <= level + 1 else UiTheme.INK_DIM)
	var troops := CampaignData.troops_opened(k, l, kind)
	if troops.is_empty():
		return
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_col.add_child(row)
	for t in troops:
		var pic := CityScreen.picture_rect(TROOP)
		pic.texture = UnitCard.portrait_of(t)
		pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
		pic.modulate = Color.WHITE if built else Color(1, 1, 1, 0.55)
		row.add_child(pic)


func _text(text: String, colour: Color) -> void:
	var l := UiTheme.label(_col, text, 18, colour)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = WIDE - 48.0
