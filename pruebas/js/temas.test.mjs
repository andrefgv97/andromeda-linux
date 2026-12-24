// El guion que el cambio de tema le manda a Plasma (temas.py), con un escritorio de mentira.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), "../../system_files/usr/share/andromeda");

// El guion tal como sale de Python, con el tema, la opción del fondo y el tema que había.
function guion(tema, fondo = "None", antes = "cosmico") {
    const programa = `
import os, sys
os.environ["ANDROMEDA_TEMAS"] = sys.argv[1] + "/temas"
os.environ["ANDROMEDA_FONDOS"] = sys.argv[1] + "/../plasma/wallpapers/org.andromeda.vivos/contents"
os.environ["XDG_CONFIG_HOME"] = "/no-hay"
sys.path.insert(0, sys.argv[1] + "/python")
from andromeda import fondos, temas
fondos.plasma = lambda guion: print(guion)
temas._escritorio(temas.buscar(sys.argv[2]), ${fondo}, sys.argv[3])`;
    return execFileSync("python3", ["-B", "-c", programa, RAIZ, tema, antes], { encoding: "utf8" });
}

function escritorio(plugin, ajustes = {}) {
    return {
        wallpaperPlugin: plugin, currentConfigGroup: [], recargas: 0, ajustes,
        readConfig(clave, falta) { return this.ajustes[clave] ?? falta; },
        writeConfig(clave, valor) { this.ajustes[clave] = valor; },
        reloadConfig() { this.recargas += 1; },
    };
}

// `otros` son los de las demás Actividades: Plasma los da todos juntos en desktops().
function correr(texto, escritorios, paneles = [], gridUnit = 16, otros = []) {
    const dijo = [];
    new Function("desktops", "desktopsForActivity", "currentActivity", "panels", "gridUnit", "print", texto)(
        () => [...otros, ...escritorios], (cual) => (cual === "esta" ? escritorios : otros), () => "esta", () => paneles, gridUnit, (x) => dijo.push(x));
    return dijo.join("");
}

const DE_FABRICA = JSON.parse(readFileSync(join(RAIZ, "temas/cosmico.json"), "utf8")).dock;
const barra = (height) => ({ location: "top", floating: false, height });
const dock = (height, floating = true) => ({ location: "bottom", floating, height });

test("cambia el fondo que era de Andromeda", () => {
    for (const antes of ["org.andromeda.cosmos", "org.andromeda.lluvia", "org.andromeda.mesa", "org.andromeda.vivos"]) {
        const e = escritorio(antes);
        correr(guion("lino"), [e]);
        assert.equal(e.wallpaperPlugin, "org.andromeda.vivos");
        assert.deepEqual(e.currentConfigGroup, ["Wallpaper", "org.andromeda.vivos", "General"]);
        assert.equal(e.ajustes.Escena, "lino");
        assert.equal(e.recargas, 1);
    }
});

test("cuenta qué fondo tenía, para que el tema que se va se acuerde", () => {
    const e = escritorio("org.andromeda.vivos", { Escena: "oido" });
    assert.equal(correr(guion("lino", "None", "consola"), [e]), "oido");
    assert.equal(e.ajustes.Escena, "lino");
    // Volver a poner el mismo tema no cambia el fondo que se le eligió.
    const f = escritorio("org.andromeda.vivos", { Escena: "oido" });
    assert.equal(correr(guion("consola", "None", "consola"), [f]), "oido");
    assert.equal(f.ajustes.Escena, "oido");
    assert.equal(f.recargas, 0);
    assert.equal(correr(guion("lino"), [escritorio("org.kde.image")]), "");
});

test("los escritorios de las otras caras del Cubo se quedan con el suyo", () => {
    const este = escritorio("org.andromeda.cosmos"), otro = escritorio("org.andromeda.lluvia");
    correr(guion("lino"), [este], [], 16, [otro]);
    assert.equal(este.wallpaperPlugin, "org.andromeda.vivos");
    assert.equal(otro.wallpaperPlugin, "org.andromeda.lluvia");
    assert.equal(otro.recargas, 0);
    // Y si Plasma no supiera cuál es la de ahora, a los que haya.
    correr(guion("lino"), [], [], 16, [otro]);
    assert.equal(otro.wallpaperPlugin, "org.andromeda.vivos");
});

test("los fondos fijos de Andromeda también son nuestros; una foto propia, no", () => {
    const fijo = escritorio("org.kde.image", { Image: "file:///usr/share/wallpapers/AndromedaCosmico/" });
    const vacio = escritorio("org.kde.image");
    const foto = escritorio("org.kde.image", { Image: "file:///home/andre/Imágenes/perro.jpg" });
    const ajeno = escritorio("org.kde.slideshow");
    correr(guion("lino"), [fijo, vacio, foto, ajeno]);
    assert.equal(fijo.wallpaperPlugin, "org.andromeda.vivos");
    assert.equal(vacio.wallpaperPlugin, "org.andromeda.vivos");
    assert.equal(foto.wallpaperPlugin, "org.kde.image");
    assert.equal(foto.recargas, 0);
    assert.equal(ajeno.wallpaperPlugin, "org.kde.slideshow");
});

test("--con-fondo cambia hasta la foto; --sin-fondo no toca ninguno", () => {
    const foto = escritorio("org.kde.image", { Image: "/home/andre/perro.jpg" });
    correr(guion("lino", "True"), [foto]);
    assert.equal(foto.wallpaperPlugin, "org.andromeda.vivos");
    const nuestro = escritorio("org.andromeda.cosmos");
    correr(guion("lino", "False"), [nuestro]);
    assert.equal(nuestro.wallpaperPlugin, "org.andromeda.cosmos");
});

test("el dock toma el alto del tema, si sigue como lo dimos", () => {
    // 54 es el que daban las primeras versiones del cósmico, con la letra en 10 puntos.
    for (const alto of [54, 62, 66]) {
        const d = dock(alto);
        correr(guion("lino"), [], [barra(30), d]);
        assert.equal(d.height, 66);
        correr(guion("cosmico"), [], [d]);
        assert.equal(d.height, DE_FABRICA);
    }
});

test("una cuenta nueva nace con el dock del alto que pide el tema", () => {
    const diseno = readFileSync(join(RAIZ, "../plasma/look-and-feel/org.andromeda.cosmico.desktop/contents/layouts/org.kde.plasma.desktop-layout.js"), "utf8");
    const cuenta = diseno.match(/dock\.height = (.+);/)[1];
    assert.equal(new Function("gridUnit", `return ${cuenta}`)(16), DE_FABRICA);
    assert.equal(new Function("gridUnit", `return ${cuenta}`)(27), 2 * Math.round((DE_FABRICA * 1.5) / 2));
});

test("la barra, un dock de otro tamaño o uno pegado a la orilla no se tocan", () => {
    const [b, grande, pegado] = [barra(54), dock(90), dock(54, false)];
    correr(guion("lino"), [], [b, grande, pegado]);
    assert.deepEqual([b.height, grande.height, pegado.height], [54, 90, 54]);
});

test("con la letra del sistema más grande, el dock crece con ella", () => {
    const crecido = (alto) => 2 * Math.round((alto * 1.5) / 2);
    const d = dock(crecido(66));
    correr(guion("cosmico"), [], [d], 27);
    assert.equal(d.height, crecido(DE_FABRICA));
});
