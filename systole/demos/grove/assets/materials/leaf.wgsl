// A leaf that the wind has taken from a tree. It tumbles, each in its own time.
uniform through: vec3<f32> : source_color = vec3<f32>(0.72, 0.76, 0.29);
varying shown: f32;

fn vertex() {
    let turn = INSTANCE_CUSTOM.x * TAU + INSTANCE_CUSTOM.z * (3.0 + INSTANCE_CUSTOM.x * 4.0);
    let lean = turn * 0.37;
    let x = vec3<f32>(cos(turn), sin(turn) * sin(lean), -sin(turn) * cos(lean));
    let y = vec3<f32>(0.0, cos(lean), sin(lean));
    VERTEX = x * VERTEX.x + y * VERTEX.y;
    NORMAL = cross(x, y);
    // It comes and goes without a jump.
    shown = smoothstep(0.0, 0.05, INSTANCE_CUSTOM.y) * smoothstep(1.0, 0.9, INSTANCE_CUSTOM.y);
}

fn fragment() {
    let at = UV * 2.0 - 1.0;
    let wide = 0.5 * (1.0 - at.y * at.y);
    let edge = fwidth(at.x) + 0.01;
    ALPHA = smoothstep(wide + edge, wide - edge, abs(at.x)) * shown;
    ALBEDO *= 0.75 + 0.25 * smoothstep(0.0, 0.08, abs(at.x));
}

fn light() {
    let behind = max(dot(-NORMAL, LIGHT), 0.0);
    DIFFUSE_LIGHT += (max(dot(NORMAL, LIGHT), 0.0) + through * behind) * ATTENUATION * LIGHT_COLOR / PI;
}
