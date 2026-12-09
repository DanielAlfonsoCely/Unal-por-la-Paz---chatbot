export type InputField = {
  type: 'text-input' | 'paragraph' | 'select' | 'number' | string
  variable: string
  label: string
  required: boolean
  options?: string[]
  max_length?: number
  default?: string
}

export type AppParams = {
  opening_statement: string
  suggested_questions: string[]
  /** Cuántas preguntas iniciales sortear (PREGUNTAS_INICIALES del .env; 4 por defecto). */
  n_iniciales?: number
  user_input_form: InputField[]
  /** v5: los filtros se pueden cambiar en plena conversación (FILTROS_EN_PREGUNTA=true) */
  filtros_editables?: boolean
  demo: boolean
  configured: boolean
}

export type Conversation = { id: string; name: string; created_at: number; inputs?: Record<string, string> }

export type Rating = 'like' | 'dislike' | null

/** Lo que muestra /admin. */
export type DatosAdmin = {
  personas: { correo: string; grupo: string }[]
  conversaciones: {
    id: string; correo: string; nombre: string; creada: number; ultima: number
    mensajes: { id: string; pregunta: string; respuesta: string; fecha: number; rating: Rating; comentario: string }[]
  }[]
  comentarios: { fecha: string; correo: string; texto: string; conversation_id?: string }[]
  avisos: string[]
}

export type ChatMessage = {
  id: string
  role: 'user' | 'assistant'
  content: string
  streaming?: boolean
  animate?: boolean
  error?: string
  stopped?: boolean
  phase?: 'buscando' | 'redactando'
  /** esperando turno: hay otras consultas antes */
  demanda?: boolean
  /** id del mensaje en Dify (para el 👍/👎) y valoración ya guardada */
  difyId?: string
  rating?: Rating
  /** v5: en esta pregunta cambiaron los filtros; chips con los nuevos ([] = sin filtros) */
  filtrosNuevos?: { chips: string[]; primero: boolean }
}

// n: "1", "2"... (repositorio UNAL) o "A", "B"... (documentos de contexto general, ref = true) — 30-nov
export type Source = { n: string; title: string; meta: string; url: string; ref?: boolean }
