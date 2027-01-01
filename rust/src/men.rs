//! The men as they are drawn: where each one stands between two steps of the battle, which clip he plays and how far it is, written into
//! the buffers of the MultiMeshes. The nodes, meshes and materials stay with view/unit_renderer.gd, which hands the state of all men
//! over once a step in one array (`FIELDS` numbers a man, see `Row`). View only: nothing here changes a rule.
use crate::ground::Ground;
use godot::classes::MultiMesh;
use godot::prelude::*;
use std::collections::HashMap;
use std::f64::consts::{PI, TAU};

const FLASH_TIME: f64 = 0.1;
const DEATH_TIME: f64 = 1.0; // he tips over for the first part, one who leaves no body sinks for the rest
const DEATH_TIP: f64 = 0.4;
const DEATH_SINK: f64 = 0.6;
const BODY_TINT: i64 = 5; // the tint step of a dead man (team_colour_mm.gdshader)
const WRECK_TILT: f64 = 0.3; // radians: a broken engine leans, it does not lie down
const SINK_TIME: f64 = 0.7; // seconds in which the body of a man who is raised goes into the ground
const SINK_DEEP: f64 = 0.7;
const BODY_NEAR: f32 = 1.6; // metres round the spot where a man is raised: that body gets up
const RING_WIDE: f64 = 1.6; // a selection ring's outer radius, times the man's
const RING_LIFT: f32 = 0.06;
const RING_LAY: i64 = 10; // frames until it is looked up again how the ground leans under a ring
const POINTED: i64 = 1024; // added to a man's blend code while the pointer is on his regiment
const MAX_RATE: f64 = 2.5; // a loop runs at most so many times its normal rate
const STALL: f64 = 0.1; // seconds without a step of the battle after which everyone stands still
const SOUND_LEAD: f64 = 0.1; // seconds a blow's sound starts before it lands
const ANSWER_TIME: f64 = 0.25; // seconds a struck man is busy with his answer before the next blow lands on him or he strikes himself
const RIPOSTE: f64 = 0.15; // and after so many of them he may strike back out of it
const HOLD_TIME: f64 = 0.45; // a blow waits at most so many seconds for its turn, else he only threatens
const TURNS: u8 = 2; // after so many blows only threatened with he strikes whether it is his turn or not
const SHOVE_OUT: f64 = 0.14; // seconds in which a struck man is thrown back, and in which he comes back to his place
const SHOVE_BACK: f64 = 0.8;
const SHOVES: [f64; 3] = [0.35, 0.7, 0.9]; // metres: by a heavy blow, by a giant, a giant by a giant
const THROWS: [f64; 2] = [0.7, 1.2]; // metres a killed man is thrown: ridden down, by a giant
const THROW_UP: f64 = 0.7;
const GIANT_FALL: f64 = 0.55; // a giant falls so much slower
const MORE: usize = 192; // GameData.CLIP_PAGE_MORE: the ids of the men's second page
const PIECE_LIES: f32 = 0.09; // metres from the ground to a head or arm that lies there
const CLOSE_TIME: f64 = 2.5; // seconds after his last blow a shooter keeps his side arm in hand
const ROLL_STEPS: f64 = 128.0; // of a wheel's turn
const CREEP_CODE: usize = 5; // a snake on the men's rig has its creep where others have what is cut off them (1 to 4), from here on
const CREEP_STEPS: usize = 27; // 2 + 4 x (5 + 26) + 1 is the last number that fits
const AIM_WAIT: f64 = 0.3; // seconds a shooter keeps his bow drawn when the shot does not come
const FADE_TIME: f64 = 0.12; // seconds one clip takes to go over into the next
const STANCE_TIME: f64 = 0.5; // and a man into or out of his stance in a wall
const STANCE_LAG: f64 = 0.4; // the last man follows the order so many seconds after the first
const STRIDE: usize = 20; // 12 floats of transform, 4 of colour (always white), 4 of INSTANCE_CUSTOM
const NONE: usize = usize::MAX;

/// Numbers a man in the array of a step, in this order: id, flags, x, y, facing x, facing y, climb, stair, ride to x, y,
/// shape (0 = none, else 1 + its place in GameData.STANCES), rank, cooldown, reach, min reach, target x, y, radius.
const FIELDS: usize = 18;
const DEAD: i64 = 1;
const FLED: i64 = 2;
const ROUTED: i64 = 4;
const BRAWL: i64 = 8;
const ON_WALL: i64 = 16;
const TARGET: i64 = 32; // he has one, and it lives
const NO_AMMO: i64 = 64;
const CLOSE: i64 = 128; // a shooter who fights hand to hand
const RIDES: i64 = 256; // `ride to` holds a place

struct Row<'a>(&'a [f64]);

impl Row<'_> {
    fn id(&self) -> i64 {
        self.0[0] as i64
    }
    fn is(&self, flag: i64) -> bool {
        self.0[1] as i64 & flag != 0
    }
    fn num(&self, k: usize) -> f64 {
        self.0[k]
    }
    fn at(&self, k: usize) -> Vector2 {
        Vector2::new(self.0[k] as f32, self.0[k + 1] as f32)
    }
    fn yaw(&self) -> f64 {
        self.num(4).atan2(self.num(5))
    }
}

/// What the timing of a clip needs of its block in GameData.ANIM. A clip is known by its id here, 0 = none.
#[derive(Default, Clone)]
struct Clip {
    name: GString,
    length: f64,
    looped: bool,
    stride: f64,
    rest: bool,
    hold: bool,
    land: Option<f64>,
    fells: usize,       // how the man falls whom this blow kills
    falls: Option<f64>, // a fall: which way, in radians from straight back
    tip: Option<(f64, f64)>,
    then: usize,
    alts: Vec<usize>,
}

impl Clip {
    /// Seconds until a blow strikes home.
    fn reach(&self) -> f64 {
        self.land.unwrap_or(0.5) * self.length
    }
}

/// The clips of one man's rig by what they are for (0 = his rig has none).
#[derive(Default, Clone)]
struct Kit {
    shot: usize,  // his own blow or shot
    near: usize,  // the blow of a man who has something else for afar
    melee: bool,  // `shot` is a blow, so he uses it hand to hand too
    strike: usize,
    aim: usize,
    guarded: usize, // struck by a shot: block with a shield, else flinch
    flinch: usize,
    defence: usize, // against a blow from the front: block, parry or dodge
    stagger: usize, // under a heavy one
    duck: usize,    // under a giant's
    rebound: usize, // his own blow was stopped
    to_giant: usize, // his blow at a giant, and a giant's at a man
    to_man: usize,
    heavy: bool,
    finish: usize, // the blow that kills
    thrown: usize, // his falls: thrown off his feet, without his head
    headless: usize,
    cuts: bool, // a sword or an axe
    neck: bool,
    cast: usize,
    throw: usize,
    switch: usize,
    die: usize,
    stances: Vec<usize>, // per shape and rank (two each) [loop, blow]
}

#[derive(Default, Clone, Copy, PartialEq)]
enum Rig {
    #[default]
    None,
    Man,
    Rider,
    Beast,
    Giant,
    Engine,
}

impl Rig {
    fn named(name: &str) -> Self {
        match name {
            "man" => Rig::Man,
            "rider" => Rig::Rider,
            "beast" => Rig::Beast,
            "giant" => Rig::Giant,
            "engine" => Rig::Engine,
            _ => Rig::None,
        }
    }

    /// Metres: half the thickness of what lies there.
    fn lift(self) -> f64 {
        match self {
            Rig::Man => 0.14,
            Rig::Giant => 0.45,
            Rig::Rider | Rig::Beast => 0.34,
            Rig::Engine => 0.0,
            Rig::None => 0.2,
        }
    }
}

/// A blow of the battle on its way, by whom and on whom.
#[derive(Clone, Copy)]
struct Blow {
    by: i64,
    on: i64,
    front: bool, // he sees it come
    charged: bool,
}

#[derive(Default, Clone)]
struct Man {
    id: i64,
    group: usize,
    side: i64,
    band: i64,
    rig: Rig,
    kit: Kit,
    scale: f64,
    tint: i64,
    phase: f64,
    radius: f64,
    base_speed: f64,
    pace: f64,
    creep: f64, // metres of ground for one turn of what moves by a wave or in steps (GameData.CREEP), 0 for all others
    spider: bool,
    snake: bool, // a long body rolls on its side when it dies
    side_arm: bool,
    stays: bool, // his body stays where it fell
    // from the battle
    prev_pos: Vector2,
    cur_pos: Vector2,
    prev_yaw: f64,
    cur_yaw: f64,
    speed: f64,
    on_wall: bool,
    climb_y: f64, // height on a ladder or the stairs, below 0 when not on one
    dead: bool,
    fights_close: bool,
    fresh: bool, // not drawn yet
    // drawing
    pos: Vector3,
    basis: Basis,
    at: usize, // his place in the buffer of his group
    y: f64, // the height of the last frame, NAN before the first
    clip: usize,
    clip_t: f64,
    once: usize, // a one-shot clip playing, and its seconds so far
    once_t: f64,
    blows: usize,
    // his part in the exchange of blows, times by `clock`
    swing: usize, // the blow he holds back until its turn, from swing_at on
    swing_at: f64,
    swing_clip: usize, // the last one that began
    swung: i64,   // the frame (`stamp`) of his last blow: one that sweeps several men is one swing
    lands: f64,   // his weapon strikes home
    turn: f64,    // until then he is struck by, or answers, the blows already on their way
    waited: u8,
    kills: bool, // the blow under way
    fall: usize, // how the blow that killed him makes him fall, 0 = as men do
    thrown: Vector2,
    cut: usize, // what it took off (cut_off in unit_anim.gdshaderinc)
    answer: usize, // the last clip he answered a blow with
    shove: Vector2, // thrown out of his place by a blow, the way and how far, `shoved` seconds ago
    shoved: f64,
    falls: f64, // dead in the battle, he stands until the blow that kills him has landed
    fade: f64, // 1 to 0: the share left of last_clip, which stands at last_u
    fade_time: f64,
    last_clip: usize,
    last_u: f64,
    stance: [usize; 2],
    stance_in: f64,
    under: usize, // the gait that moves the legs under a one-shot, at under_u
    under_u: f64,
    roll: f64,
    foe: i64,
    close: f64,
    armed: bool,
    flash: f64,
    flash_on: bool,
    deep: f64,
    dying: f64, // seconds since he fell, below 0 while he lives
    lay: Basis,
    lay_at: i64,
}

/// A head or an arm on its way to the ground: the model of its man with all the rest of him hidden.
struct Piece {
    man: Man,
    at: Vector3, // where it was cut
    from: Vector3, // the same point in the model
    speed: Vector3,
    axis: Vector3,
    turn: f64,
    spin: f64,
}

struct Group {
    mesh: Gd<MultiMesh>,
    buf: Vec<f32>,
    n: usize,
    dirty: bool,
}

impl Group {
    fn new(mesh: Gd<MultiMesh>) -> Self {
        Group { mesh, buf: Vec::new(), n: 0, dirty: false }
    }

    fn flush(&mut self) {
        let room = (self.buf.len() / STRIDE) as i32;
        if self.mesh.get_instance_count() != room {
            self.mesh.set_instance_count(room);
        }
        self.mesh.set_visible_instance_count(self.n as i32);
        if self.n > 0 {
            self.mesh.set_buffer(&PackedFloat32Array::from(self.buf.as_slice()));
        }
    }
}

struct Sinking {
    group: usize,
    i: usize,
    left: f64,
}

fn smoothstep(from: f64, to: f64, x: f64) -> f64 {
    let t = ((x - from) / (to - from)).clamp(0.0, 1.0);
    t * t * (3.0 - 2.0 * t)
}

fn lerp_angle(from: f64, to: f64, w: f64) -> f64 {
    let d = (to - from) % TAU;
    from + (2.0 * d % TAU - d) * w
}

#[derive(GodotClass)]
#[class(init, base=RefCounted)]
pub struct MenView {
    clips: Vec<Clip>,
    climb: usize,
    rise: usize,
    rise_keys: Vec<Vector2>, // time and metres under the ground
    gaits: HashMap<u8, Vec<(f64, usize)>>,
    clip_page: usize,
    height_ease: f64,
    wheel: f64,
    climb_time: f64,
    stair_time: f64,
    wall_height: f64,
    ground: Option<Ground>,
    #[var]
    ground_height: Variant, // Callables, asked where `ground` has no answer
    #[var]
    top_height: Variant,
    #[var]
    ground_tilt: Variant,
    #[var]
    #[init(val = -1)]
    pointed: i64,
    #[init(val = -1)]
    cheer_side: i64,
    men: Vec<Man>,
    places: Vec<usize>, // id to place in `men`, NONE
    order: Vec<usize>,  // the men in the order of the battle's list
    free: Vec<usize>,
    groups: Vec<Group>,
    bodies: Vec<Group>, // the dead of the group of the same number
    sinking: Vec<Sinking>,
    pieces: Vec<Piece>,
    cut_share: f64, // of the kills by a blade that take a head or an arm off, 0 = none
    neck: Vector3,
    struck: Vec<(i64, i64)>,
    coming: Vec<Blow>, // on their way: each lands when its man's `lands` is over
    landed: Vec<(i64, i64)>,
    rings: Vec<(i64, Transform3D)>,
    ring_mesh: Option<Gd<MultiMesh>>,
    selected: Vec<i64>,
    clock: f64,
    stamp: i64,
    #[init(val = -1.0)]
    last_time: f64,
    since_step: f64,
    #[init(val = 0.0333)]
    step_dt: f64,
}

fn num(d: &VarDictionary, key: &str, or: f64) -> f64 {
    d.get(key).map(|v| v.try_to::<f64>().unwrap_or_else(|_| v.to::<i64>() as f64)).unwrap_or(or)
}

fn int(d: &VarDictionary, key: &str, or: i64) -> i64 {
    d.get(key).map(|v| v.to::<i64>()).unwrap_or(or)
}

fn yes(d: &VarDictionary, key: &str) -> bool {
    d.get(key).is_some_and(|v| v.to::<bool>())
}

fn text(d: &VarDictionary, key: &str) -> String {
    d.get(key).map(|v| v.stringify().to_string()).unwrap_or_default()
}

#[godot_api]
impl MenView {
    #[constant]
    const NUMBERS: i64 = STRIDE as i64; // a man in a buffer
    #[constant]
    const LIT: i64 = POINTED;
    #[constant]
    const BODY: i64 = BODY_TINT;
    #[constant]
    const TURN: i64 = ROLL_STEPS as i64;
    #[constant]
    const CREEP_FROM: i64 = CREEP_CODE as i64;
    #[constant]
    const CREEP_TURN: i64 = CREEP_STEPS as i64;

    /// `anim`: GameData.ANIM. `d`: gaits (GameData.GAITS), rise_keys, clip_page, height_ease, wheel, climb_time, stair_time, wall_height.
    #[func]
    fn setup(&mut self, anim: VarDictionary, d: VarDictionary) {
        let ids: HashMap<String, usize> =
            anim.iter_shared().map(|(k, v)| (k.stringify().to_string(), int(&v.to::<VarDictionary>(), "id", 0) as usize)).collect();
        self.clips = vec![Clip::default(); ids.values().max().map_or(1, |m| m + 1)];
        for (k, v) in anim.iter_shared() {
            let a = v.to::<VarDictionary>();
            let alts: VarArray = a.get("alts").map(|v| v.to()).unwrap_or_default();
            self.clips[int(&a, "id", 0) as usize] = Clip {
                name: k.stringify(),
                length: num(&a, "length", 1.0),
                looped: yes(&a, "loop"),
                stride: num(&a, "stride", 0.0),
                rest: yes(&a, "rest"),
                hold: yes(&a, "hold"),
                land: a.get("land").map(|_| num(&a, "land", 0.0)),
                fells: ids.get(&text(&a, "fells")).copied().unwrap_or(0),
                falls: a.get("falls").map(|_| num(&a, "falls", 0.0).to_radians()),
                tip: a.get("tip").map(|v| v.to::<VarArray>()).map(|t| (t.at(0).to(), t.at(1).to())),
                then: ids.get(&text(&a, "then")).copied().unwrap_or(0),
                alts: alts.iter_shared().filter_map(|n| ids.get(&n.stringify().to_string()).copied()).collect(),
            };
        }
        self.neck = d.get("neck").map(|v| v.to()).unwrap_or_default();
        self.climb = ids.get("climb").copied().unwrap_or(0);
        self.rise = ids.get("rise").copied().unwrap_or(0);
        self.gaits.clear();
        for (rig, list) in d.get("gaits").map(|v| v.to::<VarDictionary>()).unwrap_or_default().iter_shared() {
            let list = list.to::<VarArray>();
            let steps = list.iter_shared().map(|g| {
                let g = g.to::<VarArray>();
                (g.at(0).to::<f64>(), ids[&g.at(1).stringify().to_string()])
            });
            self.gaits.insert(Rig::named(&rig.stringify().to_string()) as u8, steps.collect());
        }
        self.rise_keys = d.get("rise_keys").map(|v| v.to::<PackedVector2Array>().to_vec()).unwrap_or_default();
        self.clip_page = int(&d, "clip_page", 64) as usize;
        self.height_ease = num(&d, "height_ease", 8.0);
        self.wheel = num(&d, "wheel", 1.0);
        self.climb_time = num(&d, "climb_time", 1.0);
        self.stair_time = num(&d, "stair_time", 1.0);
        self.wall_height = num(&d, "wall_height", 0.0);
    }

    /// The land and what stands on it (Ground::read); { } = every height comes from the Callables.
    #[func]
    fn set_ground(&mut self, d: VarDictionary) {
        self.ground = (!d.is_empty()).then(|| Ground::read(&d));
    }

    /// One look of one troop of one side: the MultiMesh of its living and that of its dead. Returns its number for `add`.
    #[func]
    fn add_group(&mut self, living: Gd<MultiMesh>, dead: Gd<MultiMesh>) -> i64 {
        self.groups.push(Group::new(living));
        self.bodies.push(Group::new(dead));
        self.groups.len() as i64 - 1
    }

    /// The men of `rows` who live and are not known yet: each wants an `add` before the next `sync`.
    #[func]
    fn strangers(&self, rows: PackedFloat64Array) -> PackedInt64Array {
        let new = rows.as_slice().as_chunks::<FIELDS>().0.iter().map(|r| Row(r)).filter(|r| !r.is(DEAD) && !r.is(FLED) && self.place(r.id()) == NONE);
        new.map(|r| r.id()).collect::<Vec<_>>().as_slice().into()
    }

    /// A man comes into the picture. What `d` holds: UnitRenderer._add.
    #[func]
    fn add(&mut self, d: VarDictionary) {
        let id = int(&d, "id", 0);
        let clip = |k: &str| int(&d, k, 0) as usize;
        let stances: PackedInt32Array = d.get("stances").map(|v| v.to()).unwrap_or_default();
        let bones = text(&d, "bones");
        let phase = (id as f64 * 0.7) % TAU;
        let man = Man {
            id,
            group: int(&d, "group", 0) as usize,
            side: int(&d, "side", 0),
            band: int(&d, "band", -2),
            rig: Rig::named(&text(&d, "rig")),
            kit: Kit {
                shot: clip("shot"),
                near: clip("near"),
                melee: yes(&d, "melee"),
                strike: clip("strike"),
                aim: clip("aim"),
                guarded: clip("guarded"),
                flinch: clip("flinch"),
                defence: clip("defence"),
                stagger: clip("stagger"),
                duck: clip("duck"),
                rebound: clip("rebound"),
                to_giant: clip("to_giant"),
                to_man: clip("to_man"),
                heavy: yes(&d, "heavy"),
                finish: clip("finish"),
                thrown: clip("thrown"),
                headless: clip("headless"),
                cuts: yes(&d, "cuts"),
                neck: yes(&d, "neck"),
                cast: clip("cast"),
                throw: clip("throw"),
                switch: clip("switch"),
                die: clip("die"),
                stances: stances.as_slice().iter().map(|c| *c as usize).collect(),
            },
            scale: num(&d, "scale", 1.0),
            tint: int(&d, "tint", 2),
            phase,
            radius: num(&d, "radius", 0.5),
            base_speed: num(&d, "speed", 1.0).max(0.1),
            pace: num(&d, "pace", 1.0),
            creep: num(&d, "creep", 0.0),
            spider: bones == "spider",
            snake: bones == "snake" || bones == "serpent",
            side_arm: yes(&d, "side_arm"),
            stays: yes(&d, "stays"),
            once: if d.contains_key("rise_t") { self.rise } else { 0 },
            once_t: num(&d, "rise_t", 0.0),
            fresh: true,
            climb_y: -1.0,
            y: f64::NAN,
            fade_time: FADE_TIME,
            foe: -1,
            close: -1.0,
            dying: -1.0,
            lay_at: -1,
            ..Default::default()
        };
        let place = self.free.pop().unwrap_or(self.men.len());
        if place == self.men.len() { self.men.push(man) } else { self.men[place] = man }
        if self.places.len() <= id as usize {
            self.places.resize(id as usize + 1, NONE);
        }
        self.places[id as usize] = place;
    }

    /// Draws every man between his place of the last step and that of this one (`blend` 0 to 1). `rows`: the state of all men, when the
    /// battle has stepped since the last call, else empty. `held`: the dead who stay standing until their `death` event plays.
    #[func]
    fn sync(&mut self, fed: bool, rows: PackedFloat64Array, blend: f64, dt: f64, time: f64, held: PackedInt64Array) {
        if time != self.last_time {
            self.step_dt = if self.last_time >= 0.0 { time - self.last_time } else { 0.0 };
            self.since_step = 0.0;
        } else {
            self.since_step += dt;
        }
        self.last_time = time;
        self.clock += dt;
        self.stamp += 1;
        self.struck.clear();
        self.landed.clear();
        if fed {
            self.take(rows.as_slice());
        }
        for g in &mut self.groups {
            g.n = 0;
        }
        self.land();
        let mut order = std::mem::take(&mut self.order);
        order.retain(|&k| {
            let mut man = std::mem::take(&mut self.men[k]);
            if man.swing > 0 && man.swing_at <= self.clock {
                self.swing(&mut man, dt);
            }
            if man.fights_close {
                man.close = self.clock + 0.5;
            }
            if man.dead && man.dying < 0.0 && !held.as_slice().contains(&man.id) {
                if man.falls == 0.0 {
                    man.falls = self.clock; // the blow that did it comes with the events of this frame, or never
                } else if man.falls <= self.clock {
                    self.fall(&mut man);
                }
            }
            let drawn = self.pose(&mut man, blend, dt);
            if !drawn {
                self.places[man.id as usize] = NONE;
                self.free.push(k);
            }
            self.men[k] = man;
            drawn
        });
        self.order = order;
        self.fly(dt);
        self.sink(dt);
        for g in &mut self.groups {
            g.flush();
        }
        for g in self.bodies.iter_mut().filter(|g| g.dirty) {
            g.dirty = false;
            g.flush();
        }
        self.draw_rings();
    }

    /// Shows every man where `rows` has him at once, without the way there: for men who were placed between two steps.
    #[func]
    fn snap(&mut self, rows: PackedFloat64Array) {
        for r in rows.as_slice().as_chunks::<FIELDS>().0.iter().map(|r| Row(r)) {
            let k = self.place(r.id());
            if k != NONE && !r.is(DEAD) {
                let m = &mut self.men[k];
                m.cur_pos = r.at(2);
                m.prev_pos = m.cur_pos;
                m.cur_yaw = r.yaw();
                m.prev_yaw = m.cur_yaw;
                m.on_wall = r.is(ON_WALL);
                m.y = f64::NAN;
            }
        }
    }

    /// What an event of the battle shows on the men in it. A man who is not drawn is left out.
    #[func]
    fn play(&mut self, e: VarDictionary) {
        let ranged = yes(&e, "ranged");
        match text(&e, "kind").as_str() {
            "hit" => {
                let (a, t) = (self.place(int(&e, "attacker", -1)), self.place(int(&e, "target", -1)));
                if ranged || a == NONE {
                    self.answer(t, None, !ranged);
                }
                if a == NONE {
                    return;
                }
                let foe = int(&e, "target", -1);
                let clock = self.clock;
                let m = &mut self.men[a];
                if m.dying < 0.0 && m.side != self.cheer_side {
                    if ranged {
                        m.foe = foe;
                    }
                    if m.side_arm {
                        m.armed = !ranged; // too late for the change of weapons: it is in hand
                        m.close = if m.armed { clock + CLOSE_TIME } else { -1.0 };
                    }
                    if ranged {
                        self.play_blow(a, true);
                    } else {
                        self.exchange(a, t, int(&e, "side", 0) == 0, yes(&e, "charged"));
                    }
                } else if !ranged {
                    self.answer(t, None, true);
                }
            }
            "volley" | "misfire" => self.act(int(&e, "attacker", -1), "shot".into()),
            "spell" => self.act(int(&e, "caster", -1), "cast".into()),
            "gate_hit" => {
                let k = self.place(int(&e, "attacker", -1));
                if k != NONE && self.men[k].once == 0 && self.men[k].dying < 0.0 {
                    self.play_blow(k, false);
                }
            }
            "death" => {
                let k = self.place(int(&e, "id", -1));
                if k != NONE && self.men[k].dying < 0.0 && self.men[k].falls <= self.clock {
                    let mut man = std::mem::take(&mut self.men[k]);
                    self.fall(&mut man);
                    self.men[k] = man;
                }
            }
            "feast" => {
                if let Some((g, i)) = self.body_at(e.at("at").to()) {
                    self.remove_body(g, i);
                }
            }
            "raise" => {
                if let Some((group, i)) = self.body_at(e.at("at").to()) {
                    self.sinking.push(Sinking { group, i, left: SINK_TIME });
                } else {
                    let k = self.place(int(&e, "of", -1));
                    if k != NONE {
                        self.men[k].stays = false; // still falling: he goes into the ground at the end of it
                    }
                }
            }
            _ => {}
        }
    }

    /// Man `id` does something that is no hit: strike, shot, throw or cast.
    #[func]
    fn act(&mut self, id: i64, what: GString) {
        let k = self.place(id);
        if k == NONE || self.men[k].dying >= 0.0 {
            return;
        }
        match what.to_string().as_str() {
            "strike" => self.play_blow(k, false),
            "shot" if self.men[k].side != self.cheer_side => self.play_blow(k, true),
            "throw" => self.play_once(k, self.men[k].kit.throw),
            "cast" => self.play_once(k, self.men[k].kit.cast),
            _ => {}
        }
    }

    /// Side `side` has won: its men drop what they do. The clips of their cheer are the renderer's matter.
    #[func]
    fn cheer(&mut self, side: i64) {
        self.cheer_side = side;
        for &k in &self.order {
            let m = &mut self.men[k];
            if m.side == side && m.dying < 0.0 {
                m.once = 0;
                m.swing = 0;
                m.kit.aim = 0;
                m.armed = false;
                m.close = -1.0;
                m.stance = [0, 0];
            }
        }
    }

    /// The blows that land now, with a moment's lead for their sound: [by, on, by, on ...].
    #[func]
    fn struck(&self) -> PackedInt64Array {
        self.struck.iter().flat_map(|s| [s.0, s.1]).collect::<Vec<_>>().as_slice().into()
    }

    #[func]
    fn set_cut_share(&mut self, share: f64) {
        self.cut_share = share;
    }

    /// The blows that struck home in this frame, by whom and on whom, in pairs.
    #[func]
    fn landed(&self) -> PackedInt64Array {
        self.landed.iter().flat_map(|s| [s.0, s.1]).collect::<Vec<_>>().as_slice().into()
    }

    #[func]
    fn set_rings(&mut self, mesh: Gd<MultiMesh>, ids: PackedInt64Array) {
        self.ring_mesh = Some(mesh);
        self.selected = ids.to_vec();
    }

    /// Test hooks: the ring of a man (null for none), how many men and bodies are drawn, and what a man does.
    #[func]
    fn ring_of(&self, id: i64) -> Variant {
        self.rings.iter().find(|r| r.0 == id).map(|r| r.1.to_variant()).unwrap_or_default()
    }

    #[func]
    fn count(&self) -> i64 {
        self.order.len() as i64
    }

    #[func]
    fn body_count(&self) -> i64 {
        self.bodies.iter().map(|g| g.n as i64).sum()
    }

    /// For the tests: what a man does, and the numbers of his place in the buffer (`drawn`). { } when he is not drawn.
    #[func]
    fn man(&self, id: i64) -> VarDictionary {
        let k = self.place(id);
        if k == NONE {
            return VarDictionary::new();
        }
        let m = &self.men[k];
        let mut d = VarDictionary::new();
        d.set("clip", &self.clips[self.clip_of(m)].name);
        d.set("clip_t", m.clip_t);
        d.set("once", &self.clips[m.once].name);
        d.set("once_t", m.once_t);
        d.set("fade", m.fade);
        d.set("dying", m.dying);
        d.set("armed", m.armed);
        d.set("pos", m.pos);
        d.set("basis", m.basis);
        d.set("flash", m.flash_on);
        d.set("speed", m.speed);
        d.set("roll", m.roll);
        d.set("scale", m.scale);
        d.set("tint", m.tint);
        d.set("group", m.group as i64);
        d.set("fall", self.falls(m));
        d.set("cut", m.cut as i64);
        let row = m.at * STRIDE;
        d.set("drawn", &PackedFloat32Array::from(self.groups[m.group].buf.get(row..row + STRIDE).unwrap_or(&[])));
        d
    }
}

/// Which way a dead man falls, in radians from straight back: men any way, a mount or beast on its side, an engine back.
fn fall_of(m: &Man) -> f64 {
    let on_side = if m.phase > PI { PI * 0.5 } else { -PI * 0.5 };
    if m.snake {
        return on_side;
    }
    match m.rig {
        Rig::Man | Rig::Giant if (m.phase * 100.0) as i64 % 4 != 0 => m.phase * 0.5 - PI * 0.5, // most on the back half, some on the face
        Rig::Man | Rig::Giant => m.phase,
        Rig::Rider | Rig::Beast | Rig::Engine => on_side,
        Rig::None => 0.0,
    }
}

impl MenView {
    fn place(&self, id: i64) -> usize {
        usize::try_from(id).ok().and_then(|i| self.places.get(i)).copied().unwrap_or(NONE)
    }

    /// Takes over what a step of the battle did to the men. Who is not in the list any more, or ran off the field, is gone.
    fn take(&mut self, rows: &[f64]) {
        let before = std::mem::take(&mut self.order);
        let mut order = Vec::with_capacity(before.len());
        let mut kept = vec![false; self.men.len()];
        for r in rows.as_chunks::<FIELDS>().0.iter().map(|r| Row(r)) {
            let k = self.place(r.id());
            if k == NONE || r.is(FLED) || kept[k] {
                continue;
            }
            kept[k] = true;
            order.push(k);
            let mut m = std::mem::take(&mut self.men[k]);
            m.dead = r.is(DEAD);
            m.fights_close = m.side_arm && r.is(CLOSE);
            if m.fresh {
                m.fresh = false;
                m.cur_pos = r.at(2);
                m.prev_pos = m.cur_pos;
                m.cur_yaw = r.yaw();
                m.prev_yaw = m.cur_yaw;
                m.on_wall = r.is(ON_WALL);
            } else if !m.dead {
                self.follow(&mut m, &r);
            } else {
                m.prev_pos = m.cur_pos; // he stands where he was struck
                m.prev_yaw = m.cur_yaw;
                m.speed = 0.0;
            }
            self.men[k] = m;
        }
        let new = self.places.iter().copied().filter(|&k| k != NONE && !kept[k]).collect::<Vec<_>>();
        for k in new {
            self.places[self.men[k].id as usize] = NONE;
            self.free.push(k);
        }
        self.order = order;
    }

    fn follow(&self, m: &mut Man, r: &Row) {
        m.prev_pos = m.cur_pos;
        m.prev_yaw = m.cur_yaw;
        m.cur_pos = r.at(2);
        m.cur_yaw = r.yaw();
        m.speed = if self.step_dt > 0.0 { m.prev_pos.distance_to(m.cur_pos) as f64 / self.step_dt } else { 0.0 };
        if m.kit.aim > 0 {
            self.aim(m, r);
        }
        self.stand(m, r);
        m.on_wall = r.is(ON_WALL);
        let (climb, stair) = (r.num(6), r.num(7));
        m.climb_y = if climb > 0.0 { self.wall_height * (1.0 - climb / self.climb_time) } else { -1.0 };
        if stair > 0.0 && r.is(RIDES) {
            let k = 1.0 - stair / self.stair_time; // carried from the one end of the stairs to the other
            let (from, to) = (r.at(2), r.at(8));
            m.cur_pos = from.lerp(to, k as f32);
            let (a, b) = (self.height(from, m.on_wall), self.height(to, !m.on_wall));
            m.climb_y = a + (b - a) * k;
        }
    }

    /// A man takes the stance of the formation his regiment is told to stand in, or leaves it, each a moment after his neighbour.
    fn stand(&self, m: &mut Man, r: &Row) {
        let shape = r.0[10] as usize;
        let at = (shape.max(1) - 1) * 4 + if r.0[11] >= 1.0 { 2 } else { 0 };
        let want = match m.kit.stances.get(at..at + 2) {
            Some(s) if shape > 0 && !r.is(ROUTED) => [s[0], s[1]],
            _ => [0, 0],
        };
        if want == m.stance {
            m.stance_in = STANCE_LAG * (m.phase * 1.7).rem_euclid(1.0);
            return;
        }
        m.stance_in -= self.step_dt;
        if m.stance_in <= 0.0 {
            m.stance = want;
            m.fade_time = STANCE_TIME;
        }
    }

    /// A shooter about to shoot draws his bow: the clip starts so that it ends with the shot, and is dropped when no shot came of it.
    fn aim(&self, m: &mut Man, r: &Row) {
        let length = self.clips[m.kit.aim].length;
        let cooldown = r.num(12);
        let far = r.at(2).distance_to(r.at(15)) as f64;
        let due = r.is(TARGET)
            && !r.is(ROUTED | NO_AMMO | BRAWL)
            && !m.armed
            && cooldown < length
            && cooldown > -AIM_WAIT
            && r.num(6) <= 0.0
            && r.num(7) <= 0.0
            && far <= r.num(13) + r.num(17)
            && far > r.num(14) + r.num(17);
        if m.once == m.kit.aim {
            if !due {
                m.once = if cooldown > length { m.kit.shot } else { 0 }; // he has shot (its event may be of a step that was not drawn)
                m.once_t = 0.0;
            }
        } else if due && cooldown > 0.0 && (m.once == 0 || self.clips[m.once].rest) {
            m.once = m.kit.aim;
            m.once_t = length - cooldown;
        }
    }

    fn start(&self, m: &mut Man, clip: usize) {
        if clip == 0 || self.rises(m) {
            return; // nothing breaks off his climb out of the grave
        }
        m.once = self.pick(m, clip);
        m.once_t = 0.0;
    }

    fn rises(&self, m: &Man) -> bool {
        m.once == self.rise && self.rise > 0
    }

    /// The way he does `clip` this time.
    fn pick(&self, m: &mut Man, clip: usize) -> usize {
        let alts = &self.clips[clip].alts;
        if alts.is_empty() {
            return clip; // no turn of the round is spent on it
        }
        m.blows += 1;
        let pick = (m.blows + (m.phase * 100.0) as usize) % (alts.len() + 1); // each man goes round the ways to do it, from his own start
        if pick == 0 { clip } else { alts[pick - 1] }
    }

    fn play_once(&mut self, k: usize, clip: usize) {
        let mut m = std::mem::take(&mut self.men[k]);
        self.start(&mut m, clip);
        self.men[k] = m;
    }

    /// A shooter's own clip for a shot, his other one for a blow, the blow of the wall he stands in, else a plain strike.
    fn blow_of(&self, m: &Man, ranged: bool) -> usize {
        if m.stance[1] > 0 && !ranged {
            m.stance[1]
        } else {
            let own = if ranged || m.kit.melee { m.kit.shot } else { m.kit.near };
            if own > 0 { own } else { m.kit.strike }
        }
    }

    fn play_blow(&mut self, k: usize, ranged: bool) {
        self.play_once(k, self.blow_of(&self.men[k], ranged));
    }

    /// Man `a` strikes man `t` (NONE: one who is not drawn). The battle does a blow in an instant and many at once; here men take turns
    /// (note 201). A blow starts so that it lands when `t` is done with the one before and with his own; if that is too long to wait for,
    /// `a` only threatens. A blow that kills waits for nothing, and its man falls when it lands.
    fn exchange(&mut self, a: usize, t: usize, front: bool, charged: bool) {
        let (clock, stamp) = (self.clock, self.stamp);
        let kills = t != NONE && self.men[t].dead && self.men[t].dying < 0.0 && self.men[t].falls <= clock;
        let mut m = std::mem::take(&mut self.men[a]);
        let mut clip = self.blow_of(&m, false);
        if t != NONE {
            let own = match self.men[t].rig {
                Rig::Giant => m.kit.to_giant,
                Rig::Man => m.kit.to_man,
                _ => 0,
            };
            if own > 0 && clip == m.kit.strike {
                clip = own;
            } else if kills && m.kit.finish > 0 && clip == if m.kit.melee { m.kit.shot } else { m.kit.near } && matches!(self.men[t].rig, Rig::Man | Rig::Rider) {
                clip = m.kit.finish;
            }
        }
        if clip == 0 || self.rises(&m) {
            self.men[a] = m;
            self.answer(t, None, true);
            return;
        }
        let under_way = m.swung == stamp || m.lands > clock; // a sweep, or his last blow has not landed yet
        if kills && m.swing > 0 {
            m.lands -= m.swing_at - clock;
            m.swing_at = clock;
        } else if !under_way {
            let swing = self.pick(&mut m, clip);
            let reach = self.clips[swing].reach();
            let mut at = clock;
            if !kills {
                at = at.max(m.turn - ANSWER_TIME + RIPOSTE);
                if t != NONE {
                    at = at.max(self.men[t].turn.max(self.men[t].lands) - reach);
                }
            }
            if m.waited >= TURNS {
                at = at.min(clock + HOLD_TIME);
            }
            if at - clock > HOLD_TIME && m.waited < TURNS {
                m.waited += 1;
                self.threaten(&mut m, clip);
                self.men[a] = m;
                return;
            }
            m.waited = 0;
            m.swing = swing;
            m.swing_at = at;
            m.lands = at + reach;
            m.swung = stamp;
            m.kills = false;
            m.foe = if t == NONE { -1 } else { self.men[t].id };
            if at > clock {
                self.threaten(&mut m, clip);
            }
        } else if m.swung != stamp && !kills {
            self.men[a] = m;
            return;
        }
        if t != NONE {
            self.coming.push(Blow { by: m.id, on: self.men[t].id, front, charged });
            m.kills |= kills;
            let v = &mut self.men[t];
            v.turn = v.turn.max(m.lands + ANSWER_TIME);
            if kills {
                v.falls = m.lands;
                v.swing = 0;
            }
        }
        if m.swing > 0 && m.swing_at <= clock {
            self.swing(&mut m, 0.0);
        }
        self.men[a] = m;
    }

    /// The blow he held back begins, `dt` before the end of this frame at the most.
    fn swing(&self, m: &mut Man, dt: f64) {
        if m.dying < 0.0 && !self.rises(m) {
            m.once = m.swing;
            m.swing_clip = m.swing;
            m.once_t = (self.clock - m.swing_at).min(dt) - dt; // `advance` adds the frame
        }
        m.swing = 0;
    }

    /// Weapon up, until his turn comes: the stance his blow ends in.
    fn threaten(&self, m: &mut Man, clip: usize) {
        if m.once == 0 && m.stance[0] == 0 {
            m.once = self.clips[clip].then;
            m.once_t = 0.0;
        }
    }

    /// The blows whose time has come strike home.
    fn land(&mut self) {
        let mut coming = std::mem::take(&mut self.coming);
        coming.retain(|b| {
            let a = self.place(b.by);
            if a != NONE && self.men[a].dying < 0.0 && self.men[a].lands > self.clock {
                return true;
            }
            let t = self.place(b.on);
            if t != NONE && a != NONE && self.men[t].dead && self.men[t].dying < 0.0 {
                self.fell(a, t, b.charged);
            }
            if t != NONE && (self.men[t].dead || (a != NONE && self.men[a].dying < 0.0)) {
                self.answer(t, Some(*b), true); // the blow of a man who fell before it landed is none, unless it killed
                self.landed.push((b.by, b.on));
            }
            false
        });
        coming.retain(|b| self.place(b.by) == NONE || self.men[self.place(b.by)].lands >= 0.0);
        self.coming = coming;
    }

    /// Man `t` is struck now, by `blow` if it was one of an exchange. He answers out of any rest, an answer, or a blow of his own that has landed; in
    /// melee also out of one that has not, which is then broken off, unless it is about to kill.
    fn answer(&mut self, t: usize, blow: Option<Blow>, melee: bool) {
        if t == NONE {
            return;
        }
        let m = &mut self.men[t];
        m.flash = FLASH_TIME;
        if m.dying >= 0.0 {
            return;
        }
        m.turn = m.turn.max(self.clock + ANSWER_TIME);
        let c = &self.clips[m.once];
        let own = m.once > 0 && m.once == m.swing_clip;
        let struck = own && m.once_t >= c.reach();
        let breaks = own && !struck && melee && !m.kills;
        if breaks {
            m.lands = -1.0;
            let id = m.id;
            self.coming.retain(|c| c.by != id);
        }
        let m = &self.men[t];
        if m.once != 0 && !c.rest && !struck && !breaks && !(m.once == m.answer && m.once_t >= ANSWER_TIME) {
            return;
        }
        let Some(blow) = blow else {
            return self.react(t, m.kit.guarded);
        };
        let a = self.place(blow.by);
        let by_giant = a != NONE && self.men[a].rig == Rig::Giant;
        let heavy = by_giant || m.rig != Rig::Giant && (blow.charged || a != NONE && self.men[a].kit.heavy);
        let kit = &m.kit;
        let clip = if by_giant && kit.duck > 0 {
            kit.duck
        } else if heavy && kit.stagger > 0 {
            kit.stagger
        } else if blow.front && kit.defence > 0 {
            kit.defence
        } else {
            kit.flinch
        };
        let stopped = clip == kit.defence && clip > 0;
        let far = SHOVES[if by_giant { if m.rig == Rig::Giant { 2 } else { 1 } } else { 0 }];
        self.react(t, clip);
        if a == NONE || self.men[t].dead {
            return;
        }
        let m = &self.men[t];
        if m.kit.stagger > 0 && (m.once == m.kit.stagger || self.clips[m.kit.stagger].alts.contains(&m.once)) && !m.on_wall && m.climb_y < 0.0 {
            let way = (m.cur_pos - self.men[a].cur_pos).try_normalized().unwrap_or(Vector2::ZERO);
            let m = &mut self.men[t];
            m.shove = way * far as f32;
            m.shoved = 0.0;
        } else if stopped && self.men[a].blows % 2 == 0 && self.men[a].once == self.men[a].swing_clip {
            let clip = self.men[a].kit.rebound;
            self.react(a, clip);
        }
    }

    /// The blow of `a` kills `t`: how he will fall, and whether it takes off his head or an arm.
    fn fell(&mut self, a: usize, t: usize, charged: bool) {
        let (by, m) = (&self.men[a], &self.men[t]);
        if m.rig != Rig::Man {
            return;
        }
        let way = (m.cur_pos - by.cur_pos).try_normalized().unwrap_or(Vector2::new(0.0, 1.0));
        let giant = by.rig == Rig::Giant;
        let ridden = charged || matches!(by.rig, Rig::Rider | Rig::Beast);
        let swing = &self.clips[by.swing_clip];
        let (mut fall, mut thrown, mut cut) = (swing.fells, Vector2::ZERO, 0);
        if (giant || ridden) && !m.on_wall && m.kit.thrown > 0 {
            fall = m.kit.thrown;
            thrown = way * THROWS[giant as usize] as f32;
        } else if by.kit.cuts && (m.id * 7919 + by.id * 104_729).rem_euclid(1000) < (self.cut_share * 1000.0) as i64 {
            cut = if m.kit.neck && m.id % 4 != 0 { 1 } else { 3 };
            if cut == 1 {
                fall = m.kit.headless;
            }
        }
        if cut > 0 {
            let from = if cut == 1 { self.neck } else { self.neck + Vector3::new(0.2, -0.1, -0.03) };
            let mut man = m.clone();
            man.clip = 0;
            man.under = 0;
            man.last_clip = 0;
            man.flash_on = false;
            man.band = -2;
            man.cut = cut + 1;
            let side = Vector2::new(-way.y, way.x) * if m.id % 2 == 0 { 0.7 } else { -0.7 };
            self.pieces.push(Piece {
                at: man.pos + man.basis * from,
                speed: Vector3::new((way.x + side.x) * 1.5, 3.2, (way.y + side.y) * 1.5),
                axis: Vector3::new(way.y, 0.3, -way.x).normalized(),
                turn: 0.0,
                spin: 9.0,
                from,
                man,
            });
        }
        let m = &mut self.men[t];
        (m.fall, m.thrown, m.cut) = (fall, thrown, cut);
    }

    /// What was cut off flies, falls and stays where it comes to rest.
    fn fly(&mut self, dt: f64) {
        let mut pieces = std::mem::take(&mut self.pieces);
        pieces.retain_mut(|c| {
            c.speed.y -= (9.8 * dt) as f32;
            c.at += c.speed * dt as f32;
            c.turn += c.spin * dt;
            let ground = self.height(Vector2::new(c.at.x, c.at.z), c.man.on_wall) as f32 + PIECE_LIES;
            let mut rests = false;
            if c.at.y <= ground {
                c.at.y = ground;
                rests = c.speed.y > -1.2;
                c.speed = Vector3::new(c.speed.x * 0.5, c.speed.y * -0.3, c.speed.z * 0.5);
                c.spin *= 0.5;
            }
            let b = Basis::from_axis_angle(c.axis, c.turn as f32) * c.man.basis;
            c.man.pos = c.at - b * c.from;
            if rests {
                c.man.tint = BODY_TINT;
            }
            self.write(&c.man, b, rests);
            !rests
        });
        self.pieces = pieces;
    }

    /// Which way he falls, in radians from straight back.
    fn falls(&self, m: &Man) -> f64 {
        self.clips[m.once].falls.filter(|_| m.fall > 0).map_or_else(|| fall_of(m), |f| f + m.phase * 0.12 - 0.4)
    }

    fn react(&mut self, k: usize, clip: usize) {
        self.play_once(k, clip);
        self.men[k].answer = self.men[k].once;
    }

    fn fall(&self, m: &mut Man) {
        m.dying = 0.0;
        if m.once == self.rise && self.rise > 0 {
            m.deep = self.rise_depth(m.once_t / self.clips[self.rise].length); // he falls back into the grave
        }
        m.once = 0;
        self.start(m, if m.fall > 0 { m.fall } else { m.kit.die });
        m.prev_pos = m.cur_pos;
        m.prev_yaw = m.cur_yaw;
        m.climb_y = -1.0; // off the ladder: he falls to the ground
    }

    fn rise_depth(&self, u: f64) -> f64 {
        let after = self.rise_keys.iter().position(|k| k.x as f64 > u).unwrap_or(self.rise_keys.len());
        match (after.checked_sub(1).map(|i| self.rise_keys[i]), self.rise_keys.get(after)) {
            (Some(a), Some(b)) => a.y as f64 + (b.y - a.y) as f64 * smoothstep(a.x as f64, b.x as f64, u),
            (Some(a), None) => a.y as f64,
            _ => 0.0,
        }
    }

    fn height(&self, p: Vector2, up: bool) -> f64 {
        self.ground.as_ref().and_then(|g| g.at(p, up)).unwrap_or_else(|| {
            let ask = if up { &self.top_height } else { &self.ground_height };
            ask.try_to::<Callable>().map(|c| c.call(&[p.to_variant()]).to::<f64>()).unwrap_or(0.0)
        })
    }

    fn tilt(&self, p: Vector2) -> Basis {
        self.ground_tilt.try_to::<Callable>().map(|c| c.call(&[p.to_variant()]).to::<Basis>()).unwrap_or(Basis::IDENTITY)
    }

    /// Works one man out and writes him into his group's buffer. False when he is gone: his body lies there, or he sank into the ground.
    fn pose(&mut self, m: &mut Man, blend: f64, dt: f64) -> bool {
        let mut p = m.prev_pos.lerp(m.cur_pos, blend as f32);
        if m.shove != Vector2::ZERO {
            m.shoved += dt;
            let share = smoothstep(0.0, SHOVE_OUT, m.shoved) * (1.0 - smoothstep(SHOVE_OUT * 2.0, SHOVE_BACK, m.shoved));
            p += m.shove * share as f32;
            if m.shoved >= SHOVE_BACK {
                m.shove = Vector2::ZERO;
            }
        }
        let yaw = lerp_angle(m.prev_yaw, m.cur_yaw, blend);
        let mut y = m.climb_y;
        if y < 0.0 {
            y = self.height(p, m.on_wall);
            if !m.y.is_nan() {
                let step = self.height_ease * dt; // a step in what is built is a quick climb, never a pop
                y = if (y - m.y).abs() <= step { y } else { m.y + step.copysign(y - m.y) };
            }
        }
        m.y = y;
        y += m.deep;
        let mut tip = 0.0;
        if m.flash > 0.0 {
            let first = !m.flash_on;
            m.flash = (m.flash - dt).max(0.0);
            m.flash_on = m.flash > 0.0 || first; // a frame longer than the flash still shows it once
        } else {
            m.flash_on = false;
        }
        if m.dying >= 0.0 {
            m.dying += dt * if m.rig == Rig::Giant { GIANT_FALL } else { 1.0 };
            let k = (m.dying / DEATH_TIME).min(1.0);
            tip = smoothstep(0.0, DEATH_TIP, k);
            if m.thrown != Vector2::ZERO {
                let u = (m.dying / 0.45).min(1.0);
                p += m.thrown * u as f32;
                y = self.height(p, m.on_wall) + m.deep + THROW_UP * 4.0 * u * (1.0 - u);
            }
            if m.stays {
                if let Some((from, to)) = self.clips[m.once].tip.filter(|_| m.fall > 0) {
                    tip = smoothstep(from, to, k);
                }
                y += m.rig.lift() * m.scale * tip;
            } else {
                y -= DEATH_SINK * smoothstep(DEATH_TIP, 1.0, k);
                if k >= 1.0 {
                    return false;
                }
            }
            self.advance(m, dt);
        } else {
            self.advance(m, dt);
        }
        let (sin, cos) = (yaw as f32).sin_cos();
        let mut b = Basis::from_cols(Vector3::new(cos, 0.0, -sin), Vector3::UP, Vector3::new(sin, 0.0, cos));
        if m.rig == Rig::Engine && m.dying < 0.0 && !m.on_wall {
            b = self.tilt(p) * b; // long and stiff: it lies on the slope, men and mounts stand upright
        }
        if tip != 0.0 {
            if m.stays && !m.on_wall {
                b = Basis::IDENTITY.slerp(&self.tilt(p), tip as f32) * b; // he lies along the slope
            }
            let axis = Vector3::RIGHT.rotated(Vector3::UP, self.falls(m) as f32);
            let far = if m.rig == Rig::Engine { WRECK_TILT } else { PI / 2.0 };
            b = b * Basis::from_axis_angle(axis, (-tip * far) as f32);
        }
        if m.scale != 1.0 {
            b = b * Basis::from_scale(Vector3::ONE * m.scale as f32);
        }
        m.pos = Vector3::new(p.x, y as f32, p.y);
        m.basis = b;
        if m.dying >= DEATH_TIME {
            m.tint = BODY_TINT; // the dead man lies there from now on, in the look he had
            m.flash_on = false;
            m.fade = 0.0;
            m.under = 0;
            m.band = -2;
            self.write(m, b, true);
            return false;
        }
        m.at = self.write(m, b, false);
        true
    }

    /// Moves a man's clip on: a one-shot ends after its length, a new clip starts at 0, a walk or run keeps pace with the ground it covers,
    /// the others run in real time.
    fn advance(&mut self, m: &mut Man, dt: f64) {
        let moves = m.speed > 0.05 * m.base_speed && self.since_step <= STALL;
        if m.side_arm && m.dying < 0.0 {
            self.change_arms(m);
        }
        if m.once > 0 {
            let o = &self.clips[m.once];
            if let Some(land) = o.land {
                let at = (land * o.length - SOUND_LEAD).max(0.0);
                if m.once_t <= at && m.once_t + dt > at {
                    self.struck.push((m.id, m.foe));
                }
            }
            m.once_t += dt;
            if o.rest && moves {
                m.once = 0; // a stance is for standing
            } else if m.once_t >= o.length && !o.hold {
                m.once = o.then; // the arm winds back after the shot
                if m.stance[0] > 0 && self.clips[m.once].rest {
                    m.once = 0; // his guard is the wall
                }
                m.once_t = 0.0;
            }
        }
        if self.since_step <= STALL {
            if m.rig == Rig::Engine {
                m.roll = (m.roll + m.speed * dt / self.wheel).rem_euclid(1.0); // wheels roll with the ground covered, and only then
            } else if m.creep > 0.0 && m.dying < 0.0 {
                m.roll = (m.roll + m.speed * dt / (m.creep * m.pace)).rem_euclid(1.0);
                if m.spider && !moves {
                    let to = (m.roll * 2.0).round() * 0.5; // it stands with all eight feet on the ground
                    let on = if (to - m.roll).abs() <= dt { to } else { m.roll + dt.copysign(to - m.roll) };
                    m.roll = on.rem_euclid(1.0);
                }
            }
        }
        let c = self.clip_of(m);
        if m.fade > 0.0 {
            m.fade = (m.fade - dt / m.fade_time).max(0.0);
        }
        if m.fade == 0.0 && c == m.clip {
            m.fade_time = FADE_TIME;
        }
        if c != m.clip {
            m.last_clip = m.clip;
            m.last_u = self.share_of(m).min(31.0 / 32.0);
            let from_the_drawn_bow = m.kit.aim > 0 && m.clip == m.kit.aim && m.once == m.kit.shot;
            m.fade = if m.clip > 0 && !from_the_drawn_bow { 1.0 } else { 0.0 };
            m.clip = c;
            m.clip_t = 0.0;
        }
        m.under = 0;
        if (m.once > 0 || m.stance[0] > 0) && m.dying < 0.0 && moves {
            m.under = self.gait_of(m); // he strikes on the move, or a wall walks: the legs go on
            let g = &self.clips[m.under];
            if g.stride > 0.0 {
                m.under_u = (m.under_u + dt * (m.speed / (g.stride * m.pace)).min(MAX_RATE / g.length)).rem_euclid(1.0);
            }
        }
        if c == 0 {
            return;
        }
        let a = &self.clips[c];
        m.clip_t = if !a.looped {
            m.once_t
        } else if a.stride > 0.0 {
            (m.clip_t + dt * (m.speed / (a.stride * m.pace)).min(MAX_RATE / a.length) * a.length).rem_euclid(a.length)
        } else {
            (m.clip_t + dt).rem_euclid(a.length)
        };
    }

    /// A shooter changes weapons: half way through the clip, the hand at the belt, the other pair of arms is drawn.
    fn change_arms(&self, m: &mut Man) {
        let want = m.close > self.clock;
        if m.armed == want {
            return;
        }
        let clip = m.kit.switch;
        if clip == 0 {
            m.armed = want;
        } else if m.once == clip {
            if m.once_t >= 0.5 * self.clips[clip].length {
                m.armed = want;
            }
        } else if m.once == 0 || self.clips[m.once].rest {
            self.start(m, clip);
        }
    }

    /// The clip a man draws now: a climber climbs, a one-shot plays out, a wall holds its stance, else his motion decides.
    fn clip_of(&self, m: &Man) -> usize {
        if m.rig == Rig::None {
            0
        } else if m.dying >= 0.0 {
            if self.clips[m.once].hold { m.once } else { 0 }
        } else if m.climb_y >= 0.0 {
            self.climb
        } else if m.once > 0 {
            m.once
        } else if m.stance[0] > 0 {
            m.stance[0]
        } else {
            self.gait_of(m)
        }
    }

    fn gait_of(&self, m: &Man) -> usize {
        let v = if self.since_step > STALL { 0.0 } else { m.speed / m.base_speed };
        let steps = self.gaits.get(&(m.rig as u8)).map_or(&[][..], |g| g);
        steps.iter().rev().find(|g| v >= g.0).map_or(0, |g| g.1)
    }

    /// Where in its loop his clip starts: his own share of its length, so that a band is never in step.
    fn offset(&self, m: &Man) -> f64 {
        let a = &self.clips[m.clip];
        if m.clip > 0 && a.looped { m.phase / TAU * a.length } else { 0.0 }
    }

    fn share_of(&self, m: &Man) -> f64 {
        if m.clip == 0 {
            return 0.0;
        }
        let a = &self.clips[m.clip];
        let u = (m.clip_t + self.offset(m)) / a.length;
        if a.looped { u.rem_euclid(1.0) } else { u.clamp(0.0, 1.0) }
    }

    fn write(&mut self, m: &Man, b: Basis, body: bool) -> usize {
        // what the numbers mean: unit_anim.gdshaderinc
        let blend = if m.clip > 0 && m.under > 0 {
            m.under % self.clip_page + 64 * 15
        } else if m.clip > 0 && m.last_clip > 0 {
            m.last_clip % self.clip_page + 64 * (m.fade * 14.0).ceil() as usize
        } else {
            0
        };
        let other = if m.under > 0 { m.under_u } else { m.last_u };
        let code = (m.clip % self.clip_page + 64 * ((other * 32.0) as usize % 32)) as f32;
        let more = if m.rig == Rig::Man { // no wheels: his second page of clips, and what is cut off him
            let last = if m.under > 0 { m.under } else { m.last_clip };
            let over = if m.cut == 0 && m.creep > 0.0 { CREEP_CODE + (m.roll * CREEP_STEPS as f64) as usize % CREEP_STEPS } else { m.cut };
            (m.clip >= MORE) as i64 + 2 * (last >= MORE) as i64 + 4 * over as i64
        } else {
            (m.roll * ROLL_STEPS) as i64 % ROLL_STEPS as i64
        };
        let looks = m.tint + if m.flash_on { 8 } else { 0 } + 16 * more;
        let time = m.clip_t + self.offset(m);
        let g = if body { &mut self.bodies[m.group] } else { &mut self.groups[m.group] };
        let at = g.n * STRIDE;
        if at + STRIDE > g.buf.len() {
            g.buf.resize((g.buf.len() * 2).max(64 * STRIDE), 0.0);
        }
        let [r0, r1, r2] = b.rows;
        g.buf[at..at + STRIDE].copy_from_slice(&[
            r0.x, r0.y, r0.z, m.pos.x, //
            r1.x, r1.y, r1.z, m.pos.y, //
            r2.x, r2.y, r2.z, m.pos.z, //
            1.0, 1.0, 1.0, 1.0, //
            blend as f32 + if m.band == self.pointed { POINTED as f32 } else { 0.0 },
            looks as f32,
            if m.armed { -code } else { code },
            time as f32,
        ]);
        g.n += 1;
        g.dirty = true;
        g.n - 1
    }

    fn sink(&mut self, dt: f64) {
        for s in &mut self.sinking {
            let g = &mut self.bodies[s.group];
            g.buf[s.i * STRIDE + 7] -= (SINK_DEEP / SINK_TIME * dt) as f32;
            g.dirty = true;
            s.left -= dt;
        }
        while let Some(k) = self.sinking.iter().position(|s| s.left <= 0.0) {
            let s = self.sinking.remove(k);
            self.remove_body(s.group, s.i);
        }
    }

    /// The body nearest to `at` that is not on its way into the ground.
    fn body_at(&self, at: Vector2) -> Option<(usize, usize)> {
        let mut near = BODY_NEAR;
        let mut best = None;
        for (k, g) in self.bodies.iter().enumerate() {
            for (i, b) in g.buf.as_chunks::<STRIDE>().0.iter().take(g.n).enumerate() {
                let d = at.distance_to(Vector2::new(b[3], b[11]));
                let piece = b[18] == 0.0 && b[17] >= 16.0 * 4.0; // a head is nobody to raise
                if d < near && !piece && !self.sinking.iter().any(|s| s.group == k && s.i == i) {
                    near = d;
                    best = Some((k, i));
                }
            }
        }
        best
    }

    fn remove_body(&mut self, group: usize, i: usize) {
        let g = &mut self.bodies[group];
        g.n -= 1; // the last one takes its place
        g.buf.copy_within(g.n * STRIDE..(g.n + 1) * STRIDE, i * STRIDE);
        g.dirty = true;
        for s in self.sinking.iter_mut().filter(|s| s.group == group && s.i == g.n) {
            s.i = i;
        }
    }

    fn draw_rings(&mut self) {
        self.rings.clear();
        let Some(mut mesh) = self.ring_mesh.clone() else { return };
        if (mesh.get_instance_count() as usize) < self.selected.len() {
            mesh.set_instance_count(self.selected.len() as i32);
        }
        for n in 0..self.selected.len() {
            let k = self.place(self.selected[n]);
            if k == NONE || self.men[k].dying >= 0.0 {
                continue;
            }
            let mut lay = self.men[k].lay;
            let m = &self.men[k];
            if m.on_wall {
                lay = Basis::IDENTITY;
            } else if m.lay_at < self.stamp {
                lay = self.tilt(Vector2::new(m.pos.x, m.pos.z)); // the dear part: not all men in the same frame
                let next = self.stamp + RING_LAY - if m.lay_at < 0 { m.id % 3 } else { 0 };
                self.men[k].lay_at = next;
            }
            let m = &mut self.men[k];
            m.lay = lay;
            let wide = (m.radius * RING_WIDE) as f32;
            let at = Vector3::new(m.pos.x, m.pos.y + RING_LIFT, m.pos.z);
            let t = Transform3D::new(lay * Basis::from_scale(Vector3::new(wide, 1.0, wide)), at);
            mesh.set_instance_transform(self.rings.len() as i32, t);
            self.rings.push((m.id, t));
        }
        mesh.set_visible_instance_count(self.rings.len() as i32);
    }
}
