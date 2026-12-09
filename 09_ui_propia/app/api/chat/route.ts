import { NextRequest } from 'next/server'
import { difyFetch, errorJson, isConfigured, isDemo, networkError, noKeyError, translateDifyError } from '@/lib/server/dify'
import { alTerminar, entrar } from '@/lib/server/demanda'
import { demoChatStream } from '@/lib/server/demo'
import { badUser, usuarioDe } from '@/lib/server/user'
import { armarMarca, VARIABLES_FILTRO } from '@/lib/marcaFiltros'

export const dynamic = 'force-dynamic'
export const runtime = 'nodejs'

// Con 8 preguntas a la vez la última tarda ~135 s (prueba de carga del 6-dic); 10 min da margen.
const UPSTREAM_TIMEOUT_MS = 600_000

export async function POST(req: NextRequest) {
  let body: { query?: unknown; conversation_id?: unknown; inputs?: unknown; user?: unknown; sugerida?: unknown }
  try {
    body = await req.json()
  } catch {
    return errorJson(400, 'Solicitud inválida.')
  }
  const user = await usuarioDe(req, body.user)
  if (!user) return badUser()
  let query = typeof body.query === 'string' ? body.query.replace(/[\u2063\u2064]/g, '').trim() : ''
  if (!query) return errorJson(400, 'Escribe una pregunta.')
  if (query.length > 4000) return errorJson(400, 'La pregunta es demasiado larga (máximo 4000 caracteres).')
  const conversation_id = typeof body.conversation_id === 'string' && body.conversation_id ? body.conversation_id : undefined
  const inputs: Record<string, string | number> = {}
  if (body.inputs && typeof body.inputs === 'object') {
    for (const [k, v] of Object.entries(body.inputs as Record<string, unknown>)) {
      if (typeof v === 'string' && v.trim() !== '') inputs[k] = v.trim()
      else if (typeof v === 'number' && Number.isFinite(v)) inputs[k] = v
    }
  }

  // v3 (2-dic): las preguntas de los botones llevan una marca invisible (U+2063) al inicio para que el Chatflow
  // se salte "Preparar pregunta". Solo si MARCAR_SUGERIDAS=true (.env.v3.local); la v1 y la v2 no la reciben.
  if (body.sugerida === true && (process.env.MARCAR_SUGERIDAS || '').trim().toLowerCase() === 'true') {
    query = '\u2063' + query
  }

  // v5 (9-dic): con FILTROS_EN_PREGUNTA=true los filtros van al final de la pregunta (Dify congela los inputs en la
  // primera pregunta y así no se podrían cambiar). Ver lib/marcaFiltros.ts y el Chatflow v4.
  if ((process.env.FILTROS_EN_PREGUNTA || '').trim().toLowerCase() === 'true') {
    query += armarMarca(inputs)
    for (const v of VARIABLES_FILTRO) delete inputs[v]
  }

  if (isDemo()) return demoChatStream({ query, user, conversation_id, signal: req.signal })
  if (!isConfigured()) return noKeyError()

  const { espera, salir } = entrar(UPSTREAM_TIMEOUT_MS)
  let upstream: Response
  try {
    upstream = await difyFetch('/chat-messages', {
      method: 'POST',
      timeoutMs: UPSTREAM_TIMEOUT_MS,
      signal: req.signal,
      body: JSON.stringify({ query, inputs, conversation_id, user, response_mode: 'streaming', auto_generate_name: true }),
    })
  } catch (e) {
    salir()
    return networkError(e)
  }
  if (!upstream.ok || !upstream.body) {
    salir()
    return translateDifyError(upstream)
  }

  return new Response(alTerminar(upstream.body, salir), {
    headers: {
      'Content-Type': 'text/event-stream; charset=utf-8',
      'Cache-Control': 'no-cache, no-transform',
      Connection: 'keep-alive',
      'X-Accel-Buffering': 'no',
      ...(espera ? { 'X-Alta-Demanda': '1' } : {}),
    },
  })
}
