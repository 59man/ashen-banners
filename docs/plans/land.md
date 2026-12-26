# The land (owner notes 73, 68, 70): design and plan

Started 2026-12-26. What he asked for and answered: `docs/notes.md`. Lines marked (owner) are his; the rest are proposals and first numbers, to be tuned
by measuring. **Approved by him on 2026-12-26**, slopes with look and rules, look first.

## Design

**The campaign map has regions.** Each map draws by lot either one main kind of land or a mix (owner), and lays it in large areas instead of the same
small patches everywhere. Roads, towns and fairness between the homes stay as they are: every home has plain ground round it.

| Kind | On the map | In battle |
|---|---|---|
| Plain, hills, marsh | as today | as today, on real slopes |
| Forest | as today | as today |
| Deep forest (new) | cost 2.2, sight -2 | most of the field is wood, with a few clearings |
| Jungle (new, owner) | cost 2.6, an army in it is seen only from the next cell | dense growth, wet ground, short sight lines for shooters |
| Mountains (new, owner) | cannot be entered; passes of cost 2.0 lead through | the pass: a narrow field between two steep sides nobody can climb |

Every pair of towns stays connected; a pass is laid wherever mountains would cut a road. `tests/map_check.gd` counts it over many seeds.

**One height map for a battlefield** (note 68), from the seed and the kind of land: rolling ground, ridges, a valley, a slope on one side. One terrain mesh, and
everything stands on it. The simulation stays flat (`Vector2`) and only looks a height up.

**Rules for slopes**, in place of on or off a hill: uphill up to 15 % slower, downhill up to 10 % faster and a charge up to 15 % stronger, shooters up to 30 % more
range and everyone up to 25 % more damage against a foe below. A present hill's top gives the same as today, so the balance keeps its base.

**One look** (note 70): the same sun, tone mapping, ground colours and trees on both maps, shadows on the campaign map; then thicker grass, stones, worn ground,
mixed woods, fields round towns; then the battlefield shows its place: its road, a town or mountains on the horizon.

## Plan

- [x] 1. One look on both maps, with before and after pictures for him. No rule changes.
- [x] 2. Regions on the campaign map with deep forest, jungle, mountains and passes; the computer's ways and sight; `map-check` over 120 maps.
- [x] 3. The height map of the battlefield: mesh, units, trees, missiles, marks and camera stand on it. Look only, rules as today; frame time before and after.
- [x] 4. The rules for slopes; the computer looks for high ground by height; help texts; balance measured against today.
- [x] 5. A battlefield for each new kind of land; rivers and siege fields on the new ground.
- [x] 6. More detail, and the battlefield matches its place on the map.
- [ ] 7. Campaign balance (the scripted campaigns), full self-check, merge.
