"""
Excel para Natalia/Daniela: entregables/Categorias_corpus_chatbot_paz.xlsx
Hojas: Resumen, Resultados (todos) y Sin decidir (con Decisión y Comentarios vacías).
OJO: al volver a correrlo se pierde lo que hayan escrito en Decisión y Comentarios.
"""
import re
from collections import Counter

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from correcciones import AQUI, CATS, leer_categorias

SALIDA = AQUI.parent / "entregables" / "Categorias_corpus_chatbot_paz.xlsx"
SUBS = re.findall(r"^\d+\. \*\*(.+?)\*\*", (AQUI / "libro_codigos.md").read_text(encoding="utf-8").split("## Subcategorías")[1], re.M)

df = pd.read_csv(AQUI / "datos" / "entrada_categorias.csv", dtype=str, encoding="utf-8-sig").fillna("")
h = leer_categorias()
assert set(h) == set(df["ID"]) and len(df) == 1839
docs = [{**f, **h[f["ID"]]} for f in df.to_dict("records")]
sin = [d for d in docs if not d["categorias"]]
assert len(sin) == 380, len(sin)


def tildes(t):
    """Arregla las tildes dañadas que traen algunos registros del repositorio (Ã³ → ó)."""
    def f(m):
        try:
            return m.group().encode("latin-1").decode("utf-8")
        except UnicodeError:
            return m.group()
    return re.sub(r"[\u00c2\u00c3][\u0080-\u00bf]", f, t)


def anio(v):
    m = re.search(r"\d{4}", v)
    return int(m.group()) if m else ""


def hoja(ws, cols, filas, alto):
    ws.append([c for c, _ in cols])
    for f in filas:
        ws.append([re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", tildes(v))[:32000] if isinstance(v, str) else v for v in f])
    for i, (_, a) in enumerate(cols, 1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = a
    for r in range(2, ws.max_row + 1):
        ws.row_dimensions[r].height = alto
    ws.freeze_panes = "C2"


wb = Workbook()
ws = wb.active
ws.title = "Resumen"
nc = Counter(c for d in docs for c in d["categorias"])
ns = Counter(s for d in docs for s in d["subcategorias"])
ws.append(["Categoría", "Documentos"])
for c in CATS:
    ws.append([c, nc[c]])
ws.append(["Sin decidir", len(sin)])
ws.append(["Total de documentos (uno puede estar en varias categorías)", len(docs)])
ws.append([])
ws.append(["Subcategoría", "Documentos"])
f_sub = ws.max_row
for s in SUBS:
    ws.append([s, ns[s]])
ws.append(["Sin subcategoría", sum(not d["subcategorias"] for d in docs)])
ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 62, 14

hoja(wb.create_sheet("Resultados"),
     [("N°", 6), ("Título", 60), ("Año", 8), ("Tipo", 26), ("Categorías", 50), ("Subcategorías", 56), ("Resumen", 85), ("Link", 48), ("ID", 14)],
     [[n, d["Título"], anio(d["Año"]), d["Tipo"].replace("–", "-"), "\n".join(d["categorias"]) or "Sin decidir",
       "\n".join(d["subcategorias"]), d["Resumen"], d["Link"], d["ID"]] for n, d in enumerate(docs, 1)], 70)
hoja(wb.create_sheet("Sin decidir"),
     [("N°", 6), ("Título", 48), ("De qué trata", 42), ("Resumen", 85), ("Decisión", 30), ("Comentarios", 35), ("Link", 48), ("ID", 14)],
     [[n, d["Título"], d["tema"], d["Resumen"], "", "", d["Link"], d["ID"]] for n, d in enumerate(sin, 1)], 90)

for w in wb:
    for fila in w.iter_rows():
        for c in fila:
            c.font = Font(name="Arial", size=10, bold=c.row == 1 or (w.title == "Resumen" and c.row == f_sub))
            c.alignment = Alignment(wrap_text=True, vertical="top", horizontal="left")
            if isinstance(c.value, str) and c.value.startswith("="):
                c.data_type = "s"
wb.save(SALIDA)
for c in CATS:
    print(nc[c], c)
print(len(sin), "Sin decidir |", len(docs), "en total")
