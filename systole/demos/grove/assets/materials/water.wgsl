// A pond: small waves run over it with the wind, and near the edge one sees the ground.
uniform strength: f32 = 1.0;
uniform way: vec2<f32> = vec2<f32>(0.94, 0.34);
uniform deep: vec3<f32> : source_color = vec3<f32>(0.05, 0.16, 0.17);

// How steep the water is here. Many waves of different lengths run over each other, most of them with the wind.
fn slope(at: vec2<f32>) -> vec2<f32> {
    var out = vec2<f32>(0.0);
    var long = 1.7;
    for (var i = 0; i < 9; i += 1) {
        let turn = sin(f32(i) * 2.4) * 1.3;
        let along = vec2<f32>(way.x * cos(turn) - way.y * sin(turn), way.x * sin(turn) + way.y * cos(turn));
        // Short waves are slower than long ones.
        out += along * cos((dot(at, along) / long - TIME * 0.9 / sqrt(long)) * TAU + f32(i) * 1.7);
        long *= 0.77;
    }
    return out / 9.0;
}

fn fragment() {
    let steep = slope(VERTEX.xz) * (0.02 + 0.13 * strength);
    NORMAL = normalize(vec3<f32>(-steep.x, 1.0, -steep.y));
    ALBEDO = deep;
    ROUGHNESS = 0.08;
    // The pond is round, although it is drawn on a square.
    ALPHA = 0.96 * (1.0 - smoothstep(0.82, 1.0, length(UV - 0.5) * 2.0));
}
