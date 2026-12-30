extends SceneTree
## Films staged fights through the game's own renderer (UnitRenderer): one against one, three against one, an axe against a shield, foot against a rider, a giant against three, two giants. The
## blows come at the rhythm measured in battles (note 201), the last one kills. `tools/duel_film.sh` makes the moving picture.
##   xvfb-run -a -s "-screen 0 1280x720x24" godot --path . --resolution 1280x720 -s tools/duel_film.gd -- --out=<folder>

const FPS := 60
const EVERY := 3 # a picture every so many frames: 20 a second
const SECONDS := 6.0
const ACROSS := [-12.0, -8.0, -4.0, 0.0, 5.5, 12.0] # metres
const FIGHTS := [ # [troop, place] of the first side, then of the second; the first side loses its first man
	[[["swordsman", Vector2(0.55, 0)]], [["swarm", Vector2(-0.55, 0)]]],
	[[["swordsman", Vector2(0, 0)]], [["swarm", Vector2(-1.1, 0)], ["swarm", Vector2(0.8, 0.8)], ["swarm", Vector2(0.8, -0.8)]]],
	[[["swordsman", Vector2(0.75, 0)]], [["halberdier", Vector2(-0.75, 0)]]],
	[[["spearman", Vector2(1.2, 0)]], [["rider", Vector2(-1.0, 0)]]],
	[[["swordsman", Vector2(1.6, 0)], ["swordsman", Vector2(1.3, 1.3)], ["swordsman", Vector2(1.3, -1.3)]], [["colossus", Vector2(-1.0, 0)]]],
	[[["bone_giant", Vector2(1.5, 0)]], [["colossus", Vector2(-1.5, 0)]]],
]


func _initialize() -> void:
	_film.call_deferred(OS.get_cmdline_user_args()[0].get_slice("=", 1))


func _film(out: String) -> void:
	var r := UnitRenderer.new()
	root.add_child(r)
	r.setup([Color("#3f6fc4"), Color("#b8442e")] as Array[Color])
	var us: Array[SimUnit] = []
	var foes := { }
	var next := { }
	var doomed: Array[SimUnit] = []
	for f in FIGHTS.size():
		var mid := Vector2(ACROSS[f], 0)
		var sides := [[], []]
		for s in 2:
			for m: Array in FIGHTS[f][s]:
				var u := SimUnit.from_data(m[0], s, mid + m[1], us.size())
				us.append(u)
				sides[s].append(u)
		for s in 2:
			for u: SimUnit in sides[s]:
				foes[u.id] = sides[1 - s]
				next[u.id] = 0.3 + 0.27 * (u.id % 4)
				u.facing = (sides[1 - s][0].pos - u.pos).normalized()
		doomed.append(sides[0][0])
	_light()
	for i in int(SECONDS * FPS):
		var t := i / float(FPS)
		var step := i % 2 == 0
		var events: Array[Dictionary] = []
		if step:
			for u in us:
				if u.dead or t < next[u.id]:
					continue
				next[u.id] = t + 0.8 + 0.07 * (u.id % 3)
				for foe: SimUnit in foes[u.id]:
					if foe.dead:
						continue
					events.append({ kind = "hit", attacker = u.id, target = foe.id, ranged = false, charged = false })
					if t > SECONDS - 2.0 and foe in doomed:
						foe.dead = true
						events.append({ kind = "death", id = foe.id })
					if u.key != "colossus":
						break
		r.sync(us, 0.5 if step else 1.0, 1.0 / FPS, floori(i / 2.0) * 2.0 / FPS)
		for e in events:
			r.play(e)
		await process_frame
		if i % EVERY == 0:
			root.get_texture().get_image().save_png("%s/f_%03d.png" % [out, i / EVERY])
	quit()


func _light() -> void:
	var cam := Camera3D.new()
	cam.fov = 30.0
	root.add_child(cam)
	cam.look_at_from_position(Vector3(0.6, 14, 29), Vector3(0.6, 1.6, 0))
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.7, 0)
	root.add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("#8d9182")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color.WHITE
	env.environment.ambient_light_energy = 0.6
	root.add_child(env)
