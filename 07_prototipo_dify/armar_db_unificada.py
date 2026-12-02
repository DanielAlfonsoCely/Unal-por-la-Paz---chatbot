"""
DB unificada del corpus del chatbot: TODOS los documentos que están en la base de Dify del repositorio
("Prototipo paz INCLUIR 2011-2021"), en el mismo formato de las DB de armar_db.py (columnas del reporte de
objetos de DSpace, reordenadas y renombradas, sin columnas de la IA) + una columna "Fuente".

Entran:
  Repositorio UNAL  DB_prototipo_INCLUIR (agrarios), DB_ampliacion_INCLUIR (memoria y participación),
                    DB_ampliacion_POSIBLE_FINAL y DB_agrario_POSIBLE_FINAL (POSIBLE revisados con el texto)
  Bases externas    lo que quedó "completo" en 10_bases_natalia_tres_temas/datos/estado_subida_bases.csv,
                    con sus datos de filtro_bases_externas.csv. Fuente = Red Paz / Legado 1 / Legado 2
                    (o "Legado 1; Legado 2" si viene en ambas). Las bases externas no traen director, sede,
                    facultad, programa, Dewey, temas ni resumen: quedan vacíos. Tipo = el de la base original.
                    Mismas correcciones a mano que en Dify (229 año 2011, 591 "Autor no confirmado").
Los 193 de descarga a mano entran solos cuando se suban (volver a correr este script).

Uso (desde 07_prototipo_dify):  python armar_db_unificada.py
Salida: ../entregables/DB_corpus_chatbot_paz.xlsx
"""
import os
import sys

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, Side

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
AMP = os.path.join(RAIZ, "08_ampliacion_memoria_participacion", "datos")
BE = os.path.join(RAIZ, "10_bases_natalia_tres_temas")
sys.path.insert(0, BE)
import subir_bases_externas as sbe  # noqa: E402  (coleccion, anio, ANIO_MANUAL, AUTOR_MANUAL)

DBS = [os.path.join(AQUI, "datos", "DB_prototipo_INCLUIR_2011-2021.xlsx"),
       os.path.join(AMP, "DB_ampliacion_INCLUIR_2011-2021.xlsx"),
       os.path.join(AMP, "DB_ampliacion_POSIBLE_FINAL_2011-2021.xlsx"),
       os.path.join(AQUI, "datos", "DB_agrario_POSIBLE_FINAL_2011-2021.xlsx")]
ESTADO_BE = os.path.join(BE, "datos", "estado_subida_bases.csv")
FILTRO_BE = os.path.join(BE, "datos", "filtro_bases_externas.csv")
SALIDA = os.path.join(RAIZ, "entregables", "DB_corpus_chatbot_paz.xlsx")

W = {"ID": 12, "Fuente": 16, "Título": 50, "Autor": 30, "Director": 28, "Año": 7, "Tipo": 22, "Nivel": 13,
     "Categoría": 20, "Sede": 16, "Facultad": 28, "Colección": 30, "Programa": 32, "Institución": 28,
     "Área curricular": 22, "Línea de investigación": 25, "Grupo de investigación": 25, "Dewey": 32, "Temas": 35,
     "Link repositorio": 42, "Link biblioteca digital (antiguo)": 32, "Fecha de publicación al repositorio": 20,
     "Resumen": 90}


def repositorio():
    partes = [pd.read_excel(f, dtype=str).fillna("") for f in DBS]
    r = pd.concat(partes, ignore_index=True)
    assert r["ID"].is_unique, "IDs repetidos entre las DB del repositorio"
    r.insert(1, "Fuente", "Repositorio UNAL")
    r["_orden"] = 0
    return r


def bases_externas(columnas):
    est = pd.read_csv(ESTADO_BE, dtype=str).fillna("").drop_duplicates("archivo", keep="last")
    ids = set(est.loc[est["estado"] == "completo", "id"])
    f = pd.read_csv(FILTRO_BE, dtype=str).fillna("")
    f = f[f["ID"].str.strip().isin(ids)].copy()
    filas = []
    for _, x in f.iterrows():
        n = int(x["N.º"])
        a = sbe.ANIO_MANUAL.get(n, sbe.anio(x["Año"]))
        fila = {c: "" for c in columnas}
        fila.update({"ID": x["ID"].strip(), "Fuente": sbe.coleccion(x["Fuente"]), "Título": x["Título"].strip(),
                     "Autor": sbe.AUTOR_MANUAL.get(n, x["Autor"].strip()), "Año": str(a) if a else "",
                     "Tipo": x["Tipo"].strip(), "Colección": sbe.coleccion(x["Fuente"]),
                     "Link repositorio": x["Link"].strip() or x["handle_repo"].strip(), "_orden": 1})
        filas.append(fila)
    assert len(filas) == len(ids), (len(filas), len(ids))
    return pd.DataFrame(filas)


def main():
    r = repositorio()
    cols = [c for c in r.columns if c != "_orden"]
    b = bases_externas(cols)
    t = pd.concat([r, b], ignore_index=True)
    t["_anio"] = t["Año"].str[:4]
    t = t.sort_values(["_orden", "Fuente", "_anio", "Título"]).drop(columns=["_orden", "_anio"])[cols]

    wb = Workbook()
    ws = wb.active
    ws.title = "Documentos"
    fn, fb = Font(name="Arial", size=10), Font(name="Arial", size=10, bold=True)
    al = Alignment(wrap_text=True, vertical="top")
    for j, h in enumerate(cols, 1):
        c = ws.cell(row=1, column=j, value=h)
        c.font, c.border = fb, Border(bottom=Side(style="thin"))
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[c.column_letter].width = W[h]
    ws.row_dimensions[1].height = 30
    hcol = cols.index("Link repositorio") + 1
    for i, row in enumerate(t.itertuples(index=False), 2):
        for j, v in enumerate(row, 1):
            h = cols[j - 1]
            if v == "":
                v = None
            elif h == "ID" and str(v).isdigit():
                v = int(v)
            c = ws.cell(row=i, column=j, value=v)
            c.font, c.alignment = fn, al
        h = ws.cell(row=i, column=hcol)
        if h.value and str(h.value).startswith("http"):
            h.hyperlink = h.value
        ws.row_dimensions[i].height = 60
    ws.freeze_panes = "C2"
    wb.save(SALIDA)
    print(f"{len(t)} documentos -> {SALIDA}")
    print(t["Fuente"].value_counts().to_string())


if __name__ == "__main__":
    main()
