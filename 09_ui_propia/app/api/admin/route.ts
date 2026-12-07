import { NextRequest } from 'next/server'
import { esAdmin } from '@/lib/acceso'
import { datosAdmin } from '@/lib/server/admin'
import { errorJson, networkError } from '@/lib/server/dify'
import { badUser, usuarioDe } from '@/lib/server/user'

export const dynamic = 'force-dynamic'
export const runtime = 'nodejs'

export async function GET(req: NextRequest) {
  const correo = await usuarioDe(req, null)
  if (!correo) return badUser()
  if (!esAdmin(correo)) return errorJson(403, 'No tienes permiso para ver esto.')
  try {
    return Response.json(await datosAdmin(), { headers: { 'Cache-Control': 'no-store' } })
  } catch (e) {
    return networkError(e)
  }
}
