#!/bin/sh
# Plays every clip the owner has not heard yet (assets/sounds/SOURCES.txt says so), its name in the terminal: tools/hear_new.sh [part of a name, or "note 193"]
# q goes on to the next one, Ctrl + C ends it.
cd "$(dirname "$0")/.." || exit 1
grep 'not yet heard by the owner' assets/sounds/SOURCES.txt | grep "generated 2026-12-27\|cut off 2026-12-27\|cut 2026-12-28" | grep -- "${1:-.}" | cut -d' ' -f1 | while read -r n; do
	f=$(find assets/sounds -name "$n" | head -1)
	echo "== ${n%.ogg}"
	ffplay -v error -nodisp -autoexit "$f" < /dev/tty || exit
done
