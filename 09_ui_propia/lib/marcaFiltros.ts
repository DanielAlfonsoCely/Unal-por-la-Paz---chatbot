// ─────────────────────────────────────────────────────────────
// v5 (9-dic): filtros que se pueden cambiar en plena conversación.
// Dify congela los inputs del nodo Inicio en la primera pregunta, así que con FILTROS_EN_PREGUNTA=true los filtros
// viajan al final de CADA pregunta, después de un carácter invisible (U+2064):
//   "¿Qué dicen sobre los PDET?⁤[Filtros: desde 2015; hasta 2018; tipo Tesis de maestría; sede Bogotá]"
// El Chatflow v4 (nodo "¿Viene de un botón?") la lee y la quita. Sin marca = sin filtros (busca en todo).
// Si se cambia el formato, cambiarlo también en 07_prototipo_dify/nodos_codigo_chatflow_v4.py (CODE 4).
// ─────────────────────────────────────────────────────────────

export const MARCA_FILTROS = '⁤'
const CAMPOS: [string, string][] = [['anio_desde', 'desde'], ['anio_hasta', 'hasta'], ['tipo', 'tipo'], ['sede', 'sede']]
export const VARIABLES_FILTRO = CAMPOS.map(([v]) => v)
const RE = /⁤\[Filtros: (.*)\]\s*$/s

/** Marca para pegar al final de la pregunta ('' si no hay filtros). */
export function armarMarca(filtros: Record<string, unknown>): string {
  const partes = CAMPOS.flatMap(([v, et]) => {
    const x = typeof filtros[v] === 'string' ? (filtros[v] as string).replace(/[;\]⁣⁤]/g, '').trim() : ''
    return x ? [`${et} ${x}`] : []
  })
  return partes.length ? `${MARCA_FILTROS}[Filtros: ${partes.join('; ')}]` : ''
}

/** Separa la pregunta de sus filtros (para mostrarla y para saber qué filtros tenía). */
export function leerMarca(query: string): { texto: string; filtros: Record<string, string> } {
  const filtros: Record<string, string> = {}
  const m = (query || '').match(RE)
  if (m) {
    for (const p of m[1].split(';')) {
      const s = p.trim()
      const c = CAMPOS.find(([, et]) => s.startsWith(et + ' '))
      if (c) filtros[c[0]] = s.slice(c[1].length + 1).trim()
    }
  }
  const texto = (m ? query.slice(0, m.index) : query || '').replace(/[⁣⁤]/g, '').trim()
  return { texto, filtros }
}
