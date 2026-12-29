shader_type canvas_item;

// Authentic Foolish woven plaid wool shader calibrated directly against foolish.cards
// (foolish/src/utils/woolPixels.ts), plus Soviet concrete red mode.

uniform bool soviet_mode = false;
uniform vec2 weave_offset = vec2(17.0, 29.0);

float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

void fragment() {
    vec2 px = FRAGCOORD.xy + weave_offset;
    vec2 centered = UV - vec2(0.5);
    float vig = smoothstep(0.35, 1.05, length(centered * vec2(1.05, 1.0)));

    if (soviet_mode) {
        vec3 base_red = vec3(0.702, 0.161, 0.161);
        float n = (hash21(floor(px * 0.5)) - 0.5) * 0.06;
        float fine = (hash21(floor(px)) - 0.5) * 0.03;
        vec3 col = base_red + vec3(n + fine);
        col *= mix(1.0, 0.72, vig);
        COLOR = vec4(col, 1.0);
    } else {
        // Warm wool base RGB(113, 65, 27)
        vec3 col = vec3(113.0, 65.0, 27.0) / 255.0;

        float h_wave = sin(px.x * 0.038 + sin(px.y * 0.16) * 1.3);
        float v_wave = sin(px.y * 0.038 + sin(px.x * 0.16) * 1.3);

        // 80px plaid blocks matching woolPixels.ts
        int bx = int(floor(px.x / 80.0));
        int by = int(floor(px.y / 80.0));
        float plaid = (tan(float(bx ^ by)) > 0.3) ? 1.0 : 0.0;

        // Softer rosy-coral plaid tint matching foolish.cards
        vec3 h_col = vec3(
            (209.0 + 30.0 * h_wave + 75.0 * plaid) / 255.0,
            (206.0 + 30.0 * h_wave - 85.0 * plaid) / 255.0,
            (183.0 + 35.0 * h_wave - 48.0 * plaid) / 255.0
        );
        vec3 v_col = vec3(
            (194.0 + 30.0 * v_wave + 75.0 * plaid) / 255.0,
            (191.0 + 30.0 * v_wave - 85.0 * plaid) / 255.0,
            (168.0 + 35.0 * v_wave - 48.0 * plaid) / 255.0
        );

        // Fine linen/wool cross-weave threads
        float h_thread = smoothstep(0.15, 0.9, abs(sin((px.y + h_wave * 2.0) * 0.85)));
        float v_thread = smoothstep(0.15, 0.9, abs(sin((px.x + v_wave * 2.0) * 0.90)));
        float warp_over = step(0.5, fract((floor(px.x / 4.0) + floor(px.y / 4.0)) * 0.5));

        col = mix(col, h_col, h_thread * 0.72);
        col = mix(col, v_col, v_thread * mix(0.42, 0.76, warp_over));

        float fuzz = (hash21(floor(px)) - 0.5) * 0.04;
        col += vec3(fuzz);
        col *= mix(1.0, 0.78, vig);

        COLOR = vec4(clamp(col, 0.0, 1.0), 1.0);
    }
}
