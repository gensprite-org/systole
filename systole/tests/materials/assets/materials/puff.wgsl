// Smoke that the sun shines on from its side, as if each dot was a ball.
fn fragment() {
    let up = normalize(vec3<f32>(0.0, 1.0, 0.0) - VIEW * VIEW.y);
    let right = cross(up, VIEW);
    let at = clamp((UV - 0.5) * 2.0, vec2<f32>(-0.99), vec2<f32>(0.99));
    let front = sqrt(max(1.0 - dot(at, at), 0.05));
    NORMAL = normalize(right * at.x - up * at.y + VIEW * front);
}

fn light() { DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT) * 0.6 + 0.4, 0.0) * ATTENUATION * LIGHT_COLOR / PI; }
