extends RefCounted
## The Coiled Throne's captives (owner note 71): battles, towns and pens give them, beasts cost them, and they feed the men above the land's support.


func _throne() -> Campaign:
	return Campaign.from_state(Campaign.generated(1, "small", "throne", 2))


func _home(c: Campaign) -> int:
	for i in c.state.cities.size():
		if c.state.cities[i].owner == 0:
			return i
	return -1


func test_a_beast_costs_captives_beside_its_gold() -> void:
	var c := _throne()
	var home := _home(c)
	c.state.cities[home].buildings.stable = 2
	c.state.factions[0].gold = 9999
	T.eq(c.store(0), CampaignData.resource("throne").start, "it starts with some")
	var price := c.store_price(0, "great_serpent", 1)
	T.ok(price > 0, "a serpent has a price in captives")
	c.state.factions[0].captives = price + 5
	T.ok(c.recruit(home, "great_serpent", 1), "hired")
	T.eq(c.store(0), 5, "its captives are spent")
	T.eq(c.can_recruit(home, "great_serpent", 1), "Not enough captives", "none for a second")
	T.eq(c.can_recruit(home, "fangling"), "", "men need none")


func test_captives_feed_the_men_above_the_support() -> void:
	var c := _throne()
	var a: Dictionary = c.state.armies.filter(func(x: Dictionary) -> bool: return x.faction == 0)[0]
	T.eq(c.captives_eaten(0), 0, "the land feeds the first army")
	a.regiments.append_array(c.state.new_regiments({ fangling = c.support(0) + 200 }))
	c.state.factions[0].captives = 0
	var hungry := c.upkeep(0)
	c.state.factions[0].captives = 9999
	T.ok(c.upkeep(0) < hungry, "fed men cost less: %d, unfed %d" % [c.upkeep(0), hungry])
	var over := c.feed(0) - c.support(0)
	T.eq(c.captives_eaten(0), ceili(over / CampaignData.CAPTIVE_FEEDS), "one for every CAPTIVE_FEEDS")
	c._resource_round(0)
	T.eq(c.store(0), 9999 - ceili(over / CampaignData.CAPTIVE_FEEDS) + c.resource_income(0), "eaten in the round")


func test_a_taken_town_gives_captives() -> void:
	var c := _throne()
	for i in c.state.cities.size():
		if c.state.cities[i].owner != 0:
			var had := c.store(0)
			c._take_city(i, 0)
			T.eq(c.store(0) - had, CampaignData.CONVERT_TOWN[c.state.cities[i].size], "its people")
			return


func test_no_other_faction_has_captives() -> void:
	var c := Campaign.create(1)
	T.eq(c.captives_eaten(0) + c.store_price(0, "great_serpent", 3), 0, "the Humans")
