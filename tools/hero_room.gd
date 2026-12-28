extends SceneTree
## The hero room (tools/hero_room.sh): the game's own hero panel with every hero drawn in pieces (HeroLook.has), at any rank, with any item and mark,
## to look at. Not part of the game. A click on an item puts it on or takes it off; the panel itself works as in a campaign.
##   --type=ranger --level=7 --shot=<file.png>   starts with that hero, and with --shot saves one picture and ends.

var _camp: Campaign
var _panel: HeroPanel
var _buttons: Array[Array] = [] # [button, a call that says whether it is on]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var opt := { type = "hero", level = "1", shot = "" }
	for a in OS.get_cmdline_user_args():
		opt[a.get_slice("=", 0).trim_prefix("--")] = a.get_slice("=", 1)
	Controls.ensure()
	root.content_scale_size = Vector2i(1840, 1035) # the panel and all the buttons beside it
	_camp = Campaign.create(1)
	var back := ColorRect.new()
	back.color = Color("#2a2620")
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(back)
	var centre := CenterContainer.new()
	centre.set_anchors_preset(Control.PRESET_FULL_RECT)
	centre.theme = UiTheme.make()
	root.add_child(centre)
	var card := PanelContainer.new()
	centre.add_child(card)
	var all := HBoxContainer.new()
	all.add_theme_constant_override("separation", 30)
	card.add_child(all)
	_panel = HeroPanel.new()
	all.add_child(_panel)
	var side := VBoxContainer.new()
	side.add_theme_constant_override("separation", 6)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.custom_minimum_size.y = minf(root.get_visible_rect().size.y - 60.0, 1100.0)
	all.add_child(scroll)
	scroll.add_child(side)
	_row(side, "Hero", GameData.UNITS.keys().filter(func(k: String) -> bool: return GameData.UNITS[k].cls == "hero" and HeroLook.has(k)),
		func(k: String) -> String: return GameData.UNITS[k].name, func(k: String) -> bool: return _rec().type == k, _show)
	_row(side, "Level", HeroLook.RANKS, func(l: int) -> String: return str(l), func(l: int) -> bool: return _rec().level == l,
		func(l: int) -> void:
			_rec().level = l
			_rec().xp = CampaignData.HERO_XP[mini(l - 1, CampaignData.HERO_XP.size() - 1)])
	for slot: String in Heroes.SLOTS:
		_row(side, slot.capitalize(), GameData.ITEMS.keys().filter(func(k: String) -> bool: return GameData.ITEMS[k].slot == slot),
			func(k: String) -> String: return GameData.ITEMS[k].name, func(k: String) -> bool: return _rec().gear.get(slot, "") == k,
			func(k: String) -> void:
				if _rec().gear.get(slot, "") == k:
					_rec().gear.erase(slot)
				else:
					_rec().gear[slot] = k)
	_row(side, "Marks of skills and stories", Heroes.EFFECT_KEYS, func(k: String) -> String: return k.capitalize(),
		func(k: String) -> bool: return _rec().traits.any(func(t: Dictionary) -> bool: return t.has(k)),
		func(k: String) -> void:
			var had: Array = _rec().traits.filter(func(t: Dictionary) -> bool: return t.has(k))
			if had.is_empty():
				_rec().traits.append({ k: ["war_cry"] if k == "ability" else 1 if k in ["sight", "points", "summon_max", "deathless"] else 0.1 })
			else:
				_rec().traits.erase(had[0]))
	_row(side, "Health", ["Wounded"], func(k: String) -> String: return k, func(_k: String) -> bool: return _rec().wounded > 0,
		func(_k: String) -> void: _rec().wounded = 0 if _rec().wounded > 0 else 3)
	_show(opt.type)
	_rec().level = int(opt.level)
	_refresh()
	if opt.shot != "":
		for i in 12:
			await process_frame
		await RenderingServer.frame_post_draw
		print("SHOT ", opt.shot, " err=", root.get_texture().get_image().save_png(opt.shot))
		quit()


func _rec() -> Dictionary:
	return _camp.state.armies[0].champion


## Hero `type`, at the level and with the things the last one had.
func _show(type: String) -> void:
	var a: Dictionary = _camp.state.armies[0]
	var old: Dictionary = a.get("champion", { })
	var rec := Heroes.new_record(type, GameData.UNITS[type].name)
	rec.main = true
	for k in ["level", "xp", "gear", "traits", "wounded"]:
		rec[k] = old.get(k, rec[k])
	a.hero = type
	a.champion = rec


func _row(side: Control, title: String, keys: Array, words: Callable, on: Callable, press: Callable) -> void:
	UiTheme.label(side, title, 18, UiTheme.INK_DIM)
	var flow := HFlowContainer.new()
	flow.custom_minimum_size.x = 620
	side.add_child(flow)
	for k: Variant in keys:
		var b := UiTheme.button(flow, words.call(k), Vector2(0, 38))
		b.add_theme_font_size_override("font_size", 18)
		b.pressed.connect(
			func() -> void:
				press.call(k)
				_refresh()
		)
		_buttons.append([b, on.bind(k)])


func _refresh() -> void:
	_panel.show_army(_camp, _camp.state.armies[0].id)
	for p: Array in _buttons:
		p[0].modulate = Color(1.0, 0.8, 0.35) if p[1].call() else Color.WHITE
