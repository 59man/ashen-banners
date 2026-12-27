class_name LedgerTip
extends Control
## A clear area over a figure on a bar; pointing at it opens the list of what makes the figure (Ledger, owner note 171): incomes in green first, then
## the costs in red, each with its sign and its number, a line, and the sum of a turn. Put it over a control with LedgerTip.over.

const ROWS := 16 # rows of one list at most; the smallest of a longer one stand in one row together
const WIDTH := 380.0

var title := ""
var words := "" # one line under the title: what the resource is for
var list := Callable() # () -> Dictionary as Ledger.gold gives it


## Lays a tip over `host` (its first one is used again): `make` is called when it opens, so the numbers are of that moment.
static func over(host: Control, title: String, words: String, make: Callable) -> LedgerTip:
	var tip := host.get_node_or_null("Ledger") as LedgerTip
	if tip == null:
		tip = LedgerTip.new()
		tip.name = "Ledger"
		host.add_child(tip)
		tip.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	tip.mouse_filter = Control.MOUSE_FILTER_STOP
	tip.title = title
	tip.words = words
	tip.list = make
	tip.tooltip_text = title # not empty: else the engine opens none
	return tip


func _make_custom_tooltip(_for_text: String) -> Object:
	return build(title, words, list.call())


## The list itself, for the tip and for tests.
static func build(title: String, words: String, d: Dictionary) -> Control:
	var box := VBoxContainer.new()
	box.custom_minimum_size.x = WIDTH
	box.add_theme_constant_override("separation", 2)
	UiTheme.heading(box, title, UiTheme.FONT + 2)
	if words != "":
		var w := UiTheme.label(box, words, 18, UiTheme.INK_DIM)
		w.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		w.custom_minimum_size.x = WIDTH
	var gains: Array = d.rows.filter(func(r: Dictionary) -> bool: return r.n > 0)
	var costs: Array = d.rows.filter(func(r: Dictionary) -> bool: return r.n < 0)
	for part: Array in [gains, costs]:
		for r: Dictionary in shortened(part):
			_line(box, r)
	box.add_child(HSeparator.new())
	_line(box, { name = "Each turn", n = d.total, note = "", icon = "hourglass" }, true)
	for r: Dictionary in d.after:
		_line(box, r)
	return box


## The biggest ROWS - 1 rows of `rows`, the others in one.
static func shortened(rows: Array) -> Array:
	var out := rows.duplicate()
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return absi(a.n) > absi(b.n))
	@warning_ignore("integer_division")
	var most := ROWS / 2
	if out.size() <= most:
		return out
	var rest := 0
	for r: Dictionary in out.slice(most - 1):
		rest += r.n
	var n := out.size() - most + 1
	out.resize(most - 1)
	out.append({ name = "%d more" % n, n = rest, note = "", icon = out[0].icon })
	return out


static func _line(box: Control, r: Dictionary, bold := false) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	box.add_child(row)
	row.add_child(Ink.Symbol.new(r.icon, UiTheme.INK, 20.0))
	var name := UiTheme.label(row, r.name, UiTheme.FONT, UiTheme.INK)
	var note := UiTheme.label(row, r.note, 16, UiTheme.INK_DIM)
	note.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	note.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	var num := UiTheme.label(row, "%+d" % r.n, UiTheme.FONT, UnitCard.GOOD.darkened(0.25) if r.n > 0 else UiTheme.BLOOD if r.n < 0 else UiTheme.INK)
	num.add_theme_font_override("font", UiTheme.font("bold"))
	if bold:
		name.add_theme_font_override("font", UiTheme.font("bold"))
