import NextAuth from 'next-auth'
import { opcionesAuth } from '@/lib/server/auth'

export const dynamic = 'force-dynamic'

const handler = NextAuth(opcionesAuth)
export { handler as GET, handler as POST }
