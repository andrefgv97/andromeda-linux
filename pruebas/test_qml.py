"""Los archivos QML, leídos sin abrirlos: un tropiezo que Qt deja pasar callado.

En QML, un id le gana a la propiedad, función o señal que se llame igual, aunque sean de la raíz del
archivo. Así se quedó encerrada la gente en Cabinas: la ventana preguntaba «¿ya voy saliendo?» y le
contestaba el papel de la impresora, que tenía ese id. Desde Qt 6.12 lo avisa qmllint
(id-shadows-member); aquí se revisa siempre, con cualquier versión.
"""

import re
import unittest

from apoyo import RAIZ

# Lo que cualquier Item ya trae. Con un id que se llame así, pasa lo mismo.
DE_FABRICA = set("x y z width height visible enabled opacity state states scale rotation focus activeFocus data parent children clip smooth layer top bottom left right".split())
ANTES_DE_REGLA = set("(,=:[!&|?{};+-*%<>~^") | {""}


def pelar(texto):
    """Sin comentarios, ni letras entre comillas, ni expresiones regulares: solo la estructura."""
    sale, i, fin, antes = [], 0, len(texto), ""
    while i < fin:
        c = texto[i]
        if texto.startswith("//", i):
            i = texto.find("\n", i) if "\n" in texto[i:] else fin
            continue
        if texto.startswith("/*", i):
            hasta = texto.find("*/", i + 2)
            hasta = fin if hasta < 0 else hasta + 2
            sale.append("\n" * texto.count("\n", i, hasta))
            i = hasta
            continue
        if c in "\"'`" or c == "/" and (antes in ANTES_DE_REGLA or re.search(r"\breturn\s*$", "".join(sale[-12:]))):
            j, clase = i + 1, False
            while j < fin and (texto[j] != c or clase):
                if c == "/" and texto[j] in "[]":
                    clase = texto[j] == "["
                j += 2 if texto[j] == "\\" else 1
            sale.append("\"\"" + "\n" * texto.count("\n", i, j))
            antes, i = "\"", j + 1
            continue
        sale.append(c)
        if not c.isspace():
            antes = c
        i += 1
    return "".join(sale)


def nombres(texto):
    """Los ids del archivo, y lo que declara su raíz: (ids, propios). Los alias que solo enseñan un id no cuentan."""
    limpio, hondo, propios, ids = pelar(texto), 0, set(), {}
    for numero, renglon in enumerate(limpio.split("\n"), 1):
        for dicho in re.finditer(r"[{}]|\bid:\s*([a-z_]\w*)|\b(?:property\s+(alias|[\w.<>]+)|function|signal)\s+([a-z_]\w*)\s*(:\s*([\w]+)\s*(?:$|;))?", renglon):
            if dicho[0] in "{}":
                hondo += 1 if dicho[0] == "{" else -1
            elif dicho[1]:
                ids.setdefault(dicho[1], numero)
            elif hondo == 1 and not (dicho[2] == "alias" and dicho[5] == dicho[3]):
                propios.add(dicho[3])
    return ids, propios


class Tapados(unittest.TestCase):
    def test_se_entiende_lo_que_se_lee(self):
        ids, propios = nombres("""
            import QtQuick
            // id: comentario
            Item {
                id: raiz
                property bool saliendo: false    /* id: otro */
                property alias area: area
                readonly property var regla: /[{"\\/]+/.exec("id: letras {")
                signal fuera(string cara)
                function salir() { const id = "{"; return /}"/.test(id); }
                Item { id: saliendo; property int adentro: 1 }
                Item { id: area }
            }
        """)
        self.assertEqual(set(ids), {"raiz", "saliendo", "area"})
        self.assertEqual(propios, {"saliendo", "regla", "fuera", "salir"})

    def test_ningun_id_tapa_algo_de_la_raiz(self):
        choques, vistos = [], 0
        for f in sorted((RAIZ / "usr").glob("share/*/**/*.qml")) + sorted((RAIZ / "usr/lib64/qt6/qml/org/andromeda").rglob("*.qml")):
            if "andromeda" not in str(f.relative_to(RAIZ)):
                continue                         # dentro de la imagen también están los de Plasma
            vistos += 1
            ids, propios = nombres(f.read_text())
            choques += [f"{f.relative_to(RAIZ)}:{ids[n]}: el id «{n}» tapa a lo que se llama igual en la raíz" for n in sorted(set(ids) & (propios | DE_FABRICA))]
        self.assertGreater(vistos, 100)
        self.assertEqual(choques, [])


if __name__ == "__main__":
    unittest.main()
