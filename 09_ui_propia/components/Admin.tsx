'use client'

import { useCallback, useEffect, useMemo, useState } from 'react'
import MessageView from './Message'
import { api } from '@/lib/client'
import type { DatosAdmin, Rating } from '@/lib/types'

type Pestana = 'usuarios' | 'conversaciones' | 'valoraciones' | 'comentarios'

const cuando = (s: number) =>
  new Date(s * 1000).toLocaleString('es-CO', { timeZone: 'America/Bogota', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })
const Pulgar = ({ r }: { r: Rating }) => (r ? <span title={r === 'like' ? 'Buena respuesta' : 'Mala respuesta'}>{r === 'like' ? '👍' : '👎'}</span> : null)

export default function Admin() {
  const [datos, setDatos] = useState<DatosAdmin | null>(null)
  const [error, setError] = useState('')
  const [cargando, setCargando] = useState(false)
  const [tab, setTab] = useState<Pestana>('usuarios')
  const [persona, setPersona] = useState('')
  const [abierta, setAbierta] = useState('')
  const [pulgar, setPulgar] = useState<'' | 'like' | 'dislike'>('')

  const cargar = useCallback(async () => {
    setCargando(true)
    setError('')
    try {
      setDatos(await api.admin())
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setCargando(false)
    }
  }, [])
  useEffect(() => { cargar() }, [cargar])

  const usuarios = useMemo(() => (datos?.personas ?? []).map((p) => {
    const cs = datos!.conversaciones.filter((c) => c.correo === p.correo)
    const ms = cs.flatMap((c) => c.mensajes)
    return {
      ...p, conversaciones: cs.length, preguntas: ms.length,
      si: ms.filter((m) => m.rating === 'like').length, no: ms.filter((m) => m.rating === 'dislike').length,
      comentarios: datos!.comentarios.filter((c) => c.correo === p.correo).length,
      ultima: cs.reduce((a, c) => Math.max(a, c.ultima), 0),
    }
  }).sort((a, b) => b.ultima - a.ultima || a.correo.localeCompare(b.correo)), [datos])

  const convs = (datos?.conversaciones ?? []).filter((c) => !persona || c.correo === persona)
  const conv = convs.find((c) => c.id === abierta)
  const todasVal = useMemo(() => (datos?.conversaciones ?? [])
    .flatMap((c) => c.mensajes.filter((m) => m.rating).map((m) => ({ ...m, correo: c.correo, conv: c.id })))
    .sort((a, b) => b.fecha - a.fecha), [datos])
  const vals = todasVal.filter((v) => (!persona || v.correo === persona) && (!pulgar || v.rating === pulgar))
  const coms = (datos?.comentarios ?? []).filter((c) => !persona || c.correo === persona)

  const abrir = (correo: string, id: string, mensaje?: string) => {
    setPersona(correo)
    setAbierta(id)
    setTab('conversaciones')
    if (mensaje) setTimeout(() => document.getElementById(`m-${mensaje}`)?.scrollIntoView({ block: 'start' }), 80)
  }

  const tabs: [Pestana, string][] = [
    ['usuarios', `Usuarios (${usuarios.length})`],
    ['conversaciones', `Conversaciones (${datos?.conversaciones.length ?? 0})`],
    ['valoraciones', `Valoraciones (${todasVal.length})`],
    ['comentarios', `Comentarios (${datos?.comentarios.length ?? 0})`],
  ]

  return (
    <div className="adm">
      <header className="adm-hdr">
        <h1>Panel</h1>
        <div>
          <a href="/">Volver al chat</a>
          <button type="button" onClick={cargar} disabled={cargando}>{cargando ? 'Cargando…' : 'Actualizar'}</button>
          <button type="button" disabled title="Próximamente">Descargar Excel</button>
        </div>
      </header>
      <nav className="adm-tabs" aria-label="Secciones">
        {tabs.map(([k, t]) => (
          <button key={k} type="button" className={tab === k ? 'on' : ''} aria-current={tab === k ? 'page' : undefined} onClick={() => setTab(k)}>{t}</button>
        ))}
        {tab !== 'usuarios' && (
          <select value={persona} onChange={(e) => { setPersona(e.target.value); setAbierta('') }} aria-label="Filtrar por usuario">
            <option value="">Todos los usuarios</option>
            {usuarios.map((u) => <option key={u.correo} value={u.correo}>{u.correo}</option>)}
          </select>
        )}
        {tab === 'valoraciones' && (
          <select value={pulgar} onChange={(e) => setPulgar(e.target.value as typeof pulgar)} aria-label="Filtrar por valoración">
            <option value="">👍 y 👎</option>
            <option value="like">Solo 👍</option>
            <option value="dislike">Solo 👎</option>
          </select>
        )}
      </nav>
      <main className="adm-main">
        {error && <div className="banner banner-error" role="alert"><span>{error}</span></div>}
        {datos?.avisos.map((a) => <div key={a} className="banner banner-warn" role="status"><span>{a}</span></div>)}
        {!datos && !error && <p className="adm-vacio">Cargando…</p>}

        {datos && tab === 'usuarios' && (
          <div className="adm-tabla">
            <table>
              <thead><tr><th>Usuario</th><th>Grupo</th><th>Conversaciones</th><th>Preguntas</th><th>👍</th><th>👎</th><th>Comentarios</th><th>Última actividad</th></tr></thead>
              <tbody>
                {usuarios.map((u) => (
                  <tr key={u.correo}>
                    <td><button type="button" className="adm-link" onClick={() => { setPersona(u.correo); setAbierta(''); setTab('conversaciones') }}>{u.correo}</button></td>
                    <td>{u.grupo}</td><td>{u.conversaciones}</td><td>{u.preguntas}</td><td>{u.si}</td><td>{u.no}</td><td>{u.comentarios}</td>
                    <td>{u.ultima ? cuando(u.ultima) : 'No ha preguntado'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {datos && tab === 'conversaciones' && (
          <div className={`adm-convs${conv ? ' adm-con-abierta' : ''}`}>
            <ul className="adm-lista">
              {convs.length === 0 && <li className="adm-vacio">No hay conversaciones.</li>}
              {convs.map((c) => (
                <li key={c.id}>
                  <button type="button" className={c.id === abierta ? 'on' : ''} onClick={() => setAbierta(c.id)}>
                    <strong>{c.nombre}</strong>
                    <span>{c.correo}</span>
                    <span>{cuando(c.ultima)} · {c.mensajes.length} {c.mensajes.length === 1 ? 'pregunta' : 'preguntas'} {c.mensajes.map((m) => <Pulgar key={m.id} r={m.rating} />)}</span>
                  </button>
                </li>
              ))}
            </ul>
            <section className="adm-detalle" aria-label="Conversación">
              {!conv && <p className="adm-vacio">Elige una conversación para leerla.</p>}
              {conv && (
                <>
                  <button type="button" className="adm-link adm-atras" onClick={() => setAbierta('')}>← Conversaciones</button>
                  <h2>{conv.nombre}</h2>
                  <p className="adm-sub">{conv.correo}</p>
                  {conv.mensajes.map((m) => (
                    <div key={m.id} id={`m-${m.id}`} className="adm-msg">
                      <p className="adm-sub">{cuando(m.fecha)}</p>
                      <MessageView m={{ id: `${m.id}-q`, role: 'user', content: m.pregunta }} user="" />
                      {m.respuesta ? <MessageView m={{ id: m.id, role: 'assistant', content: m.respuesta }} user="" />
                        : <p className="msg-note">Sin respuesta guardada.</p>}
                      {m.rating && <p className="adm-val"><Pulgar r={m.rating} /> {m.comentario || 'Sin comentario'}</p>}
                    </div>
                  ))}
                </>
              )}
            </section>
          </div>
        )}

        {datos && tab === 'valoraciones' && (
          <ul className="adm-tarjetas">
            {vals.length === 0 && <li className="adm-vacio">No hay valoraciones.</li>}
            {vals.map((v) => (
              <li key={v.id}>
                <p className="adm-sub"><Pulgar r={v.rating} /> {v.correo} · respuesta del {cuando(v.fecha)}</p>
                <p className="adm-texto">{v.comentario || <em>Sin comentario</em>}</p>
                <p className="adm-sub">Pregunta: {v.pregunta}</p>
                <button type="button" className="adm-link" onClick={() => abrir(v.correo, v.conv, v.id)}>Ver la conversación</button>
              </li>
            ))}
          </ul>
        )}

        {datos && tab === 'comentarios' && (
          <ul className="adm-tarjetas">
            {coms.length === 0 && <li className="adm-vacio">No hay comentarios.</li>}
            {coms.map((c, i) => (
              <li key={i}>
                <p className="adm-sub">{c.correo} · {cuando(Date.parse(c.fecha) / 1000)}</p>
                <p className="adm-texto">{c.texto}</p>
                {c.conversation_id && datos.conversaciones.some((x) => x.id === c.conversation_id) && (
                  <button type="button" className="adm-link" onClick={() => abrir(c.correo, c.conversation_id!)}>Ver la conversación en la que estaba</button>
                )}
              </li>
            ))}
          </ul>
        )}
      </main>
    </div>
  )
}
