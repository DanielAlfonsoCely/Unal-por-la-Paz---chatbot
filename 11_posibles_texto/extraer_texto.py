"""
Saca de cada PDF un extracto corto para que la IA clasifique con algo más que el resumen:
índice (o tabla de contenido), introducción y conclusiones. Tope ~13.000 caracteres (~4.000 tokens).

Cómo busca cada parte (pymupdf):
  - Índice: los marcadores del PDF si los tiene; si no, las páginas de las primeras 15 que digan
    "contenido", "índice" o "tabla de contenido" (máx. 2 páginas).
  - Introducción: la primera página (desde la 2, en la primera mitad, saltando el índice) con una línea que
    empiece por "introducción", "presentación", "introduction" o "prólogo". Si no hay, páginas 3 en adelante.
  - Conclusiones: buscando desde el final (saltando la bibliografía) una línea que empiece por
    "conclusiones", "conclusión", "consideraciones finales", "reflexiones finales" o "conclusions".
  - Si las primeras 10 páginas casi no tienen texto, se marca como escaneado (sin extracto).
  Si un ítem tiene varios PDF, usa el primero (el que no dice "- parte N").

Uso (en el Nodo 10, desde esta carpeta):
  python extraer_texto.py ../08_ampliacion_memoria_participacion/datos/manifiesto_posibles.csv ~/pdfs_posibles \
      datos/extractos_posibles.jsonl
Es reanudable: salta los ID que ya están en el .jsonl.
"""
import json, re, sys, os
from concurrent.futures import ProcessPoolExecutor, as_completed

import pandas as pd

TOPE = {"indice": 2500, "introduccion": 7000, "conclusiones": 3500}
RX_IND = re.compile(r"^\s*(tabla de )?(contenido|índice|indice|contents|table of contents)\b", re.I | re.M)
RX_INTRO = re.compile(r"^\s*(\d+\.?\s*)?(introducci[oó]n|presentaci[oó]n|introduction|pr[oó]logo)\b", re.I | re.M)
RX_CONC = re.compile(r"^\s*(\d+\.?\s*)?(conclusi[oó]n(es)?|consideraciones finales|reflexiones finales|"
                     r"a modo de conclusi[oó]n|conclusions?)\b", re.I | re.M)
RX_BIB = re.compile(r"^\s*(bibliograf[ií]a|referencias( bibliogr[aá]ficas)?|references|bibliography|anexos?)\b", re.I | re.M)


def parece_indice(t):
    """Página con muchas líneas que terminan en número de página (índice, lista de tablas...)."""
    lineas = [l for l in t.splitlines() if l.strip()]
    return sum(1 for l in lineas if re.search(r"(\.{3,}|…|\s)\s*\d{1,3}\s*$", l)) >= 5


def limpiar(t):
    t = re.sub(r"-\n(?=[a-záéíóúñ])", "", t)          # palabras cortadas al final de línea
    t = re.sub(r"(?m)^\s*\d{1,4}\s*$", "", t)          # líneas que son solo número de página
    t = re.sub(r"\.{4,}", " … ", t)                    # puntos guía del índice
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n", t)
    return t.strip()


def extraer(id_, ruta):
    import pymupdf
    try:
        doc = pymupdf.open(ruta)
    except Exception as e:
        return {"id": id_, "estado": "error", "error": str(e)[:200], "texto": ""}
    n = doc.page_count
    pag = lambda i: doc[i].get_text() if 0 <= i < n else ""
    primeras = "".join(pag(i) for i in range(min(10, n)))
    if len(primeras.strip()) < 500:
        return {"id": id_, "estado": "escaneado", "paginas": n, "texto": ""}

    partes, usadas = {}, set()
    # índice
    toc = doc.get_toc(simple=True)
    if len(toc) >= 3:
        partes["indice"] = "\n".join(("  " * (nivel - 1)) + titulo.strip() for nivel, titulo, _ in toc)
    else:
        txt = ""
        for i in range(min(15, n)):
            if RX_IND.search(pag(i)):
                txt = pag(i) + "\n" + pag(i + 1); usadas |= {i, i + 1}; break
        if txt: partes["indice"] = txt
    # introducción
    ini = None
    for i in range(1, max(2, n // 2)):
        if i in usadas or parece_indice(pag(i)): continue
        if RX_INTRO.search(pag(i)): ini = i; break
    if ini is None: ini = min(2, n - 1)
    txt, i = "", ini
    while len(txt) < TOPE["introduccion"] and i < n:
        if i not in usadas: txt += pag(i) + "\n"
        i += 1
    partes["introduccion"] = txt
    fin_intro = i
    # conclusiones (desde el final, saltando bibliografía/anexos)
    corte = n
    for j in range(n - 1, max(fin_intro, n - 40), -1):
        if RX_BIB.search(pag(j)): corte = j
    for j in range(corte - 1, max(fin_intro, corte - 30), -1):
        if RX_CONC.search(pag(j)) and not parece_indice(pag(j)):
            partes["conclusiones"] = "\n".join(pag(k) for k in range(j, min(corte, j + 3)))
            break

    salida = []
    for clave, nombre in [("indice", "ÍNDICE"), ("introduccion", "INTRODUCCIÓN (o primeras páginas)"),
                          ("conclusiones", "CONCLUSIONES")]:
        if partes.get(clave):
            salida.append(f"[{nombre}]\n" + limpiar(partes[clave])[:TOPE[clave]])
    texto = "\n\n".join(salida)
    return {"id": id_, "estado": "ok", "paginas": n, "partes": [k for k in TOPE if partes.get(k)],
            "chars": len(texto), "texto": texto}


def main():
    manifiesto, carpeta, salida = sys.argv[1], os.path.expanduser(sys.argv[2]), sys.argv[3]
    m = pd.read_csv(manifiesto, dtype=str, encoding="utf-8-sig")
    m = m[m["estado"] == "pendiente"]
    m = m[~m["nombre_destino"].str.contains(r" - parte \d+\.pdf$", regex=True)]
    hechos = set()
    if os.path.exists(salida):
        hechos = {json.loads(l)["id"] for l in open(salida, encoding="utf-8") if l.strip()}
    tareas = []
    for _, r in m.iterrows():
        if r["id"] in hechos: continue
        ruta = os.path.join(carpeta, r["nombre_destino"])
        tareas.append((r["id"], ruta))
    print(f"{len(m)} ítems con PDF | ya hechos {len(hechos)} | por extraer {len(tareas)}")
    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    cont = {}
    with open(salida, "a", encoding="utf-8") as f, ProcessPoolExecutor(max_workers=16) as ex:
        fut = {}
        for id_, ruta in tareas:
            if not os.path.exists(ruta):
                f.write(json.dumps({"id": id_, "estado": "sin_archivo", "texto": ""}, ensure_ascii=False) + "\n")
                cont["sin_archivo"] = cont.get("sin_archivo", 0) + 1
                continue
            fut[ex.submit(extraer, id_, ruta)] = id_
        for k, fu in enumerate(as_completed(fut), 1):
            try:
                r = fu.result(timeout=300)
            except Exception as e:
                r = {"id": fut[fu], "estado": "error", "error": str(e)[:200], "texto": ""}
            f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
            cont[r["estado"]] = cont.get(r["estado"], 0) + 1
            if k % 50 == 0 or k == len(fut): print(f"  {k}/{len(fut)} {cont}", flush=True)
    print("Listo:", cont)


if __name__ == "__main__":
    main()
