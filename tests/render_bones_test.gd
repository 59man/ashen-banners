extends SceneTree
## The test of owner note 75: a knight's horse and the Great Serpent, moved as the game does it (left) and by baked bones (right).
##   xvfb-run -a -s "-screen 0 1280x720x24" godot --path . --resolution 1280x720 -s tests/render_bones_test.gd -- --out=build/bones --of=horse|snake
## writes 24 frames of one turn of the gait. With --speed=300: that many of each kind at once, frame time printed as `BONES ..`.

const FRAMES := 32
const TURN := 24

var names: Array[String] = []
var parent: Array[int] = []
var pivot: Array[Vector3] = []


func _bone(bone: String, up: String, at: Vector3) -> void:
	parent.append(names.find(up))
	names.append(bone)
	pivot.append(at)


func _skeleton(snake: bool) -> void:
	names.clear()
	parent.clear()
	pivot.clear()
	if snake:
		_bone("root", "", Vector3.ZERO)
		for i in 14:
			_bone("s%d" % i, "root", Vector3(0, 0.2, 0.6 - i * 0.4))
		for i in 4:
			_bone("n%d" % i, "root" if i == 0 else "n%d" % (i - 1), Vector3(0, 0.45 + i * 0.4, 0.3 + i * 0.12))
		return
	_bone("back", "", Vector3(0, 1.3, -0.1))
	_bone("pelvis", "back", Vector3(0, 1.3, -0.4))
	_bone("chest", "back", Vector3(0, 1.3, 0.2))
	_bone("neck", "chest", Vector3(0, 1.42, 0.6))
	_bone("crest", "neck", Vector3(0, 1.8, 0.95))
	_bone("head", "crest", Vector3(0, 2.15, 1.15))
	_bone("tail", "pelvis", Vector3(0, 1.4, -0.95))
	_bone("tail2", "tail", Vector3(0, 1.05, -1.05))
	_bone("seat", "back", Vector3(0, 1.45, 0))
	for x: int in [1, -1]:
		var n := "l" if x > 0 else "r"
		_bone("f_a" + n, "chest", Vector3(0.2 * x, 1.06, 0.47))
		_bone("f_b" + n, "f_a" + n, Vector3(0.2 * x, 0.56, 0.5))
		_bone("f_c" + n, "f_b" + n, Vector3(0.2 * x, 0.2, 0.5))
		_bone("h_a" + n, "pelvis", Vector3(0.2 * x, 1.14, -0.75))
		_bone("h_b" + n, "h_a" + n, Vector3(0.2 * x, 0.82, -0.75))
		_bone("h_c" + n, "h_b" + n, Vector3(0.2 * x, 0.5, -0.85))
		_bone("h_d" + n, "h_c" + n, Vector3(0.2 * x, 0.18, -0.82))


## The turn of every bone about its joint at `u` of the gait; + turns the top forward.
func _pose(u: float) -> Array[Transform3D]:
	var turn := { }
	var lift := 0.0
	if names[0] == "root":
		return _snake_pose(u)
	var w := TAU * u
	lift = 0.07 * sin(w + 0.6)
	turn.back = 0.06 * sin(w - 0.4)
	turn.pelvis = -0.2 * cos(w - 0.3) # the hind legs reach forward under a rounded back
	turn.chest = 0.12 * cos(w - 0.3)
	turn.neck = -0.14 * cos(w - 0.9)
	turn.crest = -0.08 * cos(w - 1.3)
	turn.head = 0.14 * cos(w - 1.2)
	turn.tail = 0.55 + 0.15 * cos(w - 1.2)
	turn.tail2 = 0.25 + 0.3 * cos(w - 2.2)
	turn.seat = -turn.back * 0.7 + 0.12 + 0.05 * cos(w - 0.9) # the rider sits into the leap
	var at := { h_l = 0.0, h_r = 0.09, f_l = 0.42, f_r = 0.55 }
	for leg: String in at:
		var p: float = TAU * (u - at[leg])
		var fold := pow(maxf(0.0, -sin(p)), 1.3) # the leg comes forward bent and goes back straight
		var n := leg.right(1)
		if leg.begins_with("f"):
			turn["f_a" + n] = -0.72 * cos(p) - 0.2 * fold
			turn["f_b" + n] = 1.5 * fold
			turn["f_c" + n] = 0.7 * fold + 0.35 * maxf(0.0, -cos(p))
		else:
			turn["h_a" + n] = -0.6 * cos(p) - 0.45 * fold + 0.1
			turn["h_b" + n] = 1.15 * fold
			turn["h_c" + n] = -1.05 * fold + 0.2 * maxf(0.0, -cos(p))
			turn["h_d" + n] = 0.9 * fold + 0.3 * maxf(0.0, -cos(p))
	var out: Array[Transform3D] = []
	for i in names.size():
		var t := Transform3D(Basis(Vector3.RIGHT, turn.get(names[i], 0.0)), Vector3.ZERO)
		t.origin = pivot[i] - t.basis * pivot[i] + (Vector3(0, lift, 0) if i == 0 else Vector3.ZERO)
		out.append(t if parent[i] < 0 else out[parent[i]] * t)
	return out


## The body runs along one winding track, every bone where the one before it was and turned along it; the neck counters, so the head stays level.
func _snake_pose(u: float) -> Array[Transform3D]:
	var out: Array[Transform3D] = [Transform3D()]
	for i in range(1, names.size()):
		var at := pivot[i]
		if names[i].begins_with("s"):
			var back := 0.6 - at.z # metres behind the neck
			var swing := 0.1 + 0.42 * smoothstep(0.0, 1.6, back) * (1.0 - 0.25 * smoothstep(3.5, 5.3, back))
			var wave := TAU * (back / 3.0 - u)
			var x := swing * sin(wave)
			var slope := swing * TAU / 3.0 * cos(wave) # sideways a metre backwards
			var yaw := -atan(slope)
			var b := Basis(Vector3.UP, yaw)
			out.append(Transform3D(b, Vector3(x, at.y, at.z * 0.94) - b * at))
		else:
			var k := int(names[i].substr(1))
			var b := Basis(Vector3.UP, 0.13 * sin(-TAU * u - k * 0.7)) * Basis(Vector3.BACK, 0.07 * sin(-TAU * u - k * 0.8)) * Basis(Vector3.RIGHT, 0.05 * sin(TAU * u * 2.0 + k))
			var t := Transform3D(b, at - b * at)
			out.append((Transform3D(Basis(), Vector3(0.1 * sin(-TAU * u), 0, 0)) if k == 0 else out[i - 1]) * t)
	return out


func _texture() -> ImageTexture:
	var img := Image.create(names.size() * 3, FRAMES, false, Image.FORMAT_RGBAF)
	for f in FRAMES:
		var pose := _pose(f / float(FRAMES))
		for i in pose.size():
			var b := pose[i].basis
			var o := pose[i].origin
			for r in 3:
				img.set_pixel(i * 3 + r, f, Color(b.x[r], b.y[r], b.z[r], o[r]))
	return ImageTexture.create_from_image(img)


## The two bones that move a point and the share of the second: `chain` from the first to the last, `along` how far the point is down it.
func _between(chain: Array, joints: Array, along: float, soft: float) -> Color:
	for i in range(chain.size() - 1, 0, -1):
		if along > joints[i] - soft:
			return Color(names.find(chain[i - 1]), names.find(chain[i]), smoothstep(joints[i] - soft, joints[i] + soft, along), 0)
	return Color(names.find(chain[0]), names.find(chain[0]), 0, 0)


func _weights(v: Vector3, part: int, kind: int, cloth := false) -> Color:
	if names[0] == "root":
		if part == 12:
			var f := clampf((0.6 - v.z) / 0.4, 0.0, 12.999)
			return Color(1 + int(f), 2 + int(f), fmod(f, 1.0), 0)
		return _between(["s1", "n0", "n1", "n2", "n3"], [0.0, 0.5, 0.85, 1.25, 1.65], v.y, 0.2)
	var n := "l" if v.x > 0 else "r"
	match part:
		5, 6:
			return _between(["f_a" + n, "f_b" + n, "f_c" + n], [0, -0.56, -0.2], -v.y, 0.06)
		7, 8:
			return _between(["h_a" + n, "h_b" + n, "h_c" + n, "h_d" + n], [0, -0.82, -0.5, -0.18], -v.y, 0.06)
		9:
			return _between(["neck", "crest", "head"], [0, 1.85, 2.15], v.y, 0.15)
		0:
			if kind == 0 and not cloth and v.z < -0.9 and absf(v.x) < 0.13:
				return _between(["pelvis", "tail", "tail2"], [0.0, -1.38, -1.0], -v.y, 0.12)
			if kind == 0 and v.y < 1.62:
				return _between(["pelvis", "back", "chest"], [-9.0, -0.4, 0.2], v.z, 0.25)
	var seat := names.find("seat")
	return Color(seat, seat, 0, 0)


func _bones_of(v: Array) -> Color:
	return _weights(v[0], v[3] & 15, v[3] >> 4, v[2].a > 0.5)


## The game's own model with more points where it bends, and the bones of each point.
func _skinned(mesh: ArrayMesh) -> ArrayMesh:
	var a := mesh.surface_get_arrays(0)
	var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var stack := []
	for i in range(0, idx.size(), 3):
		var tri := []
		for j in 3:
			var k := idx[i + j]
			tri.append([a[Mesh.ARRAY_VERTEX][k], a[Mesh.ARRAY_NORMAL][k], a[Mesh.ARRAY_COLOR][k], roundi(a[Mesh.ARRAY_TEX_UV][k].x)])
			var flag: float = a[Mesh.ARRAY_TEX_UV][k].y
			if flag > 0.32 and flag < 0.5:
				tri.clear() # the other weapon
				break
		if tri.size() == 3:
			stack.append(tri)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_custom_format(1, SurfaceTool.CUSTOM_RGBA_FLOAT)
	while not stack.is_empty():
		var t: Array = stack.pop_back()
		var part: int = t[0][3] & 15
		var far := -1 # the longest edge over 16 cm: judged by the edge alone, so both its triangles are cut at the same point
		var most := 0.16
		for j in 3:
			var ends: Array = [t[j], t[(j + 1) % 3]]
			var length: float = ends[0][0].distance_to(ends[1][0])
			if (part >= 5 or part == 0) and length > most:
				far = j
				most = length
		if far >= 0:
			var p: Array = t[far]
			var q: Array = t[(far + 1) % 3]
			var m := [(p[0] + q[0]) / 2.0, (p[1] + q[1]).normalized(), p[2].lerp(q[2], 0.5), p[3]]
			stack.append([p, m, t[(far + 2) % 3]])
			stack.append([m, q, t[(far + 2) % 3]])
			continue
		for v: Array in t:
			st.set_normal(v[1])
			st.set_color(v[2])
			st.set_custom(1, _bones_of(v))
			st.add_vertex(v[0])
	st.index()
	return st.commit()


func _initialize() -> void:
	var args := { out = "build/bones", of = "horse", speed = "0", only = "" }
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1]
	var snake: bool = args.of == "snake"
	var many := int(args.speed)
	var key := "great_serpent" if snake else "knight"
	var mesh: ArrayMesh = load(GameData.model_path(GameData.model_of(key) + "_ss")).instantiate().find_children("*", "MeshInstance3D", true, false)[0].mesh
	_skeleton(snake)
	var skinned := _skinned(mesh)
	var world := Node3D.new()
	root.add_child(world)
	var renderer := UnitRenderer.new()
	world.add_child(renderer)
	var stiff := ShaderMaterial.new()
	stiff.shader = load("res://view/team_colour_mm.gdshader")
	stiff.set_shader_parameter("clip_tex", renderer.anim_tables().texture)
	var bones := ShaderMaterial.new()
	bones.shader = load("res://view/unit_bones.gdshader")
	bones.set_shader_parameter("bone_tex", _texture())
	var nodes: Array[MultiMeshInstance3D] = []
	for way in 2:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.use_colors = true
		mm.mesh = mesh if way == 0 else skinned
		mm.instance_count = maxi(many, 1)
		for i in mm.instance_count:
			var at := Vector3(0, 0, (0.5 - way) * (5.6 if not snake else 0.0))
			if snake:
				at = Vector3((0.5 - way) * 2.6, 0, 1.6)
			if many > 0:
				at = Vector3((i % 25 - 12) * 2.0, 0, -(i / 25) * 5.0)
			mm.set_instance_transform(i, Transform3D(Basis(), at))
			mm.set_instance_color(i, Color.WHITE)
		var node := MultiMeshInstance3D.new()
		node.multimesh = mm
		node.material_override = stiff if way == 0 else bones
		node.material_override.set_shader_parameter("side_color", Color("#2f8f6b") if snake else Color("#3f6fc4"))
		node.custom_aabb = AABB(Vector3.ONE * -500, Vector3.ONE * 1000)
		world.add_child(node)
		nodes.append(node)
	var floor_mesh := MeshInstance3D.new()
	floor_mesh.mesh = PlaneMesh.new()
	floor_mesh.mesh.size = Vector2(200, 200)
	floor_mesh.material_override = StandardMaterial3D.new()
	floor_mesh.material_override.albedo_color = Color("#4a5138")
	world.add_child(floor_mesh)
	var cam := Camera3D.new()
	world.add_child(cam)
	cam.fov = 34
	if many > 0:
		cam.look_at_from_position(Vector3(0, 30, 45), Vector3(0, 0, -25))
	elif snake:
		cam.look_at_from_position(Vector3(5.0, 8.5, 7.5), Vector3(0, 0.2, -0.3))
		cam.fov = 26
	else:
		cam.look_at_from_position(Vector3(15.0, 4.0, 0.6), Vector3(0, 1.25, 0.6))
		cam.fov = 25
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.9, 0)
	sun.shadow_enabled = true
	world.add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("#8d9182")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color.WHITE
	env.environment.ambient_light_energy = 0.6
	world.add_child(env)
	var clip: Dictionary = GameData.ANIM["idle" if snake else "gallop"]
	if many > 0:
		RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
		for way in 2:
			nodes[way].visible = true
			nodes[1 - way].visible = false
			var gpu := 0.0
			for f in 150:
				_turn(nodes, f / 24.0, clip, snake)
				await process_frame
				gpu += RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()) if f >= 50 else 0.0
			print("BONES of=%s way=%s n=%d triangles=%d gpu_ms=%.2f card=%s" % [
				args.of, ["stiff", "bones"][way], many, nodes[way].multimesh.mesh.surface_get_array_index_len(0) / 3, gpu / 100.0, RenderingServer.get_video_adapter_name(),
			])
		quit()
		return
	DirAccess.make_dir_recursive_absolute(args.out)
	for f in TURN:
		_turn(nodes, f / float(TURN), clip, snake)
		for k in 3:
			await process_frame
		root.get_texture().get_image().save_png("%s/%s_%02d.png" % [args.out, args.of, f])
	print("BONES frames in ", args.out)
	quit()


func _turn(nodes: Array[MultiMeshInstance3D], u: float, clip: Dictionary, snake: bool) -> void:
	for way in 2:
		var mm := nodes[way].multimesh
		for i in mm.instance_count:
			var at := fposmod(u + i * 0.37, 1.0)
			if way == 1:
				mm.set_instance_custom_data(i, Color(at, 0, 0, 0))
			else:
				mm.set_instance_custom_data(i, Color(0, 2 + (16 * int(at * UnitRenderer.ROLL_STEPS) if snake else 0), clip.id, at * clip.length))
