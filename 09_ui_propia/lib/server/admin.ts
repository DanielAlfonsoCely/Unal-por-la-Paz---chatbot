import 'server-only'
import { invitados } from '@/lib/acceso'
import { difyFetch, isConfigured, isDemo } from '@/lib/server/dify'
import { leerComentarios } from '@/lib/server/comentarios'
import type { DatosAdmin, Rating } from '@/lib/types'
import { leerMarca } from '@/lib/marcaFiltros'

type Conv = { id: string; name?: string; created_at: number; updated_at?: number }
type Msg = { id: string; query: string; answer: string; created_at: number; feedback?: { rating?: Rating } | null }
type Feed = { message_id: string; rating: Rating; content?: string | null; from_source?: string }

async function pedir<T>(ruta: string): Promise<T> {
  const res = await difyFetch(ruta)
  if (!res.ok) throw new Error(`Dify ${res.status} en ${ruta.split('?')[0]}`)
  return res.json()
}

async function conversaciones(user: string): Promise<Conv[]> {
  const out: Conv[] = []
  for (let last = '', k = 0; k < 50; k++) {
    const r = await pedir<{ data: Conv[]; has_more: boolean }>(
      `/conversations?user=${encodeURIComponent(user)}&limit=100&sort_by=-created_at${last ? `&last_id=${last}` : ''}`)
    out.push(...r.data)
    if (!r.has_more || !r.data.length) break
    last = r.data[r.data.length - 1].id
  }
  return out
}

async function mensajes(user: string, conv: string): Promise<Msg[]> {
  const out = new Map<string, Msg>()
  for (let first = '', k = 0; k < 50; k++) {
    const r = await pedir<{ data: Msg[]; has_more: boolean }>(
      `/messages?user=${encodeURIComponent(user)}&conversation_id=${conv}&limit=100${first ? `&first_id=${first}` : ''}`)
    r.data.forEach((m) => out.set(m.id, m))
    if (!r.has_more || !r.data.length) break
    first = r.data.reduce((a, b) => (b.created_at < a.created_at ? b : a)).id   // el más viejo de la página
  }
  return [...out.values()].sort((a, b) => a.created_at - b.created_at)
}

async function valoraciones(): Promise<Map<string, Feed>> {
  const out = new Map<string, Feed>()
  for (let page = 1; page <= 100; page++) {
    const r = await pedir<{ data: Feed[] }>(`/app/feedbacks?page=${page}&limit=100`)
    r.data.filter((f) => f.from_source !== 'admin').forEach((f) => { if (!out.has(f.message_id)) out.set(f.message_id, f) })
    if (r.data.length < 100) break
  }
  return out
}

/** map con un máximo de tareas a la vez, para no ahogar a Dify. */
async function enTandas<A, B>(xs: A[], n: number, fn: (x: A) => Promise<B>): Promise<B[]> {
  const out: B[] = new Array(xs.length)
  let i = 0
  await Promise.all(Array.from({ length: n }, async () => {
    while (i < xs.length) { const k = i++; out[k] = await fn(xs[k]) }
  }))
  return out
}

export async function datosAdmin(): Promise<DatosAdmin> {
  const personas = invitados()
  const avisos: string[] = []
  const comentarios = await leerComentarios()
  if (isDemo() || !isConfigured()) return { personas, conversaciones: [], comentarios, avisos: ['Sin conexión a Dify.'] }

  const feeds = await valoraciones().catch((e) => {
    console.error('[admin]', e)
    avisos.push('No se pudieron leer los comentarios de los 👍/👎.')
    return new Map<string, Feed>()
  })
  let fallas = 0
  const porPersona = await enTandas(personas, 4, async ({ correo }) => {
    try {
      return (await conversaciones(correo)).map((c) => ({ ...c, correo }))
    } catch (e) {
      console.error('[admin]', e); fallas++
      return []
    }
  })
  const convs = await enTandas(porPersona.flat(), 6, async (c) => {
    let ms: Msg[] = []
    try {
      ms = await mensajes(c.correo, c.id)
    } catch (e) {
      console.error('[admin]', e); fallas++
    }
    return {
      id: c.id,
      correo: c.correo,
      nombre: c.name || 'Conversación',
      creada: c.created_at,
      ultima: ms.length ? ms[ms.length - 1].created_at : c.updated_at || c.created_at,
      mensajes: ms.map((m) => ({
        id: m.id,
        pregunta: leerMarca(m.query || '').texto,
        respuesta: m.answer || '',
        fecha: m.created_at,
        rating: m.feedback?.rating ?? null,
        comentario: m.feedback?.rating ? (feeds.get(m.id)?.content || '').trim() : '',
      })),
    }
  })
  if (fallas) avisos.push('Dify no respondió a todo: puede faltar información. Dale "Actualizar".')
  convs.sort((a, b) => b.ultima - a.ultima)
  return { personas, conversaciones: convs, comentarios, avisos }
}
