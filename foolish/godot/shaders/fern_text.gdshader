shader_type canvas_item;

// Clips the exact Barnsley fern fractal texture (fern_title.png, pre-rotated 60 deg
// with typography.css rgba(35,0,0,0.5) wash over black) inside the FOOLISH glyphs,
// preserving the #6e1010 red glyph outline from Label outline rendering.
// Uses vertex-local coordinates divided by label_size so the fern maps cleanly across
// the entire FOOLISH text regardless of where the Label sits on screen.

uniform sampler2D fern_tex : source_color, filter_linear, repeat_enable;
uniform vec2 label_size = vec2(440.0, 96.0);

varying vec2 local_uv;

void vertex() {
    local_uv = VERTEX / max(label_size, vec2(1.0, 1.0));
}

void fragment() {
    vec4 glyph = texture(TEXTURE, UV);
    // Label renders outline in COLOR (#6e1010) and interior in white (1,1,1).
    float is_fill = smoothstep(0.55, 0.85, COLOR.g);
    vec4 fern = texture(fern_tex, clamp(local_uv, 0.0, 1.0));
    vec3 final_rgb = mix(COLOR.rgb, fern.rgb, is_fill);
    COLOR = vec4(final_rgb, glyph.a);
}
