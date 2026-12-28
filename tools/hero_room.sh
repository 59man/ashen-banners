#!/bin/sh
# Every hero drawn in pieces, to look at in the game's own hero panel: any rank, item, mark and wound by a click. Drag the hero to turn him, click him for his blow.
cd "$(dirname "$0")/.." || exit 1
godot --headless --path . --import >/dev/null 2>&1
exec godot --path . -s tools/hero_room.gd -- "$@"
