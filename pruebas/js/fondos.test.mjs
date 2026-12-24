// Los guiones que fondos.py le manda a Plasma, con unos escritorios de mentira.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), "../../system_files/usr/share");

function guion(llamada) {
    const programa = `
import os, sys
os.environ["ANDROMEDA_FONDOS"] = sys.argv[1] + "/plasma/wallpapers/org.andromeda.vivos/contents"
sys.path.insert(0, sys.argv[1] + "/andromeda/python")
from andromeda import fondos
fondos.plasma = lambda guion: print(guion)
fondos.${llamada}`;
    return execFileSync("python3", ["-B", "-c", programa, RAIZ], { encoding: "utf8" });
}

// Un escritorio de Plasma: cada complemento guarda sus ajustes aparte.
function escritorio(plugin, ajustes = {}) {
    return {
        wallpaperPlugin: plugin, currentConfigGroup: [], recargas: 0, todos: { [plugin]: { ...ajustes } },
        get suyos() { return (this.todos[this.currentConfigGroup[1]] ??= {}); },
        readConfig(clave, falta) { return this.suyos[clave] ?? falta; },
        writeConfig(clave, valor) { this.suyos[clave] = valor; },
        reloadConfig() { this.recargas += 1; },
    };
}

function correr(texto, aqui, otros = []) {
    const dijo = [];
    new Function("desktops", "desktopsForActivity", "currentActivity", "print", texto)(
        () => [...aqui, ...otros], (cual) => (cual === "esta" ? aqui : otros), () => "esta", (x) => dijo.push(x));
    return dijo.join("");
}

test("poner un fondo, solo en el escritorio donde estás", () => {
    const aqui = escritorio("org.kde.image", { Image: "/home/andre/perro.jpg" }), otro = escritorio("org.kde.image");
    correr(guion('poner("oido")'), [aqui], [otro]);
    assert.equal(aqui.wallpaperPlugin, "org.andromeda.vivos");
    assert.deepEqual(aqui.todos["org.andromeda.vivos"], { Escena: "oido" });
    assert.equal(otro.wallpaperPlugin, "org.kde.image");
});

test("dice cuál está puesto", () => {
    const texto = guion("puesto()");
    assert.deepEqual(JSON.parse(correr(texto, [escritorio("org.andromeda.vivos", { Escena: "oido" })])), ["org.andromeda.vivos", { Escena: "oido", Material: "" }]);
    assert.deepEqual(JSON.parse(correr(texto, [])), ["", {}]);
});

test("los de antes pasan a la galería y se ven igual, en todos los escritorios", () => {
    const galaxia = escritorio("org.andromeda.cosmos", { Animacion: "true", Fugaces: "false", PausarSinAceleracion: "true" });
    const papel = escritorio("org.andromeda.mesa", { Material: "papel", Sigue: "false" });
    const vidrio = escritorio("org.andromeda.capas");
    const mercury = escritorio("org.andromeda.capas", { Material: "mercuryclaro" });
    const foto = escritorio("org.kde.image", { Image: "/home/andre/perro.jpg" });
    const dijo = correr(guion("mudar()"), [galaxia, foto], [papel, vidrio, mercury]);
    assert.equal(dijo, "4");
    assert.deepEqual(galaxia.todos["org.andromeda.vivos"], { Escena: "galaxia", Animacion: true, Fugaces: false, PausarSinAceleracion: true });
    assert.deepEqual(papel.todos["org.andromeda.vivos"], { Escena: "papel", Sigue: false });
    assert.equal(vidrio.todos["org.andromeda.vivos"].Escena, "laminas");
    assert.equal(mercury.todos["org.andromeda.vivos"].Escena, "sigilo-dia");
    assert.equal(foto.wallpaperPlugin, "org.kde.image");
    assert.equal(foto.recargas, 0);
});

test("la lluvia que se mueve sin tarjeta gráfica se queda como está", () => {
    const pedida = escritorio("org.andromeda.lluvia", { PausarSinAceleracion: "false" }), normal = escritorio("org.andromeda.lluvia");
    assert.equal(correr(guion("mudar()"), [pedida, normal]), "1");
    assert.equal(pedida.wallpaperPlugin, "org.andromeda.lluvia");
    assert.equal(normal.todos["org.andromeda.vivos"].Escena, "lluvia");
});

// ── Sudo en la lluvia de código ──────────────────────────────────────────────
const LLUVIA = readFileSync(join(RAIZ, "plasma/wallpapers/org.andromeda.vivos/contents/ui/escenas/Lluvia.qml"), "utf8");

test("la visita de Sudo se cose sin brincos: el cuadro que sigue es siempre el que llega", () => {
    const cuadroDe = new Function("respiro", `${LLUVIA.match(/function cuadroDe\(t\) \{[\s\S]*?\n    \}/)[0]} return cuadroDe;`)(4.8);
    let antes = cuadroDe(0);
    const vistos = new Set();
    for (let t = 0; t < 30; t += 0.01) {
        const [a, b, k] = cuadroDe(t);
        assert.ok(Number.isInteger(a) && Number.isInteger(b) && a >= 0 && a < 144 && b >= 0 && b < 144 && k >= 0 && k < 1, `${t}: ${a} ${b} ${k}`);
        // Al empezar a saludar o a atrapar sale del reposo, y su primer cuadro es ese mismo reposo.
        assert.ok(a === antes[0] || a === antes[1] || antes[1] === 0 && a % 48 === 0, `${t.toFixed(2)}: de ${antes} a ${a}`);
        antes = [a, b, k];
        vistos.add(a);
    }
    assert.equal(vistos.size, 144, "se usan todos los cuadros");
});

test("la nota llega cuando Sudo cierra las aletas y se va cuando las levanta", async () => {
    const { atrapa, saluda, reposo, CICLO } = await import("../../assets/fondos/visita/visita.mjs");
    assert.equal(CICLO, 4.8);
    assert.deepEqual([saluda.dura, atrapa.dura], [3, 3.6]);
    assert.match(LLUVIA, new RegExp(`Math\\.max\\(0, ${atrapa.cae} - t\\) / 1\\.3, vuela = Math\\.max\\(0, t - ${atrapa.suelta}\\)`));
    for (const uno of [saluda, atrapa])
        for (const [t, igual] of [[0, 0], [uno.dura, uno.dura]])
            for (const [hueso, q] of Object.entries(reposo(igual).q))
                q.forEach((x, i) => assert.ok(Math.abs(x - uno.f(t).q[hueso][i]) < 1e-6, `${hueso} en ${t}`));
});
