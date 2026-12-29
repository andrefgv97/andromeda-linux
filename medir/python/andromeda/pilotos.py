"""Los pilotos: los agentes que una cabina sabe despertar sola, y cómo se les quita todo lo que no es su cabina.

Andromeda no trae ninguno. Si tienes uno instalado y lo escoges, cada encargo lo llama sin ventana, con tu cuenta y nada
más con las herramientas de su cabina (cabina_mcp.py). Cada uno se cierra a su manera:

    claude   Claude Code acepta una lista de lo que sí puede usar: va vacía, más la cabina.
             https://code.claude.com/docs/en/cli-reference
    codex    Codex no tiene esa lista. Se le apaga, una por una, cada cosa que trae; y por si una versión nueva trae
             otra, además se le niega leer y escribir en el equipo. Antes de despertarlo se comprueba que quedó así.
             https://learn.chatgpt.com/docs/non-interactive-mode   https://learn.chatgpt.com/docs/permissions

Los dos cuentan en JSON qué dijeron y cuánto gastaron. «pruebas/pilotos.sh» llama a los programas de verdad, con un
modelo de mentira, y revisa qué les queda a la mano.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path
from typing import Callable, NamedTuple

from . import comun
from .cabinas import Fallo
from .comun import t

DIA = 24 * 3600                           # lo que espera tu respuesta cuando levanta la mano, sin gastar nada mientras


class Piloto(NamedTuple):
    nombre: str
    arma: Callable                        # (programa, cabina) → la orden completa
    lee: Callable                         # (lo que salió por su salida) → (lo que dijo, lo que gastó)
    entrar: str                           # cómo entras a tu cuenta, si todavía no
    entorno: dict = {}


def buscar(programa):
    """También donde lo ponen los instaladores para una sola cuenta, que una sesión gráfica no siempre mira."""
    otras = [comun.casa() / ".local/bin", comun.casa() / ".npm-global/bin", Path("/home/linuxbrew/.linuxbrew/bin")]
    return shutil.which(programa) or shutil.which(programa, path=os.pathsep.join(map(str, otras))) or ""


def entorno(programa, **mas):
    """Con su carpeta a la mano: los que se instalan con npm o Homebrew tienen ahí mismo el Node que necesitan."""
    return {**os.environ, "PATH": os.pathsep.join(filter(None, [os.path.dirname(programa), os.environ.get("PATH", "/usr/bin")])), **mas}


def _pide():
    return t("Atiendes una cabina de la torre de control de Andromeda Linux. Lee tu encargo con la herramienta «encargo», hazlo dentro de la cabina, cuenta en qué vas con «avance» y, al terminar, usa «entregar». Si no puedes seguir sin la persona, llámala con «levantar_mano».",
             "You are in charge of a booth in the Andromeda Linux control tower. Read your request with the “encargo” tool, do it inside the booth, say how it is going with “avance” and, when you finish, use “entregar”. If you cannot go on without the person, call them with “levantar_mano”.")


def _entero(valor):
    return valor if isinstance(valor, int) and not isinstance(valor, bool) and valor > 0 else 0


# ── Claude Code ──────────────────────────────────────────────────────────────
# Cuando levanta la mano se queda esperándote en esa misma llamada: que no la dé por perdida a la media hora ni la mande
# al fondo a los dos minutos. https://code.claude.com/docs/en/env-vars
SIN_PRISA = {"CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT": "0", "CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS": "0"}


def _claude(programa, cabina):
    """Sin sus herramientas de archivos ni de terminal, y sin poder pedir otras."""
    servidores = {"mcpServers": {"cabina": {"command": "andromeda", "args": ["cabina", "mcp", cabina]}}}
    return [programa, "--print", "--output-format", "json", "--no-session-persistence", "--permission-mode", "dontAsk", "--tools", "",
            "--allowedTools", "mcp__cabina", "--strict-mcp-config", "--mcp-config", json.dumps(servidores), "--", _pide()]


def _lee_claude(salida):
    try:
        r = json.loads(salida)
        usado, modelos = r.get("usage") or {}, r.get("modelUsage") or {}
        gasto = {"entrada": sum(_entero(usado.get(k)) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")), "salida": _entero(usado.get("output_tokens"))}
        if modelos:                          # el que más escribió: los demás son mandados chicos
            gasto["modelo"] = max(modelos, key=lambda m: _entero((modelos[m] or {}).get("outputTokens")))
        if isinstance(r.get("total_cost_usd"), (int, float)):
            gasto["dolares"] = round(r["total_cost_usd"], 4)
        return str(r.get("result") or "\n".join(map(str, r.get("errors") or []))).strip(), gasto
    except (ValueError, AttributeError, TypeError):
        return salida.strip(), {}            # otra versión, otra forma de contarlo: va como lo dijo


# ── Codex ────────────────────────────────────────────────────────────────────
# Lo que trae de fábrica y en una cabina sobra: su terminal, sus archivos, el navegador, el ratón de tu escritorio, tus
# cuentas conectadas, tus extensiones, sus ayudantes. «codex features list» dice cuáles conoce cada versión.
APAGADO = ("shell_tool", "shell_snapshot", "view_image", "image_generation", "apps", "plugins", "remote_plugin", "hooks", "memories", "goals",
           "multi_agent", "multi_agent_v2", "browser_use", "browser_use_external", "in_app_browser", "computer_use", "sleep_tool", "tool_suggest", "model_catalog_lookup",
           "send_message_to_user_async", "skill_mcp_dependency_install", "daemon_auto_start")

# A los servidores MCP les pasa muy pocas variables, y el de la cabina necesita estas para hablar con tu sesión.
DE_LA_SESION = ("XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME", "LANG", "LC_ALL", "LC_MESSAGES", "ANDROMEDA_PYTHON")

# De tu config.toml, nada más tu modelo y cómo llegas a él.
TUYO = ("model", "model_reasoning_effort", "model_provider", "openai_base_url", "chatgpt_base_url", "cli_auth_credentials_store", "forced_login_method")

# Si una versión deja de conocer alguna, se despierta sin ella: ninguna le abre nada…
COMODIDADES = {
    "features.code_mode.direct_only_tool_namespaces": ["mcp__cabina"],         # que use la cabina directo, sin escribir un programa para eso
    "skills.include_instructions": False, "skills.bundled.enabled": False, "tools.experimental_request_user_input.enabled": False,
    "analytics.enabled": False, "feedback.enabled": False, "check_for_update_on_startup": False,
}
# …salvo estas dos, que se están mudando a una opción propia: si ya no se aceptan aquí, se piden con ella.
MUDANZA = {"web_search": ("disabled", ["--web-search", "disabled"]), "agents.enabled": (False, ["--no-subagents"])}


def _toml(valor):
    """Un valor en un renglón, como lo quieren las opciones «-c»."""
    if isinstance(valor, dict):
        return "{" + ", ".join(f"{json.dumps(str(k), ensure_ascii=False)} = {_toml(v)}" for k, v in valor.items()) + "}"
    if isinstance(valor, (list, tuple)):
        return "[" + ", ".join(map(_toml, valor)) + "]"
    return json.dumps(valor, ensure_ascii=False)


def _opciones(ajustes, apagadas=()):
    return [*(x for clave, valor in ajustes.items() for x in ("-c", f"{clave}={_toml(valor)}")), *(x for f in apagadas for x in ("--disable", f))]


def _lo_tuyo():
    """Tu modelo, si escogiste uno. Tus otros servidores, permisos y avisos no entran a la cabina."""
    carpeta = os.environ.get("CODEX_HOME") or comun.casa() / ".codex"
    try:
        conf = tomllib.loads((Path(carpeta) / "config.toml").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    suyos = {k: conf[k] for k in TUYO if isinstance(conf.get(k), str)}
    proveedor = (conf.get("model_providers") or {}).get(suyos.get("model_provider"))
    if isinstance(proveedor, dict):
        if {"experimental_bearer_token", "http_headers"} & proveedor.keys():
            raise Fallo(f"Tu Codex tiene la clave de «{suyos['model_provider']}» escrita en config.toml, y de ahí no la puedo usar sin que se vea en la lista de procesos. Guárdala en una variable y ponla con «env_key».",
                        f"Your Codex has the key for “{suyos['model_provider']}” written in config.toml, and I cannot use it from there without showing it in the process list. Keep it in a variable and set it with “env_key”.", "piloto")
        suyos["model_providers"] = {suyos["model_provider"]: proveedor}
    return suyos


def _preguntarle(programa, *que):
    """Lo que contesta sin llamar a ningún modelo ni leer tu configuración: no gasta nada."""
    with tempfile.TemporaryDirectory(prefix="andromeda-codex-") as aparte:
        return subprocess.run([programa, *que], cwd=aparte, env=entorno(programa, CODEX_HOME=aparte), stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=60)


def _revisar(programa, ajustes, comodidades, apagadas=()):
    """Las comodidades que esta versión conoce y sus funciones, prendidas o no: «features list» revisa las opciones."""
    comodidades = dict(comodidades)
    while True:
        hecho = _preguntarle(programa, "features", "list", *_opciones({**ajustes, **comodidades}, apagadas))
        if hecho.returncode == 0:
            return comodidades, {m[1]: m[2] == "true" for m in re.finditer(r"^(\w+)\s.*\s(true|false)\s*$", hecho.stdout, re.MULTILINE)}
        nombradas = re.findall(r"`([\w.]+)`", hecho.stderr)          # «unknown configuration field `x.y`», «invalid type… in `x`»
        culpables = [c for c in comodidades if any(f"{c}.".startswith(f"{n}.") for n in nombradas)]
        if not culpables:
            dice = (hecho.stderr.strip().splitlines() or [""])[-1]
            raise Fallo(f"Codex no aceptó lo que lo encierra en su cabina, así que no lo desperté. Dijo: {dice}", f"Codex did not accept what keeps it inside its booth, so I did not wake it up. It said: {dice}", "piloto")
        for c in culpables:
            del comodidades[c]


def _codex(programa, cabina):
    servidor = {"command": "andromeda", "args": ["cabina", "mcp", cabina], "env": {**{k: os.environ[k] for k in DE_LA_SESION if os.environ.get(k)}, "ANDROMEDA_PACIENCIA": str(DIA)},
                "required": True, "default_tools_approval_mode": "approve", "startup_timeout_sec": 60, "tool_timeout_sec": DIA + 600}
    ajustes = {"mcp_servers.cabina": servidor, "approval_policy": "never", "default_permissions": "cabina", "permissions.cabina": {"filesystem": {":root": "deny"}}, **_lo_tuyo()}
    comodidades, funciones = _revisar(programa, ajustes, {**COMODIDADES, **{k: valor for k, (valor, _) in MUDANZA.items()}})
    apagadas = [f for f in APAGADO if f in funciones]
    comodidades, funciones = _revisar(programa, ajustes, comodidades, apagadas)
    if "shell_tool" not in funciones or any(funciones.get(f) for f in APAGADO):
        queda = ", ".join(f for f in APAGADO if funciones.get(f)) or "shell_tool"
        raise Fallo(f"Esta versión de Codex no me deja quitarle todo lo que no es su cabina ({queda}), así que no lo desperté.",
                    f"This version of Codex does not let me take away everything that is not its booth ({queda}), so I did not wake it up.", "piloto")
    mudadas = [opcion for k, (_, opcion) in MUDANZA.items() if k not in comodidades]
    sabe = _preguntarle(programa, "exec", "--help").stdout if mudadas else ""
    return [programa, "exec", "--json", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config", "--ignore-rules", *_opciones({**ajustes, **comodidades}, apagadas),
            *(x for opcion in mudadas if opcion[0] in sabe for x in opcion), "--", _pide()]


def _lee_codex(salida):
    dicho, queja, gasto = "", "", {}
    for renglon in salida.splitlines():
        try:
            que = json.loads(renglon)
            if que["type"] == "item.completed" and que["item"]["type"] == "agent_message":
                dicho = str(que["item"]["text"])
            elif que["type"] == "turn.completed":
                gasto = {"entrada": gasto.get("entrada", 0) + _entero(que["usage"].get("input_tokens")), "salida": gasto.get("salida", 0) + _entero(que["usage"].get("output_tokens"))}
            elif que["type"] == "turn.failed":
                queja = str(que["error"]["message"])
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return (queja or dicho).strip(), gasto


PILOTOS = {
    "claude": Piloto("Claude Code", _claude, _lee_claude, t("abre «claude» en una terminal y escribe /login", "open “claude” in a terminal and type /login"), SIN_PRISA),
    "codex": Piloto("Codex", _codex, _lee_codex, t("escribe «codex login» en una terminal", "type “codex login” in a terminal")),
}


def lista():
    """Los que sabemos llamar, y si están instalados."""
    return [{"id": cual, "nombre": p.nombre, "hay": bool(buscar(cual))} for cual, p in PILOTOS.items()]
