'use client'

import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import Header from './Header'
import Sidebar from './Sidebar'
import { FilterChips, FilterPanel, FilterSummary, filtrosParaEnviar, NOTA_EDITABLE, resumenFiltros, UNICO } from './Filters'
import Composer from './Composer'
import MessageView from './Message'
import { IconAlert, IconChevron, IconFilter } from './icons'
import { api, ApiError, streamChat } from '@/lib/client'
import { getUserId } from '@/lib/user'
import { parseAnswer } from '@/lib/parse'
import { AVISO, BIENVENIDA, MODOS, MOSTRAR_SELECTOR_MODO, VARIABLE_MODO } from '@/lib/config'
import { sortearPreguntas } from '@/lib/preguntas'
import { leerMarca } from '@/lib/marcaFiltros'
import type { AppParams, ChatMessage, Conversation } from '@/lib/types'

const ordenar = (o: Record<string, string>) => Object.keys(o).sort().map((k) => [k, o[k]])

const tmpId = () => `tmp-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`

export default function ChatApp({ correo, admin, borrar = true }: { correo?: string; admin?: boolean; borrar?: boolean }) {
  const [user, setUser] = useState('')
  const [params, setParams] = useState<AppParams | null>(null)
  const [paramsError, setParamsError] = useState('')
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [convLoading, setConvLoading] = useState(true)
  const [convError, setConvError] = useState('')
  const [currentId, setCurrentId] = useState<string | undefined>()
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [loadingConv, setLoadingConv] = useState(false)
  const [streaming, setStreaming] = useState(false)
  const [input, setInput] = useState('')
  // filters: los que se eligen en la bienvenida (para la PRÓXIMA conversación).
  // convFilters: con los que empezó la conversación abierta (Dify los fija al empezar; solo se muestran).
  const [filters, setFilters] = useState<Record<string, string>>({})
  const [defaultFilters, setDefaultFilters] = useState<Record<string, string>>({})
  const [convFilters, setConvFilters] = useState<Record<string, string>>({})
  const [modo, setModo] = useState<string>(MODOS[0].valor)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [confirmId, setConfirmId] = useState<string | undefined>()
  const [settled, setSettled] = useState<Set<string>>(new Set())
  const [banner, setBanner] = useState('')
  const [compact, setCompact] = useState(false)   // encabezado encogido al bajar
  // preguntas iniciales: N al azar de las 18 (una por punto), nuevo sorteo en cada conversación nueva
  const [sorteo, setSorteo] = useState<string[]>([])
  // "Para seguir investigando" plegable (2-dic); se recuerda en este navegador
  const [sugsOcultas, setSugsOcultas] = useState(false)
  useEffect(() => {
    try { setSugsOcultas(localStorage.getItem('paz-sugerencias-ocultas') === '1') } catch {}
  }, [])
  const alternarSugs = () => setSugsOcultas((x) => {
    try { localStorage.setItem('paz-sugerencias-ocultas', x ? '0' : '1') } catch {}
    return !x
  })

  const abortRef = useRef<AbortController | null>(null)
  const taskRef = useRef<string | undefined>(undefined)
  const convRef = useRef<string | undefined>(undefined)
  // v5: filtros con que se mandó la última pregunta de esta conversación (para marcar en el hilo cuándo cambian)
  const ultimosRef = useRef<Record<string, string> | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)
  const innerRef = useRef<HTMLDivElement>(null)
  const stickRef = useRef(true)

  convRef.current = currentId

  // ── carga inicial ──────────────────────────────────────────
  const loadParams = useCallback(async () => {
    setParamsError('')
    try {
      const p = await api.parameters()
      setParams(p)
      setSorteo(sortearPreguntas(p.n_iniciales ?? 4))
      const init: Record<string, string> = {}
      p.user_input_form.forEach((f) => {
        if (f.default) init[f.variable] = String(f.default)
      })
      setDefaultFilters(init)
      setFilters((prev) => ({ ...init, ...prev }))
    } catch (e) {
      setParamsError((e as Error).message)
    }
  }, [])

  const loadConversations = useCallback(async (u: string) => {
    try {
      const list = await api.conversations(u)
      setConversations(list)
      setConvError('')
    } catch {
      setConvError('No se pudo cargar el historial.')
    } finally {
      setConvLoading(false)
    }
  }, [])

  useEffect(() => {
    const u = correo || getUserId()   // con login, el servidor usa siempre el correo de la sesión
    setUser(u)
    loadParams()
    loadConversations(u)
  }, [loadParams, loadConversations, correo])

  // ── autoscroll ─────────────────────────────────────────────
  useEffect(() => {
    const el = scrollRef.current
    const inner = innerRef.current
    if (!el || !inner) return
    const onScroll = () => {
      stickRef.current = el.scrollHeight - el.scrollTop - el.clientHeight < 120
      // con histéresis para que no "tiemble" al cambiar de alto el encabezado
      if (el.scrollTop > 60) setCompact(true)
      else if (el.scrollTop < 8) setCompact(false)
    }
    el.addEventListener('scroll', onScroll, { passive: true })
    const ro = new ResizeObserver(() => {
      if (stickRef.current) el.scrollTop = el.scrollHeight
    })
    ro.observe(inner)
    return () => {
      el.removeEventListener('scroll', onScroll)
      ro.disconnect()
    }
  }, [])

  const onSettled = useCallback((id: string) => {
    setSettled((s) => (s.has(id) ? s : new Set(s).add(id)))
  }, [])

  const patchMsg = (id: string, fn: (m: ChatMessage) => ChatMessage) =>
    setMessages((ms) => ms.map((m) => (m.id === id ? fn(m) : m)))

  // ── enviar ─────────────────────────────────────────────────
  const send = useCallback(
    async (text: string, sugerida = false) => {
      // sugerida: viene de un botón (bienvenida o "Para seguir investigando"); la v3 se salta "Preparar pregunta"
      const query = text.trim()
      if (!query || streaming || !user) return
      setBanner('')
      setInput('')
      // el aviso de filtros NO se borra al enviar: Dify mantiene los filtros con que empezó la conversación
      setSidebarOpen(false)
      stickRef.current = true

      const botId = tmpId()
      const enviados = filtrosParaEnviar(filters)       // resuelve "Solo ese año" y quita lo vacío
      let filtrosNuevos: ChatMessage['filtrosNuevos']
      if (params?.filtros_editables) {
        const antes = ultimosRef.current
        const cambio = antes ? JSON.stringify(ordenar(antes)) !== JSON.stringify(ordenar(enviados)) : Object.keys(enviados).length > 0
        if (cambio) filtrosNuevos = { chips: resumenFiltros(params.user_input_form, enviados), primero: !antes }
        ultimosRef.current = enviados
      }
      setMessages((ms) => [
        ...ms,
        { id: tmpId(), role: 'user', content: query, filtrosNuevos },
        { id: botId, role: 'assistant', content: '', streaming: true, animate: true, phase: 'buscando' },
      ])
      setStreaming(true)
      const ac = new AbortController()
      abortRef.current = ac
      taskRef.current = undefined

      const inputs: Record<string, unknown> = { ...enviados }
      if (MOSTRAR_SELECTOR_MODO) inputs[VARIABLE_MODO] = modo
      const wasNew = !convRef.current
      if (wasNew) setConvFilters(enviados)

      let error: string | undefined
      try {
        await streamChat(
          { query, conversation_id: convRef.current, inputs, user, sugerida },
          {
            onIds: ({ conversation_id, message_id, task_id }) => {
              if (message_id) patchMsg(botId, (m) => ({ ...m, difyId: message_id }))
              if (task_id) taskRef.current = task_id
              if (conversation_id && !convRef.current) {
                convRef.current = conversation_id
                setCurrentId(conversation_id)
              }
            },
            onDemanda: () => patchMsg(botId, (m) => ({ ...m, demanda: true })),
            onPhase: (phase) => patchMsg(botId, (m) => ({ ...m, phase })),
            onChunk: (t) => patchMsg(botId, (m) => ({ ...m, content: m.content + t })),
            onReplace: (t) => patchMsg(botId, (m) => ({ ...m, content: t })),
          },
          ac.signal,
        )
      } catch (e) {
        const err = e as ApiError
        error = err.message || 'Ocurrió un error inesperado. Intenta de nuevo.'
        if (err.status === 404 && convRef.current) {
          convRef.current = undefined
          setCurrentId(undefined)
        }
      } finally {
        const stopped = ac.signal.aborted
        patchMsg(botId, (m) => ({ ...m, streaming: false, error, stopped: stopped && !error }))
        setStreaming(false)
        abortRef.current = null
        // Refresca el historial (Dify genera el nombre de la conversación unos segundos después).
        loadConversations(user)
        if (wasNew) setTimeout(() => loadConversations(user), 5000)
      }
    },
    [streaming, user, filters, modo, loadConversations, params],
  )

  const stop = useCallback(() => {
    if (taskRef.current && user) api.stop(user, taskRef.current)
    abortRef.current?.abort()
  }, [user])

  // ── historial ──────────────────────────────────────────────
  // keep = true: "Cambiar filtros" (arranca con los filtros de la conversación actual para ajustarlos);
  // keep = false: "Nueva conversación" (filtros en blanco).
  const newConversation = (keep = false) => {
    if (streaming) return
    const previos = { ...convFilters }
    if (previos.anio_desde && previos.anio_hasta === previos.anio_desde) previos.anio_hasta = UNICO   // vuelve a "Solo 2016"
    setFilters(keep ? { ...defaultFilters, ...previos } : { ...defaultFilters })
    setConvFilters({})
    ultimosRef.current = null
    setCurrentId(undefined)
    setMessages([])
    setInput('')
    setSidebarOpen(false)
    setBanner('')
    setSorteo(sortearPreguntas(params?.n_iniciales ?? 4))
    setCompact(false)
  }

  const openConversation = async (id: string) => {
    if (streaming || id === currentId) {
      setSidebarOpen(false)
      return
    }
    setLoadingConv(true)
    setBanner('')
    setSidebarOpen(false)
    try {
      const data = await api.messages(user, id)
      const ms: ChatMessage[] = []
      let antes: Record<string, string> | null = null
      data.forEach((d) => {
        const { texto, filtros } = leerMarca(d.query)
        let filtrosNuevos: ChatMessage['filtrosNuevos']
        if (params?.filtros_editables) {
          const cambio = antes ? JSON.stringify(ordenar(antes)) !== JSON.stringify(ordenar(filtros)) : Object.keys(filtros).length > 0
          if (cambio) filtrosNuevos = { chips: resumenFiltros(params.user_input_form, filtros), primero: !antes }
          antes = filtros
        }
        ms.push({ id: `${d.id}-q`, role: 'user', content: texto, filtrosNuevos })
        ms.push({ id: d.id, role: 'assistant', content: d.answer || '', difyId: d.id, rating: d.rating })
      })
      stickRef.current = true
      setCurrentId(id)
      setMessages(ms)
      if (params?.filtros_editables) {
        // sigue con los filtros de la última pregunta ("Solo 2016" vuelve a verse así)
        const f: Record<string, string> = { ...(antes ?? {}) }
        ultimosRef.current = antes
        if (f.anio_desde && f.anio_hasta === f.anio_desde) f.anio_hasta = UNICO
        setFilters({ ...defaultFilters, ...f })
      } else setConvFilters(conversations.find((c) => c.id === id)?.inputs ?? {})
    } catch (e) {
      setBanner((e as Error).message || 'No se pudo abrir la conversación.')
      if ((e as ApiError).status === 404) loadConversations(user)
    } finally {
      setLoadingConv(false)
    }
  }

  const deleteConversation = async (id: string) => {
    setConfirmId(undefined)
    const prev = conversations
    setConversations((cs) => cs.filter((c) => c.id !== id))
    if (id === currentId) newConversation()
    try {
      await api.deleteConversation(user, id)
    } catch (e) {
      setConversations(prev)
      setBanner((e as Error).message || 'No se pudo borrar la conversación.')
    }
  }

  // ── derivados ──────────────────────────────────────────────
  const fields = params?.user_input_form ?? []
  const notConfigured = params && !params.configured
  const last = messages[messages.length - 1]
  // si PREGUNTAS_INICIALES=0, se usan las de apertura configuradas en Dify
  const iniciales = sorteo.length ? sorteo : params?.suggested_questions ?? []
  const followUps = useMemo(() => {
    if (!last || last.role !== 'assistant' || last.streaming || last.error || !settled.has(last.id)) return []
    // Si la última respuesta no trae sugerencias (no encontró información), se dejan las de la
    // respuesta anterior que sí las tenía; si ninguna las tiene, las iniciales.
    for (let i = messages.length - 1; i >= 0; i--) {
      const m = messages[i]
      if (m.role !== 'assistant' || m.error) continue
      const s = parseAnswer(m.content).suggestions
      if (s.length) return s
    }
    return iniciales
  }, [last, settled, messages, iniciales])
  const enConversacion = messages.length > 0 || !!currentId
  const desactivado = !user || !!notConfigured || loadingConv
  const editables = !!params?.filtros_editables
  const panelFiltros = (
    <FilterPanel
      fields={fields}
      values={filters}
      onChange={(k, v) => setFilters((f) => ({ ...f, [k]: v }))}
      onClear={() => setFilters({ ...defaultFilters })}
      nota={editables ? NOTA_EDITABLE : undefined}
    />
  )
  const filtrosLaterales = editables ? panelFiltros : enConversacion ? (
    <FilterSummary fields={fields} values={convFilters} onChange={() => newConversation(true)} disabled={streaming} />
  ) : (
    <FilterPanel
      fields={fields}
      values={filters}
      onChange={(k, v) => setFilters((f) => ({ ...f, [k]: v }))}
      onClear={() => setFilters({ ...defaultFilters })}
    />
  )

  return (
    <div className="app">
      <Header onMenu={() => setSidebarOpen(true)} demo={!!params?.demo} compact={compact} />
      <div className="body">
        <Sidebar
          open={sidebarOpen}
          onClose={() => setSidebarOpen(false)}
          conversations={conversations}
          currentId={currentId}
          loading={convLoading}
          error={convError}
          busy={streaming}
          onNew={() => newConversation(false)}
          onOpen={openConversation}
          onDelete={deleteConversation}
          confirmId={confirmId}
          setConfirmId={setConfirmId}
          filtros={filtrosLaterales}
          correo={correo}
          admin={admin}
          borrar={borrar}
        />
        <main className="main">
          {((fields.length > 0 && (messages.length > 0 || !!currentId)) || MOSTRAR_SELECTOR_MODO) && (
            <div className="toolbar toolbar-mobile">
              {MOSTRAR_SELECTOR_MODO && (
                <div className="modes" role="radiogroup" aria-label="Modo">
                  {MODOS.map((m) => (
                    <button
                      key={m.valor}
                      role="radio"
                      aria-checked={modo === m.valor}
                      className={`mode${modo === m.valor ? ' mode-on' : ''}`}
                      onClick={() => setModo(m.valor)}
                      disabled={streaming}
                    >
                      {m.etiqueta}
                    </button>
                  ))}
                </div>
              )}
              {(messages.length > 0 || !!currentId) && (
                <FilterChips
                  fields={fields}
                  values={editables ? filters : convFilters}
                  onChange={editables ? () => setSidebarOpen(true) : () => newConversation(true)}
                  disabled={editables ? false : streaming}
                  nota={editables ? NOTA_EDITABLE : undefined}
                />
              )}
            </div>
          )}

          <div className="scroll" ref={scrollRef}>
            <div className="thread" ref={innerRef}>
              {notConfigured && (
                <div className="banner banner-warn" role="status">
                  <IconAlert width={18} height={18} />
                  <span>
                    El asistente todavía no está conectado a Dify. Falta configurar <code>DIFY_APP_KEY</code> en{' '}
                    <code>.env.local</code> (o activar <code>DEMO_MODE=true</code> para probar la interfaz).
                  </span>
                </div>
              )}
              {paramsError && (
                <div className="banner banner-error" role="alert">
                  <IconAlert width={18} height={18} />
                  <span>{paramsError}</span>
                  <button className="link-muted" onClick={loadParams}>Reintentar</button>
                </div>
              )}

              {messages.length === 0 && !loadingConv && (
                <>
                  <div className="welcome">
                    <p className="welcome-kicker">Asistente de investigación</p>
                    <p className="welcome-text">{BIENVENIDA}</p>
                    {fields.length > 0 && (
                      <button type="button" className="fbtn-mobile" onClick={() => setSidebarOpen(true)}>
                        <IconFilter width={16} height={16} /> ¿Dónde buscar? <span>Periodo de publicación, tipo y sede</span>
                      </button>
                    )}
                  </div>
                  {iniciales.length > 0 && (
                    <section className="sugs" aria-label="Preguntas sugeridas">
                      <span className="sugs-label">Preguntas sugeridas</span>
                      <div className="sugs-grid">
                        {iniciales.map((q) => (
                          <button key={q} className="chip sug" onClick={() => send(q, true)} disabled={desactivado}>{q}</button>
                        ))}
                      </div>
                    </section>
                  )}
                </>
              )}
              {loadingConv && <p className="loading-conv">Cargando conversación…</p>}

              {messages.map((m) => (
                <div key={m.id} className="msg-wrap">
                  {m.filtrosNuevos && (
                    <div className="filtros-cambio" role="note">
                      <IconFilter width={13} height={13} aria-hidden />
                      <span>{m.filtrosNuevos.primero ? 'Buscando en:' : 'Filtros cambiados:'}</span>
                      <span className="filtros-cambio-chips">
                        {m.filtrosNuevos.chips.length ? m.filtrosNuevos.chips.join(' · ') : 'todo el repositorio (2011–2021)'}
                      </span>
                    </div>
                  )}
                  <MessageView m={m} user={user} onSettled={onSettled} />
                </div>
              ))}

              {messages.length > 0 && followUps.length > 0 && !streaming && (
                <section className="sugs sugs-follow" aria-label="Para seguir investigando">
                  <button type="button" className="sugs-label sugs-toggle" onClick={alternarSugs}
                    aria-expanded={!sugsOcultas} aria-controls="sugs-follow-grid"
                    title={sugsOcultas ? 'Mostrar preguntas' : 'Ocultar preguntas'}>
                    Para seguir investigando
                    <IconChevron width={14} height={14} className={`sugs-chevron${sugsOcultas ? ' cerrado' : ''}`} />
                  </button>
                  {!sugsOcultas && (
                    <div className="sugs-grid" id="sugs-follow-grid">
                      {followUps.map((q) => (
                        <button key={q} className="chip sug" onClick={() => send(q, true)} disabled={desactivado}>{q}</button>
                      ))}
                    </div>
                  )}
                </section>
              )}

              {banner && (
                <div className="banner banner-error" role="alert">
                  <IconAlert width={18} height={18} />
                  <span>{banner}</span>
                  <button className="link-muted" onClick={() => setBanner('')}>Cerrar</button>
                </div>
              )}
            </div>
          </div>

          <div className="bottom">
            <Composer
              value={input}
              onChange={setInput}
              onSend={send}
              onStop={stop}
              streaming={streaming}
              disabled={desactivado}
            />
            <p className="disclaimer">{AVISO}</p>
          </div>
        </main>
      </div>
    </div>
  )
}
