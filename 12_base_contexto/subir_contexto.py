"""
Sube los documentos de contexto general (correo "Documentos de contexto IA" de Natalia, 25-nov) a una base
APARTE de Dify: "Contexto paz". Solo la usa el Chatflow v2, en una búsqueda en paralelo (máx. 2 fragmentos y
solo si pasan el umbral de puntaje). Corre en el Nodo 10 (la carpeta documentos/ llega por Syncthing).

Reutiliza las funciones de 07_prototipo_dify/subir_a_dify.py (misma configuración: bge-m3, híbrida 0.7/0.3,
fragmentos 2048/256). Metadatos más cortos: titulo, autor (entidad autora), anio, tipo ("Documento de contexto"),
coleccion y link_repositorio (mismo nombre que en la base del repositorio, para que el chatflow lo lea igual).

Los documentos y sus metadatos salen de manifiesto_contexto.csv (columna "prioridad": 1 = clave y cortos,
2 = informes largos, 3 = tomos de la Biblioteca Abierta). Es reanudable: salta lo que ya está en la base.

Uso (en tmux, con el venv activado y ANTES `ollama stop gemma4:31b-it-qat` para que bge-m3 quede en la GPU):
  python subir_contexto.py --solo-revisar        # dice qué archivos encuentra y cuáles faltan, no sube nada
  python subir_contexto.py --hasta-prioridad 1   # solo los de prioridad 1
  python subir_contexto.py                       # todos
  python subir_contexto.py --solo-estado         # cómo va el indexado
  python subir_contexto.py --actualizar-meta     # vuelve a poner la metadata (p. ej. links) a lo ya subido; no sube nada
No usar el chat de Dify mientras indexa.
"""
import argparse
import csv
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "07_prototipo_dify"))
import subir_a_dify as sd  # noqa: E402

sd.NOMBRE_BASE = "Contexto paz"
sd.DESCRIPCION = ("Documentos de contexto general (Acuerdo Final, Plan Marco, CEV, CNMH, CEPDIPO, Dejusticia, "
                  "Biblioteca del Proceso de Paz). No hacen parte del repositorio UNAL.")
sd.CAMPOS_META = {"titulo": "string", "autor": "string", "anio": "number", "tipo": "string",
                  "coleccion": "string", "link_repositorio": "string"}
DOCS = os.path.join(AQUI, "documentos")
MANIFIESTO = os.path.join(AQUI, "manifiesto_contexto.csv")
sd.ESTADO = os.path.join(AQUI, "estado_subida_contexto.csv")


def leer_manifiesto():
    with open(MANIFIESTO, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def valores_meta(r):
    v = {"titulo": r["titulo"], "autor": r["autor"], "tipo": "Documento de contexto",
         "coleccion": r.get("coleccion", ""), "link_repositorio": r.get("link", "")}
    if r.get("anio", "").strip().isdigit():
        v["anio"] = int(r["anio"])
    return {k: x for k, x in v.items() if x not in ("", None)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hasta-prioridad", type=int, default=9)
    ap.add_argument("--cola", type=int, default=2, help="máximo de documentos indexándose a la vez")
    ap.add_argument("--solo-revisar", action="store_true")
    ap.add_argument("--solo-estado", action="store_true")
    ap.add_argument("--actualizar-meta", action="store_true",
                    help="actualización parcial de la metadata de los documentos ya subidos (links, etc.)")
    args = ap.parse_args()

    filas = [r for r in leer_manifiesto() if int(r["prioridad"]) <= args.hasta_prioridad]
    presentes = set(os.listdir(DOCS)) if os.path.isdir(DOCS) else set()
    faltan = [r["archivo"] for r in filas if r["archivo"] not in presentes]
    sobran = sorted(presentes - {r["archivo"] for r in leer_manifiesto()})
    print(f"En el manifiesto (prioridad <= {args.hasta_prioridad}): {len(filas)} | faltan en documentos/: {len(faltan)}")
    for a in faltan:
        print(f"  FALTA: {a}")
    for a in sobran:
        print(f"  (en la carpeta pero no en el manifiesto, no se sube): {a}")
    if args.solo_revisar:
        return

    sd.S.headers["Authorization"] = f"Bearer {sd.leer_clave()}"
    base_id = sd.obtener_o_crear_base()
    campos = sd.asegurar_metadatos(base_id)
    prov = sd.proveedor_embeddings()
    docs_base = sd.documentos_base(base_id)

    if args.solo_estado:
        for nombre, (doc_id, est) in sorted(docs_base.items()):
            print(f"  {est:12s} {nombre}")
        return

    if args.actualizar_meta:
        ok = 0
        for r in filas:
            if r["archivo"] not in docs_base:
                print(f"  (no está en la base, no se actualiza): {r['archivo']}")
                continue
            st, j = sd.poner_metadatos(base_id, docs_base[r["archivo"]][0], campos, valores_meta(r))
            if st == 200:
                ok += 1
            else:
                print(f"  no se pudo con {r['archivo']} ({st}: {str(j)[:100]})")
        print(f"Metadata actualizada: {ok} de {len(filas)}")
        return

    por_subir = [r for r in filas if r["archivo"] in presentes and r["archivo"] not in docs_base]
    print(f"Por subir: {len(por_subir)} (ya en la base: {len(docs_base)})")
    cola, t0 = [], time.time()

    def vaciar(hasta):
        nonlocal cola
        while len(cola) > hasta:
            sigue = []
            for batch, nombre in cola:
                d = sd.estado_indexado(base_id, batch) or []
                x = d[0] if d else {}
                st = x.get("indexing_status")
                if st == "completed":
                    print(f"  LISTO {nombre} ({x.get('total_segments')} fragmentos, "
                          f"{(time.time() - t0) / 60:.1f} min desde el inicio)", flush=True)
                elif st == "error":
                    print(f"  ERROR indexando {nombre}: {x.get('error')}", flush=True)
                else:
                    sigue.append((batch, nombre))
            cola = sigue
            if len(cola) > hasta:
                d = [sd.estado_indexado(base_id, b) or [{}] for b, _ in cola]
                avance = " | ".join(f"{n[:25]}: {x[0].get('indexing_status')} "
                                    f"{x[0].get('completed_segments')}/{x[0].get('total_segments')}"
                                    for (_, n), x in zip(cola, d))
                print(f"    ... {avance}", flush=True)
                time.sleep(20)

    for r in por_subir:
        nombre = r["archivo"]
        st, j = sd.subir(base_id, os.path.join(DOCS, nombre), nombre, prov)
        if st not in (200, 201) or not isinstance(j, dict) or "document" not in j:
            print(f"  ERROR subiendo {nombre}: {st} {str(j)[:200]}", flush=True)
            continue
        doc_id, batch = j["document"]["id"], j.get("batch", "")
        st_m, j_m = sd.poner_metadatos(base_id, doc_id, campos, valores_meta(r))
        if st_m != 200:
            print(f"  aviso: metadatos de {nombre} no se guardaron ({st_m}: {str(j_m)[:100]})", flush=True)
        print(f"  subido {nombre}", flush=True)
        cola.append((batch, nombre))
        vaciar(args.cola - 1)
    vaciar(0)
    print(f"Terminado en {(time.time() - t0) / 60:.1f} min. Base: {sd.NOMBRE_BASE} ({base_id})")


if __name__ == "__main__":
    main()
