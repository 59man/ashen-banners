# Warband Survivors - todo

Commands, files and rules: `CLAUDE.md`. Where each document is: `docs/README.md`. The handoffs of phases 0 to 10 are in git
(`git show 08fc173:tasks/todo.md`).

## Handoff (updated after every task; owner says just "continue" in a new session)

- **2026-12-27: every note up to 126 is built and on `main`** (full self-check: 2107 passed, 0 failed) (`docs/plans/notes-round.md`, numbers in `docs/decisions.md`). He playtests next and does not play before. Pushed to GitHub on 2026-12-28 with his yes, with a new README (install and play on Linux and Windows); the next push needs a new one.
- **2026-12-27, later: note 75 (skeletons for all animals) is built and on `main`.** The self-check passed but for three speed tests that ran while pictures were drawn; alone they pass (3000 men 23.8 ms, `main` 23.7).
- **2026-12-27, evening: notes 127 to 136 and 140 to 142 are built and on `main`** (full self-check: 2116 passed, 4 tests with old prices in them corrected after it and passed). Guns fell men, higher tiers cost
  less, the Coiled Throne are legless snakes in three colourings, the Hunting Cat is a sabre-tooth. 137 to 139 have searched: 33 findings, all corrected since. The owner chose the mix of snake colours.
- **His to decide or judge:** the open mages (rot too strong, ember mend too weak) and the Hollow Host's strength (`docs/decisions.md`, prices).
- **2026-12-27, night: the 33 findings and notes 163 to 166 are built and on `main`** (not pushed; full self-check of the findings: 2131 passed, 0 failed; of 163 to 165: seven test files with old numbers corrected after it and passed; `docs/decisions.md`, "The 33 findings"; tests in `tests/test_findings.gd`).
- **2026-12-27, late: notes 143 to 162 (music and sounds) are built and on `main`** (full self-check with the sounds: 2136 passed, 0 failed; the music files came after it, their test passes). `tools/hear_new.sh` plays what is new.
- **2026-12-27, night: note 167 (speed) is built and on `main`** (`docs/decisions.md`, "Speed"; full self-check 2137 passed, one corrected after it). Stutters a third shorter, the average hardly better: GDScript is the limit. A C++ module for the men would be the next leap; his decision.
- **2026-12-27, late night: notes 168 and 169 (Low for a laptop, recommended settings) are built and on `main`** (full self-check: 2141 passed, 0 failed). Open: a try on the laptop itself; the C++ module for the men, his decision (the scripts are the limit on every computer).
- **The laptop is measured (2026-12-27):** Low 59 / 31 / 8 frames with 460 / 990 / 2000 men (`docs/decisions.md`). He decides about the C++ core now. The test copy lies in `~/warband_test` on the laptop (`ssh casa`, from there `ssh john`; its shell is fish).
- **2026-12-27, night: notes 170 to 174 are built and on `main`** (full self-check: 2150 passed, 0 failed; not pushed), 177 (his save) checked.
- **2026-12-28: note 183 (does harder play better?) is on `main` for battles** (full self-check: 2158 passed, 0 failed; not pushed). The campaign half waits for his answer: how may the computer find the person's towns sooner?
- **2026-12-28: note 176 (side roads, treasures) is built and on `main`** (full self-check: 2160 passed, 0 failed; not pushed).
- **2026-12-28: note 178 (the Lessons sign) is built and on `main`** (full self-check: exit 0; not pushed).
- **2026-12-28: notes 179 (people in the towns) and 184 (serpent riders) are built and on `main`** (full self-check: 2160 passed; one timing test failed at 23.61 ms while pictures were being rendered beside it, limit 23; repeated alone three times 18.6 to 19.9 ms, `main` 19.3 to 19.4 ms; not pushed).
- **2026-12-28: note 175 (the hero panel anew, a 3D hero who shows items, rank and traits) is built for the Humans and on `main`** (full self-check: 2166 passed, 3 failed; two corrected after it and passed, the third a time limit that ran beside
  measurements, alone 234 ms of 300; not pushed).
- **2026-12-28: note 183 (better scouting) is built and on `main`** (full self-check: 2170 passed, 0 failed; not pushed).
- **2026-12-28: notes 189 (the dead climb out of their graves, battle and town), 190 (no error lines at the end) and 191 (the hero's numbers in his panel) are built and on `main`** (full self-check: 2173 passed, 0 failed; not pushed).
- **2026-12-28: notes 183 (bolder Hard), 192 (the Captain rides) and 193 (eight sounds from real recordings) are built** (branch `mounted`, merged to `main` after a passing self-check; not pushed: he has not answered whether to push).
- **2026-12-28: note 175 is complete and on `main`: all 25 heroes show items, rank and marks** (full self-check: 2175 passed, 0 failed; not pushed). `tools/hero_room.sh` shows every one of them.
- **2026-12-28: notes 194 (battle music 2 and 3 without stops) and 195 (`hear_new.sh` remembers) are built** (sound tests passed; pushed). Other tracks have such stops too: `tools/mend_music.py --stops assets/sounds/music/*/*.ogg`; he was told and decides.
- **2026-12-28: notes 196 and 197 are built** (high notes down in every track; Crown 3, Throne campaign 2 and Beasts campaign 1 made anew; sound tests passed; he heard them: "for now all okay"; pushed to GitHub on his word). Pauses in the other tracks go only when he names them.
- **Open notes:** the rest of 157 to 162 wait until he has listened (`tools/hear_new.sh`); 182 (Rust core) later.
- **The rewrite of the men's core in Rust (`docs/plans/rust-core.md`, note 182) is PAUSED since 2026-12-29, evening, at the owner's word; he says when it goes on.**
  - On `main`, not pushed (a push needs his yes): tasks 1 to 3, most of 4, the first piece of 5, up to `0d5ee75c`; full self-check of it: 2171 passed, 0 failed. Frame rates here are in the plan (label `rust siege`).
  - Only on branch `rust` (worktree `.claude/worktrees/rust`): the men an order goes to (`95b0716e`) and README and CLAUDE.md (`4201b897`). Eleven battles the same as `main`, all 1448 battle tests pass, a fresh clone imports and plays a field battle and a siege. **Its full self-check was stopped before it had a result: run it again before the merge.**
  - Next, in this order: (1) full self-check in the worktree; (2) merge to `main`, import; (3) `tools/fps_test.py run "rust orders"` here, then on the laptop (last measured at `rust step`; in a temporary copy, his own copy in `~/Documents/ashen-banners` stays untouched); (4) measure what ladders, walls and gates, `lay_bands` and `_march` cost and move only what gains; the blows (`_use_weapon`, `_hit`) most likely not: by estimate under 0.1 ms a frame; (5) task 7, then the plan is closed: numbers to `docs/decisions.md`, plan deleted.
  - Not checked by anyone: playing the new build, a real Windows computer. The automatic security review of `0d5ee75c` did not complete (service busy).
  - Helper scripts of this work, outside git, in the main checkout's `build/rust_tools/`: `hash.sh <main checkout> <worktree> 6` compares eleven battles second by second, `all.sh` runs all battle tests in parallel (5 min; start it in the worktree), `long.gd` prints the longest steps, `top.py` reads a profile, `ai2.py` times the planning calls, `john.sh` runs a script on the laptop.
- **NEXT:** the music is fine for now (owner, 2026-12-27); he still has to judge the sound effects; what he does not like is remade. No other note is open but the two bits in `docs/notes.md`. Pushed to GitHub on 2026-12-28 with his yes, with a new README (install and play on Linux and Windows); the next push needs a new one.
- **Rules of the round:** only Claude agents; new notes from the chat are written down, not built; every further push to GitHub needs his yes; one full self-check on the merged branch.
- **The desktop crashed at 01:43 on 2026-12-26** because the music tool filled the graphics card (no restart of the computer). Such jobs run through `tools/gpu_guard.sh` now (`docs/tools.md`).
- `docs/tools.md` says how to go on when Blender crashes on the graphics card. His pictures from the project folder lie in `build/owner_images/`.

## Small things still open

- Calculated battles: the losses they predict are further off since heroes count (`docs/decisions.md`, "Heroes and camps"); cause not found.
- From the audit of 2026-12-20, not done: OPT-03 (changes results), OPT-08 (a snapshot for `SideAI`, big rebuild), a click on a foe's banner.
- A dark round patch on the ground under very big single troops (Great Serpent, Temple Ape), harder than any shadow (seen 2026-12-27; `main` had it before).
- Not covered by the searches of 2026-12-27: sieges fought by mouse, the siege screen, most options, the tutorial, saving and loading through the screens, spear and shield wall by mouse, high ground, many campaign turns by hand.
- The scripted town defence (`--preset=defence --seed=1`) runs to the 900 s limit: about 10 riders of the Dead stay outside and never get in, nobody goes out to them (seen 2026-12-27, older than that).
- Seen in November, not checked since: Hexers and other flat shooters can stand in the gate's cells.

## Not judged by anyone yet

Built and tested by Claude, but the owner has not said if it is right. Ask about one when it comes up; he does not work through lists.

- Battle: reserves too strong, fights too short, the 30 % higher bonus, riders getting out of a melee too easily.
- Look: ground and light, sizes of the effects, weather strength, the new shooting animations.
- Sound by ear: battle noise, rain and thunder, the hex.
- Campaign: the computer under fog, length of sieges, camps, wounds, death and stories of heroes, each faction, Hard.
- Frame rate on his card (`tools/fps_test.py`); a real gamepad.
