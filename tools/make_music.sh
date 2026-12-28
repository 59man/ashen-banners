#!/bin/bash
# One music track with ACE-Step 1.5 (docs/tools.md): tools/make_music.sh <out key> <seconds> "<caption>" [--loop]
# Writes assets/sounds/music/<battle, campaign or screens, by the key>/<key>.ogg: the take without its stops (ACE-Step writes songs with breaks; tools/mend_music.py joins the music where it fits, note 194),
# -20 LUFS, and with --loop a 3 s crossfade of the tail onto the head so a single track loops. Prints the length, the
# gaps left (silencedetect -45 dB, 0.7 s) and the loudness; look at a spectrogram before keeping it.
# Makes TAKES takes (default 4) and keeps the one tools/listen_music.py finds most fitting (`fits` + `worst`): the same order gave 0.38
# to 0.91; shrill takes and quiet starts lose points (tools/measure_music.py). LYRICS="..." has a choir sing words. Write the caption in whole sentences, as the skill `game-music` says. OUT=<folder> writes elsewhere, to compare first, and keeps every take there as <key>_r0.wav, _r1.wav ...
set -euo pipefail
key=$1; secs=$2; caption=$3; loop=${4:-}
A=~/.local/share/warband-tools/acestep.cpp
cd "$(dirname "$0")/.."
case $key in battle_music*) dir=battle ;; campaign_music*) dir=campaign ;; *) dir=screens ;; esac
OUT=${OUT:-assets/sounds/music/$dir}
mkdir -p "$OUT"
out=$(realpath "$OUT")/$key.ogg
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# One take after the other, each under tools/gpu_guard.sh: six takes in one go need about 19 GB of the card's 16 and took the whole desktop
# down on 2026-12-26. One take peaks at 7.4 GB (ace-lm) and 3.8 GB (ace-synth, --vae-chunk 256: the default tile loses the Vulkan device past 60 s).
for t in $(seq 0 $((${TAKES:-4} - 1))); do
	python3 -c 'import json,os,sys; json.dump({"caption": sys.argv[1], "lyrics": os.environ.get("LYRICS", "[Instrumental]"), "duration": int(sys.argv[2]), "lm_batch_size": 1, "output_format": "wav16"}, open(sys.argv[3], "w"))' "$caption" "$secs" "$tmp/t$t.json"
	tools/gpu_guard.sh 7000 "$A/build/ace-lm" --models "$A/models" --request "$tmp/t$t.json" > "$tmp/lm.log" 2>&1 || { tail -4 "$tmp/lm.log" >&2; exit 1; }
	tools/gpu_guard.sh 4000 "$A/build/ace-synth" --models "$A/models" --vae-chunk 256 --request "$tmp/t${t}0.json" > "$tmp/synth.log" 2>&1 || { tail -4 "$tmp/synth.log" >&2; exit 1; }
	mv "$tmp/t${t}00.wav" "$tmp/r$t.wav"
done
~/.local/share/warband-tools/stable-audio-3/.venv/bin/python tools/listen_music.py "$tmp"/r*.wav 2> "$tmp/listen.log" | tee "$tmp/scores"
~/.local/share/warband-tools/stable-audio-3/.venv/bin/python tools/measure_music.py "$tmp"/r*.wav | tee "$tmp/shrill"
~/.local/share/warband-tools/stable-audio-3/.venv/bin/python tools/mend_music.py --stops "$tmp"/r*.wav | tee "$tmp/stops"
# fits + worst, less what is shrill (`top` over 0.12, twice) and a start far quieter than the rest (over 3 dB, 0.1 a dB, at most 0.3: it is cut off anyway), long silences (`even` over 20 dB, 0.03 a dB), what is clipped (over 8000 samples) and 0.05 for each stop
best=$(cat "$tmp/scores" "$tmp/shrill" "$tmp/stops" | awk '/^STOPS/ { s[$2] -= 0.05 * substr($3, 3) }
	/^LISTEN/ { split($3, a, "="); split($4, b, "="); s[$2] += a[2] + b[2] }
	/^MEASURE/ { for (i = 3; i <= NF; i++) { if ($i ~ /^top=/) t = substr($i, 5); if ($i ~ /^start=/) q = substr($i, 7); if ($i ~ /^even=/) e = substr($i, 6); if ($i ~ /^clip=/) c = substr($i, 6) }; s[$2] -= c > 20000 ? 0.4 : c > 8000 ? 0.2 : 0; if (t > 0.12) s[$2] -= 2 * (t - 0.12); if (q < -3) s[$2] -= q < -6 ? 0.3 : 0.1 * (-3 - q); if (e > 20) s[$2] -= 0.03 * (e - 20) }
	END { for (k in s) if (n == "" || s[k] > m) { m = s[k]; n = k }; print n, m }')
echo "KEPT $best"
[ "$OUT" = "assets/sounds/music/$dir" ] || for f in "$tmp"/r*.wav; do cp "$f" "$OUT/${key}_$(basename "$f")"; done
best=${best% *}
ffmpeg -v error -y -i "$tmp/$best" -af "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-35dB,areverse" "$tmp/s.wav" # no silent start, no silent end
~/.local/share/warband-tools/stable-audio-3/.venv/bin/python tools/mend_music.py "$tmp/s.wav" "$tmp/t.wav" --soft
from=$(~/.local/share/warband-tools/stable-audio-3/.venv/bin/python tools/measure_music.py --start "$tmp/t.wav") # there from the first second, and even (note 154)
ffmpeg -v error -y -ss "$from" -i "$tmp/t.wav" -af "dynaudnorm=f=1500:g=21:m=2,afade=t=in:d=0.5" "$tmp/u.wav" && mv "$tmp/u.wav" "$tmp/t.wav"
L=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$tmp/t.wav" | cut -d. -f1)
if [ "$loop" = "--loop" ]; then
	X=3
	f="[0]atrim=0:${X},asetpts=PTS-STARTPTS,afade=t=in:d=${X}:curve=qsin[h];[0]atrim=$((L - X)):${L},asetpts=PTS-STARTPTS,afade=t=out:d=${X}:curve=qsin[t];[h][t]amix=inputs=2:normalize=0[x];[0]atrim=${X}:$((L - X)),asetpts=PTS-STARTPTS[b];[x][b]concat=n=2:v=0:a=1,"
else
	f="[0]afade=t=in:d=1,afade=t=out:st=$((L - 3)):d=3,"
fi
ffmpeg -v error -y -i "$tmp/t.wav" -filter_complex "${f}loudnorm=I=-20:TP=-1.5:LRA=11,aresample=44100[o]" -map "[o]" -c:a libvorbis -q:a 4 "$out"
len=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$out")
gaps=$(ffmpeg -v info -i "$out" -af silencedetect=n=-45dB:d=0.7 -f null - 2>&1 | grep -c silence_start || true)
lufs=$(ffmpeg -nostats -i "$out" -af ebur128 -f null - 2>&1 | grep -A1 Integrated | tail -1 | awk '{print $2}')
echo "MUSIC key=$key seconds=$len gaps=$gaps lufs=$lufs"
