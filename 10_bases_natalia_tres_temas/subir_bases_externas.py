"""
Sube a Dify los documentos de las bases externas (Red Paz, Legado 1, Legado 2) a la MISMA base del repositorio
("Prototipo paz INCLUIR 2011-2021", id 78430973-...). Corre en el Nodo 10, donde están los PDF.

Reutiliza 07_prototipo_dify/subir_a_dify.py (misma configuración: bge-m3, híbrida 0.7/0.3, fragmentos 2048/256,
mismos 13 campos de metadata). Qué entra:
  - Filas de datos/filtro_bases_externas.csv con Final = QUEDA y Decisión final = INCLUIR (345)
  - cuyo PDF esté en ~/pdfs_bases_externas/NNNN.pdf (N.º del Excel) y empiece por %PDF.
    Hoy: los 152 de la descarga automática. Los 193 a mano entran solos cuando Natalia/Daniela los entreguen
    y se copien a esa carpeta con el mismo nombre (volver a correr: es reanudable).
  - menos los duplicados (ver DUPLICADOS y duplicados_automaticos()).

Metadata:
  titulo, autor, anio (número), tipo (normalizado para que case con los filtros del Chatflow v2, ver tipo_norm()),
  sede (SEDE, constante: las bases externas no traen sede), coleccion (Red Paz / Legado 1 / Legado 2; si viene
  en varias, "Legado 1; Legado 2"), link_repositorio (Link, o handle_repo si no hay Link), id_repositorio (ID del
  Excel, p. ej. L2-UN-0653 / RP-fila122). director, nivel, facultad, dewey y temas quedan vacíos.
Nombre del documento en Dify: "Título (año) [BE-NNNN].pdf".

Uso (desde 10_bases_natalia_tres_temas, en tmux, con el venv de ~/prueba_nodo10 y ANTES `ollama stop gemma4:31b-it-qat`):
  python subir_bases_externas.py --ver            # no sube nada: qué entra, duplicados y metadata de muestra
  python subir_bases_externas.py --prueba         # 3 PDF
  python subir_bases_externas.py                  # todos (reanudable; Ctrl+C y volver a correr)
  python subir_bases_externas.py --solo-estado    # cómo va el indexado de lo subido
  python subir_bases_externas.py --reintentar     # borra los que quedaron en error y los vuelve a subir
  python subir_bases_externas.py --actualizar-meta  # vuelve a poner la metadata a lo ya subido (correcciones a mano)
No usar el chat de Dify mientras indexa.
Salida: datos/estado_subida_bases.csv (una fila por evento, el último manda).
"""
import argparse
import csv
import difflib
import os
import random
import re
import sys
import time
import unicodedata

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "07_prototipo_dify"))
import subir_a_dify as sd  # noqa: E402

FILTRO = os.path.join(AQUI, "datos", "filtro_bases_externas.csv")
PDFS = os.path.expanduser("~/pdfs_bases_externas")
sd.ESTADO = os.path.join(AQUI, "datos", "estado_subida_bases.csv")
COLS_ESTADO = sd.COLS_ESTADO        # id, archivo, document_id, batch, estado, detalle, hora

# Sede para todo lo de las bases externas (no traen sede). Debe CONTENER una clave de SEDES del Code 0 del
# Chatflow v2 para que aparezca con ese filtro; "Nivel nacional" = opción "Nivel nacional (colecciones sin sede)".
SEDE = "Nivel nacional"

# DBs de lo que ya está en la base del repositorio (para cruzar duplicados por handle y por título)
AMP = os.path.join(RAIZ, "08_ampliacion_memoria_participacion", "datos")
DBS = [os.path.join(RAIZ, "07_prototipo_dify", "datos", "DB_prototipo_INCLUIR_2011-2021.xlsx"),
       os.path.join(AMP, "DB_ampliacion_INCLUIR_2011-2021.xlsx"),
       os.path.join(AMP, "DB_ampliacion_POSIBLE_FINAL_2011-2021.xlsx"),
       os.path.join(RAIZ, "07_prototipo_dify", "datos", "DB_agrario_POSIBLE_FINAL_2011-2021.xlsx")]
CONTEXTO = os.path.join(RAIZ, "12_base_contexto", "manifiesto_contexto.csv")

# Duplicados revisados a mano el 1-dic (N.º del Excel -> ya está como). El script además detecta solo los que
# casan por handle o por título (>= UMBRAL_TITULO) y los muestra en --ver.
DUPLICADOS = {
    51: "repo unal/68710", 95: "repo unal/63679", 155: "repo unal/77814", 204: "repo unal/52046",
    317: "repo unal/80750", 324: "repo unal/69662", 410: "repo unal/61019", 455: "repo unal/20839",
    566: "repo unal/59645", 569: "repo unal/81027", 642: "repo unal/80794", 819: "repo unal/48564",
    958: "base Contexto paz (Rutas y retos)",
}
# 962 (Salidas de integrantes de organizaciones guerrilleras = repo unal/10070) NO está en nuestra base: entra.
UMBRAL_TITULO = 0.90

# Correcciones a mano de la metadata (1-dic, decididas por Dani). Solo cambian la metadata, NO el nombre del
# documento en Dify (así no se re-sube). Para aplicarlas a lo ya subido: --actualizar-meta.
ANIO_MANUAL = {229: 2011}                      # El orden desarmado (CNMH): sin año en la base externa
AUTOR_MANUAL = {591: "Autor no confirmado"}    # Sistematización de las propuestas de la ciudadanía


# --------------------------------------------------------------------- normalización
def sin_tildes(s):
    s = unicodedata.normalize("NFKD", str(s))
    return "".join(c for c in s if not unicodedata.combining(c))


def norm_titulo(s):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", sin_tildes(s).lower()).split())[:120]


def tipo_norm(t):
    """Tipo de las bases -> texto del campo "tipo" de la base, al estilo del reporte DSpace. Los filtros del
    Chatflow v2 buscan con "contiene": Maestría, Doctorado, Pregrado, Libro, evista. Lo que no es ninguno de esos
    (informes, ponencias, proyectos, cartillas...) queda con un nombre que NO contiene esas claves: solo aparece
    con "Todos los tipos", igual que "Documento de trabajo" u "Otro" en el repositorio."""
    x = sin_tildes(t).lower().strip()
    if x.startswith("articulo"):
        sub = {"investigacion": " (investigación)", "reflexion": " (reflexión)", "revision": " (revisión)",
               "divulgacion": " (divulgación)"}
        return "Artículo de revista" + next((v for k, v in sub.items() if k in x), "")
    if "capitulo" in x:
        return "Capítulo - Parte de Libro"
    if x in ("libro", "ebook"):
        return "Libro"
    if "doctor" in x:
        return "Trabajo de grado - Doctorado"
    if "maestria" in x:
        return "Trabajo de grado - Maestría"
    if "trabajo de grado" in x or "pregrado" in x:
        return "Trabajo de grado - Pregrado"
    if x.startswith("informe"):
        return "Informe de investigación"
    if x.startswith("monografia"):
        return "Monografía"
    if x == "ponencia":
        return "Documento de Conferencia"
    if x in ("", "(vacio)", "por verificar"):
        return "Otro"
    claves = ("Maestría", "Doctorado", "Pregrado", "Libro", "evista")
    t = str(t).strip()
    return t if not any(c in t for c in claves) else "Otro"


def coleccion(fuente):
    partes = sorted({p.strip() for p in str(fuente).split(";") if p.strip()})
    return "; ".join(partes)


def anio(v):
    m = re.match(r"\s*(\d{4})", str(v))
    return int(m.group(1)) if m else None


def nombre_doc(r):
    t = re.sub(r'[\\/:*?"<>|\n\r\t]+', " ", r["Título"]).strip()
    t = " ".join(t.split())[:110]
    a = anio(r["Año"])
    return f"{t} ({a}) [BE-{int(r['N.º']):04d}].pdf" if a else f"{t} [BE-{int(r['N.º']):04d}].pdf"


def valores_meta(r):
    link = r["Link"].strip() or r["handle_repo"].strip()
    n = int(r["N.º"])
    v = {"titulo": r["Título"].strip(), "autor": AUTOR_MANUAL.get(n, r["Autor"].strip()),
         "anio": ANIO_MANUAL.get(n, anio(r["Año"])),
         "tipo": tipo_norm(r["Tipo"]), "sede": SEDE, "coleccion": coleccion(r["Fuente"]),
         "link_repositorio": link, "id_repositorio": r["ID"].strip()}
    return {k: x for k, x in v.items() if x not in ("", None)}     # Dify no acepta vacíos


# --------------------------------------------------------------------- datos
def es_pdf(ruta):
    try:
        with open(ruta, "rb") as f:
            return f.read(4) == b"%PDF"
    except OSError:
        return False


def candidatos():
    f = pd.read_csv(FILTRO, dtype=str).fillna("")
    f = f[(f["Final"] == "QUEDA") & (f["Decisión final"] == "INCLUIR")].copy()
    f["n"] = f["N.º"].astype(int)
    f["pdf"] = f["n"].map(lambda n: os.path.join(PDFS, f"{n:04d}.pdf"))
    return f


def duplicados_automaticos(f):
    """Cruce por handle (Link/handle_repo) y por título contra las DBs del repositorio y la base de contexto."""
    ids, titulos = set(), {}
    for d in DBS:
        if os.path.exists(d):
            for _, r in pd.read_excel(d, dtype=str).fillna("").iterrows():
                ids.add(r["ID"].strip())
                titulos[norm_titulo(r["Título"])] = f"repo unal/{r['ID'].strip()}"
    if os.path.exists(CONTEXTO):
        for _, r in pd.read_csv(CONTEXTO, dtype=str).fillna("").iterrows():
            titulos[norm_titulo(r["titulo"])] = f"base Contexto paz ({r['titulo'][:30]})"
    lista = list(titulos.items())
    encontrados = {}
    for _, r in f.iterrows():
        hs = re.findall(r"unal/(\d{3,6})", r["Link"] + " " + r["handle_repo"])
        h = next((x for x in hs if x in ids), None)
        if h:
            encontrados[r["n"]] = f"repo unal/{h} (handle)"
            continue
        t = norm_titulo(r["Título"])
        if t in titulos:
            encontrados[r["n"]] = f"{titulos[t]} (título igual)"
            continue
        m = difflib.get_close_matches(t, [k for k, _ in lista], n=1, cutoff=UMBRAL_TITULO)
        if m:
            rt = difflib.SequenceMatcher(None, t, m[0]).ratio()
            encontrados[r["n"]] = f"{titulos[m[0]]} (título {rt:.0%})"
    return encontrados


def cargar_estado():
    if not os.path.exists(sd.ESTADO):
        return {}
    with open(sd.ESTADO, newline="", encoding="utf-8-sig") as fh:
        return {r["archivo"]: r for r in csv.DictReader(fh)}


# --------------------------------------------------------------------- main
def main():
    global PDFS
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdfs", default=PDFS)
    ap.add_argument("--ver", action="store_true", help="no sube nada")
    ap.add_argument("--prueba", action="store_true", help="3 PDF al azar")
    ap.add_argument("--limite", type=int, default=0)
    ap.add_argument("--cola", type=int, default=6, help="máximo de documentos indexándose a la vez")
    ap.add_argument("--solo-estado", action="store_true")
    ap.add_argument("--reintentar", action="store_true",
                    help="borra de la base los documentos con error de indexado y los vuelve a subir")
    ap.add_argument("--actualizar-meta", action="store_true",
                    help="actualización parcial de metadata de los [BE-] ya subidos (no sube nada)")
    args = ap.parse_args()
    PDFS = args.pdfs

    f = candidatos()
    auto = duplicados_automaticos(f)
    dup = {**{n: m for n, m in auto.items()}, **{n: DUPLICADOS[n] for n in DUPLICADOS if n in set(f["n"])}}
    f["tiene_pdf"] = f["pdf"].map(es_pdf)
    entran = f[f["tiene_pdf"] & ~f["n"].isin(dup)]
    print(f"Candidatos (QUEDA + INCLUIR): {len(f)} | con PDF en {PDFS}: {int(f['tiene_pdf'].sum())} | "
          f"duplicados: {len(dup)} ({int(f[f['n'].isin(dup)]['tiene_pdf'].sum())} con PDF) | ENTRAN: {len(entran)}")
    nuevos_auto = sorted(set(auto) - set(DUPLICADOS))
    if nuevos_auto:
        print("  OJO, duplicados que detectó el script y no están en la lista revisada (revisar):")
        for n in nuevos_auto:
            print(f"    {n}: {auto[n]}")

    if args.ver:
        print("\nDuplicados que no se suben:")
        for n in sorted(dup):
            fila = f[f["n"] == n].iloc[0]
            print(f"  {n:4d} {'PDF ' if fila['tiene_pdf'] else 'sin PDF'} -> {dup[n]} | {fila['Título'][:60]}")
        print("\nTipo normalizado (de los que entran):")
        print(entran.assign(t=entran["Tipo"].map(tipo_norm)).groupby(["t", "Tipo"]).size().to_string())
        print("\nColección:", entran["Fuente"].map(coleccion).value_counts().to_dict())
        print("Sin año:", int((entran["Año"].map(anio).isna() & ~entran["n"].isin(ANIO_MANUAL)).sum()), "| sin autor:", int((entran["Autor"] == "").sum()))
        print("\nMuestra de metadata:")
        for _, r in entran.head(3).iterrows():
            print(f"  {nombre_doc(r)}\n    {valores_meta(r)}")
        return

    sd.S.headers["Authorization"] = f"Bearer {sd.leer_clave()}"
    base_id = sd.obtener_o_crear_base()          # sd.NOMBRE_BASE = "Prototipo paz INCLUIR 2011-2021"
    campos = sd.asegurar_metadatos(base_id)
    prov = sd.proveedor_embeddings()
    estado = cargar_estado()

    if args.solo_estado:
        docs = sd.documentos_base(base_id)
        mios = {k: v for k, v in docs.items() if "[BE-" in (k or "")}
        from collections import Counter
        print(f"Documentos en la base: {len(docs)} | de bases externas: {len(mios)} "
              f"{dict(Counter(e for _, e in mios.values()))}")
        for nombre, (_, est) in sorted(mios.items()):
            if est != "completed":
                print(f"  {est:12s} {nombre}")
        return

    docs_base = sd.documentos_base(base_id)
    if args.actualizar_meta:
        ok = mal = 0
        for _, r in entran.iterrows():
            nom = nombre_doc(r)
            if nom not in docs_base:
                continue
            st, j = sd.poner_metadatos(base_id, docs_base[nom][0], campos, valores_meta(r))
            if st == 200:
                ok += 1
            else:
                mal += 1
                print(f"  no se pudo con {nom[:60]} ({st}: {str(j)[:100]})")
        print(f"Metadata actualizada: {ok} | fallos: {mal}")
        return
    if args.reintentar:
        malos = sd.borrar_con_error(base_id, {k: v for k, v in docs_base.items() if "[BE-" in (k or "")})
        for n in malos:
            docs_base.pop(n, None)
            estado.pop(n, None)
        print(f"Documentos con error borrados para reintentar: {len(malos)}")

    filas = [(r, nombre_doc(r)) for _, r in entran.iterrows()]
    por_subir = [(r, nom) for r, nom in filas
                 if estado.get(nom, {}).get("estado") not in ("subido", "completo") and nom not in docs_base]
    if args.prueba:
        por_subir = random.sample(por_subir, min(3, len(por_subir)))
    elif args.limite:
        por_subir = por_subir[:args.limite]
    print(f"Por subir: {len(por_subir)} (base con {len(docs_base)} documentos)")

    cola, t0, n_ok, n_err = [], time.time(), 0, 0

    def registrar(id_, nombre, doc_id, batch, est, detalle=""):
        sd.guardar_estado({"id": id_, "archivo": nombre, "document_id": doc_id, "batch": batch,
                           "estado": est, "detalle": detalle})

    def vaciar(hasta):
        nonlocal cola
        while len(cola) > hasta:
            sigue = []
            for id_, nombre, doc_id, batch in cola:
                d = sd.estado_indexado(base_id, batch) or []
                st = d[0].get("indexing_status") if d else None
                if st == "completed":
                    registrar(id_, nombre, doc_id, batch, "completo")
                    print(f"  LISTO {nombre[:70]} ({d[0].get('total_segments')} fragmentos)", flush=True)
                elif st == "error":
                    registrar(id_, nombre, doc_id, batch, "error_indexado", str(d[0].get("error"))[:200])
                    print(f"  ERROR indexando {nombre[:60]}: {d[0].get('error')}", flush=True)
                else:
                    sigue.append((id_, nombre, doc_id, batch))
            cola = sigue
            if len(cola) > hasta:
                time.sleep(10)

    try:
        for i, (r, nombre) in enumerate(por_subir, 1):
            id_ = r["ID"].strip()
            st, j = sd.subir(base_id, r["pdf"], nombre, prov)
            if st not in (200, 201) or not isinstance(j, dict) or "document" not in j:
                registrar(id_, nombre, "", "", "error_subida", f"{st}: {str(j)[:150]}")
                print(f"  ERROR subiendo {nombre[:60]}: {st} {str(j)[:150]}", flush=True)
                n_err += 1
                continue
            doc_id, batch = j["document"]["id"], j.get("batch", "")
            st_m, j_m = sd.poner_metadatos(base_id, doc_id, campos, valores_meta(r))
            if st_m != 200:
                print(f"  aviso: metadatos de {nombre[:50]} no se guardaron ({st_m}: {str(j_m)[:100]})", flush=True)
            registrar(id_, nombre, doc_id, batch, "subido")
            cola.append((id_, nombre, doc_id, batch))
            n_ok += 1
            vaciar(args.cola)
            if i % 10 == 0 or i == len(por_subir):
                resta = (len(por_subir) - i) * (time.time() - t0) / i / 60
                print(f"  {i}/{len(por_subir)} | subidos {n_ok} | errores {n_err} | ~{resta:.0f} min", flush=True)
        vaciar(0)
    except KeyboardInterrupt:
        print("\nPausado. Vuelve a correrlo para seguir (retoma solo).")
        sys.exit(0)
    print(f"\nListo en {(time.time() - t0) / 60:.1f} min. Subidos {n_ok} | errores {n_err}. Detalle en {sd.ESTADO}")


if __name__ == "__main__":
    main()
