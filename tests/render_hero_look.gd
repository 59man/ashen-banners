extends SceneTree
## Dev pictures of the heroes in pieces (view/hero_look.gd), not a test:
## xvfb-run -a -s "-screen 0 1280x800x24" godot --path . -s tests/render_hero_look.gd -- --out=build/shots/look.png [--type=hero] [--show=items|ranks|marks|stances|blows] [--clip=guard|blow] [--at=0.3] [--px=480 (a figure's width)]
## A row for each view (front, side, back), a figure for each record.

var recs: Array[Dictionary] = []


func _initialize() -> void:
	_run.call_deferred()


func _rec(type: String, gear := { }, level := 1, traits: Array = [], wounded := 0) -> void:
	var r := Heroes.new_record(type, "")
	r.gear = gear
	r.level = level
	r.traits = traits
	r.wounded = wounded
	recs.append(r)


func _run() -> void:
	var opt := { out = "build/shots/look.png", type = "hero", show = "items", clip = "idle", at = "0.0", px = "480" }
	for a in OS.get_cmdline_user_args():
		opt[a.get_slice("=", 0).trim_prefix("--")] = a.get_slice("=", 1)
	var sets := []
	for i in 3:
		var g := { }
		for slot in Heroes.SLOTS:
			g[slot] = GameData.ITEMS.keys().filter(func(k: String) -> bool: return GameData.ITEMS[k].slot == slot)[i]
		sets.append(g)
	match opt.show:
		"items":
			_rec(opt.type)
			for g: Dictionary in sets:
				_rec(opt.type, g)
		"ranks":
			for l: int in HeroLook.RANKS:
				_rec(opt.type, { }, l)
		"marks":
			var all := Heroes.EFFECT_KEYS.map(func(k: String) -> Dictionary: return { k: 1.0 })
			_rec(opt.type, { helmet = sets[0].helmet }, 1, all.slice(0, 5))
			_rec(opt.type, { helmet = sets[1].helmet }, 1, all.slice(5, 10))
			_rec(opt.type, { helmet = sets[2].helmet }, 1, all.slice(10), 1)
			_rec(opt.type, sets[2], 10, all, 1)
		"stances":
			for w in ["", "rusted_falchion", "warden_glaive", "oathbreaker_axe"]:
				for t: Array in [[{ hero_dmg = 0.1 }, 0], [{ army_morale = 0.1 }, 0], [{ }, 2]]:
					_rec(opt.type, { weapon = w } if w != "" else { }, 4, [t[0]], t[1])
		"blows":
			for w in ["", "rusted_falchion", "warden_glaive", "oathbreaker_axe"]:
				_rec(opt.type, { weapon = w } if w != "" else { }, 7)
	var vp := SubViewport.new()
	vp.size = Vector2i(int(opt.px) * recs.size(), int(opt.px) * 25 / 8)
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, -30, 0)
	sun.light_energy = 1.6
	vp.add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.42, 0.42, 0.4)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.8, 0.85, 0.95)
	env.environment.ambient_light_energy = 0.7
	vp.add_child(env)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 4.4 * 3
	cam.position = Vector3(0, 0, 40)
	vp.add_child(cam)
	for i in recs.size():
		for k in 3:
			var node := HeroLook.figure(recs[i], GameData.FACTIONS[GameData.UNITS[opt.type].faction].colour)
			HeroLook.pose(node, recs[i], opt.clip, HeroLook.seconds(recs[i], opt.clip) * float(opt.at))
			node.basis = Basis(Vector3.RIGHT, 0.25) * Basis(Vector3.UP, [-0.45, PI * 0.5, PI * 0.88][k]) # seen a little from above
			node.position = Vector3((i - (recs.size() - 1) / 2.0) * 4.22, (1 - k) * 4.4 - 2.0, 0)
			vp.add_child(node)
		print("LOOK ", " ".join(HeroLook.pieces(recs[i])))
	for k in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	print("SHOT ", opt.out, " err=", vp.get_texture().get_image().save_png(opt.out))
	quit()
