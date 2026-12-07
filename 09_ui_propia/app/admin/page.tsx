import { getServerSession } from 'next-auth'
import { notFound } from 'next/navigation'
import Admin from '@/components/Admin'
import { esAdmin } from '@/lib/acceso'
import { opcionesAuth } from '@/lib/server/auth'

export const dynamic = 'force-dynamic'

export default async function Page() {
  const s = await getServerSession(opcionesAuth)
  if (!esAdmin(s?.user?.email)) notFound()
  return <Admin />
}
