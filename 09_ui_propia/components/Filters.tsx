'use client'

import { useEffect, useId, useRef, useState } from 'react'
import type { InputField } from '@/lib/types'
import { IconFilter, IconLock } from './icons'

/*
 * Filtros del Chatflow (user_input_form de Dify).
 * Dify fija los filtros al EMPEZAR la conversación y los mantiene en todas sus preguntas, así que:
 *   - FilterPanel: se eligen en la pantalla de bienvenida, antes de la primera pregunta.
 *   - FilterChips: ya en la conversación, solo se muestran (no se pueden cambiar) + "Cambiar filtros",
 *     que abre una conversación nueva con esos filtros ya puestos.
 * v5 (FILTROS_EN_PREGUNTA): el FilterPanel también se usa dentro de la conversación y los cambios aplican desde la
 * siguiente pregunta (prop nota); el Chatflow v4 lee los filtros de la pregunta.
 * Si el formulario trae anio_desde y anio_hasta, se muestran juntos como "Periodo".
 */

const DESDE = 'anio_desde'
const HASTA = 'anio_hasta'
// Opción especial de "Hasta": solo el año elegido en "Desde". Es solo de la UI: al enviar se convierte en
// anio_hasta = anio_desde (ver filtrosParaEnviar).
export const UNICO = '__unico'
const ETIQUETA_UNICO = 'Solo ese año'
export const NOTA_FIJA = 'Estos filtros aplican a toda la conversación. Para cambiarlos se abre una conversación nueva.'
export const NOTA_EDITABLE = 'Puedes cambiarlos cuando quieras: aplican desde tu siguiente pregunta.'

/** Lo que se manda a Dify: resuelve "Solo ese año" y quita lo vacío. */
export function filtrosParaEnviar(values: Record<string, string>): Record<string, string> {
  const out: Record<string, string> = {}
  for (const [k, v] of Object.entries(values)) if ((v || '').trim() !== '') out[k] = v
  if (out[HASTA] === UNICO) {
    if (out[DESDE]) out[HASTA] = out[DESDE]
    else delete out[HASTA]
  }
  return out
}

/**
 * Años que no se pueden elegir (9-dic): en "Hasta", los anteriores a "Desde" y el mismo año (para un solo año está
 * "Solo 2019"); en "Desde" (despues = true), los posteriores a "Hasta" y el mismo año.
 */
function antesDe(opciones: string[], otro: string | undefined, despues: boolean): string[] {
  const n = parseInt(otro || '', 10)
  if (!Number.isFinite(n)) return []
  return opciones.filter((o) => {
    const x = parseInt(o, 10)
    return Number.isFinite(x) && (despues ? x >= n : x <= n)
  })
}

function etiquetaCorta(f: InputField) {
  return f.label.replace(/\s*\(incluido\)\s*/i, '').trim()
}

// ── Menú desplegable propio (reemplaza el <select> del navegador) ──────────────
type SelectProps = {
  label: string
  value: string
  options: string[]
  placeholder: string
  extra?: { value: string; label: string; disabled?: boolean }   // opción especial al inicio (después de "Todos")
  onChange: (v: string) => void
  compact?: boolean
  bloqueadas?: string[]   // se ven pero no se pueden elegir (p. ej. "Hasta" antes de "Desde")
}

function FilterSelect({ label, value, options, placeholder, onChange, compact, extra, bloqueadas = [] }: SelectProps) {
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  // Si abajo no cabe la lista (p. ej. "Sede" al final de la barra lateral), se abre hacia arriba.
  const [arriba, setArriba] = useState(false)
  const [maxH, setMaxH] = useState(280)
  const ref = useRef<HTMLDivElement>(null)
  const listId = useId()
  const items = ['', ...(extra && !extra.disabled ? [extra.value] : []), ...options]
  const libre = (i: number) => i >= 0 && i < items.length && !bloqueadas.includes(items[i])
  const mover = (desde: number, paso: number) => {
    for (let i = desde + paso; i >= 0 && i < items.length; i += paso) if (libre(i)) return i
    return desde
  }
  const texto = (o: string) => (o === '' ? placeholder : extra && o === extra.value ? extra.label : o)

  useEffect(() => {
    if (!open) return
    const onDown = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', onDown)
    return () => document.removeEventListener('mousedown', onDown)
  }, [open])

  const abrir = () => {
    setActive(Math.max(0, items.indexOf(value)))
    const r = ref.current?.getBoundingClientRect()
    if (r) {
      const abajo = window.innerHeight - r.bottom - 12
      const encima = r.top - 12
      const alto = Math.min(280, items.length * 40 + 14)
      const subir = abajo < alto && encima > abajo
      setArriba(subir)
      setMaxH(Math.max(140, Math.min(280, subir ? encima : abajo)))
    }
    setOpen(true)
  }
  const elegir = (v: string) => {
    if (bloqueadas.includes(v)) return
    onChange(v)
    setOpen(false)
  }
  const onKey = (e: React.KeyboardEvent) => {
    if (!open && (e.key === 'ArrowDown' || e.key === 'Enter' || e.key === ' ')) {
      e.preventDefault()
      abrir()
      return
    }
    if (!open) return
    if (e.key === 'Escape') { e.preventDefault(); setOpen(false) }
    else if (e.key === 'ArrowDown') { e.preventDefault(); setActive((a) => mover(a, 1)) }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setActive((a) => mover(a, -1)) }
    else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); elegir(items[active]) }
    else if (e.key === 'Tab') setOpen(false)
  }

  return (
    <div className={`fsel${compact ? ' fsel-compact' : ''}${value ? ' fsel-set' : ''}`} ref={ref}>
      <button
        type="button"
        className="fsel-btn"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listId}
        aria-label={`${label}: ${texto(value)}`}
        onClick={() => (open ? setOpen(false) : abrir())}
        onKeyDown={onKey}
      >
        <span className="fsel-value">{texto(value)}</span>
        <span className={`chev${open ? ' chev-up' : ''}`} aria-hidden>▾</span>
      </button>
      {open && (
        <ul className={`fsel-list${arriba ? ' fsel-list-up' : ''}`} role="listbox" id={listId} aria-label={label} style={{ maxHeight: maxH }}>
          {items.map((o, i) => (
            <li
              key={o || '__todos'}
              role="option"
              aria-selected={o === value}
              aria-disabled={bloqueadas.includes(o) || undefined}
              className={`fsel-opt${o === value ? ' fsel-opt-on' : ''}${i === active ? ' fsel-opt-active' : ''}${extra && o === extra.value ? ' fsel-opt-extra' : ''}${bloqueadas.includes(o) ? ' fsel-opt-off' : ''}`}
              onMouseEnter={() => libre(i) && setActive(i)}
              onMouseDown={(e) => { e.preventDefault(); elegir(o) }}
            >
              <span>{texto(o)}</span>
              {o === value && <span className="fsel-check" aria-hidden>✓</span>}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

// ── Panel de la bienvenida ─────────────────────────────────────────────────────
type PanelProps = {
  fields: InputField[]
  values: Record<string, string>
  onChange: (variable: string, value: string) => void
  onClear: () => void
  nota?: string
}

export function FilterPanel({ fields, values, onChange, onClear, nota }: PanelProps) {
  if (!fields.length) return null
  const desde = fields.find((f) => f.variable === DESDE)
  const hasta = fields.find((f) => f.variable === HASTA)
  const resto = fields.filter((f) => f !== desde && f !== hasta)
  const activos = fields.filter((f) => (values[f.variable] || '').trim() !== '').length
  const opciones = (f: InputField) => (f.type === 'select' ? f.options || [] : [])

  return (
    <section className="fpanel" aria-label="Dónde buscar">
      <div className="fpanel-head">
        <span className="fpanel-title"><IconFilter width={15} height={15} /> ¿Dónde buscar?</span>
        <span className="fpanel-sub">Opcional. Si no eliges nada, busca en todo.</span>
      </div>
      <div className="fpanel-grid">
        {desde && hasta && (
          <div className="fgroup fgroup-period">
            <span className="fgroup-label">Periodo de publicación</span>
            <div className="fperiod">
              <div className="fperiod-item">
                <span className="fperiod-label">Desde</span>
                <FilterSelect compact label="Desde" value={values[DESDE] || ''} options={opciones(desde)}
                  placeholder="Todos" bloqueadas={antesDe(opciones(desde), values[HASTA], true)} onChange={(v) => {
                    onChange(DESDE, v)
                    if (!v && values[HASTA] === UNICO) onChange(HASTA, '')
                  }} />
              </div>
              <span className="fperiod-sep" aria-hidden>–</span>
              <div className="fperiod-item">
                <span className="fperiod-label">Hasta</span>
                <FilterSelect compact label="Hasta" value={values[HASTA] || ''} options={opciones(hasta)}
                  placeholder="Todos" bloqueadas={antesDe(opciones(hasta), values[DESDE], false)} onChange={(v) => onChange(HASTA, v)}
                  extra={{ value: UNICO, label: values[DESDE] ? `Solo ${values[DESDE]}` : ETIQUETA_UNICO, disabled: !values[DESDE] }} />
              </div>
            </div>
            <span className="fgroup-note">Año en que se publicó el documento, no el periodo que estudia.</span>
          </div>
        )}
        {resto.map((f) => (
          <div className="fgroup" key={f.variable}>
            <span className="fgroup-label">{etiquetaCorta(f)}</span>
            <FilterSelect label={etiquetaCorta(f)} value={values[f.variable] || ''} options={opciones(f)}
              placeholder="Todos" onChange={(v) => onChange(f.variable, v)} />
          </div>
        ))}
      </div>
      <p className="fnote">{nota ?? NOTA_FIJA}</p>
      {activos > 0 && (
        <button type="button" className="link-muted fpanel-clear" onClick={onClear}>Quitar filtros</button>
      )}
    </section>
  )
}

// ── Línea de chips dentro de la conversación ───────────────────────────────────
type ChipsProps = {
  fields: InputField[]
  values: Record<string, string>
  onChange?: () => void
  disabled?: boolean
  nota?: string
}

export function resumenFiltros(fields: InputField[], values: Record<string, string>): string[] {
  const v = (k: string) => (values[k] || '').trim()
  const chips: string[] = []
  const tieneAnios = fields.some((f) => f.variable === DESDE) && fields.some((f) => f.variable === HASTA)
  if (tieneAnios) {
    const d = v(DESDE), h = v(HASTA)
    if (d && h) chips.push(d === h ? d : `${d}–${h}`)
    else if (d) chips.push(`Desde ${d}`)
    else if (h) chips.push(`Hasta ${h}`)
  }
  fields.filter((f) => f.variable !== DESDE && f.variable !== HASTA && v(f.variable)).forEach((f) => chips.push(v(f.variable)))
  return chips
}

export function FilterChips({ fields, values, onChange, disabled, nota }: ChipsProps) {
  if (!fields.length) return null
  const chips = resumenFiltros(fields, filtrosParaEnviar(values))
  return (
    <div className="fchips" role="status">
      <span className="fchips-label"><IconFilter width={14} height={14} /> Buscando en:</span>
      {chips.length ? (
        chips.map((c) => <span className="fchip" key={c}>{c}</span>)
      ) : (
        <span className="fchip fchip-all">Todo el repositorio (2011–2021)</span>
      )}
      {onChange && (
        <>
          <button type="button" className="link-muted fchips-change" onClick={onChange} disabled={disabled}>
            Cambiar filtros
          </button>
          <span className="fchips-note fnote">{nota ?? NOTA_FIJA}</span>
        </>
      )}
    </div>
  )
}

// ── Filtros de la conversación abierta (barra lateral, solo lectura) ───────────
export function FilterSummary({ fields, values, onChange, disabled }: ChipsProps) {
  if (!fields.length) return null
  const v = filtrosParaEnviar(values)
  const desde = fields.find((f) => f.variable === DESDE)
  const hasta = fields.find((f) => f.variable === HASTA)
  const resto = fields.filter((f) => f !== desde && f !== hasta)
  const filas: [string, string][] = []
  if (desde && hasta) {
    const d = v[DESDE] || '', h = v[HASTA] || ''
    filas.push(['Periodo de publicación', d && h ? (d === h ? d : `${d} – ${h}`) : d ? `Desde ${d}` : h ? `Hasta ${h}` : 'Todos (2011–2021)'])
  }
  resto.forEach((f) => filas.push([etiquetaCorta(f), v[f.variable] || 'Todos']))
  return (
    <section className="fpanel fsummary" aria-label="Dónde se está buscando">
      <div className="fpanel-head">
        <span className="fpanel-title"><IconFilter width={15} height={15} /> Buscando en</span>
      </div>
      <dl className="fsummary-list">
        {filas.map(([k, val]) => (
          <div key={k} className="fsummary-row">
            <dt>{k}</dt>
            <dd><IconLock width={12} height={12} aria-hidden /> {val}</dd>
          </div>
        ))}
      </dl>
      <p className="fnote">Estos filtros aplican a toda la conversación. Para cambiarlos se abre una conversación nueva.</p>
      {onChange && (
        <button type="button" className="link-muted fpanel-clear" onClick={onChange} disabled={disabled}>
          Nueva conversación con otros filtros
        </button>
      )}
    </section>
  )
}
