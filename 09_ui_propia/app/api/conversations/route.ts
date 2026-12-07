import { NextRequest } from 'next/server'
import { difyFetch, isConfigured, isDemo, networkError, translateDifyError } from '@/lib/server/dify'
import { demoConversations } from '@/lib/server/demo'
import { badUser, usuarioDe } from '@/lib/server/user'

export const dynamic = 'force-dynamic'

export async function GET(req: NextRequest) {
  const user = await usuarioDe(req, req.nextUrl.searchParams.get('user'))
  if (!user) return badUser()
  if (isDemo()) return Response.json(demoConversations(user))
  if (!isConfigured()) return Response.json({ data: [], has_more: false })
  try {
    const res = await difyFetch(`/conversations?user=${encodeURIComponent(user)}&limit=50&sort_by=-updated_at`)
    if (!res.ok) return translateDifyError(res)
    const json = await res.json()
    const data = (json.data || []).map((c: { id: string; name?: string; created_at: number; inputs?: Record<string, unknown> }) => ({
      id: c.id,
      name: c.name || 'Conversación',
      created_at: c.created_at,
      // filtros con que empezó la conversación (solo texto no vacío), para mostrarlos al abrirla
      inputs: Object.fromEntries(
        Object.entries(c.inputs || {}).filter(([, v]) => typeof v === 'string' && v.trim() !== ''),
      ) as Record<string, string>,
    }))
    return Response.json({ data, has_more: !!json.has_more })
  } catch (e) {
    return networkError(e)
  }
}
