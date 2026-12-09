"""
v4 (9-dic): igual a la v3, salvo que los filtros llegan al final de la PREGUNTA (marca de la UI v5, FILTROS_EN_PREGUNTA)
y no en los inputs del Inicio, que Dify congela en la primera pregunta: así se pueden cambiar en plena conversación.
Cambian el CODE 4 (lee y quita la marca de filtros) y el CODE 3 (la quita de la consulta reescrita, por si acaso).

Código de los nodos "Code" (Python 3) del Chatflow v2 del chatbot de paz (filtros de año y tipo).
Cada nodo Code tiene su propia función main(); generar_dsl_chatflow_v2.py las separa por los bloques "# =====".

Flujo v2:
  Inicio (anio_desde, anio_hasta, tipo, sede: listas desplegables opcionales)
    → [Code 0: preparar_filtros]
    → IF/ELSE "¿Qué filtros eligió?"
         tipo y sede → Buscar (año + tipo + sede)    solo tipo → Buscar (año + tipo)
         solo sede → Buscar (año + sede)             ninguno → Buscar (solo año)
    → Unir resultados (agregador de variables)
  En paralelo desde Code 0: Buscar contexto general (base "Contexto paz", sin filtros, máx. 2 fragmentos y solo si
  pasan el umbral de puntaje del nodo) — 30-nov
    → [Code 1: armar_contexto] (espera las dos búsquedas)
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
#           contexto_general (array[object]) ← "Buscar contexto general" (base "Contexto paz"; puede venir vacío)
# Salidas:  contexto (string, documentos UNAL [1]..), contexto_ref (string, documentos de contexto [A]..),
#           fuentes (string, JSON), n_fuentes (number: UNAL + contexto), aviso_vacio (string)
# =====================================================================
def main(result: list, filtros: str, contexto_general: list) -> dict:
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

    contexto = "\n\n========\n\n".join(bloques) if bloques else "(No se recuperó ningún documento del repositorio UNAL.)"

    # documentos de contexto general (no hacen parte del repositorio UNAL): letras [A], [B] para no confundirlos con los [n]
    refs, orden_r = {}, []
    for item in contexto_general or []:
        m = meta_de(item)
        clave = m.get("document_id") or m.get("document_name") or item.get("title")
        if clave not in refs:
            refs[clave] = {"titulo": m.get("titulo") or item.get("title") or "Documento de contexto",
                           "autor": m.get("autor") or "", "anio": m.get("anio") or "",
                           "link": m.get("link_repositorio") or "", "fragmentos": []}
            orden_r.append(clave)
        refs[clave]["fragmentos"].append((item.get("content") or "").strip())
    bloques_r = []
    for i, clave in enumerate(orden_r):
        d, letra = refs[clave], "ABCDEFGH"[i]
        anio = str(d["anio"]).split(".")[0] if d["anio"] != "" else ""
        detalles = ", ".join(x for x in [d["autor"], anio] if x)
        cab = f"[{letra}] {d['titulo']}" + (f" — {detalles}" if detalles else "")
        bloques_r.append(cab + "\n" + "\n...\n".join(f for f in d["fragmentos"] if f))
        fuentes.append({"n": letra, "titulo": d["titulo"], "autor": d["autor"], "anio": anio, "link": d["link"],
                        "contexto": True})
    contexto_ref = "\n\n========\n\n".join(bloques_r) if bloques_r else "(Ninguno para esta pregunta.)"
    if filtros:
        aviso = (f"No encontré documentos sobre eso con los filtros elegidos ({filtros}). "
                 "Prueba ampliar el rango de años o quitar algún filtro. "
                 "Los filtros se aplican al iniciar una conversación nueva.")
    else:
        aviso = ("No encontré documentos del repositorio relacionados con tu pregunta. "
                 "Prueba reformularla con otras palabras o de forma más concreta.")
    return {"contexto": contexto, "contexto_ref": contexto_ref, "fuentes": json.dumps(fuentes, ensure_ascii=False),
            "n_fuentes": len(fuentes), "aviso_vacio": aviso}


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
    por_n = {str(f["n"]): f for f in lista}   # "1", "2"... (UNAL) y "A", "B" (contexto general)

    # 1-dic: a veces gemma inventa citas que no existen ([21], [23], [34]...). Se quitan las que no corresponden a
    # ninguna fuente; en un grupo [1, 21] queda solo [1].
    def _validas(mt):
        ks = [x.strip() for x in mt.group(1).split(",") if x.strip() in por_n]
        return f" [{', '.join(ks)}]" if ks else ""
    texto = re.sub(r"\s*\[((?:\d+|[A-H])(?:\s*,\s*(?:\d+|[A-H]))*)\](?!\()", _validas, texto)

    citados = []
    for c in re.finditer(r"\[((?:\d+|[A-H])(?:\s*,\s*(?:\d+|[A-H]))*)\]", texto):
        for x in c.group(1).split(","):
            k = x.strip()
            if k in por_n and k not in citados:
                citados.append(k)

    def autores(a):
        partes = [x.strip() for x in (a or "").split("/") if x.strip()]
        return " / ".join(partes[:3]) + (" y otros" if len(partes) > 3 else "")   # 30-nov: 40 autores no caben

    def linea(k, texto_link):
        f = por_n[k]
        ref = f"**[{k}]** {f['titulo']}"
        extra = ", ".join(x for x in [autores(f.get("autor", "")), f.get("anio", "")] if x)
        if extra:
            ref += f" ({extra})"
        if f.get("link"):
            ref += f" — [{texto_link}]({f['link']})"
        return ref

    final = texto
    unal = [k for k in citados if k.isdigit()]         # en el orden en que se citan (como antes)
    refs = sorted(k for k in citados if not k.isdigit())
    if unal:                          # sin citas válidas → sin lista de fuentes
        final += "\n\n---\n**Fuentes**\n\n" + "\n\n".join(linea(k, "Ver en el Repositorio UNAL") for k in unal)
    if refs:
        final += ("\n\n" if unal else "\n\n---\n") + "**Documentos de referencia** (contexto general, no hacen " \
                 "parte del repositorio UNAL)\n\n" + "\n\n".join(linea(k, "Ver documento") for k in refs)
    if sugerencias and citados:
        final += "\n\n<!--sugerencias:" + json.dumps(sugerencias, ensure_ascii=False) + "-->"
    return {"final": final}


# =====================================================================
# CODE 3 — leer_pregunta (1-dic). Va después del LLM "Preparar pregunta" (el primero del flujo).
# Entradas: texto (string) ← salida del LLM "Preparar pregunta";  pregunta (string) ← sys.query
# Salidas:  tema ("si" | "no" | "saludo"), consulta (string: la pregunta reescrita con el historial, para buscar),
#           aviso (string: respuesta fija cuando tema no es "si")
# Si el LLM no respeta el formato, se sigue como antes: tema "si" y se busca con la pregunta original.
# =====================================================================
def main(texto: str, pregunta: str) -> dict:
    import re

    t = re.sub(r"<think>.*?</think>", "", texto or "", flags=re.S)
    m_tema = re.search(r"TEMA\s*:\s*\**\s*([A-ZÁÉÍÓÚa-záéíóú]+)", t)
    m_cons = re.search(r"CONSULTA\s*:\s*(.+)", t)
    v = (m_tema.group(1) if m_tema else "SI").strip().upper()
    tema = "no" if v == "NO" else ("saludo" if v.startswith("SALUDO") else "si")
    consulta = (m_cons.group(1).strip().strip('"*').strip() if m_cons else "") or (pregunta or "")
    # v4: la marca de filtros no es parte de la pregunta (por si el LLM la copió en la CONSULTA)
    consulta = re.sub(r"\s*\[Filtros:.*?\]\s*$", "", consulta.split("\u2064")[0], flags=re.S).replace("\u2063", "").strip()
    if not consulta:
        consulta = re.sub(r"[\u2063\u2064].*", "", pregunta or "", flags=re.S).strip()

    # 2-dic: textos a partir del saludo de Natalia (el propósito es la paz; los temas del corpus irán cambiando).
    # La UI muestra debajo las preguntas sugeridas.
    quien = ("Soy el asistente de investigación de UNAL por la Paz, estoy aquí para asistir tus investigaciones y "
             "asesorar los proyectos relacionados con la construcción de paz en Colombia que decidas hacer desde "
             "cualquier área del conocimiento.")
    if tema == "saludo":
        aviso = f"¡Hola! {quien} Puedes empezar con alguna de las preguntas sugeridas."
    elif tema == "no":
        aviso = (f"Con esa pregunta no puedo ayudarte. {quien} Puedes contarme qué quieres investigar "
                 f"o empezar con alguna de las preguntas sugeridas.")
    else:
        aviso = ""
    return {"tema": tema, "consulta": consulta, "aviso": aviso}


# =====================================================================
# CODE 4 — marca_sugerida + filtros (v4, 9-dic). PRIMER nodo del flujo.
# Entradas: pregunta (string) ← sys.query
# Salidas:  sugerida ("si" | "no"), consulta (string: la pregunta sin marcas),
#           anio_desde, anio_hasta, tipo, sede (string, "" = sin ese filtro) → van al CODE 0 "Preparar filtros"
# La UI (MARCAR_SUGERIDAS=true) pega al inicio U+2063 a las preguntas de los botones: se saltan "Preparar pregunta".
# La UI v5 (FILTROS_EN_PREGUNTA=true) pega al final U+2064 + "[Filtros: desde 2015; hasta 2018; tipo ...; sede ...]"
# (solo lo elegido). Mismo formato que 09_ui_propia/lib/marcaFiltros.ts. Sin marca = sin filtros.
# =====================================================================
def main(pregunta: str) -> dict:
    import re

    q = pregunta or ""
    sugerida = "si" if q.startswith("\u2063") else "no"
    f = {"anio_desde": "", "anio_hasta": "", "tipo": "", "sede": ""}
    nombres = {"desde": "anio_desde", "hasta": "anio_hasta", "tipo": "tipo", "sede": "sede"}
    m = re.search(r"\u2064\[Filtros: (.*)\]\s*$", q, flags=re.S)
    if m:
        for p in m.group(1).split(";"):
            et, _, valor = p.strip().partition(" ")
            if et in nombres:
                f[nombres[et]] = valor.strip()
        q = q[:m.start()]
    consulta = q.replace("\u2063", "").replace("\u2064", "").strip()
    return {"sugerida": sugerida, "consulta": consulta, **f}
