"""
Categorías finales del corpus: lo que dio la IA (datos/categorias_todos.jsonl) + las correcciones a mano del 7-dic-2026.
Todo lo que use las categorías (Excel, metadata de Dify, DB) debe leerlas con leer_categorias(), no del .jsonl directo.
"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent

AGR = "Reforma agraria"
PAR = "Participación Política y Apertura Democrática"
FIN = "Fin del Conflicto"
DRO = "Solución al Problema de las Drogas Ilícitas"
VIC = "Sistema Integral para la Paz (Víctimas)"
IMP = "Implementación, Verificación y Refrendación"
CATS = [AGR, PAR, FIN, DRO, VIC, IMP]

# ID → categorías que reemplazan las de la IA ([] = Sin decidir)
REEMPLAZAR = {
    "57726": [PAR],  # la IA falló dos veces con este
    "79494": [VIC],
    "75960": [PAR, FIN],
    "L2-UN-0506": [FIN],
    "76189": [FIN],
    "75752": [],  # Armero: no es del conflicto
    "77719": [IMP, AGR, PAR, DRO, VIC],  # el tope de 3 las recortaba
    "77814": [IMP, AGR, PAR, DRO, VIC],
}
# ID → categorías que se suman a las de la IA
AGREGAR = {i: [IMP] for i in ("RP-fila643", "L2-UN-0294", "L2-UN-0289", "L2-UN-0290", "L2-UN-0695")}


def leer_categorias():
    """{id: {"categorias": [...], "subcategorias": [...], "tema": str}}"""
    h = {}
    with open(AQUI / "datos" / "categorias_todos.jsonl", encoding="utf-8") as f:
        for l in f:
            if l.strip():
                x = json.loads(l)
                h[x["id"]] = {"categorias": [c["categoria"] for c in x["categorias"]],
                              "subcategorias": x["subcategorias"], "tema": x.get("tema_central", "")}
    for i, c in REEMPLAZAR.items():
        h[i]["categorias"] = list(c)
    for i, c in AGREGAR.items():
        h[i]["categorias"] += [k for k in c if k not in h[i]["categorias"]]
    return h
