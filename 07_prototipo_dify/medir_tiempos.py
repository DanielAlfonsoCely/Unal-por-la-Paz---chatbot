"""
Mide cuánto tarda cada versión del Chatflow (v2 sin "Preparar pregunta" vs v3 con ese nodo) con las MISMAS
preguntas, por la API de cada app, en el Nodo 10. Alterna v2 y v3 en cada pregunta para que las dos sufran igual
cualquier variación del equipo. Una llamada de calentamiento al inicio (carga gemma en la GPU) no se cuenta.

Para cada pregunta guarda: tiempo hasta la primera palabra (lo que siente el usuario), tiempo total, y lo que tardó
cada nodo según Dify (sobre todo "Preparar pregunta" y "Redactar respuesta"). En la v3 también guarda el tema y la
pregunta reescrita que salieron de "Leer pregunta", para auditar el nodo.

Claves: DIFY_APP_KEY de 09_ui_propia/.env.v2.local y .env.v3.local (no se muestran).
Uso (en el Nodo 10, venv activado, desde 07_prototipo_dify; nadie usando el chat mientras corre):
  python medir_tiempos.py --rondas 1     # prueba corta (~10 min)
  python medir_tiempos.py --rondas 2     # para comparar en serio
Salida: datos/tiempos_v2_v3.csv, datos/respuestas_v2_v3.jsonl (respuestas completas con sus fuentes, para comparar
la calidad v2 vs v3) y un resumen en pantalla (medianas por tipo de pregunta y versión).
"""
import argparse
import csv
import json
import os
import statistics
import time

import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
UI = os.path.join(AQUI, "..", "09_ui_propia")
API = os.environ.get("DIFY_API", "http://localhost/v1").rstrip("/")
SALIDA = os.path.join(AQUI, "datos", "tiempos_v2_v3.csv")
RESPUESTAS = os.path.join(AQUI, "datos", "respuestas_v2_v3.jsonl")   # respuestas completas, para comparar calidad
MARCA = "⁣"   # la que pone la UI v3 a las preguntas de los botones

# (tipo, [preguntas de una misma conversación]); "sugerida" = como si viniera de un botón
CASOS = [
    ("normal", ["¿Cómo se relaciona la concentración de la tierra con el conflicto armado en Colombia?",
                "¿Y en el Cauca?"]),
    # seguimiento SIN palabras clave: aquí es donde la v2 debería buscar mal y la v3 no
    ("normal", ["¿Qué dificultades ha tenido la restitución de tierras?", "¿Qué críticas se le han hecho?"]),
    ("normal", ["¿Cómo se han estudiado los derechos de las víctimas en la Jurisdicción Especial para la Paz?",
                "¿Y qué dicen sobre las mujeres?"]),
    ("normal", ["¿Qué papel han tenido las Zonas de Reserva Campesina en la defensa del territorio?",
                "¿Y qué pasó con ellas después del Acuerdo de 2016?"]),
    ("fuera", ["¿Qué son las leyes de Newton?"]),
    ("fuera", ["¿Me ayudas a hacer un programa en Python?"]),
    ("saludo", ["Hola"]),
    ("sugerida", ["¿Qué son las Zonas de Reserva Campesina?"]),
]


def clave(archivo):
    for linea in open(os.path.join(UI, archivo), encoding="utf-8"):
        if linea.strip().startswith("DIFY_APP_KEY="):
            return linea.split("=", 1)[1].strip()
    raise SystemExit(f"No encuentro DIFY_APP_KEY en {archivo}")


def preguntar(key, query, conv_id=""):
    """Devuelve dict con tiempos y nodos. Consume el stream SSE de Dify."""
    cuerpo = {"query": query, "inputs": {}, "user": "medir-tiempos", "response_mode": "streaming",
              "conversation_id": conv_id, "auto_generate_name": False}
    r = {"t_primera": None, "t_total": None, "dify_total": None, "nodos": {}, "conv": conv_id, "tema": "",
         "consulta": "", "respuesta": "", "error": ""}
    t0 = time.time()
    try:
        with requests.post(f"{API}/chat-messages", json=cuerpo, stream=True, timeout=300,
                           headers={"Authorization": f"Bearer {key}"}) as resp:
            if resp.status_code != 200:
                r["error"] = f"{resp.status_code}: {resp.text[:200]}"
                return r
            for linea in resp.iter_lines(decode_unicode=True):
                if not linea or not linea.startswith("data:"):
                    continue
                try:
                    ev = json.loads(linea[5:])
                except ValueError:
                    continue
                tipo = ev.get("event")
                r["conv"] = ev.get("conversation_id") or r["conv"]
                if tipo == "message":
                    if r["t_primera"] is None:
                        r["t_primera"] = time.time() - t0
                    r["respuesta"] += ev.get("answer", "")
                elif tipo == "node_finished":
                    d = ev.get("data", {})
                    r["nodos"][d.get("title", "?")] = round(d.get("elapsed_time") or 0, 2)
                    if d.get("title") == "Leer pregunta":
                        out = d.get("outputs") or {}
                        r["tema"], r["consulta"] = out.get("tema", ""), out.get("consulta", "")
                elif tipo == "workflow_finished":
                    r["dify_total"] = round(ev.get("data", {}).get("elapsed_time") or 0, 2)
                elif tipo == "error":
                    r["error"] = str(ev.get("message"))[:200]
    except requests.RequestException as e:
        r["error"] = type(e).__name__
    r["t_total"] = time.time() - t0
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rondas", type=int, default=1)
    args = ap.parse_args()
    keys = {"v2": clave(".env.v2.local"), "v3": clave(".env.v3.local")}

    print("Calentando (carga gemma en la GPU; no cuenta)...", flush=True)
    preguntar(keys["v2"], "¿Qué es la Reforma Rural Integral?")

    filas, completas = [], []
    for ronda in range(1, args.rondas + 1):
        for i, (tipo, preguntas) in enumerate(CASOS):
            orden = ["v2", "v3"] if (i + ronda) % 2 else ["v3", "v2"]      # alterna quién va primero
            for ver in orden:
                conv = ""
                for j, q in enumerate(preguntas):
                    q_env = (MARCA + q) if (tipo == "sugerida" and ver == "v3") else q
                    r = preguntar(keys[ver], q_env, conv)
                    conv = r["conv"]
                    fila = {"ronda": ronda, "version": ver, "tipo": tipo + ("_seguimiento" if j else ""),
                            "pregunta": q, "t_primera_s": round(r["t_primera"] or 0, 1),
                            "t_total_s": round(r["t_total"] or 0, 1), "dify_total_s": r["dify_total"],
                            "preparar_pregunta_s": r["nodos"].get("Preparar pregunta", ""),
                            "redactar_respuesta_s": r["nodos"].get("Redactar respuesta", ""),
                            "tema": r["tema"], "consulta": r["consulta"], "error": r["error"],
                            "respuesta_inicio": r["respuesta"][:300].replace("\n", " ")}
                    filas.append(fila)
                    completas.append({**{k: fila[k] for k in ("ronda", "version", "tipo", "pregunta", "tema",
                                                               "consulta", "t_total_s")},
                                      "respuesta": r["respuesta"]})
                    print(f"  r{ronda} {ver} {fila['tipo']:20s} primera {fila['t_primera_s']:5.1f}s | total "
                          f"{fila['t_total_s']:5.1f}s | preparar {fila['preparar_pregunta_s'] or '-'} | "
                          f"{fila['tema'] or ''} {('→ ' + fila['consulta'][:60]) if fila['consulta'] else ''} "
                          f"{fila['error']}", flush=True)

    with open(SALIDA, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)

    with open(RESPUESTAS, "w", encoding="utf-8") as f:
        for c in completas:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    print("\nMedianas (segundos): tipo | v2 primera/total | v3 primera/total")
    for tipo in dict.fromkeys(f["tipo"] for f in filas):
        lin = f"  {tipo:20s}"
        for ver in ("v2", "v3"):
            xs = [f for f in filas if f["tipo"] == tipo and f["version"] == ver and not f["error"]]
            if xs:
                lin += (f" | {ver} {statistics.median(x['t_primera_s'] for x in xs):5.1f} / "
                        f"{statistics.median(x['t_total_s'] for x in xs):5.1f}")
        print(lin)
    prep = [float(f["preparar_pregunta_s"]) for f in filas if f["version"] == "v3" and f["preparar_pregunta_s"] != ""]
    if prep:
        print(f"\n'Preparar pregunta' en la v3: mediana {statistics.median(prep):.1f}s (mín {min(prep):.1f}, "
              f"máx {max(prep):.1f}) en {len(prep)} preguntas")
    print(f"Detalle: {SALIDA} | respuestas completas: {RESPUESTAS}")


if __name__ == "__main__":
    main()
