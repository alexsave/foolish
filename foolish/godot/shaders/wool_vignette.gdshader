shader_type canvas_item;

// Exact port of .bg-vignette in foolish/src/styles/components/layouts.css:
//   radial-gradient(ellipse at center,
//     rgba(101, 67, 33, 0) 0%,
//     rgba(101, 67, 33, 0) 40%,
//     rgba(101, 67, 33, 0.2) 70%,
//     rgba(101, 67, 33, 0.6) 100%)

// True: only the gradient, to lie over what is drawn already.
uniform bool over = false;

void fragment() {
    vec4 base = texture(TEXTURE, UV);
    // CSS radial-gradient(ellipse at center) farthest-corner reaches d = 1.0 at corners:
    // uv in [0,1] -> centered in [-1,1], length(centered) / sqrt(2.0) in [0,1].
    vec2 centered = (UV - vec2(0.5)) * 2.0;
    float d = length(centered) / 1.41421356;
    float a = 0.0;
    if (d > 0.40) {
        if (d < 0.70) {
            a = mix(0.0, 0.20, (d - 0.40) / 0.30);
        } else {
            a = mix(0.20, 0.60, clamp((d - 0.70) / 0.30, 0.0, 1.0));
        }
    }
    vec3 vig = vec3(101.0 / 255.0, 67.0 / 255.0, 33.0 / 255.0);
    COLOR = over ? vec4(vig, a) : vec4(mix(base.rgb, vig, a), base.a);
}
