#!/bin/sh
# Plays every clip the owner has not heard yet (assets/sounds/SOURCES.txt says so), its name in the terminal: tools/hear_new.sh [part of a name, or "note 193"]
# tools/hear_new.sh --music [part of a name, e.g. battle, campaign, throne] plays the music instead.
# What was played to its end or skipped with q is remembered and not played again until its file changes; --again first starts from the beginning.
# q goes on to the next one, Ctrl + C ends it (the clip playing then comes first the next time).
cd "$(dirname "$0")/.." || exit 1
heard=${XDG_STATE_HOME:-$HOME/.local/state}/ashen-banners/heard
mkdir -p "$(dirname "$heard")" && touch "$heard" || exit 1
again=
[ "${1:-}" = --again ] && { again=1; shift; }
if [ "${1:-}" = --music ]; then
	find assets/sounds/music -name '*.ogg' | sort | grep -- "${2:-.}"
else
	grep 'not yet heard by the owner' assets/sounds/SOURCES.txt | grep "generated 2026-12-27\|cut off 2026-12-27\|cut 2026-12-28" | grep -- "${1:-.}" | cut -d' ' -f1 | while read -r n; do
		find assets/sounds -name "$n" | head -1
	done
fi | {
	old=0
	while read -r f; do
		mark="$(cksum < "$f") $(basename "$f" .ogg)"
		[ -z "$again" ] && grep -qxF "$mark" "$heard" && { old=$((old + 1)); continue; }
		echo "== $(basename "$f" .ogg)"
		ffplay -v error -nodisp -autoexit "$f" < /dev/tty || exit
		grep -qxF "$mark" "$heard" || echo "$mark" >> "$heard"
	done
	echo "That was all. $old heard before were left out (--again plays them too)."
}
