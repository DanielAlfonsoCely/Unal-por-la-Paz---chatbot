"""
Calibra el umbral de puntaje del nodo "Buscar contexto general" del Chatflow v2 (30-nov).
Manda preguntas a la app v2 por la API (clave de 09_ui_propia/.env.v2.local) con el umbral APAGADO en el nodo y
anota el puntaje (score) de los fragmentos de contexto que llegaron, y si el modelo citó [A]/[B].
Preguntas "SI": deberían traer contexto (conceptos y marco). Preguntas "NO": casos propios de la producción UNAL.
Un buen umbral deja pasar las SI y frena las NO. Plan B si no separan: siempre 1 fragmento (Top K 1, sin umbral).

Uso: python calibrar_umbral.py [--api http://100.103.228.104/v1] [--solo-busqueda]
Salida: resultados_calibracion.csv en esta carpeta.
"""
import argparse
import csv
import json
import os
import re
import time
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
ENV = os.path.join(AQUI, "..", "09_ui_propia", ".env.v2.local")

PREGUNTAS = [
    ("SI", "¿Cuáles son los principios de la Reforma Rural Integral del Acuerdo Final?"),
    ("SI", "¿Qué es la paz territorial?"),
    ("SI", "¿Qué establece el Acuerdo Final sobre la participación política de la oposición?"),
    ("SI", "¿Qué son los Programas de Desarrollo con Enfoque Territorial (PDET)?"),
    ("SI", "¿Qué dice la Comisión de la Verdad sobre las causas históricas del conflicto armado?"),
    ("SI", "¿Cómo se usó la violencia sexual en el conflicto armado colombiano?"),
    ("NO", "¿Qué pasó con la restitución de tierras en Chibolo, Magdalena?"),
    ("NO", "¿Qué estrategias de memoria han construido las comunidades campesinas del Sumapaz?"),
    ("NO", "¿Cómo funcionan las Zonas de Reserva Campesina en Cabrera?"),
    ("NO", "¿Qué tesis de la UNAL analizan la economía cafetera en Caldas?"),
    ("NO", "¿Cómo participan los jóvenes en las juntas de acción comunal en Medellín?"),
]


def clave_app():
    for linea in open(ENV, encoding="utf-8"):
        if linea.startswith("DIFY_APP_KEY="):
            return linea.split("=", 1)[1].strip()
    raise SystemExit("No encontré DIFY_APP_KEY en .env.v2.local")


def preguntar(api, clave, q):
    cuerpo = json.dumps({"inputs": {}, "query": q, "response_mode": "streaming", "user": "calibracion-claude",
                         "conversation_id": ""}).encode()
    req = urllib.request.Request(api + "/chat-messages", data=cuerpo, method="POST",
                                 headers={"Authorization": f"Bearer {clave}", "Content-Type": "application/json"})
    scores, titulos, respuesta, t0 = [], [], "", time.time()
    with urllib.request.urlopen(req, timeout=300) as r:
        for raw in r:
            linea = raw.decode("utf-8", "ignore").strip()
            if not linea.startswith("data:"):
                continue
            try:
                ev = json.loads(linea[5:])
            except ValueError:
                continue
            if ev.get("event") == "node_finished" and ev["data"].get("title") == "Buscar contexto general":
                for it in (ev["data"].get("outputs") or {}).get("result") or []:
                    m = it.get("metadata") or {}
                    scores.append(round(float(m.get("score") or 0), 3))
                    titulos.append((m.get("doc_metadata") or {}).get("titulo") or it.get("title") or "")
            if ev.get("event") == "node_finished" and ev["data"].get("title") == "Agregar fuentes citadas":
                respuesta = (ev["data"].get("outputs") or {}).get("final") or ""
            if ev.get("event") == "error":
                respuesta = "ERROR: " + str(ev.get("message"))
    cita_ref = bool(re.search(r"\[(?:[A-H])(?:\s*,\s*[A-H\d]+)*\]", respuesta))
    n_unal = len(set(re.findall(r"\*\*\[(\d+)\]\*\*", respuesta)))
    return scores, titulos, cita_ref, n_unal, round(time.time() - t0, 1), respuesta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default="http://100.103.228.104/v1")
    args = ap.parse_args()
    clave = clave_app()
    filas = []
    for esperado, q in PREGUNTAS:
        sc, ti, cita, n_unal, seg, resp = preguntar(args.api, clave, q)
        print(f"{esperado:3s} {str(sc):16s} citó contexto={cita!s:5s} fuentes UNAL={n_unal} {seg:5.1f}s | {q}")
        for s_, t_ in zip(sc, ti):
            print(f"       {s_:.3f}  {t_[:70]}")
        filas.append({"esperado": esperado, "pregunta": q, "scores": sc, "titulos": " | ".join(ti),
                      "cito_contexto": cita, "fuentes_unal": n_unal, "segundos": seg, "respuesta": resp})
    with open(os.path.join(AQUI, "resultados_calibracion.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    si = [max(f["scores"] or [0]) for f in filas if f["esperado"] == "SI"]
    no = [max(f["scores"] or [0]) for f in filas if f["esperado"] == "NO"]
    print(f"\nMejor puntaje por pregunta → SI: min {min(si):.3f} | NO: max {max(no):.3f}")
    print("Separan" if min(si) > max(no) else "NO separan limpio (ver plan B)")


if __name__ == "__main__":
    main()
