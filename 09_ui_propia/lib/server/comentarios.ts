import 'server-only'
import { appendFile, mkdir, readFile } from 'node:fs/promises'
import path from 'node:path'

// Buzón "Enviar comentario": un JSON por línea en DATOS_DIR/comentarios.jsonl (en Docker, el volumen unal-paz-datos).
export type Comentario = { fecha: string; correo: string; texto: string; conversation_id?: string }

const carpeta = () => process.env.DATOS_DIR || path.join(process.cwd(), 'datos')

export async function guardarComentario(c: Comentario) {
  await mkdir(carpeta(), { recursive: true })
  await appendFile(path.join(carpeta(), 'comentarios.jsonl'), JSON.stringify(c) + '\n', 'utf8')
}

/** Todos los comentarios, del más nuevo al más viejo. */
export async function leerComentarios(): Promise<Comentario[]> {
  let t = ''
  try {
    t = await readFile(path.join(carpeta(), 'comentarios.jsonl'), 'utf8')
  } catch {
    return []
  }
  return t.split('\n').filter(Boolean).flatMap((l) => {
    try { return [JSON.parse(l) as Comentario] } catch { return [] }
  }).reverse()
}
