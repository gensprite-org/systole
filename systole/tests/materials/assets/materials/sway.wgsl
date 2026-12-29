// Moves the upper corners of a plant. Its shadow and the holes in that move along.
uniform strength: f32 = 0.35;

fn vertex() {
    VERTEX.x += VERTEX.y * VERTEX.y * strength * sin(TIME * 3.0 + NODE_POSITION_WORLD.x);
}
