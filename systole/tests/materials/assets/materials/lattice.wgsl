// Leaves out squares. The shadow has the same holes.
uniform many: vec2<f32> = vec2<f32>(4.0, 4.0);
uniform open: i32 = 6;

fn fragment() {
    let part = abs(fract(UV * many) - 0.5);
    if (max(part.x, part.y) < f32(open) * 0.05) { discard; }
    ALBEDO *= vec3<f32>(0.9, 0.7, 0.3);
}
