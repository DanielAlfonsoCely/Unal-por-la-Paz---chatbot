import { getServerSession } from 'next-auth'
import ChatApp from '@/components/ChatApp'
import { loginActivo } from '@/lib/acceso'
import { opcionesAuth } from '@/lib/server/auth'

export const dynamic = 'force-dynamic'

export default async function Page() {
  const sesion = loginActivo() ? await getServerSession(opcionesAuth) : null
  return <ChatApp correo={sesion?.user?.email?.toLowerCase()} />
}
