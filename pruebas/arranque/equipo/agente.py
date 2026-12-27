#!/usr/bin/python3
"""Un agente de mentira, para la prueba de arranque: habla MCP con su cabina igual que uno de verdad.

    agente.py CABINA PASO…      lee, avance=FRASE, entrega=TEXTO, corre=ORDEN, duerme=SEGUNDOS, mira,
                                pregunta=TEXTO|OPCIÓN|…, pantalla=TEXTO, tropiezo=QUÉ|LO QUE AYUDARÍA
    claude … --mcp-config JSON  instalado con ese nombre, hace de piloto: lee su encargo, avisa y entrega. Si es uno
                                del examen, lo resuelve (alumno.py, a su lado)
"""
import json
import subprocess
import sys
import time

de_piloto = "--mcp-config" in sys.argv
if de_piloto:
    suyo = json.loads(sys.argv[sys.argv.index("--mcp-config") + 1])["mcpServers"]["cabina"]
    orden, pasos = [suyo["command"], *suyo["args"]], []
else:
    orden, pasos = ["andromeda-cabina", "mcp", sys.argv[1]], sys.argv[2:]
cabina = subprocess.Popen(orden, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
turno = 0


def pide(metodo, **datos):
    global turno
    turno += 1
    cabina.stdin.write(json.dumps({"jsonrpc": "2.0", "id": turno, "method": metodo, "params": datos}) + "\n")
    cabina.stdin.flush()
    return json.loads(cabina.stdout.readline())["result"]


def usa(herramienta, **datos):
    return "\n".join(c.get("text", c["type"]) for c in pide("tools/call", name=herramienta, arguments=datos)["content"])


pide("initialize", clientInfo={"name": "claude-code", "version": "0-de-mentira"})
if de_piloto:
    import alumno
    encargo = usa("encargo")
    if alumno.sabe(encargo):
        alumno.resolver(usa, encargo)
    else:
        usa("avance", frase="Ya leí lo que quieres")
        usa("entregar", resumen="Listo, con mi piloto")
    print(json.dumps({"type": "result", "result": "Listo.", "usage": {"input_tokens": 900, "output_tokens": 100}, "modelUsage": {"un guion": {"outputTokens": 100}}, "total_cost_usd": 0}))
for paso in pasos:
    que, _, con = paso.partition("=")
    if que == "duerme":
        time.sleep(float(con))
    else:
        uno, *otros = con.split("|")
        dice = {"lee": lambda: usa("encargo"), "avance": lambda: usa("avance", frase=con), "entrega": lambda: usa("entregar", resumen=con),
                "corre": lambda: usa("terminal", orden=con, segundos=45), "mira": lambda: usa("ver"), "tropiezo": lambda: usa("tropiezo", que=uno, ayudaria="".join(otros)),
                "pregunta": lambda: usa("levantar_mano", pregunta=uno, opciones=otros), "pantalla": lambda: usa("levantar_mano", pregunta=con, en_pantalla=True)}[que]()
        print(que, dice.replace("\n", " ")[-400:], flush=True)
cabina.stdin.close()
cabina.wait(10)
