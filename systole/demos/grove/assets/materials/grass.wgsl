// Grass that bends in the wind. Gusts run over it like waves.
uniform strength: f32 = 1.0;
uniform way: vec2<f32> = vec2<f32>(0.94, 0.34);
uniform gusts: texture_2d<f32>;
uniform dry: vec3<f32> : source_color = vec3<f32>(0.80, 0.74, 0.42);
varying bent: f32;

fn vertex() {
    let at = (MODEL_MATRIX * vec4<f32>(VERTEX, 1.0)).xyz;
    let gust = textureSampleLevel(gusts, SAMPLER, (at.xz - way * TIME * 3.0) / 14.0, 0.0).r * strength;
    let high = VERTEX.y;
    bent = gust * high * high * 2.2 * (1.0 + 0.25 * sin(TIME * 6.0 + at.x * 5.0 + at.z * 7.0));
    // What goes to the side is missing from the height, or the grass would get longer.
    VERTEX += vec3<f32>(way.x * bent, -bent * bent * 0.6, way.y * bent) * mat3x3<f32>(MODEL_MATRIX[0].xyz, MODEL_MATRIX[1].xyz, MODEL_MATRIX[2].xyz);
}

fn fragment() {
    // Bent grass shows its pale side.
    ALBEDO = mix(ALBEDO, dry * COLOR.g * 1.5, clamp(bent * 1.6, 0.0, 0.6));
    NORMAL = normalize(vec3<f32>(NORMAL.x * 0.4, 1.0, NORMAL.z * 0.4));
    BACKLIGHT = vec3<f32>(0.25, 0.3, 0.08);
}
