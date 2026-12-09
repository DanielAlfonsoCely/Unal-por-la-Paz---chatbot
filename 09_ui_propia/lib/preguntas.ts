// ─────────────────────────────────────────────────────────────
// Preguntas iniciales de la bienvenida (Natalia/Daniela, doc "Tareas finales prototipo Chatbot", 2-dic; actualizadas el 9-dic).
// 3 por cada uno de los 6 puntos del Acuerdo Final. Cada conversación nueva muestra N al azar
// (PREGUNTAS_INICIALES en el .env, 4 por defecto), cada una de un punto distinto.
// ─────────────────────────────────────────────────────────────

export const PREGUNTAS_POR_PUNTO: { punto: string; preguntas: string[] }[] = [
  {
    punto: 'Reforma agraria',
    preguntas: [
      '¿Cómo se ha producido la concentración de la tierra en Colombia y cuáles han sido sus efectos?',
      '¿Cuáles son las expresiones de la desigualdad producida por la concentración de la tierra?',
      '¿Por qué resulta relevante implementar la Reforma Rural Integral?',
    ],
  },
  {
    punto: 'Participación Política y Apertura Democrática',
    preguntas: [
      '¿Cuáles han sido las manifestaciones estructurales de la exclusión política en Colombia?',
      '¿De qué forma las organizaciones sociales han participado en la formulación, implementación y seguimiento de políticas públicas?',
      '¿Cuáles son las condiciones mínimas para sostener la apertura democrática en el tiempo?',
    ],
  },
  {
    punto: 'Fin del Conflicto',
    preguntas: [
      '¿Cuáles fueron las condiciones históricas que propiciaron la lucha armada en Colombia?',
      '¿Cuáles han sido los factores que han permitido la participación política y la seguridad de los firmantes del Acuerdo de Paz?',
      '¿Qué garantías institucionales son necesarias y suficientes para que la reincorporación sea un proceso integral y sostenible?',
    ],
  },
  {
    punto: 'Solución al Problema de las Drogas Ilícitas',
    preguntas: [
      '¿Cuáles han sido las implicaciones de financiar el conflicto armado a través de las drogas ilícitas?',
      '¿Cuáles han sido los principales obstáculos para que la lucha contra las drogas sea exitosa?',
      '¿Cuáles han sido los principales hallazgos del Programa Nacional Integral de Sustitución de Cultivos de Uso Ilícito (PNIS)?',
    ],
  },
  {
    punto: 'Sistema Integral para la Paz (Víctimas)',
    preguntas: [
      'En términos metodológicos, ¿cuál fue la diferencia entre la Comisión de la Verdad y otras experiencias de esclarecimiento en el marco de conflictos armados?',
      '¿Cuáles han sido los efectos derivados de la implementación de la Jurisdicción Especial para la Paz?',
      '¿Cuáles han sido los principales aportes y limitaciones del Sistema Integral para la Paz (SIVJRNR) para la contribución a la reconciliación de la sociedad colombiana en su conjunto?',
    ],
  },
  {
    punto: 'Implementación, Verificación y Refrendación',
    preguntas: [
      '¿Qué condiciones hicieron posible la firma del Acuerdo de Paz del 2016 en Colombia?',
      '¿Qué componentes de la implementación del Acuerdo de Paz del 2016 han beneficiado a la sociedad colombiana en su conjunto?',
      '¿Cuáles han sido las dificultades de los mecanismos institucionales de implementación, verificación y refrendación del Acuerdo de Paz del 2016?',
    ],
  },
]

const barajar = <T,>(xs: T[]): T[] => {
  const a = [...xs]
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[a[i], a[j]] = [a[j], a[i]]
  }
  return a
}

/**
 * Elige n preguntas al azar: primero una de cada punto distinto (puntos en orden aleatorio);
 * si n > 6, completa con las que sobran, también al azar. Se llama en el navegador (no en el
 * servidor) para que cada conversación nueva tenga su propio sorteo.
 */
export function sortearPreguntas(n: number): string[] {
  if (n <= 0) return []
  const rondas = PREGUNTAS_POR_PUNTO.map((p) => barajar(p.preguntas))
  const salida: string[] = []
  while (salida.length < n && rondas.some((r) => r.length)) {
    for (const r of barajar(rondas.filter((x) => x.length))) {
      if (salida.length >= n) break
      salida.push(r.shift()!)
    }
  }
  return salida
}
