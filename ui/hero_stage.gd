class_name HeroStage
extends TextureRect
## The hero in 3D on a stone, before his faction's street (owner note 175): `show_hero(rec, colour)` puts up what HeroLook makes of his record.
## A drag turns him, a click plays his blow. Drawn in the pixels of the window, not of the interface scale.

const TURN := 0.012 # rad for a pixel of dragging
const CLICK := 4.0 # px the mouse may move and it still is a click
const FACING := -0.35 # he stands turned a little, the weapon arm to the front
const TALL := 3.5 # metres the picture shows at least: a man, his plume and half his banner
const STONE := Color("#37352f")

var yaw := FACING
var rec := { } # whom he shows

var _figure: MultiMeshInstance3D
var _vp: SubViewport
var _camera: Camera3D
var _stone: MeshInstance3D
var _back: TextureRect
var _clip := "idle"
var _time := 0.0
var _press := Vector2.INF # where the left button went down
var _dragged := 0.0


func _init() -> void:
	expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	mouse_filter = Control.MOUSE_FILTER_STOP
	_back = TextureRect.new()
	_back.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_back.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_back.set_anchors_preset(Control.PRESET_FULL_RECT)
	_back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_back.show_behind_parent = true
	_back.modulate = Color(0.5, 0.5, 0.55)
	add_child(_back)
	_vp = SubViewport.new()
	_vp.own_world_3d = true
	_vp.transparent_bg = true
	_vp.msaa_3d = Viewport.MSAA_4X
	add_child(_vp)
	texture = _vp.get_texture()
	_camera = Camera3D.new()
	_camera.fov = 26.0
	_vp.add_child(_camera)
	var env := Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.6, 0.78)
	env.ambient_light_energy = 0.75
	var sky := WorldEnvironment.new()
	sky.environment = env
	_vp.add_child(sky)
	for l: Array in [[Vector3(-32, -38, 0), Color("#ffd9a0"), 1.9], [Vector3(-18, 150, 0), Color("#9db4e8"), 1.3]]: # the street's lamp, and the evening behind him
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = l[0]
		sun.light_color = l[1]
		sun.light_energy = l[2]
		sun.shadow_enabled = l[0].y < 0.0
		_vp.add_child(sun)
	_stone = MeshInstance3D.new()
	var block := CylinderMesh.new()
	block.top_radius = 0.85
	block.bottom_radius = 0.98
	block.height = 0.3
	block.radial_segments = 9
	block.rings = 1
	_stone.mesh = block
	var m := StandardMaterial3D.new()
	m.albedo_color = STONE
	m.roughness = 1.0
	_stone.material_override = m
	_vp.add_child(_stone)
	resized.connect(_fit)


func show_hero(r: Dictionary, colour: Color) -> void:
	if _figure != null and hash([r, colour]) == hash([rec, _figure.get_meta("colour")]):
		return
	if r.get("type", "") != rec.get("type", ""):
		yaw = FACING
	if HeroLook.clip(r) != HeroLook.clip(rec) if not rec.is_empty() else true:
		_clip = "idle"
		_time = 0.0
	rec = r.duplicate(true)
	if _figure != null:
		_figure.free()
	_figure = HeroLook.figure(rec, colour)
	_figure.set_meta("colour", colour)
	_vp.add_child(_figure)
	_back.texture = load(UiTheme.MENU_PICTURES + String(GameData.UNITS[rec.type].faction) + "/street.webp")
	var box := _figure.multimesh.mesh.get_aabb()
	var rides := GameData.rig_of(rec.type) == "rider"
	var wide := (1.45 if rides else 1.0) if HeroLook.has(rec.type) else maxf(1.0, maxf(box.size.x, box.size.z) * 0.42) # a spider needs a bigger stone
	_stone.scale = Vector3(wide, 1.0, wide)
	_stone.position.y = -0.15
	var tall := (TALL * 1.2 if rides else TALL) if HeroLook.has(rec.type) else maxf(TALL, maxf(box.size.y * 1.15, wide * 2.4)) # his items do not move the camera
	var away := tall * 0.5 / tan(deg_to_rad(_camera.fov * 0.5))
	_camera.look_at_from_position(Vector3(0, tall * 0.5 + 0.3, away + wide), Vector3(0, tall * 0.5 - 0.25, 0))
	_turn()


## Plays his blow once.
func strike() -> void:
	_clip = "blow"
	_time = 0.0


func striking() -> bool:
	return _clip == "blow"


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			_press = e.position
			_dragged = 0.0
		elif _press != Vector2.INF:
			_press = Vector2.INF
			if _dragged <= CLICK:
				strike()
		accept_event()
	elif e is InputEventMouseMotion and _press != Vector2.INF:
		_dragged += absf(e.relative.x)
		if _dragged > CLICK:
			yaw += e.relative.x * TURN
			_turn()


func _turn() -> void:
	_figure.rotation.y = yaw
	_stone.rotation.y = yaw


func _fit() -> void:
	var px := size * get_viewport_transform().get_scale() if is_inside_tree() else size
	_vp.size = Vector2i(px.round()).max(Vector2i(8, 8))


func _process(dt: float) -> void:
	if _figure == null or not is_visible_in_tree():
		return
	_time += dt
	if _clip == "blow" and _time >= HeroLook.seconds(rec, "blow"):
		_clip = "idle"
		_time = 0.0
	HeroLook.pose(_figure, rec, _clip, _time)


func _notification(what: int) -> void:
	if what == NOTIFICATION_VISIBILITY_CHANGED or what == NOTIFICATION_ENTER_TREE:
		_fit()
