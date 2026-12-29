//! Whom a man in the ranks fights.
use crate::band::Band;
use crate::crowd::*;
use crate::data::*;
use crate::unit::SimUnit;
use godot::prelude::*;

pub const STEP: f64 = 1.0 / 30.0;
pub const CHARGE: i64 = 2; // BattleSim.Order.CHARGE
pub const BAND_KEY: i64 = 100_000; // BattleSim.BAND_KEY: a band key is side * this + band
const BOX_MARGIN: f32 = 2.0; // m: farther than a man gets within one step, thrown ones too

pub type Man = Option<Gd<SimUnit>>;

/// The living men of a band, as the last _aim filed them.
#[derive(Default)]
pub struct Filed {
    men: Vec<usize>,
    boxed: Option<(i64, Rect2)>, // the step it was found in and the box round them: most who ask are far from all of them (note 167)
}

pub fn key_of(u: &SimUnit) -> i64 {
    u.side * BAND_KEY + if u.band == -1 && u.cls_name == rules().hero { BAND_KEY - 1 } else { u.band }
}

fn far(a: Vector2, b: Vector2) -> f64 {
    a.distance_to(b) as f64
}

#[godot_api(secondary)]
impl SimUnit {
    /// True when `u`, a melee man in ranks, can strike `t` from where he stands (reach + SLOT_SLACK): he stands there and
    /// fights instead of walking on to his slot, so a block meets a block man by man and stops there (design 5.1 Contact).
    /// A runner is not met: the chase goes on.
    #[func]
    fn in_contact(&self, t: Gd<SimUnit>) -> bool {
        self.touches(&t.bind())
    }
}

impl SimUnit {
    pub fn touches(&self, t: &SimUnit) -> bool {
        !self.ranged && !t.routed && far(self.pos, t.pos) <= self.reach_now + t.radius + rules().slot_slack
    }
}

#[godot_api(secondary)]
impl Crowd {
    /// Files the living men of every band, if `any` band needs them, and gives for each band key [the middle of its men, how many, how many of
    /// them stand (not routed)], in the order of its first man's number.
    #[func]
    fn tally(&mut self, any: bool) -> VarDictionary {
        let mut all: Vec<(i64, Vector2, i64, Filed)> = Vec::new();
        let mut at = std::collections::HashMap::new();
        for u in self.units.iter().filter(|_| any) {
            let u = u.bind();
            if u.dead || (u.band == -1 && u.cls_name != rules().hero) {
                continue;
            }
            let key = key_of(&u);
            let i = *at.entry(key).or_insert_with(|| {
                all.push((key, Vector2::ZERO, 0, Filed::default()));
                all.len() - 1
            });
            all[i].1 += u.pos;
            all[i].2 += !u.routed as i64;
            all[i].3.men.push(u.id as usize);
        }
        let mut out = VarDictionary::new();
        let bands = self.bands.get_mut();
        bands.clear();
        for (key, sum, stand, filed) in all {
            let n = filed.men.len();
            out.set(key, &varray![sum / n as f32, n as i64, stand]);
            bands.insert(key, filed);
        }
        out
    }

    /// The number of the living man of band `key` nearest `from`, the first of equals.
    #[func]
    fn nearest_of(&self, key: i64, from: Vector2) -> i64 {
        let (mut best, mut best_d) = (-1, f64::INFINITY);
        for &i in &self.bands.borrow()[&key].men {
            let d = d2(from, self.units[i].bind().pos);
            if d < best_d {
                (best, best_d) = (i as i64, d);
            }
        }
        best
    }

    /// The middle of the slots of band `key`.
    #[func]
    fn slots_middle(&self, key: i64) -> Vector2 {
        let bands = self.bands.borrow();
        let men = &bands[&key].men;
        men.iter().fold(Vector2::ZERO, |a, &i| a + self.units[i].bind().slot) / men.len() as f32
    }

    /// How far every living man of the band who has a shot left and his bow in hand can shoot now (BattleSim._shot_reach); 0 when none can.
    #[func]
    fn shot_reach(&self, band: Gd<Band>) -> f64 {
        let mut out = f64::INFINITY;
        for u in band.bind().men.iter_shared() {
            let u = u.bind();
            if u.ammo != 0 && u.ranged && !u.dead {
                out = out.min(u.reach * (u.ground.range * u.fx_reach).min(1.0));
            }
        }
        if out < f64::INFINITY { out } else { 0.0 }
    }

    /// The living man of band `key` (a band_key; filed by _aim) nearest `from` with his edge within `r` of it; null if none.
    #[func]
    fn band_man(&self, key: i64, from: Vector2, r: f64) -> Man {
        let mut bands = self.bands.borrow_mut();
        let filed = bands.get_mut(&key)?;
        let whole = match filed.boxed {
            Some((step, whole)) if step == self.step => whole,
            _ => {
                let mut b = Rect2::new(self.spots[*filed.men.first()?].pos, Vector2::ZERO);
                for s in filed.men.iter().map(|&i| &self.spots[i]).filter(|s| !s.dead) {
                    b = b.expand(s.pos);
                }
                let whole = b.grow(BOX_MARGIN);
                filed.boxed = Some((self.step, whole));
                whole
            }
        };
        let reach = r + CELL * 0.5; // CELL is twice the largest radius
        if !whole.grow(reach as f32).contains_point(from) {
            return None;
        }
        let (mut best, mut bd) = (None, reach * reach);
        for &i in &filed.men {
            let d = d2(from, self.spots[i].pos);
            if d >= bd {
                continue;
            }
            let o = self.units[i].bind();
            if !o.dead && d <= (r + o.radius) * (r + o.radius) {
                bd = d;
                best = Some(i);
            }
        }
        best.map(|i| self.units[i].clone())
    }

    /// A ranged unit on the ground whose target stands inside its min_reach hits it as a weak melee unit. Not on a
    /// wall-top or a ladder, by or against (melee from the ground cannot reach the wall), and never at a structure (the
    /// gate keeps its arrow rules).
    #[func]
    fn hits_melee(&self, u: Gd<SimUnit>, t: Gd<SimUnit>) -> bool {
        self.stabs(&u.bind(), &t.bind())
    }

    /// True when the men of `u`'s band `b` fight from their slots: a wedge that holds or walks. One
    /// sent to attack breaks out at contact like a line and forms up again when it is told to hold (owner note 66).
    #[func]
    fn keeps_ranks(&self, u: Gd<SimUnit>, b: Gd<Band>) -> bool {
        holds(&u.bind(), &b.bind())
    }

    /// What `u`, a man in the ranks of band `b`, strikes (phase E Rulings 5 and 6). A shooter (or mage): the nearest man of
    /// its band's target band within its reach (_band_man), else the nearest foe within max(reach, HOLD_ENGAGE) of its slot.
    /// A melee man: in rank 1, or rank 2 with reach >= SECOND_RANK_REACH, the nearest foe within his reach + SLOT_SLACK of his
    /// slot (one he fights keeps him); a man of an outer file of any rank only a foe on his side of the band; the rest hold.
    /// In a figure shape (wedge, hollow square, ring) every man strikes from his slot.
    #[func]
    fn rank_target(&self, u: Gd<SimUnit>, b: Gd<Band>) -> Man {
        self.rank_foe(&u.bind(), b)
    }
}

fn shape_of(u: &SimUnit) -> &'static Shape {
    rules().shapes.get(u.shape_name).unwrap_or(&rules().line)
}

pub fn holds(u: &SimUnit, b: &Band) -> bool {
    b.order != CHARGE && shape_of(u).holds_ranks
}

impl Crowd {
    pub fn rank_foe(&self, u: &SimUnit, b: Gd<Band>) -> Man {
        let r = rules();
        let rch = u.reach_now;
        let sent = |band: &Band| if band.target >= 0 { self.band_man(band.target, u.pos, rch) } else { None };
        if u.ranged {
            return self.close_foe(u).or_else(|| sent(&b.bind())).or_else(|| {
                let lim = rch.max(r.hold_engage);
                self.foe_by(u, u.slot, lim).filter(|t| d2(u.slot, t.bind().pos) <= lim * lim)
            });
        }
        if b.bind().away > 0 {
            return sent(&b.bind()); // breaking off: no foe holds him but one of the regiment he is sent at
        }
        if !holds(u, &b.bind()) {
            return self.brawl_target(u, b.clone()).or_else(|| self.join_target(u, &b.bind()));
        }
        let b = b.bind();
        let mut out = 0.0; // the side of the band an outer file's man may strike to: -1 file 0, 1 the last file, 0 any
        if !shape_of(u).figure && (u.rank > 1 || (u.rank == 1 && u.reach < r.second_rank_reach)) { // a wedge: no files
            let (n, w) = (b.ranks.len() as i64, b.width);
            let last = (n - 1) / w;
            let count = if u.rank < last { w } else { n - last * w };
            if u.file == 0 {
                out = -1.0;
            } else if u.file == count - 1 {
                out = 1.0;
            } else {
                return None;
            }
            if count == 1 {
                out = 0.0; // a single file: both sides are outer
            }
        }
        let lim = rch + r.slot_slack;
        let near = |t: &Gd<SimUnit>| { let t = t.bind(); far(u.slot, t.pos) <= lim + t.radius };
        let keeps = u.target.clone().filter(|t| { let m = t.bind(); !m.dead && !m.routed } && near(t));
        let t = keeps.or_else(|| self.foe_by(u, u.slot, lim + CELL * 0.5).filter(near))?;
        if u.rank >= 1 && out != 0.0 && (t.bind().pos - u.slot).dot(b.facing.orthogonal()) as f64 * out <= 0.0 {
            return None; // an outer file's man turns only to his own side
        }
        Some(t)
    }

    pub fn stabs(&self, u: &SimUnit, t: &SimUnit) -> bool {
        u.ranged && u.min_reach > 0.0 && !t.structure && self.spots[u.id as usize].wall == 0 && self.spots[t.id as usize].wall == 0
            && far(u.pos, t.pos) <= u.min_reach + t.radius
    }

    /// Owner note 66: the whole regiment fights. The foe man `u` comes up to when none is near his slot and his band is in a melee: the
    /// nearest of the band it is sent at, else of any, within MELEE_JOIN_R of where he stands; null when none.
    fn join_target(&self, u: &SimUnit, b: &Band) -> Man {
        let r = rules();
        if u.shape_name != r.line_name && b.order != CHARGE && shape_of(u).engage.is_some() {
            return None; // a wall does not run after the fight
        }
        if b.stays || b.melee < 0 || (self.step - b.melee) as f64 * STEP > r.melee_join_time {
            return None;
        }
        let stands = |t: &Gd<SimUnit>| !t.bind().routed;
        let sent = if b.target >= 0 { self.band_man(b.target, u.pos, r.melee_join_r) } else { None };
        sent.filter(stands).or_else(|| self.foe_by(u, u.pos, r.melee_join_r).filter(stands))
    }

    /// The nearest foe inside the min_reach of shooter `u` (hits_melee), whoever his band shoots at; null when none. He is too
    /// near to shoot at: the shooter fights him hand to hand (owner 2026-12-22).
    fn close_foe(&self, u: &SimUnit) -> Man {
        if u.min_reach <= 0.0 {
            return None;
        }
        self.foe_by(u, u.pos, u.min_reach + CELL * 0.5).filter(|t| self.stabs(u, &t.bind()))
    }

    /// Melee at contact, Total War style (owner 2026-12-22): what `u`, a melee man in the ranks of a line or loose band,
    /// fights. A foe he can strike that is still within MELEE_ENGAGE_R of his slot keeps him; else the foe nearest him whose
    /// edge is within MELEE_ENGAGE_R (a giant's: GIANT_ENGAGE_R) of his slot (he leaves his slot for it, _update; a runner only within his reach + SLOT_SLACK
    /// of it, as in ranks), null when none (he walks back to it).
    /// Any rank: the men behind come up when the foe is near their slots, or as they step up into the gaps (Formations.step_up).
    fn brawl_target(&self, u: &SimUnit, mut band: Gd<Band>) -> Man {
        let r = rules();
        let mut near = r.class_engage.get(u.cls_name).copied().unwrap_or(r.melee_engage_r);
        let (order, burst, target) = { let b = band.bind(); (b.order, b.burst, b.target) };
        if u.shape_name != r.line_name && order != CHARGE {
            near = shape_of(u).engage.unwrap_or(near);
        }
        let wide = near.max(r.giant_engage_r);
        let room = |t: &SimUnit| if t.radius >= r.giant_r { wide } else { near };
        let held = u.target.clone().filter(|t| { let t = t.bind(); !t.dead && !t.routed && u.touches(&t) });
        if burst >= 0 && (target < 0 || burst == target) {
            // a cavalry charge that has landed (owner 2026-12-23), or riders met on a move or standing (2026-12-24): no ranks, they fall on the whole foe regiment
            if let Some(t) = held.as_ref().filter(|t| key_of(&t.bind()) == burst) {
                return Some(t.clone());
            }
            let over = band.bind().over;
            if let Some(man) = self.band_man(burst, u.slot + over, r.cav_burst_r).filter(|t| !t.bind().routed) {
                return Some(man);
            }
        }
        if u.target.is_none() {
            // not fighting: is a foe near its block at all? Found once per band per step, not by every man (step cost)
            let mut b = band.bind_mut();
            if b.near_at != self.step {
                let sh = shape_of(u);
                let wider = r.unit_room.get(u.key_name).copied().unwrap_or(Vector2::ONE);
                let (file, row) = (sh.file * wider.x as f64, sh.row * wider.y as f64);
                let deep = (b.ranks.len() as f64 / b.width as f64).ceil() * row;
                b.near_at = self.step;
                b.near = self.cell_near(u.side, b.anchor, b.width as f64 * file * 0.5 + deep + wide + self.moved2.sqrt() + 1.0);
            }
            if !b.near {
                return None;
            }
        }
        let keep = held.filter(|t| { let t = t.bind(); far(u.slot, t.pos) <= room(&t) + t.radius });
        if target >= 0 {
            // a band sent at a foe band fights its men first, not whoever crowds in (the flank charge lands)
            if let Some(t) = keep.as_ref().filter(|t| key_of(&t.bind()) == target) {
                return Some(t.clone());
            }
            let tb = self.band_man(target, u.slot, wide);
            if let Some(t) = tb.filter(|t| { let t = t.bind(); t.radius >= r.giant_r || far(u.slot, t.pos) <= near + t.radius }) {
                return Some(t);
            }
        }
        if keep.is_some() {
            return keep;
        }
        let t = self.foe_by(u, u.pos, wide + CELL * 0.5 + far(u.pos, u.slot))?;
        let fits = {
            let t = t.bind();
            let lim = if t.routed { u.reach_now + r.slot_slack } else { room(&t) }; // a runner only as he passes in reach (the chase is the band's)
            far(u.slot, t.pos) <= lim + t.radius
        };
        fits.then_some(t)
    }
}
