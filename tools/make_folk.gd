extends SceneTree
## The troops as people of a town (owner note 179): each one's own model in its own walk, drawn by the game's shader as a strip of
## moments side by side, looking right, seen from as high as the towns are painted.
##   xvfb-run -a -s "-screen 0 1280x800x24" godot --path . -s tools/make_folk.gd [-- --only=a,b]     (then --import)
##     assets/ui/town/folk/<key>.webp       its walk, WALK moments
##     assets/ui/town/folk/<key>_post.webp  standing at its post, POST moments
##     assets/ui/town/folk/<key>_rise.webp  out of its grave (the battle's clip `rise`), RISE moments: only the troop a faction raises
## A moment is a square cell of CELLS metres, TownPicture.CELL px for 2.4 m, the feet at 94 % of it; the smallest cell that holds the troop.

## The civilians of tools/blender/townsfolk.py, each with the troop whose body it shares.
const CIVIL := {
	townsman = "recruit", townswoman = "recruit", shroud = "recruit", penitent = "recruit", pilgrim = "recruit", goatling = "recruit",
	scaled = "fangling", scaled_jar = "fangling",
}
const OUT := "res://assets/ui/town/folk/"
const WALK := 16
const POST := 8
const RISE := 32 # more would be too wide for one picture (16384 px)
const CELLS := [2.4, 3.0, 3.6, 4.5, 6.0]
const PITCH := 20.0 # degrees the towns are looked down upon
const GROUND := Color(1, 0, 1)
const FINE := 3 # drawn so many times larger, then shrunk

var _vp := SubViewport.new()
var _cam := Camera3D.new()


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var only := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.substr(7).split(",")
	_vp.transparent_bg = true
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_vp)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, -32, 0) # from the left behind the viewer, as in tools/blender/folk.py
	sun.light_color = Color(1, 0.93, 0.82)
	sun.light_energy = 2.7
	_vp.add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.72, 0.76, 0.82)
	env.environment.ambient_light_energy = 2.1
	_vp.add_child(env)
	_cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	_cam.rotation_degrees.x = -PITCH
	_cam.far = 100.0
	_vp.add_child(_cam)
	for key: String in GameData.UNITS:
		if TownPicture.walks(key) and (only.is_empty() or only.has(key)):
			var model := GameData.model_path(GameData.model_of(key) + "_ss")
			await _strip(key, key, model, "")
			await _strip(key, key, model, "_post")
			if GameData.FACTIONS[GameData.UNITS[key].faction].get("raise_key", "") == key:
				await _strip(key, key, model, "_rise")
			print("FOLK ", key)
	for key: String in CIVIL:
		if only.is_empty() or only.has(key):
			await _strip(key, CIVIL[key], "res://assets/models/folk/%s_ss.glb" % key, "")
			print("FOLK ", key)
	quit()


## `body`: the troop whose rig and skeleton move the model; `what`: "" its walk, or "_post", "_rise".
func _strip(key: String, body: String, model: String, what: String) -> void:
	var post := what == "_post"
	var rise := what == "_rise"
	var gaits: Array = GameData.GAITS[GameData.rig_of(body)]
	var clip: Dictionary = GameData.ANIM["rise" if rise else gaits[0 if post else 1][1]]
	var n := POST if post else RISE if rise else WALK
	var mesh: Mesh = load(model).instantiate().find_children("*", "MeshInstance3D", true, false)[0].mesh
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = n
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	var mat := ShaderMaterial.new()
	mat.shader = load("res://view/team_colour_mm.gdshader")
	mat.set_shader_parameter("clip_tex", UnitRenderer._pack(_town_gaits(body, TownPicture.GOWNED.has(key))).texture)
	mat.set_shader_parameter("side_color", GameData.FACTIONS[GameData.UNITS[body].faction].colour)
	node.material_override = mat
	UnitRenderer.dress_bones(mat, body)
	node.custom_aabb = AABB(Vector3.ONE * -500, Vector3.ONE * 1000)
	_vp.add_child(node)
	var ground := MeshInstance3D.new() # hides what is still in the earth, and is cut out of the picture afterwards
	if rise:
		ground.mesh = PlaneMesh.new()
		ground.mesh.size = Vector2.ONE * 900.0
		var plain := StandardMaterial3D.new()
		plain.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		plain.albedo_color = GROUND
		ground.material_override = plain
		ground.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_vp.add_child(ground)
	var facing := Basis(Vector3.UP, deg_to_rad(35.0 if post else 72.0)) # a walker shows a little of his face, a guard looks out at us
	for cell: float in CELLS:
		for i in n:
			mm.set_instance_transform(i, Transform3D(facing, Vector3((i + 0.5 - n / 2.0) * cell, 0, 0)))
			mm.set_instance_color(i, Color.WHITE)
			var roll := 16 * (i * UnitRenderer.ROLL_STEPS / n) if not post and GameData.CREEP.has(GameData.bones_of(body)) else 0
			mm.set_instance_custom_data(i, Color(0, 2 + roll, clip.id, clip.length * i / (n - 1 if rise else n)))
		var px := roundi(TownPicture.CELL * cell / 2.4)
		_vp.size = Vector2i(px * n, px) * FINE
		_cam.size = cell
		_cam.position = Vector3(0, 0, 0) + _cam.basis.y * cell * 0.44 + _cam.basis.z * 40.0
		for k in 3:
			await process_frame
		await RenderingServer.frame_post_draw
		var img := _vp.get_texture().get_image()
		img.convert(Image.FORMAT_RGBA8)
		if rise:
			_dig_out(img)
		if cell != CELLS[-1] and _cut(img, n, not rise):
			continue
		img.resize(px * n, px, Image.INTERPOLATE_LANCZOS)
		img.adjust_bcs(1.3, 0.78, 0.9) # as pale as the painted towns
		img.save_webp(OUT + key + what + ".webp", true, 0.8)
		break
	node.free()
	ground.free()


## The colour of the ground becomes clear.
func _dig_out(img: Image) -> void:
	for y in img.get_height():
		for x in img.get_width():
			var p := img.get_pixel(x, y)
			if p.r > 0.95 and p.g < 0.05 and p.b > 0.95:
				img.set_pixel(x, y, Color(0, 0, 0, 0))


## The gaits of peace in place of the battle's: a man strolls, in a gown with short steps, and carries a spear, a pole or a lance upright.
static func _town_gaits(key: String, gowned: bool) -> Dictionary:
	var swing := 11.0 if gowned else 24.0
	var knee := 12.0 if gowned else 38.0
	var out := {
		idle = GameData.ANIM.idle.duplicate(true), rise = GameData.ANIM.rise, mount_idle = GameData.ANIM.mount_idle.duplicate(true), mount_walk = GameData.ANIM.mount_walk.duplicate(true),
		walk = {
			id = GameData.ANIM.walk.id, rig = "man", length = 1.0, loop = true, lean = 1.0, bob = [0.02, 2.0, 0.25],
			swings = { leg_l = [swing, 0.0], leg_r = [swing, 0.5], arm_l = [14.0, 0.5], arm_r = [10.0, 0.0] },
			keys = {
				leg_l = [[0.0, -8], [0.6, -8, 0, 0, 4], [0.88, -8, 0, 0, knee], [1.0, -8]],
				leg_r = [[0.0, 8], [0.1, 8, 0, 0, 4], [0.38, 8, 0, 0, knee], [0.55, 8], [1.0, 8]],
				load = [[0.0, 0, 0, 0, 1], [1.0, 0, 0, 0, 1]],
			},
		},
	}
	var blow := GameData.clip_for(GameData.rig_of(key), GameData.attack_clip_of(key))
	var arm: String = GameData.ANIM[blow].get("arm", "") if blow != "" else ""
	if arm in ["spear", "pole"]:
		var shaft: Vector2 = GameData.ARMS[arm].shaft
		var up := [84.0 - shaft.x, -shaft.y]
		for name: String in out:
			out[name].arm = arm
			out[name].keys.pole = [[0.0, up[0], up[1]], [1.0, up[0], up[1]]]
			out[name].keys.hand_r = [[0.0, 0.08, -0.04, 0.16], [1.0, 0.08, -0.04, 0.16]]
	return out


## Does a moment touch the edge of its cell? (`below`: the lower one too; who is still in the earth may.)
func _cut(img: Image, n: int, below: bool) -> bool:
	var px := img.get_height()
	for i in n:
		for k in range(0, px, 2):
			for p: Vector2i in [Vector2i(i * px, k), Vector2i((i + 1) * px - 1, k), Vector2i(i * px + k, 0), Vector2i(i * px + k, px - 1)]:
				if img.get_pixelv(p).a > 0.05 and (below or p.y < px - 8):
					return true
	return false
