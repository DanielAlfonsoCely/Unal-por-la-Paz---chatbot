"""
Bases externas (Red Paz, Legado 1, Legado 2): deja solo lo que es documento,
decide los POSIBLE y arma el manifiesto de descarga.

Pasos (30-nov-2026, revisado con Dani):
  1. Une el Excel de la clasificación con IA (Revision_bases_externas_tres_temas.xlsx)
     con entrada_bases.csv para recuperar el "Tipo" original de cada base.
  2. SALE lo que no es documento: los ya marcados como "Tipo no académico"
     (asignaturas, convocatorias, cátedras, eventos...) y los tipos de actividad
     (proyectos, diplomados, educación continua, contratos, convenios, cursos,
     observatorios, pasantías, conversatorios, centros de pensamiento...).
     Dudas resueltas: quedan los proyectos cuyo link es un PDF, las ponencias,
     los semilleros con link y 7 sueltos que parecen documento.
  3. Los POSIBLE los decidió Claude a mano (lista INCLUIR_POSIBLE); el resto de
     POSIBLE pasa a EXCLUIR. Los INCLUIR de la IA se mantienen.
  4. Vía de descarga: revistas.unal (OJS) y repositorio UNAL = automático;
     link que termina en .pdf o /download = se intenta automático;
     el resto = a mano (con o sin link).
  5. Cruce por título contra el reporte de DSpace para los que no son
     automáticos (token_sort_ratio >= 88 + coincide un apellido, revisado a mano).

Salidas (en datos/):
  filtro_bases_externas.csv     las 1.178 filas con Final, Decisión final y Vía
  manifiesto_descarga_bases.csv solo lo automático, para descargar_bases_externas.py

Uso: python armar_manifiesto_bases.py   (desde 10_bases_natalia_tres_temas)
"""
import re
import unicodedata
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
XLSX = AQUI / "datos" / "Revision_bases_externas_tres_temas.xlsx"
ENTRADA = RAIZ / "08_ampliacion_memoria_participacion" / "datos" / "entrada_bases.csv"
SALIDA = AQUI / "datos"

TIPOS_DOC = {
    "Artículo de investigación", "Libro", "Capítulo de libro", "Artículo de reflexión", "Artículo",
    "Informe de investigación", "Artículo de revisión", "Tesis de maestría", "Trabajo Final de Maestría",
    "Cartilla", "Tesis doctoral", "Monografía", "Monografia", "Informe Final", "Articulo",
    "Trabajo final de Maestría", "Tesis de doctorado", "Trabajo De Grado Arquitectura", "EBOOK",
    "Artículos de divulgación", "Ponencia",
}
SEMILLERO = {"Semillero de investigación", "Semillerio de investigación"}
# Sueltos revisados a mano (N.º del Excel): quedan porque parecen documento
QUEDAN_SUELTOS = {1, 204, 558, 595, 657, 688, 877}
# POSIBLE que Claude pasa a INCLUIR (los demás POSIBLE quedan EXCLUIR)
INCLUIR_POSIBLE = {732, 754, 767, 780, 786, 787, 788, 790, 798, 815, 819, 825, 840, 852, 865,
                   870, 881, 886, 913, 920, 953, 954, 958, 962, 1023}
# Encontrados en el reporte de DSpace por título, revisados a mano (N.º del Excel)
UMBRAL_CRUCE = 88
CRUCE_ACEPTADOS = {317, 324, 569, 455, 566, 95, 962, 410}


def clave(df):
    return (df["Título"].fillna("").str.strip() + "¦" + df["Autor"].fillna("").astype(str).str.strip()
            + "¦" + df["Link"].fillna("").astype(str).str.strip())


def norm(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"^libro:\s*", "", s)
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", s).split())


def es_doc(x):
    n, t, obs, link = x["N.º"], x["Tipo"], x["Observaciones"], x["Link"]
    if "Tipo no académico" in obs:
        return False
    if n in QUEDAN_SUELTOS:
        return True
    if t in TIPOS_DOC:
        return True
    if t in SEMILLERO:
        return bool(link)
    if t.startswith("Proyecto") and any(s in link for s in ("drive.google", "fileadmin", "ssrn",
                                                             "observatoriodetierras")):
        return True
    return False


def via(u):
    if not u:
        return "MANO sin link"
    if "revistas.unal.edu.co" in u:
        return "AUTO revistas UNAL"
    if re.search(r"(bff)?repositorio\.unal\.edu\.co", u):
        return "AUTO repositorio UNAL"
    if re.search(r"\.pdf($|\?)", u, re.I) or "/download" in u or "/bitstreams/" in u:
        return "AUTO PDF directo"
    return "MANO con link"


def main():
    d = pd.read_excel(XLSX, sheet_name="Bases externas")
    e = pd.read_csv(ENTRADA)
    d["k"], e["k"] = clave(d), clave(e)
    d["_n"], e["_n"] = d.groupby("k").cumcount(), e.groupby("k").cumcount()
    m = d.merge(e[["k", "_n", "ID", "Tipo"]], on=["k", "_n"], how="left")
    assert m["ID"].notna().all(), "filas sin pareja en entrada_bases.csv"
    m["Tipo"] = m["Tipo"].fillna("(vacío)")
    m["Observaciones"] = m["Observaciones"].fillna("")
    m["Link"] = m["Link"].fillna("").astype(str).str.strip()

    m["Final"] = m.apply(lambda x: "QUEDA" if es_doc(x) else "SALE", axis=1)
    m["Decisión final"] = m["Decisión IA"]
    pos = m["Decisión IA"] == "POSIBLE"
    m.loc[pos, "Decisión final"] = m.loc[pos, "N.º"].map(
        lambda n: "INCLUIR" if n in INCLUIR_POSIBLE else "EXCLUIR")
    m["Vía"] = ""
    m["handle_repo"] = ""
    entra = (m["Final"] == "QUEDA") & (m["Decisión final"] == "INCLUIR")
    m.loc[entra, "Vía"] = m.loc[entra, "Link"].map(via)

    # Cruce por título con el reporte de DSpace
    rep = pd.read_excel(next((RAIZ / "fuentes").glob("Reporte de Objetos Dspace*.xlsx")),
                        usecols=["handle", "Título"])
    idx = {norm(t): h for t, h in zip(rep["Título"], rep["handle"])}
    from rapidfuzz import fuzz, process
    titulos = list(idx)
    for i in m.index[entra & ~m["Vía"].str.startswith("AUTO")]:
        n = m.at[i, "N.º"]
        if n not in CRUCE_ACEPTADOS:
            continue
        t, score, _ = process.extractOne(norm(m.at[i, "Título"]), titulos, scorer=fuzz.token_sort_ratio)
        if score >= UMBRAL_CRUCE:
            m.at[i, "handle_repo"] = idx[t]
            m.at[i, "Vía"] = "AUTO repositorio UNAL (cruce título)"

    cols = ["N.º", "ID", "Fuente", "Tipo", "Título", "Autor", "Año", "Decisión IA", "Final",
            "Decisión final", "Vía", "Link", "handle_repo", "Observaciones"]
    m[cols].to_csv(SALIDA / "filtro_bases_externas.csv", index=False, encoding="utf-8-sig")

    auto = m[entra & m["Vía"].str.startswith("AUTO")].copy()
    auto["url"] = auto.apply(lambda x: x["handle_repo"] or x["Link"], axis=1)
    auto = auto.rename(columns={"N.º": "n", "Título": "titulo", "Vía": "via"})
    auto[["n", "via", "url", "titulo"]].to_csv(SALIDA / "manifiesto_descarga_bases.csv",
                                               index=False, encoding="utf-8-sig")

    print(m["Final"].value_counts().to_string(), "\n")
    print("Entran (QUEDA + INCLUIR):", int(entra.sum()))
    print(m.loc[entra, "Vía"].value_counts().to_string())
    print(f"\nManifiesto: {len(auto)} filas -> datos/manifiesto_descarga_bases.csv")


if __name__ == "__main__":
    main()
