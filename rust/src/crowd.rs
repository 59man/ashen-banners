//! Who stands where: the men's places as plain numbers, and the two grids over them that answer the questions of a step
//! (the nearest foe, who is near, the push of a crowd). Filed anew at the start of every step (`file`).
use crate::band::Band;
use crate::data::*;
use crate::nav::NavGrid;
use crate::side::SimSide;
use crate::target::Filed;
use crate::think::Field;
use crate::unit::SimUnit;
use crate::walk::Walk;
use godot::classes::RandomNumberGenerator;
use godot::prelude::*;
use std::cell::{Cell, RefCell};
use std::collections::HashMap;

pub const CELL: f64 = 2.4; // crowd grid, every side together: at least twice the biggest radius (BattleSim.CELL)
const TARGET_CELL: f64 = 8.0; // coarse grid per side, for the nearest foe (BattleSim.TARGET_CELL)
const CAV_PREFERS_RANGED: f64 = 0.2; // cavalry scales the squared distance to shooters by this
pub const FOE_MARGIN: f64 = 0.3; // metres beyond touching at which a man in ranks no longer walks into a foe (BattleSim.FOE_MARGIN)
const NOBODY: i32 = -1;

pub struct Spot {
    pub pos: Vector2,
    pub out: Vector2, // a man in ranks: the way out of the foes he touched at his last think
    rad: f64,
    elbow: f64, // as rad, towards his own side (GameData.CLASSES elbow)
    side: i64,
    pub wall: i64, // 1 = on a wall (SimUnit.on_wall), 2 = on a ladder (climbing)
    pub dead: bool,
    shoots: bool, // cavalry hunts shooters and mages
}

/// The occupied target cells of a side; x0 > x1 when it has none.
#[derive(Clone, Copy)]
struct Span {
    x0: i64,
    y0: i64,
    x1: i64,
    y1: i64,
}

impl Span {
    const NONE: Self = Self { x0: 0, y0: 0, x1: -1, y1: -1 };

    fn empty(&self) -> bool {
        self.x0 > self.x1
    }

    /// The first and the last ring around (cx, cy) that touch it.
    fn first(&self, cx: i64, cy: i64) -> i64 {
        (self.x0 - cx).max(cx - self.x1).max(self.y0 - cy).max(cy - self.y1).max(0)
    }

    fn last(&self, cx: i64, cy: i64) -> i64 {
        (cx - self.x0).max(self.x1 - cx).max(cy - self.y0).max(self.y1 - cy)
    }
}

/// One search for the nearest foe.
struct Search<'a> {
    from: Vector2,
    cav: bool,
    top_only: bool,                              // a melee man on a wall-top: skips everyone on the ground
    sees: Option<Box<dyn FnMut(usize) -> bool + 'a>>, // a shooter: may he shoot this one
    best: i32,
    best_d: f64,
}

#[derive(Default)]
struct Scratch {
    found: Vec<(usize, f64)>, // every occupied cell visited (side * area + cell) and its squared distance, before the cavalry's factor
    ring_at: Vec<i64>,
    ring: Vec<usize>,
    cand: Vec<(i64, usize)>,
}

#[derive(GodotClass)]
#[class(no_init, base=RefCounted)]
pub struct Crowd {
    origin: Vector2,
    rng: Gd<RandomNumberGenerator>, // the battle's own
    pub units: Vec<Gd<SimUnit>>,
    pub spots: Vec<Spot>,
    pub bands: RefCell<HashMap<i64, Filed>>, // band key to its living men (target.rs)
    tw: i64, // target grid, cells across and down
    th: i64,
    // per side and cell the first unit id, then by unit id the next one; the second half of both files who stands on no wall, for a melee man on
    // the ground, who never picks one up there
    thead: Vec<i32>,
    tnext: Vec<i32>,
    filed: usize,
    spans: Vec<Span>,
    gw: i64, // crowd grid
    gh: i64,
    ghead: Vec<i32>,
    gnext: Vec<i32>,
    scratch: RefCell<Scratch>,
    layer: Cell<usize>, // the layer the last search read; foe_cell_within has always asked that one, a quirk kept so that battles stay the same
    /// Is anybody on a wall or a ladder?
    #[var]
    walled: bool,
    /// The longest squared distance a unit has moved in this step so far: how stale the grids are.
    #[var]
    pub asks: i64, // what `advance` stopped for
    pub walk: Walk,
    pub field: Field,
    pub sides: Vec<Gd<SimSide>>,
    pub town: crate::siege::Town,
    /// The time of the battle in seconds (BattleSim.time).
    #[var]
    pub time: f64,
    pub band_of: HashMap<i64, Gd<Band>>, // every regiment by its band key
    #[var]
    pub moved2: f64,
    /// The number of the step (BattleSim._step_index).
    #[var]
    pub step: i64,
    /// The last push: foes and friends (not himself) in the 3x3 crowd cells round the man.
    #[var]
    pub near_foes: i64,
    #[var]
    pub near_friends: i64,
}

pub fn d2(a: Vector2, b: Vector2) -> f64 {
    len2(a - b)
}

fn len2(d: Vector2) -> f64 {
    (d.x * d.x + d.y * d.y) as f64
}

fn unit(d: Vector2) -> Vector2 {
    let l = d.x * d.x + d.y * d.y;
    if l == 0.0 { d } else { d / l.sqrt() }
}

#[godot_api]
impl Crowd {
    /// What `advance` stops for.
    #[constant]
    pub const THINK: i64 = 0;
    #[constant]
    pub const STRIKE: i64 = 1;
    #[constant]
    pub const WALL: i64 = 2;
    #[constant]
    pub const DOOR: i64 = 3;
    #[constant]
    pub const STAIR: i64 = 4;
    #[constant]
    pub const FLEE: i64 = 5;
    #[constant]
    pub const LOST: i64 = 6;

    #[func]
    fn over(arena: Rect2, sides: i64, rng: Gd<RandomNumberGenerator>) -> Gd<Self> {
        // places stay inside the arena, so every cell index fits
        let across = |metres: f32, cell: f64| (metres as f64 / cell) as i64 + 1;
        let (tw, th) = (across(arena.size.x, TARGET_CELL), across(arena.size.y, TARGET_CELL));
        let (gw, gh) = (across(arena.size.x, CELL), across(arena.size.y, CELL));
        Gd::from_object(Self {
            origin: arena.position,
            rng,
            units: Vec::new(),
            spots: Vec::new(),
            bands: RefCell::default(),
            step: 0,
            asks: 0,
            walk: Walk::default(),
            field: Field::default(),
            sides: Vec::new(),
            town: Default::default(),
            time: 0.0,
            band_of: HashMap::new(),
            tw,
            th,
            thead: vec![NOBODY; (sides * tw * th * 2) as usize],
            tnext: Vec::new(),
            filed: 0,
            spans: vec![Span::NONE; sides as usize],
            gw,
            gh,
            ghead: vec![NOBODY; (gw * gh) as usize],
            gnext: Vec::new(),
            scratch: RefCell::default(),
            layer: Cell::new(0),
            walled: false,
            moved2: 0.0,
            near_foes: 0,
            near_friends: 0,
        })
    }

    /// Takes in a new unit; its id is its place in the list.
    #[func]
    fn add(&mut self, unit: Gd<SimUnit>) {
        let u = unit.bind();
        let r = rules();
        self.spots.push(Spot {
            pos: u.pos,
            out: Vector2::ZERO,
            rad: u.radius,
            elbow: u.radius.max(r.class_elbow.get(u.cls_name).copied().unwrap_or(0.0)),
            side: u.side,
            wall: 0,
            dead: false,
            shoots: u.cls_name == r.rng || u.mage,
        });
        drop(u);
        self.units.push(unit);
    }

    #[func]
    fn pos(&self, id: i64) -> Vector2 {
        self.spots[id as usize].pos
    }

    #[func]
    fn set_pos(&mut self, id: i64, to: Vector2) {
        self.spots[id as usize].pos = to;
    }

    #[func]
    fn rad(&self, id: i64) -> f64 {
        self.spots[id as usize].rad
    }

    #[func]
    fn side(&self, id: i64) -> i64 {
        self.spots[id as usize].side
    }

    #[func]
    fn shoots(&self, id: i64) -> bool {
        self.spots[id as usize].shoots
    }

    #[func]
    fn out(&self, id: i64) -> Vector2 {
        self.spots[id as usize].out
    }

    #[func]
    fn dead(&self, id: i64) -> bool {
        self.spots[id as usize].dead
    }

    #[func]
    fn set_dead(&mut self, id: i64) {
        self.spots[id as usize].dead = true;
    }

    /// 1 = on a wall, 2 = on a ladder, else 0.
    #[func]
    fn wall(&self, id: i64) -> i64 {
        self.spots[id as usize].wall
    }

    #[func]
    fn set_wall(&mut self, id: i64, to: i64) {
        self.spots[id as usize].wall = to;
    }

    #[func]
    fn anyone_on_a_wall(&self) -> bool {
        self.spots.iter().any(|s| s.wall == 1)
    }

    /// Both grids from the living units' places at the start of the step. Units are walked backwards and pushed to the
    /// front of their cell's list, so every list ends up in the units' order.
    #[func]
    fn file(&mut self) {
        self.thead.fill(NOBODY);
        self.ghead.fill(NOBODY);
        let n = self.units.len();
        self.filed = n;
        self.tnext.resize(n * 2, NOBODY);
        self.gnext.resize(n, NOBODY);
        self.moved2 = 0.0;
        self.spans.fill(Span { x0: self.tw, y0: self.th, x1: -1, y1: -1 });
        let low = self.thead.len() / 2;
        for i in (0..n).rev() {
            let u = self.units[i].bind();
            let gone = u.dead || u.structure; // a gate is in no grid
            let (p, side) = (u.pos, u.side);
            drop(u);
            self.spots[i].dead = gone;
            if gone {
                continue;
            }
            self.spots[i].pos = p;
            let (x, y) = self.cell(p, TARGET_CELL);
            let b = &mut self.spans[side as usize];
            *b = Span { x0: b.x0.min(x), y0: b.y0.min(y), x1: b.x1.max(x), y1: b.y1.max(y) };
            let c = (side * self.tw * self.th + y * self.tw + x) as usize;
            self.tnext[i] = std::mem::replace(&mut self.thead[c], i as i32);
            if self.walled && self.spots[i].wall == 0 {
                self.tnext[n + i] = std::mem::replace(&mut self.thead[low + c], i as i32);
            }
            let (x, y) = self.cell(p, CELL);
            let c = (y * self.gw + x) as usize;
            self.gnext[i] = std::mem::replace(&mut self.ghead[c], i as i32);
        }
    }

    /// Living units on the ground or a wall within `r` of `c`, by the crowd grid's order.
    #[func]
    fn near(&self, c: Vector2, r: f64) -> PackedInt32Array {
        let wide = Vector2::new((r + CELL) as f32, (r + CELL) as f32);
        self.square(c - wide, c + wide).filter(|&i| !self.spots[i].dead && d2(self.spots[i].pos, c).sqrt_f32() <= r).map(|i| i as i32).collect()
    }

    /// Living men of `side` within `r` of `c`, looked for only in the cells the circle was filed in.
    #[func]
    fn mates(&self, side: i64, c: Vector2, r: f64) -> PackedInt32Array {
        let wide = Vector2::new(r as f32, r as f32);
        self.square(c - wide, c + wide)
            .filter(|&i| self.spots[i].side == side && !self.spots[i].dead && d2(self.spots[i].pos, c) <= r * r)
            .map(|i| i as i32)
            .collect()
    }

    /// Push away from the overlapping units of `u`'s side on the same level (the ground, a wall-top or a ladder). Also counts
    /// the foes and friends in the 3x3 cells round it into near_foes / near_friends. For an engine own troops smaller than
    /// it make way: they are pushed off it, it rolls on.
    #[func]
    fn push(&mut self, u: Gd<SimUnit>) -> Vector2 {
        self.push_of(&u.bind())
    }

    /// Nearest living enemy to `from`, null when there is none; cavalry counts shooters as closer. A melee man on the
    /// ground never picks one on a wall. A caller that only keeps an answer within `lim` metres passes it, and gets null when
    /// nobody is that close. `top_only`: a melee man on a wall-top, who looks at nobody on the ground.
    #[func]
    fn nearest(&self, u: Gd<SimUnit>, from: Vector2, #[opt(default = f64::INFINITY)] lim: f64, #[opt(default = false)] top_only: bool) -> Option<Gd<SimUnit>> {
        let u = u.bind();
        self.search(&u, lim, Search { from, cav: u.cls_name == rules().cav, top_only, sees: None, best: NOBODY, best_d: f64::INFINITY })
    }

    /// By plain distance, for morale (calm, running away, rallying): a rider's answer is as near as a spearman's.
    #[func]
    fn nearest_foe(&self, u: Gd<SimUnit>, from: Vector2, #[opt(default = f64::INFINITY)] lim: f64) -> Option<Gd<SimUnit>> {
        self.search(&u.bind(), lim, Search { from, cav: false, top_only: false, sees: None, best: NOBODY, best_d: f64::INFINITY })
    }

    /// The nearest `u` can shoot from where he stands: over no wall by `nav` (null: there is none), or with arcing fire
    /// at one within `reach` (BattleSim.can_shoot).
    #[func]
    fn nearest_mark(&self, u: Gd<SimUnit>, lim: f64, reach: f64, nav: Option<Gd<NavGrid>>) -> Option<Gd<SimUnit>> {
        let u = u.bind();
        let sees = nav.filter(|_| !u.structure && !u.on_wall).map(|mut nav| {
            let (at, arc) = (u.pos, u.arc);
            Box::new(move |o: usize| {
                let t = self.units[o].bind();
                t.on_wall || t.structure || nav.bind_mut().line_clear(at, t.pos) || (arc && d2(at, t.pos).sqrt_f32() <= reach + t.radius)
            }) as Box<dyn FnMut(usize) -> bool>
        });
        self.search(&u, lim, Search { from: u.pos, cav: u.cls_name == rules().cav, top_only: false, sees, best: NOBODY, best_d: f64::INFINITY })
    }

    /// True if a target cell of some side other than `side` comes within `r` metres of `from`.
    #[func]
    fn foe_cell_within(&self, side: i64, from: Vector2, r: f64) -> bool {
        self.cell_near(side, from, r)
    }
}

/// Godot measures in 32 bits: the root of a squared distance is rounded to them too.
trait Root {
    fn sqrt_f32(self) -> f64;
}

impl Root for f64 {
    fn sqrt_f32(self) -> f64 {
        (self as f32).sqrt() as f64
    }
}

impl Crowd {
    /// Grid cell of `p` for a grid of `size` metres anchored at the arena's corner.
    fn cell(&self, p: Vector2, size: f64) -> (i64, i64) {
        let c = (p - self.origin) / size as f32;
        (c.x.floor() as i64, c.y.floor() as i64)
    }

    pub fn cell_near(&self, side: i64, from: Vector2, r: f64) -> bool {
        self.any_cell_within(side, from, r, self.layer.get())
    }

    pub fn push_of(&mut self, u: &SimUnit) -> Vector2 {
        let id = u.id as usize;
        let ranked = u.rank >= 0 && !u.engine;
        let own = if u.engine { u.radius } else { self.spots[id].elbow };
        let level = self.spots[id].wall;
        let (cx, cy) = self.cell(u.pos, CELL);
        let (mut push, mut out) = (Vector2::ZERO, Vector2::ZERO);
        let (mut foes, mut friends) = (0, 0);
        for x in (cx - 1).max(0)..(cx + 2).min(self.gw) {
            for y in (cy - 1).max(0)..(cy + 2).min(self.gh) {
                let mut i = self.ghead[(y * self.gw + x) as usize];
                while i != NOBODY {
                    let o = i as usize;
                    i = self.gnext[o];
                    let s = &self.spots[o];
                    if o == id || s.dead || (self.walled && s.wall != level) {
                        continue;
                    }
                    let d = u.pos - s.pos;
                    let apart = len2(d);
                    if s.side != u.side {
                        foes += 1;
                        // a man in ranks collides with foes (phase E Ruling 5): blocks stop each other
                        let m = u.radius + s.rad + FOE_MARGIN;
                        if ranked && apart < m * m && d != Vector2::ZERO {
                            out += unit(d);
                            if apart < (m - FOE_MARGIN) * (m - FOE_MARGIN) {
                                push += unit(d); // overlapping a foe: pushed off him like off a friend
                            }
                        }
                        continue;
                    }
                    friends += 1;
                    let m = own + if u.engine { s.rad } else { s.elbow };
                    if apart < m * m && (!u.engine || s.rad >= u.radius) {
                        push += if d != Vector2::ZERO {
                            unit(d)
                        } else {
                            let a = (self.rng.randf() as f64 * std::f64::consts::TAU) as f32;
                            Vector2::new(a.cos(), a.sin())
                        };
                    }
                }
            }
        }
        self.near_foes = foes;
        self.near_friends = friends;
        if !u.engine {
            self.spots[id].out = unit(out);
        }
        push
    }

    /// `nearest_foe` for the core.
    pub fn any_foe(&self, u: &SimUnit, from: Vector2, lim: f64) -> Option<Gd<SimUnit>> {
        self.search(u, lim, Search { from, cav: false, top_only: false, sees: None, best: NOBODY, best_d: f64::INFINITY })
    }

    /// `nearest` for the core's own questions.
    pub fn foe_by(&self, u: &SimUnit, from: Vector2, lim: f64) -> Option<Gd<SimUnit>> {
        self.search(u, lim, Search { from, cav: u.cls_name == rules().cav, top_only: false, sees: None, best: NOBODY, best_d: f64::INFINITY })
    }

    /// Everybody filed in the crowd cells from the one of `lo` to the one of `hi`.
    fn square(&self, lo: Vector2, hi: Vector2) -> impl Iterator<Item = usize> + '_ {
        let ((x0, y0), (x1, y1)) = (self.cell(lo, CELL), self.cell(hi, CELL));
        let cells = (x0.max(0)..(x1 + 1).min(self.gw)).flat_map(move |x| (y0.max(0)..(y1 + 1).min(self.gh)).map(move |y| (x, y)));
        cells.flat_map(move |(x, y)| {
            let next = |i: i32| (i != NOBODY).then_some(i as usize);
            std::iter::successors(next(self.ghead[(y * self.gw + x) as usize]), move |&i| next(self.gnext[i]))
        })
    }

    fn any_cell_within(&self, side: i64, from: Vector2, r: f64, layer: usize) -> bool {
        let (cx, cy) = self.cell(from, TARGET_CELL);
        let mut ring = Vec::new();
        for (s, span) in self.spans.iter().enumerate() {
            if s as i64 == side || span.empty() {
                continue;
            }
            for k in span.first(cx, cy)..=span.last(cx, cy) {
                if (k - 1) as f64 * TARGET_CELL > r {
                    break;
                }
                self.ring(s, cx, cy, k, layer, &mut ring);
                for &c in &ring {
                    let (x, y) = (c as i64 % self.tw, c as i64 / self.tw);
                    let lo = self.origin + Vector2::new(x as f32, y as f32) * TARGET_CELL as f32;
                    let off = |lo: f32, at: f32| ((lo - at) as f64).max(at as f64 - lo as f64 - TARGET_CELL).max(0.0);
                    let (dx, dy) = (off(lo.x, from.x), off(lo.y, from.y));
                    if dx * dx + dy * dy <= r * r {
                        return true;
                    }
                }
            }
        }
        false
    }

    /// Occupied cells (in the layer) of side `s` exactly `k` cells (Chebyshev) from (cx, cy), inside its occupied box.
    fn ring(&self, s: usize, cx: i64, cy: i64, k: i64, layer: usize, out: &mut Vec<usize>) {
        out.clear();
        let b = self.spans[s];
        let base = layer + s * (self.tw * self.th) as usize;
        let mut look = |x: i64, y: i64| {
            let c = (y * self.tw + x) as usize;
            if self.thead[base + c] != NOBODY {
                out.push(c);
            }
        };
        for y in [cy - k, cy + k] {
            if y >= b.y0 && y <= b.y1 {
                (((cx - k).max(b.x0))..=((cx + k).min(b.x1))).for_each(|x| look(x, y));
            }
            if k == 0 {
                return;
            }
        }
        for x in [cx - k, cx + k] {
            if x >= b.x0 && x <= b.x1 {
                (((cy - k + 1).max(b.y0))..=((cy + k - 1).min(b.y1))).for_each(|y| look(x, y));
            }
        }
    }

    /// The nearest of the cells first (ties: the one that filled earliest), then each other cell whose closest edge, times
    /// the cavalry's factor, could still beat the best found. Rings of cells round `from`, cut to each side's occupied
    /// box, find those cells without visiting the rest. A cell's order is side * units + its lowest unit id.
    /// ponytail: a unit far from the enemy still scans whole 8 m front cells. Cells are stale by up to sqrt(moved2) and the
    /// answer depends on that, so smaller cells or a quicker search change results; a rule change is the way down.
    fn search(&self, u: &SimUnit, lim: f64, mut q: Search) -> Option<Gd<SimUnit>> {
        let low = self.walled && !u.ranged && !q.top_only; // a wall-top melee search needs everyone
        let (layer, next) = if low { (self.thead.len() / 2, self.filed) } else { (0, 0) };
        self.layer.set(layer);
        // a unit is at most sqrt(moved2) from the cell it was filed in, plus float rounding
        if lim < f64::INFINITY && !self.any_cell_within(u.side, q.from, lim + self.moved2.sqrt() + 0.01, layer) {
            return None;
        }
        let p = (q.from - self.origin) / TARGET_CELL as f32 - Vector2::new(0.5, 0.5); // in cells, relative to cell centres
        let f = if q.cav { CAV_PREFERS_RANGED } else { 1.0 };
        let (cx, cy) = ((p.x as f64 + 0.5).floor() as i64, (p.y as f64 + 0.5).floor() as i64); // so a cell k rings out has dx or dy >= k - 1
        let n = self.units.len() as i64;
        let area = (self.tw * self.th) as usize;
        let lb = TARGET_CELL * TARGET_CELL * 0.999; // (k - 1)^2 times this is below every distance k rings out
        let edge = |c: usize| {
            let dx = (((c as i64 % self.tw) as f64 - p.x as f64).abs() - 0.5).max(0.0);
            let dy = (((c as i64 / self.tw) as f64 - p.y as f64).abs() - 0.5).max(0.0);
            (dx * dx + dy * dy) * (TARGET_CELL * TARGET_CELL)
        };
        let order = |at: usize| (at / area) as i64 * n + self.thead[layer + at] as i64;
        let past = |k: i64| (k - 1) as f64 * (k - 1) as f64 * lb;
        let mut guard = self.scratch.borrow_mut();
        let Scratch { found, ring_at, ring, cand } = &mut *guard;
        found.clear();
        ring_at.clear();
        let mut first: Option<(usize, f64, i64)> = None; // place in found, distance, order
        for (s, span) in self.spans.iter().enumerate() {
            ring_at.push(0);
            if s as i64 == u.side || span.empty() {
                continue;
            }
            let mut k = span.first(cx, cy);
            while k <= span.last(cx, cy) && !(k >= 2 && past(k) > first.map_or(f64::INFINITY, |b| b.1)) {
                self.ring(s, cx, cy, k, layer, ring);
                for &c in ring.iter() {
                    let (at, d) = (s * area + c, edge(c));
                    if first.is_none_or(|b| d < b.1 || (d == b.1 && order(at) < b.2)) {
                        first = Some((found.len(), d, order(at)));
                    }
                    found.push((at, d));
                }
                k += 1;
            }
            ring_at[s] = k;
        }
        let first = first?.0;
        self.scan(&mut q, layer + found[first].0, next);
        for (s, span) in self.spans.iter().enumerate() {
            // the rings the first pass stopped short of that could still hold a nearer unit
            if s as i64 == u.side || span.empty() {
                continue;
            }
            let mut k = ring_at[s];
            while k <= span.last(cx, cy) && !(k >= 2 && past(k) * f >= q.best_d) {
                self.ring(s, cx, cy, k, layer, ring);
                found.extend(ring.iter().map(|&c| (s * area + c, edge(c))));
                k += 1;
            }
        }
        let bound = |j: usize| (found[j].1 * f) as f32 as f64; // 32 bits, as the first version of this search stored it
        cand.clear();
        cand.extend((0..found.len()).filter(|&j| j != first && bound(j) < q.best_d).map(|j| (order(found[j].0), j)));
        cand.sort_unstable();
        for &(_, j) in cand.iter() {
            if bound(j) < q.best_d {
                self.scan(&mut q, layer + found[j].0, next);
            }
        }
        (q.best != NOBODY).then(|| self.units[q.best as usize].clone())
    }

    /// One target cell's list into the best found so far.
    fn scan(&self, q: &mut Search, cell: usize, next: usize) {
        let mut i = self.thead[cell];
        while i != NOBODY {
            let o = i as usize;
            i = self.tnext[next + o];
            let s = &self.spots[o];
            if s.dead || (q.top_only && s.wall == 0) {
                continue;
            }
            let mut d = d2(q.from, s.pos);
            if q.cav && s.shoots {
                d *= CAV_PREFERS_RANGED;
            }
            // the line test last, only for a foe that would be the new best
            if d < q.best_d && q.sees.as_mut().is_none_or(|sees| sees(o)) {
                q.best_d = d;
                q.best = o as i32;
            }
        }
    }
}
