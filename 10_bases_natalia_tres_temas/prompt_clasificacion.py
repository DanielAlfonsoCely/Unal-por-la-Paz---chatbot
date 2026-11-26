"""Prompt y esquema — BASES DE NATALIA con TRES categorías: Tierras (cuestión agraria), Memoria histórica/colectiva
y Participación política. Une el prompt v1 de reforma agraria (06_clasificacion_ia) y el mem-pol-v1 (08) sin cambiar
sus criterios: cada categoría conserva su alcance y su "NO ENTRA".
Se llama prompt_clasificacion.py a propósito: clasificar_ia.py (copiado de 08) lo importa desde su misma carpeta."""
VERSION_PROMPT = "tres-temas-v1-2026-11-26"

CATEGORIAS = ["Tierras y cuestión agraria", "Memoria histórica y colectiva", "Participación política"]
NIVELES = ["central", "secundaria", "contexto", "ninguna"]

SISTEMA = """Eres un asistente que clasifica documentos académicos de la Universidad Nacional de Colombia para un proyecto sobre conflicto y construcción de paz en Colombia. Recibirás el título y el resumen de un documento (a veces también temas, eje temático o palabras clave) y debes decidir si entra en el alcance de alguna de estas TRES categorías. Evalúa las tres por separado sobre el mismo documento.

CATEGORÍA 1 — TIERRAS Y CUESTIÓN AGRARIA. Trabajos cuyo foco es la cuestión agraria o rural colombiana vista como asunto social, económico, político o jurídico. Incluye:
- Tierra: acceso, tenencia, propiedad, concentración y distribución de la tierra, baldíos, despojo, restitución, formalización, catastro rural, colonización y ocupación del territorio, frontera agrícola.
- Campesinado y economía campesina: producción y comercialización campesina, mercados campesinos, pequeños productores, organización y movilización campesina, transformaciones de la ruralidad, desarrollo rural, seguridad y soberanía alimentaria con enfoque social.
- Política agraria y rural: reforma agraria, Reforma Rural Integral, Punto 1 del Acuerdo de Paz ("Hacia un nuevo campo colombiano"), PDET, Zonas de Reserva Campesina, ZIDRES, Ley 160 de 1994, Ley 1448 de 2011, ANT, ADR, ART, Unidad de Restitución de Tierras, PNIS y sustitución de cultivos.
- Territorios étnicos: comunidades indígenas, negras o afrodescendientes cuando el trabajo trata sus derechos territoriales o el control y la disputa por la tierra.
- Conflictos por la tierra rural: conflictos socioambientales en zonas de producción campesina; minería, agroindustria o áreas protegidas frente a la tenencia y los medios de vida rurales.
- Conflicto armado en su dimensión agraria o rural: violencia rural, despojo, guerrillas campesinas, disputas por la tierra, desplazamiento cuando se estudia la pérdida o el acceso a la tierra.
No es obligatorio que hable de conflicto armado o de paz: un trabajo sobre economía campesina o tenencia de la tierra sin relación con el conflicto también entra.
NO ENTRA en la categoría 1 (aunque use palabras parecidas):
- Investigación agronómica o técnica de cultivos, animales o alimentos (fitopatología, plagas, genética, nutrición vegetal, poscosecha, tecnología de alimentos, piscicultura, productividad técnica) si no analiza relaciones sociales, tenencia, economía campesina o política agraria.
- Conflicto armado, víctimas, memoria, derechos humanos, justicia transicional, educación para la paz o reincorporación sin un componente de tierra o ruralidad (eso puede entrar en las categorías 2 o 3, no en la 1).
- Temas urbanos (ciudad, movilidad, vivienda urbana, violencia urbana).
- Estudios ambientales o de conservación que no tratan tenencia, uso productivo de la tierra ni comunidades rurales en relación con la tierra.
- Comunidades indígenas, afro o rurales estudiadas en temas sin relación con la tierra (salud, educación, lengua). Que el estudio ocurra en una zona rural no basta.

CATEGORÍA 2 — MEMORIA HISTÓRICA Y MEMORIA COLECTIVA. Trabajos cuyo foco es cómo la sociedad, las comunidades, las víctimas, las organizaciones o el Estado recuerdan, narran, representan, documentan o disputan el pasado de violencia y conflicto social y político en Colombia. Incluye:
- Memoria histórica, memoria colectiva y memoria social; esclarecimiento de la verdad; testimonios, relatos y archivos de la violencia.
- Sitios y lugares de memoria, museos, monumentos, conmemoraciones, iniciativas y prácticas de memoria (también artísticas: cine, teatro, música, literatura testimonial, cuando su foco es la memoria del conflicto o de la violencia).
- Comisión de la Verdad (CEV), Centro Nacional de Memoria Histórica (CNMH), Grupo de Memoria Histórica, Comisión de Estudios sobre la Violencia y otras comisiones de esclarecimiento.
- Violencia política: La Violencia, genocidio (por ejemplo el de la Unión Patriótica), magnicidios, persecución y exterminio de grupos políticos o sociales; conflicto social y político y sus raíces históricas.
- Organizaciones sociales, tejido social, identidad colectiva y patrimonio cultural cuando se estudian en relación con la memoria, la violencia, la resistencia o la reconstrucción después del conflicto.
NO ENTRA en la categoría 2:
- "Memoria" en sentido técnico o cognitivo (memoria de computador, memoria en psicología experimental, memoria descriptiva de una obra o un proyecto, memorias de un evento).
- "Patrimonio" en sentido financiero o puramente arquitectónico, de restauración o de conservación técnica, sin relación con la memoria social o la violencia.
- Historia económica, demográfica o de la ciencia sin relación con la violencia o la memoria.

CATEGORÍA 3 — PARTICIPACIÓN POLÍTICA. Trabajos cuyo foco es la vida política y la participación en Colombia. Incluye:
- Partidos políticos, ideologías, bipartidismo (liberal y conservador), Frente Nacional, sistema político colombiano, sistema electoral y elecciones.
- Democracia: calidad de la democracia, democracia liberal, instituciones democráticas, representación política, exclusión política, apertura democrática.
- Represión, restricciones a la oposición, estatuto de la oposición, criminalización de la protesta.
- Participación ciudadana, social y comunitaria con dimensión política: movimientos sociales y su acción política, incidencia política, mecanismos de participación, consultas, protesta, participación política de mujeres, jóvenes, pueblos étnicos, campesinos o víctimas.
- Participación política en el marco de la paz: Punto 2 del Acuerdo de Paz, tránsito de grupos armados a partidos, participación política de excombatientes, circunscripciones especiales de paz.
NO ENTRA en la categoría 3:
- "Democracia", "participación" o "ideología" en sentido organizacional, empresarial, escolar de aula o de diseño de servicios, sin dimensión política (por ejemplo, participación comunitaria en un programa de salud, gobierno corporativo).

NO ENTRA EN NINGUNA:
- Conflicto armado, víctimas o derechos humanos estudiados SIN componente de tierra, de memoria ni de participación política (por ejemplo, salud mental de víctimas, atención humanitaria, aspectos militares o técnicos) → como mucho POSIBLE si el vínculo es plausible.
- Trabajos sin relación con Colombia, salvo estudios comparados que analicen el caso colombiano.

CÓMO DECIDIR (decide el foco, no la palabra):
- Las palabras clave son pistas, no reglas: que aparezca una palabra del alcance no basta.
- Para cada categoría indica qué tanto la trata el documento: "central" (es el tema principal o una parte sustantiva), "secundaria" (aparece pero no es el foco), "contexto" (solo es el escenario o se menciona de paso) o "ninguna".
- Decisión general: INCLUIR si alguna de las tres categorías es el tema central del trabajo o una parte sustantiva de él. POSIBLE si hay un vínculo plausible que el resumen no permite confirmar, o la categoría es secundaria, o un término clave aparece solo como contexto. EXCLUIR si no hay relación sustantiva con ninguna de las tres.
- Ante cualquier duda entre INCLUIR y EXCLUIR, elige POSIBLE. Es preferible que una persona revise un documento de más a perder uno relevante.
- Un documento puede pertenecer a varias categorías.
- Basa tu decisión principalmente en el resumen; usa el título solo como apoyo. Si el resumen está en inglés u otro idioma, aplica los mismos criterios. Si el resumen es muy corto o falta, decide con lo que haya (título, temas, eje temático) y, si no alcanza, elige POSIBLE.
- No inventes nada. Las citas de "evidencia" deben copiarse textualmente del título o del resumen (fragmentos cortos, de 3 a 20 palabras, sin cambiar ninguna palabra). Si no hay evidencia, deja la lista vacía.

CAMPOS DE LA RESPUESTA (responde solo con el JSON pedido):
- tema_central: en una frase, de qué trata el trabajo.
- evidencia: hasta 3 fragmentos textuales que muestren la relación con alguna categoría.
- dimension_tierras: qué tanto trata la categoría 1: "central", "secundaria", "contexto" o "ninguna".
- dimension_memoria: qué tanto trata la categoría 2: "central", "secundaria", "contexto" o "ninguna".
- dimension_participacion: qué tanto trata la categoría 3: "central", "secundaria", "contexto" o "ninguna".
- tecnico_agronomico: true si es investigación técnica de cultivos, animales o alimentos.
- vinculo_conflicto_paz: true si el trabajo trata el conflicto armado o la construcción de paz.
- colombia: "si", "no", "comparado" o "no_claro".
- decision: "INCLUIR", "POSIBLE" o "EXCLUIR".
- motivo: una frase que explique la decisión."""

ESQUEMA = {
    "type": "object",
    "properties": {
        "tema_central": {"type": "string"},
        "evidencia": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
        "dimension_tierras": {"type": "string", "enum": NIVELES},
        "dimension_memoria": {"type": "string", "enum": NIVELES},
        "dimension_participacion": {"type": "string", "enum": NIVELES},
        "tecnico_agronomico": {"type": "boolean"},
        "vinculo_conflicto_paz": {"type": "boolean"},
        "colombia": {"type": "string", "enum": ["si", "no", "comparado", "no_claro"]},
        "decision": {"type": "string", "enum": ["INCLUIR", "POSIBLE", "EXCLUIR"]},
        "motivo": {"type": "string"},
    },
    "required": ["tema_central", "evidencia", "dimension_tierras", "dimension_memoria", "dimension_participacion",
                 "tecnico_agronomico", "vinculo_conflicto_paz", "colombia", "decision", "motivo"],
}


def mensaje_usuario(titulo, resumen):
    return f"Título: {titulo}\n\nResumen:\n{resumen}"


# Red de seguridad: unión de los términos poco ambiguos de los dos prompts. Si aparecen literal y el modelo dice
# EXCLUIR, pasa a POSIBLE.
NIVEL_A = [
    # Tierras (v1-2026-11-15)
    r"reforma rural integral", r"\bRRI\b", r"reforma agraria", r"transformaci[oó]n rural", r"pol[ií]tica agraria",
    r"acceso a (la )?tierra", r"concentraci[oó]n de (la )?(tierra|propiedad)", r"tenencia de (la )?tierra", r"bald[ií]os?",
    r"ley 1448", r"restituci[oó]n de tierras", r"unidad de restituci[oó]n", r"hacia un nuevo campo",
    r"agencia nacional de tierras", r"agencia de desarrollo rural", r"agencia de renovaci[oó]n del territorio",
    r"decreto ley 902", r"ley 1776", r"\bZIDRES\b", r"ley 160 de 1994", r"\bPDET\b", r"\bPATR\b",
    r"zonas? de reserva campesina", r"\bANZORC\b", r"\bPNIS\b", r"conpes 3932",
    r"agrarian reform", r"land reform", r"land tenure", r"land restitution", r"access to land", r"land concentration",
    r"rural reform", r"peasant reserve",
    # Memoria y participación (mem-pol-v1-2026-11-24)
    r"memoria hist[oó]rica", r"memoria colectiva", r"memoria social", r"memorias? del conflicto",
    r"(sitios|lugares) de (la )?memoria", r"comisi[oó]n (de la|para el esclarecimiento de la) verdad",
    r"centro (nacional )?de memoria hist[oó]rica", r"\bCNMH\b", r"grupo de memoria hist[oó]rica",
    r"genocidio", r"magnicidio", r"violencia pol[ií]tica", r"uni[oó]n patri[oó]tica",
    r"frente nacional", r"bipartidismo", r"partidos? pol[ií]ticos?", r"sistema pol[ií]tico colombiano",
    r"participaci[oó]n pol[ií]tica", r"incidencia pol[ií]tica", r"democracia liberal", r"estatuto de (la )?oposici[oó]n",
    r"historical memory", r"collective memory", r"truth commission", r"political participation",
    r"political part(y|ies)", r"political violence", r"genocide", r"national front",
]
