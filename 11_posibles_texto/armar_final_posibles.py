"""
Lista final de los POSIBLE que entran al chat (29-nov) y sus archivos para subir a Dify.

Regla:
  - Los 206 revisados a mano por Natalia y Daniela (muestra de POSIBLE mem-pol): manda la decisión de ellas.
  - El resto: decisión final de la IA con texto del PDF (paso 1 INCLUIR, o POSIBLE con utilidad >= umbral).
    Se recalcula desde los campos del .jsonl, así que --umbral cambia el resultado sin re-correr.

Salidas:
  datos/lista_final_posibles.csv                                   (los 1.474, con quién decidió)
  ../08_ampliacion_memoria_participacion/datos/DB_ampliacion_POSIBLE_FINAL_2011-2021.xlsx
  ../08_ampliacion_memoria_participacion/datos/manifiesto_posibles_final.csv
  ../07_prototipo_dify/datos/DB_agrario_POSIBLE_FINAL_2011-2021.xlsx
  ../07_prototipo_dify/datos/manifiesto_agrario_posibles_final.csv
Las DB y manifiestos FINAL son copias filtradas de los POSIBLE existentes (mismo formato, mismos PDFs ya bajados).

Uso (desde 11_posibles_texto):
  python armar_final_posibles.py            # umbral 4
  python armar_final_posibles.py --umbral 4 --solo-conteo
"""
import argparse, csv, json, os
from collections import Counter

import openpyxl

AQUI = os.path.dirname(os.path.abspath(__file__))
D = lambda *p: os.path.join(AQUI, *p)
AMP = D("..", "08_ampliacion_memoria_participacion", "datos")
PRO = D("..", "07_prototipo_dify", "datos")

CONJUNTOS = [
    # nombre, jsonl, DB origen, manifiesto origen, DB salida, manifiesto salida
    ("mempol", D("datos", "mempol_texto_todos.jsonl"),
     os.path.join(AMP, "DB_ampliacion_POSIBLE_2011-2021.xlsx"), os.path.join(AMP, "manifiesto_posibles.csv"),
     os.path.join(AMP, "DB_ampliacion_POSIBLE_FINAL_2011-2021.xlsx"), os.path.join(AMP, "manifiesto_posibles_final.csv")),
    ("agrario", D("datos", "tres_temas_todos.jsonl"),
     os.path.join(PRO, "DB_agrario_POSIBLE_2011-2021.xlsx"), os.path.join(PRO, "manifiesto_agrario_posibles.csv"),
     os.path.join(PRO, "DB_agrario_POSIBLE_FINAL_2011-2021.xlsx"), os.path.join(PRO, "manifiesto_agrario_posibles_final.csv")),
]
MUESTRA = os.path.join(AMP, "Muestra_revision_posibles_repositorio.xlsx")
CLAVE = D("datos", "clave_muestra_posibles_NO_COMPARTIR.xlsx")

ap = argparse.ArgumentParser()
ap.add_argument("--umbral", type=int, default=4, help="utilidad mínima del paso 2")
ap.add_argument("--solo-conteo", action="store_true", help="no escribe archivos")
a = ap.parse_args()


def decision_ia(r):
    d = r.get("decision")
    if d == "INCLUIR": return "INCLUIR", "estricto"
    if d == "POSIBLE" and (r.get("utilidad") or 0) >= a.umbral: return "INCLUIR", "paso2"
    return "EXCLUIR", ""


# --- decisiones humanas (id = número del handle)
k = list(openpyxl.load_workbook(CLAVE, read_only=True).active.iter_rows(values_only=True))
h = k[0]
clave = {int(float(r[1])): dict(zip(h, r)) for r in k[1:] if r and r[0] == "Repositorio UNAL"}
humano = {}
for r in list(openpyxl.load_workbook(MUESTRA, read_only=True).active.iter_rows(values_only=True))[1:]:
    if not r or r[0] is None or len(r) < 4 or not r[3] or not str(r[3]).strip(): continue
    n = int(float(r[0]))
    i = str(clave[n]["Link"]).rstrip("/").split("/")[-1]
    humano[i] = (str(r[3]).strip().upper(), "Natalia" if n <= 76 else "Daniela")
assert set(v[0] for v in humano.values()) <= {"INCLUIR", "EXCLUIR"}, Counter(v[0] for v in humano.values())
print(f"Revisados a mano: {len(humano)} {dict(Counter(v[0] for v in humano.values()))}")

filas, finales = [], {}
for nombre, jsonl, *_ in CONJUNTOS:
    ia = [json.loads(l) for l in open(jsonl, encoding="utf-8") if l.strip()]
    ids = [str(r["id"]) for r in ia]
    assert len(ids) == len(set(ids)), f"{nombre}: ids repetidos"
    finales[nombre] = set()
    c = Counter()
    for r in ia:
        i = str(r["id"]); d_ia, via = decision_ia(r)
        if i in humano:
            d, quien = humano[i][0], humano[i][1]
        else:
            d, quien = d_ia, "IA"
        c[(quien if quien == "IA" else "humano", d)] += 1
        if d == "INCLUIR": finales[nombre].add(i)
        filas.append({"id": i, "conjunto": nombre, "titulo": r.get("titulo", ""), "decision_paso1": r.get("decision"),
                      "utilidad": r.get("utilidad"), "caso_paso2": r.get("caso_paso2", ""), "decision_ia": d_ia,
                      "via_ia": via, "decision_humana": humano.get(i, ("", ""))[0], "quien_decide": quien,
                      "decision_final": d, "extracto_estado": r.get("extracto_estado", ""), "motivo_ia": r.get("motivo", "")})
    print(f"{nombre}: {len(ia)} → INCLUIR {len(finales[nombre])} | {dict(sorted(c.items()))}")

if a.solo_conteo: raise SystemExit

with open(D("datos", "lista_final_posibles.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
print("datos/lista_final_posibles.csv")

for nombre, _, db_in, man_in, db_out, man_out in CONJUNTOS:
    keep = finales[nombre]
    # DB: copia con formato, borrando de abajo hacia arriba las filas que no entran
    wb = openpyxl.load_workbook(db_in); ws = wb.active
    col_id = [c.value for c in ws[1]].index("ID") + 1
    vistos = set()
    for fila in range(ws.max_row, 1, -1):
        v = ws.cell(fila, col_id).value
        v = str(v).strip() if v is not None else ""
        if v in keep: vistos.add(v)
        else: ws.delete_rows(fila)
    wb.save(db_out)
    # manifiesto: un ítem puede tener varios PDF
    with open(man_in, newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f); campos = rd.fieldnames; man = [r for r in rd if r["id"].strip() in keep]
    with open(man_out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=campos); w.writeheader(); w.writerows(man)
    sin_pdf = sorted(keep - {r["id"].strip() for r in man})
    print(f"{nombre}: DB {len(vistos)} filas (faltan en DB: {sorted(keep - vistos)}) → {os.path.relpath(db_out, AQUI)}")
    print(f"{nombre}: manifiesto {len(man)} PDFs de {len(keep) - len(sin_pdf)} ítems; sin PDF en el manifiesto: {sin_pdf}"
          f" → {os.path.relpath(man_out, AQUI)}")
