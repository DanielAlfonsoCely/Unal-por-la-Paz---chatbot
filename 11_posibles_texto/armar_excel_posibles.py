"""
Excel con el resumen de la reclasificación de los POSIBLE con texto del PDF (29-nov), en el mismo formato de los
Excels de revisión anteriores (armar_excel_ampliacion.py): Cómo leer, Resumen y una hoja de datos por conjunto.
Arial 10, sin filtros, lista desplegable en "Decisión revisión", Link penúltimo y Resumen al final.

  - Hoja "Memoria y participación": los 904 POSIBLE del repositorio (evaluados solo por memoria y participación).
  - Hoja "Tierras": los 570 POSIBLE agrarios 2011-2021 (evaluados con los tres temas).
En los 206 que revisaron a mano manda la decisión de Natalia/Daniela (columna "Quién decide").

Necesita antes: python armar_final_posibles.py (datos/lista_final_posibles.csv).
Uso (desde 11_posibles_texto):
  python armar_excel_posibles.py            # → datos/Revision_POSIBLE_con_texto_IA.xlsx
"""
import argparse, csv, json, os
from collections import Counter

import openpyxl
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.worksheet.datavalidation import DataValidation

AQUI = os.path.dirname(os.path.abspath(__file__))
D = lambda *p: os.path.join(AQUI, *p)
AMP = D("..", "08_ampliacion_memoria_participacion", "datos")
PRO = D("..", "07_prototipo_dify", "datos")
HUM = "Natalia/Daniela"

ap = argparse.ArgumentParser()
ap.add_argument("--salida", default=D("datos", "Revision_POSIBLE_con_texto_IA.xlsx"))
a = ap.parse_args()

CONJ = [  # clave, hoja, jsonl, DB con autor/año/link/resumen, total que entró en la DB de POSIBLE
    ("mempol", "Memoria y participación", D("datos", "mempol_texto_todos.jsonl"),
     os.path.join(AMP, "DB_ampliacion_POSIBLE_2011-2021.xlsx")),
    ("agrario", "Tierras", D("datos", "tres_temas_todos.jsonl"),
     os.path.join(PRO, "DB_agrario_POSIBLE_2011-2021.xlsx")),
]
CASOS = {"a": "Memoria o identidad de grupos", "b": "Participación política", "c": "Género con dimensión pública",
         "d": "Representaciones culturales del conflicto", "e": "Actores armados o justicia transicional",
         "f": "Tierras"}
PARTES = {"indice": "índice", "introduccion": "introducción", "conclusiones": "conclusiones"}
NIV = {"central": "Central", "secundaria": "Secundaria", "contexto": "Contexto", "ninguna": "Ninguna"}
COLV = {"si": "Sí", "no": "No", "no_claro": "No claro", "comparado": "Comparado"}

final = {r["id"]: r for r in csv.DictReader(open(D("datos", "lista_final_posibles.csv"), encoding="utf-8-sig"))}


def anio(v):
    """El año a veces viene como fecha completa (2015-05-26 00:00:00): deja solo el año."""
    if v is None: return None
    if hasattr(v, "year"): return str(v.year)
    return str(v)[:4]


def leido(r):
    if r.get("extracto_estado") == "ok":
        p = [PARTES.get(x, x) for x in (r.get("extracto_partes") or [])]
        return "Título, resumen y extracto del PDF (" + (", ".join(p[:-1]) + " y " + p[-1] if len(p) > 1 else (p[0] if p else "texto")) + ")"
    motivo = {"escaneado": "PDF escaneado, sin texto", "sin_archivo": "no hay PDF", "sin_extracto": "no se pudo sacar texto"}
    return f"Solo título y resumen ({motivo.get(r.get('extracto_estado'), r.get('extracto_estado'))})"


datos = {}
for clave, hoja, jsonl, db in CONJ:
    ws = openpyxl.load_workbook(db, read_only=True).active
    filas = list(ws.iter_rows(values_only=True)); h = filas[0]
    meta = {str(x[h.index("ID")]).strip(): dict(zip(h, x)) for x in filas[1:] if x and x[0] is not None}
    L = []
    for l in open(jsonl, encoding="utf-8"):
        if not l.strip(): continue
        r = json.loads(l); i = str(r["id"]); m = meta.get(i, {}); f = final[i]
        L.append({"id": i, "tit": r.get("titulo") or m.get("Título"), "fin": f["decision_final"],
                  "quien": HUM if f["quien_decide"] != "IA" else "IA", "hum": f["decision_humana"],
                  "ia": f["decision_ia"], "via": f["via_ia"], "p1": r.get("decision"),
                  "util": r.get("utilidad") or None, "caso": CASOS.get(r.get("caso_paso2") or "", ""),
                  "tie": r.get("dimension_tierras"), "mem": r.get("dimension_memoria"),
                  "par": r.get("dimension_participacion"), "cp": r.get("vinculo_conflicto_paz"), "col": r.get("colombia"),
                  "autor": m.get("Autor"), "anio": anio(m.get("Año")), "leido": leido(r), "ok": r.get("extracto_estado") == "ok",
                  "mot": r.get("motivo") or "", "ev": "\n".join(r.get("evidencia") or []),
                  "seg": r.get("segundos") or 0, "link": m.get("Link repositorio"), "res": (m.get("Resumen") or "").strip()})
    datos[clave] = L

F = "Arial"
f_norm, f_bold = Font(name=F, size=10), Font(name=F, size=10, bold=True)
f_title, f_sec = Font(name=F, size=14, bold=True), Font(name=F, size=11, bold=True)
b_bottom = Border(bottom=Side(style="thin", color="000000"))
wrap_top = Alignment(wrap_text=True, vertical="top")


def limpio(v):
    if v is None or v == "": return None
    return ILLEGAL_CHARACTERS_RE.sub("", v) if isinstance(v, str) else v


def mil(n): return f"{n:,}".replace(",", ".")


def pct(a_, b_): return f"{a_ / b_:.0%}" if b_ else "-"


def cabecera(ws, cols):
    for j, (t, w) in enumerate(cols, 1):
        c = ws.cell(row=1, column=j, value=t)
        c.font, c.border = f_bold, b_bottom
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[c.column_letter].width = w
    ws.row_dimensions[1].height = 30


wb = Workbook()


# ------------------------------------------------------------------ hojas de datos
def hoja_datos(clave, nombre):
    tres = clave == "agrario"
    cats = ([("tie", "Tierras")] if tres else []) + [("mem", "Memoria histórica"), ("par", "Participación política")]
    # Para Natalia/Daniela: solo decisión final (y quién decide donde hubo revisión a mano). Los pasos de la IA
    # quedan en datos/lista_final_posibles.csv y en los .jsonl.
    cols = ([("N.º", 6), ("Título", 45), ("Decisión final", 12)] + ([] if tres else [("Quién decide", 14)])
            + [(c[1], 12) for c in cats]
            + [("Conflicto/paz", 11), ("Colombia", 11), ("Autor", 22), ("Año", 7), ("Qué leyó la IA", 26),
               ("Motivo IA", 50), ("Evidencia", 50), ("Decisión revisión", 14), ("Comentarios / motivo del cambio", 35),
               ("Link", 38), ("Resumen", 90)])
    nombres = [c[0] for c in cols]
    c_dec, c_link = nombres.index("Decisión revisión") + 1, nombres.index("Link") + 1
    ws = wb.create_sheet(nombre)
    cabecera(ws, cols)
    orden = sorted(datos[clave], key=lambda r: (r["fin"] != "INCLUIR", r["quien"] != HUM, r["via"] != "estricto",
                                                -(r["util"] or 0), str(r["tit"]).lower()))
    for n, r in enumerate(orden, 1):
        vals = ([n, r["tit"], r["fin"]] + ([] if tres else [r["quien"]])
                + [NIV.get(r[c[0]]) for c in cats]
                + ["Sí" if r["cp"] else "No", COLV.get(r["col"], r["col"]), r["autor"], r["anio"], r["leido"],
                   r["mot"], r["ev"], None, None, r["link"], r["res"]])
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=n + 1, column=j, value=limpio(v))
            c.font, c.alignment = f_norm, wrap_top
        lk = ws.cell(row=n + 1, column=c_link)
        if lk.value: lk.hyperlink = lk.value
        ws.row_dimensions[n + 1].height = 78
    ws.freeze_panes = "C2"
    letra = ws.cell(row=1, column=c_dec).column_letter
    dv = DataValidation(type="list", formula1='"INCLUIR,EXCLUIR"', allow_blank=True)
    dv.add(f"{letra}2:{letra}{len(orden) + 1}")
    ws.add_data_validation(dv)
    return len(orden)


n_h = {k: hoja_datos(k, h) for k, h, *_ in CONJ}

# ------------------------------------------------------------------ Resumen
rs = wb.active
rs.title = "Resumen"
rs.column_dimensions["A"].width = 58
for Lt in "BCDEFG": rs.column_dimensions[Lt].width = 16


def put(r, c, v, font=f_norm, fmt=None, border=None, align=None):
    cell = rs.cell(row=r, column=c, value=v)
    cell.font = font
    if fmt: cell.number_format = fmt
    if border: cell.border = border
    if align: cell.alignment = align
    return cell


def header(r, labels):
    for j, t in enumerate(labels, 1):
        put(r, j, t, f_bold, border=b_bottom, align=Alignment(wrap_text=True, horizontal="left" if j == 1 else "center"))
    rs.row_dimensions[r].height = 30


_ns = [0]


def sec(r, t):
    _ns[0] += 1; put(r, 1, f"{_ns[0]}. {t}", f_sec)


def tabla(r, titulo, filas, nota=None, total=True, solo=None):
    """filas: [(etiqueta, función r→bool)], cuenta en cada hoja. solo: clave de una hoja para mostrar solo esa."""
    cj = [x for x in CONJ if solo in (None, x[0])]
    sec(r, titulo); r += 1
    header(r, [""] + [x[1] for x in cj] + (["Total"] if len(cj) > 1 else [])); r0 = r + 1
    nc = len(cj) + (2 if len(cj) > 1 else 1)
    for lab, fn in filas:
        r += 1; put(r, 1, lab)
        for j, (k, *_) in enumerate(cj, 2): put(r, j, sum(1 for x in datos[k] if fn(x)), fmt="#,##0")
        if len(cj) > 1: put(r, nc, f"=B{r}+C{r}", fmt="#,##0")
    if total:
        r += 1; put(r, 1, "Total", f_bold)
        for j in range(2, nc + 1):
            Lt = rs.cell(row=1, column=j).column_letter
            put(r, j, f"=SUM({Lt}{r0}:{Lt}{r - 1})", f_bold, "#,##0")
    if nota:
        r += 1; put(r, 1, nota)
    return r


tot = {k: len(v) for k, v in datos.items()}
inc = {k: sum(x["fin"] == "INCLUIR" for x in v) for k, v in datos.items()}
put(1, 1, "Resumen de la reclasificación de los POSIBLE con texto del documento (2011-2021)", f_title)
put(2, 1, f"En la primera clasificación (solo título y resumen) {mil(sum(tot.values()))} documentos quedaron POSIBLE: "
          f"{mil(tot['mempol'])} de memoria histórica y participación política y {mil(tot['agrario'])} de reforma agraria. "
          "Ahora la IA los volvió a leer con un extracto del PDF (índice, introducción y conclusiones) y decidió INCLUIR o "
          f"EXCLUIR. En los {sum(x['quien'] == HUM for v in datos.values() for x in v)} que revisaron a mano Natalia/Daniela "
          f"manda su decisión. Resultado: entran {mil(inc['mempol'])} de memoria y participación y {mil(inc['agrario'])} de "
          f"tierras ({mil(sum(inc.values()))} en total), que se suman a los documentos que ya están en el chat.",
    align=Alignment(wrap_text=True, vertical="top"))
rs.merge_cells("A2:G2"); rs.row_dimensions[2].height = 70

r = 4
r = tabla(r, "Decisión final (la que cuenta para el chat)",
          [("INCLUIR (entra al chat)", lambda x: x["fin"] == "INCLUIR"), ("EXCLUIR", lambda x: x["fin"] == "EXCLUIR")])
r += 1
for k, h, *_ in CONJ:
    r += 1; put(r, 1, f"  {h}: entra el {pct(inc[k], tot[k])}")
r += 2
r = tabla(r, "¿Quién tomó la decisión final?",
          [(f"{HUM} (revisión a mano)", lambda x: x["quien"] == HUM), ("IA", lambda x: x["quien"] == "IA")],
          "Tierras no tenía documentos en la muestra revisada a mano: allí decide la IA en todos.")
r += 2
r = tabla(r, "¿Qué leyó la IA?",
          [("Título, resumen y extracto del PDF", lambda x: x["ok"]),
           ("Solo título y resumen (PDF escaneado o sin texto)", lambda x: not x["ok"])])
r += 2
for k_, larga in [("tie", "Tierras"),("mem", "Memoria histórica"), ("par", "Participación política")]:
    filas = [(lab, (lambda kk, v: lambda x: x["fin"] == "INCLUIR" and x[kk] == v)(k_, v))
             for v, lab in [("central", "Central (es el tema principal)"), ("secundaria", "Secundaria (aparece, pero no es el foco)"),
                            ("contexto", "Contexto (solo es el escenario)"), ("ninguna", "Ninguna (puede tratar de otro tema)")]]
    r = tabla(r, f"¿Qué tanto trata {larga}? (los que entran, según la IA)", filas,
              "Tierras solo se evaluó en la hoja Tierras." if k_ == "tie" else None, solo="agrario" if k_ == "tie" else None)
    r += 2

put(r, 1, "Cómo se hizo", f_sec)
for t in ["Modelo de IA local (gemma4:31b-it-qat). Una lectura por documento con título, resumen y unos 10.000 caracteres del PDF.",
          "Paso 1: criterio de Natalia/Daniela — entra si hay relación directa o indirecta clara que pueda aportar reflexiones; "
          "sale si no hay relación. Paso 2, solo para los dudosos: utilidad de 1 a 5 para el chat; entra con 4 o más.",
          "Memoria y participación se evaluaron solo con esos dos temas (tierras ya se había descartado para ellos); "
          "los agrarios, con los tres temas.",
          f"La corrida tomó unas {str(round(sum(x['seg'] for v in datos.values() for x in v) / 3600, 1)).replace('.', ',')} horas en el Nodo 10."]:
    r += 1; put(r, 1, t)

# ------------------------------------------------------------------ Cómo leer
cl = wb.create_sheet("Cómo leer", 0)
cl.column_dimensions["A"].width = 30; cl.column_dimensions["B"].width = 95; cl.column_dimensions["C"].width = 40


def cput(r, c, v, font=f_norm, border=None):
    cell = cl.cell(row=r, column=c, value=v); cell.font, cell.alignment = font, wrap_top
    if border: cell.border = border
    return cell


cput(1, 1, "Cómo leer este archivo", f_title)
cput(2, 1, "Este archivo trae los documentos de 2011-2021 que en la primera clasificación quedaron POSIBLE, ahora decididos "
           "con un extracto del documento, en dos hojas: Memoria y participación (repositorio, evaluados por memoria histórica "
           "y participación política) y Tierras (documentos de reforma agraria, evaluados con los tres temas).")
cl.merge_cells("A2:C2"); cl.row_dimensions[2].height = 30
r = 4
cput(r, 1, "Las decisiones", f_sec); r += 1
for j, t in enumerate(["Decisión", "Qué significa", ""], 1): cput(r, j, t, f_bold, b_bottom)
for x, y in [("INCLUIR", "Entra al chat."), ("EXCLUIR", "No entra. Están al final de cada hoja.")]:
    r += 1; cput(r, 1, x, f_bold); cput(r, 2, y)
r += 2
cput(r, 1, "Las columnas", f_sec); r += 1
for j, t in enumerate(["Columna", "Qué es", "Valores posibles"], 1): cput(r, j, t, f_bold, b_bottom)
NIVELES = "Central, Secundaria, Contexto o Ninguna (puede tratar de otro tema)"
for x, y, z in [
    ("N.º", "Número de fila dentro de cada hoja.", ""),
    ("Título", "Título del documento.", ""),
    ("Decisión final", f"La que cuenta para el chat: la de {HUM} si lo revisaron a mano; si no, la de la IA.", "INCLUIR o EXCLUIR"),
    ("Quién decide", "De quién es la decisión final (solo en Memoria y participación; en Tierras decidió la IA en todos).", f"{HUM} o IA"),
    ("Tierras / Memoria histórica / Participación política", "Qué tanto trata cada tema (Tierras solo en la hoja Tierras).", NIVELES),
    ("Conflicto/paz", "Si se relaciona con el conflicto armado o la paz. No es requisito para entrar.", "Sí o No"),
    ("Colombia", "Si el documento trata de Colombia.", "Sí, No, No claro o Comparado"),
    ("Autor / Año", "Tal como vienen en el repositorio.", ""),
    ("Qué leyó la IA", "Si tuvo el extracto del PDF o solo título y resumen (PDF escaneado).", ""),
    ("Motivo IA", "La razón que dio la IA, en una o dos frases.", ""),
    ("Evidencia", "Frases del documento en las que se apoyó la IA.", ""),
    ("Decisión revisión", "Para ustedes, si quieren cambiar alguna decisión. Hay lista desplegable.", "INCLUIR o EXCLUIR"),
    ("Comentarios / motivo del cambio", "Para ustedes: por qué la cambian.", ""),
    ("Link", "Enlace al documento en el repositorio.", ""),
    ("Resumen", "Resumen del repositorio. Haga clic en la celda para leerlo completo.", "")]:
    r += 1; cput(r, 1, x, f_bold); cput(r, 2, y); cput(r, 3, z)
    cl.row_dimensions[r].height = 30 if (len(y) > 90 or len(z) > 40) else 16
r += 2
cput(r, 1, "Cómo revisar", f_sec)
for t in ["Dentro de cada hoja el orden es: primero los que entran y después los que no entran.",
          "Si están de acuerdo, basta dejar vacía la columna Decisión revisión."]:
    r += 1; cput(r, 1, t); cl.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)

wb.save(a.salida)
print(f"Excel guardado: {a.salida} | " + " | ".join(f"{h}: {n_h[k]} (INCLUIR {inc[k]})" for k, h, *_ in CONJ))
