"""
Chequeo de la clasificación de los POSIBLE agrarios (prompt_tres_temas_texto) contra la muestra de 300 que Natalia
etiquetó para tierras (nov-2026). Solo 23 de esa muestra están entre los 570 POSIBLE agrarios 2011-2021, así que es
una verificación pequeña (sirve para ver que no se desboca), no una medición fuerte.

Uso:
  python evaluar_tierras_texto.py --ids                        # escribe datos/ids_tierras_natalia.txt
  python evaluar_tierras_texto.py datos/tres_temas_natalia.jsonl
"""
import argparse, json, os
from collections import Counter

import openpyxl

AQUI = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(AQUI, "..")
ap = argparse.ArgumentParser()
ap.add_argument("jsonl", nargs="?")
ap.add_argument("--ids", action="store_true")
a = ap.parse_args()

clave = list(openpyxl.load_workbook(os.path.join(R, "06_clasificacion_ia/datos/clave_muestra_NO_COMPARTIR.xlsx"),
                                    read_only=True).worksheets[0].iter_rows(values_only=True))[1:]
nat = list(openpyxl.load_workbook(os.path.join(R, "fuentes/Muestra_clasificacion_Natalia.xlsx"),
                                  read_only=True).worksheets[0].iter_rows(values_only=True))[1:]
dec = {str(r[0]): (str(r[3] or "").strip().upper(), str(r[4] or "")) for r in nat if r and r[0]}
ws = openpyxl.load_workbook(os.path.join(R, "06_clasificacion_ia/datos/total_g31.xlsx"), read_only=True)["Resultados"]
filas = ws.iter_rows(values_only=True); next(filas)
posibles = {str(r[0]).rstrip("/").split("/")[-1] for r in filas
            if r[0] and r[2] == "POSIBLE" and r[14] == "Sí"}
casos = []
for r in clave:
    if not r or not r[0]: continue
    i = str(r[6]).rstrip("/").split("/")[-1]
    if i in posibles:
        casos.append({"id": i, "titulo": str(r[5]), "natalia": dec[str(r[0])][0], "comentario": dec[str(r[0])][1]})

if a.ids:
    with open(os.path.join(AQUI, "datos", "ids_tierras_natalia.txt"), "w") as f:
        f.write("\n".join(c["id"] for c in casos) + "\n")
    print(f"datos/ids_tierras_natalia.txt: {len(casos)} | Natalia: {dict(Counter(c['natalia'] for c in casos))}")
    raise SystemExit

ia = {str(json.loads(l)["id"]): json.loads(l) for l in open(a.jsonl, encoding="utf-8") if l.strip()}
for r in ia.values():  # recalcula la decisión final desde los campos (umbral de utilidad 4)
    d = r.get("decision")
    paso2 = d == "POSIBLE" and ((r.get("utilidad") or 0) >= 4 if "utilidad" in r else bool(r.get("posible_entra")))
    r["decision_final"] = "INCLUIR" if d == "INCLUIR" or paso2 else "EXCLUIR"
    r["via"] = "estricto" if d == "INCLUIR" else ("paso2" if paso2 else "")
print(Counter((c["natalia"], ia[c["id"]].get("decision"), ia[c["id"]]["decision_final"]) for c in casos if c["id"] in ia))
for c in casos:
    if c["id"] not in ia: continue
    r = ia[c["id"]]
    print(f"- Natalia {c['natalia'][:3]} · IA {r.get('decision')}{'→INC' if r.get('via') == 'paso2' else ''}{(' u' + str(r.get('utilidad')) + (r.get('caso_paso2') or '')) if r.get('decision') == 'POSIBLE' else ''} "
          f"(T:{r.get('dimension_tierras')} M:{r.get('dimension_memoria')} P:{r.get('dimension_participacion')}) | {c['titulo'][:70]}\n"
          f"    Natalia: {c['comentario'][:110]}\n    IA: {str(r.get('motivo'))[:150]}")
