"""Arma questions.json del simulador Operador a partir de los bancos existentes.

Fuentes:
- App_Simulador_AF/questions.json: banco auditado (2026-09-06). Se toman las materias
  que comparte con Operador (todas menos Renta Fija, Renta Variable y Derivados).
- staging/*.json: preguntas propias de Operador. Incluye adp_v1_auditadas.json (las de
  Administracion de Portafolios de la v1, auditadas contra la guia ADDP 2023) y lotes nuevos.
  El resto de preguntas propias de la v1 (App_Simulador) son versiones previas a la
  auditoria de AF y por eso NO se reutilizan.
- auditoria/correcciones.json: resultado de la auditoria contra las guias AMV de Operador
  (carpeta GUIAS). Modifica o excluye preguntas sin tocar el banco de AF.

Correr de nuevo cada vez que cambie alguna fuente:  python build_bank.py
"""

import json
import re
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).parent
AF_PATH = BASE_DIR.parent / "App_Simulador_AF" / "questions.json"
STAGING_DIR = BASE_DIR / "staging"
CORRECCIONES_PATH = BASE_DIR / "auditoria" / "correcciones.json"
CAMPOS_CORREGIBLES = {"materia", "pregunta", "opciones", "respuesta", "explicacion"}
OUT_PATH = BASE_DIR / "questions.json"

MATERIAS_OPERADOR = {
    "Regulacion", "Autorregulacion", "Etica", "AnalisisEconomico", "Riesgos",
    "MatematicasFinancieras", "AdminPortafolios", "Pensiones", "FICs",
}

# Explicaciones que nombran opciones sin la palabra "opcion" delante; se reescriben para
# que la app pueda reetiquetarlas al mezclar el orden de las opciones.
EXPLICACION_OVERRIDES = {
    "RIE-MILD01": (
        "El riesgo legal es la posibilidad de perdida en que incurre una entidad al ser sancionada "
        "o resultar obligada a indemnizar danos como consecuencia del incumplimiento de normas, "
        "regulaciones u obligaciones contractuales (la opcion B describe riesgo de mercado, la "
        "opcion C riesgo operativo y la opcion D riesgo de contraparte/liquidacion)."
    ),
}


# Referencias internas que quedaron en las explicaciones de AF (archivos de fichas de estudio y
# notas de trabajo); no tienen sentido para quien usa el simulador.
LIMPIEZAS = [
    (re.compile(r"\s*\((?:fichas?:? )?[^()]*?\.md[^()]*\)"), ""),
    (re.compile(r",?\s*verificado contra [\w_]+\.md"), ""),
    (re.compile(r",?\s*segun la trampa expresa de la ficha"), ""),
    (re.compile(r"\s*Nota: esta pregunta aparecio.*$"), ""),
    (re.compile(r"\bficha de FIC\b"), "guia de FIC"),
    (re.compile(r"\bde la ficha\b"), "de la guia"),
]


def limpiar(texto):
    for patron, reemplazo in LIMPIEZAS:
        texto = patron.sub(reemplazo, texto)
    return texto


def load(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def norm(texto):
    return re.sub(r"\W+", " ", texto.lower()).strip()


def main():
    banco = []
    for q in load(AF_PATH):
        if q["materia"] in MATERIAS_OPERADOR:
            banco.append({**q, "fuente": "AF"})
    if STAGING_DIR.exists():
        for path in sorted(STAGING_DIR.glob("*.json")):
            for q in load(path):
                banco.append({**q, "fuente": f"OP-{path.stem}"})

    for q in banco:
        if q["id"] in EXPLICACION_OVERRIDES:
            q["explicacion"] = EXPLICACION_OVERRIDES[q["id"]]
        q["explicacion"] = limpiar(q["explicacion"])

    errores = []
    if CORRECCIONES_PATH.exists():
        correcciones = load(CORRECCIONES_PATH)
        por_id = {q["id"]: q for q in banco}
        for qid, cambios in correcciones.get("modificar", {}).items():
            if qid not in por_id:
                errores.append(f"Correccion sobre un ID inexistente: {qid}")
                continue
            por_id[qid].update({k: v for k, v in cambios.items() if k in CAMPOS_CORREGIBLES})
            por_id[qid]["auditada"] = "corregida"
        excluir = correcciones.get("excluir", {})
        errores += [f"Exclusion de un ID inexistente: {qid}" for qid in excluir if qid not in por_id]
        banco = [q for q in banco if q["id"] not in excluir]

    ids = Counter(q["id"] for q in banco)
    errores += [f"ID repetido: {i}" for i, n in ids.items() if n > 1]
    textos = Counter(norm(q["pregunta"]) for q in banco)
    errores += [f"Enunciado repetido: {t[:80]}" for t, n in textos.items() if n > 1]
    for q in banco:
        if q["materia"] not in MATERIAS_OPERADOR:
            errores.append(f"{q['id']}: materia desconocida {q['materia']}")
        if sorted(q["opciones"]) != ["A", "B", "C", "D"]:
            errores.append(f"{q['id']}: opciones distintas de A-D")
        if q["respuesta"] not in q["opciones"]:
            errores.append(f"{q['id']}: respuesta fuera de las opciones")
        if not q.get("explicacion"):
            errores.append(f"{q['id']}: sin explicacion")
    if errores:
        raise SystemExit("Banco invalido:\n" + "\n".join(errores))

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(banco, f, ensure_ascii=False, indent=2)

    print(f"{len(banco)} preguntas -> {OUT_PATH.name}")
    for materia, n in Counter(q["materia"] for q in banco).most_common():
        print(f"  {materia}: {n}")


if __name__ == "__main__":
    main()
