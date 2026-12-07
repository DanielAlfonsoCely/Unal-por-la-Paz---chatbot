import 'server-only'

// Consultas que se están respondiendo ahora mismo en esta UI. El modelo responde CONSULTAS_A_LA_VEZ (2 por defecto,
// igual que OLLAMA_NUM_PARALLEL); de ahí en adelante la gente espera turno y ve el aviso de alta demanda.
const g = globalThis as unknown as { __enCurso?: Set<symbol> }
const enCurso = (g.__enCurso ??= new Set<symbol>())

/** Entra a la fila. `espera`: hay que esperar turno. `salir` se puede llamar varias veces. */
export function entrar(maxMs: number): { espera: boolean; salir: () => void } {
  const n = parseInt(process.env.CONSULTAS_A_LA_VEZ || '', 10)
  const espera = enCurso.size >= (n > 0 ? n : 2)
  const yo = Symbol()
  enCurso.add(yo)
  const t = setTimeout(() => enCurso.delete(yo), maxMs)   // por si algo falla y nadie llama a salir
  return { espera, salir: () => { clearTimeout(t); enCurso.delete(yo) } }
}

/** Pasa el stream tal cual y avisa cuando termina, falla o la persona cierra la página. */
export function alTerminar(cuerpo: ReadableStream<Uint8Array>, fin: () => void): ReadableStream<Uint8Array> {
  const r = cuerpo.getReader()
  return new ReadableStream({
    async pull(c) {
      try {
        const { done, value } = await r.read()
        if (done) { fin(); c.close() } else c.enqueue(value)
      } catch (e) {
        fin()
        c.error(e)
      }
    },
    cancel(motivo) {
      fin()
      return r.cancel(motivo)
    },
  })
}
