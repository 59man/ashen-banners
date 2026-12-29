//! The height a man stands at: the drawn land (BattleLand's baked heights) and what is built on it, as BattleView.ground_height_at.
use godot::prelude::*;

#[derive(Default)]
pub struct Ground {
    flat: bool,
    heights: Vec<f32>,
    size: (usize, usize), // cells along x and y; one height more than that each way
    origin: Vector2,
    step: Vector2,
    towers: Vec<Rect2>,
    breaches: Vec<Rect2>,
    walls: Vec<Rect2>,
    bridges: Vec<Rect2>,
    gates: Vec<Rect2>,
    tops: [f64; 4], // tower, wall, bridge, gate
}

/// Rect2.has_point of Godot: the far edges are outside.
pub fn inside(rects: &[Rect2], p: Vector2) -> bool {
    rects.iter().any(|r| {
        p.x >= r.position.x && p.y >= r.position.y && p.x < r.position.x + r.size.x && p.y < r.position.y + r.size.y
    })
}

fn rects(d: &VarDictionary, key: &str) -> Vec<Rect2> {
    let Some(list) = d.get(key) else { return Vec::new() };
    match list.try_to::<Array<Rect2>>() {
        Ok(typed) => typed.iter_shared().collect(),
        Err(_) => list.to::<VarArray>().iter_shared().map(|v| v.to()).collect(), // a list without a type
    }
}

impl Ground {
    /// `d`: heights, nx, ny, origin, step, flat, the lists of Rect2 towers, breaches, walls, bridges, gates, and tops.
    pub fn read(d: &VarDictionary) -> Self {
        let num = |k: &str| d.get(k).map(|v| v.to::<i64>()).unwrap_or(0) as usize;
        let vec = |k: &str| d.get(k).map(|v| v.to::<Vector2>()).unwrap_or(Vector2::ONE);
        let tops: PackedFloat64Array = d.get("tops").map(|v| v.to()).unwrap_or_default();
        let mut out = Ground {
            flat: d.get("flat").is_some_and(|v| v.to()),
            heights: d.get("heights").map(|v| v.to::<PackedFloat32Array>().to_vec()).unwrap_or_default(),
            size: (num("nx"), num("ny")),
            origin: vec("origin"),
            step: vec("step"),
            towers: rects(d, "towers"),
            breaches: rects(d, "breaches"),
            walls: rects(d, "walls"),
            bridges: rects(d, "bridges"),
            gates: rects(d, "gates"),
            tops: [0.0; 4],
        };
        for (to, from) in out.tops.iter_mut().zip(tops.as_slice()) {
            *to = *from;
        }
        out
    }

    /// None for a place off the field, where the land has no baked heights: the caller asks the game.
    pub fn at(&self, p: Vector2, up: bool) -> Option<f64> {
        if up && inside(&self.gates, p) {
            return Some(self.tops[3]);
        }
        if inside(&self.towers, p) {
            return Some(self.tops[0]);
        }
        if !inside(&self.breaches, p) {
            if inside(&self.walls, p) {
                return Some(self.tops[1]);
            }
            if inside(&self.bridges, p) {
                return Some(self.tops[2]);
            }
        }
        self.land(p)
    }

    /// BattleLand.stand: the height at `p` and how the ground rises along `way`; None off the field.
    pub fn lean(&self, p: Vector2, way: Vector2) -> Option<Vector2> {
        if self.flat {
            return Some(Vector2::ZERO);
        }
        let (nx, ny) = self.size;
        let (sx, sy) = (self.step.x as f64, self.step.y as f64);
        let x = (p.x as f64 - self.origin.x as f64) / sx;
        let y = (p.y as f64 - self.origin.y as f64) / sy;
        if self.heights.is_empty() || !(x >= 0.0 && y >= 0.0 && x <= nx as f64 && y <= ny as f64) {
            return None;
        }
        let (ix, iy) = ((x as usize).min(nx - 1), (y as usize).min(ny - 1));
        let (x, y) = (x - ix as f64, y - iy as f64);
        let i = iy * (nx + 1) + ix;
        let h = |k: usize| self.heights[k] as f64;
        let (b, c) = (h(i + 1), h(i + nx + 1));
        let (wx, wy) = (way.x as f64, way.y as f64);
        let (high, rise) = if x + y < 1.0 {
            let a = h(i);
            (a + x * (b - a) + y * (c - a), wx * (b - a) / sx + wy * (c - a) / sy)
        } else {
            let d = h(i + nx + 2);
            (d + (1.0 - x) * (c - d) + (1.0 - y) * (b - d), wx * (d - c) / sx + wy * (d - b) / sy)
        };
        Some(Vector2::new(high as f32, rise as f32))
    }

    /// BattleLand.at: exactly the drawn triangle's height.
    fn land(&self, p: Vector2) -> Option<f64> {
        if self.flat {
            return Some(0.0);
        }
        let (nx, ny) = self.size;
        let x = (p.x as f64 - self.origin.x as f64) / self.step.x as f64;
        let y = (p.y as f64 - self.origin.y as f64) / self.step.y as f64;
        if self.heights.is_empty() || !(x >= 0.0 && y >= 0.0 && x <= nx as f64 && y <= ny as f64) {
            return None;
        }
        let ix = (x as usize).min(nx - 1);
        let iy = (y as usize).min(ny - 1);
        let (x, y) = (x - ix as f64, y - iy as f64);
        let i = iy * (nx + 1) + ix;
        let h = |k: usize| self.heights[k] as f64;
        let (b, c) = (h(i + 1), h(i + nx + 1));
        if x + y < 1.0 {
            let a = h(i);
            return Some(a + x * (b - a) + y * (c - a));
        }
        let d = h(i + nx + 2);
        Some(d + (1.0 - x) * (c - d) + (1.0 - y) * (b - d))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn heights_follow_the_triangles_and_what_is_built_comes_first() {
        let r = |x: f32, y: f32| Rect2::new(Vector2::new(x, y), Vector2::new(1.0, 1.0));
        let g = Ground {
            heights: vec![0.0, 2.0, 4.0, 10.0],
            size: (1, 1),
            step: Vector2::new(10.0, 10.0),
            walls: vec![r(0.0, 0.0), r(4.0, 4.0)],
            breaches: vec![r(4.0, 4.0)],
            gates: vec![r(0.0, 0.0)],
            tops: [9.0, 5.0, 0.1, 6.0],
            ..Default::default()
        };
        let at = |x: f32, y: f32, up: bool| g.at(Vector2::new(x, y), up);
        assert_eq!(at(5.0, 0.0, false), Some(1.0));
        assert_eq!(at(10.0, 10.0, false), Some(10.0));
        assert_eq!(at(0.5, 0.5, false), Some(5.0));
        assert_eq!(at(0.5, 0.5, true), Some(6.0));
        assert!((at(4.5, 4.5, false).unwrap() - 2.7).abs() < 1e-9); // a breach is ground
        assert_eq!(at(-1.0, 0.0, false), None);
    }
}
