import { NextRequest } from 'next/server'
import { difyFetch, errorJson, isConfigured, isDemo, networkError, noKeyError, translateDifyError } from '@/lib/server/dify'
import { badUser, usuarioDe } from '@/lib/server/user'

export const dynamic = 'force-dynamic'

/** 👍/👎 de una respuesta, con comentario opcional. Queda en Dify como feedback del mensaje (rating null = quitarlo). */
export async function POST(req: NextRequest) {
  const body = await req.json().catch(() => ({}))
  const user = await usuarioDe(req, body.user)
  if (!user) return badUser()
  const id = typeof body.message_id === 'string' ? body.message_id : ''
  if (!/^[0-9a-f-]{36}$/i.test(id)) return errorJson(400, 'Falta la respuesta que quieres valorar.')
  const rating = body.rating ?? null
  if (rating !== 'like' && rating !== 'dislike' && rating !== null) return errorJson(400, 'Valoración inválida.')
  const content = typeof body.content === 'string' ? body.content.trim().slice(0, 3000) : ''
  if (isDemo()) return Response.json({ result: 'success' })
  if (!isConfigured()) return noKeyError()
  try {
    const res = await difyFetch(`/messages/${id}/feedbacks`, {
      method: 'POST',
      body: JSON.stringify({ rating, user, content: rating ? content : '' }),
    })
    if (!res.ok) return translateDifyError(res)
    return Response.json({ result: 'success' })
  } catch (e) {
    return networkError(e)
  }
}
