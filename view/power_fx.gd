class_name PowerFx
extends Node3D
## What the heroes' skills and spells look like (owner notes 110 and 111): a `power` event (sim/powers.gd) plays the look its ABILITIES
## block names, each with shapes of its own: a ball of fire, bolts, tentacles, briars, ice, falling arrows. A hero casts one in many
## seconds, so each show builds its nodes and frees them at the end. Looks only: the sim never reads this.

const WAVE := """
shader_type spatial;
render_mode cull_disabled;
uniform vec4 colour : source_color;
uniform float phase;
uniform float sway;
void vertex() {
	float h = VERTEX.y * VERTEX.y;
	VERTEX.x += sin(TIME * 2.3 + phase + VERTEX.y * 1.3) * h * sway;
	VERTEX.z += cos(TIME * 1.9 + phase * 1.7 + VERTEX.y * 1.1) * h * sway;
}
void fragment() {
	ALBEDO = colour.rgb * (0.65 + 0.35 * UV.y);
	ROUGHNESS = 0.35;
	SPECULAR = 0.6;
}
"""
const DOME := """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
uniform vec4 colour : source_color;
uniform float strength;
void fragment() {
	float rim = pow(1.0 - abs(dot(NORMAL, VIEW)), 2.5);
	ALBEDO = colour.rgb;
	ALPHA = clamp((0.08 + rim * 0.8) * strength, 0.0, 1.0);
}
"""
const RISE := 0.45 # seconds something needs to come out of the ground

signal burst(at: Vector2, colour: Color, big: bool) ## fire or a bolt struck there: a flash, smoke, a burnt spot (BattleView._burst)

var ground := Callable() ## (Vector2) -> float, the height of the land

var _shows: Array[Show] = []
var _shaders := { }
var _rng := RandomNumberGenerator.new()


class Show extends RefCounted:
	var root: Node3D
	var age := 0.0
	var life := 1.0
	var ticks: Array[Callable] = [] # each called with the age, every frame
	var due: Array = [] # [age, Callable]: called once


## Moves every show on by `dt` seconds.
func step(dt: float) -> void:
	for s: Show in _shows.duplicate():
		s.age += dt
		for t in s.ticks:
			t.call(s.age)
		for d: Array in s.due.duplicate():
			if s.age >= d[0]:
				s.due.erase(d)
				d[1].call()
		if s.age >= s.life:
			_shows.erase(s)
			s.root.queue_free()


func active() -> int:
	return _shows.size()


## Plays power event `e`; the caster stands at `from` (his hands' height above the ground).
func play(e: Dictionary, from: Vector3) -> void:
	var a: Dictionary = GameData.ABILITIES[e.power]
	var look: String = a.get("look", "")
	var colour: Color = a.get("colour", Color.WHITE)
	var at: Vector3 = _on_ground(e.at)
	var s := Show.new()
	s.root = Node3D.new()
	add_child(s.root)
	_shows.append(s)
	if a.get("magic", false): # he gathers it in his hands
		_sparks(s, from, 0.5, colour, { amount = 26, life = 0.6, up = 1.5, size = 0.5, stop = 0.5 })
		_light(s, from, colour, 3.0, 9.0, 0.7)
	match look:
		"fireball", "bomb":
			_ball(s, from, at, colour if look == "fireball" else Color("#2c2a28"), e, look == "fireball")
		"arrows":
			_rain(s, at, e, _arrow_mesh(), Color("#4a3a26"), 34.0, false)
		"embers":
			_rain(s, at, e, _ember_mesh(), colour, 13.0, true)
		"spear":
			_spear(s, from, at)
		"bolt":
			var path: Array[Vector3] = [from]
			for p: Vector2 in e.points:
				path.append(_on_ground(p) + Vector3.UP * 1.2)
			_bolt(s, path, colour, 0.16)
			for p: Vector2 in e.points:
				_sparks(s, _on_ground(p) + Vector3.UP, 0.5, colour, { amount = 8, life = 0.5, up = 2.0, size = 0.45, stop = 0.3 })
			_light(s, at + Vector3.UP * 2.0, colour, 7.0, 16.0, 0.6)
			s.life = 1.3
		"lightning":
			var top := at + Vector3(_rng.randf_range(-6, 6), 46.0, _rng.randf_range(-6, 6))
			_bolt(s, [top, at] as Array[Vector3], colour, 0.26)
			_light(s, at + Vector3.UP * 4.0, colour, 16.0, 40.0, 0.5)
			_ring(s, at, e.radius * 1.8, colour, 0.5)
			burst.emit(e.at, colour, true)
			s.life = 1.3
		"tentacles":
			_grow(s, at, e, 13, func() -> Mesh: return _tube(_curl(_rng.randf_range(3.6, 5.6), 0.9), 0.52, 0.05), colour, 0.018)
			_sparks(s, at, e.radius * 0.8, Color("#3a2c22"), { amount = 40, life = 1.0, up = 3.0, size = 0.9, stop = 0.7, smoke = true })
			_ring(s, at, e.radius, colour, 0.9)
		"thorns":
			_grow(s, at, e, 34, func() -> Mesh: return _briar(), colour, 0.0)
			_sparks(s, at, e.radius * 0.8, Color("#4b4a2a"), { amount = 30, life = 1.0, up = 2.0, size = 0.8, stop = 0.8, smoke = true })
		"web": # nets that settle over the men
			_grow(s, at, { radius = e.radius, time = GameData.EFFECTS[a.effect].time }, 12, func() -> Mesh: return _net(_rng.randf_range(1.8, 2.8)), colour, 0.0)
			_sparks(s, at + Vector3.UP, e.radius * 0.9, colour, { amount = 40, life = 1.2, up = 0.6, size = 0.7, stop = 0.8, smoke = true })
		"venom":
			_sparks(s, at + Vector3.UP * 0.6, e.radius * 1.1, colour, { amount = 110, life = 2.4, up = 0.7, size = 2.6, stop = e.time, smoke = true })
			_sparks(s, at + Vector3.UP * 0.4, e.radius, colour.lightened(0.3), { amount = 40, life = 1.4, up = 1.4, size = 0.3, stop = e.time })
			_ring(s, at, e.radius, colour, 1.0)
		"frost":
			_grow(s, at, { radius = e.radius, time = 3.0 }, 26, func() -> Mesh: return _cone(_rng.randf_range(0.5, 1.3), 0.16), Color("#cfeaff"), 0.0)
			_sparks(s, at + Vector3.UP * 0.6, e.radius, colour, { amount = 60, life = 1.6, up = 0.4, size = 1.0, stop = 1.6, smoke = true })
			_ring(s, at, e.radius, colour, 1.0)
		"flash":
			_light(s, at + Vector3.UP * 3.0, colour, 20.0, e.radius * 3.0, 0.9)
			_dome(s, at, e.radius, colour, 0.8, true)
			_sparks(s, at + Vector3.UP, e.radius * 0.7, colour, { amount = 50, life = 0.9, up = 3.0, size = 0.7, stop = 0.4 })
			s.life = 1.8
		"dome":
			_dome(s, at, e.radius, colour, 3.0, false)
			_ring(s, at, e.radius, colour, 1.0)
			_sparks(s, at, e.radius, colour, { amount = 40, life = 1.4, up = 1.5, size = 0.45, stop = 1.6 })
		"heal":
			_light(s, at + Vector3.UP * 3.0, colour, 6.0, e.radius * 2.5, 1.6)
			_ring(s, at, e.radius, colour, 1.0)
			_sparks(s, at, e.radius * 0.9, colour, { amount = 80, life = 1.5, up = 3.2, size = 0.4, stop = 1.4 })
			s.life = 3.1
		"grave":
			_ring(s, at, e.radius, colour, 1.2)
			_sparks(s, at, e.radius * 0.9, colour, { amount = 60, life = 1.6, up = 1.6, size = 0.5, stop = 2.2 })
			_sparks(s, at, e.radius * 0.9, Color("#3d4a38"), { amount = 40, life = 2.0, up = 0.5, size = 1.4, stop = 2.0, smoke = true })
			_light(s, at + Vector3.UP * 1.5, colour, 5.0, e.radius * 2.0, 2.4)
			s.life = 4.2
		"wind":
			_wind(s, from, e)
		"whirl":
			_slash(s, _on_ground(e.from) + Vector3.UP * 1.1, e.radius, 2.0, TAU * 0.8, 0.5)
			_ring(s, _on_ground(e.from), e.radius, Color("#cbbf9f"), 0.6)
		"bash":
			var foes: Vector2 = e.get("dir", Vector2.RIGHT)
			_slash(s, _on_ground(e.from) + Vector3.UP * 0.9, e.radius, 0.0, TAU * 0.35, 0.35, foes.angle())
			_sparks(s, _on_ground(e.from + foes * 2.5), 1.6, Color("#8d7f66"), { amount = 26, life = 0.9, up = 2.0, size = 0.9, stop = 0.2, smoke = true })
		"pulse":
			_ring(s, _on_ground(e.from), maxf(e.radius, 4.0), colour, 1.1)
			if a.get("kind", "") == "duel": # both of them
				_ring(s, at, 4.0, colour, 1.1)
				for p: Vector3 in [_on_ground(e.from), at]:
					_sparks(s, p + Vector3.UP * 2.0, 0.8, colour, { amount = 24, life = 1.2, up = 2.5, size = 0.5, stop = 1.0 })
			else:
				_sparks(s, _on_ground(e.from), e.radius * 0.8, colour, { amount = 60, life = 1.0, up = 1.6, size = 0.45, stop = 0.8 })
			s.life = 2.3


# --- the parts -------------------------------------------------------------------------------------------------------

func _on_ground(p: Vector2) -> Vector3:
	return Vector3(p.x, ground.call(p) if ground.is_valid() else 0.0, p.y)


func _add(s: Show, mesh: Mesh, mat: Material, at: Vector3) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = mesh
	m.material_override = mat
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	s.root.add_child(m)
	m.position = at
	return m


func _glow(colour: Color, alpha := 1.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = Color(colour, alpha)
	return m


func _shader(code: String, colour: Color) -> ShaderMaterial:
	if not _shaders.has(code):
		var sh := Shader.new()
		sh.code = code
		_shaders[code] = sh
	var m := ShaderMaterial.new()
	m.shader = _shaders[code]
	m.set_shader_parameter(&"colour", colour)
	return m


## A flash of light that fades over `time` seconds.
func _light(s: Show, at: Vector3, colour: Color, energy: float, reach: float, time: float) -> void:
	var l := OmniLight3D.new()
	l.light_color = colour
	l.omni_range = reach
	s.root.add_child(l)
	l.position = at
	s.ticks.append(func(age: float) -> void: l.light_energy = energy * maxf(1.0 - age / time, 0.0))
	s.life = maxf(s.life, time)


## Sparks (or, with `smoke`, soft dark puffs) out of a flat place `wide` metres round; `stop`: seconds until no new one comes.
func _sparks(s: Show, at: Vector3, wide: float, colour: Color, o: Dictionary) -> void:
	var p := CPUParticles3D.new()
	p.amount = maxi(1, roundi(o.amount * BattleView.BURST_SHARE[Settings.detail]))
	p.lifetime = o.life
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(wide * 0.75, 0.15, wide * 0.75)
	p.direction = Vector3.UP
	p.spread = 25.0
	p.initial_velocity_min = o.up * 0.5
	p.initial_velocity_max = o.up
	p.gravity = Vector3.ZERO
	p.scale_amount_min = o.size * 0.6
	p.scale_amount_max = o.size * 1.3
	var mesh := QuadMesh.new()
	mesh.size = Vector2.ONE
	var mat := _glow(Color.WHITE)
	mat.vertex_color_use_as_albedo = true
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.billboard_keep_scale = true # else the unborn ones show at full size
	mat.albedo_texture = _soft()
	mesh.material = mat
	p.mesh = mesh
	var fade := Gradient.new()
	fade.colors = PackedColorArray([Color(colour, 0.0), Color(colour, 0.5 if o.get("smoke", false) else 1.0), Color(colour, 0.0)])
	fade.offsets = PackedFloat32Array([0.0, 0.2, 1.0])
	p.color_ramp = fade
	p.local_coords = true
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	s.root.add_child(p)
	p.position = at
	s.due.append([o.stop, func() -> void: p.emitting = false])
	s.life = maxf(s.life, o.stop + o.life)


static var _soft_tex: GradientTexture2D


static func _soft() -> GradientTexture2D:
	if _soft_tex == null:
		_soft_tex = GradientTexture2D.new()
		_soft_tex.width = 32
		_soft_tex.height = 32
		_soft_tex.fill = GradientTexture2D.FILL_RADIAL
		_soft_tex.fill_from = Vector2(0.5, 0.5)
		_soft_tex.fill_to = Vector2(0.5, 0.0)
		_soft_tex.gradient = Gradient.new()
		_soft_tex.gradient.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.75), Color(1, 1, 1, 0)])
		_soft_tex.gradient.offsets = PackedFloat32Array([0.0, 0.35, 1.0])
	return _soft_tex


## A ring on the ground that runs out to `radius` and fades.
func _ring(s: Show, at: Vector3, radius: float, colour: Color, time: float) -> void:
	var t := TorusMesh.new()
	t.inner_radius = 1.0 - clampf(0.45 / radius, 0.02, 0.1)
	t.outer_radius = 1.0
	t.rings = 48
	t.ring_segments = 4
	var mat := _glow(colour)
	var m := _add(s, t, mat, at + Vector3.UP * 0.2)
	var tick := func(age: float) -> void:
		var k := clampf(age / time, 0.0, 1.0)
		var r := radius * lerpf(0.2, 1.0, sqrt(k))
		m.scale = Vector3(r, 0.4, r)
		mat.albedo_color.a = 1.0 - k * k
	tick.call(0.0)
	s.ticks.append(tick)
	s.life = maxf(s.life, time)


## Something that flies in an arc and bursts: a ball of fire with a tail, or a bomb with a lit fuse.
func _ball(s: Show, from: Vector3, to: Vector3, colour: Color, e: Dictionary, fire: bool) -> void:
	var flight := maxf(e.time, 0.05)
	var ball := SphereMesh.new()
	ball.radius = 0.55 if fire else 0.2
	ball.height = ball.radius * 2.0
	ball.radial_segments = 12
	ball.rings = 6
	var m := _add(s, ball, _glow(colour.lightened(0.45) if fire else colour), from)
	var tail := CPUParticles3D.new()
	tail.amount = 46 if fire else 12
	tail.lifetime = 0.5
	tail.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	tail.emission_sphere_radius = 0.35 if fire else 0.05
	tail.gravity = Vector3.UP * 1.5
	tail.initial_velocity_max = 0.8
	tail.scale_amount_min = 0.7 if fire else 0.2
	tail.scale_amount_max = 1.5 if fire else 0.35
	var quad := QuadMesh.new()
	var mat := _glow(Color.WHITE)
	mat.vertex_color_use_as_albedo = true
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.billboard_keep_scale = true # else the unborn ones show at full size
	mat.albedo_texture = _soft()
	quad.material = mat
	tail.mesh = quad
	var fade := Gradient.new()
	fade.colors = PackedColorArray([Color("#ffe08a"), Color(colour if fire else Color("#ffb45a"), 0.8), Color(0.15, 0.12, 0.1, 0.0)])
	fade.offsets = PackedFloat32Array([0.0, 0.4, 1.0])
	tail.color_ramp = fade
	tail.local_coords = false
	m.add_child(tail)
	var glow := OmniLight3D.new()
	glow.light_color = colour if fire else Color("#ffb45a")
	glow.light_energy = 3.0 if fire else 0.6
	glow.omni_range = 9.0
	m.add_child(glow)
	var lift := from.distance_to(to) * 0.22
	s.ticks.append(
		func(age: float) -> void:
			if age < flight:
				m.position = Missiles.arc_point(from, to, lift, age / flight)
			elif m.visible:
				m.visible = false
				tail.emitting = false,
	)
	s.due.append([flight, func() -> void: _landed(s, e, colour if fire else Color("#ffb060"), fire)])
	s.life = flight + 3.0


## The ball strikes: fire over the whole place it takes in, and what the view adds to every blast.
func _landed(s: Show, e: Dictionary, colour: Color, fire: bool) -> void:
	burst.emit(e.at, colour, true)
	if not fire:
		return
	for k in 7:
		var p: Vector2 = e.at + Vector2.from_angle(TAU * k / 7.0) * e.radius * _rng.randf_range(0.35, 0.8)
		burst.emit(p, colour, false)
	var age := s.age
	_sparks(s, _on_ground(e.at), e.radius * 0.8, colour, { amount = 90, life = 0.9, up = 5.0, size = 2.2, stop = age + 0.7 })
	_sparks(s, _on_ground(e.at) + Vector3.UP, e.radius * 0.7, Color(0.16, 0.14, 0.13), { amount = 26, life = 2.0, up = 2.8, size = 3.2, stop = age + 0.9, smoke = true })


func _arrow_mesh() -> Mesh:
	var b := BoxMesh.new()
	b.size = Vector3(0.05, 1.1, 0.05)
	return b


func _ember_mesh() -> Mesh:
	var b := SphereMesh.new()
	b.radius = 0.13
	b.height = 0.5
	b.radial_segments = 6
	b.rings = 3
	return b


## Things that fall from the sky on a place for e.time seconds: arrows, which then stand in the ground, or embers, which light small fires.
func _rain(s: Show, at: Vector3, e: Dictionary, mesh: Mesh, colour: Color, speed: float, fire: bool) -> void:
	var high := 18.0
	var p := CPUParticles3D.new()
	p.lifetime = high / speed
	p.amount = maxi(1, roundi((110 if not fire else 60) * BattleView.BURST_SHARE[Settings.detail]))
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(e.radius * 0.72, 1.5, e.radius * 0.72)
	p.direction = Vector3.DOWN
	p.spread = 0.0 if not fire else 5.0
	p.initial_velocity_min = speed
	p.initial_velocity_max = speed
	p.gravity = Vector3.ZERO
	p.mesh = mesh
	p.material_override = _glow(colour)
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	s.root.add_child(p)
	p.position = at + Vector3.UP * high
	s.due.append([e.time, func() -> void: p.emitting = false])
	s.life = e.time + 5.0
	_ring(s, at, e.radius, colour.lightened(0.3), 0.8)
	if fire:
		_sparks(s, at, e.radius * 0.9, colour, { amount = 70, life = 0.7, up = 1.8, size = 0.8, stop = e.time })
		_sparks(s, at + Vector3.UP, e.radius * 0.8, Color(0.18, 0.16, 0.15), { amount = 24, life = 2.2, up = 2.0, size = 1.9, stop = e.time, smoke = true })
		var glow := OmniLight3D.new()
		glow.light_color = colour
		glow.omni_range = e.radius * 2.0
		s.root.add_child(glow)
		glow.position = at + Vector3.UP * 2.5
		s.ticks.append(func(age: float) -> void: glow.light_energy = (2.5 + sin(age * 17.0) * 0.6) * clampf((e.time + 0.8 - age) / 0.8, 0.0, 1.0))
		return
	var mm := MultiMesh.new() # those that missed stand in the ground
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = 70
	mm.visible_instance_count = 0
	for i in mm.instance_count:
		var q: Vector2 = Vector2(at.x, at.z) + Vector2.from_angle(_rng.randf() * TAU) * e.radius * sqrt(_rng.randf())
		var tilt := Basis.from_euler(Vector3(_rng.randf_range(-0.3, 0.3), 0, _rng.randf_range(-0.3, 0.3)))
		mm.set_instance_transform(i, Transform3D(tilt, _on_ground(q) + Vector3.UP * 0.4))
	var stuck := MultiMeshInstance3D.new()
	stuck.multimesh = mm
	var wood := StandardMaterial3D.new()
	wood.albedo_color = colour
	stuck.material_override = wood
	s.root.add_child(stuck)
	s.ticks.append(
		func(age: float) -> void:
			mm.visible_instance_count = roundi(mm.instance_count * clampf((age - p.lifetime) / e.time, 0.0, 1.0))
			stuck.position.y = -maxf(age - e.time - 4.0, 0.0),
	)


## The pale streak an aimed shot leaves in the air.
func streak(from: Vector3, to: Vector3) -> void:
	var s := Show.new()
	s.root = Node3D.new()
	add_child(s.root)
	_shows.append(s)
	_bolt(s, [from, to] as Array[Vector3], Color("#f3e6b8"), 0.07, true)
	_sparks(s, to, 0.4, Color("#f3e6b8"), { amount = 14, life = 0.5, up = 2.0, size = 0.4, stop = 0.2 })


## A spear thrown flat, faster than an arrow's arc, with a pale streak behind it.
func _spear(s: Show, from: Vector3, to: Vector3) -> void:
	var end := to + Vector3.UP * 0.9
	var way := end - from
	if way.length() < 0.1:
		return
	var time := way.length() / 55.0
	var shaft := BoxMesh.new()
	shaft.size = Vector3(0.09, 0.09, 2.4)
	var wood := StandardMaterial3D.new()
	wood.albedo_color = Color("#7a5a38")
	var m := _add(s, shaft, wood, from)
	m.look_at_from_position(from, end)
	var streak := BoxMesh.new()
	streak.size = Vector3(0.16, 0.16, 1.0)
	var mat := _glow(Color("#efe6cf"), 0.5)
	var t := _add(s, streak, mat, from)
	t.look_at_from_position(from, end)
	s.ticks.append(
		func(age: float) -> void:
			var k := minf(age / time, 1.0)
			m.position = from + way * k
			t.position = from + way * k * 0.5
			t.scale.z = maxf(way.length() * k, 0.01)
			mat.albedo_color.a = 0.5 * clampf(1.0 - (age - time) / 0.4, 0.0, 1.0),
	)
	s.life = time + 2.5


## A jagged bolt along `path` with a white heart, drawn anew a few times while it lasts.
func _bolt(s: Show, path: Array[Vector3], colour: Color, wide: float, straight := false) -> void:
	var shell := _add(s, _zigzag(path, wide, straight), _glow(colour, 0.75), Vector3.ZERO)
	var heart := _add(s, shell.mesh, _glow(Color.WHITE), Vector3.ZERO)
	heart.visible = true
	for k in 0 if straight else 5:
		s.due.append(
			[0.07 * (k + 1), func() -> void:
				shell.mesh = _zigzag(path, wide * (1.0 - 0.13 * k))
				heart.mesh = _zigzag(path, wide * 0.4)],
		)
	s.ticks.append(
		func(age: float) -> void:
			var k := clampf((0.55 - age) / 0.25, 0.0, 1.0)
			shell.visible = k > 0.0
			heart.visible = k > 0.0
			(shell.material_override as StandardMaterial3D).albedo_color.a = 0.75 * k
			(heart.material_override as StandardMaterial3D).albedo_color.a = k,
	)


## Two crossed ribbons along `path`, broken every metre or two.
func _zigzag(path: Array[Vector3], wide: float, straight := false) -> Mesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in path.size() - 1:
		var a := path[i]
		var b := path[i + 1]
		var n := maxi(ceili(a.distance_to(b) / 2.0), 2)
		var last := a
		for k in range(1, n + 1):
			var p := a.lerp(b, float(k) / n)
			if k < n and not straight:
				p += Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-1, 1), _rng.randf_range(-1, 1)) * minf(a.distance_to(b) * 0.05, 0.9)
			var along := (p - last).normalized()
			var side := along.cross(Vector3.UP if absf(along.y) < 0.9 else Vector3.RIGHT).normalized()
			for d: Vector3 in [side * wide, along.cross(side) * wide]:
				for v: Vector3 in [last - d, last + d, p + d, last - d, p + d, p - d]:
					st.add_vertex(v)
			last = p
	return st.commit()


## `n` things made by `make` come out of the ground over the place, stand e.time seconds and sink again.
func _grow(s: Show, at: Vector3, e: Dictionary, n: int, make: Callable, colour: Color, sway: float) -> void:
	var time: float = e.time
	var items: Array[MeshInstance3D] = []
	var late: Array[float] = []
	for i in n:
		var mat := _shader(WAVE, colour.darkened(_rng.randf_range(0.0, 0.3)))
		mat.set_shader_parameter(&"phase", _rng.randf() * TAU)
		mat.set_shader_parameter(&"sway", sway)
		var q: Vector2 = Vector2(at.x, at.z) + Vector2.from_angle(TAU * i * 0.381966) * e.radius * 0.92 * sqrt((i + 0.5) / n) # spread evenly over the place
		var m := _add(s, make.call(), mat, _on_ground(q) - Vector3.UP * 0.1)
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		m.rotation = Vector3(_rng.randf_range(-0.2, 0.2), _rng.randf() * TAU, _rng.randf_range(-0.2, 0.2))
		m.scale = Vector3(1, 0.01, 1)
		items.append(m)
		late.append(_rng.randf_range(0.0, 0.4))
	s.ticks.append(
		func(age: float) -> void:
			for i in items.size():
				var up := smoothstep(0.0, RISE, age - late[i]) * (1.0 - smoothstep(0.0, RISE * 1.5, age - time - late[i] * 0.5))
				items[i].scale = Vector3.ONE * maxf(up, 0.01)
				items[i].visible = up > 0.011,
	)
	s.life = maxf(s.life, time + 1.2)


## The middle line of a tentacle: up, then curling over at the tip.
func _curl(high: float, bend: float) -> Array[Vector3]:
	var out: Array[Vector3] = []
	var p := Vector3.ZERO
	var lean := 0.0
	for i in 9:
		out.append(p)
		lean += bend * (0.05 + 0.06 * i)
		p += Vector3(sin(lean), cos(lean), 0.0) * high / 8.0
	return out


## A round body along `line`, `from` metres thick at its foot and `to` at its tip.
func _tube(line: Array[Vector3], from: float, to: float) -> Mesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var sides := 6
	for i in line.size():
		var k := float(i) / (line.size() - 1)
		var along := (line[mini(i + 1, line.size() - 1)] - line[maxi(i - 1, 0)]).normalized()
		var x := along.cross(Vector3.BACK).normalized()
		for j in sides:
			var a := TAU * j / sides
			st.set_uv(Vector2(float(j) / sides, k))
			st.add_vertex(line[i] + (x * cos(a) + Vector3.BACK * sin(a)) * lerpf(from, to, k))
	for i in line.size() - 1:
		for j in sides:
			var a := i * sides + j
			var b := i * sides + (j + 1) % sides
			for v: int in [a, b, a + sides, b, b + sides, a + sides]:
				st.add_index(v)
	st.generate_normals()
	return st.commit()


func _cone(high: float, wide: float) -> Mesh:
	return _tube([Vector3.ZERO, Vector3(high * 0.1, high, 0.0)] as Array[Vector3], wide, 0.0)


## An arch of thorny stem: out of the ground, over, and in again.
func _briar() -> Mesh:
	var wide := _rng.randf_range(2.2, 4.0)
	var high := _rng.randf_range(1.2, 2.6)
	var line: Array[Vector3] = []
	for i in 9:
		var k := i / 8.0
		line.append(Vector3((k - 0.5) * wide, sin(k * PI) * high, sin(k * 9.0) * 0.12))
	var st := SurfaceTool.new()
	st.append_from(_tube(line, 0.19, 0.12), 0, Transform3D.IDENTITY)
	for i in range(1, 8):
		var out := Vector3(_rng.randf_range(-0.6, 0.6), 1.0, _rng.randf_range(-1.0, 1.0)).normalized()
		var side := out.cross(Vector3.RIGHT).normalized()
		st.append_from(_cone(0.6, 0.10), 0, Transform3D(Basis(out.cross(side), out, side), line[i]))
	return st.commit()


## A round net of `r` metres, higher in the middle: spokes and rounds of thread.
func _net(r: float) -> Mesh:
	var at_ := func(k: float, turn: float) -> Vector3: return Vector3(cos(turn) * r * k, 0.15 + 0.9 * (1.0 - k * k), sin(turn) * r * k)
	var st := SurfaceTool.new()
	for i in 9:
		var spoke: Array[Vector3] = []
		for j in 5:
			spoke.append(at_.call(j / 4.0, TAU * i / 9.0))
		st.append_from(_tube(spoke, 0.03, 0.02), 0, Transform3D.IDENTITY)
	for k: float in [0.3, 0.55, 0.8, 1.0]:
		var ring: Array[Vector3] = []
		for i in 19:
			ring.append(at_.call(k * (1.0 if i % 2 == 0 else 0.9), TAU * i / 18.0))
		st.append_from(_tube(ring, 0.022, 0.022), 0, Transform3D.IDENTITY)
	return st.commit()


## A half ball of light over the place; `quick` runs out from the middle and is gone, else it stands and fades.
func _dome(s: Show, at: Vector3, radius: float, colour: Color, time: float, quick: bool) -> void:
	var half := SphereMesh.new()
	half.radius = 1.0
	half.height = 1.0
	half.is_hemisphere = true
	half.radial_segments = 32
	half.rings = 12
	var mat := _shader(DOME, colour)
	var m := _add(s, half, mat, at)
	var tick := func(age: float) -> void:
		var k := clampf(age / time, 0.0, 1.0)
		m.scale = Vector3.ONE * radius * (lerpf(0.15, 1.1, sqrt(k)) if quick else smoothstep(0.0, 0.3, age) + 0.001)
		mat.set_shader_parameter(&"strength", (1.0 - k) * (1.6 if quick else 1.0))
	tick.call(0.0)
	s.ticks.append(tick)
	s.life = maxf(s.life, time)


## The path of a swung weapon: a bright arc that turns round and fades. `turns` 0: it only shows, towards `facing`.
func _slash(s: Show, at: Vector3, radius: float, turns: float, arc: float, time: float, facing := 0.0) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 24
	for i in n:
		for v: Array in [[0, 0.55], [0, 1.0], [1, 1.0], [0, 0.55], [1, 1.0], [1, 0.55]]:
			var k := float(i + v[0]) / n
			var a := (k - 0.5) * arc
			st.set_color(Color(1, 1, 1, k if turns > 0.0 else sin(k * PI)))
			st.add_vertex(Vector3(cos(a), 0.0, sin(a)) * radius * v[1])
	var mat := _glow(Color("#e8e4da"), 0.7)
	mat.vertex_color_use_as_albedo = true
	var m := _add(s, st.commit(), mat, at)
	s.ticks.append(
		func(age: float) -> void:
			var k := clampf(age / time, 0.0, 1.0)
			m.rotation.y = -facing - TAU * turns * k
			m.scale = Vector3.ONE * (1.0 if turns > 0.0 else lerpf(0.4, 1.0, sqrt(k)))
			mat.albedo_color.a = 0.7 * (1.0 - k * k),
	)
	s.life = maxf(s.life, time)


## Long pale streaks and torn leaves that blow over the field away from the caster.
func _wind(s: Show, from: Vector3, e: Dictionary) -> void:
	var to: Vector2 = e.get("dir", Vector2.RIGHT)
	for k in 2:
		var p := CPUParticles3D.new()
		p.amount = maxi(1, roundi([90, 50][k] * BattleView.BURST_SHARE[Settings.detail]))
		p.lifetime = 2.0
		p.preprocess = 0.3
		p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
		p.emission_box_extents = Vector3(35.0, 4.0, 45.0)
		p.direction = Vector3.RIGHT
		p.spread = 3.0
		p.initial_velocity_min = 26.0
		p.initial_velocity_max = 40.0
		p.gravity = Vector3.ZERO
		var b := BoxMesh.new()
		b.size = [Vector3(6.0, 0.05, 0.05), Vector3(0.3, 0.05, 0.2)][k]
		p.mesh = b
		p.material_override = _glow([Color("#e6eeee"), Color("#6a6a3c")][k], [0.3, 0.9][k])
		p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		p.local_coords = true
		s.root.add_child(p)
		p.position = from + Vector3.UP * 4.0 + Vector3(to.x, 0, to.y) * 25.0
		p.rotation.y = -to.angle()
		s.due.append([3.0, func() -> void: p.emitting = false])
	s.life = 5.2
