"""
DB de la ampliación (Memoria histórica/colectiva y Participación política): los INCLUIR del repositorio
2011-2021 con las columnas del reporte de objetos, en el MISMO formato que la DB del prototipo
(07_prototipo_dify/armar_db.py), para reusar descargar_pdfs.py y subir_a_dify.py.

Uso (desde 08_ampliacion_memoria_participacion):
  python armar_db_ampliacion.py "../fuentes/Reporte de Objetos Dspace 10 jun 2026 (1).xlsx" \
      datos/mempol_repo_g31.jsonl datos/DB_ampliacion_INCLUIR_2011-2021.xlsx
Con un 4.o argumento elige otra decisión (por defecto INCLUIR), ej. los POSIBLE:
  python armar_db_ampliacion.py "../fuentes/Reporte de Objetos Dspace 10 jun 2026 (1).xlsx" \
      datos/mempol_repo_g31.jsonl datos/DB_ampliacion_POSIBLE_2011-2021.xlsx POSIBLE
"""
import json, sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side

REPORTE, JSONL, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
DECISION = sys.argv[4] if len(sys.argv) > 4 else "INCLUIR"  # ej. POSIBLE (28-nov)
print("Leyendo el reporte (1-2 min)...")
c = pd.read_excel(REPORTE, dtype=str)
ids = set()
for l in open(JSONL, encoding="utf-8"):
    if l.strip():
        r = json.loads(l)
        if r["decision_final"] == DECISION:
            ids.add(r["id"].replace("REPO-", ""))
orig = ['comm_3', 'comm_2', 'comm_1', 'collection', 'handle', 'Fecha de publicación', 'Fecha del documento',
        'Título', 'Autor', 'Tipo', 'Modalidad', 'Publisher', 'identifier_eprints', 'Dewey', 'Publisher program',
        'Línea de Investigación', 'Grupo de Investigación', 'Área curricular', 'Direct', 'subject', 'Abstract']
c["_h"] = c.handle.str.extract(r"(unal/\d+)\s*$")[0]
c["anio"] = c["Fecha del documento"].str.extract(r"(\d{4})")[0]
x = c[c._h.isin(ids)].drop_duplicates("_h")[orig + ["anio"]].copy()
assert len(x) == len(ids), (len(x), len(ids))


def fix(s):
    if isinstance(s, str) and "Ã" in s:
        try:
            return s.encode("latin1").decode("utf8")
        except Exception:
            return s
    return s


for col in orig:
    if x[col].dtype == object:
        x[col] = x[col].map(fix)
x = x.sort_values(["anio", "Título"]).drop(columns="anio")

MAP = [("ID", None), ("Título", "Título"), ("Autor", "Autor"), ("Director", "Direct"), ("Año", "Fecha del documento"),
       ("Tipo", "Tipo"), ("Nivel", "Modalidad"),
       ("Categoría", "comm_3"), ("Sede", "comm_2"), ("Facultad", "comm_1"), ("Colección", "collection"),
       ("Programa", "Publisher program"), ("Institución", "Publisher"), ("Área curricular", "Área curricular"),
       ("Línea de investigación", "Línea de Investigación"), ("Grupo de investigación", "Grupo de Investigación"),
       ("Dewey", "Dewey"), ("Temas", "subject"),
       ("Link repositorio", "handle"), ("Link biblioteca digital (antiguo)", "identifier_eprints"),
       ("Fecha de publicación al repositorio", "Fecha de publicación"), ("Resumen", "Abstract")]
x["ID"] = x.handle.str.extract(r"/unal/(\d+)$")[0].astype(int)
assert x.ID.is_unique
x = x[[src if src else "ID" for _, src in MAP]]
x.columns = [n for n, _ in MAP]
orig = list(x.columns)
W = {"ID": 8, "Título": 50, "Autor": 30, "Director": 28, "Año": 7, "Tipo": 22, "Nivel": 13, "Categoría": 20, "Sede": 16,
     "Facultad": 28, "Colección": 30, "Programa": 32, "Institución": 28, "Área curricular": 22,
     "Línea de investigación": 25, "Grupo de investigación": 25, "Dewey": 32, "Temas": 35, "Link repositorio": 42,
     "Link biblioteca digital (antiguo)": 32, "Fecha de publicación al repositorio": 20, "Resumen": 90}
wb = Workbook()
ws = wb.active
ws.title = "Documentos"
fn, fb = Font(name="Arial", size=10), Font(name="Arial", size=10, bold=True)
al = Alignment(wrap_text=True, vertical="top")
for j, h in enumerate(orig, 1):
    cell = ws.cell(row=1, column=j, value=h)
    cell.font, cell.border = fb, Border(bottom=Side(style="thin"))
    cell.alignment = Alignment(wrap_text=True, vertical="center")
    ws.column_dimensions[cell.column_letter].width = W[h]
ws.row_dimensions[1].height = 30
hcol = orig.index("Link repositorio") + 1
for i, row in enumerate(x.itertuples(index=False), 2):
    for j, v in enumerate(row, 1):
        if isinstance(v, float) and pd.isna(v):
            v = None
        cell = ws.cell(row=i, column=j, value=v)
        cell.font, cell.alignment = fn, al
    h = ws.cell(row=i, column=hcol)
    if h.value:
        h.hyperlink = h.value
    ws.row_dimensions[i].height = 60
ws.freeze_panes = "C2"
wb.save(OUT)
print(len(x), "documentos |", x["Año"].astype(str).str[:4].value_counts().sort_index().to_dict())
