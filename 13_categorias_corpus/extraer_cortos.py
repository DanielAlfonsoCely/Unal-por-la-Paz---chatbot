"""
Saca un extracto del PDF (índice, introducción y conclusiones, con 11_posibles_texto/extraer_texto.py) SOLO de los
documentos con resumen de menos de 500 caracteres. Se corre en el Nodo 10, desde esta carpeta, con el venv.
Salida: datos/extractos_cortos.jsonl
"""
import csv
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "11_posibles_texto"))
from extraer_texto import extraer  # noqa: E402

H = os.path.expanduser("~")
CARPETAS = [os.path.join(RAIZ, "07_prototipo_dify", "pdfs_prototipo")] + [
    os.path.join(H, c) for c in ("pdfs_ampliacion", "pdfs_posibles", "pdfs_agrario_posibles")]


def buscar(f):
    cs = [os.path.join(H, "pdfs_bases_externas")] if f["Origen"] == "Bases externas" else CARPETAS
    for c in cs:
        p = os.path.join(c, f["pdf"])
        if f["pdf"] and os.path.exists(p):
            return p


def main():
    csv.field_size_limit(10**7)
    filas = [f for f in csv.DictReader(open(os.path.join(AQUI, "datos", "entrada_categorias.csv"), encoding="utf-8-sig"))
             if len(f["Resumen"]) < 500]
    cont = {}
    with open(os.path.join(AQUI, "datos", "extractos_cortos.jsonl"), "w", encoding="utf-8") as s, \
            ProcessPoolExecutor(max_workers=16) as ex:
        tareas = [(f["ID"], p, ex.submit(extraer, f["ID"], p) if p else None) for f in filas for p in [buscar(f)]]
        for id_, p, fu in tareas:
            try:
                r = fu.result(timeout=300) if fu else {"id": id_, "estado": "sin_archivo", "texto": ""}
            except Exception as e:
                r = {"id": id_, "estado": "error", "error": str(e)[:200], "texto": ""}
            cont[r["estado"]] = cont.get(r["estado"], 0) + 1
            if r["estado"] != "ok":
                print(" ", r["estado"], id_, p or "")
            s.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(filas)} con resumen corto -> {cont}")


if __name__ == "__main__":
    main()
