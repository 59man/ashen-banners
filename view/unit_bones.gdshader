shader_type spatial;
// Test of owner note 75 (tests/render_bones_test.gd), not used by the game: a model moved by baked bones instead of stiff parts, still one
// MultiMesh. bone_tex: one row a frame of the gait, three texels a bone (a 3 x 4 matrix). CUSTOM1 = bone a, bone b, share of b.
// INSTANCE_CUSTOM.r = where in the gait he is, 0 to 1.
uniform sampler2D bone_tex : filter_nearest, repeat_disable;
uniform vec3 side_color = vec3(0.5);

vec4 bone_row(float bone, float share, int row, float u) {
	int frames = textureSize(bone_tex, 0).y;
	float f = fract(u) * float(frames);
	int k = int(f) % frames;
	ivec2 a = ivec2(int(bone + 0.5) * 3 + row, k);
	return mix(texelFetch(bone_tex, a, 0), texelFetch(bone_tex, ivec2(a.x, (k + 1) % frames), 0), fract(f)) * share;
}

void vertex() {
	vec4 r0 = bone_row(CUSTOM1.x, 1.0 - CUSTOM1.z, 0, INSTANCE_CUSTOM.r) + bone_row(CUSTOM1.y, CUSTOM1.z, 0, INSTANCE_CUSTOM.r);
	vec4 r1 = bone_row(CUSTOM1.x, 1.0 - CUSTOM1.z, 1, INSTANCE_CUSTOM.r) + bone_row(CUSTOM1.y, CUSTOM1.z, 1, INSTANCE_CUSTOM.r);
	vec4 r2 = bone_row(CUSTOM1.x, 1.0 - CUSTOM1.z, 2, INSTANCE_CUSTOM.r) + bone_row(CUSTOM1.y, CUSTOM1.z, 2, INSTANCE_CUSTOM.r);
	vec4 p = vec4(VERTEX, 1.0);
	NORMAL = normalize(vec3(dot(r0.xyz, NORMAL), dot(r1.xyz, NORMAL), dot(r2.xyz, NORMAL)));
	VERTEX = vec3(dot(r0, p), dot(r1, p), dot(r2, p));
}

void fragment() {
	ALBEDO = mix(COLOR.rgb, side_color, COLOR.a);
	ROUGHNESS = 0.8;
	float rim = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 3.0);
	EMISSION = side_color * rim * 0.35 * COLOR.a;
}
