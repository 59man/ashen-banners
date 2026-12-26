// Muddy, trampled earth with grass patches, from world-space noise (a small seamless noise texture BattleView makes
// at start-up, no texture files; sampled at several scales, so any arena size and map generator work). `tint` multiplies everything (and the mesh's vertex colour), so the hill, forest floor and
// marsh reuse it with their own look. Fog from the Environment still applies.
shader_type spatial;
render_mode specular_schlick_ggx;

#include "res://view/land.gdshaderinc"

// r: broad patches, g: medium, b: fine grain; three independent seamless fractal noises.
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float grass_cover : hint_range(0.0, 1.0) = 0.45; // share of the ground that is grass
uniform float roughness : hint_range(0.0, 1.0) = 1.0;
uniform float puddles : hint_range(0.0, 1.0) = 0.0; // darkening of low, wet patches

uniform float ragged : hint_range(0.0, 1.0) = 0.0; // 1: UV.x is the share of the way to the feature's edge, which frays there
// 1: the battlefield's one mesh. UV.x, UV.y and UV2.x are how deep in a hill, a wood or a marsh a place lies (0 outside and at the
// edge, 1 in the middle); each turns into the open ground towards its edge. Steep ground is bare.
uniform float land : hint_range(0.0, 1.0) = 0.0;
uniform float high = 0.0; // metres the land reaches: low ground is darker and lusher, high ground pale and dry
uniform vec3 hill_top : source_color = vec3(1.0);
uniform vec3 hill_edge : source_color = vec3(1.0);
uniform vec3 forest_tint : source_color = vec3(1.0);
uniform vec3 marsh_tint : source_color = vec3(1.0);
uniform float marsh_roughness = 1.0;
uniform sampler2D ways : filter_linear, repeat_disable, hint_default_black; // FieldWays: 1 on the road's middle, 0 beside it
uniform sampler2D plots : filter_nearest, repeat_disable, hint_default_black; // the number of a ploughed plot, 0 none
uniform vec4 ways_area = vec4(0.0, 0.0, 1.0, 1.0); // position and size
uniform vec4 field = vec4(0.0); // the arena (min x, min z, max x, max z) for the land beyond it, which darkens with the distance

varying vec2 wpos;
varying float steep;
varying float up;
varying float level;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	steep = 1.0 - NORMAL.y;
	level = VERTEX.y;
	up = high > 0.0 ? clamp(VERTEX.y / high, 0.0, 1.0) : 0.5;
}

void fragment() {
	float big = texture(noise, wpos * 0.011).r; // where the grass survived
	float mid = texture(noise, wpos * 0.065 + 0.37).g;
	float fine = texture(noise, wpos * 0.9).b;
	float rut = texture(noise, vec2(wpos.x * 0.12, wpos.y * 0.013) + 0.61).g * texture(noise, vec2(wpos.x * 0.011, wpos.y * 0.1) + 0.19).g; // long cart and boot ruts
	vec3 w = vec3(0.0); // how much of the ground is hill, wood and marsh
	vec3 shade = tint * COLOR.rgb;
	float gc = grass_cover;
	float wetness = puddles;
	float rock = 0.0;
	if (land > 0.5) {
		vec3 deep = vec3(UV, UV2.x);
		float most = max(deep.x, max(deep.y, deep.z));
		float in_it = smoothstep(0.0, 0.06, most) * (1.0 - smoothstep(0.55, 0.95, 1.0 - most + (mid - 0.5) * 0.5 + (fine - 0.5) * 0.2));
		w = in_it * deep / max(deep.x + deep.y + deep.z, 0.001);
		gc += dot(w, vec3(0.62, 0.1, 0.35) - gc) - 0.9 * smoothstep(0.04, 0.12, steep + (mid - 0.5) * 0.03);
		rock = max(smoothstep(0.2, 0.32, steep + (mid - 0.5) * 0.08), high > 0.0 ? smoothstep(high * 1.7, high * 2.3, level + (mid - 0.5) * 8.0) : 0.0);
		wetness *= 1.0 - w.x - w.y - 0.6 * w.z;
		shade *= mix(vec3(0.74, 0.8, 0.74), vec3(1.3, 1.22, 1.05), up);
		shade = mix(shade, shade * mix(hill_edge, hill_top, 1.0 - (1.0 - deep.x) * (1.0 - deep.x)), w.x);
		shade = mix(shade, forest_tint, w.y);
		shade = mix(shade, marsh_tint, w.z);
	}
	float cover = smoothstep(0.62 - gc * 0.5, 0.74 - gc * 0.5, big * 0.75 + mid * 0.35);
	if (ragged > 0.5 && UV.x > 0.86 + 0.14 * smoothstep(0.35, 0.65, mid * 0.6 + fine * 0.4)) {
		discard;
	}
	vec3 mud = mix(mud_dark, mud_light, clamp(mid * 0.9 + fine * 0.5 - rut * 0.5, 0.0, 1.0));
	vec3 grass = mix(grass_dark, grass_light, clamp(mid * 0.7 + fine * 0.6, 0.0, 1.0));
	vec3 c = mix(mud, grass, cover * (0.55 + 0.45 * fine));
	if (land > 0.5) {
		vec2 bend = vec2(mid, texture(noise, wpos * 0.065 + 0.71).g) - 0.5;
		vec2 at = (wpos - ways_area.xy) / ways_area.zw;
		float plot = texture(plots, at + bend * 2.0 / ways_area.zw).r;
		if (plot > 0.0) {
			c = plough(wpos, plot, 1.7, fine);
		}
		float road = texture(ways, at + bend * 2.5 / ways_area.zw).r;
		float way = road + (fine - 0.5) * 0.3 + (mid - 0.5) * 0.25; // its edge frays, grass grows into it
		float track = smoothstep(0.3, 0.62, way);
		float wheel = smoothstep(0.16, 0.02, abs(road - 0.66)) * (0.5 + 0.5 * fine); // two ruts
		c = mix(c, c * 0.75, smoothstep(0.02, 0.3, way));
		c = mix(c, mix(mud_dark, vec3(0.37, 0.295, 0.2), 0.45 + 0.5 * fine) * (1.0 - 0.45 * wheel), track * 0.92);
		wetness *= 1.0 - track;
	}
	c *= 1.0 - wetness * smoothstep(0.66, 0.8, texture(noise, wpos * 0.03 + 0.83).r) * 0.4;
	if (rock > 0.0) { // in layers that follow the height, so a steep face is not a smear
		float layer = texture(noise, vec2((wpos.x + wpos.y) * 0.014, level * 0.045)).g;
		vec3 stone = mix(vec3(0.1, 0.1, 0.095), vec3(0.36, 0.35, 0.33), clamp(layer * 1.0 + (fine - 0.5) * 0.35 + (mid - 0.5) * 0.3, 0.0, 1.0));
		c = mix(c * shade, stone, rock);
	} else {
		c *= shade;
	}
	float rough = mix(roughness, marsh_roughness, w.z);
	if (w.z > 0.0) {
		float wet = texture(noise, wpos * 0.045 + 0.11).g * 0.75 + mid * 0.25 - (1.0 - w.z) * 0.45; // pools lie in the middle
		float pool = smoothstep(0.47, 0.51, wet);
		float shore = smoothstep(0.38, 0.47, wet) * (1.0 - pool);
		c = mix(c, moss * (0.65 + 0.8 * fine), w.z * (1.0 - pool) * smoothstep(0.35, 0.6, mid) * 0.85);
		c = mix(c, mud_dark * 0.55, shore * 0.8);
		vec3 w = water_dark * (0.8 + 0.6 * big) + moss * 0.35 * smoothstep(0.62, 0.72, fine * 0.5 + mid * 0.5); // duckweed
		c = mix(c, w, pool);
		rough = mix(mix(rough, 0.55, shore), 0.12, pool);
	}
	if (field.z > field.x) {
		vec2 off = max(max(field.xy - wpos, wpos - field.zw), vec2(0.0));
		float beyond = length(off);
		c *= beyond > 0.0 ? mix(0.82, 0.42, smoothstep(0.0, 130.0, beyond)) : 1.0;
	}
	ALBEDO = c;
	ROUGHNESS = rough;
}
