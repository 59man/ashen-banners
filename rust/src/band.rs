//! A regiment ("band") of a battle: made once at spawn or by a summon cast, never split or merged by an order (BattleSim._new_band).
use crate::data::{Name, name};
use crate::unit::{NOWHERE, SimUnit};
use godot::prelude::*;

#[derive(GodotClass)]
#[class(init, base=RefCounted)]
pub struct Band {
    #[var]
    pub order: i64,
    #[var]
    pub key: GString,
    #[init(val = -1)]
    #[var]
    pub rid: i64,
    #[var]
    pub anchor: Vector2,
    #[var]
    pub facing: Vector2,
    #[var]
    pub goal: Vector2,
    #[var]
    pub goal_facing: Vector2,
    #[var]
    pub point: Vector2,
    #[var]
    pub run: bool,
    /// told to run on every order until told to walk (set_run)
    #[var]
    pub jog: bool,
    #[init(val = 1)]
    #[var]
    pub width: i64,
    /// the files it will stand in where it was sent, taken on arrival (GameData.REFORM_R); 0: it has them
    #[var]
    pub then: i64,
    #[init(val = GString::from("line"))]
    #[var(set = set_shape)]
    pub shape: GString,
    #[init(val = name(&GString::from("line")))]
    pub shape_name: Name, // the same for the core
    #[var]
    pub ranks: Array<i64>,
    #[var]
    pub offs: PackedVector2Array,
    #[var]
    pub pace: f64,
    #[var]
    pub slack: bool,
    #[init(val = true)]
    #[var]
    pub dirty: bool,
    /// it walks, wheels or rides on this step (_march): its men keep pace with their slots (_update)
    #[var]
    pub moves: bool,
    /// its shooters have no shot left (is_dry)
    #[var]
    pub dry: bool,
    /// its shooters and engines fire by themselves (set_free_fire)
    #[init(val = true)]
    #[var]
    pub free: bool,
    #[init(val = NOWHERE)]
    #[var]
    pub via: Vector2,
    /// phase D2 Task 9: the points of a route still to walk after the goal (move_route)
    #[var]
    pub route: PackedVector2Array,
    #[init(val = -1)]
    #[var]
    pub target: i64,
    #[var]
    pub rigid: bool,
    #[init(val = -1)]
    #[var]
    pub mark: i64,
    /// the target its cavalry charge has landed on: the riders break ranks (_brawl_target) ...
    #[init(val = -1)]
    #[var]
    pub burst: i64,
    /// ... and this moves their slots onto the foe's block (_aim)
    #[var]
    pub over: Vector2,
    /// the step until which it breaks off from a melee at most (_break_off); 0: it does not
    #[var]
    pub away: i64,
    /// riders who broke off and were sent to a place: until the next order they fight only who comes to their ranks (_break_off)
    #[var]
    pub stays: bool,
    /// the places in a town its men last asked for, and `spots`, those they got (Formations._off_houses)
    #[var]
    pub spots_of: PackedVector2Array,
    #[var]
    pub spots: PackedVector2Array,
    /// how far all its men can shoot now, found every think cycle under Charge (_shot_reach)
    #[var]
    pub shot: f64,
    /// mounted shooters under Charge who ride away from a foe too near (_kites)
    #[var]
    pub kiting: bool,
    /// the step one of its men last stood in contact with a foe: then the men with no foe come up (_join_target)
    #[init(val = -1)]
    #[var]
    pub melee: i64,
    /// _brawl_target: the step `near` was found at; near: a foe within reach of its block then
    #[init(val = -1)]
    #[var]
    pub near_at: i64,
    #[var]
    pub near: bool,
    /// metres its landed charge still carries it on into the foe (GameData.RIDE_IN, _ride_in, _march)
    #[var]
    pub ride: f64,
    /// melee at contact: the sum of its fighting men's ways to their foes last step (_update); _march halts towards it
    #[var]
    pub fight: Vector2,
    /// morale (phase E Task 5), set by the first man that joins (spawn): max_morale his, men0 the men it started with
    #[var]
    pub morale: f64,
    #[var]
    pub max_morale: f64,
    #[init(val = GString::from("rout"))]
    #[var]
    pub breaks: GString,
    #[var]
    pub state: i64,
    #[var]
    pub men0: i64,
    /// OPT-06: every man spawned into the band, dead ones too (_spread_rout)
    #[var]
    pub men: Array<Gd<SimUnit>>,
    #[var]
    pub rallied: bool,
    /// a ROUTING band: seconds since it broke; after MORALE.rout_time it is SHATTERED
    #[var]
    pub rout_t: f64,
    /// a ROUTING band: seconds with no foe within MORALE.rally_safe of any of its men
    #[var]
    pub calm_t: f64,
    /// what its men's thinks saw since the last _morale_bands: thinks, outnumbered (x fx_morale), not calm, by the hero, unsafe runner
    #[var]
    pub seen: i64,
    #[var]
    pub hard: f64,
    #[var]
    pub hot: bool,
    #[var]
    pub aura: i64,
    #[var]
    pub hunted: bool,
}

#[godot_api]
impl Band {
    #[func]
    fn set_shape(&mut self, v: GString) {
        self.shape_name = name(&v);
        self.shape = v;
    }

    /// A stand-in to lay out an order on without touching the regiment (OrderPreview). It shares `ranks` and `men` with it.
    #[func]
    fn copy(&self) -> Gd<Band> {
        Gd::from_object(Band {
            order: self.order,
            key: self.key.clone(),
            rid: self.rid,
            anchor: self.anchor,
            facing: self.facing,
            goal: self.goal,
            goal_facing: self.goal_facing,
            point: self.point,
            run: self.run,
            jog: self.jog,
            width: self.width,
            then: self.then,
            shape: self.shape.clone(),
            shape_name: self.shape_name,
            ranks: self.ranks.clone(),
            offs: self.offs.clone(),
            pace: self.pace,
            slack: self.slack,
            dirty: self.dirty,
            moves: self.moves,
            dry: self.dry,
            free: self.free,
            via: self.via,
            route: self.route.clone(),
            target: self.target,
            rigid: self.rigid,
            mark: self.mark,
            burst: self.burst,
            over: self.over,
            away: self.away,
            stays: self.stays,
            spots_of: self.spots_of.clone(),
            spots: self.spots.clone(),
            shot: self.shot,
            kiting: self.kiting,
            melee: self.melee,
            near_at: self.near_at,
            near: self.near,
            ride: self.ride,
            fight: self.fight,
            morale: self.morale,
            max_morale: self.max_morale,
            breaks: self.breaks.clone(),
            state: self.state,
            men0: self.men0,
            men: self.men.clone(),
            rallied: self.rallied,
            rout_t: self.rout_t,
            calm_t: self.calm_t,
            seen: self.seen,
            hard: self.hard,
            hot: self.hot,
            aura: self.aura,
            hunted: self.hunted,
        })
    }
}
