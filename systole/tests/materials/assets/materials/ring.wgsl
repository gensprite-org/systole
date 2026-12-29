// Rings that grow and get thin while a particle lives. Each has a color of its own.
varying age: f32;
varying chance: f32;

fn vertex() {
    age = INSTANCE_CUSTOM.y;
    chance = INSTANCE_CUSTOM.x;
    VERTEX = vec3<f32>(VERTEX.xy * (0.5 + age * 1.5), VERTEX.z);
}

fn fragment() {
    let far = length(UV - 0.5) * 2.0;
    let edge = fwidth(far) + 0.02;
    let thick = 0.35 * (1.0 - age) + 0.05;
    ALBEDO = mix(vec3<f32>(1.0, 0.3, 0.1), vec3<f32>(0.2, 0.7, 1.0), chance);
    ALPHA = smoothstep(1.0, 1.0 - edge * 2.0, far) * smoothstep(1.0 - thick - edge, 1.0 - thick, far);
}
