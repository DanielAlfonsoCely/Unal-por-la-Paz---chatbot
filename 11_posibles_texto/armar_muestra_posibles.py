"""Muestra de POSIBLE para revisión manual (26-nov-2026).
Repositorio UNAL: 250 al azar de los POSIBLE de la ampliación.
Bases externas: los POSIBLE con link (99) + 51 INCLUIR con link al azar, mezclados.
Semilla 2026; clave aparte con grupo AJUSTE/EVALUACIÓN (mitad y mitad)."""
import random, sys
import pandas as pd
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

SEM = 2026
REPO, BASES = sys.argv[1], sys.argv[2]

def leer(ruta, hoja):
    ws = load_workbook(ruta)[hoja]
    hdr = [c.value for c in ws[1]]; ix = {h: i for i, h in enumerate(hdr)}
    out = []
    for r in ws.iter_rows(min_row=2):
        if r[ix['Título']].value is None: continue
        c = r[ix['Link']]
        link = (c.hyperlink.target if c.hyperlink else None) or (c.value or '')
        d = {h: r[i].value for h, i in ix.items()}; d['Link'] = str(link).strip()
        out.append(d)
    return pd.DataFrame(out)

repo = leer(REPO, 'Repositorio UNAL'); bas = leer(BASES, 'Bases externas')
rng = random.Random(SEM)
rp = repo[repo['Decisión IA'] == 'POSIBLE']
m_repo = rp.loc[rng.sample(list(rp.index), 250)]
bp = bas[(bas['Decisión IA'] == 'POSIBLE') & (bas.Link != '')]
bi = bas[(bas['Decisión IA'] == 'INCLUIR') & (bas.Link != '')]
m_bas = pd.concat([bp, bi.loc[rng.sample(list(bi.index), 51)]])
m_bas = m_bas.loc[rng.sample(list(m_bas.index), len(m_bas))]   # mezclar
print('POSIBLE repo', len(rp), '| POSIBLE bases con link', len(bp), '| INCLUIR bases con link', len(bi))

F = 'Calibri'; borde = Border(*(Side(style='thin', color='BFBFBF'),) * 4)
COLS = [('N°', 7), ('Título', 50), ('Resumen', 80), ('Decisión', 14), ('Comentarios', 35), ('Link', 40), ('¿Abrí el documento?', 14)]
wb = Workbook(); ws0 = wb.active; ws0.title = 'Cómo clasificar'
texto = [
 'Muestra para revisión manual',
 '',
 'Para qué sirve: con lo que ustedes decidan aquí se ajusta y se mide cómo la IA resuelve el resto de documentos dudosos. Por eso es importante decidir con la misma información que tiene la IA (título y resumen) y abrir el documento solo si hace falta.',
 '',
 'Hojas:',
 '  Repositorio UNAL: 250 documentos del repositorio escogidos al azar (memoria histórica y participación política, 2011-2021).',
 '  Bases externas: 150 documentos de Red Paz, Legado 1 y Legado 2 que tienen link, escogidos al azar.',
 '',
 'Qué llenar en cada fila:',
 '  Decisión: INCLUIR (el documento trata el tema), POSIBLE (lo toca de forma tangencial o hay duda) o EXCLUIR (no es del tema).',
 '  Comentarios: opcional; el porqué de la decisión ayuda mucho, sobre todo en los casos difíciles.',
 '  ¿Abrí el documento?: cambiar a Sí si tuvieron que abrir el link para decidir.',
 '',
 'Ante la duda, POSIBLE. Si no alcanzan a terminar todas las filas, no hay problema: sirve lo que alcancen.',
]
for i, t in enumerate(texto, 1):
    c = ws0.cell(i, 1, t); c.font = Font(name=F, size=11, bold=(i == 1)); c.alignment = Alignment(wrap_text=True, vertical='top')
ws0.column_dimensions['A'].width = 120

clave = []
for hoja, df in (('Repositorio UNAL', m_repo), ('Bases externas', m_bas)):
    ws = wb.create_sheet(hoja)
    for j, (h, w) in enumerate(COLS, 1):
        c = ws.cell(1, j, h); c.font = Font(name=F, size=11, bold=True); c.border = borde
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        ws.column_dimensions[c.column_letter].width = w
    dv1 = DataValidation(type='list', formula1='"INCLUIR,POSIBLE,EXCLUIR"', allow_blank=True)
    dv2 = DataValidation(type='list', formula1='"Sí,No"', allow_blank=True)
    ws.add_data_validation(dv1); ws.add_data_validation(dv2)
    n = len(df); grupos = ['AJUSTE'] * (n // 2) + ['EVALUACION'] * (n - n // 2); rng.shuffle(grupos)
    for k, (_, r) in enumerate(df.iterrows(), 1):
        fila = k + 1
        vals = [k, r['Título'], r['Resumen'], None, None, r['Link'] or None, 'No']
        for j, v in enumerate(vals, 1):
            c = ws.cell(fila, j, v); c.font = Font(name=F, size=10); c.border = borde
            c.alignment = Alignment(wrap_text=j in (2, 3, 5), vertical='top', horizontal='center' if j in (1, 4, 7) else 'left')
        if r['Link']:
            ws.cell(fila, 6).hyperlink = r['Link']
        dv1.add(ws.cell(fila, 4)); dv2.add(ws.cell(fila, 7))
        clave.append({'Hoja': hoja, 'N°': k, 'Grupo': grupos[k - 1], 'N.º en Excel de revisión': r['N.º'],
                      'Título': r['Título'], 'Fuente': r['Fuente'], 'Año': r['Año'], 'Decisión IA': r['Decisión IA'],
                      'Tierras': r.get('Tierras'), 'Memoria histórica': r['Memoria histórica'],
                      'Participación política': r['Participación política'], 'Motivo IA': r['Motivo IA'], 'Link': r['Link']})
    ws.freeze_panes = 'B2'
wb.save('/mnt/user-data/outputs/Muestra_revision_posibles.xlsx')
k = pd.DataFrame(clave)
with pd.ExcelWriter('/mnt/user-data/outputs/clave_muestra_posibles_NO_COMPARTIR.xlsx') as w:
    k.to_excel(w, index=False, sheet_name='Clave')
print(k.groupby(['Hoja', 'Decisión IA', 'Grupo']).size().to_string())
