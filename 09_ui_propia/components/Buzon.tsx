'use client'

import { useRef, useState } from 'react'
import { api } from '@/lib/client'
import { IconMail } from './icons'

/** Botón "Enviar comentario" de la barra lateral: un comentario general sobre el chatbot. */
export default function Buzon({ conversationId }: { conversationId?: string }) {
  const ref = useRef<HTMLDialogElement>(null)
  const [texto, setTexto] = useState('')
  const [estado, setEstado] = useState<'' | 'enviando' | 'listo'>('')
  const [error, setError] = useState('')

  const enviar = async () => {
    setEstado('enviando')
    setError('')
    try {
      await api.comentar(texto, conversationId)
      setTexto('')
      setEstado('listo')
    } catch (e) {
      setError((e as Error).message)
      setEstado('')
    }
  }

  return (
    <>
      <button type="button" className="buzon-btn" onClick={() => { setEstado(''); setError(''); ref.current?.showModal() }}>
        <IconMail width={16} height={16} /> Enviar comentario
      </button>
      <dialog ref={ref} className="buzon" aria-labelledby="buzon-titulo" onClick={(e) => e.target === ref.current && ref.current?.close()}>
        <div className="buzon-caja">
          <h2 id="buzon-titulo">Enviar comentario</h2>
          {estado === 'listo' ? (
            <>
              <p>¡Gracias! Tu comentario nos ayuda a mejorar el asistente.</p>
              <div className="val-botones">
                <button type="button" className="btn btn-primary btn-chico" onClick={() => ref.current?.close()}>Cerrar</button>
              </div>
            </>
          ) : (
            <>
              <label htmlFor="buzon-texto">Cuéntanos qué te gustó, qué falló o qué le agregarías.</label>
              <textarea id="buzon-texto" rows={6} maxLength={3000} value={texto} onChange={(e) => setTexto(e.target.value)} />
              {error && <p className="buzon-error" role="alert">{error}</p>}
              <div className="val-botones">
                <button type="button" className="link-muted" onClick={() => ref.current?.close()}>Cancelar</button>
                <button type="button" className="btn btn-primary btn-chico" onClick={enviar} disabled={estado === 'enviando' || !texto.trim()}>
                  {estado === 'enviando' ? 'Enviando…' : 'Enviar'}
                </button>
              </div>
            </>
          )}
        </div>
      </dialog>
    </>
  )
}
