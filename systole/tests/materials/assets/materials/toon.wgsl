// Light in three steps, with a sharp dot of shine, as in a drawing.
uniform paint: vec4<f32> : source_color = vec4<f32>(0.9, 0.3, 0.2, 1.0);
uniform steps: u32 = 3u;
uniform shiny: bool = true;

fn fragment() { ALBEDO = paint.rgb; }

fn light() {
    let bright = clamp(dot(NORMAL, LIGHT), 0.0, 1.0) * ATTENUATION;
    DIFFUSE_LIGHT += ceil(bright * f32(steps)) / f32(steps) * LIGHT_COLOR / PI;
    if (shiny) { SPECULAR_LIGHT += step(0.97, dot(NORMAL, normalize(LIGHT + VIEW))) * step(0.01, bright) * LIGHT_COLOR / PI; }
}
