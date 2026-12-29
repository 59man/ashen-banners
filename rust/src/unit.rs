//! A man (or an engine, a gate) of a battle: plain numbers that the core works on and the scripts read as properties.
//! Made from his block in GameData.UNITS by `SimUnit.from_data`.
use crate::data::*;
use godot::prelude::*;

pub const NOWHERE: Vector2 = Vector2::new(f32::INFINITY, f32::INFINITY);

/// What the ground he stands on does to him (GameData.TERRAIN, WALL_TOP), as far as the damage rules read it.
#[derive(Clone)]
pub struct Ground {
    pub speed: f64,
    pub cav_speed: f64,
    pub range: f64,
    pub cav_dmg: f64,
    pub cav_in: f64,
    pub ranged_in: f64,
    pub dmg_out: f64,
    pub no_charge: bool,
}

impl Default for Ground {
    fn default() -> Self {
        Self { speed: 1.0, cav_speed: 1.0, range: 1.0, cav_dmg: 1.0, cav_in: 1.0, ranged_in: 1.0, dmg_out: 1.0, no_charge: false }
    }
}

impl Ground {
    pub fn read(v: &VarDictionary) -> Self {
        Self {
            speed: num(v, "speed", 1.0),
            cav_speed: num(v, "cav_speed", 1.0),
            range: num(v, "range", 1.0),
            cav_dmg: num(v, "cav_dmg", 1.0),
            cav_in: num(v, "cav_in", 1.0),
            ranged_in: num(v, "ranged_in", 1.0),
            dmg_out: num(v, "dmg_out", 1.0),
            no_charge: v.contains_key("no_charge"),
        }
    }
}

#[derive(GodotClass)]
#[class(init, base=RefCounted)]
pub struct SimUnit {
    #[var]
    pub id: i64,
    #[var(set = set_key)]
    pub key: GString,
    #[var]
    pub side: i64,
    #[var(set = set_cls)]
    pub cls: GString,
    #[var]
    pub pos: Vector2,
    #[init(val = Vector2::RIGHT)]
    #[var]
    pub facing: Vector2,
    #[var]
    pub hp: f64,
    #[var]
    pub max_hp: f64,
    #[var]
    pub dmg: f64,
    #[var]
    pub reach: f64,
    /// ranged units: a foe inside this (plus its radius) is hit as melee for melee_dmg (BattleSim.hits_melee)
    #[var]
    pub min_reach: f64,
    #[var]
    pub melee_dmg: f64,
    /// a shooter with his blade drawn by order (BattleSim.set_blades): what he is with the bow; { } while he shoots
    #[var]
    pub bow: VarDictionary,
    #[var]
    pub attack_time: f64,
    #[var]
    pub speed: f64,
    #[var]
    pub radius: f64,
    #[init(val = 1.0)]
    #[var]
    pub charge: f64,
    #[var]
    pub ranged: bool,
    /// GameData.UNITS armour plus its side's smithy (BattleSim); GameData.armour_factor
    #[var]
    pub armour: i64,
    #[var]
    pub pierce: i64,
    /// a gun: one ball in so many strikes, with so many times the damage (note 135); `dmg` is the mean
    #[init(val = 1.0)]
    #[var]
    pub lethal: f64,
    /// men behind the one it killed that a ball still flies on into (note 135)
    #[var]
    pub through: i64,
    /// shoots high: may shoot over a wall for GameData.ARC_DMG of its damage
    #[var]
    pub arc: bool,
    /// braced against a charge into its front also while walking (GameData.UNITS brace; Combat.charge_applies)
    #[var]
    pub brace: bool,
    /// arrows into its front do GameData.SHIELD_RANGED_IN of their damage (Combat.hit_multiplier)
    #[var]
    pub shield: bool,
    /// a melee blow hits up to this many foes in all, the target first (GameData.UNITS cleave; BattleSim._hit)
    #[init(val = 1)]
    #[var]
    pub cleave: i64,
    /// shapes whose protection does not count against it (GameData.UNITS undoes; Combat._guard, BattleSim._hit)
    #[var(set = set_undoes)]
    pub undoes: VarArray,
    /// the GameData.EFFECTS key its blow, or a shooter's shot, puts on who lives through it (BattleSim._hit, _splash)
    #[var]
    pub inflicts: GString,
    /// classes a shooter shoots before all others in reach (BattleSim._quarry)
    #[var]
    pub hunts: VarArray,
    /// the share of its full health it gets back from a body it eats (GameData.UNITS feeds; BattleSim._feast)
    #[var]
    pub feeds: f64,
    /// the time it can eat again
    #[var]
    pub fed_until: f64,
    /// woods and marsh do not slow it (GameData.UNITS sure_foot; BattleSim._set_mods)
    #[var]
    pub sure_foot: bool,
    /// { key, count }: men who rise where it falls (BattleSim._die)
    #[var]
    pub remains: VarDictionary,
    /// what its reach was divided by for the fog (BattleSim.apply_weather); a light gives part of it back (EFFECTS clears)
    #[init(val = 1.0)]
    #[var]
    pub fog_k: f64,
    /// GameData.rig_of: a long spear's `vs` giant counts against it
    #[var]
    pub giant: bool,
    /// extra damage multiplier against a class (class key to x); the class counters come on top (Combat.hit_multiplier)
    #[var(set = set_vs)]
    pub vs: VarDictionary,
    /// a mage: its GameData.SPELLS key, cast every attack_time instead of a shot (BattleSim._cast); "" for every other troop
    #[var]
    pub spell: GString,
    /// spell != "", cached for the per-step loops
    #[var]
    pub mage: bool,
    /// called by a summon spell (GameData.UNITS summoned): no loss, no survivor, not fighting for the end of a battle
    #[var]
    pub summoned: bool,
    /// a summoned troop: its caster's id
    #[init(val = -1)]
    #[var]
    pub summoner: i64,
    /// a summoner: its summoned troops alive or on their way (max_alive counts these)
    #[var]
    pub called: i64,
    /// a shooter's shots left (GameData.UNITS ammo; BattleSim._hit counts it down); -1 = no limit; at 0 its reach shrinks to min_reach and it fights as a weak melee man
    #[init(val = -1)]
    #[var]
    pub ammo: i64,
    /// a mounted shooter: under Charge it rides away from a foe closer than this x its reach (GameData.UNITS kite; BattleSim._update)
    #[var]
    pub kite: f64,
    /// a summoner with `uses`: casts left this battle; -1 = no limit
    #[init(val = -1)]
    #[var]
    pub casts_left: i64,
    /// a Zealot-line troop: an ember_mend heal takes its share from it (GameData.SPELLS sacrifice)
    #[var]
    pub martyr: bool,
    /// an engine or a steam cart (GameData.UNITS machine): no morale, no fear, no effects, no healing, never raised
    #[var]
    pub machine: bool,
    /// { barrels, spread }: a shot is a fan of balls (BattleSim._volley)
    #[var]
    pub volley: VarDictionary,
    /// { radius, dmg }: what its end does round it (BattleSim._die)
    #[var]
    pub boiler: VarDictionary,
    /// share of a shot's blow lost at full reach: a pistol seldom hits far off, a hit counts on average (BattleSim._hit)
    #[var]
    pub falloff: f64,
    /// a gun: the weather's powder rule instead of the bows' (BattleSim.apply_weather)
    #[var]
    pub powder: bool,
    /// chance that a shot does not go off, from the weather
    #[var]
    pub misfire: f64,
    /// his regiment fires rank by rank (BattleSim._ranks_turn)
    #[var]
    pub salvo: bool,
    /// degrees a second it can turn; 0 = at once. It shoots only at what it faces
    #[var]
    pub turn: f64,
    /// a giant (GameData.UNITS no_climb): never climbs a ladder, stands on a wall-top or uses a stair door (audit BUG-22)
    #[var]
    pub no_climb: bool,
    /// a siege engine (GameData.UNITS engine): hits only structures, not fighting, no morale, never healed
    #[var]
    pub engine: bool,
    /// x its damage on a structure (GameData.UNITS gate_mult: a sapper's blow on a gate; Combat.hit_multiplier)
    #[init(val = 1.0)]
    #[var]
    pub gate_mult: f64,
    /// arrow damage it takes (GameData.UNITS ranged_in: an engine's roof, a gate's planks; Combat.hit_multiplier)
    #[init(val = 1.0)]
    #[var]
    pub ranged_in: f64,
    /// a shot that bursts: { radius, dmg } hurts every man of either side within radius of the landing point, wall-top men included (BattleSim._splash; the Rock Thrower)
    #[var]
    pub splash: VarDictionary,
    /// a gate: never moves or thinks, not a troop (GameData.UNITS.gate)
    #[var]
    pub structure: bool,
    /// on a wall-top: GameData.WALL_TOP mods; a defender's is in a band of its own (BattleSim._wall_band)
    #[var]
    pub on_wall: bool,
    /// seconds left on the stairs of door `door` (BattleSim._start_stair); 0 when not on them
    #[var]
    pub stair: f64,
    /// where the ride on the stairs ends (the door's top going up, its spot going down); the view lifts him along it
    #[init(val = NOWHERE)]
    #[var]
    pub ride_to: Vector2,
    /// the stair door (BattleSim.doors) the unit heads for or is on; -1 for none
    #[init(val = -1)]
    #[var]
    pub door: i64,
    /// a person's Captain in a door's spot: seconds there (BattleSim._enter_door); negative after a ride until he leaves it
    #[var]
    pub door_wait: f64,
    /// a man on a wall-top waiting at a door foes hold: seconds so far (BattleSim._to_door, STAIR_BLOCK_WAIT)
    #[var]
    pub door_block: f64,
    /// a defender on its way up the stairs: the wall place it takes at the top (BattleSim.wall_order)
    #[init(val = NOWHERE)]
    #[var]
    pub up_to: Vector2,
    /// seconds left on a ladder (a siege attacker climbing, see BattleSim); 0 when not on one
    #[var]
    pub climb: f64,
    /// a siege attacker on its way to this ladder's foot holds one of its places (BattleSim._ladder_for)
    #[init(val = -1)]
    #[var]
    pub ladder: i64,
    /// a siege attacker that came down off the wall-top into the town (BattleSim._go_down)
    #[var]
    pub went_down: bool,
    #[var]
    pub cooldown: f64,
    /// > 0: his shots are gone but not his regiment's: he comes no nearer to the foe than this many metres (BattleSim._waits_at)
    #[var]
    pub waits: f64,
    /// a ranged unit whose shot a wall blocks and that has no other target: walks on towards its target
    #[var]
    pub blocked: bool,
    /// metres moved without stopping
    #[var]
    pub run: f64,
    /// m/s he is thrown back by a cavalry impact, fading (BattleSim._ride_in)
    #[var]
    pub knock: Vector2,
    /// metres moved last step x 30 (set by BattleSim; phase E Ruling 7)
    #[var]
    pub speed_now: f64,
    /// seconds until a charge counts again after the unit's last hit (GameData.CHARGE_REST); counts down
    #[var]
    pub rest: f64,
    #[var]
    pub dead: bool,
    #[var]
    pub target: Option<Gd<SimUnit>>,
    #[var]
    pub slot: Vector2,
    /// SimSide.bands id: its regiment, from spawn to the end; -1 for the hero and structures
    #[init(val = -1)]
    #[var]
    pub band: i64,
    /// phase E: its rank in its band's ranks (0 = the front), -1 while loose (Formations.in_ranks)
    #[init(val = -1)]
    #[var]
    pub rank: i64,
    /// and its file, counted from one end of the rank; -1 while loose
    #[init(val = -1)]
    #[var]
    pub file: i64,
    /// a man in ranks who left his slot to fight a foe near it (BattleSim._rank_target, melee at contact)
    #[var]
    pub brawl: bool,
    /// its band's facing while it stands in ranks, else ZERO (Ruling 6; Combat.arrival_side judges hits by it)
    #[var]
    pub rank_face: Vector2,
    /// a besieger waiting in a ladder column: the ladder (BattleSim._ladder_columns); -1 for none
    #[init(val = -1)]
    #[var]
    pub column: i64,
    /// its place is on the wall-top (BattleSim._wants_wall): a wall order, a post or a halt up there
    #[var]
    pub wall_post: bool,
    /// he was sent at a mark of his own (BattleSim._marked, _aimed); may stay true after it is gone
    #[var]
    pub picked: bool,
    #[var]
    pub terrain: GString,
    #[var(set = set_mods)]
    pub mods: VarDictionary,
    /// metres of ground under it (BattleLand), 0 on a wall
    #[var]
    pub high: f64,
    /// how steeply the ground rises the way it faces, metres per metre (below 0: downhill)
    #[var]
    pub grade: f64,
    /// what its height adds to a shooter's reach (GameData.SLOPE.range)
    #[init(val = 1.0)]
    #[var]
    pub high_range: f64,
    /// its band's formation shape if its class may take it (GameData.SHAPES), set by BattleSim._unit_shape
    #[init(val = GString::from("line"))]
    #[var(set = set_shape)]
    pub shape: GString,
    /// live timed effects (GameData.EFFECTS): key to seconds left, one entry per kind (BattleSim.apply_effect, _fx_step)
    #[var]
    pub fx: VarDictionary,
    /// cached from fx by refresh_fx: x attack time (1 / attack_speed), damage dealt, damage taken, armour added, speed, reach, morale lost
    #[init(val = 1.0)]
    #[var]
    pub fx_attack: f64,
    #[init(val = 1.0)]
    #[var]
    pub fx_dmg: f64,
    #[init(val = 1.0)]
    #[var]
    pub fx_taken: f64,
    #[var]
    pub fx_armour: f64,
    #[init(val = 1.0)]
    #[var]
    pub fx_speed: f64,
    #[init(val = 1.0)]
    #[var]
    pub fx_reach: f64,
    #[init(val = 1.0)]
    #[var]
    pub fx_morale: f64,
    /// x the charge of its first blow
    #[init(val = 1.0)]
    #[var]
    pub fx_charge: f64,
    /// x the harm a spell does to it
    #[init(val = 1.0)]
    #[var]
    pub fx_magic: f64,
    /// hit points a second it loses to fire
    #[var]
    pub fx_burn: f64,
    /// who set it alight, for the tally
    #[init(val = -1)]
    #[var]
    pub lit_by: i64,
    /// the hero who has challenged him (Powers), until duel_until
    #[init(val = -1)]
    #[var]
    pub duel: i64,
    #[var]
    pub duel_until: f64,
    /// x its charge impact (the battle's weather, BattleSim.apply_weather; Combat.impact)
    #[init(val = 1.0)]
    #[var]
    pub impact_k: f64,
    #[var]
    pub survived: i64,
    /// its troop's morale; field battles keep it on the band (BattleSim bands[b].morale, phase E Task 5); 0 = never routs
    #[var]
    pub max_morale: f64,
    /// at 0 morale: "rout" runs, "crumble" fights on and loses hit points (GameData.MORALE.crumble_rate); "never": it has no morale to lose
    #[init(val = GString::from("rout"))]
    #[var]
    pub breaks: GString,
    /// its band crumbles (BattleSim.Morale.CRUMBLING): keeps its order, loses hp until the band's morale is above waver_at
    #[var]
    pub crumbling: bool,
    /// its band broke (BattleSim._break_band): running, no target, takes no order (BattleSim._update); rallies with it or has fled
    #[var]
    pub routed: bool,
    /// reached the arena edge while routed: left the field, dead = true for every loop, a survivor in the result
    #[var]
    pub fled: bool,
    /// where a routed unit runs, set when it thinks
    #[init(val = Vector2::LEFT)]
    #[var]
    pub flee_dir: Vector2,
    /// set when the unit thinks
    #[var]
    pub mode: i64,
    /// seconds left of climbing out of his grave (GameData.RISE_TIME): he stands still and strikes nobody
    #[var]
    pub rise: f64,
    /// phase 8 Part 2: a man raised in this battle (BattleSim._spawn_raised); counted in BattleResult.raised
    #[var]
    pub raised: bool,
    /// His speed and reach on the ground he stands on, with every effect (BattleSim._set_mods, at his think).
    #[var]
    pub pace: f64,
    #[var]
    pub reach_now: f64,
    /// Where he may stand: the arena, or the wall-top he is on.
    #[var]
    pub lo: Vector2,
    #[var]
    pub hi: Vector2,
    /// The crowd's push from his last think.
    #[var]
    pub push: Vector2,
    /// The next corner of his way round walls; Vector2.INF: straight on.
    #[init(val = NOWHERE)]
    #[var]
    pub via: Vector2,
    // the same as the texts and lists above, for the core: kept by their setters
    pub cls_name: Name,
    pub key_name: Name,
    #[init(val = name(&GString::from("line")))]
    pub shape_name: Name,
    pub ground: Ground,
    pub against: Vec<(Name, f64)>, // vs
    pub undone: Vec<Name>,         // undoes
}

#[godot_api]
impl SimUnit {
    #[func]
    fn set_cls(&mut self, v: GString) {
        self.cls_name = name(&v);
        self.cls = v;
    }

    #[func]
    fn set_key(&mut self, v: GString) {
        self.key_name = name(&v);
        self.key = v;
    }

    #[func]
    pub fn set_shape(&mut self, v: GString) {
        self.shape_name = name(&v);
        self.shape = v;
    }

    #[func]
    fn set_mods(&mut self, v: VarDictionary) {
        self.ground = Ground::read(&v);
        self.mods = v;
    }

    #[func]
    fn set_vs(&mut self, v: VarDictionary) {
        self.against = v.iter_shared().map(|(k, x)| (name_of(&k), number(&x))).collect();
        self.vs = v;
    }

    #[func]
    fn set_undoes(&mut self, v: VarArray) {
        self.undone = v.iter_shared().map(|s| name_of(&s)).collect();
        self.undoes = v;
    }

    /// Recomputes the cached multipliers from `fx` (call after it changed).
    #[func]
    fn refresh_fx(&mut self) {
        let live: Vec<VarDictionary> = self.fx.keys_array().iter_shared().map(|k| rules().effects.at(&k).to()).collect();
        let product = |field: &str| live.iter().fold(1.0, |m, e| m * num(e, field, 1.0));
        let sum = |field: &str| live.iter().fold(0.0, |m, e| m + num(e, field, 0.0));
        self.fx_attack = 1.0 / product("attack_speed");
        self.fx_dmg = product("dmg");
        self.fx_taken = product("dmg_taken");
        self.fx_armour = sum("armour");
        self.fx_speed = product("speed");
        self.fx_reach = product("reach") * (1.0 + (self.fog_k - 1.0) * sum("clears").min(1.0));
        self.fx_morale = product("morale_loss");
        self.fx_charge = product("charge");
        self.fx_magic = product("magic");
        self.fx_burn = sum("burn") * rules().dmg_scale;
    }

    #[func]
    fn from_data(key: GString, side: i64, pos: Vector2, id: i64) -> Gd<SimUnit> {
        let r = rules();
        let d: VarDictionary = r.units.get(&key).unwrap_or_else(|| panic!("no troop {key}")).to();
        let dmg_of = |d: &VarDictionary, field: &str| num(d, field, 0.0) * r.dmg_scale;
        let scaled = |field: &str| {
            let block = dict(&d, field);
            if block.is_empty() {
                return block;
            }
            let mut own = block.duplicate_shallow(); // BUG-37: its dmg in battle numbers, like `dmg`
            own.set("dmg", dmg_of(&block, "dmg"));
            own
        };
        let mut made = SimUnit::new_gd();
        let mut u = made.bind_mut();
        u.id = id;
        u.set_key(key.clone());
        u.side = side;
        u.pos = pos;
        u.slot = pos;
        u.set_cls(text(&d, "cls"));
        let hero = u.cls == GString::from("hero");
        u.hp = num(&d, "hp", 0.0) * r.hp_scale; // battle pace scales troops, not structures
        u.max_hp = u.hp;
        u.dmg = dmg_of(&d, "dmg");
        u.reach = num(&d, "reach", 0.0);
        u.min_reach = num(&d, "min_reach", 0.0);
        u.ammo = int(&d, "ammo", -1);
        u.kite = num(&d, "kite", 0.0);
        u.melee_dmg = dmg_of(&d, "melee_dmg");
        u.attack_time = num(&d, "attack_time", 0.0);
        u.speed = num(&d, "speed", 0.0);
        u.radius = num(&d, "radius", 0.0);
        u.charge = num(&d, "charge", 1.0);
        u.ranged = u.reach >= r.ranged_reach && (!hero || d.contains_key("missile")); // a hero's long reach is his blow, not a shot (note 105)
        u.arc = yes(&d, "arc");
        u.brace = yes(&d, "brace");
        u.shield = yes(&d, "shield");
        u.set_vs(dict(&d, "vs"));
        u.giant = if d.contains_key("giant") { yes(&d, "giant") } else { text(&d, "rig") == GString::from("giant") };
        u.cleave = int(&d, "cleave", 1);
        u.set_undoes(list(&d, "undoes"));
        u.inflicts = text(&d, "inflicts");
        u.hunts = list(&d, "hunts");
        u.remains = dict(&d, "remains");
        u.feeds = num(&d, "feeds", 0.0);
        u.sure_foot = yes(&d, "sure_foot");
        u.spell = text(&d, "spell");
        u.mage = !u.spell.is_empty();
        let uses = if u.mage { int(&r.spells.at(&u.spell).to(), "uses", 0) } else { 0 };
        u.casts_left = if uses > 0 { uses } else { -1 };
        u.summoned = yes(&d, "summoned");
        u.martyr = yes(&d, "martyr");
        u.engine = yes(&d, "engine");
        u.machine = if d.contains_key("machine") { yes(&d, "machine") } else { u.engine };
        u.volley = dict(&d, "volley");
        u.turn = num(&d, "turn", 0.0);
        u.falloff = num(&d, "falloff", 0.0);
        u.powder = yes(&d, "powder");
        u.salvo = yes(&d, "salvo");
        u.boiler = scaled("boiler");
        u.splash = scaled("splash");
        u.no_climb = yes(&d, "no_climb");
        u.gate_mult = num(&d, "gate_mult", 1.0);
        u.ranged_in = num(&d, "ranged_in", 1.0);
        u.armour = int(&d, "armour", 0);
        u.pierce = int(&d, "pierce", 0);
        u.through = int(&d, "through", 0);
        u.lethal = num(&d, "lethal", 1.0);
        u.structure = yes(&d, "structure");
        if !u.structure && !hero && !u.machine {
            u.max_morale = num(&d, "morale", r.default_morale);
            if d.contains_key("breaks") {
                u.breaks = text(&d, "breaks");
            }
            if u.breaks == GString::from("never") {
                u.max_morale = 0.0; // nothing shakes them (the Chained Penitents)
            }
        }
        if u.structure {
            let mut mods = VarDictionary::new(); // the damage rules read it like a terrain's (its ranged_in is the field above)
            mods.set("cav_in", num(&d, "cav_in", 1.0));
            u.set_mods(mods);
        }
        drop(u);
        made
    }
}
