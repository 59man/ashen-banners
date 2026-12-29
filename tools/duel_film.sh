#!/usr/bin/env bash
# A moving picture of staged fights (tools/duel_film.gd): build/shots/duels.gif, about 15 s.
#   tools/duel_film.sh [other checkout]    with one, its version stands above as BEFORE and this one below as AFTER
set -euo pipefail
cd "$(dirname "$0")/.."
tmp="$(mktemp -d)"
trap 'rm -r "$tmp"' EXIT
film() { # checkout, folder
	mkdir "$tmp/$2"
	xvfb-run -a -s "-screen 0 1280x720x24" godot --path "$1" --resolution 1280x720 -s "$PWD/tools/duel_film.gd" -- --out="$tmp/$2" 2>&1 | grep -E "SCRIPT ERROR|panic" || true
}
cut="crop=1280:420:0:130"
end="split[c][d];[c]palettegen=max_colors=128[p];[d][p]paletteuse=dither=none"
mkdir -p build/shots
film "$PWD" new &
if [ $# -gt 0 ]; then
	film "$1" old &
	wait
	text="x=12:y=10:fontsize=28:fontcolor=white"
	ffmpeg -nostdin -v error -y -framerate 20 -i "$tmp/old/f_%03d.png" -framerate 20 -i "$tmp/new/f_%03d.png" \
		-filter_complex "[0]$cut,drawtext=text=BEFORE:$text[a];[1]$cut,drawtext=text=AFTER:$text[b];[a][b]vstack,$end" -loop 0 build/shots/duels.gif
else
	wait
	ffmpeg -nostdin -v error -y -framerate 20 -i "$tmp/new/f_%03d.png" -filter_complex "[0]$cut,$end" -loop 0 build/shots/duels.gif
fi
echo "$PWD/build/shots/duels.gif"
