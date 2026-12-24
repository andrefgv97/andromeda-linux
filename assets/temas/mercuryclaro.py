"""Mercury de día: pergamino, marfil y oro viejo.

Lo mismo que el oscuro, con los colores que usa la app en su tema claro: las hojas de marfil sobre el
pergamino, los filetes de oro viejo, las letras de tinta y las sombras de miel. La luz entra por la
derecha, como en su cielo de día.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

from mercury import METAL, Azogue


class MercuryClaro(Azogue):
    id, clave = "mercuryclaro", "MercuryClaro"
    corto = {"es": "mercury claro", "en": "mercury light"}
    nombre = {"es": "Mercury claro", "en": "Mercury Light"}
    descripcion = {"es": "Pergamino y marfil, con filetes de oro viejo y el sigilo de Alchemia Arcana", "en": "Parchment and ivory, with old gold fillets and the Alchemia Arcana sigil"}
    oscuro, de_dia = False, True
    iconos = "Andromeda-MercuryClaro"
    fondo_vivo = ("org.andromeda.capas", {"Material": "mercuryclaro"})
    fondo_fijo = "AndromedaMercuryClaro"
    sonidos = "andromeda-mercuryclaro"

    brillo, oro = "#4a360e", "#966e1e"
    alto_, pie_, hoja_ = ("#ffffff", 0.80), ("#50390f", 0.12), ("#4a360e", 0.040)
    hondo_ = ("#fffefa", 0.70)
    azogue_ = ("#ffffff", "#c3c9d0", "#747c86")
    apagada_ = "#c9bda3"
    perla_ = ("#ffffff", "#fffdf8", "#e9dfc9", "#b9a885")
    grano_, humo_, luces, lumbre = 1.3, 1.5, 1.35, (0.10, 0.035)
    titulo_, lumbre_titulo = ("#fbf7ee", "#f5efe3"), (0.26, 0.02)
    sombra_, fuerza, color_sombra = "#503c14", 0.55, (80, 60, 20)
    opaco, opaco_barra, opaco_dock, opaco_widget = 0.94, 0.72, 0.80, 0.80

    terminal_ = dict(fondo="#1a1712", texto="#efe7d6", margen=14, opacidad=0.97, cursor_color="#d9b46a",
                     colores=["#2f2a21", "#f47362", "#8fc79a", "#d9b46a", "#8db7e8", "#d3a6cf", "#8fcfc9", "#d8d0bf", "#8d8574", "#ff9a8a", "#b3e0bb", "#f0dca6", "#b5d2f5", "#e6c6e3", "#b7e6e0", "#fff8e6"])
    c = dict(ventana="#f8f4ea", ventana2="#eee7d8", vista="#fdfaf4", vista2="#f6f0e4", cabeza="#f3ecde", cabeza2="#fbf8f1", boton="#efe7d7", boton2="#e6dcc7", texto="#19150f", texto2="#5a5040", titulo="#19150f",
             sobre_boton="#19150f", seleccion="#c39a45", seleccion2="#e0cfa6", sobre_seleccion="#19150f", globo="#fffdf8", globo2="#f5eedf", sobre_globo="#19150f",
             foco="#8e6a1e", roce="#b08a3c", activo="#5f430a", enlace="#2f5d93", visitado="#6d4c92", mal="#a3291d", ojo="#8a5a0c", bien="#2e6a3a")
    neutro = ("#fffdf8", "#e9dfca")
    filo, borde, marca = "#ffffff", "#a89c84", "#8e6a1e"
    velo, raya, luz, hondo = ("#4a360e", .06), ("#966e1e", .26), 0.5, .08
    sombra_menu = ((3.4, .34, 2), (1.2, .22, 0))
    sombra_tarjeta = ((14, .30, 10), (4, .18, 3))
    sombra_dock = ((11, .30, 7), (3, .20, 2))
    codigo_ = dict(palabra="#7a5810", funcion="#2f5d93", tipo="#23696a", cadena="#2e6a3a", numero="#96480c", raro="#87417f")

    def cae_ventana(self, activa):
        return [(18, .38, 15), (5, .20, 4), (1.2, .22, 1)] if activa else [(13, .24, 10), (4, .14, 3), (1.2, .16, 1)]


__all__ = ["METAL", "MercuryClaro"]
