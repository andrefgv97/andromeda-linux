#!/usr/bin/python3
"""Un agente de mentira, para la prueba de arranque: habla MCP con su cabina igual que uno de verdad.

    agente.py CABINA PASO…      lee, avance=FRASE, entrega=TEXTO, corre=ORDEN, duerme=SEGUNDOS
    claude … --mcp-config JSON  instalado con ese nombre, hace de piloto: lee su encargo, avisa y entrega
"""
import json
import subprocess
import sys
import time

if "--mcp-config" in sys.argv:
    suyo = json.loads(sys.argv[sys.argv.index("--mcp-config") + 1])["mcpServers"]["cabina"]
    orden, pasos = [suyo["command"], *suyo["args"]], ["lee", "avance=Ya leí lo que quieres", "entrega=Listo, con mi piloto"]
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
    return pide("tools/call", name=herramienta, arguments=datos)["content"][0]["text"]


pide("initialize", clientInfo={"name": "claude-code"})
for paso in pasos:
    que, _, con = paso.partition("=")
    if que == "duerme":
        time.sleep(float(con))
    else:
        dice = {"lee": lambda: usa("encargo"), "avance": lambda: usa("avance", frase=con), "entrega": lambda: usa("entregar", resumen=con),
                "corre": lambda: usa("terminal", orden=con, segundos=45)}[que]()
        print(que, dice.replace("\n", " ")[-400:], flush=True)
cabina.stdin.close()
cabina.wait(10)
