'use client'

import { useId, useState } from 'react'
import { api } from '@/lib/client'
import type { Rating } from '@/lib/types'
import { IconThumb } from './icons'

/** 👍/👎 de una respuesta. El pulgar se guarda de una vez; el comentario es opcional. Otro clic lo quita. */
export default function Valoracion({ user, messageId, inicial }: { user: string; messageId: string; inicial?: Rating }) {
  const [rating, setRating] = useState<Rating>(inicial ?? null)
  const [abierto, setAbierto] = useState(false)
  const [texto, setTexto] = useState('')
  const [ocupado, setOcupado] = useState(false)
  const [nota, setNota] = useState('')
  const campo = useId()

  const guardar = async (r: Rating, content = '') => {
    setOcupado(true)
    setNota('')
    try {
      await api.feedback({ user, message_id: messageId, rating: r, content })
      return true
    } catch {
      setNota('No se pudo guardar. Intenta de nuevo.')
      return false
    } finally {
      setOcupado(false)
    }
  }

  const pulgar = async (r: 'like' | 'dislike') => {
    const antes = rating
    const nuevo: Rating = rating === r ? null : r
    setRating(nuevo)
    setAbierto(nuevo !== null)
    // si ya había escrito algo, se manda también para que el cambio de pulgar no lo borre
    if (!(await guardar(nuevo, nuevo ? texto : ''))) {
      setRating(antes)
      setAbierto(false)
    }
  }

  const enviar = async () => {
    if (await guardar(rating, texto)) {
      setAbierto(false)
      setNota('¡Gracias por tu comentario!')
    }
  }

  const boton = (r: 'like' | 'dislike', label: string) => (
    <button type="button" className={`msg-action pulgar${rating === r ? ' pulgar-on' : ''}`} onClick={() => pulgar(r)}
      disabled={ocupado} aria-pressed={rating === r} aria-label={label} title={label}>
      <IconThumb width={16} height={16} style={r === 'dislike' ? { transform: 'rotate(180deg)' } : undefined} />
    </button>
  )

  return (
    <>
      {boton('like', 'Buena respuesta')}
      {boton('dislike', 'Mala respuesta')}
      {nota && <span className="val-nota" role="status">{nota}</span>}
      {abierto && (
        <div className="val-caja">
          <label htmlFor={campo}>{rating === 'like' ? '¿Qué te sirvió de esta respuesta?' : '¿Qué le faltó o qué estuvo mal?'} (opcional)</label>
          <textarea id={campo} rows={3} maxLength={3000} value={texto} onChange={(e) => setTexto(e.target.value)} />
          <div className="val-botones">
            <button type="button" className="link-muted" onClick={() => setAbierto(false)}>Cerrar</button>
            <button type="button" className="btn btn-primary btn-chico" onClick={enviar} disabled={ocupado || !texto.trim()}>Enviar</button>
          </div>
        </div>
      )}
    </>
  )
}
