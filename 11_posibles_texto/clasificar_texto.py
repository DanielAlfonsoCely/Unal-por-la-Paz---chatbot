"""
Clasifica documentos con un modelo local de Ollama usando título + resumen + EXTRACTO del PDF
(salida de extraer_texto.py). Basado en 08_ampliacion_memoria_participacion/clasificar_ia.py.
Reanudable: guarda cada resultado en el .jsonl apenas sale; si se corta, se vuelve a correr el mismo comando.

Ejemplos (en el Nodo 10, desde esta carpeta, Ollama con paralelo 1 y ctx 16k):
  # AJUSTE de la muestra (ids sacados por evaluar_muestra.py --ids)
  python clasificar_texto.py ../08_ampliacion_memoria_participacion/datos/DB_ampliacion_POSIBLE_2011-2021.xlsx \
      --prompt prompt_mempol_texto --extractos datos/extractos_posibles.jsonl --ids datos/ids_AJUSTE.txt \
      --salida datos/mempol_texto_AJUSTE.jsonl
  # Todos los POSIBLE
  python clasificar_texto.py ../08_ampliacion_memoria_participacion/datos/DB_ampliacion_POSIBLE_2011-2021.xlsx \
      --prompt prompt_mempol_texto --extractos datos/extractos_posibles.jsonl --salida datos/mempol_texto_todos.jsonl
"""
import argparse, importlib, json, re, sys, threading, time, unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

ap = argparse.ArgumentParser()
ap.add_argument("entrada", help="Excel o CSV con los documentos (columnas ID, Título, Resumen)")
ap.add_argument("--prompt", required=True, help="módulo del prompt, ej. prompt_mempol_texto")
ap.add_argument("--extractos", default=None, help=".jsonl de extraer_texto.py")
ap.add_argument("--ids", default=None, help="archivo .txt con los ID a clasificar (uno por línea)")
ap.add_argument("--modelo", default="gemma4:31b-it-qat")
ap.add_argument("--url", default="http://localhost:11434")
ap.add_argument("--paralelo", type=int, default=1)
ap.add_argument("--num-ctx", type=int, default=16384)
ap.add_argument("--temperatura", type=float, default=0.0)
ap.add_argument("--semilla", type=int, default=2026)
ap.add_argument("--min-resumen", type=int, default=100, help="si no hay extracto y el resumen es más corto → REVISAR")
ap.add_argument("--limite", type=int, default=None)
ap.add_argument("--salida", required=True)
ap.add_argument("--cada", type=int, default=10)
ap.add_argument("--solo-excel", action="store_true")
args = ap.parse_args()
P = importlib.import_module(args.prompt)

ruta = Path(args.entrada)
df = pd.read_excel(ruta) if ruta.suffix.lower().startswith(".xls") else pd.read_csv(ruta, encoding="utf-8-sig")
df["_id"] = df["ID"].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
df["_titulo"] = df["Título"].fillna("").astype(str).str.strip()
df["_resumen"] = df["Resumen"].fillna("").astype(str).str.strip()
assert df["_id"].is_unique
if args.ids:
    quiero = {l.strip() for l in open(args.ids, encoding="utf-8") if l.strip()}
    df = df[df["_id"].isin(quiero)].copy()
    print(f"Filtrado por {args.ids}: {len(df)} documentos (pedidos {len(quiero)})")

EXT = {}
if args.extractos:
    for l in open(args.extractos, encoding="utf-8"):
        if l.strip():
            r = json.loads(l); EXT[str(r["id"])] = r

salida = Path(args.salida)
hechos = {}
if salida.exists():
    for l in salida.read_text(encoding="utf-8").splitlines():
        if l.strip():
            r = json.loads(l); hechos[r["id"]] = r


def norm(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


RX_A = re.compile("|".join(P.NIVEL_A), re.I) if P.NIVEL_A else None


def llamar(msg):
    cuerpo = {"model": args.modelo,
              "messages": [{"role": "system", "content": P.SISTEMA}, {"role": "user", "content": msg}],
              "format": P.ESQUEMA, "stream": False, "think": False, "keep_alive": "24h",
              "options": {"num_ctx": args.num_ctx, "temperature": args.temperatura, "seed": args.semilla}}
    r = requests.post(f"{args.url}/api/chat", json=cuerpo, timeout=1800)
    r.raise_for_status()
    return r.json()


def clasificar(fila):
    t0 = time.time()
    ex = EXT.get(fila["_id"], {})
    extracto = ex.get("texto", "") or ""
    base = {"id": fila["_id"], "titulo": fila["_titulo"], "modelo": args.modelo, "prompt": P.VERSION_PROMPT,
            "fecha": datetime.now().isoformat(timespec="seconds"),
            "extracto_estado": ex.get("estado", "sin_extracto"), "extracto_chars": len(extracto),
            "extracto_partes": ex.get("partes", [])}
    if not extracto and len(fila["_resumen"]) < args.min_resumen:
        return {**base, "decision_final": "REVISAR", "decision_modelo": None, "banderas": ["sin_texto"], "segundos": 0}
    ultimo = None
    for _ in range(3):
        try:
            resp = llamar(P.mensaje_usuario(fila["_titulo"], fila["_resumen"], extracto))
            c = resp["message"]["content"]
            m = re.search(r"\{.*\}", c, re.S)
            j = json.loads(m.group(0) if m else c)
            break
        except Exception as e:
            ultimo = f"{type(e).__name__}: {e}"; time.sleep(3)
    else:
        return {**base, "decision_final": "REVISAR", "decision_modelo": None, "banderas": ["error"], "error": ultimo,
                "segundos": round(time.time() - t0, 1)}
    banderas = []
    texto = norm(fila["_titulo"] + " " + fila["_resumen"] + " " + extracto)
    evid = [e for e in j.get("evidencia", []) if str(e).strip()]
    ok = [e for e in evid if norm(e) and norm(e) in texto]
    if len(ok) < len(evid): banderas.append("cita_no_encontrada")
    dec, via = (P.decidir(j) if hasattr(P, "decidir") else (j.get("decision"), ""))
    terminos = sorted({x.group(0).lower() for x in RX_A.finditer(fila["_titulo"] + " " + fila["_resumen"])}) if RX_A else []
    if RX_A and dec == "EXCLUIR" and terminos and "POSIBLE" in P.ESQUEMA["properties"]["decision"]["enum"]:
        dec = "POSIBLE"; banderas.append("red_nivel_A")
    if not extracto: banderas.append("solo_resumen")
    if resp.get("prompt_eval_count", 0) >= args.num_ctx * 0.95: banderas.append("contexto_casi_lleno")
    return {**base, **j, "decision_modelo": j.get("decision"), "decision_final": dec, "via": via, "terminos_nivel_A": terminos,
            "citas_ok": len(ok), "citas_total": len(evid), "banderas": banderas,
            "tokens_entrada": resp.get("prompt_eval_count"), "tokens_salida": resp.get("eval_count"),
            "segundos": round(time.time() - t0, 1)}


def excel():
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment
    res = [json.loads(l) for l in salida.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not res: print("No hay resultados todavía"); return
    info = df.set_index("_id")
    wb = Workbook(); ws = wb.active; ws.title = "Resultados"
    extra = getattr(P, "COLUMNAS_EXCEL", [])
    cols = (["ID", "Título", "Decisión IA"] + [n for n, _ in extra] +
            ["Conflicto/paz", "Colombia", "Tema central", "Motivo", "Evidencia", "Extracto", "Banderas", "Link", "Resumen"])
    ws.append(cols)
    orden = {"INCLUIR": 0, "AMPLIO": 1, "POSIBLE": 2, "REVISAR": 3, "EXCLUIR": 4}
    for r in sorted(res, key=lambda r: orden.get(r["decision_final"], 9)):
        link = info.at[r["id"], "Link repositorio"] if (r["id"] in info.index and "Link repositorio" in info.columns) else ""
        resu = info.at[r["id"], "_resumen"] if r["id"] in info.index else ""
        vals = []
        for _, k in extra:
            v = r.get(k)
            vals.append("Sí" if v is True else ("No" if v is False else ("; ".join(v) if isinstance(v, list) else v)))
        ws.append([r["id"], r.get("titulo"), r["decision_final"]] + vals +
                  ["Sí" if r.get("vinculo_conflicto_paz") else "No", r.get("colombia"), r.get("tema_central"),
                   r.get("motivo"), "\n".join(r.get("evidencia", []) or []),
                   f"{r.get('extracto_estado')} ({r.get('extracto_chars', 0)} car.; {', '.join(r.get('extracto_partes') or [])})",
                   ", ".join(r.get("banderas", [])), "" if pd.isna(link) else str(link), str(resu)[:32000]])
    for i, c in enumerate(ws[1], 1):
        c.font = Font(name="Calibri", bold=True)
        ws.column_dimensions[c.column_letter].width = {2: 45, 7: 40, 8: 45, 9: 45, 13: 70}.get(i, 13)
    for fila in ws.iter_rows(min_row=2):
        for c in fila: c.font = Font(name="Calibri"); c.alignment = Alignment(vertical="top", wrap_text=True)
    ws.freeze_panes = "C2"
    s = wb.create_sheet("Resumen")
    cnt = Counter(r["decision_final"] for r in res)
    s.append(["Total", len(res)])
    for k in ["INCLUIR", "AMPLIO", "POSIBLE", "EXCLUIR", "REVISAR"]:
        if cnt.get(k): s.append([k, cnt[k]])
    s.append([]); s.append(["Extracto"])
    for k, v in Counter(r.get("extracto_estado") for r in res).most_common(): s.append([k, v])
    s.append([]); s.append(["Banderas"])
    for k, v in Counter(b for r in res for b in r.get("banderas", [])).most_common(): s.append([k, v])
    s.append([]); s.append(["Prompt", P.VERSION_PROMPT]); s.append(["Modelo", args.modelo]); s.append(["Contexto", args.num_ctx])
    s.column_dimensions["A"].width = 25
    wb.save(salida.with_suffix(".xlsx")); print(f"Excel guardado: {salida.with_suffix('.xlsx')}")


if args.solo_excel:
    excel(); sys.exit()

pend = df[~df["_id"].isin(hechos)]
if args.limite: pend = pend.head(args.limite)
total, ya = len(df), len(hechos)
con_ext = sum(1 for i in df["_id"] if EXT.get(i, {}).get("texto"))
print(f"{total} documentos ({con_ext} con extracto) | ya clasificados: {ya} | por clasificar: {len(pend)}")
print(f"Modelo {args.modelo} | paralelo={args.paralelo} | contexto={args.num_ctx} | prompt {P.VERSION_PROMPT}")
requests.get(f"{args.url}/api/tags", timeout=10).raise_for_status()

lock = threading.Lock()
conteo = Counter(r["decision_final"] for r in hechos.values())
inicio = time.time(); n_ses = 0; ult = 0


def fmt(seg):
    h, m = divmod(int(seg) // 60, 60)
    return f"{h} h {m:02d} min" if h else f"{m} min"


def avance(forzar=False):
    global ult
    if not forzar and n_ses % args.cada and time.time() - ult < 60: return
    ult = time.time()
    spd = (time.time() - inicio) / n_ses if n_ses else 0
    print(f"[{datetime.now():%H:%M}] {ya + n_ses}/{total} | {spd:.1f} s/doc | faltan ~{fmt((len(pend) - n_ses) * spd)} | "
          + " · ".join(f"{k} {v}" for k, v in sorted(conteo.items())), flush=True)


with open(salida, "a", encoding="utf-8") as f, ThreadPoolExecutor(max_workers=args.paralelo) as ex:
    futuros = [ex.submit(clasificar, fila) for _, fila in pend.iterrows()]
    try:
        for fu in as_completed(futuros):
            r = fu.result()
            with lock:
                f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
                n_ses += 1; conteo[r["decision_final"]] += 1
                if "error" in r.get("banderas", []): print(f"  ! error en {r['id']}: {r.get('error')}", flush=True)
                avance()
    except KeyboardInterrupt:
        print("\nDetenido. Lo hecho quedó guardado; vuelve a correr el mismo comando para seguir.")
        for fu in futuros: fu.cancel()
        raise SystemExit
avance(forzar=True)
print(f"Listo en {fmt(time.time() - inicio)}")
excel()
