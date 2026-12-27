extends RefCounted
## The list behind the gold and the other resources (owner note 171): its rows make exactly the figures on the bars, for every faction, over some
## turns of a real campaign. And the Assault button says when it will work (note 170).

var tree: SceneTree


func needs_tree() -> bool:
	return true


static func sum(rows: Array) -> int:
	return rows.reduce(func(n: int, r: Dictionary) -> int: return n + r.n, 0)


func test_the_rows_make_the_figures_on_the_bars() -> void:
	var seen := { }
	for kind: String in GameData.FACTIONS:
		var c := Campaign.from_state(Campaign.generated(4, "small", kind, 3))
		c.advance()
		for turn in 8:
			for f in c.state.factions.size():
				if not c.state.factions[f].alive:
					continue
				var who := "%s, turn %d" % [c.faction_kind(f), c.state.turn]
				var g := Ledger.gold(c, f)
				T.eq(sum(g.rows), c.income(f) - c.upkeep(f), "gold of " + who) if sum(g.rows) != c.income(f) - c.upkeep(f) else null
				T.eq(g.total, c.income(f) - c.upkeep(f), "its sum")  if g.total != c.income(f) - c.upkeep(f) else null
				var s := Ledger.store(c, f)
				T.eq(sum(s.rows), c.store_change(f), "store of " + who) if sum(s.rows) != c.store_change(f) else null
				var d := Ledger.food(c, f)
				T.eq(sum(d.rows), d.total, "food of " + who) if sum(d.rows) != d.total else null
				seen[c.faction_kind(f)] = true
				for r: Dictionary in g.rows + s.rows + d.rows + g.after:
					T.ok(r.name != "" and InkIcons.has(r.icon), "a name and a sign: %s" % r) if r.name == "" or not InkIcons.has(r.icon) else null
			c.end_turn()
			var ev := c.advance()
			while ev.kind == "battle":
				c.auto_resolve()
				ev = c.advance()
			if ev.kind == "over":
				break
	T.eq(seen.size(), GameData.FACTIONS.size(), "every faction was looked at")


func test_a_long_list_is_shortened_without_losing_a_coin() -> void:
	var rows: Array = []
	for i in 30:
		rows.append({ name = "Town %d" % i, n = i + 1, note = "", icon = "town" })
	var out := LedgerTip.shortened(rows)
	T.ok(out.size() <= LedgerTip.ROWS, "%d rows" % out.size())
	T.eq(sum(out), sum(rows), "the same sum")
	T.eq(out[0].n, 30, "the biggest first")


func test_the_bar_opens_the_list() -> void:
	var c := Campaign.from_state(Campaign.generated(4, "small", "crown", 3))
	c.advance()
	var m := MapScreen.new()
	tree.root.add_child(m)
	m.open(c)
	for key: String in ["gold", "coal"]:
		var tip: LedgerTip = m._stat_slot[key].get_node("Ledger")
		var box := tip._make_custom_tooltip("") as Control
		var text := " ".join(box.find_children("*", "Label", true, false).map(func(l: Label) -> String: return l.text))
		T.ok("Each turn" in text, "%s: %s" % [key, text])
		box.free()
	m.free()


func test_the_assault_button_says_when() -> void:
	var c := Campaign.from_state(Campaign.generated(4, "small", "humans", 3))
	c.advance()
	var at := range(c.state.cities.size()).filter(func(i: int) -> bool: return c.state.cities[i].owner != 0)[0] as int
	var town: Dictionary = c.state.cities[at]
	town.buildings.wall = 1
	town.garrison_regiments.assign(c.state.new_regiments({ "swarm": 60 }))
	var a: Dictionary = c.state.armies.filter(func(x: Dictionary) -> bool: return x.faction == 0)[0]
	a.cell = town.cell
	town.siege = { faction = 0, armies = [a.id], turns = 0, ladder_points = 0.0, men = 200 }
	var turns: int = c.ladder_eta(at, CampaignData.LADDERS_TO_ASSAULT).turns
	T.ok(turns > c.ladder_eta(at).turns, "two ladders take longer than one (%d)" % turns)
	var p := ArmyPanel.new()
	tree.root.add_child(p)
	p.show_army(c, a.id, at)
	T.ok(p._assault.visible and p._assault.disabled and str(turns) in p._assault.text, "the button: " + p._assault.text)
	town.siege.ladder_points = CampaignData.LADDER_COST * CampaignData.LADDERS_TO_ASSAULT
	p.show_army(c, a.id, at)
	T.ok(not p._assault.disabled and p._assault.text == "Assault", "ready: " + p._assault.text)
	p.free()


## Owner note 172: two buttons, the whole regiment for its full price or a part that fills up.
func test_one_hires_a_whole_regiment_or_a_part() -> void:
	var c := Campaign.from_state(Campaign.generated(4, "small", "cult", 3))
	c.advance()
	var home := range(c.state.cities.size()).filter(func(i: int) -> bool: return c.state.cities[i].owner == 0)[0] as int
	var cost: int = GameData.UNITS.zealot.cost
	var full := Regiments.size_of("zealot")
	var part := Campaign.part_men("zealot")
	T.ok(part >= full / 4 and part <= full / 2, "a part is about a third: %d of %d" % [part, full])
	T.eq(Campaign.part_men("ram"), 0, "a machine comes whole")
	c.state.factions[0].gold = cost * part + 3
	var s := CityScreen.new()
	tree.root.add_child(s)
	s.open(c, home)
	s.open_panel()
	var b := s.recruit_buttons("zealot")
	T.eq(s.recruit_card("zealot").price_text(), str(cost * full), "the card tells the full price")
	T.ok(b[0].disabled and not b[1].disabled, "gold for a part only")
	T.ok(str(cost * part) in b[1].text, "with its price: " + b[1].text)
	var before := Regiments.men(c.state.cities[home].garrison_regiments)
	b[1].pressed.emit()
	T.eq(Regiments.men(c.state.cities[home].garrison_regiments) - before, part, "the part is hired")
	T.eq(c.state.factions[0].gold, 3, "and paid")
	c.state.factions[0].gold = cost * full * 2
	s.refresh()
	T.ok(not b[0].disabled and not b[1].disabled, "with gold for all of it both can be pressed")
	b[0].pressed.emit()
	T.eq(Regiments.men(c.state.cities[home].garrison_regiments) - before, part + full, "the whole regiment")
	c.state.factions[0].gold = cost * 10
	s.refresh()
	T.ok("10 for" in b[1].text and not b[1].disabled, "with little gold a smaller part: " + b[1].text)
	s.free()
