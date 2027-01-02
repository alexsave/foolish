shader_type canvas_item;

// Draws only what lies outside the box from (0, 0) to `box`: CSS puts no shadow inside one.
uniform vec2 box;
varying vec2 at;

void vertex() {
    at = VERTEX;
}

void fragment() {
    if (all(greaterThan(at, vec2(0.0))) && all(lessThan(at, box))) discard;
}
