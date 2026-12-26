class_name LandLook
## What the battlefield and the campaign map share, so that the two look alike (owner note 70): sun, sky and tone mapping, the shapes and
## colours of the trees, the noise of the ground. The ground's colours are in view/land.gdshaderinc. View tuning, not rules.
## Tree shapes are lists of [mesh, Transform3D, colour] that each view joins with its own materials; `far` gives a plain shape for the
## campaign map, which shows thousands of them from high above.

const TREE_FOLIAGE := Color("#1d3a22")
const TREE_TRUNK := Color("#3d3226")
const TREE_FOLIAGE_TOP := Color("#24392a") # the upper tiers catch the light
const LEAF_COLOUR := Color("#3d4527")
const LEAF_DARK := Color("#2c361e")
const DEAD_WOOD := Color("#5c5145")
const SUN_COLOUR := Color("#dcd6cc") # a pale, low evening sun against the cold sky (phase 10 Part 4)
const SUN_ENERGY := 1.5
const FILL_COLOUR := Color("#aab4c4") # cold, as the sky
const FILL_ROTATION := Vector3(-15.0, -90.0, 0.0) # degrees: onto the side of a town wall that attackers see, low, so the ground stays dark
const FILL_ENERGY := 1.2 # a second light, without shadows: a wall between the sun and the camera is not black
const SUN_ROTATION := Vector3(-33.0, 35.0, 0.0) # degrees, low so shadows run long
const SKY_TOP := Color("#4a5260")
const SKY_HORIZON := Color("#7f8890")
const AMBIENT_ENERGY := 1.05
const FOG_COLOUR := Color("#76808c")
const NOISE_SIZE := 256 # pixels of the seamless noise the ground shaders sample

static var _noise: ImageTexture


## Adds sun, fill light and sky to `host`; returns them as { sun, fill, env }. `fog_density` depends on how far the camera stands off.
static func atmosphere(host: Node, fog_density: float) -> Dictionary:
	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.rotation_degrees = SUN_ROTATION
	sun.light_color = SUN_COLOUR
	sun.light_energy = SUN_ENERGY
	host.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.name = "Fill"
	fill.rotation_degrees = FILL_ROTATION
	fill.light_color = FILL_COLOUR
	fill.light_energy = FILL_ENERGY
	fill.light_specular = 0.0
	fill.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY # no second sun in the sky
	host.add_child(fill)
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = SKY_TOP
	sky_mat.sky_horizon_color = SKY_HORIZON
	sky_mat.ground_horizon_color = SKY_HORIZON
	sky_mat.ground_bottom_color = SKY_HORIZON.darkened(0.3)
	sky_mat.sun_angle_max = 0.0 # overcast: no sun disc
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = sky_mat
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = AMBIENT_ENERGY
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC # deeper darks, no burnt lights
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL # the fog mode Compatibility supports
	env.fog_light_color = FOG_COLOUR
	env.fog_density = fog_density
	var we := WorldEnvironment.new()
	we.name = "WorldEnvironment"
	we.environment = env
	host.add_child(we)
	return { sun = sun, fill = fill, env = env }


## Three seamless fractal noises in the red, green and blue channels (broad, medium, fine), made once.
static func noise() -> ImageTexture:
	if _noise == null:
		var channels: Array[Image] = []
		for i in 3:
			var n := FastNoiseLite.new()
			n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
			n.fractal_type = FastNoiseLite.FRACTAL_FBM
			n.fractal_octaves = 3
			n.seed = 7 + i * 101 # fixed: the ground looks the same in every battle
			n.frequency = [0.012, 0.03, 0.09][i]
			channels.append(n.get_seamless_image(NOISE_SIZE, NOISE_SIZE))
		# Interleaved from the channels' bytes: the same texels as 65k get_pixel / set_pixel calls, a fraction of the time.
		var bytes := PackedByteArray()
		bytes.resize(NOISE_SIZE * NOISE_SIZE * 3)
		var datas: Array[PackedByteArray] = []
		for ch in channels:
			ch.convert(Image.FORMAT_L8)
			datas.append(ch.get_data())
		for i in NOISE_SIZE * NOISE_SIZE:
			bytes[i * 3] = datas[0][i]
			bytes[i * 3 + 1] = datas[1][i]
			bytes[i * 3 + 2] = datas[2][i]
		var img := Image.create_from_data(NOISE_SIZE, NOISE_SIZE, false, Image.FORMAT_RGB8, bytes)
		img.generate_mipmaps()
		_noise = ImageTexture.create_from_image(img)
	return _noise


static func cone(bottom: float, top: float, height: float, sides := 7) -> CylinderMesh:
	var m := CylinderMesh.new()
	m.bottom_radius = bottom
	m.top_radius = top
	m.height = height
	m.radial_segments = sides
	m.rings = 1
	return m


static func up(y: float, x := 0.0, z := 0.0, turn := Basis.IDENTITY) -> Transform3D:
	return Transform3D(turn, Vector3(x, y, z))


## A pine, 7 m: ragged rings of drooping boughs on a brown trunk.
static func pine(far := false) -> Array:
	var parts := [[cone(0.24, 0.05, 7.0, 4 if far else 6), up(3.5), TREE_TRUNK]]
	var rings := 3 if far else 7
	for i in rings:
		var k := i / (rings - 1.0)
		var tall := 1.7 if far else 1.0 # fewer rings, each higher
		parts.append([boughs(lerpf(1.55, 0.6 if far else 0.35, k), lerpf(1.35, 1.0, k) * tall, i, 5 if far else 9), up(lerpf(1.7, 5.9 if far else 6.5, k), 0.0, 0.0, Basis(Vector3.UP, i * 0.9)), TREE_FOLIAGE if i % 2 == 0 else TREE_FOLIAGE_TOP])
	return parts


## A broad-leaved tree, 6 m: a forked trunk under ragged clumps of leaves.
static func leaf_tree(far := false) -> Array:
	var parts := [[cone(0.3, 0.14, 3.4, 4 if far else 6), up(1.7), TREE_TRUNK]]
	if not far:
		for b: Array in [[0.0, 2.6, 1.0], [2.2, 3.0, 0.9], [4.1, 2.8, 1.1]]: # turn, height, lean of a bough
			var turn := Basis(Vector3.UP, b[0]) * Basis(Vector3.RIGHT, b[2])
			parts.append([cone(0.1, 0.04, 1.6, 4), Transform3D(turn, Vector3(0.0, b[1], 0.0) + turn.y * 0.7), TREE_TRUNK])
	var clumps := [[1.35, 4.9, 0.0, 0.0], [1.05, 4.0, 1.1, 0.4], [1.0, 4.2, -0.9, 0.8], [1.05, 3.8, -0.2, -1.1], [0.8, 5.7, 0.4, -0.3], [0.7, 3.5, 0.9, -0.9]]
	for i in 3 if far else clumps.size():
		var b: Array = clumps[i]
		parts.append([lump(b[0] * (1.2 if far else 1.0), 0.8, 0.3, i, 3 if far else 5, 5 if far else 8), up(b[1], b[2], b[3]), LEAF_COLOUR if i % 2 == 0 else LEAF_DARK])
	return parts


## A bare dead tree: a leaning trunk and three broken boughs.
static func dead_tree() -> Array:
	var parts := [[cone(0.2, 0.06, 3.4, 5), up(1.7), DEAD_WOOD]]
	for b: Array in [[1.8, 0.2, 0.9], [2.3, 2.4, 0.8], [2.7, 4.4, 1.0]]: # height, turn, lean
		var turn := Basis(Vector3.UP, b[1]) * Basis(Vector3.RIGHT, b[2])
		parts.append([cone(0.07, 0.02, 1.3, 4), Transform3D(turn, Vector3(0.0, b[0], 0.0) + turn.y * 0.6), DEAD_WOOD])
	return parts


## One ring of a pine's drooping boughs: a ragged cone `r` wide and `h` high, its points of uneven length.
static func boughs(r: float, h: float, salt: int, points := 9) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 100 + salt
	var rim: Array[Vector3] = []
	for i in points * 2:
		var tip := i % 2 == 0
		var d := r * (rng.randf_range(0.82, 1.15) if tip else rng.randf_range(0.42, 0.55))
		var a := TAU * (i + rng.randf_range(-0.2, 0.2)) / (points * 2)
		rim.append(Vector3(cos(a) * d, -h * (rng.randf_range(0.5, 0.65) if tip else 0.3), sin(a) * d))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in rim.size():
		var b := rim[(i + 1) % rim.size()]
		for p: Vector3 in [Vector3.UP * h * 0.4, rim[i], b, Vector3.DOWN * h * 0.25, b, rim[i]]: # above, and the dark underside
			st.add_vertex(p)
	st.generate_normals()
	return st.commit()


## A ball of radius `r` squashed to `flat` of its height, every corner pushed in or out by up to `rough` of the radius: a
## clump of leaves or a stone. Flat faces.
static func lump(r: float, flat: float, rough: float, salt: int, rings := 5, sides := 8) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 200 + salt
	var at: Array[Vector3] = []
	for y in rings + 1:
		for s in sides:
			var polar := PI * y / rings
			var a := TAU * (s + 0.5 * (y % 2)) / sides
			var d := r * (1.0 + rng.randf_range(-rough, rough) * (1.0 if y > 0 and y < rings else 0.0))
			at.append(Vector3(sin(polar) * cos(a) * d, cos(polar) * d * flat, sin(polar) * sin(a) * d))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for y in rings:
		for s in sides:
			var a := y * sides + s
			var b := y * sides + (s + 1) % sides
			var tris := [a, a + sides, b, b, a + sides, b + sides]
			if y % 2 == 1:
				tris = [a, b + sides, b, a, a + sides, b + sides]
			for i: int in tris:
				st.add_vertex(at[i])
	st.generate_normals()
	return st.commit()
