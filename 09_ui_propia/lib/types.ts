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
  demo: boolean
  configured: boolean
}

export type Conversation = { id: string; name: string; created_at: number; inputs?: Record<string, string> }

export type Rating = 'like' | 'dislike' | null

export type ChatMessage = {
  id: string
  role: 'user' | 'assistant'
  content: string
  streaming?: boolean
  animate?: boolean
  error?: string
  stopped?: boolean
  phase?: 'buscando' | 'redactando'
  /** id del mensaje en Dify (para el 👍/👎) y valoración ya guardada */
  difyId?: string
  rating?: Rating
}

// n: "1", "2"... (repositorio UNAL) o "A", "B"... (documentos de contexto general, ref = true) — 30-nov
export type Source = { n: string; title: string; meta: string; url: string; ref?: boolean }
