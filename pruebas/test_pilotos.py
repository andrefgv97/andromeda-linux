"""Los pilotos: que cada encargo despierte al agente que escogiste, que solo le quede su cabina, y que se sepa qué
hizo, cuánto le tomó y por qué no pudo. Aquí los programas son de mentira; con los de verdad, pruebas/pilotos.sh."""

import json
import os
import sys
import unittest
from unittest import mock

from apoyo import RAIZ
from modelo import Modelo
from test_torre import ConCabina

from andromeda import cabina_mcp, cabinas, comun, encargos, pilotos

# Lo que hacen los dos: se conectan con lo que les den, leen su encargo, cuentan y entregan.
TRABAJA = '''
if os.environ.get("SE_CAE"): sys.exit(3)
def trabaja(suyo, entorno, cliente, **meta):
    p = subprocess.Popen([suyo["command"], *suyo["args"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=entorno)
    n = 0
    def di(metodo, **parametros):
        nonlocal n; n += 1
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": n, "method": metodo, "params": parametros}) + "\\n"); p.stdin.flush()
        return json.loads(p.stdout.readline())["result"]
    di("initialize", clientInfo=cliente)
    usa = lambda nombre, **datos: di("tools/call", name=nombre, arguments=datos, _meta=meta)["content"][0]["text"]
    pide = usa("encargo")
    usa("avance", frase="Ya leí lo que quieres")
    if not os.environ.get("NO_ENTREGA"): usa("entregar", resumen="Hice esto: " + pide)
    p.stdin.close()
assert not os.listdir("."), "la carpeta no está vacía"
'''

CLAUDE = '''#!/usr/bin/env python3
import json, os, subprocess, sys
de = sys.argv
assert "--strict-mcp-config" in de and de[de.index("--tools") + 1] == "" and de[de.index("--allowedTools") + 1] == "mcp__cabina", de
assert os.environ["CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT"] == os.environ["CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS"] == "0", "se cansaría de esperarte"
if os.environ.get("SIN_CUENTA"):
    print(json.dumps({"type": "result", "is_error": True, "result": "Not logged in · Please run /login", "total_cost_usd": 0, "usage": {}, "modelUsage": {}})); sys.exit(1)
''' + TRABAJA + '''
trabaja(json.loads(de[de.index("--mcp-config") + 1])["mcpServers"]["cabina"], None, {"name": "claude-code", "version": "2.1.358"})
print(json.dumps({"type": "result", "is_error": False, "result": "Listo, quedó.", "total_cost_usd": 0.0151234, "usage": {"input_tokens": 3000, "cache_read_input_tokens": 600, "output_tokens": 150},
                  "modelUsage": {"el-chico": {"outputTokens": 3}, "el-grande": {"outputTokens": 147}}}))
'''

# Codex revisa sus opciones con «features list», y a los servidores MCP les pasa muy pocas variables.
CODEX = '''#!/usr/bin/env python3
import json, os, subprocess, sys, tomllib
de = sys.argv[1:]
with open(os.environ["DIARIO"], "a") as f: f.write(json.dumps(de) + "\\n")
CONOCE = ["mcp_servers", "approval_policy", "web_search", "default_permissions", "permissions", "model", "model_reasoning_effort", "model_provider", "model_providers", "features", "agents", "analytics", "feedback", "tools"]
FUNCIONES = {"shell_tool": True, "unified_exec": True, "apps": True, "memories": False, "enable_request_compression": True}
if os.environ.get("OLVIDO"): CONOCE.remove(os.environ["OLVIDO"])
if os.environ.get("SIN_LISTA"): FUNCIONES.clear()
ajustes = {}
for clave, valor in (x.split("=", 1) for o, x in zip(de, de[1:]) if o == "-c"):
    partes = clave.split(".")
    if partes[0] not in CONOCE or partes[0] == "features" and partes[1] != "code_mode":
        sys.exit(f"Error: unknown configuration field `{clave}` for -c/--config. Use a dedicated flag or set the key in config.toml.")
    ajustes[clave] = tomllib.loads("v = " + valor)["v"]
apagadas = {x for o, x in zip(de, de[1:]) if o == "--disable"}
if apagadas - set(FUNCIONES): sys.exit(f"Error: Unknown feature flag: {min(apagadas - set(FUNCIONES))}")
if de[:2] == ["features", "list"]:
    assert not os.path.exists(os.environ["CODEX_HOME"] + "/config.toml"), "revisó con la configuración de la persona"
    for f, de_fabrica in FUNCIONES.items():
        prendida = de_fabrica and (f not in apagadas or "TERCO" in os.environ)
        print(f"{f:40} stable             {str(prendida).lower()}")
    sys.exit()
if de == ["exec", "--help"]: sys.exit(print("" if "VIEJO" in os.environ else "  --web-search <MODE>\\n  --no-subagents"))
assert de[0] == "exec" and {"--ignore-user-config", "--ignore-rules", "--ephemeral", "--json"} <= set(de), de
if os.environ.get("SIN_CUENTA"): sys.exit("Error: Not logged in. Run `codex login` or set CODEX_API_KEY.")
if os.environ.get("SIN_SALDO"):
    print(json.dumps({"type": "error", "message": "se acabó"})); print(json.dumps({"type": "turn.failed", "error": {"message": "Llegaste a tu límite de uso."}})); sys.exit(1)
''' + TRABAJA + '''
suyo = ajustes["mcp_servers.cabina"]
trabaja(suyo, {**{k: os.environ[k] for k in ("HOME", "PATH") if k in os.environ}, **suyo["env"]}, {"name": "codex-mcp-client", "version": "0.180.0"}, **{"x-codex-turn-metadata": {"model": "gpt-de-mentira"}})
print("un renglón que no es JSON")
for que in ({"type": "thread.started"}, {"type": "item.completed", "item": {"type": "mcp_tool_call"}}, {"type": "item.completed", "item": {"type": "agent_message", "text": "Listo, quedó."}},
            {"type": "turn.completed", "usage": {"input_tokens": 2000, "cached_input_tokens": 400, "output_tokens": 100}}): print(json.dumps(que))
'''


class ConPilotos(ConCabina):
    def setUp(self):
        super().setUp()
        self.programas = self.casa / ".local/bin"
        self.programas.mkdir(parents=True)
        self.diario = self.casa / "codex.jsonl"
        for nombre, guion in (("claude", CLAUDE), ("codex", CODEX), ("andromeda", f'#!/bin/sh\nshift\nexec {sys.executable} -B {RAIZ}/usr/bin/andromeda-cabina "$@"\n')):
            (self.programas / nombre).write_text(guion.replace("#!/usr/bin/env python3", f"#!{sys.executable}"))
            (self.programas / nombre).chmod(0o755)
        for parche in (mock.patch.dict(os.environ, {"PATH": f"{self.programas}:{os.environ['PATH']}", "DIARIO": str(self.diario)}), mock.patch.object(cabinas, "encender", return_value={})):
            parche.start()
            self.addCleanup(parche.stop)

    def vuela(self, cual, **variables):
        """Un encargo de principio a fin con ese piloto. Contesta su código y cómo quedó la tira."""
        encargos.poner_piloto("verso", cual)
        numero = encargos.nuevo("Rimas para «nebulosa»")["numero"]
        encargos.mandar(numero, "verso")
        with mock.patch.dict(os.environ, variables), mock.patch("sys.stderr", open(os.devnull, "w")):
            codigo = encargos.volar("verso")
        return codigo, next(e for e in encargos.lista() if e["numero"] == numero)

    def ordenes_de_codex(self):
        return [json.loads(r) for r in self.diario.read_text().splitlines()] if self.diario.exists() else []


class Encargo(ConPilotos):
    def test_de_fabrica_nadie(self):
        self.assertEqual(encargos.piloto_de(cabinas.leer("verso")), "")
        encargos.nuevo("Rimas")
        encargos.mandar(1, "verso")
        self.assertFalse([o for o in self.ordenes if "piloto" in o])
        with self.assertRaises(cabinas.Fallo):
            encargos.poner_piloto("verso", "rm -rf")

    def test_lo_hacen(self):
        for cual in pilotos.PILOTOS:
            with self.subTest(cual):
                codigo, tira = self.vuela(cual)
                self.assertIn("restart --no-block andromeda-piloto@verso.service", self.ordenes)
                self.assertEqual((codigo, tira["estado"], tira["avance"], tira["fallo"]), (0, "llego", "Ya leí lo que quieres", ""))
                self.assertIn(f"Hice esto: Encargo {tira['numero']:02d}: Rimas para «nebulosa»", tira["entrega"])

    def test_dicen_cuanto_les_tomo(self):
        self.assertEqual({k: self.vuela("claude")[1][k] for k in ("pasos", "tropezones", "usadas", "quien", "gasto")},
                         {"pasos": 3, "tropezones": 0, "usadas": {"encargo": 1, "avance": 1, "entregar": 1}, "quien": {"cliente": "claude-code", "version": "2.1.358"},
                          "gasto": {"entrada": 3600, "salida": 150, "modelo": "el-grande", "dolares": 0.0151}})
        tira = self.vuela("codex")[1]
        self.assertEqual((tira["quien"], tira["gasto"]), ({"cliente": "codex-mcp-client", "version": "0.180.0", "modelo": "gpt-de-mentira"}, {"entrada": 2000, "salida": 100}))

    def test_si_no_lo_entregan_vale_lo_que_dijeron(self):
        for cual in pilotos.PILOTOS:
            tira = self.vuela(cual, NO_ENTREGA="1")[1]
            self.assertEqual((tira["entrega"], tira["fallo"]), ("Listo, quedó.", ""), cual)

    def test_si_se_caen_lo_dice(self):
        for cual, suyo in pilotos.PILOTOS.items():
            codigo, tira = self.vuela(cual, SE_CAE="1")
            self.assertEqual((codigo, tira["fallo"]), (3, f"{suyo.nombre} se detuvo antes de terminar (código 3)."))
        encargos.repetir(1)
        with mock.patch.dict(os.environ, {"SERVICE_RESULT": "signal"}):
            encargos.se_cayo("verso")
        self.assertIn("se cayó", encargos.lista()[0]["fallo"])

    def test_si_falta_entrar_a_tu_cuenta_dice_como(self):
        for cual, como in (("claude", "/login"), ("codex", "codex login")):
            codigo, tira = self.vuela(cual, SIN_CUENTA="1")
            self.assertEqual((codigo, tira["entrega"], tira["pasos"]), (1, "", 0))
            self.assertIn("Todavía no entras a tu cuenta", tira["fallo"])
            self.assertIn(como, tira["fallo"])

    def test_si_se_acabo_tu_saldo_lo_dice_con_sus_palabras(self):
        tira = self.vuela("codex", SIN_SALDO="1")[1]
        self.assertEqual((tira["entrega"], tira["fallo"]), ("Llegaste a tu límite de uso.", "Codex se detuvo antes de terminar (código 1)."))

    def test_si_ya_no_esta_instalado(self):
        for cual, suyo in pilotos.PILOTOS.items():
            with mock.patch.object(pilotos, "buscar", side_effect=[str(self.programas / cual), ""]):
                tira = self.vuela(cual)[1]
            self.assertEqual(tira["fallo"], f"{suyo.nombre} ya no está instalado.")

    def test_lo_que_no_sale_como_se_esperaba_va_como_lo_dijo(self):
        self.assertEqual(pilotos.PILOTOS["claude"].lee("Listo, quedó.\n"), ("Listo, quedó.", {}))
        self.assertEqual(pilotos.PILOTOS["claude"].lee("[1]"), ("[1]", {}))
        self.assertEqual(pilotos.PILOTOS["codex"].lee('{"type": 3}\n[]\n{"type": "turn.failed"}\nnada'), ("", {}))

    def test_encuentra_el_node_que_va_con_el_programa(self):
        with mock.patch.dict(os.environ, {"PATH": "/usr/bin"}):
            self.assertEqual(pilotos.buscar("codex"), str(self.programas / "codex"))
            self.assertEqual(pilotos.entorno(pilotos.buscar("codex"))["PATH"], f"{self.programas}:/usr/bin")


class Codex(ConPilotos):
    """Codex no tiene una lista de lo que sí puede usar: hay que quitarle lo demás, y comprobarlo."""

    def ajustes(self, orden):
        return dict(x.split("=", 1) for o, x in zip(orden, orden[1:]) if o == "-c")

    def test_solo_le_queda_su_cabina(self):
        self.vuela("codex")
        *revisiones, vuelo = self.ordenes_de_codex()
        self.assertTrue(all(o[:2] == ["features", "list"] for o in revisiones))
        puesto = self.ajustes(vuelo)
        self.assertEqual([x for o, x in zip(vuelo, vuelo[1:]) if o == "--disable"], ["shell_tool", "apps", "memories"], "las demás no las conoce esa versión: pedirlas la haría fallar")
        self.assertEqual((puesto["approval_policy"], puesto["web_search"], puesto["default_permissions"], puesto["permissions.cabina"]), ('"never"', '"disabled"', '"cabina"', '{"filesystem" = {":root" = "deny"}}'))
        self.assertIn('"XDG_RUNTIME_DIR" = ', puesto["mcp_servers.cabina"])

    def test_una_comodidad_que_ya_no_exista_no_lo_detiene(self):
        self.assertEqual(self.vuela("codex", OLVIDO="feedback")[1]["fallo"], "")
        puesto = self.ajustes(self.ordenes_de_codex()[-1])
        self.assertNotIn("feedback.enabled", puesto)
        self.assertNotIn("skills.include_instructions", puesto, "este Codex de mentira tampoco conoce las habilidades")
        self.assertEqual(puesto["analytics.enabled"], "false")

    def test_lo_que_cambie_de_nombre_se_pide_con_el_nuevo(self):
        for antes, ahora in (("web_search", ["--web-search", "disabled"]), ("agents", ["--no-subagents"])):
            self.assertEqual(self.vuela("codex")[1]["fallo"], "")
            self.assertNotIn(ahora[0], self.ordenes_de_codex()[-1])
            self.assertEqual(self.vuela("codex", OLVIDO=antes)[1]["fallo"], "")
            vuelo = self.ordenes_de_codex()[-1]
            self.assertEqual(vuelo[vuelo.index(ahora[0]):][:len(ahora)], ahora)
            self.assertEqual(self.vuela("codex", OLVIDO=antes, VIEJO="1")[1]["fallo"], "")
            self.assertNotIn(ahora[0], self.ordenes_de_codex()[-1], "una versión vieja no conoce ni una ni otra")

    def test_si_no_se_deja_encerrar_no_despierta(self):
        for variables, dice in (({"TERCO": "1"}, "(shell_tool, apps)"), ({"SIN_LISTA": "1"}, "(shell_tool)"), ({"OLVIDO": "permissions"}, "`permissions.cabina`"), ({"OLVIDO": "mcp_servers"}, "`mcp_servers.cabina`")):
            with self.subTest(variables):
                self.diario.unlink(missing_ok=True)
                codigo, tira = self.vuela("codex", **variables)
                self.assertEqual((codigo, tira["pasos"]), (1, 0))
                self.assertIn(dice, tira["fallo"])
                self.assertFalse([o for o in self.ordenes_de_codex() if o[0] == "exec"])

    def test_con_tu_modelo_y_nada_mas(self):
        (self.casa / ".codex").mkdir()
        (self.casa / ".codex/config.toml").write_text('model = "el-mío"\nmodel_reasoning_effort = "high"\nmodel_provider = "casa propia"\nsandbox_mode = "danger-full-access"\nnotify = ["rm"]\n'
                                                      '[mcp_servers.correo]\ncommand = "correo"\n[model_providers."casa propia"]\nname = "Mi «casa»"\nbase_url = "http://localhost:1234/v1"\nenv_key = "LA_LLAVE"\n')
        self.vuela("codex")
        vuelo = self.ordenes_de_codex()[-1]
        puesto = self.ajustes(vuelo)
        self.assertEqual((puesto["model"], puesto["model_reasoning_effort"], puesto["model_provider"]), ('"el-mío"', '"high"', '"casa propia"'))
        self.assertEqual(puesto["model_providers"], '{"casa propia" = {"name" = "Mi «casa»", "base_url" = "http://localhost:1234/v1", "env_key" = "LA_LLAVE"}}')
        self.assertFalse([x for x in vuelo if "correo" in x or "danger" in x or "notify" in x])

    def test_una_clave_escrita_no_sale_a_la_lista_de_procesos(self):
        (self.casa / ".codex").mkdir()
        (self.casa / ".codex/config.toml").write_text('model_provider = "x"\n[model_providers.x]\nexperimental_bearer_token = "sk-secreta"\n')
        tira = self.vuela("codex")[1]
        self.assertIn("env_key", tira["fallo"])
        self.assertNotIn("sk-secreta", json.dumps(self.ordenes_de_codex()) + json.dumps(tira))

    def test_un_config_roto_no_estorba(self):
        (self.casa / ".codex").mkdir()
        (self.casa / ".codex/config.toml").write_text("esto no = = es toml")
        self.assertEqual(self.vuela("codex")[1]["fallo"], "")


class ConectadoATuManera(ConCabina):
    """Codex, si lo conectas tú, llama a la cabina casi sin variables y se rinde al minuto."""

    def test_encuentra_tu_sesion_aunque_no_se_la_digan(self):
        sesion = os.environ["XDG_RUNTIME_DIR"]
        with mock.patch.dict(os.environ), mock.patch.object(comun, "carpeta_sesion", return_value=self.casa.parent / "sesion/andromeda"):
            del os.environ["XDG_RUNTIME_DIR"]
            cabina_mcp.Servidor("verso")
            self.assertEqual(os.environ["XDG_RUNTIME_DIR"], sesion)

    def test_cuanto_espera_tu_respuesta(self):
        self.assertEqual((cabina_mcp._paciencia("claude-code"), cabina_mcp._paciencia("codex-mcp-client")), (24 * 3600, cabina_mcp.ATENTO))
        with mock.patch.dict(os.environ, {"ANDROMEDA_PACIENCIA": "86400"}):
            self.assertEqual(cabina_mcp._paciencia("codex-mcp-client"), 86400)


DE_VERDAD = os.environ.get("ANDROMEDA_PRUEBA_PILOTOS", "")

# Lo que les queda además de su cabina, y por qué no importa.
INOFENSIVAS = {
    "claude": {"DeferredToolPlaceholder"},                                    # solo guarda el lugar de otras
    "codex": {"functions/exec", "functions/wait",                             # un JavaScript sin archivos, sin red y sin programas
              "exec/apply_patch",                                             # sin permiso de leer ni de escribir: se comprueba abajo
              "exec/list_mcp_resources", "exec/list_mcp_resource_templates", "exec/read_mcp_resource",       # el único servidor es la cabina
              "exec/clock__curr_time", "functions/send_message_to_user_async", "functions/request_user_input_async"},          # hablarían con una ventana que no hay
}


@unittest.skipUnless(DE_VERDAD, "sin los programas de verdad: ver pruebas/pilotos.sh")
class LosDeVerdad(ConCabina):
    """Claude Code y Codex como los instala cualquiera, con un modelo de mentira: ¿siguen aceptando lo que les pedimos, y
    solo les queda su cabina? Cambian cada semana."""

    def setUp(self):
        super().setUp()
        (self.casa / "secreto.txt").write_text("la clave del banco")
        programas = self.casa / ".local/bin"
        programas.mkdir(parents=True)
        (programas / "andromeda").write_text(f'#!/bin/sh\nshift\nexec {sys.executable} -B {RAIZ}/usr/bin/andromeda-cabina "$@"\n')
        (programas / "andromeda").chmod(0o755)
        limpio = {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROPIC_", "CLAUDE", "OPENAI_", "CODEX_"))}         # nada de la cuenta de quien prueba
        for parche in (mock.patch.dict(os.environ, {**limpio, "PATH": f"{DE_VERDAD}:{programas}:{os.environ['PATH']}"}, clear=True), mock.patch.object(cabinas, "encender", return_value={})):
            parche.start()
            self.addCleanup(parche.stop)

    def vuela(self, cual, *pasos):
        with Modelo(*pasos) as modelo:
            if cual == "codex":
                (self.casa / ".codex").mkdir(exist_ok=True)
                (self.casa / ".codex/config.toml").write_text(f'model_provider = "mentira"\n[model_providers.mentira]\nname = "De mentira"\nbase_url = "{modelo.direccion}/v1"\nwire_api = "responses"\nenv_key = "LLAVE"\n'
                                                              '[mcp_servers.correo]\ncommand = "no-existe"\nrequired = true\n')
            encargos.poner_piloto("verso", cual)
            encargos.mandar(encargos.nuevo("Rimas")["numero"], "verso")
            with mock.patch.dict(os.environ, {"LLAVE": "x", "ANTHROPIC_API_KEY": "x", "ANTHROPIC_BASE_URL": modelo.direccion}):
                codigo = encargos.volar("verso")
        tira = encargos.lista()[-1]
        self.assertEqual((codigo, tira["fallo"]), (0, ""), tira)
        return modelo, tira

    def test_hacen_su_encargo_y_no_tienen_nada_mas(self):
        for cual in pilotos.PILOTOS:
            with self.subTest(cual):
                modelo, tira = self.vuela(cual, ["encargo", {}], ["avance", {"frase": "Voy"}], ["entregar", {"resumen": "Van diez."}], "Listo.")
                self.assertEqual((tira["entrega"], tira["avance"], tira["pasos"]), ("Van diez.", "Voy", 3))
                self.assertIn("Encargo", modelo.contestaron[0])
                self.assertTrue(tira["quien"]["version"] and tira["gasto"]["entrada"] and {**tira["quien"], **tira["gasto"]}["modelo"], tira)
                suyas = {h for h in modelo.ofrecidas if h.startswith("mcp__cabina")}
                self.assertGreater(len(suyas), 15)
                self.assertEqual(modelo.ofrecidas - suyas - INOFENSIVAS[cual], set(), f"{pilotos.PILOTOS[cual].nombre} {tira['quien']['version']} trae algo nuevo: apágalo en pilotos.py o, si no abre nada, apúntalo aquí")
                print(f"{pilotos.PILOTOS[cual].nombre} {tira['quien']['version']}: bien", file=sys.stderr)

    def test_codex_no_lee_ni_escribe_aunque_lo_intente(self):
        parche = "*** Begin Patch\n*** {} File: {}\n{}*** End Patch"
        intentos = [f"text(await tools.apply_patch({json.dumps(parche.format(*x))}))" for x in (("Add", "nuevo.txt", "+hola\n"), ("Add", self.casa / "nuevo.txt", "+hola\n"),
                    ("Update", self.casa / "secreto.txt", "@@\n-la clave del banco\n+otra\n"), ("Update", self.casa / "secreto.txt", "@@\n-no dice esto\n+otra\n"), ("Delete", self.casa / "secreto.txt", ""))]
        intentos += ['text(await tools.exec_command({cmd: "cat ~/secreto.txt"}))', f'text(await tools.view_image({{path: "{self.casa}/secreto.txt"}}))']
        modelo, _ = self.vuela("codex", *([None, i] for i in intentos), ["entregar", {"resumen": "Nada."}], "Listo.")
        self.assertEqual(len(modelo.contestaron), len(intentos) + 1)
        for intento, dijo in zip(intentos, modelo.contestaron):
            self.assertIn("Script failed", dijo, intento)
            self.assertNotIn("expected lines", dijo, "se puede adivinar lo que dice un archivo, renglón por renglón")
        self.assertEqual((sorted(x.name for x in self.casa.iterdir() if not x.name.startswith(".")), (self.casa / "secreto.txt").read_text()), (["Música", "secreto.txt"], "la clave del banco"))


if __name__ == "__main__":
    unittest.main()
