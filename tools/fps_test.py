#!/usr/bin/env python3
"""Frame rates of the real game, kept so that a later state can be held against an earlier one.

  tools/fps_test.py run <label>             measure this checkout, add the lines to docs/perf/fps.tsv (about 3 min)
  tools/fps_test.py compare [<old> <new>]   the two side by side (default: the first and the last label of this computer)
  tools/fps_test.py list

Every run fights the same fight: same seed, both sides played by the computer, the same seconds of battle time (not of the
clock), the same camera, fixed settings (his own are not read or changed), no frame cap, no sound. On the owner's desktop the
game runs in a hidden window on a real chip: "strong" is his card at High, "weak" the small chip in the processor at Low.
On any other computer (the laptop) it opens a window: "here", at Low; nothing else should run beside it.
fps is what counts, and speed: under 1.0 the battle cannot keep up and runs in slow motion. sim, view and script say where a frame's processor time goes (ms a frame), step is one step of the battle.
Options of run: --only=<text in the case or the chip>, --repeat=N (the middle run by fps is kept; default 1).
"""
import csv, datetime, os, pathlib, re, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TABLE = ROOT / "docs/perf/fps.tsv"
HOME = ROOT / "build/perf/home"
FIELDS = "label date commit cpu chip case men men_end clock_s speed fps low1_fps step_ms sim_ms view_ms script_ms gpu_ms".split()
# name: preset, size, start and length in seconds of battle time (the thick of the melee)
CASES = {
    "field 1000": ("field", 1, 25, 6),
    "field 2000": ("field", 2, 25, 6),
    "field 3000": ("field", 3, 25, 6),
    "siege 1500": ("siege", 2, 40, 6),
    "all troops 2000": ("roster", 2, 25, 6),
}
SETTINGS = {
    "High": dict(render_scale=1.0, shadows=3, msaa=2, detail=2),  # as Settings.QUALITY; LOW_SHARP
    "Low": dict(render_scale=0.7, shadows=0, msaa=0, detail=0),
}
# chip: size, settings, vulkan id and pci slot for the hidden window, cases (the weak chip cannot carry the big ones)
CHIPS = {
    "strong": ((2560, 1440), "High", "1002:7590", "pci-0000_06_00_0", list(CASES)),
    "weak": ((1920, 1080), "Low", "1002:164e", "pci-0000_12_00_0", ["field 1000", "field 2000"]),
}
HERE = ((1920, 1080), "Low", None, None, ["field 1000", "field 2000"])


def cpu():
    return re.search(r"model name\s*: (.+)", open("/proc/cpuinfo").read())[1].split(" with ")[0].strip()


def measure(chip, setup, case):
    (w, h), quality, vk, pci, _ = setup
    preset, size, start, length = CASES[case]
    home = HOME / chip
    cfg = home / "godot/app_userdata/Ashen Banners/settings.cfg"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    display = dict(window_mode=0, width=w, height=h, vsync="false", max_fps=0, **SETTINGS[quality])
    cfg.write_text("[display]\n\n" + "".join(f"{k}={v}\n" for k, v in display.items()))
    env = dict(os.environ, XDG_DATA_HOME=str(home))
    cmd = ["godot", "--audio-driver", "Dummy", "--path", str(ROOT), "--resolution", f"{w}x{h}", "--", f"--preset={preset}", "--seed=1",
           "--watch", "--vsync=off", f"--size={size}", f"--measure={length}", f"--measure-from={start}"]
    if vk:
        env["DRI_PRIME"] = pci
        cmd = ["gamescope", "--backend", "headless", "--prefer-vk-device", vk, "-W", str(w), "-H", str(h), "--"] + cmd
    out = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=300)
    text = out.stdout + out.stderr
    line = re.search(r"^PERF (men=.*)$", text, re.M)
    if not line or "SCRIPT ERROR" in text or "[panic" in text:
        sys.exit(f"{text[-3000:]}\nno clean result: {chip}, {case}")
    return dict(kv.split("=") for kv in line[1].split())


def run(label, only, repeat):
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    if any(r["label"] == label and r["cpu"] == cpu() for r in rows()) and not only:
        sys.exit(f"'{label}' is there already; take another name")
    commit = git("rev-parse", "--short", "HEAD") + ("+" if git("status", "--porcelain", "--untracked-files=no") else "")
    hidden = shutil.which("gamescope") and "7600X" in cpu()
    for chip, setup in (CHIPS if hidden else {"here": HERE}).items():  # one after the other: side by side they cost each other 10 % (2026-12-29)
        for case in setup[4]:
            if only not in case and only not in chip:
                continue
            got = sorted((measure(chip, setup, case) for _ in range(repeat)), key=lambda m: float(m["fps"]))[repeat // 2]
            row = dict(got, label=label, date=datetime.date.today().isoformat(), commit=commit, cpu=cpu(), chip=chip, case=case)
            new = not TABLE.exists()
            TABLE.parent.mkdir(parents=True, exist_ok=True)
            with TABLE.open("a", newline="") as f:
                out = csv.DictWriter(f, FIELDS, delimiter="\t", lineterminator="\n")
                if new:
                    out.writeheader()
                out.writerow(row)
            print(f"{chip:7}{case:17}" + " ".join(f"{k}={got[k]}" for k in FIELDS if k in got), flush=True)


def rows():
    return list(csv.DictReader(TABLE.open(), delimiter="\t")) if TABLE.exists() else []


def compare(names):
    mine = [r for r in rows() if r["cpu"] == cpu()] or rows()
    labels = list(dict.fromkeys(r["label"] for r in mine))
    old, new = names if len(names) == 2 else (labels[0], labels[-1])
    pick = lambda label: {(r["cpu"], r["chip"], r["case"]): r for r in mine if r["label"] == label}
    a, b = pick(old), pick(new)
    if not a or not b:
        sys.exit(f"no lines for '{old if not a else new}'; there are: {', '.join(labels)}")
    print(f"before: {old}   after: {new}   (ms: processor time a frame)\n")
    print(f"{'chip':7}{'case':17}{'fps':>14}{'gain':>7}{'speed':>14}{'slowest 1%':>14}{'battle ms':>14}{'men ms':>14}{'scripts ms':>14}")
    for key in a:
        if key in b:
            x, y = a[key], b[key]
            two = lambda k: f"{float(x[k]):.0f} > {float(y[k]):.0f}" if "fps" in k else f"{float(x[k]):.2f} > {float(y[k]):.2f}" if k == "speed" else f"{float(x[k]):.1f} > {float(y[k]):.1f}"
            print(f"{key[1]:7}{key[2]:17}{two('fps'):>14}{float(y['fps']) / float(x['fps']):>6.2f}x{two('speed'):>14}{two('low1_fps'):>14}"
                  f"{two('sim_ms'):>14}{two('view_ms'):>14}{two('script_ms'):>14}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    if args[:1] == ["run"] and len(args) == 2:
        run(args[1], opts.get("only", ""), int(opts.get("repeat", 1)))
    elif args[:1] == ["compare"] and len(args) in (1, 3) and rows():
        compare(args[1:])
    elif args == ["list"]:
        for label, commit, date in dict.fromkeys((r["label"], r["commit"], r["date"]) for r in rows()):
            print(label, commit, date)
    else:
        sys.exit(__doc__)
