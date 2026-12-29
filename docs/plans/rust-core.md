# Plan: the men's core in Rust (note 182)

Asked for by the owner on 2026-12-28 and started at his word on 2026-12-29. Built on the branch `rust` (`.claude/worktrees/rust`).

## What costs the time today

Measured on 2026-12-29 with `tools/fps_test.py` (label `gdscript 2026-12-29`, the middle of three runs). Milliseconds are processor time a frame.

| Chip | Battle | fps | Slowest 1 % | Speed | Battle ms | Men drawn ms | All scripts ms | Graphics ms | One step ms |
|---|---|---|---|---|---|---|---|---|---|
| RX 9060 XT, 1440p, High | field 1000 | 78 | 32 | 1.00 | 4.3 | 6.8 | 11.4 | 6.7 | 11.2 |
| RX 9060 XT, 1440p, High | field 2000 | 16 | 9 | 1.01 | 43.3 | 16.4 | 62.6 | 9.7 | 22.4 |
| RX 9060 XT, 1440p, High | field 3000 | 6 | 5 | 0.82 | 124.4 | 25.2 | 158.7 | 11.7 | 31.4 |
| RX 9060 XT, 1440p, High | siege 1500 | 28 | 16 | 1.00 | 19.0 | 13.3 | 33.8 | 7.7 | 17.8 |
| RX 9060 XT, 1440p, High | all troops 2000 | 18 | 8 | 1.00 | 34.4 | 16.0 | 53.2 | 10.5 | 20.7 |
| small chip, 1080p, Low | field 1000 | 52 | 24 | 1.00 | 6.8 | 5.4 | 12.7 | 17.7 | 11.7 |
| small chip, 1080p, Low | field 2000 | 22 | 11 | 1.00 | 30.2 | 11.6 | 43.8 | 26.4 | 22.3 |

How to read it: the battle is worked out 30 times a second (`BattleSim.STEP`), whatever the frame rate. One step with 2000 men takes about 22 ms, so the steps
alone fill two thirds of every second; the pictures share the rest. With 3000 men the steps need more time than there is, and the battle runs in slow motion.

Where a step goes (profile of `--preset=field --size=1`, own time of each function, 2026-12-29):

| Part | Share |
|---|---|
| `BattleSim`: each man's step, thinking, crowding, finding a foe, morale | 88 % |
| `Formations`: places in the ranks | 5 % |
| `SideAI`: the computer's orders | 2 % |
| all else | 5 % |

No single function carries it: `_update` has 30 %, `_crowd_push` 10 %, the next thirty share the rest. Moving only the two or three
worst functions would leave most of the time where it is, and each call between GDScript and Rust costs time too.

## What moves and what stays

| | Lines | Why |
|---|---|---|
| **1. Poses of the men** (`view/unit_renderer.gd`: `sync`, `_pose`, `_advance`, `_write`) | part of 1345 | The same work for every man in every frame, few outside readers, changes no rule |
| **2. The battle itself** (`battle_sim`, `sim_unit`, `sim_side`, `formations`, `combat`, `powers`, `nav_grid`) | about 7350 | 90 % of a step; needed for 2000 men and more |
| Stays: `side_ai`, `battle_setup`, `order_preview`, `game/`, `ui/`, the rest of `view/`, `campaign/` | | Small share of a battle frame; changes most often. Turn times of the campaign were not measured for this plan |
| Stays: `battle_land`, `terrain_shape` | | Built once when a battle starts; the core gets the baked heights and the outlines, and answers each man's questions about them itself |
| Stays: `data/*.gd` | | Balance is changed there, as now. Rust reads the blocks once when a battle starts |

The poses come first although the battle costs more: they are a small, closed piece that shows on real numbers whether Rust brings what we expect, before
the big piece is begun.

## What to expect

An estimate, not a measurement: it takes Rust to be ten times as fast as GDScript for this kind of work and leaves the other scripts and the graphics
card as they are. Task 2 replaces the guess with a measured number.

| Chip | Battle | fps now | after task 2 (poses) | after task 6 (all) | the graphics allow |
|---|---|---|---|---|---|
| RX 9060 XT, 1440p, High | field 1000 | 78 | 150 | 150 | 150 |
| RX 9060 XT, 1440p, High | field 2000 | 16 | 51 | 103 | 103 |
| RX 9060 XT, 1440p, High | field 3000 | 6 | 6 | 64 | 85 |
| RX 9060 XT, 1440p, High | siege 1500 | 28 | 100 | 130 | 130 |
| RX 9060 XT, 1440p, High | all troops 2000 | 18 | 56 | 96 | 96 |
| small chip, 1080p, Low | field 1000 | 52 | 57 | 57 | 57 |
| small chip, 1080p, Low | field 2000 | 22 | 38 | 38 | 38 |

On the small chip the graphics become the limit after the rewrite, so Rust alone cannot lift it above the last column.

### Measured after task 2 (2026-12-29, label `rust poses`)

| Chip | Battle | fps before | fps with the poses in Rust | Men drawn ms, before and after |
|---|---|---|---|---|
| strong | field 1000 | 78 | 110 | 6.8 > 0.8 |
| strong | field 2000 | 16 | 42 | 16.4 > 2.8 |
| strong | field 3000 | 6 | 12 | 25.2 > 5.9 |
| strong | siege 1500 | 28 | 65 | 13.3 > 2.2 |
| strong | all troops 2000 | 18 | 44 | 16.0 > 3.0 |
| weak | field 1000 | 52 | 55 | 5.4 > 1.2 |
| weak | field 2000 | 22 | 33 | 11.6 > 3.8 |

Below the guess of the table above. The poses alone are 7 to 9 times as fast (old and new side by side in ten battles, the same numbers in the buffers), so the
plan stands. In the game the gain is 3 to 9 times, because the hand-over of the men's state to the core is still GDScript; it goes with task 6. The battle's
step is what holds the frame rate down now, above all in the slowest frames: those are the ones in which a step is worked out.

Loads and ends cleanly on the laptop (Mint 22.3, Godot 4.7.2) and in the Windows Godot under Wine (22 drawing tests passed).

On the laptop itself (1920x1080, Low, one run each, on the charger with the battery at about 32 %):

| Battle | fps before | fps with the poses in Rust | Speed of the battle | One step ms |
|---|---|---|---|---|
| field 1000 | 30 | 47 | 1.00 > 1.00 | 20 |
| field 2000 | 6 | 6 | 0.77 > 0.83 | 37 |

With 2000 men a step takes longer than the 33 ms there are for it, so the battle runs in slow motion and only the step in Rust (tasks 3 to 6) can help.

With the step in Rust as far as the men's walking (label `rust step`, 2026-12-29 afternoon, one run each):

| Chip | Battle | fps before the rewrite | fps now | Slowest 1 % |
|---|---|---|---|---|
| RX 9060 XT, 1440p High | field 1000 | 78 | 211 | 32 > 58 |
| | field 2000 | 16 | 95 | 9 > 21 |
| | field 3000 | 6 (slow motion 0.82) | 63 | 5 > 13 |
| | siege 1500 | 28 | 117 | 16 > 34 |
| | all troops 2000 | 18 | 84 | 8 > 18 |
| Small chip of the desktop | field 1000 | 52 | 56 | 24 > 26 |
| | field 2000 | 22 | 38 | 11 > 16 |
| The laptop, 1080p Low | field 1000 | 30 | 62 | 20 > 20 |
| | field 2000 | 6 (slow motion 0.77) | 36 (full speed) | 5 > 12 |

Every stage of 2026-12-29 (one run each; `strong` is the RX 9060 XT at 1440p High, `weak` the small chip, which its own graphics now limit):

| Chip | Battle | before | `rust step` | `rust think` | `rust siege` (now) | Slowest 1 % |
|---|---|---|---|---|---|---|
| strong | field 1000 | 78 | 211 | 229 | 232 | 32 > 58 > 84 > 96 |
| strong | field 2000 | 16 | 95 | 163 | 170 | 9 > 21 > 44 > 52 |
| strong | field 3000 | 6 | 63 | 113 | 128 | 5 > 13 > 28 > 36 |
| strong | siege 1500 | 28 | 117 | 144 | 194 | 16 > 34 > 41 > 56 |
| strong | all troops 2000 | 18 | 84 | 137 | 148 | 8 > 18 > 26 > 43 |
| weak | field 1000 | 52 | 56 | 57 | 57 | 24 > 26 > 36 > 39 |
| weak | field 2000 | 22 | 38 | 39 | 39 | 11 > 16 > 21 > 25 |

The slowest 1 % is what is left to do: single long steps (an order, a decision of the computer, many deaths at once), and the thinking that is still in the script.

For task 3, measured with a small trial: GDScript reads a field of an object held in Rust in about 35 ns, of a script's own object in 21 ns; writing 35 against 12.
So men may be Rust objects with today's field names, and whoever reads all men in every frame gets them as one array.

## Rules for the whole rewrite

- **Same battle, bit for bit.** The old and the new code fight the same battles side by side; after every step `BattleSim.state_hash()`, extended by
  target, morale, facing and ammunition, must be equal. So balance does not change and needs no new judging. To get there: `Vector2` stays 32-bit and
  single numbers 64-bit as in GDScript, chance comes from Godot's own `RandomNumberGenerator` with calls in the same order, dictionaries keep their order of entry, and
  sorting with equal keys gives the same order (28 places sort).
- **One thread for the battle.** Each man sees where the man before him has just stepped; several threads would change the results. The poses do not depend on
  one another and may be split over the cores later, if a measurement asks for it.
- **The same names outside.** `sim.units`, `u.pos`, `sim.sides` and the rest keep their names, so the view, the screens and the 107 test files
  that use them stay as they are wherever possible.
- **No two versions for good.** The old code of a part stays until the new one has passed, then goes in the same commit that switches over. The way back is `git revert`.
- **Playing must not need a Rust compiler.** The finished libraries for Linux and Windows are in the repository (`bin/`), so the steps in `README.md` stay
  the same. Only who changes the core needs Rust.

## Tasks

Each ends with its checks, a commit, `tools/fps_test.py run "<task>"` and `tools/fps_test.py compare`.

- [x] **0. Frame-rate test and the numbers before** (`tools/fps_test.py`, `docs/perf/fps.tsv`).
- [x] **1. Tools.** Install Rust with rustup; crate in `rust/` with godot-rust 0.5 (0.5.6 of November 2026, needs Rust 1.94 or newer, has Godot 4.7);
  `tools/build_rust.sh` writes `bin/libashen.so` and `bin/ashen.dll`; `bin/ashen.gdextension`.
  Done when: a function in Rust answers in the game here, in Windows' build under Wine, and on the laptop. The laptop's Linux Mint has an older C library than this
  computer, so the Linux library must be built for that older one, or it will not load there. Also `cargo test` in `tools/selfcheck.sh`, and a clear message when the library is missing.
- [x] **2. Poses.** `MenView` in Rust holds the state of all men drawn (`Slot`) and fills the buffers of the MultiMeshes (20 numbers a man). As long as the battle is in GDScript, it hands the men's
  state over once a step in one packed array, never man by man.
  Done when: the buffers equal the old ones for whole battles of every faction (old and new side by side in a test), the animation tests and the 21 test files
  that use the renderer pass, and film strips and battle pictures look the same.
  **Then stop and look at the numbers:** if the poses are not at least five times as fast, the plan is wrong and is changed before task 3.
- [ ] **3. Battle, the ground.** Rust classes for a man, a side and a regiment with today's field names; reading of `GameData`; land, terrain, paths (`nav_grid`),
  grids and damage (`combat`). Each piece is tested against the old one on the same questions. Regiments are dictionaries today, read in more than ten files outside the core: how they are
  best shown to GDScript is settled here.
  Done: `nav_grid` (`rust/src/nav.rs`, class `NavGrid`, made with `NavGrid.over(arena)`): 60,000 questions on 24 maps, the same answers as before; all siege, ladder and river tests pass.
  Done: the man and the damage rules (`rust/src/combat.rs`): eleven battles of all six factions the same as on `main`, every man compared once a second; 40 test files pass.
  Done: the regiment, and the side (`rust/src/side.rs`). The same eleven battles again the same; all 107 test files that touch battles pass (the three long ones test by test, 154 tests).
  Done: who stands where (`Crowd`, `rust/src/crowd.rs`): both grids, the nearest foe, who is near, the push of a crowd. 400 lines of the battle gone; the eleven battles the same, 1437 tests
  pass. One quirk is kept on purpose: `foe_cell_within` asks the wall layer the last search used. It may be put right once the step is moved, as a change of rules.
  Done for task 4: whom a man in the ranks fights (`rust/src/target.rs`) and his walking (`rust/src/walk.rs`). `Crowd.advance` goes man by man and stops only where the script must decide
  (`asks`: his thinking, his blow, walls, stairs, flight). The eleven battles the same, 1437 tests pass; a step takes 40 to 57 % less time than on `main` (field 4.6 to 2.2 ms, siege 4.4 to 1.9,
  all troops 6.4 to 3.4; 3000 men 9.9 ms). So the branch may go to `main` after a full self-check. Then the thinking of a plain man in a field battle (`rust/src/think.rs`): ground, speed, reach, shape, target, share of the morale; heroes, engines, runners and every man of a siege
  still ask `BattleSim._think`, which calls the same pieces. The eleven battles the same, 1448 tests pass; field 2.2 to 1.1 ms a step, 3000 men 9.9 to 4.3 ms.
  Then the slots of a marching block and two counts over all men (`rust/src/ranks.rs`): field 1.1 to 1.0 ms, all troops 2.0 to 1.75 ms.
  An old fault found while looking for the stutter: `apply_effect` sorted the list of carriers again for every man, so a war cry over 600 men was one step of 70 ms; now 2 ms.
  Then what the computer counts before it plans (`rust/src/plan.rs`, ten loops over every man): the longest step of a field battle with 1200 men 22 to 14 ms, the slowest 1 % 18 to 10 ms.
  Then ranks and files (`rust/src/block.rs`), the fear of the Dead (`rust/src/fear.rs`) and the counts behind `BattleSim._aim` (`Crowd.tally`): field 0.88 to 0.66 ms a step, all troops 1.55 to 1.21 ms, siege 1.48 to 1.25 ms.
  First piece of task 5 (`rust/src/siege.rs`): men of a siege without an errand at a ladder, a gate or a mark think in Rust, and so do shooters at their place on the wall: siege 1.48 to 0.76 ms a step, defence 1.61 to 0.87 ms.
  Then the men an order goes to (`rust/src/orders.rs`): the slowest 1 % of a field battle's steps 8.0 to 5.6 ms, the longest 12 to 9 ms.
  Measured on 2026-12-29 what is still in GDScript (1200 to 1300 men, both sides played by the computer, ms a step; at 160 frames a second a frame holds a fifth of a step): blows 0.07 to 0.41,
  `_march` 0.17 to 0.30, men on the walls (`_update_up`) and looking for a way (`_seek_way`) 0.2 each in a siege, ladders 0.03, gates and `lay_bands` under 0.01. None gains 0.1 ms a frame: **they stay in GDScript.**
  What shows is the computer's planning once a second (`SideAI.think`, spread over a dozen calls). With 2000 men in the real game at High: a frame takes 6 ms, the one with the planning 17 to 18 ms
  against one computer side (6 ms of it orders and planning, slowest 1 % 60 frames a second), 19 to 23 ms with both sides played by the computer, as `tools/fps_test.py` does (slowest 1 % 51 to 54).
  Taking it out needs the snapshot for `SideAI` (OPT-08, a big rebuild): only if he sees a stutter.
  `rust orders` against `rust siege`, back to back: the same frame rate, slowest 1 % of 2000 men 48 to 53. The laptop could not be reached on 2026-12-29, its numbers are missing.
  Trap: Rust's `atan2` ties the library to a new glibc (2.43); use Godot's `angle_to`. `tools/build_rust.sh` stops at that.
  How the data is shared (settled 2026-12-29 after counting who writes what outside the core):
  - A man is one Rust object, `SimUnit` (`rust/src/unit.rs`), with today's 117 field names as properties; the core works on the fields directly. Texts and lists the damage
    rules need (`cls`, `shape`, `key`, `vs`, `undoes`, `mods`) are also kept as small numbers by their setters. The data blocks are read once (`rust/src/data.rs`); their keys may be
    String or StringName, so they are read with `name_of`, never with `to::<GString>()`.
  - A regiment is one Rust object too, `Band` (`rust/src/band.rs`), with the entries of the old dictionary as properties (`unsafe` is now `hunted`, a reserved word in Rust). Simpler than
    a dictionary made anew on demand, and nobody outside had to change but for the type. Its packed lists (`route`, `offs`, `spots`) are copies when a script reads them:
    change the copy and hand it back, never `band.route.append(..)`.
  - Order of work: man, side, damage (`combat`), then ranks (`formations`), then the step.
- [ ] **4. Battle in the field.** Step, thinking, ranks, orders, morale, blows and shots, spells and powers. Done when `skirmish`, `field`, `mirror`, `crossing`, `last_stand`
  and `roster`, ten seeds each, stay equal in every step.
- [ ] **5. Sieges.** Walls, stairs, ladders, gates, towers, keep, breaches. Done when `siege` and `defence` on village, town and city, ten seeds each, stay equal in every step.
- [ ] **6. Switch over.** The game uses the new core, the old files go, full self-check, a fresh clone started on Linux, the frame-rate test here and on the laptop.
  The code map, `CLAUDE.md` and `README.md` say how the core is built and changed.
- [ ] **7. What is left.** Profile again. Candidates: the other scripts of a frame (heads-up display, sound, missiles), poses over several cores, `Settings.recommended` and
  `SCRIPT_BUDGET_MS` with the new speeds, larger battles as a choice.
  Done: `Settings.recommended` with the new speeds (`docs/decisions.md`, "With the men in Rust"). Profiled again on 2026-12-29: with 2000 men at High the graphics card takes 5.4 ms of a frame, all scripts 1.9
  (the battle 0.6, the poses 1.1, heads-up display, sound and the rest 0.1 to 0.2), on the small chip 25.5 against 6.6. So the other scripts and poses over several cores would gain nothing: left out.
  Open: battles larger than x3.0 (3000 men: 122 frames a second on his card), only if he wants them.

While tasks 3 to 5 run, new battle rules would have to be written twice. Best build open battle notes before task 3 or after task 6; everything else can go on.

## Risks

| Risk | What we do |
|---|---|
| The battles drift apart and nobody finds where | Compare after every step, not at the end: the first step and the first man that differ are printed |
| Reading a man's fields from GDScript gets slower than today | Only the small parts outside read them; measured in task 4, and lists are handed over whole where it shows |
| A mistake in Rust ends the game instead of printing an error | Checks stay on in the builds for tests; the shipped build catches a panic and reports it |
| The libraries make the repository larger with every build | Only built for a merge to `main`, stripped of debug data; size is checked in task 1 |
| A new Godot version | A library built for 4.7 also runs in later 4.x versions (godot-rust's own promise) |

## The frame-rate test

- `tools/fps_test.py run "<name>"`: the same fights with the same seed, camera and settings, once on the graphics card at High (2560x1440), once on the small chip
  at Low (1920x1080, stands in for the laptop). Nothing opens on the desktop. Close other heavy programs first.
- `tools/fps_test.py compare`: before and after side by side, with the gain.
- On the laptop itself the same two commands work; it opens a window there.
- Runs of the same code differ by up to 5 %, on the small chip with 2000 men up to 10 %, so a smaller gain means nothing.
