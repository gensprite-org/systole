// Bends a level into soft hills and makes it bluer the farther right. Both have to go on from one block of tiles to the next.
uniform high: f32 = 0.4;

fn vertex() {
    VERTEX.y += sin(VERTEX.x * 0.6) * high;
}

fn fragment() {
    ALBEDO = mix(ALBEDO, vec3<f32>(0.1, 0.2, 0.9), smoothstep(24.0, 40.0, VERTEX.x) * 0.4);
}
