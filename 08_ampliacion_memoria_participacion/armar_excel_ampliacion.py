"""
Excel de revisión para Natalia y Daniela (2011-2021). Mismo formato que el de reforma agraria
(Revision_clasificacion_IA_V_2.0.xlsx): Cómo leer, Resumen, hojas de datos con las mismas columnas y REVISAR aparte.
Arial 10, sin filtros, lista desplegable en "Decisión revisión", Link penúltimo y Resumen al final.

Las hojas de datos se separan por fuente (Repositorio UNAL / Bases de Natalia). Se puede armar con una sola fuente.
Si la clasificación trae la categoría Tierras (prompt de tres temas, 10_bases_natalia_tres_temas), aparece su
columna y sus tablas; si no (prompt mem-pol de la ampliación), solo Memoria y Participación.

Uso:
    # repositorio (ampliación), desde 08_ampliacion_memoria_participacion/datos
    python ../armar_excel_ampliacion.py --repo entrada_repo.csv mempol_repo_g31.jsonl
    # bases de Natalia con tres temas, desde 10_bases_natalia_tres_temas/datos
    python ../../08_ampliacion_memoria_participacion/armar_excel_ampliacion.py \
        --bases ../../08_ampliacion_memoria_participacion/datos/entrada_bases.csv tres_bases_g31.jsonl \
        --salida Revision_bases_Natalia_tres_temas.xlsx

Se puede correr aunque alguna clasificación no haya terminado: sale con lo que haya y el Resumen dice cuántos faltan.
"""
import argparse, json
from collections import Counter
import pandas as pd
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.worksheet.datavalidation import DataValidation

ap = argparse.ArgumentParser()
ap.add_argument("--repo", nargs=2, metavar=("ENTRADA", "JSONL"), default=None)
ap.add_argument("--bases", nargs=2, metavar=("ENTRADA", "JSONL"), default=None)
ap.add_argument("--salida", default="Revision_ampliacion_memoria_participacion.xlsx")
args = ap.parse_args()
if not (args.repo or args.bases):
    ap.error("hace falta --repo, --bases o los dos")

REPO, BASES = "Repositorio UNAL", "Bases de Natalia"


def cargar(entrada, jsonl, grupo):
    df = pd.read_csv(entrada, dtype=str, encoding="utf-8-sig").fillna("")
    if "Observaciones" not in df:
        df["Observaciones"] = ""
    res = {}
    for l in open(jsonl, encoding="utf-8"):
        if l.strip():
            r = json.loads(l); res[r["id"]] = r
    filas, pendientes = [], 0
    for _, d in df.iterrows():
        r = res.get(d["ID"])
        if r is None:
            pendientes += 1; continue
        filas.append({"grupo": grupo, "id": d["ID"], "tit": d["Título"], "fuente": d["Fuente"], "autor": d["Autor"],
                      "anio": d["Año"].removesuffix(".0"), "obs": d["Observaciones"], "link": d["Link"],
                      "res": d["Resumen"].strip(),
                      "dec": r["decision_final"], "tie": r.get("dimension_tierras"), "mem": r.get("dimension_memoria"),
                      "par": r.get("dimension_participacion"), "cp": r.get("vinculo_conflicto_paz"),
                      "col": r.get("colombia"), "mot": r.get("motivo") or "",
                      "ev": "\n".join(r.get("evidencia") or [])})
    return filas, len(df), pendientes


filas, totales, pend = [], {}, {}
for grupo, par in [(REPO, args.repo), (BASES, args.bases)]:
    if par:
        f, totales[grupo], pend[grupo] = cargar(*par, grupo); filas += f
d = pd.DataFrame(filas)
GR = list(totales)
TIE = d["tie"].notna().any()                       # ¿la clasificación trae Tierras?

# categorías presentes: (clave en d, nombre corto, nombre largo, descripción para Cómo leer)
CATS = ([("tie", "Tierras", "Tierras y cuestión agraria",
          "Qué tanto trata la tierra y lo rural como asunto social (tenencia, despojo, restitución, campesinado, reforma agraria…).")]
        if TIE else []) + [
    ("mem", "Memoria histórica", "Memoria histórica y colectiva",
     "Qué tanto trata la memoria histórica y colectiva (víctimas, relatos, archivos, conmemoración, reparación simbólica…)."),
    ("par", "Participación política", "Participación política",
     "Qué tanto trata la participación política (partidos, elecciones, movimientos sociales, ciudadanía, incidencia…)."),
]
NOMBRES_CATS = ", ".join(c[2] for c in CATS[:-1]) + " y " + CATS[-1][2]

F = "Arial"
f_norm, f_bold = Font(name=F, size=10), Font(name=F, size=10, bold=True)
f_title, f_sec = Font(name=F, size=14, bold=True), Font(name=F, size=11, bold=True)
b_bottom = Border(bottom=Side(style="thin", color="000000"))
wrap_top = Alignment(wrap_text=True, vertical="top")

NIV = {"central": "Central", "secundaria": "Secundaria", "contexto": "Contexto", "ninguna": "Ninguna"}
COLV = {"si": "Sí", "no": "No", "no_claro": "No claro", "comparado": "Comparado"}
ORD_DEC = {"INCLUIR": 0, "POSIBLE": 1, "EXCLUIR": 2, "REVISAR": 3}
ORD_NIV = {"central": 0, "secundaria": 1, "contexto": 2, "ninguna": 3}


def limpio(v):
    if v is None or (isinstance(v, float) and pd.isna(v)) or v == "":
        return None
    return ILLEGAL_CHARACTERS_RE.sub("", str(v)) if isinstance(v, str) else v


def mil(n):
    return f"{n:,}".replace(",", ".")


def cabecera(ws, cols):
    for j, (h, w) in enumerate(cols, 1):
        c = ws.cell(row=1, column=j, value=h)
        c.font, c.border = f_bold, b_bottom
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[c.column_letter].width = w
    ws.row_dimensions[1].height = 30


def desplegable(ws, col_idx, n):
    if n:
        letra = ws.cell(row=1, column=col_idx).column_letter
        dv = DataValidation(type="list", formula1='"INCLUIR,POSIBLE,EXCLUIR"', allow_blank=True)
        dv.add(f"{letra}2:{letra}{n + 1}")
        ws.add_data_validation(dv)


wb = Workbook()

# ------------------------------------------------------------------ Hojas de datos
COLS = ([("N.º", 6), ("Título", 45), ("Decisión IA", 12)] + [(c[1], 12) for c in CATS]
        + [("Conflicto/paz", 11), ("Colombia", 11), ("Fuente", 16), ("Autor", 22), ("Año", 7), ("Observaciones", 22),
           ("Motivo IA", 50), ("Evidencia", 50), ("Decisión revisión", 14), ("Comentarios / motivo del cambio", 35),
           ("Link", 38), ("Resumen", 90)])
NOMBRES_COLS = [c[0] for c in COLS]
C_DEC, C_LINK = NOMBRES_COLS.index("Decisión revisión") + 1, NOMBRES_COLS.index("Link") + 1


def hoja_datos(nombre, grupo):
    ws = wb.create_sheet(nombre)
    cabecera(ws, COLS)
    x = d[(d.grupo == grupo) & d.dec.isin(["INCLUIR", "POSIBLE", "EXCLUIR"])].copy()
    x["o1"] = x.dec.map(ORD_DEC)
    x["o2"] = [min(ORD_NIV.get(r[c[0]], 9) for c in CATS) for _, r in x.iterrows()]
    x = x.sort_values(["o1", "o2", "tit"])
    n = 0
    for _, r in x.iterrows():
        n += 1
        vals = ([n, r.tit, r.dec] + [NIV.get(r[c[0]]) for c in CATS]
                + ["Sí" if r.cp else "No", COLV.get(r.col, r.col), r.fuente, r.autor, r.anio, r.obs, r.mot, r.ev,
                   None, None, r.link, r.res])
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=n + 1, column=j, value=limpio(v))
            c.font, c.alignment = f_norm, wrap_top
        link = ws.cell(row=n + 1, column=C_LINK)
        if link.value:
            link.hyperlink = link.value
        ws.row_dimensions[n + 1].height = 78
    ws.freeze_panes = "C2"
    desplegable(ws, C_DEC, n)
    return n


def hoja_revisar():
    ws = wb.create_sheet("REVISAR")
    cols = [("N.º", 6), ("Título", 60), ("Fuente", 16), ("Motivo", 38), ("Decisión revisión", 14),
            ("Comentarios / motivo del cambio", 35), ("Link", 38), ("Resumen", 60)]
    cabecera(ws, cols)
    x = d[d.dec == "REVISAR"].sort_values(["grupo", "tit"])
    n = 0
    for _, r in x.iterrows():
        n += 1
        motivo = "Sin resumen" if not r.res else "Texto de menos de 100 caracteres"
        for j, v in enumerate([n, r.tit, r.fuente, motivo, None, None, r.link, r.res], 1):
            c = ws.cell(row=n + 1, column=j, value=limpio(v))
            c.font, c.alignment = f_norm, wrap_top
        link = ws.cell(row=n + 1, column=7)
        if link.value:
            link.hyperlink = link.value
        ws.row_dimensions[n + 1].height = 45
    ws.freeze_panes = "C2"
    desplegable(ws, 5, n)
    return n


n_hojas = {g: hoja_datos(g, g) for g in GR}
HAY_REVISAR = bool((d.dec == "REVISAR").any())
n_rev = hoja_revisar() if HAY_REVISAR else 0
HOJAS_DATOS = " y ".join(GR)

# ------------------------------------------------------------------ Resumen
rs = wb.active
rs.title = "Resumen"
rs.column_dimensions["A"].width = 58
for L in "BCDEFGH":
    rs.column_dimensions[L].width = 15


def put(r, c, v, font=f_norm, fmt=None, border=None, align=None):
    cell = rs.cell(row=r, column=c, value=v)
    cell.font = font
    if fmt: cell.number_format = fmt
    if border: cell.border = border
    if align: cell.alignment = align
    return cell


def header(r, labels):
    for j, h in enumerate(labels, 1):
        put(r, j, h, f_bold, border=b_bottom,
            align=Alignment(wrap_text=True, horizontal="left" if j == 1 else "center"))
    rs.row_dimensions[r].height = 30


def cnt(m):
    return int(m.sum())


_n_sec = [0]


def sec(r, titulo):
    _n_sec[0] += 1
    put(r, 1, f"{_n_sec[0]}. {titulo}", f_sec)


ip = d[d.dec.isin(["INCLUIR", "POSIBLE"])]
faltan = sum(pend.values())

put(1, 1, f"Resumen de la clasificación con IA — {NOMBRES_CATS} (2011-2021)", f_title)
partes = []
if REPO in GR:
    partes.append(f"{mil(totales[REPO])} del repositorio institucional (todo lo que es texto, sin filtro Dewey y sin "
                  "los que ya entraron por reforma agraria)")
if BASES in GR:
    partes.append(f"{mil(totales[BASES])} de las bases de Natalia (Red Paz, Legado 1 y Legado 2) que no están en el "
                  "repositorio")
desc = (f"{mil(sum(totales.values()))} documentos de 2011-2021: " + " y ".join(partes) + ". "
        "La IA leyó el título y el resumen de cada documento"
        + (" (en las bases: título, síntesis, temas y eje temático)" if BASES in GR else "") + ". "
        + ("Las hojas " if len(GR) > 1 else "La hoja ") + HOJAS_DATOS
        + (" traen" if len(GR) > 1 else " trae") + " los documentos clasificados (INCLUIR, POSIBLE y EXCLUIR)"
        + ("; los que no tienen resumen están en la hoja REVISAR." if HAY_REVISAR else ".")
        + (" Las bases de Natalia se envían aparte." if BASES not in GR else "")
        + (" El repositorio se envía aparte." if REPO not in GR else ""))
if faltan:
    desc += f" OJO: faltan {mil(faltan)} documentos por clasificar; este archivo es parcial."
put(2, 1, desc, align=Alignment(wrap_text=True, vertical="top"))
rs.merge_cells("A2:H2")
rs.row_dimensions[2].height = 56

# Totales
r = 4
sec(r, "¿Cuántos documentos quedaron en cada grupo?")
r += 1
header(r, ["Grupo", "INCLUIR", "POSIBLE", "EXCLUIR", "REVISAR", "Total", "INCLUIR + POSIBLE", "% INCLUIR + POSIBLE"])
r_all = r + 1
filas_gr = {g: r_all + 1 + i for i, g in enumerate(GR)}
for g, rr in filas_gr.items():
    put(rr, 1, g)
    for j, dec in enumerate(["INCLUIR", "POSIBLE", "EXCLUIR", "REVISAR"], 2):
        put(rr, j, cnt((d.grupo == g) & (d.dec == dec)), fmt="#,##0")
put(r_all, 1, "Total", f_bold)
for j in range(2, 6):
    L = rs.cell(row=1, column=j).column_letter
    put(r_all, j, "=" + "+".join(f"{L}{rr}" for rr in filas_gr.values()), f_bold, "#,##0")
for rr in [r_all] + list(filas_gr.values()):
    fb = f_bold if rr == r_all else f_norm
    put(rr, 6, f"=SUM(B{rr}:E{rr})", fb, "#,##0")
    put(rr, 7, f"=B{rr}+C{rr}", fb, "#,##0")
    put(rr, 8, f"=G{rr}/F{rr}", fb, "0.0%")
r = max(filas_gr.values())
if faltan:
    r += 1
    put(r, 1, "Faltan por clasificar: " + ", ".join(f"{g} {mil(pend[g])}" for g in GR if pend[g]))

# REVISAR
if HAY_REVISAR:
    r += 2
    sec(r, "Documentos en REVISAR (la IA no los clasificó)")
    r += 1
    header(r, ["Motivo", "Documentos"])
    rev = d[d.dec == "REVISAR"]
    r0 = r + 1
    for lab, m in [("Sin resumen (campo vacío)", rev.res == ""),
                   ("Texto de menos de 100 caracteres (resumen corto o solo palabras clave)", rev.res != "")]:
        r += 1
        put(r, 1, lab); put(r, 2, cnt(m), fmt="#,##0")
    r += 1
    put(r, 1, "Total REVISAR", f_bold); put(r, 2, f"=SUM(B{r0}:B{r - 1})", f_bold, "#,##0")
    r += 1
    put(r, 1, "Sin resumen la IA no puede decidir con seguridad, por eso van a revisión humana (se ven por el título).")

# Dimensiones por categoría
COMB = [(dec, g) for g in GR for dec in ("INCLUIR", "POSIBLE")]


def etiqueta(dec, g):
    return dec if len(GR) == 1 else f"{dec} {'repositorio' if g == REPO else 'bases'}"


def tabla_dim(r, titulo, campo):
    sec(r, titulo)
    r += 1
    header(r, ["Qué tanto trata el tema"] + [etiqueta(dec, g) for dec, g in COMB] + ["Total"])
    r0 = r + 1
    for k, lab in [("central", "Central (es el tema principal)"), ("secundaria", "Secundaria (aparece, pero no es el foco)"),
                   ("contexto", "Contexto (solo es el escenario)"), ("ninguna", "Ninguna")]:
        r += 1
        put(r, 1, lab)
        for j, (dec, g) in enumerate(COMB, 2):
            put(r, j, cnt((d.dec == dec) & (d.grupo == g) & (d[campo] == k)), fmt="#,##0")
        L = rs.cell(row=1, column=len(COMB) + 1).column_letter
        put(r, len(COMB) + 2, f"=SUM(B{r}:{L}{r})", fmt="#,##0")
    r += 1
    put(r, 1, "Total", f_bold)
    for j in range(2, len(COMB) + 3):
        L = rs.cell(row=1, column=j).column_letter
        put(r, j, f"=SUM({L}{r0}:{L}{r - 1})", f_bold, "#,##0")
    return r


for clave, _, largo, _ in CATS:
    r += 2
    r = tabla_dim(r, f"¿Qué tanto trata {largo}? (según la IA)", clave)


def tabla_cat(r, titulo, valores):
    sec(r, titulo)
    r += 1
    header(r, ["Valor"] + GR + (["Total"] if len(GR) > 1 else []))
    for lab, m in valores:
        r += 1
        put(r, 1, lab)
        for j, g in enumerate(GR, 2):
            put(r, j, cnt(m & (ip.grupo == g)), fmt="#,##0")
        if len(GR) > 1:
            L = rs.cell(row=1, column=len(GR) + 1).column_letter
            put(r, len(GR) + 2, f"=SUM(B{r}:{L}{r})", fmt="#,##0")
    return r


def tiene(s):
    return s.isin(["central", "secundaria"])


marcadas = sum(tiene(ip[c[0]]).astype(int) for c in CATS)
valores = [(f"Solo {c[2]}", tiene(ip[c[0]]) & (marcadas == 1)) for c in CATS]
valores += [("Dos o más categorías", marcadas >= 2) if len(CATS) > 2 else ("Las dos", marcadas == 2),
            ("Ninguna marcada (solo como contexto o red de términos)", marcadas == 0)]
r += 2
r = tabla_cat(r, "¿En cuál categoría cae? (INCLUIR y POSIBLE)", valores)
r += 1
put(r, 1, "Cuenta una categoría si la IA la marcó como central o secundaria.")
if len(CATS) > 2:
    for (k1, _, n1, _), (k2, _, n2, _) in [(CATS[0], CATS[1]), (CATS[0], CATS[2]), (CATS[1], CATS[2])]:
        r += 1
        put(r, 1, f"  De esos, {n1} + {n2}: " + ", ".join(
            f"{g} {mil(cnt(tiene(ip[k1]) & tiene(ip[k2]) & (ip.grupo == g)))}" for g in GR))
r += 2
r = tabla_cat(r, "¿El documento trata de Colombia? (INCLUIR y POSIBLE)",
              [(lab, ip.col == k) for k, lab in [("si", "Sí"), ("comparado", "Comparado (Colombia y otros países)"),
                                                ("no_claro", "No claro"), ("no", "No")]])
r += 2
r = tabla_cat(r, "¿Se relaciona con conflicto o paz? (INCLUIR y POSIBLE)",
              [("Sí", ip.cp == True), ("No", ip.cp != True)])  # noqa: E712
r += 1
put(r, 1, "No es requisito para entrar. Es solo un dato descriptivo.")

# Bases de Natalia
if BASES in GR:
    b = d[d.grupo == BASES]
    r += 2
    sec(r, "Bases de Natalia: resultado por base")
    r += 1
    header(r, ["Base", "INCLUIR", "POSIBLE", "EXCLUIR", "Total"])
    for base in ["Red Paz", "Legado 1", "Legado 2"]:
        m = b.fuente.str.contains(base, regex=False)
        if not m.any():
            continue
        r += 1
        put(r, 1, base)
        for j, dec in enumerate(["INCLUIR", "POSIBLE", "EXCLUIR"], 2):
            put(r, j, cnt(m & (b.dec == dec)), fmt="#,##0")
        put(r, 5, f"=SUM(B{r}:D{r})", fmt="#,##0")
    r += 1
    put(r, 1, "Un documento repetido entre bases cuenta en cada una (en las hojas aparece una sola vez).")
    r += 2
    sec(r, "Bases de Natalia: observaciones")
    r += 1
    header(r, ["Observación", "INCLUIR", "POSIBLE", "EXCLUIR", "Total"])
    for o, lab in [("Sin enlace", "Sin enlace (no se sabe aún dónde está el documento)"),
                   ("Sin año", "Sin año en la base (pueden ser de fuera de 2011-2021)"),
                   ("Tipo no académico", "Tipo no académico (asignatura, evento, convocatoria, obra…)"),
                   ("Posible duplicado", "Posible duplicado de un documento del repositorio")]:
        m = b.obs.str.contains(o, regex=False)
        r += 1
        put(r, 1, lab)
        for j, dec in enumerate(["INCLUIR", "POSIBLE", "EXCLUIR"], 2):
            put(r, j, cnt(m & (b.dec == dec)), fmt="#,##0")
        put(r, 5, f"=SUM(B{r}:D{r})", fmt="#,##0")
    r += 1
    put(r, 1, "Son avisos para la revisión, no descartes. Un documento puede tener varias observaciones.")

# Nota metodológica
r += 2
put(r, 1, "Cómo se hizo", f_sec)
notas = [f"Modelo de IA local (gemma4:31b-it-qat), una sola lectura por documento, evaluando a la vez {NOMBRES_CATS}."]
if REPO in GR:
    notas += ["En el repositorio la IA leyó título, resumen y palabras clave. Clasificarlo tomó unas 17 horas.",
              "Los INCLUIR y POSIBLE de reforma agraria de 2011-2021 no se volvieron a clasificar: ya están en el corpus."]
if BASES in GR:
    notas += ["En las bases la IA leyó lo que hay en cada una: título, síntesis o resumen, temas y eje temático. "
              "Ningún documento de las bases quedó sin clasificar."]
if TIE:
    notas += ["Tierras usa los mismos criterios de la clasificación de reforma agraria; Memoria y Participación, "
              "los del correo del 23 de noviembre."]
for t in notas:
    r += 1
    put(r, 1, t)

# ------------------------------------------------------------------ Cómo leer (primera hoja, como en la versión 2.0)
cl = wb.create_sheet("Cómo leer", 0)
cl.column_dimensions["A"].width = 30
cl.column_dimensions["B"].width = 95
cl.column_dimensions["C"].width = 40


def cput(r, c, v, font=f_norm, border=None):
    cell = cl.cell(row=r, column=c, value=v)
    cell.font, cell.alignment = font, wrap_top
    if border: cell.border = border
    return cell


n_hojas_txt = len(GR) + (1 if HAY_REVISAR else 0)
hojas_txt = (("en dos hojas: " if n_hojas_txt == 2 else "en tres hojas: " if n_hojas_txt == 3 else "en una hoja: ")
             + HOJAS_DATOS + (" (mismas columnas)" if len(GR) > 1 else "")
             + (" y REVISAR (los documentos sin resumen, que la IA no pudo clasificar)" if HAY_REVISAR else ""))
cput(1, 1, "Cómo leer este archivo", f_title)
cput(2, 1, f"Este archivo trae los documentos de 2011-2021 clasificados por la IA para las categorías {NOMBRES_CATS}, "
           f"{hojas_txt}."
           + (" Las bases de Natalia (Red Paz, Legado 1 y Legado 2) se envían aparte." if BASES not in GR else "")
           + (" El repositorio se envía aparte." if REPO not in GR else ""))
cl.merge_cells("A2:C2")
cl.row_dimensions[2].height = 30

r = 4
cput(r, 1, "Las decisiones de la IA", f_sec)
r += 1
for j, h in enumerate(["Decisión", "Qué significa", ""], 1):
    cput(r, j, h, f_bold, b_bottom)
dec_txt = [
    ("INCLUIR", f"Alguna de las categorías ({NOMBRES_CATS}) es el tema central del documento o una parte sustantiva de él."),
    ("POSIBLE", "La relación es plausible pero el texto no permite confirmarla, o la categoría es secundaria o solo contexto. Ante la duda, la IA marca POSIBLE y nunca EXCLUIR."),
    ("EXCLUIR", "No tiene que ver con ninguna de las categorías. Están al final de cada hoja, por si quieren revisarlos."),
]
if HAY_REVISAR:
    dec_txt.append(("REVISAR", "No tiene resumen o el texto es muy corto (menos de 100 caracteres), así que la IA no lo clasificó. Están en su propia hoja; se decide mirando el título o abriendo el documento."))
for a, b_ in dec_txt:
    r += 1
    cput(r, 1, a, f_bold); cput(r, 2, b_)
    cl.row_dimensions[r].height = 30

r += 2
cput(r, 1, "Las columnas", f_sec)
r += 1
for j, h in enumerate(["Columna", "Qué es", "Valores posibles"], 1):
    cput(r, j, h, f_bold, b_bottom)
NIVELES_TXT = "Central (es el tema principal), Secundaria (aparece, pero no es el foco), Contexto (solo es el escenario), Ninguna"
filas_cols = ([("N.º", "Número de fila dentro de cada hoja.", ""),
               ("Título", "Título del documento.", ""),
               ("Decisión IA", "Lo que decidió la IA.", "INCLUIR, POSIBLE o EXCLUIR")]
              + [(c[1], c[3], NIVELES_TXT) for c in CATS]
              + [("Conflicto/paz", "Si el documento se relaciona con el conflicto armado o la construcción de paz. No es requisito para entrar.", "Sí o No"),
                 ("Colombia", "Si el documento trata de Colombia.", "Sí, No, No claro o Comparado (Colombia y otros países)"),
                 ("Fuente", "De dónde viene el documento. Si está en varias, aparecen todas separadas por punto y coma.", "Repositorio UNAL, Red Paz, Legado 1, Legado 2"),
                 ("Autor / Año", "Autor y año, tal como vienen en la fuente. Sirven para buscar los documentos que no tienen link.", ""),
                 ("Observaciones", "Avisos sobre los documentos de las bases. No son descartes.", "Sin enlace, Sin año, Tipo no académico, Posible duplicado"),
                 ("Motivo IA", "La razón que dio la IA para su decisión, en una o dos frases.", ""),
                 ("Evidencia", "Frases tomadas del título o del resumen en las que se apoyó la IA. Sirven para verificar la decisión sin leer todo.", ""),
                 ("Decisión revisión", "Para ustedes: su decisión final. Hay una lista desplegable.", "INCLUIR, POSIBLE o EXCLUIR"),
                 ("Comentarios / motivo del cambio", "Para ustedes: cualquier comentario. Si cambian la decisión de la IA, anoten aquí por qué.", ""),
                 ("Link", "Enlace al documento (repositorio u otro sitio). Vacío si la base no lo trae.", ""),
                 ("Resumen", "Lo que leyó la IA: el resumen del repositorio o, en las bases, la síntesis con temas y eje temático. Haga clic en la celda para leerlo completo.", "")])
for a, b_, c in filas_cols:
    r += 1
    cput(r, 1, a, f_bold); cput(r, 2, b_); cput(r, 3, c)
    cl.row_dimensions[r].height = 30 if (len(b_) > 90 or len(c) > 40) else 16

r += 2
cput(r, 1, "Cómo revisar", f_sec)
for t in [
    "Dentro de cada hoja el orden es: INCLUIR, POSIBLE y EXCLUIR. Dentro de cada grupo, primero los más cercanos al tema (Central, luego Secundaria, Contexto y Ninguna, según la categoría más fuerte).",
    "La IA solo leyó título y resumen. Si la decisión no convence, se puede abrir el documento con el Link.",
    "Si están de acuerdo con la IA, basta dejar vacía la columna Decisión revisión; si no, escriban la suya.",
]:
    r += 1
    cput(r, 1, t)
    cl.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)

wb.save(args.salida)
print(f"Excel guardado: {args.salida} | " + " | ".join(f"{g}: {n_hojas[g]}" for g in GR)
      + f" | REVISAR: {n_rev}" + (f" | FALTAN {faltan} por clasificar" if faltan else "")
      + f" | categorías: {', '.join(c[1] for c in CATS)}")
print("Decisiones:", dict(Counter(d.dec)))
