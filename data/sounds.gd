class_name Sounds
## Where each clip and track lies: assets/sounds/ is sorted into folders for people (music/ by screen, campaign and battle, effects/ by what makes the
## sound), the code knows a clip by its name alone. A name exists once in the whole tree.

const DIR := "res://assets/sounds/"

static var _paths := { } # name to path


## The path of clip `key`, "" when there is none.
static func path(key: String) -> String:
	if _paths.is_empty():
		_collect(DIR)
	return _paths.get(key, "")


static func _collect(dir: String) -> void:
	for f in ResourceLoader.list_directory(dir):
		if f.ends_with("/"):
			_collect(dir + f)
		elif f.ends_with(".ogg"):
			_paths[f.get_basename()] = dir + f
