//! The parts of Ashen Banners that GDScript is too slow for (docs/plans/rust-core.md). Built by tools/build_rust.sh into bin/.
mod ground;
mod men;
mod nav;

use godot::prelude::*;

struct Ashen;

#[gdextension]
unsafe impl ExtensionLibrary for Ashen {}
