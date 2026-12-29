# Warband: roadmap

What is built, what comes next, and how a session runs. The design is `docs/design.md`; the full phase texts of 2026-11-13 are in git
(`git show 08fc173:docs/plan.md`).

## How every session runs

1. Read `CLAUDE.md`, the handoff in `tasks/todo.md`, then `docs/notes.md`.
2. Work of more than a few steps gets a plan in `docs/plans/` first. Before planning a new part, ask the owner the questions whose answers change what is built.
3. Route the work (model-router): the main session plans, briefs and checks; tasks go to the cheapest tier that fits.
4. A task is done when its tests pass and its evidence (command output, a screenshot looked at) is shown. Things nobody could test are
   listed as untested, never described as working.
5. End of session: update `tasks/todo.md`, and this table when a part is finished; delete the plan of what is built (`docs/README.md`).

The owner plays the game properly now that phase 10 is built and says in the chat what he finds; it goes into `docs/notes.md`.

## Status

| Phase | State |
|---|---|
| 0. Foundations: 3D battle on a tested rules engine | built 2026-11-14 |
| 1. Thin slice: the whole loop, rough | built 2026-11-15 |
| 2 and B. Sieges: walls, towers, engines, several turns on the map | built 2026-11-15, reworked 2026-11-17 |
| 3. Battle depth: morale, flanks, formations, rivers | built 2026-11-17 |
| A and C. Owner's fixes and the first UI passes | built 2026-11-18 |
| 4. City depth: places, upkeep, smithy, captains | built 2026-11-21 |
| 6. Map depth: generated maps, computer factions | built 2026-11-26 |
| 7. Roster: tiers, mages, siege troops, four factions' troops | built 2026-11-28 |
| E. Regiments | built 2026-12-06 |
| D. Living map: movement points, fog, heroes, neutral camps | built 2026-12-14; moving men between garrisons was left out |
| 8. Playable factions: the Dead, the Beasts, the Cult | built 2026-12-16 |
| 9. Hero armies: new UI, exchange, wounds, stories, a fourth hero each | built 2026-12-22 |
| 10. Look and sound: effects, animation, weather, terrain, towns, models, music, graphics settings | built 2026-12-22; done once the owner says a battle and his city look and sound right |
| Playtests by three agents, three rounds | fixed 2026-12-23 |
| 5. Research | dropped for now (owner, 2026-11-27) until he brings it back |
| 11. Steam Deck | dropped (owner, 2026-12-21): desktop only |

## Next

In the owner's order (2026-12-23): the town screen (note 12), then the other notes of `docs/notes.md`.

## Possible later, not scheduled

Research, local multiplayer, diplomacy, trade, flying units. See design section 18.

**Rebalance the gold cost of all units, in the campaign and in quick battles** (owner, 2026-12-30, out of note 200: the Undead are too cheap in quick battles). His rule for the quick battle: gold price + the resources the troop costs in the
campaign x a fixed gold price of about 2 or 3 each. Today `ArmyBuilder.price` counts only the gold (`Campaign.unit_value`), so bones (Bone Giant 90 gold and 220 bones: 530 or 750 by his rule) and the coal of guns are free there.
Measure with `tests/army_check.gd` and `tests/price_check.gd`. Scores at equal gold on 2026-12-27, tiers 1, 2 and 3 (0 is even): the Dead +.30, +.45, -.26. Not before he says so.

## Risks, watched all the time

| Risk | What is done about it |
|---|---|
| Frame rate on the desktop | Step timings are part of the self-check; `tools/fps_test.py` measures the real game and compares states |
| The game becomes too big to finish | Every part ends playable |
| Rules drift away from what the screens and the help say | Help text and rules change in the same task; tests name the rule they check |
