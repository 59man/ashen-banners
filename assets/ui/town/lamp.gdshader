shader_type canvas_item;
render_mode blend_add, unshaded;
// The light a layer's own fires and windows throw, faded out at the edge of its cut-out so no straight edge shows.
void fragment() {
	vec2 px = 1.0 / TEXTURE_PIXEL_SIZE;
	vec2 edge = min(UV, 1.0 - UV) * px;
	vec3 c = COLOR.rgb;
	vec2 fade = smoothstep(vec2(0.0), min(vec2(90.0), px * 0.2), edge);
	COLOR = vec4(c * fade.x * fade.y, 1.0);
}
