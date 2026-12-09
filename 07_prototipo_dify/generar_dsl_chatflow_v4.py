"""
v4 (9-dic): Genera chatflow_paz_v4.yml = v3 con los filtros leídos de la PREGUNTA (marca de la UI v5) y no de los
inputs del Inicio, que Dify congela en la primera pregunta. Así se pueden cambiar en plena conversación.
El Inicio conserva las 4 listas solo para que la UI arme el formulario de filtros (ya no se leen).
Para probar: app NUEVA (Studio → Importar DSL) + UI v5 en el puerto 3005. Para producción: importar ENCIMA de la app
v3 (conserva conversaciones y clave) y volver a elegir las bases en los nodos de búsqueda (ver abajo).
Uso: python generar_dsl_chatflow_v4.py   → escribe chatflow_paz_v4.yml

(Docstring de la v3:)
Genera chatflow_paz_v3.yml (DSL de Dify 1.16.x, versión 0.7.0): Chatflow v3 = v2 + "Preparar pregunta" (2-dic).
Se importa como app NUEVA (la v2 sigue publicada aparte para comparar tiempos): Studio → Importar DSL.
Las preguntas de los botones (marca invisible de la UI v3) se saltan "Preparar pregunta".

Se importa como app NUEVA (la v1 queda de respaldo): Studio → Crear app → Importar DSL → subir el .yml.
El código de los nodos Code sale de nodos_codigo_chatflow_v2.py; el prompt y el modelo, de generar_dsl_chatflow.py
(v1), para que los dos chatflows respondan igual.

Flujo (1-dic: antes de todo, "Preparar pregunta" (LLM corto, memoria de 2 turnos) decide si la pregunta es del
tema y la reescribe con el historial; "Leer pregunta" (Code 3) la separa; fuera del tema o saludo → respuesta fija.
Las búsquedas usan la pregunta reescrita, leer.consulta; el LLM final sigue viendo la pregunta original):
  Inicio → Preparar pregunta → Leer pregunta → ¿Es del tema? ─no/saludo→ Respuesta fuera del tema (fija)
                                                           └sí→ Preparar filtros → ¿Qué filtros? ─tipo y sede→ Buscar (año + tipo + sede) ─┐
                                             ├solo tipo──→ Buscar (año + tipo) ────────┤
                                             ├solo sede──→ Buscar (año + sede) ────────┤
                                             └ninguno────→ Buscar (solo año) ──────────┴→ Unir ─┐
                └──(en paralelo)── Buscar contexto general (base "Contexto paz", máx. 4, umbral) ───┴→ Armar contexto
        → ¿Encontró documentos? ─no→ Respuesta sin resultados (fija, sin LLM)
                                └sí→ Redactar respuesta (LLM) → Agregar fuentes → Respuesta

Después de importar, revisar en el lienzo:
  1) En los CUATRO nodos "Buscar…": elegir la base "Prototipo paz INCLUIR 2011-2021" (el id no viaja en el DSL)
     y abrir "Filtrado de metadatos" para confirmar que siguen las condiciones (anio ≥ / ≤, tipo y sede contiene).
     Antes, en el Nodo 10: python actualizar_sede.py (sede corregida en los documentos ya subidos).
  1b) Nodo "Buscar contexto general" (30-nov): elegir a mano la base "Contexto paz" (no tiene filtros). Top K 4 y
     umbral de puntaje = SCORE_UMBRAL (si es None, el umbral queda apagado: así se calibra).
     Para conservar la clave y el link de la v2 se importa ENCIMA de la app v2: menú de la app → Importar DSL.
  2) Nodo "Redactar respuesta": modelo gemma4:31b-it-qat (plugin Ollama).
  3) Funciones: "Citas y atribuciones" apagado. Publicar y crear la clave de API de esta app.
Uso: python generar_dsl_chatflow_v2.py   → escribe chatflow_paz_v2.yml
"""
import ast
import uuid
from pathlib import Path
import yaml

AQUI = Path(__file__).parent

# --- código de los nodos (orden: Code 0, Code 1, Code 2)
partes = (AQUI / "nodos_codigo_chatflow_v4.py").read_text(encoding="utf-8").split("def main(")
CODE0, CODE1, CODE2, CODE3, CODE4 = ["def main(" + p.split("# =====")[0].rstrip() + "\n" for p in partes[1:6]]

# --- prompt y modelo de la v1 (sin ejecutar ese script, que escribe el .yml de la v1)
v1 = ast.parse((AQUI / "generar_dsl_chatflow.py").read_text(encoding="utf-8"))
const = {t.id: ast.literal_eval(n.value) for n in v1.body if isinstance(n, ast.Assign)
         for t in n.targets if isinstance(t, ast.Name) and t.id in ("PROMPT", "MODELO")}
PROMPT, MODELO = const["PROMPT"], const["MODELO"]
# Regla 8 (sugerencias) de la v2, 29-nov: preguntas para profundizar pero ANCLADAS a su documento (autor, caso,
# lugar), para que al hacer clic la búsqueda nueva vuelva a encontrar ese documento y el chat sí pueda responder.
# Ya no se usa (solo referencia).
REGLA_8_ANCLADA_29NOV = (
    '8. Al final, en una línea aparte, escribe exactamente "SUGERENCIAS:" seguido de 3 preguntas separadas por " | ". '
    'Deben invitar a profundizar (por qué, qué implicó, qué tensiones, diferencias o consecuencias aparecen...) y salir '
    'de lo que dicen los DOCUMENTOS de abajo. Cada pregunta debe nombrar el autor, el caso, el lugar o el tema concreto '
    'del documento del que sale (por ejemplo "¿Por qué Barreto Romero ve las Zonas de Reserva Campesina como una '
    'herramienta de ordenamiento territorial en Cabrera?"), para que al preguntarla se encuentre ese mismo documento. '
    'No uses números de documento ([1], [2]...). Si no encontraste información, sugiere 3 formas más concretas de '
    'preguntar sobre el tema del proyecto.')
# 1-dic: a Natalia/Daniela no les gustó la anclada (parecen preguntas de comprensión lectora; quieren preguntas
# investigativas). Regla 8 nueva (la misma que quedó publicada en la UI de Dify): preguntas de investigación con
# conceptos, lugares, actores y periodos concretos (para que la búsqueda siga encontrando documentos), sin autores
# ni títulos. 3 preguntas por ahora (Code 2 corta en 3; la UI acepta hasta 4).
REGLA_8 = (
    '8. Al final, en una línea aparte, escribe exactamente "SUGERENCIAS:" seguido de 3 preguntas separadas por " | ". '
    'Deben ser preguntas de investigación para seguir explorando el tema, no de comprensión de un texto: relaciones '
    'entre conceptos, comparaciones entre regiones, periodos, actores o enfoques, causas y consecuencias, tensiones o '
    'debates, y vacíos que vale la pena explorar. Varía el tipo de pregunta. No nombres autores ni títulos, ni digas '
    '"el autor" o "el documento"; usa en cambio los conceptos, lugares, actores y periodos concretos que aparecen en '
    'los DOCUMENTOS (por ejemplo "¿Qué tensiones hay entre la reparación integral de las víctimas y las amnistías de '
    'la JEP?" o "¿Cómo se relacionan las Zonas de Reserva Campesina con la memoria de los conflictos por la tierra?"), '
    'para que al preguntarlas se encuentren documentos del repositorio. No uses números de documento ([1], [2]...). '
    'Si no encontraste información, sugiere 3 formas más concretas de preguntar sobre el tema del proyecto.')
_i = PROMPT.index("8. Al final")
_j = PROMPT.index("tema del proyecto.", _i) + len("tema del proyecto.")
PROMPT = PROMPT[:_i] + REGLA_8 + PROMPT[_j:]
# v2: el modelo sabe qué filtros eligió el usuario (los documentos ya vienen filtrados así)
_DOCS = "DOCUMENTOS:\n{{#code_contexto.contexto#}}"
assert _DOCS in PROMPT
PROMPT = PROMPT.replace(_DOCS, (
    "FILTROS QUE ELIGIÓ EL USUARIO (los DOCUMENTOS de la UNAL ya vienen filtrados así; el contexto general no se filtra; si está vacío, no hay filtros): "
    "{{#prep.resumen#}}\n"
    "Si hay filtros, tenlos en cuenta al responder (por ejemplo \"en los documentos de 2015 a 2018...\") y, si no "
    "encuentras la respuesta, aclara que la búsqueda estuvo limitada por esos filtros.\n\n" + _DOCS))

# 30-nov: documentos de contexto general (Acuerdo Final, CEV, CNMH...) en un bloque aparte con letras [A], [B].
# Sirven para conceptos y marco; la evidencia principal sigue siendo la producción UNAL [n].
_r = [("Responde SOLO con la información de los DOCUMENTOS de abajo. Cada documento tiene un número entre corchetes, "
       "su título, autor y año, y uno o varios fragmentos.",
       "Responde SOLO con la información de los DOCUMENTOS (producción de la UNAL) y del CONTEXTO GENERAL de abajo. "
       "Cada documento de la UNAL tiene un número entre corchetes ([1], [2]...), su título, autor y año, y uno o varios "
       "fragmentos. Los documentos del CONTEXTO GENERAL llevan una letra ([A], [B]) y NO hacen parte del repositorio de la UNAL."),
      ("Usa solo los números que aparecen abajo.", "Usa solo los números y letras que aparecen abajo."),
      ("2. Si los documentos no responden la pregunta,", "2. Si ni los documentos ni el contexto general responden la pregunta,")]
for _a, _b in _r:
    assert _a in PROMPT, _a
    PROMPT = PROMPT.replace(_a, _b)
REGLA_9 = (
    "9. El CONTEXTO GENERAL ([A], [B]) sirve para definir conceptos y dar el marco: qué dice el Acuerdo Final, "
    "definiciones, hechos generales del conflicto. Cítalo con su letra, así: [A]. La evidencia principal debe venir de "
    "los DOCUMENTOS de la UNAL [n]: úsalo para explicar, no para reemplazarlos. Si solo el contexto general responde, "
    "dilo (\"Los documentos de la UNAL encontrados no tratan esto directamente; según el Acuerdo Final [A]...\"). Nunca "
    "presentes un documento de contexto como parte del repositorio de la UNAL. Si dice \"(Ninguno para esta pregunta.)\", ignóralo.")
PROMPT = PROMPT.replace("\n\nFILTROS QUE ELIGIÓ", "\n" + REGLA_9 + "\n\nFILTROS QUE ELIGIÓ", 1)
assert REGLA_9 in PROMPT
# 1-dic: regla de alcance (segunda barrera; la primera es el nodo "Preparar pregunta"). Caso real: una tesis que
# mezclaba las leyes de Newton con la guerra y gemma terminó explicando las leyes de Newton.
_R9_FIN = 'Si dice "(Ninguno para esta pregunta.)", ignóralo.'
assert _R9_FIN in PROMPT
PROMPT = PROMPT.replace(_R9_FIN, _R9_FIN + (
    "\n10. Alcance: ayudas con investigaciones y proyectos sobre la construcción de paz en Colombia y lo relacionado "
    "con ella (conflicto armado, víctimas, Acuerdo Final, tierra, memoria, participación política...). Si un documento "
    "toca otro tema (física, programación, medicina, cocina...), cuenta solo lo que el documento dice sobre su relación "
    "con la paz o el conflicto; no expliques ese otro tema con tu propio conocimiento. Si la pregunta no tiene que ver "
    "con esto, responde en una o dos frases que solo puedes ayudar con investigaciones sobre la construcción de paz, "
    "sin números entre corchetes."), 1)
# v4: la marca de filtros llega pegada a la pregunta del usuario
PROMPT = PROMPT.replace("\n\nFILTROS QUE ELIGIÓ EL USUARIO", (
    "\n11. Si la pregunta del usuario termina con \"[Filtros: ...]\", es solo información de la búsqueda (los mismos "
    "filtros de abajo): no es parte de la pregunta y no la repitas.\n\nFILTROS QUE ELIGIÓ EL USUARIO"), 1)
assert "11. Si la pregunta" in PROMPT
PROMPT = PROMPT.rstrip() + ("\n\nCONTEXTO GENERAL (no hace parte del repositorio de la UNAL; documentos de referencia como el "
                            "Acuerdo Final o informes de la Comisión de la Verdad y del Centro Nacional de Memoria "
                            "Histórica):\n{{#code_contexto.contexto_ref#}}\n")

# 1-dic: nodo "Preparar pregunta" (LLM corto, primero del flujo): decide si la pregunta es del tema y la reescribe
# con el historial para que la búsqueda entienda "¿y en el Cauca?". Memoria corta para que sea rápido.
MEMORIA_PREP = 2
PROMPT_PREP = (
    'Eres el filtro de entrada del asistente de investigación "UNAL por la Paz". El asistente apoya investigaciones '
    'y proyectos sobre la construcción de paz en Colombia, desde cualquier área del conocimiento, con la producción '
    'académica de la Universidad Nacional: el conflicto armado y sus causas, las víctimas, el Acuerdo Final y su '
    'implementación (JEP, PDET, reforma rural, drogas ilícitas, participación política...), la tierra, la memoria '
    'histórica y colectiva, y temas relacionados.\n\n'
    'Con el ÚLTIMO mensaje del usuario haz dos cosas:\n'
    '1. TEMA:\n'
    '   - SI: es sobre la paz o esos temas; o relaciona cualquier disciplina o asunto con ellos (por ejemplo la '
    'economía, la salud, la física o el arte en relación con el conflicto, la paz, la memoria o la tierra); o sigue la conversación '
    'anterior ("¿y en el Cauca?", "explícame más", "¿qué autores hay?").\n'
    '   - SALUDO: es solo un saludo, un agradecimiento o una pregunta sobre qué puede hacer el asistente.\n'
    '   - NO: es de otro tema sin relación con los anteriores (recetas, programación, ciencias, tareas, deportes, '
    'chistes, asuntos personales...).\n'
    '   Ante la duda, SI.\n'
    '2. CONSULTA: reescribe el último mensaje como una pregunta completa que se entienda sola, usando la conversación '
    'anterior solo para resolver referencias (lugares, temas o autores de los que se venía hablando). No respondas, no '
    'agregues temas nuevos. Si ya se entiende solo, cópialo igual.\n\n'
    'Responde SOLO con estas dos líneas, sin nada más:\n'
    'TEMA: SI\n'
    'CONSULTA: <pregunta>\n\n'
    'Si un mensaje termina con "[Filtros: ...]", son los filtros de búsqueda que eligió el usuario: no son parte de '
    'la pregunta, no los copies en la CONSULTA.')
MODELO_PREP = {**MODELO, "completion_params": {"temperature": 0.0}}

ANIOS = [str(a) for a in range(2011, 2022)]
TIPOS = ["Tesis de maestría", "Tesis de doctorado", "Trabajo de grado de pregrado", "Libros y capítulos",
         "Artículos de revista"]   # deben coincidir con CLAVES del Code 0
SEDES = ["Bogotá", "Medellín", "Manizales", "Palmira", "Presencia Nacional (Amazonía, Caribe, Orinoquía)",
         "Nivel nacional (colecciones sin sede)"]   # deben coincidir con SEDES del Code 0
TOP_K = 6
TOP_K_CONTEXTO = 4    # 30-nov: 4 para la demo (con umbral, en preguntas UNAL siguen llegando 0)
SCORE_UMBRAL = 0.55    # umbral del nodo de contexto (0-1; None = apagado). Calibrado 29-nov: SI min 0.576, NO max 0.547
# Id de la base "Prototipo paz INCLUIR 2011-2021" CIFRADO con la llave de la instancia de Dify del Nodo 10
# (sacado de un DSL exportado; Dify no acepta el id plano al importar). Solo sirve para ESA instancia.
DATASET_ID_CIFRADO = "VtLgqGpgNotDSjoCb+JzFkx/76yVgRvzWT/bTNqidWRWVJuZMsXr3pzW7aP7xuih"
# Id interno de cada campo de metadata en esa base (GET /datasets/{id}/metadata). Sin metadata_id, Dify borra la
# condición al abrir el nodo.
METADATA_IDS = {"anio": "ee36f540-f2d6-449e-9849-33cf21653a84",
                "tipo": "94ccd57c-6242-4575-ba1b-4e909ea748e2",
                "sede": "8c7a96dd-7e01-47dc-971f-c1b9439a42ac"}


def nodo(id_, x, y, data):
    return {"id": id_, "type": "custom", "position": {"x": x, "y": y}, "positionAbsolute": {"x": x, "y": y},
            "sourcePosition": "right", "targetPosition": "left", "width": 244, "height": 90,
            "data": {"desc": "", "selected": False, **data}}


def arista(a, ta, b, tb, handle="source"):
    return {"id": f"{a}-{handle}-{b}-target", "source": a, "sourceHandle": handle, "target": b,
            "targetHandle": "target", "type": "custom", "zIndex": 0,
            "data": {"isInIteration": False, "isInLoop": False, "sourceType": ta, "targetType": tb}}


def select(var, label, opciones):
    return {"variable": var, "label": label, "type": "select", "required": False, "options": opciones,
            "max_length": 80}   # sin "default": con "" la vista previa de Dify falla ("must be one of")


def condicion(nodo_id, campo, op, var):
    """Formato tal cual lo exporta Dify 1.16 (id único, metadata_id, name, operador, valor con variable)."""
    assert METADATA_IDS[campo], f"falta el metadata_id de {campo}"
    return {"comparison_operator": op, "id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"paz-v2/{nodo_id}/{campo}/{op}")),
            "metadata_id": METADATA_IDS[campo], "name": campo, "value": f"{{{{#prep.{var}#}}}}"}


def buscar(nodo_id, titulo, con_tipo, con_sede):
    cond = [condicion(nodo_id, "anio", "≥", "desde"), condicion(nodo_id, "anio", "≤", "hasta")]
    if con_tipo:
        cond.append(condicion(nodo_id, "tipo", "contains", "tipo_clave"))
    if con_sede:
        cond.append(condicion(nodo_id, "sede", "contains", "sede_clave"))
    return {
        "type": "knowledge-retrieval", "title": titulo,
        "dataset_ids": [DATASET_ID_CIFRADO], "query_variable_selector": ["unir_consulta", "output"], "retrieval_mode": "multiple",
        "metadata_filtering_mode": "manual",
        "metadata_filtering_conditions": {"logical_operator": "and", "conditions": cond},
        "multiple_retrieval_config": {
            "top_k": TOP_K, "score_threshold": None, "reranking_enable": False, "reranking_mode": "weighted_score",
            "reranking_model": {"provider": "", "model": ""},
            "weights": {"weight_type": "customized",
                        "vector_setting": {"vector_weight": 0.7, "embedding_provider_name": "langgenius/ollama/ollama",
                                           "embedding_model_name": "bge-m3"},
                        "keyword_setting": {"keyword_weight": 0.3}}}}


def buscar_contexto():
    """Búsqueda en la base "Contexto paz": sin filtros, máximo 2 fragmentos y solo los que pasan el umbral.
    La base se elige a mano tras importar (su id cifrado no lo tenemos)."""
    return {
        "type": "knowledge-retrieval", "title": "Buscar contexto general",
        "dataset_ids": [], "query_variable_selector": ["unir_consulta", "output"], "retrieval_mode": "multiple",
        "metadata_filtering_mode": "disabled",
        "multiple_retrieval_config": {
            "top_k": TOP_K_CONTEXTO, "score_threshold": SCORE_UMBRAL, "reranking_enable": False,
            "reranking_mode": "weighted_score", "reranking_model": {"provider": "", "model": ""},
            "weights": {"weight_type": "customized",
                        "vector_setting": {"vector_weight": 0.7, "embedding_provider_name": "langgenius/ollama/ollama",
                                           "embedding_model_name": "bge-m3"},
                        "keyword_setting": {"keyword_weight": 0.3}}}}


def no_vacio(id_, sel):
    return {"id": id_, "varType": "string", "variable_selector": sel, "comparison_operator": "not empty", "value": ""}


def si(id_, titulo, selector, var_type, op, valor=""):
    return {"type": "if-else", "title": titulo,
            "cases": [{"id": "true", "case_id": "true", "logical_operator": "and",
                       "conditions": [{"id": f"{id_}-c1", "varType": var_type, "variable_selector": selector,
                                       "comparison_operator": op, "value": valor}]}]}


s = lambda t: {"type": "string", "children": None}
num = {"type": "number", "children": None}

nodos = [
    nodo("inicio", 0, 300, {"type": "start", "title": "Inicio", "variables": [
        select("anio_desde", "Desde el año (incluido)", ANIOS), select("anio_hasta", "Hasta el año (incluido)", ANIOS),
        select("tipo", "Tipo de documento", TIPOS), select("sede", "Sede", SEDES)]}),
    nodo("marca", 300, 300, {
        "type": "code", "title": "¿Viene de un botón?", "code_language": "python3", "code": CODE4,
        "variables": [{"variable": "pregunta", "value_selector": ["sys", "query"], "value_type": "string"}],
        "outputs": {"sugerida": s(0), "consulta": s(0), "anio_desde": s(0), "anio_hasta": s(0), "tipo": s(0),
                    "sede": s(0)}}),
    nodo("si_sugerida", 600, 300, si("si_sugerida", "¿Pregunta sugerida?", ["marca", "sugerida"], "string", "is", "si")),
    nodo("llm_prep", 900, 500, {
        "type": "llm", "title": "Preparar pregunta", "model": MODELO_PREP, "variables": [],
        "context": {"enabled": False, "variable_selector": []}, "vision": {"enabled": False},
        "prompt_template": [{"id": "prep-paz-v1", "role": "system", "text": PROMPT_PREP}],
        "memory": {"query_prompt_template": "{{#sys.query#}}", "role_prefix": {"user": "", "assistant": ""},
                   "window": {"enabled": True, "size": MEMORIA_PREP}}}),
    nodo("leer", 1200, 500, {
        "type": "code", "title": "Leer pregunta", "code_language": "python3", "code": CODE3,
        "variables": [{"variable": "texto", "value_selector": ["llm_prep", "text"], "value_type": "string"},
                      {"variable": "pregunta", "value_selector": ["sys", "query"], "value_type": "string"}],
        "outputs": {"tema": s(0), "consulta": s(0), "aviso": s(0)}}),
    nodo("si_tema", 1500, 500, si("si_tema", "¿Es del tema?", ["leer", "tema"], "string", "is", "si")),
    nodo("respuesta_fuera", 1800, 800, {"type": "answer", "title": "Respuesta fuera del tema",
                                        "answer": "{{#leer.aviso#}}", "variables": []}),
    nodo("unir_consulta", 1800, 300, {"type": "variable-aggregator", "title": "Pregunta para buscar",
                                      "output_type": "string",
                                      # el agregador devuelve la PRIMERA variable con valor y "marca" corre
                                      # siempre: "leer" va primero (si no corrió, cae a la de "marca")
                                      "variables": [["leer", "consulta"], ["marca", "consulta"]]}),
    nodo("prep", 2100, 300, {
        "type": "code", "title": "Preparar filtros", "code_language": "python3", "code": CODE0,
        # v4: los filtros salen de la marca al final de la pregunta (nodo "marca"), no del Inicio
        "variables": [{"variable": v, "value_selector": ["marca", v], "value_type": "string"}
                      for v in ("anio_desde", "anio_hasta", "tipo", "sede")],
        "outputs": {"desde": num, "hasta": num, "tipo_clave": s(0), "sede_clave": s(0), "resumen": s(0)}}),
    nodo("si_filtros", 600, 300, {"type": "if-else", "title": "¿Qué filtros eligió?", "cases": [
        {"id": "ambos", "case_id": "ambos", "logical_operator": "and",
         "conditions": [no_vacio("f1", ["prep", "tipo_clave"]), no_vacio("f2", ["prep", "sede_clave"])]},
        {"id": "tipo", "case_id": "tipo", "logical_operator": "and", "conditions": [no_vacio("f3", ["prep", "tipo_clave"])]},
        {"id": "sede", "case_id": "sede", "logical_operator": "and", "conditions": [no_vacio("f4", ["prep", "sede_clave"])]},
    ]}),
    nodo("buscar_ambos", 900, 0, buscar("buscar_ambos", "Buscar (año + tipo + sede)", True, True)),
    nodo("buscar_tipo", 900, 200, buscar("buscar_tipo", "Buscar (año + tipo)", True, False)),
    nodo("buscar_sede", 900, 400, buscar("buscar_sede", "Buscar (año + sede)", False, True)),
    nodo("buscar_todo", 900, 600, buscar("buscar_todo", "Buscar (solo año)", False, False)),
    nodo("buscar_contexto", 900, 800, buscar_contexto()),
    nodo("unir", 1200, 300, {"type": "variable-aggregator", "title": "Unir resultados",
                             "output_type": "array[object]",
                             "variables": [["buscar_ambos", "result"], ["buscar_tipo", "result"],
                                           ["buscar_sede", "result"], ["buscar_todo", "result"]]}),
    nodo("code_contexto", 1500, 300, {
        "type": "code", "title": "Armar contexto con fuentes", "code_language": "python3", "code": CODE1,
        "variables": [{"variable": "result", "value_selector": ["unir", "output"], "value_type": "array[object]"},
                      {"variable": "filtros", "value_selector": ["prep", "resumen"], "value_type": "string"},
                      {"variable": "contexto_general", "value_selector": ["buscar_contexto", "result"],
                       "value_type": "array[object]"}],
        "outputs": {"contexto": s(0), "contexto_ref": s(0), "fuentes": s(0), "n_fuentes": num,
                    "aviso_vacio": s(0)}}),
    nodo("si_vacio", 1800, 300, si("si_vacio", "¿Sin documentos?", ["code_contexto", "n_fuentes"], "number", "=", "0")),
    nodo("respuesta_vacia", 2100, 500, {"type": "answer", "title": "Respuesta sin resultados",
                                        "answer": "{{#code_contexto.aviso_vacio#}}", "variables": []}),
    nodo("llm", 2100, 200, {
        "type": "llm", "title": "Redactar respuesta", "model": MODELO, "variables": [],
        "context": {"enabled": False, "variable_selector": []}, "vision": {"enabled": False},
        "prompt_template": [{"id": "sistema-paz-v3", "role": "system", "text": PROMPT}],
        "memory": {"query_prompt_template": "{{#sys.query#}}", "role_prefix": {"user": "", "assistant": ""},
                   "window": {"enabled": True, "size": 4}}}),  # 6-dic: 4 turnos, por el ctx de 12k
    nodo("code_fuentes", 2400, 200, {
        "type": "code", "title": "Agregar fuentes citadas", "code_language": "python3", "code": CODE2,
        "variables": [{"variable": "respuesta", "value_selector": ["llm", "text"], "value_type": "string"},
                      {"variable": "fuentes", "value_selector": ["code_contexto", "fuentes"], "value_type": "string"}],
        "outputs": {"final": s(0)}}),
    nodo("respuesta", 2700, 200, {"type": "answer", "title": "Respuesta", "answer": "{{#code_fuentes.final#}}",
                                  "variables": []}),
]
_NUEVOS = {"inicio", "marca", "si_sugerida", "llm_prep", "leer", "si_tema", "respuesta_fuera", "unir_consulta", "prep"}
for _n in nodos:
    if _n["id"] not in _NUEVOS:
        _n["position"]["x"] += 1800
        _n["positionAbsolute"]["x"] += 1800
aristas = [
    arista("inicio", "start", "marca", "code"),
    arista("marca", "code", "si_sugerida", "if-else"),
    arista("si_sugerida", "if-else", "unir_consulta", "variable-aggregator", "true"),
    arista("si_sugerida", "if-else", "llm_prep", "llm", "false"),
    arista("llm_prep", "llm", "leer", "code"),
    arista("leer", "code", "si_tema", "if-else"),
    arista("si_tema", "if-else", "unir_consulta", "variable-aggregator", "true"),
    arista("unir_consulta", "variable-aggregator", "prep", "code"),
    arista("si_tema", "if-else", "respuesta_fuera", "answer", "false"),
    arista("prep", "code", "si_filtros", "if-else"),
    arista("prep", "code", "buscar_contexto", "knowledge-retrieval"),
    arista("buscar_contexto", "knowledge-retrieval", "code_contexto", "code"),
    arista("si_filtros", "if-else", "buscar_ambos", "knowledge-retrieval", "ambos"),
    arista("si_filtros", "if-else", "buscar_tipo", "knowledge-retrieval", "tipo"),
    arista("si_filtros", "if-else", "buscar_sede", "knowledge-retrieval", "sede"),
    arista("si_filtros", "if-else", "buscar_todo", "knowledge-retrieval", "false"),
] + [arista(b, "knowledge-retrieval", "unir", "variable-aggregator")
     for b in ("buscar_ambos", "buscar_tipo", "buscar_sede", "buscar_todo")] + [
    arista("unir", "variable-aggregator", "code_contexto", "code"),
    arista("code_contexto", "code", "si_vacio", "if-else"),
    arista("si_vacio", "if-else", "respuesta_vacia", "answer", "true"),
    arista("si_vacio", "if-else", "llm", "llm", "false"),
    arista("llm", "llm", "code_fuentes", "code"),
    arista("code_fuentes", "code", "respuesta", "answer"),
]

dsl = {
    "app": {"name": "Chatbot Paz UNAL - Chatflow v4 (filtros en la pregunta)", "mode": "advanced-chat", "icon": "🕊️",
            "icon_type": "emoji", "icon_background": "#E4FBCC",
            "description": "Consulta documentos del repositorio UNAL con fuentes citadas y filtros de año, tipo y sede",
            "use_icon_as_answer_icon": False},
    "dependencies": [{"current_identifier": None, "type": "package", "value": {
        "plugin_unique_identifier": "langgenius/ollama:1.0.3@1086758302d98263d5b7881de8ba95fc219351fdf97831d18a7807378674d203",
        "version": None}}],
    "kind": "app", "version": "0.7.0",
    "workflow": {
        "conversation_variables": [], "environment_variables": [],
        "features": {
            "file_upload": {"enabled": False},
            # Saludo de Natalia (30-nov). La UI propia usa el suyo (09_ui_propia/lib/config.ts, BIENVENIDA); este queda igual por consistencia.
            "opening_statement": ("¡Hola! Soy el asistente de investigación de UNAL por la Paz, estoy aquí para asistir tus "
                                  "investigaciones y asesorar los proyectos relacionados con la construcción de paz en Colombia "
                                  "que decidas hacer desde cualquier área del conocimiento."),
            "suggested_questions": [
                "¿Qué es la Reforma Rural Integral y qué dicen las investigaciones sobre su implementación?",
                "¿Cómo se relaciona la concentración de la tierra con el conflicto armado en Colombia?",
                "¿Qué son las Zonas de Reserva Campesina?",
                "¿Qué dificultades ha tenido la restitución de tierras?",
                "¿Qué son los PDET y cómo ha avanzado su implementación en los territorios?",
                "¿Qué dice el Acuerdo Final sobre la participación política de las mujeres y cómo lo han estudiado las investigaciones de la UNAL?",
            ],
            "suggested_questions_after_answer": {"enabled": False},
            "retriever_resource": {"enabled": False},
            "sensitive_word_avoidance": {"enabled": False}, "speech_to_text": {"enabled": False},
            "text_to_speech": {"enabled": False, "language": "", "voice": ""},
        },
        "graph": {"nodes": nodos, "edges": aristas, "viewport": {"x": 0, "y": 0, "zoom": 0.5}},
    },
}


class Bloque(str):
    pass


yaml.add_representer(Bloque, lambda d, s_: d.represent_scalar("tag:yaml.org,2002:str", s_, style="|"))
for n in nodos:
    if "code" in n["data"]:
        n["data"]["code"] = Bloque(n["data"]["code"])
    if n["data"]["type"] == "llm":
        n["data"]["prompt_template"][0]["text"] = Bloque(PROMPT if n["id"] == "llm" else PROMPT_PREP)
(AQUI / "chatflow_paz_v4.yml").write_text(yaml.dump(dsl, allow_unicode=True, sort_keys=False, width=1000),
                                          encoding="utf-8")
print("Listo: chatflow_paz_v4.yml")
