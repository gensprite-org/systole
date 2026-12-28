// Round bumps on metal.
uniform tint: vec3<f32> = vec3<f32>(0.9, 0.75, 0.5);

fn fragment() {
    let at = fract(UV * vec2<f32>(12.0, 6.0)) * 2.0 - 1.0;
    let inside = step(length(at), 0.8);
    NORMAL_MAP = vec3<f32>(at.x * 0.45 * inside + 0.5, -at.y * 0.45 * inside + 0.5, 1.0);
    NORMAL_MAP_DEPTH = 0.9;
    ALBEDO = tint;
    METALLIC = 1.0;
    ROUGHNESS = mix(0.5, 0.25, inside);
}
