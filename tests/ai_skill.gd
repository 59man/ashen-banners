extends SceneTree
## Does the computer play better the harder it is set? (owner note 183). Not part of the self-check. Two equal armies in the open field, each
## side at its own difficulty, both ways round; or the storm of a town, where the attacker's level changes and the defender stays at normal, and the reverse.
##   godot --headless --path . -s tests/ai_skill.gd -- --field=hard,normal [--factions=humans,dead] [--seeds=2]     a line for each faction
##   godot --headless --path . -s tests/ai_skill.gd -- --siege=attack|defend --level=hard [--factions=..] [--seeds=1]
## One process for each pair or level, several at once.

const HC := preload("res://tests/hero_check.gd")
const LIMIT := 600.0

var mixed := false # --mixed: a regiment of each troop the faction hires
var first := 1 # --first=4: the seed to begin with, so that one measurement can be split over several processes
var scale := 1 # --men=3: that many times the army, so there are several regiments of a kind


func _initialize() -> void:
	var a := { }
	for s in OS.get_cmdline_user_args():
		a[s.get_slice("=", 0).trim_prefix("--")] = s.substr(s.find("=") + 1)
	var factions: Array = Array(a.get("factions", ",".join(HC.ARMY.keys())).split(","))
	var seeds := int(a.get("seeds", "2"))
	mixed = a.has("--mixed") or a.has("mixed")
	scale = int(a.get("men", "1"))
	first = int(a.get("first", "1"))
	for f: String in factions:
		if a.has("field"):
			_field(f, a.field.split(","), seeds)
		else:
			_siege(f, a.siege == "attack", a.get("level", "normal"), seeds)
	quit()


func _army(faction: String, level: String) -> Dictionary:
	var units: Dictionary = HC.ARMY[faction].duplicate()
	if mixed:
		units = { }
		for tier in GameData.FACTIONS[faction].recruits:
			for k in tier:
				if GameData.place_of(GameData.UNITS[k].cls) in ["front", "back", "flank"]:
					units[k] = mini(Regiments.size_of(k), 60)
	for k in units:
		units[k] *= scale
	return {
		faction = faction,
		controller = "ai",
		ai_level = _level(level),
		hero = GameData.FACTIONS[faction].heroes[0],
		units = units,
		at = Vector2.ZERO,
		abilities = GameData.UNITS[GameData.FACTIONS[faction].heroes[0]].get("abilities", []),
	}


## "hard", or a level with single knobs changed: "normal:flank=false:reserve=0.1".
func _level(text: String) -> Dictionary:
	var parts := text.split(":")
	var level := CampaignData.ai_level(parts[0]).duplicate()
	for k in parts.slice(1):
		assert(level.has(k.get_slice("=", 0)), "no such knob: " + k)
		level[k.get_slice("=", 0)] = str_to_var(k.get_slice("=", 1))
	return level


func _men(sim: BattleSim, side: int) -> int:
	return sim.units.filter(func(u: SimUnit) -> bool: return u.side == side and not u.dead and not u.structure).size()


func _field(f: String, pair: PackedStringArray, seeds: int) -> void:
	var won := [0, 0]
	var left := [0, 0]
	var secs := 0.0
	var n := 0
	for s in range(first, first + seeds):
		for swap in 2:
			var st := BattleSetup.new()
			st.seed = s
			for i in 2:
				st.sides.append(_army(f, pair[i ^ swap]))
			st.arena = BattleSetup.arena_for(st.total_units(), true)
			st.sides[0].at = Vector2(0.3 * st.arena.size.x, st.arena.size.y / 2.0)
			st.sides[1].at = Vector2(0.7 * st.arena.size.x, st.arena.size.y / 2.0)
			var sim := BattleSim.new(st)
			while not sim.over() and sim.time < LIMIT:
				sim.step()
			n += 1
			secs += sim.time
			for i in 2:
				left[i ^ swap] += _men(sim, i)
			if sim.over() and sim.result().winner in [0, 1]:
				won[sim.result().winner ^ swap] += 1
	print("SKILL field %s: %s won %d, %s won %d, of %d; men left %d to %d; %.0f s a battle" % [f, pair[0], won[0], pair[1], won[1], n, left[0], left[1], secs / n])


func _siege(f: String, attack: bool, level: String, seeds: int) -> void:
	var foe := "humans" if f != "humans" else "dead"
	var won := 0
	var own := 0
	var other := 0
	var secs := 0.0
	for s in range(first, first + seeds):
		var sides: Array[Dictionary] = [_army(f, level if attack else "normal"), _army(foe if attack else f, "normal" if attack else level)]
		if not attack:
			sides[0] = _army(foe, "normal")
		var st := Presets.built(sides, "siege", { wall = 1, towers = 1, ladders = 4 }, s)
		for i in 2:
			st.sides[i].ai_level = sides[i].ai_level
		var sim := BattleSim.new(st)
		while not sim.over():
			sim.step()
		var me := 0 if attack else 1
		won += 1 if sim.result().winner == me else 0
		own += _men(sim, me)
		other += _men(sim, 1 - me)
		secs += sim.time
	print("SKILL siege %s %s at %s: won %d of %d; men left %d, foe %d; %.0f s a storm" % [f, "attacks" if attack else "defends", level, won, seeds, own, other, secs / seeds])
