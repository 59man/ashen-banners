extends RefCounted
## Leaving a campaign battle half fought: who has fallen stays fallen, and the men still standing are calculated to the end (owner note 174).

const F := preload("res://tests/test_findings.gd")


## A campaign in which an army of the Humans has met one of another faction in the field; returns [campaign, setup].
func meeting(mine: Dictionary, theirs: Dictionary) -> Array:
	var c: Campaign = F.game("humans")
	var a: Dictionary = F.army_of(c, 0)
	var b: Dictionary = F.army_of(c, 1)
	a.regiments.assign(c.state.new_regiments(mine))
	b.regiments.assign(c.state.new_regiments(theirs))
	b.cell = c._free_cell_near(a.cell + Vector2i(4, 0), -2)
	a.cell = c.grid.circle(b.cell, 1.0).filter(func(x: Vector2i) -> bool: return x != b.cell and c.grid.cost(x) < INF)[0]
	c.attack_army(a.id, b.id)
	return [c, c.battle_setup(1.0)]


func fight(st: BattleSetup, secs: float) -> BattleSim:
	for d in st.sides:
		d.controller = "ai"
	var sim := BattleSim.new(st)
	while sim.time < secs and not sim.over():
		sim.step()
	return sim


func men(d: Dictionary) -> int:
	return d.values().reduce(func(a: int, b: int) -> int: return a + b, 0)


func test_the_fallen_stay_fallen_and_the_rest_is_calculated() -> void:
	for secs: float in [0.0, 25.0, 40.0]:
		var m := meeting({ spearman = 180, archer = 80 }, { swarm = 240, gravebow = 60 })
		var c: Campaign = m[0]
		var st: BattleSetup = m[1]
		T.eq(c.state.pending_battle.get("kind"), "field", "they meet")
		var sim := fight(st, secs)
		if sim.over():
			continue
		var fallen := [0, 0]
		for u in sim.units:
			fallen[u.side] += 1 if u.dead and not u.fled and u.band >= 0 and not u.raised else 0
		var r := AutoResolve.finish(sim, st, c.rng)
		T.ok(r.winner in [0, 1], "after %.0f s somebody wins" % secs)
		for i in 2:
			var all := Regiments.men(BattleSetup.regiments_of(st.sides[i])) + 1
			T.eq(men(r.survivors[i]) + men(r.losses[i]), all, "side %d: every man is alive or lost" % i)
			T.ok(men(r.losses[i]) >= fallen[i], "side %d: %d lost in the end, %d had fallen" % [i, men(r.losses[i]), fallen[i]])
			T.eq(men(r.regiment_losses[i]), men(r.losses[i]) - r.losses[i].get(st.sides[i].hero, 0), "side %d: by regiment the same" % i)
		var had := Regiments.men(F.army_of(c, 0).regiments)
		var res := c.apply_result(st, r)
		T.ok(c.state.pending_battle.is_empty(), "the campaign goes on")
		T.eq(res.winner_side, r.winner, "with its winner")
		var a: Array = c.state.armies.filter(func(x: Dictionary) -> bool: return x.faction == 0)
		if r.winner == 0:
			T.eq(Regiments.men(a[0].regiments), had - men(r.regiment_losses[0]), "the army has lost these men")


## Calculated from the middle of the fight it ends as the fight would have in most cases; a side already beaten does not win.
func test_who_is_beaten_on_the_field_does_not_win_by_leaving() -> void:
	var m := meeting({ spearman = 60 }, { swarm = 600, gravebow = 60 })
	var sim := fight(m[1], 200.0)
	for u in sim.units: # one man of the beaten side still stands
		if u.side == 0 and u.band >= 0:
			u.dead = u.id != sim.sides[0].bands[u.band].men[0].id
	var r := AutoResolve.finish(sim, m[1], m[0].rng)
	T.eq(r.winner, 1, "the others win")


func test_the_button_leaves_a_result_for_the_campaign() -> void:
	var m := meeting({ spearman = 120 }, { swarm = 120 })
	CampaignScene.current = m[0]
	Battle.return_scene = CampaignScene.CAMPAIGN_SCENE
	var vp := SubViewport.new()
	(Engine.get_main_loop() as SceneTree).root.add_child(vp)
	var b: Battle = load("res://game/battle.tscn").instantiate()
	vp.add_child(b)
	b.start(m[1])
	b.leave()
	T.ok(Battle.last_result != null and Battle.last_setup != null, "the campaign finds the calculated end")
	T.ok(Battle.last_result.winner >= 0, "with a winner")
	b.free()
	vp.free()
	Battle.last_result = null
	Battle.last_setup = null
	Battle.return_scene = Battle.MENU_SCENE
	CampaignScene.current = null
