// The ground's colours, shared by the battlefield (view/ground.gdshader) and the campaign map (view/map_terrain.gdshader), so that both show
// the same land (owner note 70). The light and the trees they share are in view/land_look.gd.
uniform vec3 mud_dark : source_color = vec3(0.175, 0.130, 0.085);
uniform vec3 mud_light : source_color = vec3(0.350, 0.270, 0.175);
uniform vec3 grass_dark : source_color = vec3(0.185, 0.205, 0.095);
uniform vec3 grass_light : source_color = vec3(0.300, 0.315, 0.150);
uniform vec3 moss : source_color = vec3(0.200, 0.235, 0.085);
uniform vec3 water_dark : source_color = vec3(0.045, 0.065, 0.055);

// A ploughed plot: `id` (its number as a share, over 0) makes the crop and the way of its furrows, `width` metres each.
vec3 plough(vec2 p, float id, float width, float fine) {
	float t = (fract(id * 7.31) < 0.5 ? p.x : p.y) * TAU / width;
	float furrow = mix(0.5 + 0.5 * sin(t), 0.5, smoothstep(0.8, 2.6, fwidth(t))); // no flicker far off
	float crop = fract(id * 13.7);
	vec3 low = crop < 0.4 ? mud_dark : (crop < 0.7 ? mix(mud_light, grass_dark, 0.4) : grass_dark * 0.8);
	vec3 top = crop < 0.4 ? mud_light : (crop < 0.7 ? vec3(0.47, 0.395, 0.19) : grass_light);
	return mix(low, top, clamp(furrow * 0.75 + fine * 0.35, 0.0, 1.0));
}
