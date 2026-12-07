import { NextRequest } from 'next/server'
import { loginActivo } from '@/lib/acceso'
import { guardarComentario } from '@/lib/server/comentarios'
import { errorJson } from '@/lib/server/dify'
import { badUser, usuarioDe } from '@/lib/server/user'

export const dynamic = 'force-dynamic'
export const runtime = 'nodejs'

export async function POST(req: NextRequest) {
  if (!loginActivo()) return errorJson(404, 'No disponible.')
  const correo = await usuarioDe(req, null)
  if (!correo) return badUser()
  const body = await req.json().catch(() => ({}))
  const texto = typeof body.texto === 'string' ? body.texto.trim() : ''
  if (!texto) return errorJson(400, 'Escribe tu comentario.')
  if (texto.length > 3000) return errorJson(400, 'El comentario es muy largo (máximo 3000 caracteres).')
  const conv = typeof body.conversation_id === 'string' && /^[0-9a-f-]{36}$/i.test(body.conversation_id) ? body.conversation_id : undefined
  try {
    await guardarComentario({ fecha: new Date().toISOString(), correo, texto, conversation_id: conv })
    return Response.json({ result: 'success' })
  } catch (e) {
    console.error('[comentarios]', e)
    return errorJson(500, 'No se pudo guardar el comentario. Intenta de nuevo.')
  }
}
