# Warband Survivors - todo

Commands, files and rules: `CLAUDE.md`. Where each document is: `docs/README.md`. The handoffs of phases 0 to 10 are in git
(`git show 08fc173:tasks/todo.md`).

## Handoff (updated after every task; owner says just "continue" in a new session)

- **2026-12-27: every note up to 126 is built and on `main`** (full self-check: 2107 passed, 0 failed) (`docs/plans/notes-round.md`, numbers in `docs/decisions.md`). He playtests next and does not play before. Pushed to GitHub on 2026-12-27 with his yes; the next push needs a new one.
- **2026-12-27, later: note 75 (skeletons for all animals) is built and on `main`.** The self-check passed but for three speed tests that ran while pictures were drawn; alone they pass (3000 men 23.8 ms, `main` 23.7).
- **2026-12-27, evening: notes 127 to 136 and 140 to 142 are built and on `main`** (full self-check: 2116 passed, 4 tests with old prices in them corrected after it and passed). Guns fell men, higher tiers cost
  less, the Coiled Throne are legless snakes in three colourings, the Hunting Cat is a sabre-tooth. 137 to 139 have searched: 33 findings in `docs/hunt-2026-12-27.md`; he wants all of them corrected. The owner chose the mix of snake colours.
- **His to decide or judge:** the open mages (rot too strong, ember mend too weak) and the Hollow Host's strength (`docs/decisions.md`, prices).
- **NEXT, in this order (stopped by the owner on 2026-12-27, "stop evertyhing for now just take notes"; go on when he says so):**
  1. **Finish the 33 findings** ("fix all 33 findings"). Branch `hunt-33`, worktree `.claude/worktrees/gate-click`, everything in one WIP commit there. The code of 31 is written; the list there is not ticked yet. Open:
     - 14 (card pictures, `tools/make_portraits.gd`: Great Serpent tiny, heads of Ghoul, Colossus, Rock Thrower and Bone Giant cut off, mages tiny in the result panel) and 15 (army builder: last card row cut, siege pickers out of view).
     - Failing tests at the stop: `test_help_table` (help page 9 needed scrolling at 800 px height; the traits were shortened and `TILES_OF_THREE` set to 17 after that, not run again); `test_army_builder` `test_the_captain_counts_against_the_cap`
       (the Dead now start with a hero too: expect +2); `test_battle_scene` (its text "His other skills and spells" is now "The other skills and spells"; and the Pause button is not lit after P: look at `set_speed` in `show_deploy` and `_deploy_done`, first test whether the
       battle was still in deployment). `test_battle_scene` may not have run to its end.
     - `fresh` (20) also for newly raised armies (`campaign.gd` near 283). Check that nothing else in the help still says 8 regiments.
     - New regression tests: shooters in rain, foot pulling back, a rallied regiment halts, a mounted band rides as one, no slot inside a house, transfer up to 20, raised and converts up to 20, winner not inside the town, coal, retreat not into a besieged town.
     - Pictures of the changed screens; measure the Hollow Host with 20 regiments; docs (`code-map.md`, `decisions.md`); one full self-check; merge to `main` (his game closed), `--import`; delete the list. Scripts that show the faults: `build/hunt_bugs/`, `build/hunt_play/` (`pull.gd` for 3).
     - Shown already: shooters shoot in rain and fog, foot pulls back 40 m under blows, rallied men stand, riders ride as one, no slot in a house, army stops at 20, converts join up to 20.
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
