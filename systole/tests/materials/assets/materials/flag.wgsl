// A picture that waves, with another one on top of it.
uniform pattern: texture_2d<f32> : source_color;
uniform heights: texture_2d<f32>;

fn vertex() { VERTEX.z += sin(VERTEX.x * 4.0 - TIME * 5.0) * 0.2; }

fn fragment() {
    let high = textureSample(heights, SAMPLER, UV * 2.0).r;
    ALBEDO *= textureSample(pattern, SAMPLER_NEAREST, UV * 3.0 + vec2<f32>(high * 0.1, 0.0)).rgb * vec3<f32>(1.0, 0.6, 0.6);
}
