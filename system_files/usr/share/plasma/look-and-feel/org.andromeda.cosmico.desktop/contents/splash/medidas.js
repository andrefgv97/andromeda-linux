// Hecho por assets/arranque/armar.py: no se edita a mano.
// SPDX-FileCopyrightText: 2026 Andromeda Linux
// SPDX-License-Identifier: GPL-2.0-or-later
.pragma library

// Todo va en puntos del lienzo del modelo; en una pantalla de 1080 de alto, cada uno mide 0.9.
var CHICO = 0.9;
// Cuánto se acerca la cámara, y hacia qué altura de la pantalla (de 0 a 1)
var CERCA = 1.28, MIRA = 0.45;
// Desde el centro de la pantalla: la esquina del lienzo y el renglón del nombre
var ORIGEN = [-345.55556, -353.33333], NOMBRE = 272.22222;
// Dónde va cada capa: x, y, ancho y alto
var PIEZAS = {
    mueble: [-30, -22, 816, 631],
    brillo: [38, 81.5, 478.5, 417.5],
    brazo: [498.5, 15, 130, 382.5],
    sombra: [430, 67.5, 223, 399],
    sonando: [419, 64, 231.5, 378],
};
// La cara del disco, de 610 × 610, a su lugar en el lienzo (3 × 3, por renglones), y el aire de su imagen
var LADO = 610, AIRE = 2.71111;
var CARA = [0.68668203, 0.0039509467, 60.954541, -0.063067822, 0.4790478, 134.92354, 3.1207247e-05, -0.00023704219, 1.0588788];
// La cámara (3 × 4) y el brazo: su pivote, su ángulo dormido y sonando, y cuánto se levanta
var CAMARA = [67.556637, -0.38869547, -11.606402, 357.45013, -6.2046957, -47.12933, -48.609557, 274.10851, 0.0030702046, 0.023320495, -0.032374874, 1];
var PIVOTE = [3.95, 2.45, 0.76];
var DESCANSA = 0.415, TOCA = 0.637, ALZA = 0.075;
// Dónde queda la aguja, desde el pivote (a un lado y al frente), y el disco (su centro y su radio): para las pruebas
var AGUJA = [0.1275, 5.572], DISCO = [-1.25, 0, 3.05];
