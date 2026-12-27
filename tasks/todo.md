# Warband Survivors - todo

Commands, files and rules: `CLAUDE.md`. Where each document is: `docs/README.md`. The handoffs of phases 0 to 10 are in git
(`git show 08fc173:tasks/todo.md`).

## Handoff (updated after every task; owner says just "continue" in a new session)

- **2026-12-27: every note up to 126 is built and on `main`** (full self-check: 2107 passed, 0 failed) (`docs/plans/notes-round.md`, numbers in `docs/decisions.md`). He playtests next and does not play before. Pushed to GitHub on 2026-12-27 with his yes; the next push needs a new one.
- **2026-12-27, later: note 75 (skeletons for all animals) is built and on `main`.** The self-check passed but for three speed tests that ran while pictures were drawn; alone they pass (3000 men 23.8 ms, `main` 23.7).
- **2026-12-27, evening: notes 127 to 136 and 140 to 142 are built and on `main`** (full self-check: 2116 passed, 4 tests with old prices in them corrected after it and passed). Guns fell men, higher tiers cost
  less, the Coiled Throne are legless snakes in three colourings, the Hunting Cat is a sabre-tooth. 137 to 139 have searched: 33 findings, all corrected since. The owner chose the mix of snake colours.
- **His to decide or judge:** the open mages (rot too strong, ember mend too weak) and the Hollow Host's strength (`docs/decisions.md`, prices).
- **2026-12-27, night: the 33 findings and note 166 are corrected** (branch `hunt-33`; `docs/decisions.md`, "The 33 findings"; tests in `tests/test_findings.gd`).
- **NEXT, in this order:**
  1. **Notes 163 (the Ranger shoots with a bow), 164 (bonuses and weaknesses for heroes), 165 (damage and kills on the result panels).** For 164: `vs` in a hero's block works already (`Combat.hit_multiplier`), `tests/hero_check.gd` measures.
  2. **Music, notes 143 to 156.** A sound of its own for each faction (156, his wishes for all six are there), then the tracks. Four tracks stay: `campaign_music_2`, `_3`, `_throne`, `_dead_2`.
  3. **Sound effects, notes 157 to 162**, with a sound of its own for every creature and machine, shots too (162).
  - He has answered the questions on 151, 156 and 162; the answers stand in the notes. Nothing waits for him.
- **Rules of the round:** only Claude agents; new notes from the chat are written down, not built; every further push to GitHub needs his yes; one full self-check on the merged branch.
- **The desktop crashed at 01:43 on 2026-12-26** because the music tool filled the graphics card (no restart of the computer). Such jobs run through `tools/gpu_guard.sh` now (`docs/tools.md`).
- `docs/tools.md` says how to go on when Blender crashes on the graphics card. His pictures from the project folder lie in `build/owner_images/`.

## Small things still open

- Calculated battles: the losses they predict are further off since heroes count (`docs/decisions.md`, "Heroes and camps"); cause not found.
- From the audit of 2026-12-20, not done: OPT-03 (changes results), OPT-08 (a snapshot for `SideAI`, big rebuild), a click on a foe's banner.
- A dark round patch on the ground under very big single troops (Great Serpent, Temple Ape), harder than any shadow (seen 2026-12-27; `main` had it before).
- Not covered by the searches of 2026-12-27: sieges fought by mouse, the siege screen, most options, the tutorial, saving and loading through the screens, spear and shield wall by mouse, high ground, many campaign turns by hand.
- Seen in November, not checked since: Hexers and other flat shooters can stand in the gate's cells.

## Not judged by anyone yet

Built and tested by Claude, but the owner has not said if it is right. Ask about one when it comes up; he does not work through lists.

- Battle: reserves too strong, fights too short, the 30 % higher bonus, riders getting out of a melee too easily.
- Look: ground and light, sizes of the effects, weather strength, the new shooting animations.
- Sound by ear: battle noise, rain and thunder, the hex.
- Campaign: the computer under fog, length of sieges, camps, wounds, death and stories of heroes, each faction, Hard.
- Frame rate on his card (`tools/perf_game.sh`), with vsync off too; a real gamepad.
