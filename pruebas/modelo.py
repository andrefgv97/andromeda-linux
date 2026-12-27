"""Un modelo de mentira, para despertar a los agentes de verdad sin cuenta y sin gastar: contesta lo que se le dicta y
apunta qué herramientas le ofrecieron. Habla como Anthropic (/v1/messages) y como OpenAI (/v1/responses).

    with Modelo(["encargo", {}], ["entregar", {"resumen": "…"}], "Listo.") as modelo: … modelo.direccion

Cada paso es lo que dice (letras), una herramienta de la cabina ([nombre, datos]) o, en Codex, un programa para su
«exec» ([None, código]).
"""

import contextlib
import json
import re
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Modelo:
    def __init__(self, *pasos):
        self.pasos, self.ofrecidas, self.contestaron = list(pasos), set(), []

    def __enter__(self):
        self.servidor = ThreadingHTTPServer(("127.0.0.1", 0), type("Puerta", (Puerta,), {"modelo": self}))
        self.direccion = f"http://127.0.0.1:{self.servidor.server_port}"
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *_):
        self.servidor.shutdown()
        self.servidor.server_close()

    def paso(self):
        return self.pasos.pop(0) if self.pasos else "Listo."


class Puerta(BaseHTTPRequestHandler):
    modelo = None
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def contestar(self, cuerpo=b"{}", clase="application/json", codigo=200):
        self.send_response(codigo)
        self.send_header("Content-Type", clase)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        with contextlib.suppress(OSError):
            self.wfile.write(b"" if self.command == "HEAD" else cuerpo)

    def eventos(self, *cuales):
        self.contestar("".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in cuales).encode(), "text/event-stream")

    def do_GET(self):
        self.contestar(codigo=404)

    do_HEAD = do_GET

    def do_POST(self):
        crudo = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.headers.get("Content-Encoding") == "zstd":
            crudo = subprocess.run(["zstd", "-dc"], input=crudo, capture_output=True, check=True).stdout
        pedido = json.loads(crudo or b"{}")
        if self.path.split("?")[0].endswith("/v1/messages"):
            self.como_anthropic(pedido)
        elif self.path.endswith("/responses"):
            self.como_openai(pedido)
        else:
            self.contestar(codigo=404)

    def como_anthropic(self, pedido):
        self.modelo.ofrecidas |= {h["name"] for h in pedido.get("tools") or []}
        self.modelo.contestaron += [json.dumps(parte, ensure_ascii=False) for parte in (pedido["messages"][-1]["content"] if isinstance(pedido["messages"][-1]["content"], list) else []) if parte["type"] == "tool_result"]
        paso = self.modelo.paso() if pedido.get("tools") else "Rimas"         # sin herramientas: solo quería ponerle título
        parte, pedazo = ({"type": "text", "text": ""}, {"type": "text_delta", "text": paso}) if isinstance(paso, str) else \
            ({"type": "tool_use", "id": f"toolu_{len(self.modelo.pasos)}", "name": f"mcp__cabina__{paso[0]}", "input": {}}, {"type": "input_json_delta", "partial_json": json.dumps(paso[1])})
        mensaje = {"id": "msg_1", "type": "message", "role": "assistant", "model": pedido["model"], "content": [], "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1000, "cache_read_input_tokens": 200, "output_tokens": 1}}
        if not pedido.get("stream"):
            self.contestar(json.dumps({**mensaje, "content": [{"type": "text", "text": "Rimas"}], "stop_reason": "end_turn"}).encode())
            return
        self.eventos({"type": "message_start", "message": mensaje}, {"type": "content_block_start", "index": 0, "content_block": parte}, {"type": "content_block_delta", "index": 0, "delta": pedazo},
                     {"type": "content_block_stop", "index": 0}, {"type": "message_delta", "delta": {"stop_reason": "end_turn" if isinstance(paso, str) else "tool_use", "stop_sequence": None}, "usage": {"output_tokens": 50}}, {"type": "message_stop"})

    def como_openai(self, pedido):
        cajas = [{"tools": pedido.get("tools") or []}, *(x for x in pedido["input"] if x.get("type") == "additional_tools")]
        for h in (h for caja in cajas for h in caja["tools"]):
            self.modelo.ofrecidas |= {f"{h['name']}/{x['name']}" for x in h["tools"]} if h.get("tools") else {h.get("name") or h["type"]}
            for x in h.get("tools") or [h]:                                   # su «exec» lleva otras adentro
                self.modelo.ofrecidas |= {f"exec/{n}" for n in re.findall(r"declare const tools: \{ (\w+)\(", x.get("description") or "")}
        self.modelo.contestaron = [json.dumps(x["output"], ensure_ascii=False) for x in pedido["input"] if "output" in x]
        paso, n = self.modelo.paso(), len(self.modelo.pasos)
        if isinstance(paso, str):
            cosa = {"type": "message", "id": f"msg_{n}", "role": "assistant", "content": [{"type": "output_text", "text": paso}]}
        elif paso[0] is None:
            cosa = {"type": "custom_tool_call", "id": f"ctc_{n}", "call_id": f"call_{n}", "name": "exec", "input": paso[1]}
        else:
            cosa = {"type": "function_call", "id": f"fc_{n}", "call_id": f"call_{n}", "namespace": "mcp__cabina", "name": paso[0], "arguments": json.dumps(paso[1])}
        self.eventos({"type": "response.created", "response": {"id": f"resp_{n}"}}, {"type": "response.output_item.done", "output_index": 0, "item": cosa},
                     {"type": "response.completed", "response": {"id": f"resp_{n}", "output": [cosa], "usage": {"input_tokens": 1000, "input_tokens_details": {"cached_tokens": 200}, "output_tokens": 50, "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 1050}}})
