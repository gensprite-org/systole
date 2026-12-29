// Letters that burn from below.
fn vertex() { VERTEX.y += sin(NODE_POSITION_WORLD.x * 4.0 + TIME * 4.0) * 0.06; }

fn fragment() {
    let warm = smoothstep(2.35, 2.95, VERTEX.y);
    ALBEDO = mix(vec3<f32>(1.0, 0.15, 0.02), vec3<f32>(1.0, 0.85, 0.2), warm) * 1.2;
}
