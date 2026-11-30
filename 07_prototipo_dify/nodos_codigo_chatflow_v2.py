"""
Código de los nodos "Code" (Python 3) del Chatflow v2 del chatbot de paz (filtros de año y tipo).
Cada nodo Code tiene su propia función main(); generar_dsl_chatflow_v2.py las separa por los bloques "# =====".

Flujo v2:
  Inicio (anio_desde, anio_hasta, tipo, sede: listas desplegables opcionales)
    → [Code 0: preparar_filtros]
    → IF/ELSE "¿Qué filtros eligió?"
         tipo y sede → Buscar (año + tipo + sede)    solo tipo → Buscar (año + tipo)
         solo sede → Buscar (año + sede)             ninguno → Buscar (solo año)
    → Unir resultados (agregador de variables)
    → [Code 1: armar_contexto]
    → IF/ELSE "¿Encontró documentos?"
         no → Respuesta fija (sin gastar el LLM)
         sí → LLM → [Code 2: anexar_fuentes] → Respuesta

El año siempre se filtra (por defecto 2011-2021): todos los documentos de la base tienen año.
El tipo de la base está desordenado; cada opción del filtro busca un pedazo de texto común ("contiene").
La sede es la corregida por sede_normalizada() de subir_a_dify.py (actualizar_sede.py para lo ya subido).
"""

# =====================================================================
# CODE 0 — preparar_filtros
# Entradas: anio_desde, anio_hasta, tipo, sede (string; vacías/None si el usuario no eligió nada)
# Salidas:  desde, hasta (number), tipo_clave, sede_clave (string, "" = todos), resumen (string)
# =====================================================================
def main(anio_desde: str, anio_hasta: str, tipo: str, sede: str) -> dict:
    MIN, MAX = 2011, 2021
    # opción que ve el usuario → texto que contiene el campo "tipo" de la base
    CLAVES = {
        "Tesis de maestría": "Maestría",          # Trabajo de grado - Maestría (también con raya larga)
        "Tesis de doctorado": "Doctorado",        # Trabajo de grado - Doctorado
        "Trabajo de grado de pregrado": "Pregrado",
        "Libros y capítulos": "Libro",           # Libro, Libro completo, Capítulo - Parte de Libro
        "Artículos de revista": "evista",        # Artículo de revista, Revista
    }
    # opción que ve el usuario → texto que contiene el campo "sede" (ya normalizado)
    SEDES = {
        "Bogotá": "Bogotá",
        "Medellín": "Medellín",
        "Manizales": "Manizales",
        "Palmira": "Palmira",
        "Presencia Nacional (Amazonía, Caribe, Orinoquía)": "Presencia Nacional",
        "Nivel nacional (colecciones sin sede)": "Nivel nacional",
    }

    def anio(v, defecto):
        try:
            n = int(str(v).strip()[:4])
            return n if MIN <= n <= MAX else defecto
        except Exception:
            return defecto

    desde, hasta = anio(anio_desde, MIN), anio(anio_hasta, MAX)
    if desde > hasta:
        desde, hasta = hasta, desde
    t = (tipo or "").strip()
    clave = CLAVES.get(t, "")
    sd = (sede or "").strip()
    sede_clave = SEDES.get(sd, "")

    partes = []
    if (desde, hasta) != (MIN, MAX):
        partes.append(f"años {desde}-{hasta}" if desde != hasta else f"año {desde}")
    if clave:
        partes.append(f"tipo: {t}")
    if sede_clave:
        partes.append(f"sede: {sd}")
    return {"desde": desde, "hasta": hasta, "tipo_clave": clave, "sede_clave": sede_clave,
            "resumen": ", ".join(partes)}


# =====================================================================
# CODE 1 — armar_contexto
# Entradas: result (array[object]) ← salida del agregador "Unir resultados";  filtros (string) ← resumen del Code 0
# Salidas:  contexto (string), fuentes (string, JSON), n_fuentes (number), aviso_vacio (string)
# =====================================================================
def main(result: list, filtros: str) -> dict:
    import json

    def meta_de(item):
        m = item.get("metadata") or {}
        dm = m.get("doc_metadata") or {}          # metadatos propios (los 13 campos que subió subir_a_dify.py)
        junto = dict(m)
        junto.update(dm)
        return junto

    docs = {}      # agrupa fragmentos por documento: un número [n] por documento, no por fragmento
    orden = []
    for item in result or []:
        m = meta_de(item)
        # por ítem del repositorio (no por PDF): un libro partido en varios PDF es UNA sola fuente
        clave = m.get("id_repositorio") or m.get("document_id") or m.get("document_name") or item.get("title")
        if clave not in docs:
            docs[clave] = {
                "titulo": m.get("titulo") or item.get("title") or m.get("document_name") or "Documento sin título",
                "autor": m.get("autor") or "",
                "anio": m.get("anio") or "",
                "tipo": m.get("tipo") or "",
                "link": m.get("link_repositorio") or "",
                "fragmentos": [],
            }
            orden.append(clave)
        docs[clave]["fragmentos"].append((item.get("content") or "").strip())

    bloques, fuentes = [], []
    for n, clave in enumerate(orden, start=1):
        d = docs[clave]
        anio = str(d["anio"]).split(".")[0] if d["anio"] != "" else ""
        cabecera = f"[{n}] {d['titulo']}"
        detalles = ", ".join(x for x in [d["autor"], anio, d["tipo"]] if x)
        if detalles:
            cabecera += f" — {detalles}"
        texto = "\n...\n".join(f for f in d["fragmentos"] if f)
        bloques.append(f"{cabecera}\n{texto}")
        fuentes.append({"n": n, "titulo": d["titulo"], "autor": d["autor"], "anio": anio, "link": d["link"]})

    contexto = "\n\n========\n\n".join(bloques) if bloques else "(No se recuperó ningún documento.)"
    if filtros:
        aviso = (f"No encontré documentos sobre eso con los filtros elegidos ({filtros}). "
                 "Prueba ampliar el rango de años o quitar algún filtro. "
                 "Los filtros se aplican al iniciar una conversación nueva.")
    else:
        aviso = ("No encontré documentos del repositorio relacionados con tu pregunta. "
                 "Prueba reformularla con otras palabras o de forma más concreta.")
    return {"contexto": contexto, "fuentes": json.dumps(fuentes, ensure_ascii=False), "n_fuentes": len(fuentes),
            "aviso_vacio": aviso}


# =====================================================================
# CODE 2 — anexar_fuentes (como en la v1, pero sin sugerencias cuando no citó nada)
# Entradas: respuesta (string) ← texto del LLM;  fuentes (string) ← salida "fuentes" del Code 1
# Salida:   final (string)  → va al nodo Respuesta
# Si el modelo no citó ninguna fuente (= no encontró información), se descartan sus sugerencias:
# serían a ciegas. La UI deja entonces las de la respuesta anterior.
# =====================================================================
def main(respuesta: str, fuentes: str) -> dict:
    import json, re

    texto = respuesta or ""
    texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.S).strip()

    sugerencias = []
    m = re.search(r"\n?\**SUGERENCIAS\**\s*:\s*(.+)\s*$", texto, flags=re.S | re.I)
    if m:
        sugerencias = [x.strip(" -•*\n\"") for x in re.split(r"\||\n", m.group(1)) if x.strip(" -•*\n\"")][:3]
        # los números [n] cambian en cada respuesta: en una sugerencia no le dicen nada al usuario
        sugerencias = [re.sub(r"\s*\[\d+(?:\s*,\s*\d+)*\]", "", x) for x in sugerencias]
        sugerencias = [re.sub(r"\s+(según|en)\s+(el\s+)?documento(?=[\s?.,]|$)", "", x).strip() for x in sugerencias]
        texto = texto[:m.start()].rstrip()

    try:
        lista = json.loads(fuentes or "[]")
    except Exception:
        lista = []
    por_n = {f["n"]: f for f in lista}

    citados = []
    for c in re.finditer(r"\[(\d+(?:\s*,\s*\d+)*)\]", texto):
        for x in c.group(1).split(","):
            k = int(x.strip())
            if k in por_n and k not in citados:
                citados.append(k)

    final = texto
    if citados:                       # sin citas válidas → sin lista de fuentes
        lineas = []
        for k in citados:
            f = por_n[k]
            ref = f"**[{k}]** {f['titulo']}"
            extra = ", ".join(x for x in [f.get("autor", ""), f.get("anio", "")] if x)
            if extra:
                ref += f" ({extra})"
            if f.get("link"):
                ref += f" — [Ver en el Repositorio UNAL]({f['link']})"
            lineas.append(ref)
        final += "\n\n---\n**Fuentes**\n\n" + "\n\n".join(lineas)
    if sugerencias and citados:
        final += "\n\n<!--sugerencias:" + json.dumps(sugerencias, ensure_ascii=False) + "-->"
    return {"final": final}
