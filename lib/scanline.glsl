//!HOOK MAIN
//!BIND HOOKED
//!DESC Channel 3 CRT scanlines

vec4 hook() {
    vec4 color = HOOKED_texOff(vec2(0.0));
    float row = floor(HOOKED_pos.y * HOOKED_size.y);
    float dim = mod(row, 2.0) < 1.0 ? 1.0 : 0.72;
    color.rgb *= dim;
    return color;
}
