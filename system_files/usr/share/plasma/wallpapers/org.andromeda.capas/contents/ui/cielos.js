// Lo escribe assets/temas/cielos.py: los lugares del cielo de Mercury. x, y: en anchos y altos de pantalla; lado: en pixeles de
// una ventana de 1440 (el del sigilo, en altos de pantalla); hondo: cuánto se recorre con el puntero; fase: en qué momento va.
//
// SPDX-FileCopyrightText: 2026 Andromeda Linux
// SPDX-License-Identifier: GPL-2.0-or-later

.pragma library

var cielos = {
 "mercury": {
  "estrellas": [
   {
    "x": 0.27,
    "y": 0.21,
    "lado": 14.56,
    "dibujo": "estrella-hueso",
    "op": 0.825,
    "hondo": 0.0097,
    "titila": false,
    "fase": 0.0
   },
   {
    "x": 0.63,
    "y": 0.08,
    "lado": 17.92,
    "dibujo": "estrella-oro",
    "op": 0.825,
    "hondo": 0.011,
    "titila": false,
    "fase": 0.618
   },
   {
    "x": 0.08,
    "y": 0.47,
    "lado": 13.44,
    "dibujo": "estrella-hueso",
    "op": 0.63,
    "hondo": 0.0093,
    "titila": false,
    "fase": 1.236
   },
   {
    "x": 0.73,
    "y": 0.58,
    "lado": 12.32,
    "dibujo": "estrella-hueso",
    "op": 0.57,
    "hondo": 0.0088,
    "titila": false,
    "fase": 1.854
   },
   {
    "x": 0.55,
    "y": 0.86,
    "lado": 15.68,
    "dibujo": "estrella-oro",
    "op": 0.63,
    "hondo": 0.0102,
    "titila": false,
    "fase": 0.472
   },
   {
    "x": 0.36,
    "y": 0.66,
    "lado": 11.2,
    "dibujo": "estrella-hueso",
    "op": 0.45,
    "hondo": 0.0084,
    "titila": false,
    "fase": 1.09
   },
   {
    "x": 0.84,
    "y": 0.27,
    "lado": 14.56,
    "dibujo": "estrella-hueso",
    "op": 0.675,
    "hondo": 0.0097,
    "titila": false,
    "fase": 1.708
   },
   {
    "x": 0.19,
    "y": 0.82,
    "lado": 10.08,
    "dibujo": "estrella-hueso",
    "op": 0.45,
    "hondo": 0.008,
    "titila": false,
    "fase": 0.326
   },
   {
    "x": 0.92,
    "y": 0.72,
    "lado": 12.32,
    "dibujo": "estrella-oro",
    "op": 0.54,
    "hondo": 0.0088,
    "titila": false,
    "fase": 0.944
   },
   {
    "x": 0.45,
    "y": 0.33,
    "lado": 8.96,
    "dibujo": "estrella-hueso",
    "op": 0.39,
    "hondo": 0.0075,
    "titila": false,
    "fase": 1.562
   },
   {
    "x": 0.14,
    "y": 0.13,
    "lado": 8.96,
    "dibujo": "estrella-hueso",
    "op": 0.63,
    "hondo": 0.0075,
    "titila": true,
    "fase": 0.18
   },
   {
    "x": 0.67,
    "y": 0.38,
    "lado": 11.2,
    "dibujo": "estrella-oro",
    "op": 0.6,
    "hondo": 0.0084,
    "titila": true,
    "fase": 0.798
   },
   {
    "x": 0.88,
    "y": 0.09,
    "lado": 8.96,
    "dibujo": "estrella-hueso",
    "op": 0.51,
    "hondo": 0.0075,
    "titila": true,
    "fase": 1.416
   },
   {
    "x": 0.31,
    "y": 0.92,
    "lado": 10.08,
    "dibujo": "estrella-hueso",
    "op": 0.45,
    "hondo": 0.008,
    "titila": true,
    "fase": 0.034
   },
   {
    "x": 0.78,
    "y": 0.89,
    "lado": 12.32,
    "dibujo": "estrella-oro",
    "op": 0.48,
    "hondo": 0.0088,
    "titila": true,
    "fase": 0.652
   },
   {
    "x": 0.205,
    "y": 0.345,
    "lado": 30,
    "dibujo": "puntas-oro",
    "op": 0.62,
    "hondo": 0.013,
    "titila": true,
    "fase": 0.35
   },
   {
    "x": 0.745,
    "y": 0.185,
    "lado": 38,
    "dibujo": "puntas-hueso",
    "op": 0.6,
    "hondo": 0.013,
    "titila": true,
    "fase": 0.9
   },
   {
    "x": 0.865,
    "y": 0.505,
    "lado": 24,
    "dibujo": "puntas-oro",
    "op": 0.55,
    "hondo": 0.013,
    "titila": true,
    "fase": 1.45
   },
   {
    "x": 0.105,
    "y": 0.69,
    "lado": 22,
    "dibujo": "puntas-hueso",
    "op": 0.46,
    "hondo": 0.013,
    "titila": true,
    "fase": 2.0
   }
  ],
  "sigilo": {
   "x": 0.5,
   "y": 0.468,
   "lado": 0.6,
   "op": 0.23,
   "piedra": 0.42,
   "brasa": 0.2
  }
 },
 "mercuryclaro": {
  "estrellas": [
   {
    "x": 0.7,
    "y": 0.13,
    "lado": 30.8,
    "dibujo": "estrella-luz",
    "op": 0.9,
    "hondo": 0.0161,
    "titila": true,
    "fase": 0.0
   },
   {
    "x": 0.79,
    "y": 0.21,
    "lado": 22.4,
    "dibujo": "estrella-luz",
    "op": 0.825,
    "hondo": 0.0128,
    "titila": true,
    "fase": 0.618
   },
   {
    "x": 0.9,
    "y": 0.16,
    "lado": 39.2,
    "dibujo": "estrella-luz",
    "op": 0.75,
    "hondo": 0.0194,
    "titila": true,
    "fase": 1.236
   },
   {
    "x": 0.84,
    "y": 0.34,
    "lado": 28.0,
    "dibujo": "estrella-luz",
    "op": 0.675,
    "hondo": 0.015,
    "titila": true,
    "fase": 1.854
   },
   {
    "x": 0.66,
    "y": 0.27,
    "lado": 19.04,
    "dibujo": "estrella-luz",
    "op": 0.675,
    "hondo": 0.0115,
    "titila": true,
    "fase": 0.472
   },
   {
    "x": 0.74,
    "y": 0.42,
    "lado": 23.52,
    "dibujo": "estrella-luz",
    "op": 0.51,
    "hondo": 0.0132,
    "titila": true,
    "fase": 1.09
   },
   {
    "x": 0.93,
    "y": 0.41,
    "lado": 20.16,
    "dibujo": "estrella-luz",
    "op": 0.54,
    "hondo": 0.0119,
    "titila": true,
    "fase": 1.708
   },
   {
    "x": 0.58,
    "y": 0.16,
    "lado": 16.8,
    "dibujo": "estrella-luz",
    "op": 0.54,
    "hondo": 0.0106,
    "titila": true,
    "fase": 0.326
   },
   {
    "x": 0.96,
    "y": 0.27,
    "lado": 25.76,
    "dibujo": "estrella-luz",
    "op": 0.63,
    "hondo": 0.0141,
    "titila": true,
    "fase": 0.944
   },
   {
    "x": 0.62,
    "y": 0.47,
    "lado": 15.68,
    "dibujo": "estrella-luz",
    "op": 0.39,
    "hondo": 0.0102,
    "titila": true,
    "fase": 1.562
   }
  ],
  "sigilo": {
   "x": 0.5,
   "y": 0.468,
   "lado": 0.6,
   "op": 0.3,
   "piedra": 0.42,
   "brasa": 0.1
  }
 }
};
