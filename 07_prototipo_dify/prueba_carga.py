"""
Prueba de carga de la v3 (producción): 1, 2, 4 y 8 preguntas A LA VEZ por la API de Dify, con las preguntas de
Natalia/Daniela (09_ui_propia/lib/preguntas.ts). Reusa 04_prueba_local_comision_verdad/prueba_concurrencia_dify.py.
Cada pregunta es una conversación nueva y Dify le pone título (como en la UI). Mientras corre vigila la GPU: cuánta
VRAM se usa y si Ollama dejó parte de un modelo en la CPU.

Uso (Nodo 10, venv activado, desde 07_prototipo_dify; nadie usando el chat):
  python prueba_carga.py --etiqueta paralelo1
Clave: DIFY_APP_KEY de 09_ui_propia/.env.v3.local (no se muestra).
Salida: datos/carga_<etiqueta>_<fecha>_detalle.csv, _resumen.csv y _pantalla.txt
"""
import argparse
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime

import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "04_prueba_local_comision_verdad"))
import prueba_concurrencia_dify as C  # noqa: E402

LIMITE_UI = 240  # la UI corta la espera a los 240 s (app/api/chat/route.ts)


def clave():
    for linea in open(os.path.join(RAIZ, "09_ui_propia", ".env.v3.local"), encoding="utf-8"):
        if linea.strip().startswith("DIFY_APP_KEY="):
            return linea.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("No encuentro DIFY_APP_KEY en .env.v3.local")


def preguntas():
    t = open(os.path.join(RAIZ, "09_ui_propia", "lib", "preguntas.ts"), encoding="utf-8").read()
    grupos = [re.findall(r"'([^'\n]{20,})'", g) for g in re.findall(r"preguntas: \[(.*?)\]", t, re.S)]
    assert [len(g) for g in grupos] == [3] * 6, grupos
    return [g[i] for i in range(3) for g in grupos]  # intercaladas: una de cada punto


class Vigia(threading.Thread):
    """Cada 2 s mira nvidia-smi y /api/ps de Ollama."""

    def __init__(self):
        super().__init__(daemon=True)
        self.vram, self.cpu, self.fin = 0, {}, False

    def run(self):
        while not self.fin:
            try:
                o = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                   capture_output=True, text=True, timeout=10).stdout
                self.vram = max(self.vram, int(o.split()[0]))
            except Exception:
                pass
            try:
                for m in requests.get("http://localhost:11434/api/ps", timeout=5).json().get("models", []):
                    if m.get("size"):
                        pct = round(100 * (1 - m.get("size_vram", 0) / m["size"]))
                        self.cpu[m["name"]] = max(self.cpu.get(m["name"], 0), pct)
            except Exception:
                pass
            time.sleep(2)

    def texto(self):
        mods = ", ".join(f"{k}: {v} % en CPU" for k, v in self.cpu.items())
        return f"VRAM máx. {self.vram} de 24576 MiB | {mods or 'sin datos de Ollama'}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--etiqueta", required=True, help="ej. paralelo1 o paralelo2")
    ap.add_argument("--niveles", type=int, nargs="+", default=[1, 2, 4, 8])
    ap.add_argument("--url", default="http://localhost/v1")
    ap.add_argument("--sin-titulo", action="store_true", help="que Dify no genere el título de la conversación")
    a = ap.parse_args()
    key, titulo = clave(), not a.sin_titulo
    C.PREGUNTAS = preguntas()
    base = os.path.join(AQUI, "datos", f"carga_{a.etiqueta}_{datetime.now():%Y%m%d_%H%M}")
    log = open(base + "_pantalla.txt", "w", encoding="utf-8")

    def di(x):
        print(x, flush=True)
        log.write(x + "\n")
        log.flush()

    di("Calentando (1 pregunta, no cuenta)...")
    f = C.pedir(a.url, key, "¿Qué es la Reforma Rural Integral?", 0, 0, None, False, titulo)
    if not f["ok"]:
        raise SystemExit(f"Falló el calentamiento: {f['error']}")
    di(f"  ok en {f['total_s']:.1f} s\n")

    todas, resumenes, lineas, cursor = [], [], [], 0
    for n in a.niveles:
        di(f"{n} pregunta(s) a la vez...")
        v = Vigia()
        v.start()
        filas = C.correr_nivel(a.url, key, n, cursor, titulo)
        v.fin = True
        cursor += n
        r = C.resumir(filas, n)
        todas += filas
        resumenes.append(r)
        C.guardar_csv(base + "_detalle.csv", todas)
        C.guardar_csv(base + "_resumen.csv", resumenes)
        ts = sorted(x["total_s"] for x in filas if x["ok"])
        di("  respuestas completas a los: " + (", ".join(f"{t:.0f}" for t in ts) or "-") + " s")
        di("  " + v.texto())
        tarde = sum(t > LIMITE_UI for t in ts)
        if tarde:
            di(f"  OJO: {tarde} pasaron de {LIMITE_UI} s")
        for x in filas:
            if not x["ok"]:
                di(f"  ERROR usuario {x['usuario']}: {x['error']}")
        if ts:
            lineas.append(f"  {n:>2} a la vez | primera {ts[0]:4.0f} s | mitad {C.percentil(ts, 50):4.0f} s | "
                          f"última {ts[-1]:4.0f} s | errores {n - len(ts)}")
        time.sleep(5)
    di(f"\nRESUMEN {a.etiqueta}\n" + "\n".join(lineas) + f"\nGuardado en {base}_*")


if __name__ == "__main__":
    main()
