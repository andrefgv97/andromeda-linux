.pragma library

/*
    Métrica del español: cuántas sílabas tiene cada verso y con cuáles rima.

    Cuenta como se cuenta en poesía: une la vocal en que termina una palabra con la que empieza la
    siguiente (sinalefa), y suma o resta una según el acento del final. Es una cuenta, no una
    sentencia: quien canta puede partir donde quiera.

    medir(["Volverán las oscuras golondrinas", …])
        → [{ silabas: 11, letra: "A", grupo: 0, raro: false }, …], y null en los renglones vacíos

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

const FUERTES = "aeoáéó", DEBILES = "iuü", TILDADAS = "íú";
const esVocal = c => FUERTES.includes(c) || DEBILES.includes(c) || TILDADAS.includes(c);

// Cada palabra, como suena para contarla: sin la h muda, sin la u de «que» y «gui», y la y del
// final como i. Las mayúsculas son sonidos de dos letras: C es ch, Y es ll, R es rr, W es hue-.
function sonido(palabra) {
    return palabra.toLowerCase().replace(/[^a-záéíóúüñ]/g, "")
        .replace(/qu(?=[eiéí])/g, "k").replace(/gu(?=[eiéí])/g, "g")
        .replace(/ch/g, "C").replace(/ll/g, "Y").replace(/rr/g, "R")
        .replace(/^h(?=[iu][aeoáéó])/, "W").replace(/h/g, "")
        .replace(/y(?![aeiouáéíóúü])/g, "i").replace(/y/g, "Y");
}

// Los núcleos de las sílabas: grupos de vocales que se dicen de un golpe (diptongos y triptongos).
function nucleos(p) {
    const lista = [];
    let actual = null;
    for (let i = 0; i < p.length; ++i) {
        const c = p[i];
        if (!esVocal(c)) {
            actual = null;
            continue;
        }
        if (actual) {
            const ultima = actual.texto[actual.texto.length - 1];
            const hayFuerte = [...actual.texto].some(x => FUERTES.includes(x) || TILDADAS.includes(x));
            let juntas;
            if (DEBILES.includes(c)) {
                juntas = ultima !== c && (FUERTES.includes(ultima) || TILDADAS.includes(ultima) ? !TILDADAS.includes(ultima) : !hayFuerte);
            } else {
                juntas = DEBILES.includes(ultima) && !hayFuerte;
            }
            if (juntas) {
                actual.texto += c;
                continue;
            }
        }
        actual = { texto: c, desde: i };
        lista.push(actual);
    }
    return lista;
}

function analizar(palabra) {
    const p = sonido(palabra);
    if (!p) {
        return null;
    }
    const n = nucleos(p);
    if (!n.length) {
        return null;
    }
    const conY = /y$/i.test(palabra.replace(/[^a-zñáéíóúü]/gi, ""));
    let tonica = n.findIndex(x => /[áéíóú]/.test(x.texto));
    if (/mente$/.test(p) && n.length > 2) {
        tonica = n.length - 2;                      // «lentamente» suena como dos palabras
    } else if (tonica < 0) {
        const llana = /[aeiou]$/.test(p) && !conY || /[aeiou][ns]$/.test(p);
        tonica = n.length < 2 ? 0 : llana ? n.length - 2 : n.length - 1;
    }
    return { p, nucleos: n, tonica, conY: conY && p.length > 1, unida: false };
}

const sinTildes = s => s.replace(/[áéíóúü]/g, c => "aeiouu"["áéíóúü".indexOf(c)]);

function verso(linea) {
    const palabras = linea.split(/[\s—–/]+/).map(analizar).filter(x => x);
    if (!palabras.length) {
        return null;
    }
    let silabas = palabras.reduce((s, x) => s + x.nucleos.length, 0);
    for (let i = 0; i < palabras.length - 1; ++i) {
        const a = palabras[i], b = palabras[i + 1];
        if (a.conY || !esVocal(a.p[a.p.length - 1]) || !esVocal(b.p[0])) {
            continue;
        }
        // Una conjunción sola (y, e, o, u) se une a un lado, no a los dos.
        if (/^[ieou]$/.test(a.p) && a.unida) {
            continue;
        }
        silabas -= 1;
        if (/^[ieou]$/.test(b.p)) {
            b.unida = true;
        }
    }
    const u = palabras[palabras.length - 1], final = u.nucleos.length - u.tonica;
    silabas += final === 1 ? 1 : final >= 3 ? -1 : 0;

    // La rima empieza en la vocal que lleva el acento.
    const tonico = u.nucleos[u.tonica], fuerte = [...tonico.texto].findIndex(c => FUERTES.includes(c) || TILDADAS.includes(c));
    const desde = tonico.desde + (fuerte < 0 ? tonico.texto.length - 1 : fuerte);
    const perfecta = sinTildes(u.p.slice(desde)).replace(/v/g, "b").replace(/z/g, "s").replace(/c(?=[ei])/g, "s").replace(/g(?=[ei])/g, "j").replace(/[cq]/g, "k");
    const vocales = u.nucleos.slice(u.tonica).map(n => {
        const s = sinTildes(n.texto);
        return [...s].find(c => "aeo".includes(c)) || s[s.length - 1];
    });
    if (vocales.length > 2) {
        vocales.splice(1, vocales.length - 2);      // en las esdrújulas, la de en medio no cuenta
    }
    if (vocales.length > 1) {
        vocales[1] = { i: "e", u: "o" }[vocales[1]] || vocales[1];
    }
    return { silabas, perfecta, vocales: vocales.join("") + vocales.length };
}

// Las letras de la rima: primero la perfecta, después la de puras vocales. Mayúscula en los versos
// de más de ocho sílabas, como se anota siempre. «raro» es el que se sale de la medida de su estrofa.
function medir(lineas) {
    const v = lineas.map(verso), grupo = v.map(() => null);
    let siguiente = 0;
    const juntas = {};
    v.forEach((x, i) => {
        if (x) {
            (juntas["=" + x.perfecta] = juntas["=" + x.perfecta] || []).push(i);
        }
    });
    for (const quienes of Object.values(juntas)) {
        if (quienes.length > 1) {
            quienes.forEach(i => grupo[i] = siguiente);
            siguiente += 1;
        }
    }
    v.forEach((x, i) => {
        if (!x || grupo[i] !== null) {
            return;
        }
        const j = v.findIndex((y, k) => y && k !== i && y.vocales === x.vocales);
        if (j >= 0) {
            if (grupo[j] === null) {
                grupo[j] = siguiente;
                siguiente += 1;
            }
            grupo[i] = grupo[j];
        }
    });

    for (let a = 0; a < v.length;) {
        let b = a;
        while (b < v.length && v[b]) {
            b += 1;
        }
        const estrofa = v.slice(a, b), veces = {};
        estrofa.forEach(x => veces[x.silabas] = (veces[x.silabas] || 0) + 1);
        const [medida, cuantos] = Object.entries(veces).sort((x, y) => y[1] - x[1])[0] || [];
        estrofa.forEach(x => x.raro = estrofa.length > 2 && cuantos >= estrofa.length / 2 && x.silabas !== Number(medida));
        a = b + 1;
    }

    const orden = [];
    return v.map((x, i) => {
        if (!x) {
            return null;
        }
        if (grupo[i] === null) {
            return { silabas: x.silabas, raro: x.raro, grupo: -1, letra: "" };
        }
        if (!orden.includes(grupo[i])) {
            orden.push(grupo[i]);
        }
        const g = orden.indexOf(grupo[i]);
        return { silabas: x.silabas, raro: x.raro, grupo: g, letra: String.fromCharCode((x.silabas > 8 ? 65 : 97) + g % 26) };
    });
}
