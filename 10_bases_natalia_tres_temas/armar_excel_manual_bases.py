"""
Excel temporal para Natalia/Daniela: solo los documentos de las bases externas que entran
y que NO se pudieron bajar solos (a mano). Por ahora solo los que tienen link (los sin link van en una segunda entrega).
Entrada: datos/filtro_bases_externas.csv y datos/resultados_descarga_bases.csv
Salida:  datos/Descarga_manual_bases_externas.xlsx
"""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

AQUI = Path(__file__).resolve().parent
D = AQUI / "datos"
# Links corregidos a mano (el de la base tenía un error o hay copia en el repositorio UNAL)
LINK_CORREGIDO = {
    455: "https://repositorio.unal.edu.co/handle/unal/20839",
    570: "https://derecho.bogota.unal.edu.co/fileadmin/user_upload/Semilleros_en_construccion_2017_V.Final.pdf",
    625: "https://derecho.bogota.unal.edu.co/fileadmin/user_upload/Listado_semilleros_2018-2019__final.pdf",
}

f = pd.read_csv(D / "filtro_bases_externas.csv")
r = pd.read_csv(D / "resultados_descarga_bases.csv")
bajados = set(r.loc[r.estado.isin(["ok", "ya_estaba"]), "n"])
entra = f[(f.Final == "QUEDA") & (f["Decisión final"] == "INCLUIR") & ~f["N.º"].isin(bajados)].copy()
entra["Link"] = entra.apply(lambda x: LINK_CORREGIDO.get(x["N.º"], x["Link"]), axis=1).fillna("")
entra["Año"] = entra["Año"].map(lambda a: "" if pd.isna(a) else int(a))
entra["Autor"] = entra["Autor"].fillna("")
con = entra[entra.Link != ""].sort_values("N.º")
sin = entra[entra.Link == ""].sort_values("N.º")

wb = Workbook()
ws = wb.active
ws.title = "Cómo usar"
texto = [
    "Documentos de las bases externas (Red Paz, Legado 1 y Legado 2) para descargar a mano",
    "",
    "Estos documentos ya pasaron el filtro de temas y entran al chat, pero no se pudieron descargar de forma automática.",
    "Los que sí se pudieron bajar solos no aparecen aquí.",
    "",
    "Hoja \"Con link\": abrir el link y descargar el PDF.",
    "",
    "Por favor guarden cada PDF con el N.º como nombre (por ejemplo, el N.º 12 se guarda como 0012.pdf).",
    "En \"¿Lo conseguí?\" marquen Sí o No, y en Comentarios cualquier nota (por ejemplo, si solo está impreso o en otro sitio).",
]
for i, t in enumerate(texto, 1):
    ws.cell(i, 1, t).font = Font(bold=(i == 1), size=12 if i == 1 else 11)
ws.column_dimensions["A"].width = 120

cols = ["N.º", "Título", "Autor", "Año", "Link", "¿Lo conseguí?", "Comentarios"]
anchos = [7, 70, 30, 7, 60, 14, 40]
for nombre, df in [("Con link", con)]:  # "Sin link" queda para una segunda entrega
    h = wb.create_sheet(nombre)
    usar = cols if nombre == "Con link" else [c for c in cols if c != "Link"]
    for j, c in enumerate(usar, 1):
        h.cell(1, j, c).font = Font(bold=True)
        h.column_dimensions[h.cell(1, j).column_letter].width = anchos[cols.index(c)]
    dv = DataValidation(type="list", formula1='"Sí,No"', allow_blank=True)
    h.add_data_validation(dv)
    for i, (_, x) in enumerate(df.iterrows(), 2):
        vals = {"N.º": x["N.º"], "Título": x["Título"], "Autor": x["Autor"], "Año": x["Año"],
                "Link": x["Link"], "¿Lo conseguí?": "", "Comentarios": ""}
        for j, c in enumerate(usar, 1):
            cel = h.cell(i, j, vals[c])
            cel.alignment = Alignment(wrap_text=c in ("Título", "Autor"), vertical="top")
            if c == "Link" and vals[c]:
                cel.hyperlink = vals[c].split("\n")[0]
        dv.add(h.cell(i, usar.index("¿Lo conseguí?") + 1))
    h.freeze_panes = "A2"
wb.save(D / "Descarga_manual_bases_externas.xlsx")
print(f"Con link: {len(con)} | Sin link: {len(sin)} | Total: {len(entra)}")
