// Clear from the front, and bright along the edge.
uniform edge: vec3<f32> : source_color = vec3<f32>(0.3, 0.9, 1.0);

fn fragment() {
    let rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.0);
    ALBEDO = edge * 0.2;
    EMISSION = edge * rim * 1.5;
    ALPHA = 0.15 + 0.85 * rim;
    ROUGHNESS = 0.2;
}
