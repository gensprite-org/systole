// A tree in the wind: the trunk bends, its branches swing, and the leaves flutter.
uniform strength: f32 = 1.0;
uniform way: vec2<f32> = vec2<f32>(0.94, 0.34);
// Gusts: how strongly the wind blows here and there. The picture moves over the ground with the wind.
uniform gusts: texture_2d<f32>;
// Both are for leaves only: how much they flutter, and the color of light that shines through them.
uniform flutter: f32 = 0.0;
uniform through: vec3<f32> : source_color = vec3<f32>(0.0);

fn vertex() {
    let gust = textureSampleLevel(gusts, SAMPLER, (NODE_POSITION_WORLD.xz - way * TIME * 3.0) / 40.0, 0.0).r * 1.6 * strength;
    let high = VERTEX.y / 5.0;
    let wide = length(VERTEX.xz);
    let own = dot(NODE_POSITION_WORLD.xz, vec2<f32>(1.3, 2.1));
    // The higher, the farther a trunk bends. Branches swing, those on the other side a little later.
    let bend = gust * high * high * (0.3 + 0.08 * sin(TIME * 1.9 + own));
    let swing = gust * wide * 0.05 * sin(TIME * 2.7 + own + dot(VERTEX, vec3<f32>(0.9, 0.7, 1.3)));
    var by = vec3<f32>(way.x, 0.0, way.y) * bend + vec3<f32>(way.x, 0.7, way.y) * swing;
    let where_ = VERTEX * 7.0 + own;
    by += vec3<f32>(sin(TIME * 9.0 + where_.y + where_.z), sin(TIME * 7.7 + where_.x), sin(TIME * 8.3 + where_.x + where_.y)) * flutter * gust * 0.025;
    // The wind blows the same way for every tree, whichever way that is turned.
    VERTEX += by * mat3x3<f32>(MODEL_MATRIX[0].xyz, MODEL_MATRIX[1].xyz, MODEL_MATRIX[2].xyz);
}

fn light() {
    // Leaves are soft, so light gets a little around them. Against the sun they glow.
    let soft = 0.35 * step(0.01, flutter);
    let front = max((dot(NORMAL, LIGHT) + soft) / (1.0 + soft), 0.0);
    let behind = pow(max(dot(-VIEW, LIGHT), 0.0), 3.0) + 0.25;
    DIFFUSE_LIGHT += (front + through * behind) * ATTENUATION * LIGHT_COLOR / PI;
}
