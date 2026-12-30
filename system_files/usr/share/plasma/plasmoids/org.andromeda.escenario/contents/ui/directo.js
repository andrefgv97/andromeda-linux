// SPDX-FileCopyrightText: 2026 Andromeda Linux
// SPDX-License-Identifier: GPL-2.0-or-later

// El público nunca debe heredar el atril por un cambio en la pantalla principal.
function repartir(pantallas, principal, elegidas) {
    const reparto = {};
    for (let i = 0; i < pantallas.length; ++i) {
        const p = pantallas[i];
        if (p) {
            reparto[p.name] = elegidas[p.name] || (pantallas.length < 2 || p.name === principal ? "atril" : "telon");
        }
    }
    return reparto;
}

function sinTelon(pantallas, reparto) {
    const nombres = [];
    for (let i = 0; i < pantallas.length; ++i) {
        if (pantallas[i]) {
            nombres.push(pantallas[i].name);
        }
    }
    return Object.keys(reparto).some((k) => reparto[k] === "telon" && !nombres.includes(k));
}

function papel(nombre, reparto, enEscena) {
    // Una salida nueva en pleno directo empieza con el telón negro.
    return reparto[nombre] || (enEscena ? "negro" : "nada");
}

// Un verso con acordes pero sin palabras también cuenta. Se omiten las acotaciones.
function siguiente(lineas, desde, paso) {
    for (let i = desde + paso; i >= 0 && i < lineas.length; i += paso) {
        const v = lineas[i];
        if (!v.s && (v.x !== "" || v.a)) {
            return i;
        }
    }
    return desde;
}

function proteccion(d) {
    const p = d.puesto || {};
    if (!p.avisos || !p.sonidos) {
        return "avisos";
    }
    if (!p.bloqueo || !p.suspension) {
        return "pantalla";
    }
    return "";
}
