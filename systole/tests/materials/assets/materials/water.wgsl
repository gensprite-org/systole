// Waves on a mesh that is made in code.
uniform deep: vec3<f32> : source_color = vec3<f32>(0.05, 0.3, 0.5);
varying high: f32;

fn vertex() {
    high = sin(VERTEX.x * 3.0 + TIME * 2.0) * cos(VERTEX.z * 2.5 + TIME);
    VERTEX.y += high * 0.12;
}

fn fragment() {
    ALBEDO = mix(deep, vec3<f32>(0.6, 0.9, 1.0), smoothstep(0.2, 1.0, high));
    ALPHA = 0.75;
    ROUGHNESS = 0.1;
}
