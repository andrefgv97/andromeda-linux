"""Apoyo de las pruebas: encuentra los programas de Andromeda y los carga como módulos.

Las pruebas corren sobre los archivos de system_files/ o, dentro de la imagen, sobre los
ya instalados (ANDROMEDA_RAIZ=/).
"""

import importlib.util
import os
import sys
import tempfile
from importlib.machinery import SourceFileLoader
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RAIZ = Path(os.environ.get("ANDROMEDA_RAIZ") or REPO / "system_files")
PYTHON = RAIZ / "usr/share/andromeda/python"

os.environ["ANDROMEDA_PYTHON"] = str(PYTHON)
os.environ["ANDROMEDA_TEMAS"] = str(RAIZ / "usr/share/andromeda/temas")
os.environ["ANDROMEDA_FONDOS"] = str(RAIZ / "usr/share/plasma/wallpapers/org.andromeda.vivos/contents")
os.environ.setdefault("LANG", "es_MX.UTF-8")
sys.path.insert(0, str(PYTHON))
sys.dont_write_bytecode = True


def cargar(programa, nombre=None):
    """Un ejecutable sin extensión, como módulo: cargar("usr/bin/andromeda-semefue")."""
    ruta = RAIZ / programa
    nombre = nombre or ruta.name.replace("-", "_")
    cargador = SourceFileLoader(nombre, str(ruta))
    modulo = importlib.util.module_from_spec(importlib.util.spec_from_loader(nombre, cargador))
    sys.modules[nombre] = modulo
    cargador.exec_module(modulo)
    return modulo


class CasaDePrueba:
    """Una carpeta personal vacía, para no tocar la de verdad."""

    def __enter__(self):
        self._temporal = tempfile.TemporaryDirectory(prefix="andromeda-prueba-")
        self.ruta = Path(self._temporal.name) / "casa"
        self.ruta.mkdir()
        sesion = Path(self._temporal.name) / "sesion"
        sesion.mkdir(mode=0o700)
        self._antes = {}
        for clave, valor in {"HOME": self.ruta, "XDG_RUNTIME_DIR": sesion, "XDG_CONFIG_HOME": None,
                             "XDG_DATA_HOME": None, "XDG_STATE_HOME": None, "XDG_CACHE_HOME": None}.items():
            self._antes[clave] = os.environ.get(clave)
            if valor is None:
                os.environ.pop(clave, None)
            else:
                os.environ[clave] = str(valor)
        return self.ruta

    def __exit__(self, *_):
        for clave, valor in self._antes.items():
            if valor is None:
                os.environ.pop(clave, None)
            else:
                os.environ[clave] = valor
        self._temporal.cleanup()
