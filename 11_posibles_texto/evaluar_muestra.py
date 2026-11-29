"""
Compara la clasificación con texto contra la muestra revisada por Natalia y Daniela (28-nov).
  - La parte de arriba de la muestra (N° 1-76) la revisó Natalia (criterio estricto, mirando sobre todo
    participación política); la de abajo (N° 145-250), Daniela (criterio amplio, mirando sobre todo memoria).
  - Natalia se compara contra el paso 1 de la IA (INCLUIR estricto); Daniela contra la decisión final
    (paso 1 + paso 2). Además se cuenta cuántos POSIBLE pasan por el paso 2.

Uso:
  # 1) sacar los ID (número del handle) de cada grupo, solo de las filas revisadas
  python evaluar_muestra.py --ids
  # 2) evaluar un .jsonl (muestra los desacuerdos solo si se pide --detalle)
  python evaluar_muestra.py datos/mempol_texto_AJUSTE.jsonl --detalle
"""
import argparse, json, os
from collections import Counter

import openpyxl

AQUI = os.path.dirname(os.path.abspath(__file__))
MUESTRA = os.path.join(AQUI, "..", "08_ampliacion_memoria_participacion", "datos", "Muestra_revision_posibles_repositorio.xlsx")
CLAVE = os.path.join(AQUI, "datos", "clave_muestra_posibles_NO_COMPARTIR.xlsx")

ap = argparse.ArgumentParser()
ap.add_argument("jsonl", nargs="?")
ap.add_argument("--ids", action="store_true")
ap.add_argument("--detalle", action="store_true")
ap.add_argument("--umbral", type=int, default=4, help="utilidad mínima del paso 2 para que un POSIBLE entre")
ap.add_argument("--muestra", default=MUESTRA)
ap.add_argument("--clave", default=CLAVE)
a = ap.parse_args()

k = list(openpyxl.load_workbook(a.clave, read_only=True).active.iter_rows(values_only=True))
h = k[0]
clave = {}
for r in k[1:]:
    if r and r[0] == "Repositorio UNAL":
        d = dict(zip(h, r))
        clave[int(float(d["N°"]))] = d
filas = []
for r in list(openpyxl.load_workbook(a.muestra, read_only=True).active.iter_rows(values_only=True))[1:]:
    if not r or r[0] is None or not r[3] or not str(r[3]).strip(): continue
    n = int(float(r[0])); d = clave[n]
    filas.append({"n": n, "id": str(d["Link"]).rstrip("/").split("/")[-1], "grupo": str(d["Grupo"]).upper()[:4],
                  "quien": "Natalia" if n <= 76 else "Daniela", "humano": str(r[3]).strip().upper(),
                  "comentario": str(r[4] or ""), "titulo": str(r[1] or "")})

if a.ids:
    os.makedirs(os.path.join(AQUI, "datos"), exist_ok=True)
    for g, nombre in [("AJUS", "AJUSTE"), ("EVAL", "EVALUACION")]:
        ids = [f["id"] for f in filas if f["grupo"] == g]
        with open(os.path.join(AQUI, "datos", f"ids_{nombre}.txt"), "w") as fh: fh.write("\n".join(ids) + "\n")
        print(f"datos/ids_{nombre}.txt: {len(ids)} ({Counter(f['quien'] for f in filas if f['grupo'] == g)})")
    raise SystemExit

ia = {}
for l in open(a.jsonl, encoding="utf-8"):
    if l.strip():
        r = json.loads(l); ia[str(r["id"])] = r


def final(r, umbral):
    """Recalcula la decisión final desde los campos (no depende de la versión del clasificador)."""
    d = r.get("decision")
    if d == "INCLUIR": return "INCLUIR", "estricto"
    if d == "POSIBLE":
        ok = (r.get("utilidad") or 0) >= umbral if "utilidad" in r else bool(r.get("posible_entra"))
        if ok: return "INCLUIR", "paso2"
    return "EXCLUIR", ""


for r in ia.values():
    r["decision_final"], r["via"] = final(r, a.umbral)


def tabla(sub, entra_ia):
    c = Counter((f["humano"], "entra" if entra_ia(ia[f["id"]]) else "no") for f in sub)
    vp, fn = c[("INCLUIR", "entra")], c[("INCLUIR", "no")]
    fp, vn = c[("EXCLUIR", "entra")], c[("EXCLUIR", "no")]
    tot = vp + fn + fp + vn
    return (f"ellas INCLUIR: {vp + fn:3} → IA entra {vp:3} / no {fn:3}   |   ellas EXCLUIR: {fp + vn:3} → IA entra {fp:3} / no {vn:3}"
            f"   |   coinciden {vp + vn}/{tot} ({100 * (vp + vn) / tot:.0f} %)" if tot else "sin datos")


estricto = lambda r: r.get("decision") == "INCLUIR"
amplio = lambda r: r["decision_final"] == "INCLUIR"
for g, nombre in [("AJUS", "AJUSTE"), ("EVAL", "EVALUACIÓN")]:
    sub = [f for f in filas if f["grupo"] == g and f["id"] in ia]
    if not sub: continue
    p1 = Counter(ia[f["id"]].get("decision") for f in sub)
    pos = [f for f in sub if ia[f["id"]].get("decision") == "POSIBLE"]
    pasan = sum(1 for f in pos if ia[f["id"]]["decision_final"] == "INCLUIR")  # con --umbral
    print(f"\n=== {nombre} ({len(sub)} con resultado) — paso 1: {dict(p1)} | POSIBLE que pasan el paso 2: {pasan}/{len(pos)}"
          f" | final: {dict(Counter(ia[f['id']]['decision_final'] for f in sub))}")
    for quien, regla, txt in [("Natalia", estricto, "IA paso 1"), ("Natalia", amplio, "IA final"),
                              ("Daniela", amplio, "IA final"), ("Daniela", estricto, "IA paso 1")]:
        s = [f for f in sub if f["quien"] == quien]
        print(f"  {quien:7} vs {txt:9}: {tabla(s, regla)}")
    print(f"  {'Las dos':7} vs {'IA final':9}: {tabla(sub, amplio)}")
    if any("utilidad" in ia[f["id"]] for f in pos):
        print("  Utilidad (paso 2) de los POSIBLE según lo que decidieron ellas:")
        for quien in ["Natalia", "Daniela"]:
            c = Counter((f["humano"][:3], ia[f["id"]].get("utilidad")) for f in pos if f["quien"] == quien)
            print(f"    {quien}: " + "  ".join(f"u{u}: INC {c[('INC', u)]} / EXC {c[('EXC', u)]}" for u in range(1, 6)))
        for u in (3, 4, 5):
            for r in ia.values(): r["decision_final"], r["via"] = final(r, u)
            pas = sum(1 for f in pos if ia[f["id"]]["decision_final"] == "INCLUIR")
            print(f"    umbral {u}: pasan {pas}/{len(pos)} POSIBLE | Daniela vs final: {tabla([f for f in sub if f['quien'] == 'Daniela'], amplio)}")
        for r in ia.values(): r["decision_final"], r["via"] = final(r, a.umbral)
    if a.detalle:
        print("  Desacuerdos (Natalia vs paso 1, Daniela vs final):")
        for f in sorted(sub, key=lambda f: f["n"]):
            r = ia[f["id"]]; d = f"{r.get('decision')}{'→INC' if r.get('via') == 'paso2' else ''}"
            entra = estricto(r) if f["quien"] == "Natalia" else amplio(r)
            if entra != (f["humano"] == "INCLUIR"):
                print(f"   {f['n']:>3} {f['quien'][0]} ellas {f['humano'][:3]} · IA {d:11} | {f['titulo'][:70]}" + (f" [u{ia[f['id']].get('utilidad')}{ia[f['id']].get('caso_paso2') or ''}]" if r.get('decision') == 'POSIBLE' else "") + "\n"
                      f"        ellas: {f['comentario'][:120]}\n        IA: {str(ia[f['id']].get('motivo'))[:160]}")
