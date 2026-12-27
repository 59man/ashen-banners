class_name Ledger
extends RefCounted
## Where a faction's gold and its other resources come from and where they go in the next turn (owner note 171): one row for each town, camp,
## army and garrison. The sums are Campaign's own figures (income, upkeep, store_change); a row's share of the upkeep is worked out here.
## A row: { name, n (what it adds, negative what it takes), note (what it is made of, "" for none), icon (an InkIcons kind) }.


## { rows, total, after }: `total` is income less upkeep, `after` the rows paid besides it (refilling).
static func gold(c: Campaign, faction: int) -> Dictionary:
	var rows: Array[Dictionary] = []
	var kind := c.faction_kind(faction)
	var set := CampaignData.buildings_of(kind)
	for t: Dictionary in c.state.cities:
		if t.owner == faction:
			var parts := PackedStringArray(["town %d" % CampaignData.CITY_INCOME])
			for key: String in set:
				if set[key].has("income") and int(set[key].income[t.buildings.get(key, 0)]) > 0:
					parts.append("%s %d" % [set[key].name, set[key].income[t.buildings.get(key, 0)]])
			if int(t.get("raided_by", -1)) >= 0:
				parts.append("raided -%d%%" % roundi(CampaignData.RAID_INCOME_CUT * 100.0))
			rows.append(_row(town_name(c, t), c.city_gold(t, set), ", ".join(parts), "town"))
	for a: Dictionary in c.state.armies:
		if a.faction == faction:
			var n := c.camp_gold(a, set)
			if n > 0:
				rows.append(_row("Camp of " + c.army_name(a.id), n, "", "town"))
	_settle(rows, c.income(faction))
	var costs := _upkeep(c, faction)
	_settle(costs, -c.upkeep(faction))
	rows.append_array(costs)
	var refill := 0
	var men := 0
	var plan := c.refill_forecast(faction)
	for id: int in plan:
		refill += int(plan[id].gold)
		men += int(plan[id].men)
	var after: Array[Dictionary] = []
	if refill > 0:
		after.append(_row("Refilling regiments", -refill, "%d men" % men, "helm"))
	return { rows = rows, total = c.income(faction) - c.upkeep(faction), after = after }


## The same for the faction's own resource (grain, bones, coal ...); `total` is Campaign.store_change.
static func store(c: Campaign, faction: int) -> Dictionary:
	var rows: Array[Dictionary] = []
	var key := c.resource_key(faction)
	if key == "":
		return { rows = rows, total = 0, after = [] as Array[Dictionary] }
	var kind := c.faction_kind(faction)
	var set := CampaignData.buildings_of(kind)
	for t: Dictionary in c.state.cities:
		if t.owner == faction:
			var land := int(CampaignData.resource(kind).city)
			var parts := PackedStringArray(["town %d" % land] if land > 0 else [])
			rows.append(_row(town_name(c, t), land + _from_buildings(set, t.buildings, key, parts), ", ".join(parts), "town"))
	for a: Dictionary in c.state.armies:
		if a.faction == faction and a.get("camp", { }).get("encamped", false):
			var parts := PackedStringArray()
			var n := _from_buildings(set, a.camp.buildings, key, parts)
			rows.append(_row("Camp of " + c.army_name(a.id), n, ", ".join(parts), "town"))
	rows = rows.filter(func(r: Dictionary) -> bool: return r.n != 0)
	_settle(rows, c.resource_income(faction))
	var due := c.resource_due(faction)
	if due > 0:
		rows.append(_row({ coal = "Machines on the march", meat = "Eaten by the horde", captives = "Eaten" }.get(key, "Used"), -due, "if all of them march" if key == "coal" else "", "flame" if key == "coal" else "food"))
	var plan := c.refill_forecast(faction)
	var refill := 0
	var men := 0
	for id: int in plan:
		refill += int(plan[id].store)
		men += int(plan[id].men)
	if refill > 0:
		rows.append(_row("Refilling regiments", -refill, "%d men" % men, "helm"))
	return { rows = rows, total = c.store_change(faction), after = [] as Array[Dictionary] }


## What the lands feed and who eats of it: `total` is what is left (below 0: the troops above it cost more, Campaign.upkeep).
static func food(c: Campaign, faction: int) -> Dictionary:
	var rows: Array[Dictionary] = []
	var set := CampaignData.buildings_of(c.faction_kind(faction))
	for t: Dictionary in c.state.cities:
		if t.owner == faction:
			var parts := PackedStringArray(["town %d" % CampaignData.SUPPORT_BASE])
			var n := CampaignData.SUPPORT_BASE + _from_buildings(set, t.buildings, "", parts, "support")
			rows.append(_row(town_name(c, t), n, ", ".join(parts), "town"))
	var eaten: Array[Dictionary] = []
	for g: Dictionary in _forces(c, faction):
		eaten.append(_row(g.name, -roundi(c.feed(faction, { }, g.troops)) if not g.troops.is_empty() else 0, "", g.icon))
	eaten = eaten.filter(func(r: Dictionary) -> bool: return r.n != 0)
	_settle(eaten, -roundi(c.feed(faction)))
	rows.append_array(eaten)
	return { rows = rows, total = c.support(faction) - roundi(c.feed(faction)), after = [] as Array[Dictionary] }


static func town_name(c: Campaign, t: Dictionary) -> String:
	return c.map().nodes[t.node].city


static func _row(name: String, n: int, note: String, icon: String) -> Dictionary:
	return { name = name, n = n, note = note, icon = icon }


static func _from_buildings(set: Dictionary, built: Dictionary, key: String, parts: PackedStringArray, field := "") -> int:
	var n := 0
	var f := field if field != "" else key + "_income"
	for b: String in set:
		if set[b].has(f) and int(set[b][f][built.get(b, 0)]) > 0:
			n += int(set[b][f][built.get(b, 0)])
			parts.append("%s %d" % [set[b].name, set[b][f][built.get(b, 0)]])
	return n


## Every army and garrison with men or a hero: { name, icon, troops (unit key to men), army }.
static func _forces(c: Campaign, faction: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for a: Dictionary in c.state.armies:
		if a.faction == faction:
			out.append({ name = c.army_name(a.id), icon = "banner", troops = Regiments.counts(a.regiments), army = a })
	for t: Dictionary in c.state.cities:
		if t.owner == faction and not t.garrison_regiments.is_empty():
			out.append({ name = "Garrison of " + town_name(c, t), icon = "helm", troops = Regiments.counts(t.garrison_regiments), army = { } })
	return out


## The upkeep by army and garrison, and what the troops above the land's support cost more, as one row.
static func _upkeep(c: Campaign, faction: int) -> Array[Dictionary]:
	var rows: Array[Dictionary] = []
	var pays: bool = CampaignData.economy(c.faction_kind(faction)).get("upkeep", true)
	var sum := 0.0
	for g: Dictionary in _forces(c, faction):
		var own := 0.0
		if pays:
			for k: String in g.troops:
				own += ceili(g.troops[k] / 10.0) * float(GameData.UNITS[k].get("upkeep", 0.0))
		if not g.army.is_empty():
			own += c.hero_upkeep(g.army)
		sum += own
		rows.append(_row(g.name, -roundi(own), "%d men" % g.troops.values().reduce(func(a: int, b: int) -> int: return a + b, 0), g.icon))
	var over := c.upkeep(faction) - roundi(sum)
	if pays and over > 0 and c.feed(faction) > c.support(faction):
		rows.append(_row("More men than your land feeds", -over, "%d of %d" % [roundi(c.feed(faction)), c.support(faction)], "food"))
	return rows.filter(func(r: Dictionary) -> bool: return r.n != 0)


## Lays what rounding left over on the biggest row, so that the rows make the figure on the bar.
static func _settle(rows: Array[Dictionary], sum: int) -> void:
	if rows.is_empty():
		return
	var big: Dictionary = rows[0]
	var have := 0
	for r in rows:
		have += r.n
		if absi(r.n) > absi(big.n):
			big = r
	big.n += sum - have
