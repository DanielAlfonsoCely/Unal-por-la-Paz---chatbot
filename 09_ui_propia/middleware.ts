import { NextRequest, NextResponse } from 'next/server'
import { getToken } from 'next-auth/jwt'
import { acceso, loginActivo } from '@/lib/acceso'

// Con LOGIN_GOOGLE=true nada se ve sin sesión. El permiso se revisa en CADA visita: quitar un correo del .env
// (y recrear el contenedor) o que venza la fecha lo saca aunque tenga la sesión abierta.
export async function middleware(req: NextRequest) {
  if (!loginActivo()) return NextResponse.next()
  const token = await getToken({ req, secret: process.env.NEXTAUTH_SECRET })
  const a = acceso(token?.email)
  if (a === 'ok') return NextResponse.next()
  if (req.nextUrl.pathname.startsWith('/api/'))
    return NextResponse.json({ code: 'sin_sesion', message: 'Tu sesión terminó. Vuelve a entrar.' }, { status: 401 })
  // NEXTAUTH_URL y no req.url: detrás de ngrok el contenedor no sabe su dirección pública
  const url = new URL('/login', process.env.NEXTAUTH_URL || req.url)
  if (token) url.searchParams.set('error', a === 'vencido' ? 'vencido' : 'sin_acceso')
  return NextResponse.redirect(url)
}

export const config = {
  matcher: ['/((?!api/auth/|login$|_next/static/|logo-unal\\.png$).*)'],
}
