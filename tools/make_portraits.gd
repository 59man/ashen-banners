extends SceneTree
## Unit pictures for the cards (phase 9 Task 5): one 256x256 transparent PNG per GameData.UNITS key that is not a structure,
## from the model of GameData.model_of(key): head and chest of an upright figure, the whole body of a low or wide one
## (a hound, a ram, a catapult). Writes res://assets/ui/portraits/<key>.png; then `godot --headless --path . --import`.
## xvfb-run -a -s "-screen 0 1280x800x24" godot --path . -s tools/make_portraits.gd [-- --only=a,b]

const OUT := "res://assets/ui/portraits"
const PX := 256
const UPPER := 0.55 # the top share of an upright figure's height that the crop frames
const TOP := 0.88 # the quantile of height taken as the head top (a banner or spear tip is above it)
const HEAD_R := 0.16 # m: how far from the middle of a man's feet his head is looked for ...
const COLUMN := 0.55 # ... and a giant's, x its radius
## Where the search fails, by hand: [the top of the head in m, the share of that height shown]. A staff or banner close to a robe, and the stooped.
const BY_HAND := {
	"ash_prophet": [1.95, 0.55], "corpse_candle": [2.05, 0.55], "dream_speaker": [2.1, 0.55], "first_priestess": [2.15, 0.55], "fiend_caller": [2.2, 0.55],
	"lamp_bearer": [2.15, 0.55], "lamp_sister": [1.9, 0.55], "powder_master": [2.0, 0.55], "pyre_priest": [1.95, 0.55], "shooter": [1.9, 0.55],
	"pale_herald": [2.3, 0.55], "hero": [3.05, 0.45], "sky_reader": [2.5, 0.6], "stampede_lord": [3.1, 0.5], "swarm": [1.25, 1.0], "colossus": [4.6, 0.75],
}
const MOUNT_L := 1.3 # m: feet farther apart than this from front to back are a mount's: the rider does not sit over their middle
const LONG := 1.6 # a low model wider than this many times its height in the picture is shown by its front end
const UPRIGHT := 0.9 # height over the larger footprint side from which a model counts as upright

var _only := PackedStringArray()


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			_only = a.substr(7).split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	_run.call_deferred()


func _run() -> void:
	var vp := SubViewport.new()
	vp.size = Vector2i(PX, PX)
	vp.transparent_bg = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, 35, 0)
	sun.light_energy = 1.3
	vp.add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.75, 0.72, 0.68)
	env.environment.ambient_light_energy = 0.6
	vp.add_child(env)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	vp.add_child(cam)
	var dir := Vector3(0.5, 0.3, 0.8).normalized() # three quarters from the front, a little above
	var done := 0
	for key: String in GameData.UNITS:
		if GameData.UNITS[key].cls == "structure" or (not _only.is_empty() and not _only.has(key)):
			continue
		var path := GameData.model_path(GameData.model_of(key))
		var scene := load(path) as PackedScene
		if scene == null:
			push_error("no model " + path)
			continue
		var m := scene.instantiate() as Node3D
		vp.add_child(m)
		var v := _verts(m, false)
		var body := _verts(m, true) # what the arms hold (spear, staff, club) does not count for the frame
		var lo := Vector3(_pct(v, 0, 0.08), _pct(v, 1, 0.0), _pct(v, 2, 0.08))
		var hi := Vector3(_pct(v, 0, 0.92), _pct(v, 1, TOP), _pct(v, 2, 0.92))
		var size3 := hi - lo
		var upright := size3.y >= UPRIGHT * maxf(size3.x, size3.z)
		var centre: Vector3
		if upright: # the middle of the body's upper part, not the staff to one side
			var foot := PackedVector3Array()
			for p in body:
				if p.y < lo.y + size3.y * 0.2:
					foot.append(p)
			var at := Vector2(_pct(foot, 0, 0.5), _pct(foot, 2, 0.5))
			var r: float = GameData.UNITS[key].radius * COLUMN if GameData.UNITS[key].radius > 1.0 else HEAD_R
			var mounted := _pct(foot, 2, 1.0) - _pct(foot, 2, 0.0) > MOUNT_L and r == HEAD_R
			var head := PackedVector3Array() # the points over its feet: no staff at its side, no banner on its back
			for p in body:
				if mounted or absf(p.x - at.x) < r and p.z > at.y - r and p.z < at.y + 3.0 * r:
					head.append(p)
			var top := _pct(head if not head.is_empty() else body, 1, 1.0)
			top = BY_HAND.get(key, [top])[0]
			var frame_h: float = (top - lo.y) * BY_HAND.get(key, [0.0, UPPER])[1]
			var band := PackedVector3Array()
			for p in (head if not head.is_empty() else body):
				if p.y >= top - frame_h:
					band.append(p)
			centre = Vector3(_pct(band, 0, 0.5), top - frame_h * 0.42, _pct(band, 2, 0.5))
			cam.size = frame_h * 1.2
		else: # what the camera sees of it fills the picture; of a long thin one (a serpent) the front end
			var across := Vector3.UP.cross(dir).normalized()
			var up := dir.cross(across)
			var box := Rect2(v[0].dot(across), v[0].dot(up), 0.0, 0.0)
			for p in v:
				box = box.expand(Vector2(p.dot(across), p.dot(up)))
			if box.size.x > LONG * box.size.y:
				var w := box.size.y * LONG
				box.position.x = _front(v).dot(across) - w * 0.4
				box.size.x = w
			var mid := box.get_center()
			centre = across * mid.x + up * mid.y + dir * dir.dot((lo + hi) * 0.5)
			cam.size = maxf(box.size.x, box.size.y) * 1.06
		cam.look_at_from_position(centre + dir * size3.length() * 3.0, centre)
		cam.near = 0.05
		cam.far = size3.length() * 8.0
		for i in 3:
			await process_frame
		await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png(ProjectSettings.globalize_path("%s/%s.png" % [OUT, key]))
		print("PORTRAIT ", key, " upright=", upright)
		done += 1
		m.queue_free()
		await process_frame
	print("PORTRAITS written=", done)
	quit()


## Every vertex of the model's meshes in world space; with `body` only those of the body and head (part 0 in UV0.x, tools/blender/units.py),
## or all when the model has none.
func _verts(n: Node, body: bool) -> PackedVector3Array:
	var out := PackedVector3Array()
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			var arrays := mi.mesh.surface_get_arrays(i)
			var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			for k in at.size():
				if not body or (arrays[Mesh.ARRAY_TEX_UV] != null and roundi(arrays[Mesh.ARRAY_TEX_UV][k].x) == 0):
					out.append(mi.global_transform * at[k])
	return out if not out.is_empty() or not body else _verts(n, false)


## The foremost point: models look along +Z.
func _front(v: PackedVector3Array) -> Vector3:
	var out := v[0]
	for p in v:
		if p.z > out.z:
			out = p
	return out


## The `q` quantile (0..1) of axis `axis` over `v`.
func _pct(v: PackedVector3Array, axis: int, q: float) -> float:
	var a := PackedFloat32Array()
	for p in v:
		a.append(p[axis])
	a.sort()
	return a[int(q * (a.size() - 1))]
