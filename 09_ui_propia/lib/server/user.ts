import 'server-only'
import type { NextRequest } from 'next/server'
import { getToken } from 'next-auth/jwt'
import { acceso, correoEnLista, loginActivo } from '@/lib/acceso'

/** Valida el identificador anónimo que manda el navegador (versiones sin login). */
function cleanUser(v: unknown): string | null {
  if (typeof v !== 'string') return null
  const s = v.trim()
  return /^[A-Za-z0-9_-]{6,80}$/.test(s) ? s : null
}

/**
 * Usuario para Dify. Con login es SIEMPRE el correo de la sesión: lo que diga el navegador se ignora, para que
 * nadie pueda leer conversaciones ajenas. Sin login, el identificador anónimo de antes.
 */
export async function usuarioDe(req: NextRequest, declarado: unknown): Promise<string | null> {
  if (!loginActivo()) return cleanUser(declarado)
  const token = await getToken({ req, secret: process.env.NEXTAUTH_SECRET })
  return acceso(token?.email) === 'ok' ? correoEnLista(token?.email) ?? null : null
}

export const badUser = () =>
  loginActivo()
    ? Response.json({ code: 'sin_sesion', message: 'Tu sesión terminó. Vuelve a entrar.' }, { status: 401 })
    : Response.json({ code: 'bad_user', message: 'Identificador de usuario inválido.' }, { status: 400 })
