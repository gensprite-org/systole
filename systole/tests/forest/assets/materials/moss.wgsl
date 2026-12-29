// A stone with moss on it, and with holes where that has fallen off. It has the shadow of what is left.
uniform moss: vec3<f32> : source_color = vec3<f32>(0.35, 0.5, 0.12);
varying at: vec3<f32>;

fn vertex() { at = VERTEX; }

fn fragment() {
    if (fract(at.x * 4.0) < 0.3 && fract(at.y * 5.0) < 0.5) { discard; }
    ALBEDO = mix(ALBEDO, moss, smoothstep(0.2, 0.7, NORMAL.y));
    ROUGHNESS = 0.4;
}
