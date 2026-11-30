'use client'

import { useEffect, useId, useRef, useState } from 'react'
import type { InputField } from '@/lib/types'
import { IconFilter } from './icons'

/*
 * Filtros del Chatflow (user_input_form de Dify).
 * Dify fija los filtros al EMPEZAR la conversación y los mantiene en todas sus preguntas, así que:
 *   - FilterPanel: se eligen en la pantalla de bienvenida, antes de la primera pregunta.
 *   - FilterChips: ya en la conversación, solo se muestran (no se pueden cambiar) + "Cambiar filtros",
 *     que abre una conversación nueva con esos filtros ya puestos.
 * Si el formulario trae anio_desde y anio_hasta, se muestran juntos como "Periodo".
 */

const DESDE = 'anio_desde'
const HASTA = 'anio_hasta'
// Opción especial de "Hasta": solo el año elegido en "Desde". Es solo de la UI: al enviar se convierte en
// anio_hasta = anio_desde (ver filtrosParaEnviar).
export const UNICO = '__unico'
const ETIQUETA_UNICO = 'Solo ese año'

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
}

function FilterSelect({ label, value, options, placeholder, onChange, compact, extra }: SelectProps) {
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const ref = useRef<HTMLDivElement>(null)
  const listId = useId()
  const items = ['', ...(extra && !extra.disabled ? [extra.value] : []), ...options]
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
    setOpen(true)
  }
  const elegir = (v: string) => {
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
    else if (e.key === 'ArrowDown') { e.preventDefault(); setActive((a) => Math.min(items.length - 1, a + 1)) }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setActive((a) => Math.max(0, a - 1)) }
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
        <ul className="fsel-list" role="listbox" id={listId} aria-label={label}>
          {items.map((o, i) => (
            <li
              key={o || '__todos'}
              role="option"
              aria-selected={o === value}
              className={`fsel-opt${o === value ? ' fsel-opt-on' : ''}${i === active ? ' fsel-opt-active' : ''}${extra && o === extra.value ? ' fsel-opt-extra' : ''}`}
              onMouseEnter={() => setActive(i)}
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
}

export function FilterPanel({ fields, values, onChange, onClear }: PanelProps) {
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
        <span className="fpanel-sub">Opcional. Se aplican a toda la conversación.</span>
      </div>
      <div className="fpanel-grid">
        {desde && hasta && (
          <div className="fgroup fgroup-period">
            <span className="fgroup-label">Periodo <span className="fgroup-hint">(incluye ambos años)</span></span>
            <div className="fperiod">
              <div className="fperiod-item">
                <span className="fperiod-label">Desde</span>
                <FilterSelect compact label="Desde" value={values[DESDE] || ''} options={opciones(desde)}
                  placeholder="Todos" onChange={(v) => {
                    onChange(DESDE, v)
                    if (!v && values[HASTA] === UNICO) onChange(HASTA, '')
                  }} />
              </div>
              <span className="fperiod-sep" aria-hidden>–</span>
              <div className="fperiod-item">
                <span className="fperiod-label">Hasta</span>
                <FilterSelect compact label="Hasta" value={values[HASTA] || ''} options={opciones(hasta)}
                  placeholder="Todos" onChange={(v) => onChange(HASTA, v)}
                  extra={{ value: UNICO, label: values[DESDE] ? `Solo ${values[DESDE]}` : ETIQUETA_UNICO, disabled: !values[DESDE] }} />
              </div>
            </div>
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

export function FilterChips({ fields, values, onChange, disabled }: ChipsProps) {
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
          <span className="fchips-note">
            Estos filtros aplican a toda la conversación. Para cambiarlos se abre una conversación nueva.
          </span>
        </>
      )}
    </div>
  )
}
