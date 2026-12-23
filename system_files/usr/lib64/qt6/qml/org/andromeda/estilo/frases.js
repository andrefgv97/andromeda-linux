/*
    Lo que dice la pantalla de arranque. La primera frase mira el reloj, el calendario y el
    cielo; las demás salen al azar, sin repetirse.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

.pragma library
.import "astronomia.js" as Astro
.import "meteoros.js" as Meteoros

var SIEMPRE = [
    ["Alineando constelaciones…", "Aligning constellations…"],
    ["Afinando el sistema a 440 Hz…", "Tuning the system to 440 Hz…"],
    ["Encendiendo el estudio…", "Warming up the studio…"],
    ["Soplándole al polvo del vinilo…", "Blowing the dust off the record…"],
    ["Calentando los bulbos…", "Heating up the tubes…"],
    ["Buscando la púa debajo del sillón…", "Looking for the pick under the couch…"],
    ["Contando hasta cuatro…", "Counting to four…"],
    ["Desenredando los cables…", "Untangling the cables…"],
    ["Sudo ya trae puesto el casco…", "Sudo already has the helmet on…"],
    ["Pidiéndole paciencia al vecino…", "Asking the neighbor for patience…"],
    ["Un, dos, tres, probando…", "Check, one, two…"],
    ["Bajándole al eco… no, subiéndole…", "Turning the echo down… no, up…"],
    ["Guardándote lugar en primera fila…", "Saving you a front-row seat…"],
    ["Quitándole el freno a la galaxia…", "Taking the brakes off the galaxy…"],
    ["Convenciendo al bajista de llegar temprano…", "Talking the bass player into being on time…"],
    ["Escuchando el silencio antes de la canción…", "Listening to the silence before the song…"]
];

// Días que valen una frase: mes-día.
var DIAS = {
    "1-1": ["Año nuevo, pista nueva.", "New year, new track."],
    "4-12": ["Un día como hoy, en 1961, alguien vio la Tierra desde afuera.", "On this day in 1961, someone saw Earth from the outside."],
    "6-21": ["Día de la Música. Hoy se toca.", "World Music Day. Today we play."],
    "7-13": ["Día mundial del rock. Tú sabes qué hacer.", "World Rock Day. You know what to do."],
    "7-20": ["Un día como hoy, en 1969, alguien caminó en la Luna.", "On this day in 1969, someone walked on the Moon."],
    "8-25": ["Un día como hoy, en 1991, un estudiante presentó su pasatiempo: Linux.", "On this day in 1991, a student introduced his hobby: Linux."],
    "10-5": ["Esta noche, en 1923, Hubble tomó la foto que sacó a Andrómeda de la Vía Láctea.", "On this night in 1923, Hubble took the photo that moved Andromeda out of the Milky Way."],
    "10-31": ["Noche de Brujas. El Modo Phantom ya viene disfrazado.", "Halloween. Phantom Mode is already in costume."],
    "11-22": ["Santa Cecilia. Feliz día del músico.", "Saint Cecilia's day. Happy Musicians' Day."],
    "12-4": ["Hoy cumple años Andromeda Linux.", "Today is Andromeda Linux's birthday."],
    "12-6": ["Esta noche caen las Andromédidas. Sí: nuestra propia lluvia de estrellas.", "The Andromedids fall tonight. Yes: our very own meteor shower."],
    "12-24": ["Felices fiestas. El estudio no cierra.", "Happy holidays. The studio never closes."],
    "12-25": ["Felices fiestas. El estudio no cierra.", "Happy holidays. The studio never closes."],
    "12-31": ["Última sesión del año. Que se oiga.", "Last session of the year. Make it loud."]
};

// La frase del momento: el día primero, luego el cielo, luego la hora.
function delMomento(fecha) {
    const dia = DIAS[(fecha.getMonth() + 1) + "-" + fecha.getDate()];
    if (dia) {
        return dia;
    }
    const hora = fecha.getHours();
    if (hora >= 17 || hora < 5) {
        for (const una of Meteoros.activas(fecha)) {
            // Las que vale la pena salir a ver, y solo cerca de su máximo.
            if (una.lluvia.thz >= 10 && una.thz >= una.lluvia.thz / 2) {
                return ["Esta noche caen las " + una.lluvia.es + ". Pide un riff.", "The " + una.lluvia.en + " fall tonight. Wish for a riff."];
            }
        }
        const luz = Astro.luna(fecha).luz;
        if (luz > 0.985) {
            return ["Luna llena. Nosotros no aullamos: afinamos.", "Full Moon. We don't howl. We tune."];
        }
        if (luz < 0.015) {
            return ["Sin Luna esta noche: buen cielo para Andrómeda.", "No Moon tonight: a good sky for Andromeda."];
        }
    }
    if (hora < 5) {
        return ["Es tarde. A esta hora salen las mejores.", "It's late. This is when the good ones come out."];
    }
    if (hora < 12) {
        return fecha.getDay() === 1
            ? ["Lunes. Empieza por la canción, no por el correo.", "Monday. Start with the song, not the inbox."]
            : ["Buenos días. El estudio ya huele a café.", "Good morning. The studio already smells like coffee."];
    }
    if (hora < 19) {
        return ["Buenas tardes. Todo listo para tocar.", "Good afternoon. Everything is ready to play."];
    }
    return fecha.getDay() === 5
        ? ["Viernes en la noche. Súbele.", "Friday night. Turn it up."]
        : ["Buenas noches. Las luces ya están bajas.", "Good evening. The lights are already low."];
}

// Las frases de este arranque, en orden.
function elegir(fecha, espanol, azar) {
    const dado = azar || Math.random;
    const sobran = SIEMPRE.slice();
    const lista = [delMomento(fecha)];
    while (sobran.length > 0) {
        lista.push(sobran.splice(Math.floor(dado() * sobran.length), 1)[0]);
    }
    return lista.map(f => f[espanol ? 0 : 1]);
}
