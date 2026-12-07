import { redirect } from 'next/navigation'
import BotonLogin from '@/components/BotonLogin'
import { loginActivo } from '@/lib/acceso'
import { LOGO_SRC } from '@/lib/config'

export const dynamic = 'force-dynamic'

const ERRORES: Record<string, string> = {
  sin_acceso: 'Esa cuenta no está en la lista de personas invitadas. Entra con el correo con el que te invitaron.',
  vencido: 'El periodo de prueba ya terminó. Gracias por participar.',
}

export default async function Login({ searchParams }: { searchParams: Promise<{ error?: string | string[] }> }) {
  if (!loginActivo()) redirect('/')
  const { error } = await searchParams
  const e = Array.isArray(error) ? error[0] : error
  return (
    <main className="login">
      <div className="login-caja">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={LOGO_SRC} alt="Universidad Nacional de Colombia" width={96} height={96} />
        <h1>Asistente de investigación</h1>
        <p>Para entrar, usa el correo con el que te invitaron.</p>
        {e && (
          <div className="banner banner-error" role="alert">
            <span>{ERRORES[e] || 'No se pudo iniciar sesión. Intenta de nuevo.'}</span>
          </div>
        )}
        <BotonLogin />
        <p className="login-aviso">
          Durante la prueba, el equipo del proyecto podrá revisar las conversaciones y comentarios.
        </p>
      </div>
    </main>
  )
}
