//! Blocked ground and path finding on a grid of CELL metres over the arena. Walls, gates and buildings are rects of
//! blocked cells; nobody stands in one. Paths are shared: units in the same PATH_CELL cell going to the same PATH_CELL
//! cell use one cached path, and at most PATHS_PER_STEP new paths are made per step. Free cells are labelled by
//! connected region, so an unreachable goal is known at once instead of by a search of the whole grid.
//! Deterministic: no randomness, no unordered iteration. The search itself is Godot's AStarGrid2D.
use godot::classes::AStarGrid2D;
use godot::classes::a_star_grid_2d::DiagonalMode;
use godot::prelude::*;
use std::collections::HashMap;
use std::rc::Rc;

const CELL: f64 = 2.0;
const PATH_CELL: f64 = 8.0;
const LOOK_AHEAD: usize = 4; // path points past the nearest one a unit may head for
const MAX_CACHED: usize = 4096; // the cache is dropped whole when it grows past this
const NOWHERE: Vector2 = Vector2::new(f32::INFINITY, f32::INFINITY);

#[derive(GodotClass)]
#[class(no_init, base=RefCounted)]
pub struct NavGrid {
    origin: Vector2,
    w: i64, // cells across and down
    h: i64,
    count: Vec<i32>, // per cell, how many blocked rects cover it (overlapping rects unblock separately)
    /// Rebuilt after set_blocked, when next needed: per cell, its connected region of free cells (-1 when blocked), and
    /// its clearance, the distance in cells (Chebyshev) to the nearest blocked cell (0 when blocked).
    region: Vec<i32>,
    clear: Vec<i32>,
    dirty: bool,
    astar: Gd<AStarGrid2D>,
    pw: i64, // PATH_CELL cells across and down
    ph: i64,
    mixed: Vec<bool>, // per PATH_CELL cell: a blocked cell lies in it (BUG-35: goals there are keyed finely)
    paths: HashMap<i64, Rc<Vec<Vector2>>>, // by key(): cell centres; empty = no path
    made: i64,
}

#[godot_api]
impl NavGrid {
    #[constant]
    const CELL: i64 = CELL as i64; // metres
    #[constant]
    const PATHS_PER_STEP: i64 = 24;

    #[func]
    fn over(arena: Rect2) -> Gd<Self> {
        let across = |metres: f32, cell: f64| (metres as f64 / cell).ceil() as i64;
        let (w, h) = (across(arena.size.x, CELL).max(1), across(arena.size.y, CELL).max(1));
        let (pw, ph) = (across(arena.size.x, PATH_CELL) + 1, across(arena.size.y, PATH_CELL) + 1);
        let cell = Vector2::new(CELL as f32, CELL as f32);
        let mut astar = AStarGrid2D::new_gd();
        astar.set_region(Rect2i::from_components(0, 0, w as i32, h as i32));
        astar.set_cell_size(cell);
        astar.set_offset(arena.position + cell * 0.5); // point positions are cell centres
        astar.set_diagonal_mode(DiagonalMode::ONLY_IF_NO_OBSTACLES);
        astar.set_jumping_enabled(true); // jump points: quicker, and sparse paths (straight runs between points)
        astar.update();
        let n = (w * h) as usize;
        Gd::from_object(Self {
            origin: arena.position,
            w,
            h,
            count: vec![0; n],
            region: vec![0; n],
            clear: vec![0; n],
            dirty: true,
            astar,
            pw,
            ph,
            mixed: vec![false; (pw * ph) as usize],
            paths: HashMap::new(),
            made: 0,
        })
    }

    /// Blocks (or unblocks) every cell `rect` touches. Clears the path cache.
    #[func]
    fn set_blocked(&mut self, rect: Rect2, on: bool) {
        let a = (rect.position - self.origin) / CELL as f32;
        let b = (rect.position + rect.size - self.origin) / CELL as f32;
        for y in (a.y.floor() as i64).max(0)..(b.y.ceil() as i64).min(self.h) {
            for x in (a.x.floor() as i64).max(0)..(b.x.ceil() as i64).min(self.w) {
                let n = &mut self.count[(y * self.w + x) as usize];
                *n = (*n + if on { 1 } else { -1 }).max(0);
                let solid = *n > 0;
                self.astar.set_point_solid_ex(Vector2i::new(x as i32, y as i32)).solid(solid).done();
            }
        }
        self.paths.clear();
        self.dirty = true;
    }

    /// True in a blocked cell. A point outside the arena counts as the edge cell it is clamped to, as units are.
    #[func]
    pub fn is_blocked(&self, p: Vector2) -> bool {
        self.count[self.index(p)] > 0
    }

    /// True if no point along the line from `a` to `b` (both ends included) is blocked: sampled every CELL / 2 metres
    /// next to blocked ground, and in longer steps where the clearance shows every cell within reach is free.
    #[func]
    pub fn line_clear(&mut self, a: Vector2, b: Vector2) -> bool {
        if self.dirty {
            self.rebuild();
        }
        let length = a.distance_to(b);
        let dir = if length > 0.0 { (b - a) / length } else { Vector2::ZERO };
        let mut t = 0.0;
        while t < length as f64 {
            let k = self.clear[self.index(a + dir * t as f32)];
            if k == 0 {
                return false;
            }
            t += if k > 1 { (k - 1) as f64 * CELL } else { CELL * 0.5 }; // every point that close is in a cell within k - 1 of this one
        }
        !self.is_blocked(b)
    }

    /// Centre of the free cell nearest `p` (ties: the first in ring order); `p`'s own cell if it is free.
    /// Vector2.INF if every cell is blocked.
    #[func]
    pub fn nearest_free(&self, p: Vector2) -> Vector2 {
        let c = self.cell(p, CELL, self.w, self.h);
        let mut best = NOWHERE;
        let mut bd = f64::INFINITY;
        for k in 0..self.w.max(self.h) {
            let near = (k as f64 - 0.5) * CELL;
            if near * near > bd {
                break; // every cell k rings out is at least (k - 0.5) cells away
            }
            for y in c.1 - k..=c.1 + k {
                let edge = y == c.1 - k || y == c.1 + k;
                let mut x = c.0 - k;
                while x <= c.0 + k {
                    if x >= 0 && y >= 0 && x < self.w && y < self.h && self.count[(y * self.w + x) as usize] == 0 {
                        let half = Vector2::new(CELL as f32, CELL as f32) * 0.5;
                        let q = self.origin + half + Vector2::new(x as f32, y as f32) * CELL as f32;
                        let d = p.distance_squared_to(q) as f64;
                        if d < bd {
                            bd = d;
                            best = q;
                        }
                    }
                    x += if edge || k == 0 { 1 } else { 2 * k };
                }
            }
        }
        best
    }

    /// Where a unit at `from` should head to reach `to`: `to` itself if the line is clear; else the farthest of the next
    /// LOOK_AHEAD points of the cached path that `from` can see; Vector2.INF if no path exists; `to` when this step's budget
    /// of new paths is spent (the unit slides along the wall and asks again at its next think; waiting in place instead stalled
    /// the defence preset, BUG-35).
    /// A goal in blocked ground (a gate, a wall) is reached as near as the free ground allows.
    #[func]
    pub fn waypoint(&mut self, from: Vector2, to: Vector2) -> Vector2 {
        if self.line_clear(from, to) {
            return to;
        }
        let a = self.index(if self.is_blocked(from) { self.nearest_free(from) } else { from });
        let r = self.region[a];
        let mut b = self.index(to);
        let wet = self.count[b] > 0;
        if wet {
            // a goal in blocked ground: back from it towards `from`, the first cell of r
            let n = ((to.distance_to(from) as f64 / (CELL * 0.5)).ceil() as i64).max(1);
            for i in 0..=n {
                b = self.index(to.lerp(from, (i as f64 / n as f64) as f32));
                if self.region[b] == r {
                    break;
                }
            }
            if self.region[b] != r {
                b = a;
            }
        }
        if self.region[b] != r {
            return NOWHERE;
        }
        let place = |p| {
            let (x, y) = self.cell(p, PATH_CELL, self.pw, self.ph);
            (y * self.pw + x) as usize
        };
        let (tc, fc) = (place(to), place(from));
        // a shared path first; when `from` sees none of it (it came from across a wall in the same PATH_CELL cell), a path of its own
        for (cell, own) in [(fc, false), (a, true)] {
            let Some(path) = self.path(self.key(cell, tc, own, wet, b), a, b) else { return to };
            let seen = self.visible(&path, from);
            if seen != NOWHERE || path.is_empty() {
                return seen;
            }
            if own {
                return path[(nearest(&path, from) + 1).min(path.len() - 1)];
            }
        }
        unreachable!()
    }

    /// Resets the budget of new paths; call at the start of every step.
    #[func]
    pub fn begin_step(&mut self) {
        self.made = 0;
    }

    /// New paths made in this step.
    #[func]
    fn paths_made(&self) -> i64 {
        self.made
    }

    /// For the tests: the region of every cell.
    #[func]
    fn regions(&mut self) -> PackedInt32Array {
        if self.dirty {
            self.rebuild();
        }
        PackedInt32Array::from(self.region.as_slice())
    }
}

impl NavGrid {
    /// The cached path for `key`, made from cell `a` to cell `b` if missing; None when the budget is spent.
    fn path(&mut self, key: i64, a: usize, b: usize) -> Option<Rc<Vec<Vector2>>> {
        if let Some(path) = self.paths.get(&key) {
            return Some(path.clone());
        }
        if self.made >= Self::PATHS_PER_STEP {
            return None;
        }
        self.made += 1;
        if self.paths.len() >= MAX_CACHED {
            self.paths.clear();
        }
        let id = |i: usize| Vector2i::new((i as i64 % self.w) as i32, (i as i64 / self.w) as i32);
        let path = Rc::new(self.astar.get_point_path(id(a), id(b)).to_vec());
        self.paths.insert(key, path.clone());
        Some(path)
    }

    /// Clearance by a breadth-first search out from every blocked cell (8 neighbours), then regions by a flood fill from
    /// each unlabelled free cell in index order (4 neighbours: a diagonal step needs both of them free anyway).
    /// Runs once at the start and after each set_blocked (a gate breaking).
    fn rebuild(&mut self) {
        self.dirty = false;
        let (w, h) = (self.w as usize, self.h as usize);
        let mut queue = Vec::with_capacity(w * h);
        self.clear.fill((w + h) as i32);
        self.mixed.fill(false);
        for i in 0..w * h {
            if self.count[i] > 0 {
                self.clear[i] = 0;
                let part = (PATH_CELL / CELL) as usize;
                self.mixed[i / w / part * self.pw as usize + i % w / part] = true;
                queue.push(i);
            }
        }
        let mut head = 0;
        while head < queue.len() {
            let i = queue[head];
            head += 1;
            let (x, y) = (i % w, i / w);
            let d = self.clear[i] + 1;
            for yy in y.saturating_sub(1)..(y + 2).min(h) {
                for xx in x.saturating_sub(1)..(x + 2).min(w) {
                    let j = yy * w + xx;
                    if self.clear[j] > d {
                        self.clear[j] = d;
                        queue.push(j);
                    }
                }
            }
        }
        self.region.fill(-1);
        let mut r = 0;
        for start in 0..w * h {
            if self.count[start] > 0 || self.region[start] != -1 {
                continue;
            }
            self.region[start] = r;
            queue.clear();
            queue.push(start);
            while let Some(i) = queue.pop() {
                let x = i % w;
                let sides = [(x > 0, i.wrapping_sub(1)), (x < w - 1, i + 1), (i >= w, i.wrapping_sub(w)), (i + w < w * h, i + w)];
                for (there, j) in sides {
                    if there && self.clear[j] > 0 && self.region[j] == -1 {
                        self.region[j] = r;
                        queue.push(j);
                    }
                }
            }
            r += 1;
        }
    }

    /// The farthest of the path's point nearest `from` and the LOOK_AHEAD after it that `from` can see; NOWHERE if none.
    fn visible(&mut self, path: &[Vector2], from: Vector2) -> Vector2 {
        if path.is_empty() {
            return NOWHERE;
        }
        let i = nearest(path, from);
        let last = (i + LOOK_AHEAD).min(path.len() - 1);
        path[i..=last].iter().rev().copied().find(|&p| self.line_clear(from, p)).unwrap_or(NOWHERE)
    }

    /// Shared paths are keyed by the PATH_CELL cells of both ends; a unit's own path by its CELL cell instead. A goal in
    /// blocked ground (`wet`) has keys of its own: its path stops short on this side, and one cached for it must never
    /// serve a free goal in the same PATH_CELL cell (phase E: a slot walking off a river left a man on the bank for good).
    /// BUG-35: a goal in a PATH_CELL cell that holds blocked ground is keyed by its own CELL cell `b`, since two goals there
    /// may lie either side of a thin wall and must not share a path.
    fn key(&self, from_cell: usize, to: usize, own: bool, wet: bool, b: usize) -> i64 {
        let fine = self.mixed[to];
        let code = if fine { b } else { to } as i64;
        ((from_cell as i64 * self.w * self.h + code) << 3) | (fine as i64) << 2 | (wet as i64) << 1 | own as i64
    }

    fn index(&self, p: Vector2) -> usize {
        let at = |v: f32, o: f32, n: i64| (((v as f64 - o as f64) / CELL).floor() as i64).clamp(0, n - 1);
        (at(p.y, self.origin.y, self.h) * self.w + at(p.x, self.origin.x, self.w)) as usize
    }

    fn cell(&self, p: Vector2, size: f64, w: i64, h: i64) -> (i64, i64) {
        let c = (p - self.origin) / size as f32;
        ((c.x.floor() as i64).clamp(0, w - 1), (c.y.floor() as i64).clamp(0, h - 1))
    }
}

fn nearest(path: &[Vector2], p: Vector2) -> usize {
    let mut best = (0, f32::INFINITY);
    for (i, q) in path.iter().enumerate() {
        let d = p.distance_squared_to(*q);
        if d < best.1 {
            best = (i, d);
        }
    }
    best.0
}
