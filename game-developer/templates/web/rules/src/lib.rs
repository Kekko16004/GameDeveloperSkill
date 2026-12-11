//! The rules: pure and deterministic, a fixed step, nothing of the drawing. Here they only turn a block.
// Adapted from mango-gamedev (MIT).

pub const DT: f32 = 1.0 / 60.0;

pub struct World {
    steps: u64,
    turns_per_second: f32,
}

impl World {
    pub fn new(turns_per_second: f32) -> World {
        World { steps: 0, turns_per_second }
    }

    pub fn step(&mut self) {
        self.steps += 1;
    }

    /// Seconds played.
    pub fn time(&self) -> f64 {
        self.steps as f64 * DT as f64
    }

    /// The block's turn about the vertical axis, in radians within one turn.
    pub fn angle(&self) -> f32 {
        (self.time() * self.turns_per_second as f64).fract() as f32 * std::f32::consts::TAU
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sixty_steps_are_a_second() {
        let mut world = World::new(0.25);
        (0..60).for_each(|_| world.step());
        assert!((world.time() - 1.0).abs() < 1e-6);
        assert!((world.angle() - std::f32::consts::FRAC_PI_2).abs() < 1e-4);
    }

    #[test]
    fn the_angle_stays_within_one_turn() {
        let mut world = World::new(1.0);
        (0..605).for_each(|_| world.step());
        assert!((0.0..std::f32::consts::TAU).contains(&world.angle()));
    }
}
