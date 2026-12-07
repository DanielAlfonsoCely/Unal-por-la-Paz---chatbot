// Quién puede entrar (login con Google). Lo usan el middleware y las rutas del servidor; todo sale del .env:
//   LOGIN_GOOGLE=true                 enciende el login (la v3 no lo tiene y sigue abierta)
//   CORREOS_EQUIPO=a@x,b@y            entran siempre
//   CORREOS_PROFES=c@x,d@y            entran hasta PROFES_HASTA, incluido ese día (hora de Colombia)
//   PROFES_HASTA=2026-12-16           si falta o está mal escrita, los de CORREOS_PROFES no entran

export const loginActivo = () => (process.env.LOGIN_GOOGLE || '').trim().toLowerCase() === 'true'

/** BORRAR_CONVERSACIONES=false: nadie borra (prueba con profesores: lo borrado desaparecería de /admin). */
export const puedeBorrar = () => (process.env.BORRAR_CONVERSACIONES || '').trim().toLowerCase() !== 'false'

const lista = (v?: string) => (v || '').toLowerCase().split(/[\s,;]+/).filter(Boolean)

export type Acceso = 'ok' | 'vencido' | 'no'

export function acceso(correo?: string | null): Acceso {
  const c = (correo || '').trim().toLowerCase()
  if (!c) return 'no'
  if (lista(process.env.CORREOS_EQUIPO).includes(c)) return 'ok'
  if (!lista(process.env.CORREOS_PROFES).includes(c)) return 'no'
  const hasta = (process.env.PROFES_HASTA || '').trim()
  const fin = /^\d{4}-\d{2}-\d{2}$/.test(hasta) ? Date.parse(`${hasta}T23:59:59-05:00`) : NaN
  return Number.isFinite(fin) && Date.now() <= fin ? 'ok' : 'vencido'
}

/** Todas las personas invitadas, para el panel. */
export const invitados = () => [
  ...new Map([
    ...lista(process.env.CORREOS_PROFES).map((c) => [c, 'Profesor'] as const),
    ...lista(process.env.CORREOS_EQUIPO).map((c) => [c, 'Equipo'] as const),
  ]),
].map(([correo, grupo]) => ({ correo, grupo }))

/** CORREOS_ADMIN=a@x,b@y: quién ve /admin. Además tiene que poder entrar al chat. */
export const esAdmin = (correo?: string | null) =>
  loginActivo() && acceso(correo) === 'ok' && lista(process.env.CORREOS_ADMIN).includes((correo || '').trim().toLowerCase())
