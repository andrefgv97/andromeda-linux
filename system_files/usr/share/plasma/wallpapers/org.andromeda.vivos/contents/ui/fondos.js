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
    {"id": "agujero", "tema": "cosmico", "nombre": {"es": "Agujero negro", "en": "Black hole"}, "detalle": {"es": "Su disco gira y dobla la luz de las estrellas", "en": "Its disk spins and bends the light of the stars"}, "escena": "Agujero", "variante": "", "luz": true, "foto": "", "ritmo": 24, "acento": "#F0A04B"},
    {"id": "lluvia", "tema": "cosmico", "nombre": {"es": "Lluvia de código y notas", "en": "Rain of code and notes"}, "detalle": {"es": "Código y notas en cian y violeta", "en": "Code and notes in cyan and violet"}, "escena": "Lluvia", "variante": "cosmica", "luz": true, "foto": "", "ritmo": 30, "acento": "#22D3EE"},
    {"id": "anillos", "tema": "consola", "nombre": {"es": "Anillos de neón", "en": "Neon rings"}, "detalle": {"es": "Giran cada uno a su paso", "en": "Each one turns at its own pace"}, "escena": "Anillos", "variante": "", "luz": true, "foto": "", "ritmo": 30, "acento": "#0C2A0C"},
    {"id": "lluvia-verde", "tema": "consola", "nombre": {"es": "Lluvia de código", "en": "Code rain"}, "detalle": {"es": "Código y notas que caen sobre vidrio negro", "en": "Code and notes falling on black glass"}, "escena": "Lluvia", "variante": "verde", "luz": true, "foto": "", "ritmo": 30, "acento": "#22C55E"},
    {"id": "oido", "tema": "consola", "nombre": {"es": "El oído de la máquina", "en": "The machine's ear"}, "detalle": {"es": "Una cóclea de vidrio, viva, con sus cables enchufados", "en": "A living glass cochlea with its cables plugged in"}, "escena": "Oido", "variante": "", "luz": true, "foto": "", "ritmo": 30, "acento": "#2BD62F"},
    {"id": "laminas", "tema": "cristal", "nombre": {"es": "Láminas de vidrio", "en": "Panes of glass"}, "detalle": {"es": "Flotan a distinta profundidad", "en": "They float at different depths"}, "escena": "Laminas", "variante": "", "luz": false, "foto": "AndromedaCristal", "ritmo": 20, "acento": "#0B4F8F"},
    {"id": "burbujas", "tema": "cristal", "nombre": {"es": "Burbujas", "en": "Bubbles"}, "detalle": {"es": "Suben, se irisan y alguna se revienta", "en": "They rise and shimmer, and now and then one pops"}, "escena": "Burbujas", "variante": "", "luz": true, "foto": "", "ritmo": 30, "acento": "#0EA5E9"},
    {"id": "agua", "tema": "cristal", "nombre": {"es": "Agua clara", "en": "Clear water"}, "detalle": {"es": "El sol baila en el fondo y Sudo nada un rato", "en": "Sunlight dances on the bottom, and Sudo goes for a swim"}, "escena": "Agua", "variante": "", "luz": true, "foto": "", "ritmo": 30, "acento": "#0891B2"},
    {"id": "lino", "tema": "lino", "nombre": {"es": "La mesa de lino", "en": "The linen table"}, "detalle": {"es": "La lámpara se mece y sigue al puntero", "en": "The lamp sways and follows the pointer"}, "escena": "Mesa", "variante": "lino", "luz": false, "foto": "AndromedaLino", "ritmo": 20, "acento": "#2C2E33"},
    {"id": "tocadiscos", "tema": "lino", "nombre": {"es": "El tocadiscos", "en": "The turntable"}, "detalle": {"es": "Un vinilo a 33 vueltas, con Sudo de DJ", "en": "A record at 33 turns a minute, with Sudo as the DJ"}, "escena": "Tocadiscos", "variante": "", "luz": true, "foto": "", "ritmo": 30, "acento": "#8A5A34"},
    {"id": "hojas", "tema": "lino", "nombre": {"es": "Sombra de hojas", "en": "Leaf shade"}, "detalle": {"es": "La sombra de un árbol, con viento, sobre la tela", "en": "The shadow of a tree, in the wind, on the cloth"}, "escena": "Hojas", "variante": "", "luz": true, "foto": "", "ritmo": 24, "acento": "#3B3A36"},
    {"id": "metal", "tema": "metal", "nombre": {"es": "La mesa del taller", "en": "The workbench"}, "detalle": {"es": "La lámpara se mece y sigue al puntero", "en": "The lamp sways and follows the pointer"}, "escena": "Mesa", "variante": "metal", "luz": false, "foto": "AndromedaMetal", "ritmo": 20, "acento": "#33373D"},
    {"id": "mecanismo", "tema": "metal", "nombre": {"es": "El mecanismo", "en": "The movement"}, "detalle": {"es": "Un reloj por dentro, con sus rubíes, y a la hora", "en": "Inside a watch, rubies and all, and it tells the time"}, "escena": "Mecanismo", "variante": "", "luz": true, "foto": "", "ritmo": 30, "acento": "#6B7280"},
    {"id": "cinta", "tema": "metal", "nombre": {"es": "La grabadora de cinta", "en": "The tape machine"}, "detalle": {"es": "Da la hora, y sus agujas siguen lo que suena", "en": "It tells the time, and its needles follow what's playing"}, "escena": "Cinta", "variante": "", "luz": true, "foto": "", "ritmo": 30, "acento": "#57534E"},
    {"id": "papel", "tema": "papel", "nombre": {"es": "La mesa de madera", "en": "The wooden desk"}, "detalle": {"es": "La lámpara se mece y sigue al puntero", "en": "The lamp sways and follows the pointer"}, "escena": "Mesa", "variante": "papel", "luz": false, "foto": "AndromedaPapel", "ritmo": 20, "acento": "#6B4728"},
    {"id": "partitura", "tema": "papel", "nombre": {"es": "La partitura", "en": "The score"}, "detalle": {"es": "Una pluma escribe un vals, nota por nota", "en": "A quill writes a waltz, note by note"}, "escena": "Partitura", "variante": "", "luz": true, "foto": "", "ritmo": 30, "acento": "#8C6A3F"},
    {"id": "teatro", "tema": "papel", "nombre": {"es": "Teatro de papel", "en": "Paper theatre"}, "detalle": {"es": "Un paisaje recortado que cambia con la hora", "en": "A cut-out landscape that changes with the hour"}, "escena": "Teatro", "variante": "", "luz": true, "foto": "", "ritmo": 24, "acento": "#C2683E"},
    {"id": "sigilo", "tema": "mercury", "nombre": {"es": "El sigilo", "en": "The sigil"}, "detalle": {"es": "Mira hacia el puntero y su piedra respira", "en": "It looks at the pointer, and its stone breathes"}, "escena": "Sigilo", "variante": "noche", "luz": false, "foto": "AndromedaMercury", "ritmo": 10, "acento": "#D9B46A"},
    {"id": "azogue", "tema": "mercury", "nombre": {"es": "Azogue", "en": "Quicksilver"}, "detalle": {"es": "Gotas de mercurio que se juntan y se separan", "en": "Drops of mercury that meet and part"}, "escena": "Azogue", "variante": "noche", "luz": true, "foto": "", "ritmo": 30, "acento": "#C0C4CC"},
    {"id": "planetario", "tema": "mercury", "nombre": {"es": "El planetario", "en": "The orrery"}, "detalle": {"es": "Los siete metales, cada uno en su órbita", "en": "The seven metals, each in its orbit"}, "escena": "Planetario", "variante": "noche", "luz": true, "foto": "", "ritmo": 30, "acento": "#D9B46A"},
    {"id": "sigilo-dia", "tema": "mercuryclaro", "nombre": {"es": "El sigilo, de día", "en": "The sigil, by day"}, "detalle": {"es": "Mira hacia el puntero y su piedra respira", "en": "It looks at the pointer, and its stone breathes"}, "escena": "Sigilo", "variante": "dia", "luz": false, "foto": "AndromedaMercuryClaro", "ritmo": 10, "acento": "#8E6A1E"},
    {"id": "azogue-dia", "tema": "mercuryclaro", "nombre": {"es": "Oro líquido", "en": "Liquid gold"}, "detalle": {"es": "Gotas de oro sobre pergamino", "en": "Drops of gold on parchment"}, "escena": "Azogue", "variante": "dia", "luz": true, "foto": "", "ritmo": 30, "acento": "#B8892B"},
    {"id": "planetario-dia", "tema": "mercuryclaro", "nombre": {"es": "El planetario, de día", "en": "The orrery, by day"}, "detalle": {"es": "Los siete metales, cada uno en su órbita", "en": "The seven metals, each in its orbit"}, "escena": "Planetario", "variante": "dia", "luz": true, "foto": "", "ritmo": 30, "acento": "#8E6A1E"}
];

function buscar(ident) {
    return todos.find((x) => x.id === ident) || null;
}
