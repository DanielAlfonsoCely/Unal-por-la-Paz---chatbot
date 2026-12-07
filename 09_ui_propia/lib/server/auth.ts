import 'server-only'
import type { NextAuthOptions } from 'next-auth'
import GoogleProvider from 'next-auth/providers/google'
import { acceso } from '@/lib/acceso'

export const opcionesAuth: NextAuthOptions = {
  secret: process.env.NEXTAUTH_SECRET,
  providers: [
    GoogleProvider({
      clientId: process.env.GOOGLE_CLIENT_ID || '',
      clientSecret: process.env.GOOGLE_CLIENT_SECRET || '',
      httpOptions: { timeout: 15_000 },
      // Solo nombre y correo; siempre pregunta con qué cuenta entrar.
      authorization: { params: { scope: 'openid email profile', prompt: 'select_account' } },
    }),
  ],
  session: { strategy: 'jwt', maxAge: 7 * 24 * 60 * 60 },
  pages: { signIn: '/login', error: '/login' },
  callbacks: {
    async signIn({ profile }) {
      const p = profile as { email?: string; email_verified?: boolean } | undefined
      const a = p?.email_verified === true ? acceso(p.email) : 'no'
      if (a === 'ok') return true
      console.warn('[login] rechazado:', p?.email, a)
      return a === 'vencido' ? '/login?error=vencido' : '/login?error=sin_acceso'
    },
  },
}
