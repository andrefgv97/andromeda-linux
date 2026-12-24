#version 440
/*
    Pone cada dibujo en su lugar, sin más. El que trae Qt solo viene para la versión más vieja de OpenGL ES, que es
    la que a veces usa KWin, y los dibujos del Cubo necesitan la siguiente: tienen que ser de la misma.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec4 qt_Vertex;
layout(location = 1) in vec2 qt_MultiTexCoord0;
layout(location = 0) out vec2 qt_TexCoord0;
layout(std140, binding = 0) uniform lugar {
    mat4 qt_Matrix;
    float qt_Opacity;
};

void main()
{
    qt_TexCoord0 = qt_MultiTexCoord0;
    gl_Position = qt_Matrix * qt_Vertex;
}
