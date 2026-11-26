"""
Arma el manifiesto de descarga de los PDFs del prototipo (INCLUIR 2011-2021).

Cruza la DB del prototipo con pesos_archivos.csv (03_medicion_pesos), que ya
trae la URL de descarga, el tamano y el md5 de cada archivo. No consulta la API.

Reglas:
  - Solo se bajan archivos del paquete ORIGINAL con extension .pdf.
  - Nombre destino: "Titulo (anio).pdf". Si un item tiene varios PDF, los
    siguientes llevan " - parte 2", " - parte 3"... Si dos items distintos
    dan el mismo nombre, se agrega " [unal-ID]" para que no se pisen.
  - Items sin PDF quedan en el manifiesto con estado "sin_pdf" (para revisarlos).

Uso (desde la carpeta 07_prototipo_dify):
  python armar_manifiesto.py
Salida: datos/manifiesto_descarga.csv

Otra DB (ej. la ampliación, 26-nov) y consulta a la API para los items que no estan en pesos_archivos.csv
(corre donde haya acceso a bffrepositorio.unal.edu.co, o sea en el Nodo 10):
  python armar_manifiesto.py --db ../08_ampliacion_memoria_participacion/datos/DB_ampliacion_INCLUIR_2011-2021.xlsx \
      --salida ../08_ampliacion_memoria_participacion/datos/manifiesto_ampliacion.csv --api
"""
import argparse
import sys
import os
import re

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(AQUI, "datos", "DB_prototipo_INCLUIR_2011-2021.xlsx")
PESOS = os.path.join(AQUI, "..", "03_medicion_pesos", "datos", "pesos_archivos.csv")
SALIDA = os.path.join(AQUI, "datos", "manifiesto_descarga.csv")
MAX_TITULO = 120


def limpio(texto):
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", str(texto))
    s = re.sub(r"\s+", " ", s).strip(" .")
    return s[:MAX_TITULO].rstrip(" .") or "sin titulo"


def anio(valor):
    m = re.match(r"\s*(\d{4})", str(valor))
    return m.group(1) if m else "s.f."


def consultar_api(handles):
    """URLs de los archivos de items que no se midieron el 5-oct (usa medir() de medir_pesos_total.py)."""
    sys.path.insert(0, os.path.join(AQUI, "..", "03_medicion_pesos"))
    from medir_pesos_total import medir
    filas = []
    for i, h in enumerate(sorted(handles), 1):
        reg, archivos = medir(h)
        filas += [{k: str(v) for k, v in a.items()} for a in archivos]
        if reg.get("estado") != "ok":
            print(f"  {h}: {reg.get('estado')}")
        if i % 10 == 0 or i == len(handles):
            print(f"  API {i}/{len(handles)}")
    return pd.DataFrame(filas, columns=["handle", "bundle", "nombre", "ext", "bytes", "bitstream_uuid", "md5",
                                        "url_descarga"])


def main():
    global DB, SALIDA
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DB)
    ap.add_argument("--salida", default=SALIDA)
    ap.add_argument("--api", action="store_true", help="consulta la API para los items que no estan en pesos_archivos.csv")
    a = ap.parse_args()
    DB, SALIDA = a.db, a.salida
    db = pd.read_excel(DB, dtype=str)
    db["handle"] = "unal/" + db["ID"].str.strip()
    arch = pd.read_csv(PESOS, dtype=str, encoding="utf-8-sig")
    faltan = set(db["handle"]) - set(arch["handle"])
    if faltan and a.api:
        print(f"Consultando la API para {len(faltan)} items que no estan en pesos_archivos.csv...")
        arch = pd.concat([arch, consultar_api(faltan)], ignore_index=True)
    elif faltan:
        print(f"OJO: {len(faltan)} items no estan en pesos_archivos.csv (quedan sin_pdf; usa --api)")
    # PDF y archivos con extension rara (ej. nombre que termina en ".2014" o sin
    # extension): se intentan, y el descargador confirma por la cabecera %PDF.
    NO_PDF = {"epub", "jpg", "jpeg", "png", "xlsx", "xls", "pps", "ppt", "pptx", "doc",
              "docx", "zip", "mp3", "mp4", "csv", "txt"}
    arch = arch[(arch["bundle"] == "ORIGINAL") & ~arch["ext"].isin(NO_PDF)
                & arch["handle"].isin(set(db["handle"]))]
    arch = arch.drop_duplicates(["handle", "bitstream_uuid"])

    filas = []
    for _, d in db.iterrows():
        base = f"{limpio(d['Título'])} ({anio(d['Año'])})"
        pdfs = arch[arch["handle"] == d["handle"]].reset_index(drop=True)
        if pdfs.empty:
            filas.append({"id": d["ID"], "handle": d["handle"], "titulo": d["Título"],
                          "estado": "sin_pdf", "nombre_destino": ""})
            continue
        for i, a in pdfs.iterrows():
            nombre = base + ("" if i == 0 else f" - parte {i + 1}")
            filas.append({"id": d["ID"], "handle": d["handle"], "titulo": d["Título"],
                          "estado": "pendiente", "nombre_original": a["nombre"],
                          "bytes": a["bytes"], "md5": a["md5"], "url": a["url_descarga"],
                          "bitstream_uuid": a["bitstream_uuid"], "nombre_destino": nombre + ".pdf"})

    m = pd.DataFrame(filas)
    # choques de nombre entre items distintos
    con_nombre = m["nombre_destino"] != ""
    choque = con_nombre & m.duplicated("nombre_destino", keep=False)
    if choque.any():
      m.loc[choque, "nombre_destino"] = m.loc[choque].apply(
          lambda r: r["nombre_destino"][:-4] + f" [unal-{r['id']}].pdf", axis=1)
    assert m.loc[con_nombre, "nombre_destino"].is_unique

    m.to_csv(SALIDA, index=False, encoding="utf-8-sig")
    ok = m[m["estado"] == "pendiente"]
    print(f"Items en la DB: {len(db)}")
    print(f"PDFs a descargar: {len(ok)} de {ok['id'].nunique()} items "
          f"({ok['bytes'].astype(float).sum() / 1e9:.2f} GB)")
    print(f"Items sin PDF: {(m['estado'] == 'sin_pdf').sum()}  -> {m.loc[m['estado'] == 'sin_pdf', 'id'].tolist()}")
    print(f"Nombres con choque resuelto: {int(choque.sum())}")
    print(f"Guardado en {SALIDA}")


if __name__ == "__main__":
    main()
