"""
Corrige el campo "sede" de los documentos que YA están en la base de Dify (29-nov), con sede_normalizada()
de subir_a_dify.py (lo que se suba de aquí en adelante ya sale corregido).

Cruza cada documento de la base con su ID por el nombre del archivo (columna nombre_destino de los manifiestos)
y le hace una actualización PARCIAL de metadatos: solo cambia "sede", el resto queda igual.
Corre en el Nodo 10 (clave en ~/.dify_key). No usar el chat mientras corre.

Uso (desde 07_prototipo_dify, con el venv activado):
  python actualizar_sede.py --prueba      # no cambia nada: muestra cuántos se actualizarían y por sede
  python actualizar_sede.py               # actualiza
"""
import argparse, csv, os, sys
from collections import Counter

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import subir_a_dify as s  # noqa: E402

AMP = os.path.join(AQUI, "..", "08_ampliacion_memoria_participacion", "datos")
DBS = [os.path.join(AQUI, "datos", "DB_prototipo_INCLUIR_2011-2021.xlsx"),
       os.path.join(AMP, "DB_ampliacion_INCLUIR_2011-2021.xlsx"),
       os.path.join(AMP, "DB_ampliacion_POSIBLE_FINAL_2011-2021.xlsx"),
       os.path.join(AQUI, "datos", "DB_agrario_POSIBLE_FINAL_2011-2021.xlsx")]
MANIFIESTOS = [os.path.join(AQUI, "datos", "manifiesto_descarga.csv"),
               os.path.join(AMP, "manifiesto_ampliacion.csv"),
               os.path.join(AMP, "manifiesto_posibles_final.csv"),
               os.path.join(AQUI, "datos", "manifiesto_agrario_posibles_final.csv")]

ap = argparse.ArgumentParser()
ap.add_argument("--prueba", action="store_true", help="no cambia nada")
ap.add_argument("--nombre-base", default=s.NOMBRE_BASE)
a = ap.parse_args()
s.NOMBRE_BASE = a.nombre_base

sede = {}
for f in DBS:
    for _, r in pd.read_excel(f, dtype=str).fillna("").iterrows():
        sede[r["ID"].strip()] = s.sede_normalizada(r)
id_de = {}
for f in MANIFIESTOS:
    with open(f, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            if r.get("nombre_destino"):
                id_de[r["nombre_destino"]] = r["id"].strip()
print(f"Sedes calculadas: {len(sede)} ítems | archivos en manifiestos: {len(id_de)}")

s.S.headers["Authorization"] = f"Bearer {s.leer_clave()}"
base_id = s.obtener_o_crear_base()
campos = s.asegurar_metadatos(base_id)
docs = s.documentos_base(base_id)
print(f"Documentos en la base: {len(docs)}")

plan, sin = [], []
for nombre, (doc_id, _) in docs.items():
    i = id_de.get(nombre)
    if i and i in sede:
        plan.append((doc_id, nombre, sede[i]))
    else:
        sin.append(nombre)
print(f"A actualizar: {len(plan)} | sin cruzar: {len(sin)}")
print("Por sede:", dict(Counter(x[2] for x in plan).most_common()))
for n in sin[:20]:
    print("  sin cruzar:", n[:90])
if a.prueba:
    raise SystemExit("Prueba: no se cambió nada.")

ok = err = 0
for k, (doc_id, nombre, valor) in enumerate(plan, 1):
    st, j = s.poner_metadatos(base_id, doc_id, campos, {"sede": valor})
    if st == 200:
        ok += 1
    else:
        err += 1
        print(f"  ERROR {nombre[:60]}: {st} {str(j)[:120]}")
    if k % 100 == 0 or k == len(plan):
        print(f"  {k}/{len(plan)} | ok {ok} | errores {err}", flush=True)
print(f"Listo. Actualizados {ok} | errores {err} | sin cruzar {len(sin)}")
