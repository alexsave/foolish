shader_type canvas_item;

// CSS `filter: brightness(1.1) contrast(1.1)`, the website's hover, faded in by `amount`;
// and `saturate(0.6) brightness(0.8)`, its disabled tick box, by `dim`.
instance uniform float amount = 0.0;
instance uniform float dim = 0.0;

void fragment() {
    vec3 lit = (COLOR.rgb * 1.1 - 0.5) * 1.1 + 0.5;
    float grey = dot(COLOR.rgb, vec3(0.213, 0.715, 0.072));
    vec3 c = mix(COLOR.rgb, clamp(lit, 0.0, 1.0), amount);
    COLOR.rgb = mix(c, mix(vec3(grey), c, 0.6) * 0.8, dim);
}
