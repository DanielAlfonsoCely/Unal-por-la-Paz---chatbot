// Quién puede entrar (login con Google). Lo usan el middleware y las rutas del servidor; todo sale del .env:
//   LOGIN_GOOGLE=true                 enciende el login (la v3 no lo tiene y sigue abierta)
//   CORREOS_EQUIPO=a@x,b@y            entran siempre
//   CORREOS_PROFES=c@x,d@y            entran hasta PROFES_HASTA, incluido ese día (hora de Colombia)
//   PROFES_HASTA=2026-12-16           si falta o está mal escrita, los de CORREOS_PROFES no entran

export const loginActivo = () => (process.env.LOGIN_GOOGLE || '').trim().toLowerCase() === 'true'

/** BORRAR_CONVERSACIONES=false: nadie borra (prueba con profesores: lo borrado desaparecería de /admin). */
export const puedeBorrar = () => (process.env.BORRAR_CONVERSACIONES || '').trim().toLowerCase() !== 'false'

const lista = (v?: string) => (v || '').toLowerCase().split(/[\s,;]+/).filter(Boolean)

/** Gmail ignora los puntos y lo que va después de "+": para Google es la misma cuenta. */
const igual = (c: string) => {
  const [u, d] = c.trim().toLowerCase().split('@')
  return d === 'gmail.com' ? `${u.split('+')[0].replace(/\./g, '')}@${d}` : `${u}@${d}`
}
const buscar = (v: string | undefined, correo: string) => lista(v).find((x) => igual(x) === igual(correo))

/** El correo tal como está en la lista del .env (es el usuario en Dify y lo que busca /admin). */
export const correoEnLista = (correo?: string | null) =>
  correo ? buscar(process.env.CORREOS_EQUIPO, correo) || buscar(process.env.CORREOS_PROFES, correo) : undefined

export type Acceso = 'ok' | 'vencido' | 'no'

export function acceso(correo?: string | null): Acceso {
  const c = (correo || '').trim().toLowerCase()
  if (!c) return 'no'
  if (buscar(process.env.CORREOS_EQUIPO, c)) return 'ok'
  if (!buscar(process.env.CORREOS_PROFES, c)) return 'no'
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
  loginActivo() && acceso(correo) === 'ok' && !!buscar(process.env.CORREOS_ADMIN, correo || '')
