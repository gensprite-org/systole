// Turns what is higher up farther around, more and less with time. Comes after the bones of a model.
uniform turns: f32 = 0.4;
varying up: f32;

fn vertex() {
    let by = VERTEX.y * turns * (1.0 + 0.5 * sin(TIME * 2.0));
    let turn = mat2x2<f32>(cos(by), sin(by), -sin(by), cos(by));
    let at = turn * VERTEX.xz;
    let n = turn * NORMAL.xz;
    VERTEX = vec3<f32>(at.x, VERTEX.y, at.y);
    NORMAL = vec3<f32>(n.x, NORMAL.y, n.y);
    up = VERTEX.y;
}

fn fragment() { ALBEDO = mix(ALBEDO, vec3<f32>(0.1, 0.5, 0.9), clamp(up * 0.5, 0.0, 1.0)); }
