extends SceneTree
## Owner notes 135, 136: are the factions worth the same gold? Not part of the test run or selfcheck.
##   godot --headless --path . -s tests/army_check.gd -- [--tier=1|2|3] [--gold=4000] [--shard=I/N] [--only=crown] [--guns=0.2]
## Whole armies of `tier` at equal whole price (half foot, a quarter shooters, a quarter riders, each class shared evenly among the troops the
## faction has of it at that tier, else of the tier below; a class it lacks goes to the foot; the Crown spends `guns` of its gold on carts),
## deployed in full, computer-played, no heroes, every pair from both sides.
## Lines: `ARMY tier=.. a vs b: score` (the share of value left, a's minus b's, mean of the two sides), and at the end `FACTION .. score=..`.

const FACTIONS := ["humans", "dead", "beasts", "cult", "crown", "throne"]
const SHARE := { inf = 0.5, rng = 0.25, cav = 0.25 }
const TIME := 150.0
const BONE := 5.0

var gold := 4000.0
var guns := 0.2


func price(key: String) -> float:
	return Campaign.unit_value(key) + BONE * GameData.UNITS[key].get("bones", 0)


## The line troops of `faction` of class `cls` at `tier`, else of the highest tier below that has any.
func line(faction: String, cls: String, tier: int) -> Array:
	for t in range(tier, 0, -1):
		var out := GameData.UNITS.keys().filter(
			func(k: String) -> bool:
				var d: Dictionary = GameData.UNITS[k]
				return d.get("faction", "") == faction and d.cls == cls and d.get("tier", 1) == t and d.get("regiment", 60) > 1 and not d.has("spell") and not d.get("machine", false) and price(k) > 0.0
		)
		if not out.is_empty():
			return out
	return []


func army(faction: String, tier: int) -> Dictionary:
	var out := { }
	var left := gold
	if faction == "crown" and guns > 0.0:
		var carts := maxi(1, roundi(gold * guns / price("ribauldequin")))
		out["ribauldequin"] = carts
		left -= carts * price("ribauldequin")
	var share := SHARE.duplicate()
	for c: String in ["rng", "cav"]:
		if line(faction, c, tier).is_empty():
			share.inf += share[c]
			share[c] = 0.0
	for c: String in share:
		var keys := line(faction, c, tier)
		for k: String in keys:
			if share[c] > 0.0:
				out[k] = maxi(1, roundi(left * share[c] / keys.size() / price(k)))
	return out


func fight(a: Dictionary, fa: String, b: Dictionary, fb: String) -> float:
	var st := BattleSetup.new()
	st.seed = 1
	st.arena = Rect2(0, 0, 420, 280)
	st.sides = [
		{ faction = fa, controller = "ai", hero = "", units = a, at = Vector2(150, 140) },
		{ faction = fb, controller = "ai", hero = "", units = b, at = Vector2(270, 140) },
	]
	var s := BattleSim.new(st)
	var whole := [0.0, 0.0]
	for u in s.units:
		whole[u.side] += price(u.key)
	while s.winner() == -1 and s.time < TIME:
		s.step()
	var left := [0.0, 0.0]
	for u in s.units:
		if not u.dead and u.side < 2:
			left[u.side] += price(u.key) * (0.5 if u.routed else 1.0)
	return left[0] / whole[0] - left[1] / whole[1]


func _initialize() -> void:
	var shard := [0, 1]
	var tier := 1
	var only := ""
	for a in OS.get_cmdline_user_args():
		var v := a.get_slice("=", 1)
		match a.get_slice("=", 0):
			"--shard":
				shard = [int(v.get_slice("/", 0)), int(v.get_slice("/", 1))]
			"--tier":
				tier = int(v)
			"--gold":
				gold = float(v)
			"--guns":
				guns = float(v)
			"--only":
				only = v
	var sums := { }
	var n := -1
	for i in FACTIONS.size():
		for j in range(i + 1, FACTIONS.size()):
			var fa: String = FACTIONS[i]
			var fb: String = FACTIONS[j]
			if only != "" and not only in [fa, fb]:
				continue
			n += 1
			if n % shard[1] != shard[0]:
				continue
			var a := army(fa, tier)
			var b := army(fb, tier)
			var score := (fight(a, fa, b, fb) - fight(b, fb, a, fa)) * 0.5
			for f: Array in [[fa, score], [fb, -score]]:
				sums.get_or_add(f[0], []).append(f[1])
			print("ARMY tier=%d %s vs %s: %.2f   %s | %s" % [tier, fa, fb, score, a, b])
	for f: String in sums:
		print("FACTION tier=%d %s score=%.2f fights=%d" % [tier, f, sums[f].reduce(func(x: float, y: float) -> float: return x + y, 0.0) / sums[f].size(), sums[f].size()])
	quit()
