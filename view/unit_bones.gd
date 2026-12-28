class_name UnitBones
extends RefCounted
## The skeletons of the animals (owner note 75): horses, centaurs, hounds, the cat, boars, snakes and spiders. The joints come from
## data/skeletons.json (written by `units.py -- --skeletons`, which also gives every point of a model its two bones); this file poses them, clip by
## clip, and bakes the poses into one texture per skeleton. The vertex shader reads it (view/unit_anim.gdshaderinc, bone_tex), so a whole look stays one
## MultiMesh and no node per animal exists.
##
## Texture: 3 texels a frame (the rows of a 3 x 4 matrix), CLIP_FRAMES + 1 frames; BONES rows a clip id. Clip ids are GameData.ANIM's; the ids of
## men's clips that no animal plays hold what has no clip: CREEP (a turn of the wave or of the spider's steps, read by the ground covered),
## LIMP (the same body dead) and CHEER (the winners' mounts).
##
## Four legs: a pose is a handful of numbers (Q below), the trunk and neck are turned by them, and each leg is solved from the hip to where its hoof
## stands. A hoof on the ground goes back exactly as fast as the body goes on, so it does not skate.

const FILE := "res://data/skeletons.json"
const FRAMES := UnitRenderer.CLIP_FRAMES
const BONES := 32
const CREEP := 0
const LIMP := 1
const CHEER := 2
## How a skeleton moves beside a horse: `stride` = the ground of a loop, `spine` = how far its back bends, `step` = how high the feet go.
const BUILD := {
	horse = { stride = 1.0, spine = 1.0, step = 1.0 },
	centaur = { stride = 1.0, spine = 0.8, step = 1.0 },
	hound = { stride = 0.62, spine = 1.9, step = 0.5 },
	cat = { stride = 0.72, spine = 1.7, step = 0.45 },
	boar = { stride = 0.55, spine = 0.6, step = 0.45 },
}
## The gaits: when each leg comes down (turns of the loop), `down` = the share of the loop a hoof is on the ground, `lift` = metres it rises.
const LEGS := ["fl", "fr", "hl", "hr"]
const GAIT := {
	mount_walk = { at = [0.25, 0.75, 0.0, 0.5], down = 0.60, lift = 0.17 },
	trot = { at = [0.0, 0.5, 0.5, 0.0], down = 0.32, lift = 0.28 },
	gallop = { at = [0.42, 0.56, 0.0, 0.11], down = 0.195, lift = 0.36 },
}
## Poses at points of a clip, eased from one to the next: { number: [[u, value], ...] }. Degrees, + tips the top forward (a head goes down);
## metres for lift and slide; `rear` = the trunk turned up about the hind hips; look and wag turn to the left. A foot: [u, metres forward, up, degrees
## the toe is turned under, share it goes with the chest and not with the ground].
const KEYS := {
	mount_idle = { # it rests a hind leg, looks about, tosses its head, paws, then lowers the head to the grass
		pelvis = [[0.0, 0.0], [0.08, -1.5], [0.3, -1.5], [0.4, 0.0]],
		neck = [[0.0, 0.0], [0.3, 0.0], [0.35, -13.0], [0.4, 9.0], [0.45, -7.0], [0.52, 0.0], [0.62, 4.0], [0.74, 34.0], [0.9, 30.0], [1.0, 0.0]],
		crest = [[0.62, 0.0], [0.76, 14.0], [0.9, 12.0], [1.0, 0.0]],
		head = [[0.3, 0.0], [0.37, -10.0], [0.42, 14.0], [0.5, 0.0], [0.66, 0.0], [0.76, -8.0], [0.81, 2.0], [0.86, -8.0], [1.0, 0.0]],
		look = [[0.05, 0.0], [0.12, 16.0], [0.22, 16.0], [0.29, 0.0]],
		wag = [[0.0, 0.0], [0.05, 24.0], [0.11, -20.0], [0.17, 12.0], [0.23, 0.0], [0.6, 0.0], [0.65, -24.0], [0.71, 18.0], [0.78, 0.0]],
		hl = [[0.02, 0.0, 0.0, 0.0, 0.0], [0.07, 0.04, 0.07, 42.0, 0.0], [0.11, 0.06, 0.0, 38.0, 0.0], [0.3, 0.06, 0.0, 38.0, 0.0], [0.35, 0.02, 0.05, 20.0, 0.0], [0.39, 0.0, 0.0, 0.0, 0.0]],
		fr = [
			[0.5, 0.0, 0.0, 0.0, 0.0], [0.54, 0.24, 0.24, 30.0, 0.0], [0.57, 0.3, 0.02, 0.0, 0.0], [0.61, -0.12, 0.0, 14.0, 0.0], [0.64, 0.24, 0.22, 30.0, 0.0],
			[0.67, 0.3, 0.02, 0.0, 0.0], [0.71, -0.12, 0.0, 14.0, 0.0], [0.75, 0.0, 0.05, 10.0, 0.0], [0.78, 0.0, 0.0, 0.0, 0.0],
		],
	},
	cheer = {
		neck = [[0.0, 0.0], [0.25, -20.0], [0.6, 14.0], [1.0, 0.0]], head = [[0.0, 0.0], [0.3, -16.0], [0.65, 16.0], [1.0, 0.0]], wag = [[0.0, 0.0], [0.3, 22.0], [0.7, -22.0], [1.0, 0.0]],
		chest = [[0.0, 0.0], [0.3, -4.0], [0.65, 0.0]],
		fl = [[0.0, 0.0, 0.0, 0.0, 0.0], [0.22, 0.26, 0.42, 50.0, 0.0], [0.42, 0.0, 0.0, 0.0, 0.0]], fr = [[0.5, 0.0, 0.0, 0.0, 0.0], [0.72, 0.26, 0.36, 50.0, 0.0], [0.92, 0.0, 0.0, 0.0, 0.0]],
	},
	blow = { # the mount under a rider who strikes: it braces and gives with the blow
		slide = [[0.0, 0.0], [0.26, -0.05], [0.48, 0.09], [0.7, 0.05], [1.0, 0.0]], lift = [[0.0, 0.0], [0.26, 0.0], [0.48, -0.04], [1.0, 0.0]], chest = [[0.26, -3.0], [0.48, 4.0], [1.0, 0.0]],
		neck = [[0.0, 0.0], [0.26, -10.0], [0.48, 9.0], [1.0, 0.0]], head = [[0.26, -4.0], [0.5, 8.0], [1.0, 0.0]], wag = [[0.0, 0.0], [0.4, 16.0], [1.0, 0.0]],
		fl = [[0.2, 0.0, 0.0, 0.0, 0.0], [0.36, 0.1, 0.12, 24.0, 0.0], [0.5, 0.15, 0.0, 0.0, 0.0], [0.7, 0.15, 0.0, 0.0, 0.0], [0.85, 0.07, 0.06, 14.0, 0.0], [1.0, 0.0, 0.0, 0.0, 0.0]],
	},
	flinch = {
		slide = [[0.0, 0.0], [0.25, -0.08], [1.0, 0.0]], chest = [[0.25, -5.0], [1.0, 0.0]], neck = [[0.0, 0.0], [0.25, -20.0], [0.6, 6.0], [1.0, 0.0]], head = [[0.25, -12.0], [0.6, 6.0], [1.0, 0.0]],
		look = [[0.0, 0.0], [0.25, -14.0], [1.0, 0.0]], pelvis = [[0.0, 0.0], [0.3, 5.0], [1.0, 0.0]], fl = [[0.0, 0.0, 0.0, 0.0, 0.0], [0.3, 0.1, 0.18, 30.0, 0.0], [0.7, 0.0, 0.0, 0.0, 0.0]],
	},
	rider_rear = { # up on its hind legs, the forelegs strike the air
		rear = [[0.0, 0.0], [0.1, 3.0], [0.38, -38.0], [0.58, -36.0], [0.86, 3.0], [1.0, 0.0]], lift = [[0.0, 0.0], [0.1, -0.05], [0.38, -0.05], [0.58, -0.05], [0.88, -0.05], [1.0, 0.0]],
		slide = [[0.0, 0.0], [0.38, -0.12], [0.58, -0.12], [1.0, 0.0]], pelvis = [[0.0, 0.0], [0.38, 8.0], [0.58, 8.0], [1.0, 0.0]],
		neck = [[0.0, 0.0], [0.38, 14.0], [0.6, 22.0], [1.0, 0.0]], head = [[0.0, 0.0], [0.38, 20.0], [0.6, 26.0], [1.0, 0.0]], wag = [[0.0, 0.0], [0.4, 20.0], [0.7, -14.0], [1.0, 0.0]],
		fl = [[0.05, 0.0, 0.0, 0.0, 0.0], [0.28, 0.1, 0.4, 60.0, 1.0], [0.42, 0.34, 0.42, 10.0, 1.0], [0.58, 0.12, 0.42, 60.0, 1.0], [0.72, 0.2, 0.22, 30.0, 0.8], [0.88, 0.0, 0.0, 0.0, 0.0]],
		fr = [[0.05, 0.0, 0.0, 0.0, 0.0], [0.3, 0.34, 0.45, 10.0, 1.0], [0.44, 0.1, 0.45, 60.0, 1.0], [0.58, 0.34, 0.4, 10.0, 1.0], [0.72, 0.1, 0.22, 40.0, 0.8], [0.9, 0.0, 0.0, 0.0, 0.0]],
	},
	die = { # it goes down on its side (the whole body is tipped by the renderer): the legs fold, the neck is thrown back, then lies long
		pelvis = [[0.0, 0.0], [1.0, -10.0]], chest = [[0.0, 0.0], [1.0, 5.0]], neck = [[0.0, 0.0], [0.35, -24.0], [1.0, 20.0]], crest = [[0.35, -10.0], [1.0, 6.0]], head = [[0.35, -14.0], [1.0, 12.0]],
		droop = [[0.0, 0.0], [1.0, 26.0]],
		fl = [[0.0, 0.0, 0.0, 0.0, 0.0], [0.4, 0.22, 0.38, 70.0, 1.0], [1.0, 0.36, 0.22, 40.0, 1.0]], fr = [[0.0, 0.0, 0.0, 0.0, 0.0], [0.4, 0.1, 0.42, 80.0, 1.0], [1.0, 0.05, 0.38, 80.0, 1.0]],
		hl = [[0.0, 0.0, 0.0, 0.0, 0.0], [0.5, 0.12, 0.2, 40.0, 1.0], [1.0, 0.34, 0.24, 30.0, 1.0]], hr = [[0.0, 0.0, 0.0, 0.0, 0.0], [0.5, -0.1, 0.2, 40.0, 1.0], [1.0, -0.12, 0.12, 40.0, 1.0]],
	},
	strike_horse = { # up on the haunches, down with teeth and hooves
		rear = [[0.0, 0.0], [0.28, -22.0], [0.5, 6.0], [0.66, 3.0], [1.0, 0.0]], slide = [[0.0, 0.0], [0.28, -0.06], [0.5, 0.2], [0.7, 0.14], [1.0, 0.0]], lift = [[0.0, 0.0], [0.5, -0.07], [1.0, 0.0]],
		neck = [[0.0, 0.0], [0.28, -16.0], [0.5, 28.0], [0.66, 20.0], [1.0, 0.0]], head = [[0.0, 0.0], [0.28, 14.0], [0.5, -14.0], [1.0, 0.0]], pelvis = [[0.0, 0.0], [0.28, 7.0], [0.5, -5.0], [1.0, 0.0]],
		fl = [[0.05, 0.0, 0.0, 0.0, 0.0], [0.28, 0.24, 0.36, 60.0, 1.0], [0.5, 0.32, 0.0, 0.0, 0.0], [0.72, 0.32, 0.0, 0.0, 0.0], [0.86, 0.14, 0.08, 10.0, 0.0], [1.0, 0.0, 0.0, 0.0, 0.0]],
		fr = [[0.05, 0.0, 0.0, 0.0, 0.0], [0.28, 0.12, 0.4, 70.0, 1.0], [0.52, 0.18, 0.0, 0.0, 0.0], [0.8, 0.18, 0.0, 0.0, 0.0], [0.9, 0.08, 0.06, 10.0, 0.0], [1.0, 0.0, 0.0, 0.0, 0.0]],
	},
	strike_hound = { # it crouches, springs with open jaws and shakes what it has
		slide = [[0.0, 0.0], [0.25, -0.12], [0.5, 0.34], [0.72, 0.26], [1.0, 0.0]], lift = [[0.0, 0.0], [0.22, -0.09], [0.42, 0.08], [0.55, -0.02], [1.0, 0.0]], rear = [[0.0, 0.0], [0.22, 5.0], [0.42, -20.0], [0.56, 2.0], [1.0, 0.0]],
		neck = [[0.0, 0.0], [0.25, -14.0], [0.5, 24.0], [0.8, 14.0], [1.0, 0.0]], head = [[0.0, 0.0], [0.35, -24.0], [0.5, 6.0], [1.0, 0.0]], look = [[0.5, 0.0], [0.58, 24.0], [0.68, -24.0], [0.78, 16.0], [0.9, 0.0]],
		pelvis = [[0.0, 0.0], [0.25, 12.0], [0.45, -12.0], [1.0, 0.0]], wag = [[0.0, 0.0], [0.4, 20.0], [0.7, -20.0], [1.0, 0.0]],
		fl = [[0.2, 0.0, 0.0, 0.0, 0.0], [0.38, 0.22, 0.2, 20.0, 1.0], [0.52, 0.3, 0.0, 0.0, 0.0], [0.76, 0.3, 0.0, 0.0, 0.0], [0.88, 0.12, 0.06, 10.0, 0.0], [1.0, 0.0, 0.0, 0.0, 0.0]],
		fr = [[0.2, 0.0, 0.0, 0.0, 0.0], [0.38, 0.28, 0.16, 20.0, 1.0], [0.5, 0.36, 0.0, 0.0, 0.0], [0.7, 0.36, 0.0, 0.0, 0.0], [0.84, 0.14, 0.06, 10.0, 0.0], [0.96, 0.0, 0.0, 0.0, 0.0]],
	},
	strike_cat = { # the sabre-tooth (note 142): it sinks back, rears with both forelegs wide, bears its prey down under them and drives the fangs in from above
		slide = [[0.0, 0.0], [0.2, -0.16], [0.42, 0.24], [0.56, 0.36], [0.8, 0.3], [1.0, 0.0]], lift = [[0.0, 0.0], [0.2, -0.1], [0.38, 0.04], [0.56, -0.12], [0.8, -0.1], [1.0, 0.0]],
		rear = [[0.0, 0.0], [0.2, 6.0], [0.4, -34.0], [0.56, 6.0], [0.8, 4.0], [1.0, 0.0]], pelvis = [[0.0, 0.0], [0.2, 12.0], [0.4, 10.0], [0.56, -6.0], [1.0, 0.0]],
		neck = [[0.0, 0.0], [0.2, -8.0], [0.44, -30.0], [0.58, 40.0], [0.8, 34.0], [1.0, 0.0]], head = [[0.0, 0.0], [0.25, -8.0], [0.46, -34.0], [0.58, 26.0], [0.8, 18.0], [1.0, 0.0]],
		look = [[0.6, 0.0], [0.68, 12.0], [0.76, -12.0], [0.86, 0.0]], wag = [[0.0, 0.0], [0.2, 18.0], [0.5, -18.0], [1.0, 0.0]],
		fl = [[0.16, 0.0, 0.0, 0.0, 0.0], [0.38, 0.42, 0.42, -10.0, 1.0], [0.56, 0.4, 0.05, 0.0, 0.0], [0.8, 0.38, 0.04, 0.0, 0.0], [0.9, 0.16, 0.08, 14.0, 0.0], [1.0, 0.0, 0.0, 0.0, 0.0]],
		fr = [[0.16, 0.0, 0.0, 0.0, 0.0], [0.4, 0.46, 0.38, -10.0, 1.0], [0.56, 0.44, 0.05, 0.0, 0.0], [0.78, 0.42, 0.04, 0.0, 0.0], [0.88, 0.18, 0.08, 14.0, 0.0], [0.98, 0.0, 0.0, 0.0, 0.0]],
	},
	strike_boar = { # head low, then the tusks ripped upwards
		slide = [[0.0, 0.0], [0.28, -0.12], [0.5, 0.26], [0.7, 0.18], [1.0, 0.0]], neck = [[0.0, 0.0], [0.28, 24.0], [0.4, 20.0], [0.52, -34.0], [0.68, -22.0], [1.0, 0.0]], lift = [[0.0, 0.0], [0.28, -0.06], [0.52, 0.03], [1.0, 0.0]],
		rear = [[0.0, 0.0], [0.28, 5.0], [0.52, -10.0], [0.7, -4.0], [1.0, 0.0]], look = [[0.28, 0.0], [0.4, -14.0], [0.54, 20.0], [1.0, 0.0]], pelvis = [[0.0, 0.0], [0.28, 6.0], [1.0, 0.0]],
		fl = [[0.24, 0.0, 0.0, 0.0, 0.0], [0.38, 0.12, 0.1, 20.0, 0.0], [0.48, 0.2, 0.0, 0.0, 0.0], [0.72, 0.2, 0.0, 0.0, 0.0], [0.86, 0.1, 0.06, 10.0, 0.0], [1.0, 0.0, 0.0, 0.0, 0.0]],
	},
}
## What the raised neck of the great snake and the body of a spider do in a clip: degrees at the clip's own points as above.
const SERPENT_KEYS := {
	blow = {
		n0 = [[0.0, 0.0], [0.28, -26.0], [0.5, 36.0], [0.64, 30.0], [1.0, 0.0]], n1 = [[0.0, 0.0], [0.28, -16.0], [0.5, 30.0], [0.64, 24.0], [1.0, 0.0]], n2 = [[0.0, 0.0], [0.28, 26.0], [0.5, 10.0], [1.0, 0.0]],
		n3 = [[0.0, 0.0], [0.28, 22.0], [0.44, -40.0], [0.52, -52.0], [0.7, -34.0], [1.0, 0.0]],
	},
	flinch = { n0 = [[0.0, 0.0], [0.25, -14.0], [1.0, 0.0]], n1 = [[0.25, -12.0], [1.0, 0.0]], n2 = [[0.25, 6.0], [1.0, 0.0]], n3 = [[0.25, 16.0], [1.0, 0.0]], look = [[0.0, 0.0], [0.25, 16.0], [1.0, 0.0]] },
	die = { n0 = [[0.0, 0.0], [0.35, -24.0], [1.0, 34.0]], n1 = [[0.0, 0.0], [0.4, -20.0], [1.0, 26.0]], n2 = [[0.0, 0.0], [1.0, 20.0]], n3 = [[0.0, 0.0], [0.4, -20.0], [1.0, 24.0]] },
}
const SPIDER_KEYS := {
	blow = { chest = [[0.0, 0.0], [0.28, -6.0], [0.5, 5.0], [1.0, 0.0]], belly = [[0.0, 0.0], [0.28, -8.0], [0.5, 12.0], [1.0, 0.0]], jaws = [[0.0, 0.0], [0.28, -34.0], [0.5, 22.0], [1.0, 0.0]] },
	flinch = { chest = [[0.0, 0.0], [0.25, -4.0], [1.0, 0.0]], belly = [[0.0, 0.0], [0.25, 10.0], [1.0, 0.0]], jaws = [[0.0, 0.0], [0.25, -20.0], [1.0, 0.0]] },
	die = { belly = [[0.0, 0.0], [1.0, -14.0]], jaws = [[0.0, 0.0], [1.0, 30.0]] },
}

static var _file := { }
static var _textures := { }
static var _scales := { } # mesh to the scale of its model

var name := ""
var sk: Dictionary
var ids := { } # bone name to its number
var at: Array[Vector3] = []
var parent: Array[int] = []


func _init(skeleton: String) -> void:
	if _file.is_empty():
		_file = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	name = skeleton
	sk = _file[skeleton]
	for i in sk.bones.size():
		ids[sk.bones[i]] = i
		at.append(Vector3(sk.at[i][0], sk.at[i][1], sk.at[i][2]))
		if sk.has("parent"):
			parent.append(int(sk.parent[i]))


## The poses of `skeleton` for the shader, baked once a run.
static func texture(skeleton: String) -> ImageTexture:
	if not _textures.has(skeleton):
		_textures[skeleton] = UnitBones.new(skeleton)._bake()
	return _textures[skeleton]


## The ground a loop of `skeleton` covers beside a horse's: by its kind and the scale of its model (which every point of `mesh` carries).
static func pace(skeleton: String, mesh: Mesh) -> float:
	if skeleton == "":
		return 1.0
	if not _scales.has(mesh):
		var tags: Variant = mesh.surface_get_arrays(0)[Mesh.ARRAY_CUSTOM1]
		var scale := 0.0
		for i in range(3, tags.size() if tags != null else 0, 4):
			scale = maxf(scale, tags[i])
		_scales[mesh] = scale if scale > 0.0 else 1.0
	return _scales[mesh] * BUILD.get(skeleton, { }).get("stride", 1.0)


func _bake() -> ImageTexture:
	var data := PackedFloat32Array()
	data.resize((FRAMES + 1) * 3 * GameData.CLIP_PAGE * BONES * 4)
	var clips := clips_of()
	for id: int in clips:
		for f in FRAMES + 1:
			var pose := pose_of(clips[id], f / float(FRAMES))
			for i in pose.size():
				var k := (((id * BONES + i) * (FRAMES + 1) + f) * 3) * 4
				var b := pose[i].basis
				var o := pose[i].origin
				for r in 3:
					data[k] = b.x[r]
					data[k + 1] = b.y[r]
					data[k + 2] = b.z[r]
					data[k + 3] = o[r]
					k += 4
	var img := Image.create_from_data((FRAMES + 1) * 3, GameData.CLIP_PAGE * BONES, false, Image.FORMAT_RGBAF, data.to_byte_array())
	return ImageTexture.create_from_image(img)


## Clip id to the name of what this skeleton does in it.
func clips_of() -> Dictionary:
	var out := { }
	if sk.kind != "quad":
		out[CREEP] = "creep"
		out[LIMP] = "limp"
	if name == "snake":
		return out # the man above has his own clips
	out[CHEER] = "cheer"
	for c: String in GameData.ANIM:
		var a: Dictionary = GameData.ANIM[c]
		if a.rig in ["mount", "rider", "beast"]:
			out[a.id % GameData.CLIP_PAGE] = _motion(c)
	return out


static func _motion(clip: String) -> String:
	if GAIT.has(clip) or clip in ["mount_idle", "rider_rear"]:
		return clip
	if clip == "beast_strike":
		return "strike"
	if clip.ends_with("_die"):
		return "die"
	if clip.ends_with("_flinch"):
		return "flinch"
	return "blow" if ["rider_strike", "rider_thrust", "rider_chop", "rider_cleave"].any(func(b: String) -> bool: return clip.begins_with(b)) else "stand"


## Where every bone is at `u` = 0 to 1 of `motion`, as a move from where the model has it.
func pose_of(motion: String, u: float) -> Array[Transform3D]:
	match sk.kind:
		"quad":
			return _quad(_numbers(motion, u))
		"spider":
			return _spider(motion, u)
	return _chain(motion, u)


static func _key(keys: Array, u: float) -> Array:
	if u <= keys[0][0]:
		return keys[0]
	for i in range(1, keys.size()):
		if u <= keys[i][0]:
			var t := smoothstep(keys[i - 1][0], keys[i][0], u)
			var out := []
			for k in keys[i].size():
				out.append(lerpf(keys[i - 1][k], keys[i][k], t))
			return out
	return keys[-1]


## The numbers of a four-legged pose (see KEYS): angles in radians.
func _numbers(motion: String, u: float) -> Dictionary:
	var q := { lift = 0.0, slide = 0.0, rear = 0.0, pitch = 0.0, pelvis = 0.0, chest = 0.0, neck = 0.0, crest = 0.0, head = 0.0, look = 0.0, wag = 0.0, droop = 0.0, roll = 0.0, rider = 0.0 }
	for leg: String in LEGS:
		q[leg] = [0.0, 0.0, 0.0, 0.0]
	var build: Dictionary = BUILD[name]
	if GAIT.has(motion):
		_gait(q, motion, u, build)
		return q
	if motion == "strike":
		motion = "strike_" + (name if KEYS.has("strike_" + name) else "horse")
	var keys: Dictionary = KEYS.get(motion, { })
	for k: String in keys:
		var v := _key(keys[k], u)
		if k in LEGS:
			var size: float = at[ids.fal].y / 1.02
			q[k] = [v[1] * size, v[2] * size, deg_to_rad(v[3]), v[4]]
		else:
			q[k] = v[1] if k in ["lift", "slide"] else deg_to_rad(v[1])
	if motion in ["mount_idle", "stand"]: # it breathes
		q.chest += 0.008 * sin(TAU * u * 2.0)
		q.neck += 0.02 * sin(TAU * u * 2.0 - 0.8)
	return q


func _gait(q: Dictionary, gait: String, u: float, build: Dictionary) -> void:
	var g: Dictionary = GAIT[gait]
	var stride: float = GameData.ANIM[gait].stride * build.stride
	for i in 4:
		var p := fposmod(u - float(g.at[i]), 1.0)
		var reach: float = stride * g.down # the ground that passes under a hoof while it stands
		var fwd := 0.0
		var up := 0.0
		var toe := 0.0
		if p < g.down:
			var s: float = p / g.down
			fwd = reach * (0.5 - s)
			toe = 0.75 * smoothstep(0.62, 1.0, s) # it rolls off over the toe
		else:
			var s: float = (p - g.down) / (1.0 - g.down)
			var h := (s * s * s - 2.0 * s * s + s) + (s * s * s - s * s) # it still goes back as it leaves the ground, and reaches out before it lands
			fwd = reach * (smoothstep(0.0, 1.0, s) - 0.5 - 0.5 * h)
			up = g.lift * build.step * pow(sin(PI * pow(s, 0.8)), 1.2)
			toe = lerpf(0.75, -0.12, smoothstep(0.45, 0.95, s)) + 0.7 * sin(PI * minf(s * 1.4, 1.0))
		if i < 2: # the hip stands behind the hoof, so a foreleg reaches farther forward than back
			fwd += 0.08 * build.stride
		q[LEGS[i]] = [fwd, up, toe, 0.0]
	var w := TAU * u
	var bend: float = build.spine
	match gait:
		"mount_walk":
			q.lift = -0.035 + 0.012 * cos(2.0 * w)
			q.neck = 0.07 * sin(2.0 * w - 0.6) + 0.05
			q.crest = 0.02 * sin(2.0 * w - 1.1)
			q.head = -0.05 * sin(2.0 * w - 1.3)
			q.roll = 0.022 * sin(w)
			q.wag = 0.12 * sin(w)
		"trot":
			q.lift = -0.02 + 0.05 * sin(2.0 * w - 1.6)
			q.neck = -0.06 + 0.03 * sin(2.0 * w - 2.4)
			q.head = 0.05 + 0.03 * sin(2.0 * w)
			q.wag = 0.08 * sin(w)
			q.droop = -0.35 + 0.08 * sin(2.0 * w - 1.0)
			q.rider = 0.05
		"gallop":
			var c := w - 0.3
			q.lift = -0.06 + 0.05 * sin(w + 2.0)
			q.pitch = 0.035 * sin(w + 0.2)
			q.pelvis = -0.16 * bend * cos(c) # the hind legs reach forward under a rounded back
			q.chest = 0.09 * bend * cos(c)
			q.neck = 0.16 - 0.13 * cos(w - 0.9)
			q.crest = 0.06 - 0.07 * cos(w - 1.3)
			q.head = -0.14 + 0.12 * cos(w - 1.2)
			q.droop = -0.6 + 0.16 * cos(w - 1.2)
			q.wag = 0.06 * sin(w)
			q.rider = 0.10


static func _about(p: Vector3, b: Basis) -> Transform3D:
	return Transform3D(b, p - b * p)


static func _tip(p: Vector3, a: float) -> Transform3D:
	return _about(p, Basis(Vector3.RIGHT, a))


func _quad(q: Dictionary) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	out.resize(at.size())
	var hips := (at[ids.hal] + at[ids.har]) * 0.5
	out[ids.back] = Transform3D(Basis(), Vector3(0, q.lift, q.slide)) * _tip(hips, q.rear) * _about(at[ids.back], Basis(Vector3.RIGHT, q.pitch) * Basis(Vector3.BACK, q.roll))
	out[ids.pelvis] = out[ids.back] * _tip(at[ids.pelvis], q.pelvis)
	out[ids.chest] = out[ids.back] * _tip(at[ids.chest], q.chest)
	for b: String in ["neck", "crest", "head"]:
		var turn := Basis(Vector3.UP, q.look * (0.5 if b == "neck" else 0.4)) * Basis(Vector3.RIGHT, q[b])
		out[ids[b]] = out[parent[ids[b]]] * _about(at[ids[b]], turn)
	var on := out[parent[ids.seat]]
	var tipped := on.basis.get_euler().x
	out[ids.seat] = on * _tip(at[ids.seat], q.rider - tipped * 0.7) # he keeps his seat while the back goes up and down under him
	var k := 0
	while ids.has("tail%d" % k):
		var i: int = ids["tail%d" % k]
		var bend := Basis(Vector3.UP, q.wag * (0.7 + 0.3 * k)) * Basis(Vector3.RIGHT, -q.droop * (1.0 if k == 0 else -0.35))
		out[i] = out[parent[i]] * _about(at[i], bend)
		k += 1
	for leg: String in LEGS:
		_leg(out, leg, q[leg])
	return out


## One leg from its hip to its hoof. `foot`: metres the toe stands forward of and above its place, how far it is turned under, the share it goes with the trunk.
func _leg(out: Array[Transform3D], leg: String, foot: Array) -> void:
	var fore := leg[0] == "f"
	var n := leg[1]
	var trunk := out[ids.chest if fore else ids.pelvis]
	var j: Array[Vector3] = []
	for c: String in ["a", "b", "c", "d"] if fore else ["a", "b", "c", "d", "e"]:
		j.append(at[ids[leg[0] + c + n]])
	var toe0: Vector3 = j[-1]
	var fet0: Vector3 = j[-2]
	var hip := trunk * j[0]
	var push := Vector3(0, foot[1], foot[0])
	var toe := (toe0 + push).lerp(trunk * (toe0 + push), foot[3])
	hip.z += clampf((toe.z - (trunk * toe0).z) * (0.36 if fore else 0.12), -0.27, 0.27) # the shoulder blade slides under the skin
	var fet := toe + Basis(Vector3.RIGHT, foot[2]) * (fet0 - toe0)
	var hock0: Vector3 = j[-3]
	var l1 := j[0].distance_to(hock0)
	var l2 := hock0.distance_to(fet0)
	if not fore: # stifle and hock fold together
		var fold := j[0].distance_to(fet0) - hip.distance_to(fet)
		l1 = clampf(l1 - fold * 0.35, 0.72 * l1, (j[0].distance_to(j[1]) + j[1].distance_to(hock0)) * 0.995)
	var far := (l1 + l2) * 0.997
	if hip.distance_to(fet) > far:
		fet = hip + (fet - hip).normalized() * far
	var hock := _joint(hip, fet, l1, l2, 1.0 if fore else -1.0)
	var bones: Array[int] = []
	for c: String in ["a", "b", "c"] if fore else ["a", "b", "c", "d"]:
		bones.append(ids[leg[0] + c + n])
	var to: Array[Vector3] = [hip, hock, fet]
	if not fore:
		to.insert(1, _joint(hip, hock, j[0].distance_to(j[1]), j[1].distance_to(j[2]), 1.0))
	to.append(toe if fet == toe + Basis(Vector3.RIGHT, foot[2]) * (fet0 - toe0) else fet + Basis(Vector3.RIGHT, foot[2]) * (toe0 - fet0))
	for i in bones.size():
		out[bones[i]] = _along(j[i], j[i + 1], to[i], to[i + 1])


## The middle joint of a limb a to c with halves l1 and l2, in the plane of the walk; side 1 = it points forward.
static func _joint(a: Vector3, c: Vector3, l1: float, l2: float, side: float) -> Vector3:
	var d := Vector2(c.z - a.z, c.y - a.y)
	var dist := clampf(d.length(), absf(l1 - l2) + 0.001, l1 + l2 - 0.0005)
	var dir := d.normalized()
	var x := (l1 * l1 - l2 * l2 + dist * dist) / (2.0 * dist)
	var h := sqrt(maxf(l1 * l1 - x * x, 0.0))
	var out := Vector2(-dir.y, dir.x) * side # to the front of a limb that points down
	return Vector3(a.x, a.y + dir.y * x + out.y * h, a.z + dir.x * x + out.x * h)


## The move that takes the bone a0-b0 to a1-b1 in the plane of the walk.
static func _along(a0: Vector3, b0: Vector3, a1: Vector3, b1: Vector3) -> Transform3D:
	var b := Basis(Vector3.RIGHT, atan2(b1.z - a1.z, b1.y - a1.y) - atan2(b0.z - a0.z, b0.y - a0.y))
	var t := Transform3D(b, a1 - b * a0)
	t.origin.x = 0.0
	return t


## A body that winds: every joint stands where the one before it was, turned along the track (`u` = metres covered / `turn`). The raised neck of
## the great snake goes by the clip.
func _chain(motion: String, u: float) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	var n := 0
	while ids.has("s%d" % n):
		n += 1
	var here := at[0]
	var before := 0.0
	var curl := 0.0
	for i in n:
		var ahead := (at[mini(i + 1, n - 1)] - at[maxi(i - 1, 0)]).normalized()
		if motion == "limp": # it lies on its side, slack and a little curled
			curl += deg_to_rad(5.0 if name == "serpent" else 9.0) * smoothstep(0.0, 4.0, i)
			var b := Basis(Vector3.RIGHT, -curl)
			out.append(Transform3D(b, here - b * at[i]))
			if i < n - 1:
				here += b * (at[i + 1] - at[i])
			continue
		if motion != "creep":
			out.append(Transform3D())
			continue
		var s: float = i * sk.step
		var wave := func(m: float) -> float: return sk.sway * smoothstep(0.0, 1.0, m / (2.0 * sk.ease)) * (1.0 + 0.15 * m / (n * sk.step)) * sin(TAU * (m / sk.turn - u))
		var x: float = wave.call(s)
		if i > 0:
			var bone := at[i] - at[i - 1]
			var side := x - before
			here += bone.normalized() * sqrt(maxf(bone.length_squared() - side * side, 0.0))
		before = x
		var slope: float = (wave.call(s + 0.02) - wave.call(maxf(s - 0.02, 0.0))) / 0.04
		var yaw := Basis(ahead.cross(Vector3.RIGHT).normalized(), -atan(slope))
		out.append(Transform3D(yaw, here + Vector3(x, 0, 0) - yaw * at[i]))
	var keys: Dictionary = SERPENT_KEYS.get("blow" if motion == "strike" else motion, { })
	var look: float = deg_to_rad(_key(keys.look, u)[1]) if keys.has("look") else 0.0
	for k in 4:
		var b := "n%d" % k
		if not ids.has(b):
			break
		var i: int = ids[b]
		var turn: float = deg_to_rad(_key(keys[b], u)[1]) if keys.has(b) else 0.0
		var sway := 0.0
		if keys.is_empty() and motion not in ["creep", "limp"]: # the neck weaves, the head stays level and on its prey
			sway = [0.10, 0.07, -0.06, -0.11][k] * sin(TAU * u - k * 0.5)
			turn += [0.03, 0.03, -0.02, -0.04][k] * sin(TAU * u * 2.0 - k * 0.6)
		var t := _about(at[i], Basis(Vector3.BACK, sway) * Basis(Vector3.UP, look * 0.4) * Basis(Vector3.RIGHT, turn))
		out.append(t if k == 0 else out[i - 1] * t)
	return out


func _spider(motion: String, u: float) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	out.resize(at.size())
	out.fill(Transform3D())
	if motion in ["creep", "limp"]:
		for leg in 8:
			_spider_leg(out, leg, u, motion == "limp")
		return out
	var keys: Dictionary = SPIDER_KEYS.get("blow" if motion in ["strike", "rider_rear"] else motion, { })
	var turn := { chest = 0.0, belly = 0.0, jaws = 0.0 }
	for b: String in keys:
		turn[b] = deg_to_rad(_key(keys[b], u)[1])
	var sway := 0.0
	if GAIT.has(motion):
		turn.belly += 0.03 * sin(TAU * u * 2.0)
		sway = 0.06 * sin(TAU * u)
		turn.jaws += 0.08 * sin(TAU * u * 2.0)
	elif keys.is_empty(): # it breathes and feels about
		turn.belly += 0.035 * sin(TAU * u * 2.0)
		turn.jaws += 0.14 * sin(TAU * u * 3.0) * sin(PI * u)
	out[ids.chest] = _tip(at[ids.chest], turn.chest)
	out[ids.belly] = out[ids.chest] * _about(at[ids.belly], Basis(Vector3.UP, sway) * Basis(Vector3.RIGHT, turn.belly))
	out[ids.jaws] = out[ids.chest] * _tip(at[ids.jaws], turn.jaws)
	out[ids.seat] = out[ids.chest] * _tip(at[ids.seat], -turn.chest * 0.5)
	return out


## Leg `leg`: half the turn on the ground, where it goes back as fast as the body goes on, half in the air; four and four take turns.
func _spider_leg(out: Array[Transform3D], leg: int, u: float, dead: bool) -> void:
	var first := 4 + leg * 3
	var hip := at[first]
	var knee0 := at[first + 1]
	var shin0 := at[first + 2]
	var foot0 := Vector3(sk.feet[leg][0], sk.feet[leg][1], sk.feet[leg][2])
	var q := fposmod(u + 0.5 * sk.group[leg], 1.0)
	var foot := foot0
	if dead:
		foot = hip + Vector3((foot0.x - hip.x) * 0.22, -0.62, (foot0.z - hip.z) * 0.22) # drawn in under it
	elif q < 0.5:
		foot += Vector3(0, sk.lift * sin(TAU * q), sk.step * (smoothstep(0.0, 0.5, q) * 2.0 - 1.0))
	else:
		foot.z += sk.step * (3.0 - 4.0 * q)
	var out0 := Vector3(foot0.x - hip.x, 0, foot0.z - hip.z)
	var out1 := Vector3(foot.x - hip.x, 0, foot.z - hip.z)
	var yaw := Basis(Vector3.UP, out0.signed_angle_to(out1, Vector3.UP))
	var shin := foot + yaw * (shin0 - foot0) * (Vector3(0.35, 1, 0.35) if dead else Vector3.ONE)
	var l1 := hip.distance_to(knee0)
	var l2 := knee0.distance_to(shin0)
	var d := shin - hip
	var dist := clampf(d.length(), absf(l1 - l2) + 0.001, l1 + l2 - 0.001)
	var dir := d.normalized()
	shin = hip + dir * dist
	var x := (l1 * l1 - l2 * l2 + dist * dist) / (2.0 * dist)
	var up := (Vector3.UP - dir * dir.y).normalized()
	var knee := hip + dir * x + up * sqrt(maxf(l1 * l1 - x * x, 0.0))
	var side := yaw * out0.normalized().cross(Vector3.UP)
	var from: Array[Vector3] = [hip, knee0, shin0, foot0]
	var to: Array[Vector3] = [hip, knee, shin, foot]
	for k in 3:
		var b := _frame(to[k + 1] - to[k], side) * _frame(from[k + 1] - from[k], out0.normalized().cross(Vector3.UP)).transposed()
		out[first + k] = Transform3D(b, to[k] - b * from[k])


static func _frame(along: Vector3, side: Vector3) -> Basis:
	var x := along.normalized()
	var y := (side - x * side.dot(x)).normalized()
	return Basis(x, y, x.cross(y))
