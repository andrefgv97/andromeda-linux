/*
    Los fondos animados de Andromeda: tres por tema. El primero de cada tema es el que trae puesto.

    escena y variante: qué se dibuja (escenas/) y con qué colores. luz: necesita tarjeta gráfica; sin ella se
    ve su foto (images/fijos/). foto: el fondo fijo que se le parece, si no tiene una propia. ritmo: cuántas
    veces por segundo se mueve. También lo lee andromeda/fondos.py: lo que va entre corchetes es JSON.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
.pragma library

var temas = {
    "cosmico": { "es": "Andromeda cósmico", "en": "Andromeda Cosmic" },
    "consola": { "es": "Consola luminosa", "en": "Glowing Console" },
    "cristal": { "es": "Cristal brillante", "en": "Bright Crystal" },
    "lino": { "es": "Lino y cuero", "en": "Linen & Leather" },
    "metal": { "es": "Metal y tela", "en": "Metal & Fabric" },
    "papel": { "es": "Cuero y papel", "en": "Leather & Paper" },
    "mercury": { "es": "Mercury oscuro", "en": "Mercury Dark" },
    "mercuryclaro": { "es": "Mercury claro", "en": "Mercury Light" }
};

var todos = [
    {"id": "galaxia", "tema": "cosmico", "nombre": {"es": "La galaxia", "en": "The galaxy"}, "detalle": {"es": "Andrómeda gira despacio y de noche caen fugaces", "en": "Andromeda spins slowly, and meteors fall at night"}, "escena": "Galaxia", "variante": "", "luz": false, "foto": "AndromedaCosmico", "ritmo": 20, "acento": "#8B5CF6"},
    {"id": "lluvia", "tema": "cosmico", "nombre": {"es": "Lluvia de código y notas", "en": "Rain of code and notes"}, "detalle": {"es": "Código y notas en cian y violeta", "en": "Code and notes in cyan and violet"}, "escena": "Lluvia", "variante": "cosmica", "luz": true, "foto": "", "ritmo": 30, "acento": "#22D3EE"},
    {"id": "anillos", "tema": "consola", "nombre": {"es": "Anillos de neón", "en": "Neon rings"}, "detalle": {"es": "Giran cada uno a su paso", "en": "Each one turns at its own pace"}, "escena": "Anillos", "variante": "", "luz": true, "foto": "", "ritmo": 30, "acento": "#0C2A0C"},
    {"id": "lluvia-verde", "tema": "consola", "nombre": {"es": "Lluvia de código", "en": "Code rain"}, "detalle": {"es": "Código y notas que caen sobre vidrio negro", "en": "Code and notes falling on black glass"}, "escena": "Lluvia", "variante": "verde", "luz": true, "foto": "", "ritmo": 30, "acento": "#22C55E"},
    {"id": "oido", "tema": "consola", "nombre": {"es": "El oído de la máquina", "en": "The machine's ear"}, "detalle": {"es": "Una cóclea de vidrio, viva, con sus cables enchufados", "en": "A living glass cochlea with its cables plugged in"}, "escena": "Oido", "variante": "", "luz": true, "foto": "", "ritmo": 30, "acento": "#2BD62F"},
    {"id": "laminas", "tema": "cristal", "nombre": {"es": "Láminas de vidrio", "en": "Panes of glass"}, "detalle": {"es": "Flotan a distinta profundidad", "en": "They float at different depths"}, "escena": "Laminas", "variante": "", "luz": false, "foto": "AndromedaCristal", "ritmo": 20, "acento": "#0B4F8F"},
    {"id": "lino", "tema": "lino", "nombre": {"es": "La mesa de lino", "en": "The linen table"}, "detalle": {"es": "La lámpara se mece y sigue al puntero", "en": "The lamp sways and follows the pointer"}, "escena": "Mesa", "variante": "lino", "luz": false, "foto": "AndromedaLino", "ritmo": 20, "acento": "#2C2E33"},
    {"id": "metal", "tema": "metal", "nombre": {"es": "La mesa del taller", "en": "The workbench"}, "detalle": {"es": "La lámpara se mece y sigue al puntero", "en": "The lamp sways and follows the pointer"}, "escena": "Mesa", "variante": "metal", "luz": false, "foto": "AndromedaMetal", "ritmo": 20, "acento": "#33373D"},
    {"id": "papel", "tema": "papel", "nombre": {"es": "La mesa de madera", "en": "The wooden desk"}, "detalle": {"es": "La lámpara se mece y sigue al puntero", "en": "The lamp sways and follows the pointer"}, "escena": "Mesa", "variante": "papel", "luz": false, "foto": "AndromedaPapel", "ritmo": 20, "acento": "#6B4728"},
    {"id": "sigilo", "tema": "mercury", "nombre": {"es": "El sigilo", "en": "The sigil"}, "detalle": {"es": "Mira hacia el puntero y su piedra respira", "en": "It looks at the pointer, and its stone breathes"}, "escena": "Sigilo", "variante": "noche", "luz": false, "foto": "AndromedaMercury", "ritmo": 10, "acento": "#D9B46A"},
    {"id": "sigilo-dia", "tema": "mercuryclaro", "nombre": {"es": "El sigilo, de día", "en": "The sigil, by day"}, "detalle": {"es": "Mira hacia el puntero y su piedra respira", "en": "It looks at the pointer, and its stone breathes"}, "escena": "Sigilo", "variante": "dia", "luz": false, "foto": "AndromedaMercuryClaro", "ritmo": 10, "acento": "#8E6A1E"}
];

function buscar(ident) {
    return todos.find((x) => x.id === ident) || null;
}
