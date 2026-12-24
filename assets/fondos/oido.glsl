// Lo común a las piezas del oído: cada una es una malla que el vértice dobla y el fragmento alumbra.
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float reloj;
    float pieza;            // 0 caracol · 1 membrana · 2 fibras · 3 vestíbulo · 4 canal · 5 pinza · 6 clavija · 7 cable (y desde el tercero, hilo fino)
    float numero;           // cuál de las que son iguales
    vec2 lienzo;            // el tamaño del dibujo, en puntos
    vec2 puntero;
    vec3 giro;              // cuánto está volteado: guiñada, cabeceo y ladeo
    float tamano;           // alto de una unidad, en altos de pantalla
    vec2 centro;            // dónde va, en anchos y altos
    vec4 vidrio;            // la luz del vidrio
    vec4 viva;              // la luz de adentro
};

const float TAU = 6.2831853;
const float VUELTAS = 2.62;
const float MENGUA = 0.545;     // cada vuelta mide esto de la anterior
