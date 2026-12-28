// Stripes that stay where they are on the screen, whatever moves behind them.
uniform strong: f32 = 1.0;

fn fragment() {
    ALBEDO *= mix(1.0, step(0.5, fract(FRAGCOORD.y / 12.0)), strong) * vec3<f32>(SCREEN_UV, 0.6) * 2.0;
}
