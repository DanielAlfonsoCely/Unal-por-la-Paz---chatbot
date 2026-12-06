"""
Arma la lista de documentos a clasificar por categorías: los 1.640 registros del repositorio + las bases externas
que están en Dify (199). Se corre en la laptop. Salidas en datos/:
  entrada_categorias.csv   ID, Origen, Título, Año, Tipo, Temas, Dewey, Resumen, Link, pdf (nombre del PDF en el Nodo 10)
  ids_muestra.txt          60 ID al azar (semilla 2026) repartidos por origen
"""
import os
import sys

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "07_prototipo_dify"))
import armar_db_unificada as A  # noqa: E402

D7, D8 = os.path.join(RAIZ, "07_prototipo_dify", "datos"), A.AMP
MANIF = [os.path.join(D7, "manifiesto_descarga.csv"), os.path.join(D8, "manifiesto_ampliacion.csv"),
         os.path.join(D8, "manifiesto_posibles.csv"), os.path.join(D7, "manifiesto_agrario_posibles.csv")]
ORIGEN = ["Tierras", "Memoria y participación", "Posibles memoria y participación", "Posibles tierras"]
MUESTRA = dict(zip(ORIGEN, [17, 15, 11, 8]), **{"Bases externas": 9})
COLS = ["ID", "Origen", "Título", "Año", "Tipo", "Temas", "Dewey", "Resumen", "Link", "pdf"]


def main():
    pdf = {}
    for m in MANIF:
        x = pd.read_csv(m, dtype=str, encoding="utf-8-sig").fillna("")
        x = x[(x["estado"] == "pendiente") & ~x["nombre_destino"].str.contains(r" - parte \d+\.pdf$", regex=True)]
        for i, n in zip(x["id"], x["nombre_destino"]):
            pdf.setdefault(i, n)
    partes = []
    for o, f in zip(ORIGEN, A.DBS):
        x = pd.read_excel(f, dtype=str).fillna("")
        x["Origen"] = o
        partes.append(x)
    r = pd.concat(partes, ignore_index=True).rename(columns={"Link repositorio": "Link"})
    r["pdf"] = r["ID"].map(pdf).fillna("")

    b = A.bases_externas()
    f = pd.read_csv(A.FILTRO_BE, dtype=str).fillna("")
    num = {i.strip(): n for i, n in zip(f["ID"], f["N.º"])}
    e = pd.read_csv(os.path.join(D8, "entrada_bases.csv"), dtype=str, encoding="utf-8-sig").fillna("")
    res = dict(zip(e["ID"].str.strip(), e["Resumen"]))
    b["Origen"], b["Temas"], b["Dewey"] = "Bases externas", "", ""
    b["Resumen"] = b["ID"].map(res).fillna("")
    b["pdf"] = b["ID"].map(lambda i: f"{int(num[i]):04d}.pdf")

    t = pd.concat([r[COLS], b[COLS]], ignore_index=True)
    assert t["ID"].is_unique
    t["Resumen"] = t["Resumen"].str.strip()
    os.makedirs(os.path.join(AQUI, "datos"), exist_ok=True)
    t.to_csv(os.path.join(AQUI, "datos", "entrada_categorias.csv"), index=False, encoding="utf-8-sig")
    ids = [i for o, n in MUESTRA.items() for i in t[t["Origen"] == o].sample(n, random_state=2026)["ID"]]
    open(os.path.join(AQUI, "datos", "ids_muestra.txt"), "w").write("\n".join(ids) + "\n")
    corto = t["Resumen"].str.len() < 500
    print(f"{len(t)} documentos {t['Origen'].value_counts().to_dict()}")
    print(f"resumen corto (<500): {corto.sum()} {t[corto]['Origen'].value_counts().to_dict()} | "
          f"sin pdf: {(t['pdf'] == '').sum()} | cortos sin pdf: {(corto & (t['pdf'] == '')).sum()}")
    print(f"muestra: {len(ids)}, con resumen corto: {corto[t['ID'].isin(ids)].sum()}")


if __name__ == "__main__":
    main()
