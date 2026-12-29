// A plant in the wind. The higher something is, the farther it bends, and each plant does it in its own time.
uniform strength: f32 = 1.0;
// How much light gets through its leaves.
uniform through: f32 = 0.0;

fn vertex() {
    let own = dot(NODE_POSITION_WORLD.xz, vec2<f32>(1.3, 2.1));
    let bend = strength * VERTEX.y * (0.12 + 0.08 * sin(TIME * 2.3 + own) + 0.02 * sin(TIME * 7.0 + own + VERTEX.y * 3.0));
    // It blows the same way for all, whichever way they are turned.
    VERTEX += vec3<f32>(bend, 0.0, bend * 0.4) * mat3x3<f32>(MODEL_MATRIX[0].xyz, MODEL_MATRIX[1].xyz, MODEL_MATRIX[2].xyz);
}

fn light() {
    let front = max(dot(NORMAL, LIGHT), 0.0);
    let behind = max(dot(-NORMAL, LIGHT), 0.0) * through;
    DIFFUSE_LIGHT += (front + behind) * ATTENUATION * LIGHT_COLOR / PI;
}
