//! What the core needs of data/game_data.gd, read once when first asked for. Balance is changed there, never here.
use godot::classes::Script;
use godot::prelude::*;
use std::cell::RefCell;
use std::collections::HashMap;

/// A text of the data (a class, a shape, a troop) as a small number, so that comparing two is cheap. 0 is "".
#[derive(Clone, Copy, PartialEq, Eq, Default, Debug)]
pub struct Name(pub u16);

thread_local! {
    static NAMES: RefCell<HashMap<String, Name>> = RefCell::new(HashMap::from([(String::new(), Name(0))]));
    static RULES: &'static Rules = Box::leak(Box::new(Rules::read())); // leaked: Godot's own memory is gone before a thread local's end
}

pub fn name(s: &GString) -> Name {
    NAMES.with_borrow_mut(|all| {
        let next = Name(all.len() as u16);
        *all.entry(s.to_string()).or_insert(next)
    })
}

pub fn rules() -> &'static Rules {
    RULES.with(|r| *r)
}

/// The same for a key or entry of the data: `{ cav = 1.3 }` has a StringName there, `{ "cav": 1.3 }` a String.
pub fn name_of(v: &Variant) -> Name {
    name(&v.stringify())
}

/// A number of a block, whole or not.
pub fn number(v: &Variant) -> f64 {
    if v.get_type() == VariantType::INT { v.to::<i64>() as f64 } else { v.to() }
}

pub fn num(d: &VarDictionary, key: &str, or: f64) -> f64 {
    d.get(key).map_or(or, |v| number(&v))
}

pub fn int(d: &VarDictionary, key: &str, or: i64) -> i64 {
    d.get(key).map_or(or, |v| v.to())
}

pub fn yes(d: &VarDictionary, key: &str) -> bool {
    d.get(key).is_some_and(|v| v.booleanize())
}

pub fn text(d: &VarDictionary, key: &str) -> GString {
    d.get(key).map(|v| v.stringify()).unwrap_or_default()
}

pub fn dict(d: &VarDictionary, key: &str) -> VarDictionary {
    d.get(key).map(|v| v.to()).unwrap_or_default()
}

pub fn list(d: &VarDictionary, key: &str) -> VarArray {
    d.get(key).map(|v| v.to()).unwrap_or_default()
}

fn names(d: &VarDictionary, key: &str) -> Vec<Name> {
    list(d, key).iter_shared().map(|c| name_of(&c)).collect()
}

/// GameData.TERRAIN: what a kind of ground does.
pub struct Terrain {
    pub kind: GString,
    pub mods: VarDictionary,
    pub ground: crate::unit::Ground,
}

/// One value for each name, `or` for a name without one.
pub struct Table<T>(Vec<Option<T>>);

impl<T> Table<T> {
    fn of(d: &VarDictionary, mut read: impl FnMut(&VarDictionary) -> Option<T>) -> Self {
        Self::each(d, |v| read(&v.to()))
    }

    fn each(d: &VarDictionary, mut read: impl FnMut(&Variant) -> Option<T>) -> Self {
        let mut out = Vec::new();
        for (k, v) in d.iter_shared() {
            let i = name_of(&k).0 as usize;
            if out.len() <= i {
                out.resize_with(i + 1, || None);
            }
            out[i] = read(&v);
        }
        Table(out)
    }

    fn entries(d: &VarDictionary, read: impl Fn(&Variant, &VarDictionary) -> T) -> Self {
        let mut out = Table(Vec::new());
        for (k, v) in d.iter_shared() {
            let i = name_of(&k).0 as usize;
            if out.0.len() <= i {
                out.0.resize_with(i + 1, || None);
            }
            out.0[i] = Some(read(&k, &v.to()));
        }
        out
    }

    pub fn get(&self, n: Name) -> Option<&T> {
        self.0.get(n.0 as usize)?.as_ref()
    }
}

/// GameData.SHAPES: what a formation does to the blows of its men and to those they take.
pub struct Shape {
    pub front_only: bool,
    pub ranged_in: f64,
    pub melee_in: f64,
    pub dmg_out: f64,
    pub flank_taken: f64,
    pub charge_out: f64,
    pub charge_taken: f64,
    pub file: f64, // metres between men and between ranks
    pub row: f64,
    pub engage: Option<f64>, // its own MELEE_ENGAGE_R
    pub holds_ranks: bool,
    pub speed: f64,
    pub classes: Vec<Name>, // who can take it
    pub figure: bool, // no files: a wedge
}

pub struct Rules {
    pub units: VarDictionary,
    pub spells: VarDictionary,
    pub effects: VarDictionary,
    pub shapes: Table<Shape>,
    pub line: Shape,
    pub line_name: Name,
    pub cav: Name,
    pub rng: Name,
    pub giant: Name,
    pub brace: Name,
    pub beats: Table<Vec<Name>>,
    pub unit_impact: Table<f64>,
    pub class_impact: Table<f64>,
    pub class_elbow: Table<f64>,
    pub default_morale: f64,
    pub adv: f64,
    pub disadv: f64,
    pub flank_cos: f64,
    pub rear_cos: f64,
    pub flank_dmg: f64,
    pub rear_dmg: f64,
    pub shield_ranged_in: f64,
    pub charge_run: f64,
    pub charge_might: f64,
    pub impact_min: f64,
    pub impact_dmg: f64,
    pub battle_pace: f64,
    pub hp_scale: f64,
    pub dmg_scale: f64,
    pub ranged_reach: f64,
    pub armour_step: f64,
    pub armour_min: f64,
    pub slope_high_dmg: f64,
    pub slope_steep: f64,
    pub slope_drop: f64,
    pub slope_charge: f64,
    pub slot_slack: f64,
    pub second_rank_reach: f64,
    pub melee_engage_r: f64,
    pub giant_engage_r: f64,
    pub giant_r: f64,
    pub melee_join_r: f64,
    pub melee_join_time: f64,
    pub cav_burst_r: f64,
    pub hold_engage: f64,
    pub slot_tolerance: f64,
    pub shooter_melee_reach: f64,
    pub walk_mult: f64,
    pub knock_fade: f64,
    pub rout_speed: f64,
    pub fear_radius: f64,
    pub ladder_r: f64,
    pub class_climbs: Table<()>, // GameData.CLIMB_GROUPS
    pub class_gate: Table<()>, // a besieger's who goes for the standing gate first
    pub unit_fear: Table<f64>,
    pub unit_fearless: Table<()>, // GameData.fear_immune
    pub volley_hits: f64,
    pub salvo_share: f64,
    pub ai_engaged_gap: f64,
    pub ai_round_clear: f64,
    pub ai_flank_margin: f64,
    pub ai_flank_foe_cav: f64,
    pub front: Name, // the places of a class in the line
    pub flank: Name,
    pub back: Name,
    pub class_place: Table<Name>,
    pub class_dps: Table<f64>,
    pub spell_dps: Table<(f64, bool)>, // a spell's `ai_dps`; is it for the mage's own side (BattleSim.OWN_SPELLS)
    pub rank_slack_max: f64,
    pub outnumber_min: f64,
    pub outnumber_ratio: f64,
    pub calm_r: f64,
    pub hero_aura_radius: f64,
    pub slope_uphill: f64,
    pub slope_downhill: f64,
    pub slope_range: f64,
    pub terrain: Table<Terrain>,
    pub open_ground: VarDictionary, // the mods of a man who stands on none
    pub unit_forms: Table<Vec<Name>>, // shapes a troop takes beside those of its class
    pub hero: Name,
    pub class_engage: Table<f64>,
    pub unit_room: Table<Vector2>, // how much wider and deeper a troop stands (`room` of its block, else of its class)
}

impl Rules {
    pub fn place_text(&self, p: Name) -> &'static str {
        if p == self.front {
            "front"
        } else if p == self.flank {
            "flank"
        } else if p == self.back {
            "back"
        } else {
            "other"
        }
    }

    fn read() -> Self {
        let all: VarDictionary = load::<Script>("res://data/game_data.gd").get_script_constant_map().upcast_any_dictionary().to_variant().to();
        let block = |key: &str| all.get(key).unwrap_or_else(|| panic!("GameData.{key} is missing")).to::<VarDictionary>();
        let n = |key: &str| number(&all.get(key).unwrap_or_else(|| panic!("GameData.{key} is missing")));
        let shape = |d: &VarDictionary| Shape {
            front_only: yes(d, "front_only"),
            ranged_in: num(d, "ranged_in", 1.0),
            melee_in: num(d, "melee_in", 1.0),
            dmg_out: num(d, "dmg_out", 1.0),
            flank_taken: num(d, "flank_taken", 1.0),
            charge_out: num(d, "charge_out", 1.0),
            charge_taken: num(d, "charge_taken", 1.0),
            file: num(d, "file", 1.0),
            row: num(d, "row", 1.0),
            engage: d.get("engage").map(|v| number(&v)),
            holds_ranks: yes(d, "holds_ranks"),
            speed: num(d, "speed", 1.0),
            classes: names(d, "classes"),
            figure: d.contains_key("figure"),
        };
        let slope = block("SLOPE");
        let classes = block("CLASSES");
        let impact = |d: &VarDictionary| d.get("impact").map(|v| number(&v));
        Self {
            units: block("UNITS"),
            spells: block("SPELLS"),
            effects: block("EFFECTS"),
            shapes: Table::of(&block("SHAPES"), |d| Some(shape(d))),
            line: shape(&dict(&block("SHAPES"), "line")),
            line_name: name(&"line".into()),
            cav: name(&"cav".into()),
            rng: name(&"rng".into()),
            giant: name(&"giant".into()),
            brace: name(&"brace".into()),
            beats: Table::each(&block("BEATS"), |v| Some(v.to::<VarArray>().iter_shared().map(|c| name_of(&c)).collect())),
            unit_impact: Table::of(&block("UNITS"), impact),
            class_impact: Table::of(&block("CLASSES"), impact),
            class_elbow: Table::of(&block("CLASSES"), |d| d.get("elbow").map(|v| number(&v))),
            default_morale: num(&block("MORALE"), "default", 0.0),
            adv: n("ADV"),
            disadv: n("DISADV"),
            flank_cos: n("FLANK_COS"),
            rear_cos: n("REAR_COS"),
            flank_dmg: n("FLANK_DMG"),
            rear_dmg: n("REAR_DMG"),
            shield_ranged_in: n("SHIELD_RANGED_IN"),
            charge_run: n("CHARGE_RUN"),
            charge_might: n("CHARGE_MIGHT"),
            impact_min: n("IMPACT_MIN"),
            impact_dmg: n("IMPACT_DMG"),
            battle_pace: n("BATTLE_PACE"),
            hp_scale: n("TROOP_HP_SCALE"),
            dmg_scale: n("TROOP_DMG_SCALE"),
            ranged_reach: n("RANGED_REACH"),
            armour_step: n("ARMOUR_STEP"),
            armour_min: n("ARMOUR_MIN_FACTOR"),
            slope_high_dmg: num(&slope, "high_dmg", 0.0),
            slope_steep: num(&slope, "steep", 1.0),
            slope_drop: num(&slope, "drop", 1.0),
            slope_charge: num(&slope, "charge", 0.0),
            slot_slack: n("SLOT_SLACK"),
            second_rank_reach: n("SECOND_RANK_REACH"),
            melee_engage_r: n("MELEE_ENGAGE_R"),
            giant_engage_r: n("GIANT_ENGAGE_R"),
            giant_r: n("GIANT_R"),
            melee_join_r: n("MELEE_JOIN_R"),
            melee_join_time: n("MELEE_JOIN_TIME"),
            cav_burst_r: n("CAV_BURST_R"),
            hold_engage: n("HOLD_ENGAGE"),
            slot_tolerance: n("SLOT_TOLERANCE"),
            shooter_melee_reach: n("SHOOTER_MELEE_REACH"),
            walk_mult: n("WALK_MULT"),
            knock_fade: n("KNOCK_FADE"),
            rank_slack_max: n("RANK_SLACK_MAX"),
            volley_hits: n("VOLLEY_HITS"),
            salvo_share: n("SALVO_SHARE"),
            ai_engaged_gap: n("AI_ENGAGED_GAP"),
            ai_round_clear: n("AI_ROUND_CLEAR"),
            ai_flank_margin: n("AI_FLANK_MARGIN"),
            ai_flank_foe_cav: n("AI_FLANK_FOE_CAV"),
            front: name(&"front".into()),
            flank: name(&"flank".into()),
            back: name(&"back".into()),
            class_place: Table::of(&classes, |d| Some(name(&text(d, "place")))),
            class_dps: Table::each(&block("AI_CLASS_DPS"), |v| Some(number(v))),
            spell_dps: Table::of(&block("SPELLS"), |d| Some((num(d, "ai_dps", 0.0), ["heal", "buff"].contains(&text(d, "kind").to_string().as_str())))),
            ladder_r: n("LADDER_R"),
            class_climbs: Table::of(&classes, |d| yes(d, "climbs").then_some(())),
            class_gate: Table::of(&classes, |d| yes(d, "gate_first").then_some(())),
            fear_radius: n("FEAR_RADIUS"),
            unit_fear: Table::of(&block("UNITS"), |d| Some(num(d, "fear", 0.0))),
            unit_fearless: Table::of(&block("UNITS"), |d| {
                ["undead", "summoned", "engine", "machine"].iter().any(|k| d.get(*k).is_some_and(|v| v.booleanize())).then_some(())
            }),
            rout_speed: num(&block("MORALE"), "rout_speed", 1.0),
            outnumber_min: num(&block("MORALE"), "outnumber_min", 0.0),
            outnumber_ratio: num(&block("MORALE"), "outnumber_ratio", 0.0),
            calm_r: num(&block("MORALE"), "calm_r", 0.0),
            hero_aura_radius: num(&block("MORALE"), "hero_aura_radius", 0.0),
            slope_uphill: num(&slope, "uphill", 0.0),
            slope_downhill: num(&slope, "downhill", 0.0),
            slope_range: num(&slope, "range", 0.0),
            terrain: Table::entries(&block("TERRAIN"), |k, d| Terrain { kind: k.stringify(), mods: d.clone(), ground: crate::unit::Ground::read(d) }),
            open_ground: VarDictionary::new(),
            unit_forms: Table::of(&block("UNITS"), |d| Some(names(d, "forms"))),
            hero: name(&"hero".into()),
            class_engage: Table::of(&block("CLASSES"), |d| d.get("engage").map(|v| number(&v))),
            unit_room: Table::of(&block("UNITS"), |d| d.get("room").or_else(|| dict(&classes, &text(d, "cls").to_string()).get("room")).map(|v| v.to())),
        }
    }
}
