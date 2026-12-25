#version 440
/*
    Una pieza del teatro de papel, con la luz que le toca a esta hora. Lo que está lejos se pierde en el aire.
    Las banderitas de papel picado además se mecen: cuelgan de arriba y lo que más se mueve es la punta.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float cuanto;        // qué tanto aire hay de por medio
    float mece;          // banderitas: hacia dónde va la punta; 0, las demás piezas
    float cual;          // qué banderita (hay seis en la misma imagen)
    vec4 luz;
    vec4 aire;
};
layout(binding = 1) uniform sampler2D foto;

void main() {
    vec2 f = qt_TexCoord0;
    float claro = 1.0, dentro = 1.0;
    if (cual >= 0.0) {
        float y = f.y * f.y;
        f.x = (f.x - 0.5) * 1.12 + 0.5 - mece * 0.085 * y + 0.018 * sin(f.y * 6.0 + mece * 3.0) * f.y;
        f.y *= 1.0 + 0.030 * abs(mece) * f.y;
        dentro = step(0.004, f.x) * step(f.x, 0.996) * step(f.y, 0.985);     // sin «discard»: rompería la escala de la imagen en la orilla
        claro = 1.0 + 0.16 * mece * f.y + 0.07 * sin(f.x * 13.0 + mece * 4.0) * f.y;
        f.x = (cual + f.x) / 6.0;
    }
    vec4 c = texture(foto, f) * dentro;
    vec3 x = c.rgb * luz.rgb * claro;
    x = mix(x, aire.rgb * c.a, cuanto);
    fragColor = vec4(min(x, vec3(c.a)), c.a) * qt_Opacity;
}
