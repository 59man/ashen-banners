// The campaign terrain (view/map_view.gd): what the ground is comes from `kinds`, one texel per cell (r hills, g forest,
// b marsh; none = plain), read at a place bent by noise and cut sharp, so the edges of a wood or a marsh are crisp and
// uneven instead of a blur between cells. Grain at three scales, bare rock on steep land. The map fog
// (view/map_fog.gdshaderinc) greys or darkens what a faction has not seen. Muted and grimdark on purpose.
shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;

#include "res://view/map_fog.gdshaderinc"
#include "res://view/land.gdshaderinc"

uniform sampler2D kinds : filter_linear, repeat_disable;
uniform sampler2D roads : filter_linear, repeat_disable; // 1 on a road's middle, falling to 0 beside it (MapView._roads_image)
uniform sampler2D plots : filter_nearest, repeat_disable, hint_default_black; // the number of a ploughed plot, 0 none (MapView._plots_image)
uniform sampler2D noise : filter_linear_mipmap, repeat_enable; // LandLook.noise: broad, medium, fine
uniform vec3 road : source_color = vec3(0.41, 0.33, 0.22);
uniform vec3 rock : source_color = vec3(0.32, 0.305, 0.28);

varying vec2 wpos;
varying vec3 up;
varying float high;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	up = NORMAL;
	high = VERTEX.y;
}

float grain(vec2 p) {
	return texture(noise, p * 0.012).g * 0.5 + texture(noise, p * 0.06).b * 0.3 + texture(noise, p * 0.25).b * 0.2;
}

void fragment() {
	vec3 far = texture(noise, wpos * 0.0021).rgb;
	vec3 mid = texture(noise, wpos * 0.011).rgb;
	float g = grain(wpos);
	vec2 bend = (vec2(mid.g, texture(noise, wpos * 0.011 + 0.43).g) - 0.5) * 14.0 + (vec2(mid.b, far.b) - 0.5) * 6.0;
	vec4 k = texture(kinds, (wpos + bend - grid_origin) / (cell_size * grid_cells));
	float ragged = (g - 0.5) * 0.35;
	float tone = smoothstep(0.3, 0.7, far.r * 0.45 + g * 0.55);
	vec3 mud = mix(mud_dark, mud_light, clamp(g * 1.2, 0.0, 1.0));
	vec3 grass = mix(grass_dark, grass_light, tone);
	vec3 c = mix(grass, mud, 0.75 * smoothstep(0.55, 0.68, far.g * 0.6 + mid.r * 0.4 + ragged * 0.3)); // the battlefield's trodden patches
	c = mix(c, mix(grass_light, rock, 0.35 + 0.45 * tone) * 0.9, 0.85 * smoothstep(0.38, 0.56, k.r + ragged)); // hills: dry grass and stone
	c = mix(c, grass_dark * mix(0.45, 0.7, tone), smoothstep(0.42, 0.52, k.g + ragged)); // a wood's floor
	float wet = smoothstep(0.40, 0.50, k.b + ragged);
	float pool = wet * smoothstep(0.52, 0.56, mid.g * 0.6 + mid.b * 0.4);
	c = mix(c, mix(mix(mud_dark, moss, 0.6), water_dark, pool), wet);
	vec3 stone = mix(rock * (0.55 + 0.6 * g), vec3(0.40, 0.42, 0.44), 0.8 * smoothstep(62.0, 84.0, high + g * 34.0)); // bare rock, snow on the peaks
	c = mix(c, stone, smoothstep(0.35, 0.55, k.a + ragged));
	float steep = smoothstep(0.90, 0.78, normalize(up).y + (g - 0.5) * 0.12);
	c = mix(c, rock * (0.75 + g * 0.5), steep);
	float plot = texture(plots, (wpos + bend * 0.12 - grid_origin) / (cell_size * grid_cells)).r;
	if (plot > 0.0) {
		c = plough(wpos, plot, 1.5, g);
	}
	float way = texture(roads, (wpos + bend * 0.2 - grid_origin) / (cell_size * grid_cells)).r + ragged * 0.3;
	float track = smoothstep(0.62, 0.70, way);
	c = mix(c, c * 0.7, smoothstep(0.40, 0.58, way)); // its trodden verge
	c = mix(c, road * (0.8 + g * 0.4), track);
	c = mix(vec3(dot(c, vec3(0.299, 0.587, 0.114))), c, 0.82) * (0.72 + 0.36 * g); // as muted as a battlefield is by its nearer haze
	// small bumps, so the land catches the light between two corners of the mesh
	vec2 slope = vec2(grain(wpos + vec2(1.2, 0.0)) - g, grain(wpos + vec2(0.0, 1.2)) - g) * (1.0 - pool);
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(-slope.x, 0.0, -slope.y, 0.0)).xyz * 2.2);
	ALBEDO = map_fog(c, wpos);
	ROUGHNESS = mix(0.95, 0.35, pool);
	SPECULAR = mix(0.2, 0.5, pool);
}
