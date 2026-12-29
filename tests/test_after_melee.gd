extends RefCounted
## Owner note 199: Ghouls led by the computer walked back and sorted themselves anew between two orders. A regiment's place stood still while its
## men fought, so when the foe was gone they first walked back to it.

const T = preload("res://tests/t.gd")


func test_a_regiment_goes_on_from_where_it_fought() -> void:
	var st := Presets.make("field", 1, 1.2)
	for s: Dictionary in st.sides:
		s.controller = "ai"
	var sim := BattleSim.new(st)
	var step := 0
	var open := { } # regiment to [step its melee ended, { man: [last place, metres back] }]
	var men := 0
	var back := 0.0
	while sim.time < 60.0 and not sim.over():
		sim.step()
		step += 1
		for side: SimSide in sim.sides:
			for b: int in side.bands:
				var band: Band = side.bands[b]
				var k := side.index * 1000 + b
				if open.has(k):
					for id: int in open[k][1]:
						var u := sim.units[id]
						var m: Array = open[k][1][id]
						if not u.dead and not u.routed:
							m[1] += maxf(0.0, -(u.pos - m[0]).dot(u.pos.direction_to(band.goal)))
							m[0] = u.pos
					if band.melee > open[k][0] or step - open[k][0] > 150:
						for m: Array in open[k][1].values():
							men += 1
							back += m[1]
						open.erase(k)
				elif GameData.UNITS[band.key].cls == "inf" and band.melee >= 0 and step - band.melee == 5 and band.anchor.distance_to(band.goal) > 3.0:
					var now := { }
					for id: int in band.ranks:
						now[id] = [sim.units[id].pos, 0.0]
					open[k] = [step, now]
	T.ok(men > 100, "regiments came out of a melee: %d men" % men)
	T.ok(back / maxi(men, 1) < 3.0, "they walk %.1f m back from where they are sent" % (back / maxi(men, 1)))
