//! A regiment's ranks and files: who stands in them, who steps up, who comes back (Formations).
use crate::band::Band;
use crate::crowd::*;
use crate::target::CHARGE;
use crate::unit::{NOWHERE, SimUnit};
use godot::prelude::*;

#[godot_api(secondary)]
impl SimUnit {
    /// He stands at place `i` of a regiment `w` files wide.
    #[func]
    pub fn set_place(&mut self, i: i64, w: i64) {
        self.rank = i / w;
        self.file = i % w;
    }

    /// He stands in no ranks.
    #[func]
    pub fn leave_ranks(&mut self) {
        self.rank = -1;
        self.file = -1;
        self.rank_face = Vector2::ZERO;
    }
}

type Men = Vec<Gd<SimUnit>>;

fn men_of(list: &VarArray) -> Men {
    list.iter_shared().map(|u| u.to()).collect()
}

/// Puts `ids` back into the regiment's own list, which others may hold.
fn write(band: &mut Band, ids: &[i64]) {
    band.ranks.clear();
    band.ranks.extend(ids.iter().copied());
}

#[godot_api(secondary)]
impl Crowd {
    /// The rectangles of a siege's town: inside the walls, the gateways, the breaches. None in a field battle.
    #[func]
    fn set_town(&mut self, rects: Array<Rect2>) {
        self.town = rects.iter_shared().collect();
    }

    #[func]
    pub fn in_town(&self, p: Vector2) -> bool {
        crate::ground::inside(&self.town, p)
    }

    /// Does he stand in the ranks of `band`? (Formations.in_ranks)
    #[func]
    fn in_block(&self, u: Gd<SimUnit>, band: Gd<Band>) -> bool {
        self.ranked(&u.bind(), &band.bind())
    }

    fn ranked(&self, u: &SimUnit, band: &Band) -> bool {
        (band.order != CHARGE || band.rigid)
            && !(u.dead || u.routed || u.went_down)
            && self.spots[u.id as usize].wall == 0
            && u.stair <= 0.0
            && u.up_to == NOWHERE
            && u.column < 0
            && !self.in_town(u.pos)
            && !self.in_town(band.goal)
    }

    /// How many of the band's men stand in its ranks.
    #[func]
    fn ranked_men(&self, band: Gd<Band>) -> i64 {
        let band = band.bind();
        band.men.iter_shared().filter(|u| self.ranked(&u.bind(), &band)).count() as i64
    }

    /// The band's living men, in the order of its list.
    #[func]
    fn living(&self, band: Gd<Band>) -> VarArray {
        band.bind().men.iter_shared().filter(|u| !u.bind().dead).map(|u| u.to_variant()).collect()
    }

    /// The living men of `side` who wait on the ground in a ladder's column: ladder to its men.
    #[func]
    fn columns(&self, side: i64) -> VarDictionary {
        let mut out = VarDictionary::new();
        for g in &self.units {
            let u = g.bind();
            if u.side == side && u.band >= 0 && u.column >= 0 && !u.dead && !u.routed && self.spots[u.id as usize].wall == 0 {
                let mut men: VarArray = out.get(u.column).map_or_else(VarArray::new, |v| v.to());
                men.push(g);
                out.set(u.column, &men);
            }
        }
        out
    }

    /// The man at place `i` leaves the ranks `r`, `w` files wide: the men behind him in his file each step up, and the last man of all fills
    /// the hole at the back of that file, so a regiment loses depth before width.
    fn drop_out(&self, r: &mut Vec<i64>, i: usize, w: usize) {
        let man = |id: i64| self.units[id as usize].clone();
        man(r[i]).bind_mut().leave_ranks();
        let last = r.len() - 1;
        let mut j = i;
        while j + w <= last {
            r[j] = r[j + w];
            man(r[j]).bind_mut().set_place(j as i64, w as i64);
            j += w;
        }
        if j != last {
            r[j] = r[last];
            man(r[j]).bind_mut().set_place(j as i64, w as i64);
        }
        r.pop();
    }

    /// Drops from the band's ranks whoever may not `stay`.
    fn weed(&self, band: &mut Band, stay: impl Fn(&SimUnit, &Band) -> bool) -> Vec<i64> {
        let mut r: Vec<i64> = band.ranks.iter_shared().collect();
        let (n, mut i) = (r.len(), 0);
        while i < r.len() {
            if stay(&self.units[r[i] as usize].bind(), band) {
                i += 1;
            } else {
                self.drop_out(&mut r, i, band.width as usize);
            }
        }
        if r.len() != n {
            write(band, &r);
            band.dirty = true;
        }
        r
    }

    /// Closes the band's ranks over its dead and routed men (Formations.step_up).
    #[func]
    fn step_up(&self, mut band: Gd<Band>) {
        self.weed(&mut band.bind_mut(), |u, _| !(u.dead || u.routed));
    }

    /// Nobody of the band stands in ranks any more.
    #[func]
    fn loosen(&self, mut band: Gd<Band>) {
        let mut band = band.bind_mut();
        for id in band.ranks.iter_shared() {
            self.units[id as usize].clone().bind_mut().leave_ranks();
        }
        band.ranks.clear();
    }

    /// Every ranked man takes his place in a band now `w` files wide.
    #[func]
    fn set_width(&self, mut band: Gd<Band>, w: i64) {
        let w = w.max(1);
        let mut band = band.bind_mut();
        if band.width == w {
            return;
        }
        band.width = w;
        for (i, id) in band.ranks.iter_shared().enumerate() {
            self.units[id as usize].clone().bind_mut().set_place(i as i64, w);
        }
        band.dirty = true;
    }

    /// The band forms from its men of `list` who stand in ranks, in that order (Formations.form).
    #[func]
    fn form(&self, band: Gd<Band>, list: VarArray) {
        self.loosen(band.clone());
        let mut band = band;
        let mut band = band.bind_mut();
        let mut r = Vec::new();
        for mut g in men_of(&list) {
            let mut u = g.bind_mut();
            if self.ranked(&u, &band) {
                u.set_place(r.len() as i64, band.width);
                r.push(u.id);
            }
        }
        write(&mut band, &r);
        band.dirty = true;
    }

    /// Brings the band's ranks up to date with its living men `list` (Formations.sync) and finds its pace. `row`: the metres between two ranks.
    /// Gives back the men who stand loose on the ground.
    #[func]
    fn keep_ranks(&self, mut band: Gd<Band>, list: VarArray, row: f64) -> VarArray {
        let mut band = band.bind_mut();
        let mut r = self.weed(&mut band, |u, b| self.ranked(u, b));
        let (mut new, mut loose) = (Men::new(), VarArray::new());
        for g in men_of(&list) {
            let u = g.bind();
            if u.rank >= 0 {
                continue;
            }
            if self.ranked(&u, &band) {
                new.push(g.clone());
            } else if !u.routed && self.spots[u.id as usize].wall == 0 && u.stair <= 0.0 && u.up_to == NOWHERE && u.column < 0 {
                loose.push(&g);
            }
        }
        if !new.is_empty() {
            if r.is_empty() {
                if band.goal_facing != Vector2::ZERO {
                    band.facing = band.goal_facing; // a crowd has no facing: it forms up facing its goal's way at once
                }
                line_up(&mut band, &mut new, row, 0.0);
            }
            for g in &mut new {
                let mut u = g.bind_mut();
                u.set_place(r.len() as i64, band.width);
                r.push(u.id);
            }
            write(&mut band, &r);
            band.dirty = true;
        }
        let pace = r.iter().map(|&id| self.units[id as usize].bind().pace).fold(f64::INFINITY, f64::min);
        band.pace = if pace < f64::INFINITY { pace } else { 0.0 };
        loose
    }

    /// The band faces `facing` at once, each man the nearest place in the new front (Formations.turn_to); not while one of them is in a melee.
    #[func]
    fn turn_about(&self, mut band: Gd<Band>, facing: Vector2, row: f64, skew: f64) {
        let mut band = band.bind_mut();
        let mut men: Men = band.ranks.iter_shared().map(|id| self.units[id as usize].clone()).collect();
        let fights = |g: &Gd<SimUnit>| {
            let u = g.bind();
            u.target.as_ref().is_some_and(|t| { let t = t.bind(); !t.dead && u.touches(&t) })
        };
        if men.iter().any(fights) {
            return;
        }
        band.facing = facing;
        line_up(&mut band, &mut men, row, skew);
        let mut r = Vec::new();
        for g in &mut men {
            let mut u = g.bind_mut();
            u.set_place(r.len() as i64, band.width);
            r.push(u.id);
        }
        write(&mut band, &r);
        band.dirty = true;
    }
}

/// Which comes first (0 and -0 are the same place).
fn order(a: f64, b: f64) -> std::cmp::Ordering {
    a.partial_cmp(&b).unwrap_or(std::cmp::Ordering::Equal)
}

/// `men` sorted front rank first by where they stand, each rank by its place across; the band's anchor goes to the middle of that front, so
/// nobody crosses the block to his place. `skew`: of men equally far across the one farther ahead stands farther out.
fn line_up(band: &mut Band, men: &mut Men, row: f64, skew: f64) {
    let f = band.facing;
    let across = f.orthogonal();
    let mut all: Vec<(f64, f64, i64, Gd<SimUnit>)> = men
        .drain(..)
        .map(|g| {
            let (p, id) = { let u = g.bind(); (u.pos, u.id) };
            let ahead = p.dot(f) as f64;
            (ahead, p.dot(across) as f64 + ahead * skew, id, g)
        })
        .collect();
    all.sort_by(|a, b| order(b.0, a.0).then(a.2.cmp(&b.2)));
    for rank in all.chunks_mut(band.width as usize) {
        rank.sort_by(|a, b| order(a.1, b.1).then(a.2.cmp(&b.2)));
    }
    let n = all.len();
    let centre = all.iter().fold(Vector2::ZERO, |c, m| c + m.3.bind().pos / n as f32);
    let depth = (n as f64 / band.width as f64).ceil() as i64;
    band.anchor = centre + f * (depth - 1) as f32 * 0.5 * row as f32;
    men.extend(all.into_iter().map(|m| m.3));
}
