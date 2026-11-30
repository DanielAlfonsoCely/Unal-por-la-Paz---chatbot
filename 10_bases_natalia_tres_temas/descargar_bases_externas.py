"""
Descarga automática de los documentos de las bases externas que se pueden bajar solos
(manifiesto_descarga_bases.csv, armado por armar_manifiesto_bases.py). Correr en el Nodo 10.

Por vía:
  - AUTO revistas UNAL (OJS 3.4): abre la página del artículo, toma la meta
    citation_pdf_url (o el primer galley PDF) y cambia /article/view/ por /article/download/.
  - AUTO repositorio UNAL (handle o items/uuid): API de DSpace (bffrepositorio) ->
    bundle ORIGINAL -> primer PDF -> /content.
  - AUTO PDF directo: baja el link tal cual.
Solo guarda el archivo si empieza por %PDF. Nombre: NNNN.pdf (N.º del Excel).
Reanudable: si NNNN.pdf ya existe, lo salta.

Uso (desde 10_bases_natalia_tres_temas, con el venv de ~/prueba_nodo10):
  python descargar_bases_externas.py --prueba     # 6 (2 de cada vía)
  python descargar_bases_externas.py              # todos
Salidas: ~/pdfs_bases_externas/ y datos/resultados_descarga_bases.csv
"""
import argparse
import csv
import html
import os
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import requests

AQUI = Path(__file__).resolve().parent
MANIFIESTO = AQUI / "datos" / "manifiesto_descarga_bases.csv"
RESULTADOS = AQUI / "datos" / "resultados_descarga_bases.csv"
CARPETA = Path.home() / "pdfs_bases_externas"
API = "https://bffrepositorio.unal.edu.co/server/api"
TIMEOUT = (15, 120)
PAUSA = 1.0

s = requests.Session()
s.headers["User-Agent"] = ("Mozilla/5.0 (X11; Linux x86_64) UNAL-por-la-Paz-chatbot/1.0 "
                           "(descarga de documentos del piloto)")


def pdf_ojs(url):
    """Devuelve la URL de descarga del PDF de un artículo OJS."""
    m = re.search(r"(.*/article/)(view|download)/(\d+)/(\d+)", url)
    if m:  # el link ya trae el galley
        return f"{m.group(1)}download/{m.group(3)}/{m.group(4)}"
    r = s.get(url, timeout=TIMEOUT)
    r.raise_for_status()
    m = re.search(r'<meta[^>]+name="citation_pdf_url"[^>]+content="([^"]+)"', r.text)
    if not m:
        m = re.search(r'href="([^"]*/article/view/\d+/\d+)"[^>]*class="[^"]*pdf', r.text)
    if not m:
        raise ValueError("ojs_sin_pdf")
    return html.unescape(m.group(1)).replace("/article/view/", "/article/download/")


def jget(url):
    r = s.get(url, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def pdf_repo(url):
    """Handle, items/uuid o bitstream del repositorio UNAL -> URL /content del PDF."""
    if "/bitstreams/" in url or url.endswith("/content"):
        return url
    m = re.search(r"handle/(unal/\d+)", url)
    if m:
        item = jget(f"{API}/pid/find?id={m.group(1)}")
    else:
        m = re.search(r"items/([0-9a-f-]{36})", url)
        if not m:
            raise ValueError("repo_url_rara")
        item = jget(f"{API}/core/items/{m.group(1)}")
    bundles = jget(item["_links"]["bundles"]["href"])["_embedded"]["bundles"]
    orig = [b for b in bundles if b["name"] == "ORIGINAL"]
    if not orig:
        raise ValueError("repo_sin_original")
    bits = jget(orig[0]["_links"]["bitstreams"]["href"])["_embedded"]["bitstreams"]
    pdfs = [b for b in bits if b["name"].lower().endswith(".pdf")] or bits
    if not pdfs:
        raise ValueError("repo_sin_archivos")
    return pdfs[0]["_links"]["content"]["href"]


def bajar(url, destino):
    parcial = destino.with_suffix(".part")
    with s.get(url, stream=True, timeout=TIMEOUT, allow_redirects=True) as r:
        if r.status_code != 200:
            raise ValueError(f"http_{r.status_code}")
        with open(parcial, "wb") as f:
            for b in r.iter_content(1024 * 256):
                f.write(b)
    with open(parcial, "rb") as f:
        if f.read(5) != b"%PDF-":
            parcial.unlink()
            raise ValueError("no_es_pdf")
    os.replace(parcial, destino)
    return destino.stat().st_size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prueba", action="store_true")
    args = ap.parse_args()
    with open(MANIFIESTO, newline="", encoding="utf-8-sig") as f:
        filas = list(csv.DictReader(f))
    if args.prueba:
        vistas, sel = {}, []
        for x in filas:
            clave = x["via"].split(" (")[0]
            if vistas.get(clave, 0) < 2:
                vistas[clave] = vistas.get(clave, 0) + 1
                sel.append(x)
        filas = sel
    CARPETA.mkdir(exist_ok=True)
    hechos = set()
    if RESULTADOS.exists():
        with open(RESULTADOS, newline="", encoding="utf-8-sig") as f:
            hechos = {r["n"] for r in csv.DictReader(f) if r["estado"] in ("ok", "ya_estaba")}
    nuevo = not RESULTADOS.exists()
    out = open(RESULTADOS, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8")
    w = csv.DictWriter(out, fieldnames=["n", "via", "estado", "detalle", "url_pdf", "bytes", "hora"])
    if nuevo:
        w.writeheader()
    cuenta = {"ok": 0, "ya_estaba": 0, "error": 0}
    print(f"A descargar: {len(filas)} en {CARPETA}/")
    for i, x in enumerate(filas, 1):
        destino = CARPETA / f"{int(x['n']):04d}.pdf"
        reg = {"n": x["n"], "via": x["via"], "estado": "", "detalle": "", "url_pdf": "", "bytes": "",
               "hora": time.strftime("%Y-%m-%d %H:%M:%S")}
        if destino.exists() or x["n"] in hechos:
            reg["estado"] = "ya_estaba"
        else:
            time.sleep(PAUSA)
            try:
                if x["via"].startswith("AUTO revistas"):
                    u = pdf_ojs(x["url"])
                elif x["via"].startswith("AUTO repositorio"):
                    u = pdf_repo(x["url"])
                else:
                    u = x["url"]
                reg["url_pdf"] = u
                reg["bytes"] = bajar(u, destino)
                reg["estado"] = "ok"
            except Exception as e:  # cualquier fallo queda para el Excel de "a mano"
                reg["estado"] = "error"
                reg["detalle"] = str(e)[:120] if isinstance(e, ValueError) else type(e).__name__
        cuenta[reg["estado"]] += 1
        w.writerow(reg)
        out.flush()
        if reg["estado"] == "error":
            print(f"  ERROR {x['n']} ({x['via']}): {reg['detalle']}")
        if args.prueba or i % 20 == 0 or i == len(filas):
            print(f"  {i}/{len(filas)} | ok {cuenta['ok']} | ya estaban {cuenta['ya_estaba']} | "
                  f"errores {cuenta['error']}", flush=True)
    out.close()
    print(f"Listo. Detalle en {RESULTADOS.relative_to(AQUI)}")


if __name__ == "__main__":
    main()
