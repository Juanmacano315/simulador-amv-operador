"""Simulador de examen AMV - Operador (Basico + Especializado)."""

import json
import random
import re
import time
import uuid
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

BASE_DIR = Path(__file__).parent
QUESTIONS_PATH = BASE_DIR / "questions.json"
HISTORY_PATH = BASE_DIR / "data" / "results_history.json"
SUPABASE_TABLE = "intentos_operador"

# Composicion oficial (Temario Operador AMV, julio 2024): 170 preguntas en 3 h 40 min.
BASICO_WEIGHTS = {
    "Regulacion": 30,
    "Autorregulacion": 15,
    "Etica": 15,
    "AnalisisEconomico": 15,
    "Riesgos": 25,
    "MatematicasFinancieras": 10,
}
ESPECIALIZADO_WEIGHTS = {
    "AdminPortafolios": 20,
    "Pensiones": 20,
    "FICs": 20,
}
ALL_MATERIAS = list(BASICO_WEIGHTS) + list(ESPECIALIZADO_WEIGHTS)
PASS_THRESHOLD = 0.70
MINUTOS_EXAMEN = 220
MINUTOS_POR_PREGUNTA = MINUTOS_EXAMEN / 170

NOMBRES_MATERIA = {
    "Regulacion": "Regulacion",
    "Autorregulacion": "Autorregulacion",
    "Etica": "Etica",
    "AnalisisEconomico": "Analisis Economico",
    "Riesgos": "Riesgos",
    "MatematicasFinancieras": "Matematicas Financieras",
    "AdminPortafolios": "Administracion de Portafolios",
    "Pensiones": "Fondos de Pensiones",
    "FICs": "Fondos de Inversion Colectiva",
}

MODO_COMPLETO = "Simulacro Completo (170)"
MODO_BASICO = "Simulacro Basico (110)"
MODO_ESPECIALIZADO = "Simulacro Especializado (60)"
MODO_MATERIA = "Repaso por materia"
MODO_FALLOS = "Repaso de fallos"
MODO_HISTORIAL = "Historial de progreso"

# Bloques que se califican por separado en cada simulacro, como en el examen real.
BLOQUES_POR_MODO = {
    MODO_COMPLETO: {"Basico": BASICO_WEIGHTS, "Especializado": ESPECIALIZADO_WEIGHTS},
    MODO_BASICO: {"Basico": BASICO_WEIGHTS},
    MODO_ESPECIALIZADO: {"Especializado": ESPECIALIZADO_WEIGHTS},
}


# ---------- Persistencia: Supabase (nube, progreso por persona) o JSON local (uso individual) ----------

def supabase_config():
    """Devuelve (url, key) si hay credenciales de Supabase en los secrets, si no None."""
    try:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_KEY"]
        return url, key
    except Exception:
        return None


def load_json(path, default):
    if not path.exists():
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def load_history(usuario):
    """Historial de intentos. En modo nube, filtrado por usuario; en modo local, todo (uso individual)."""
    cfg = supabase_config()
    if cfg:
        url, key = cfg
        try:
            resp = requests.get(
                f"{url}/rest/v1/{SUPABASE_TABLE}",
                params={"usuario": f"eq.{usuario}", "select": "*", "order": "ts.asc"},
                headers={"apikey": key, "Authorization": f"Bearer {key}"},
                timeout=10,
            )
            resp.raise_for_status()
            rows = resp.json()
            return [
                {
                    "timestamp": r["ts"],
                    "modo": r["modo"],
                    "n_preguntas": r["n_preguntas"],
                    "score_global": r["score_global"],
                    "por_materia": r["por_materia"],
                    "detalle": r["detalle"],
                }
                for r in rows
            ]
        except Exception as e:
            st.error(f"No se pudo conectar con la base de datos de progreso: {e}")
            return []
    else:
        return load_json(HISTORY_PATH, [])


def save_result(usuario, result):
    cfg = supabase_config()
    if cfg:
        url, key = cfg
        try:
            requests.post(
                f"{url}/rest/v1/{SUPABASE_TABLE}",
                headers={
                    "apikey": key,
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                    "Prefer": "return=minimal",
                },
                json={
                    "usuario": usuario,
                    "ts": result["timestamp"],
                    "modo": result["modo"],
                    "n_preguntas": result["n_preguntas"],
                    "score_global": result["score_global"],
                    "por_materia": result["por_materia"],
                    "detalle": result["detalle"],
                },
                timeout=10,
            )
        except Exception as e:
            st.warning(f"No se pudo guardar tu progreso en la nube: {e}")
    else:
        history = load_json(HISTORY_PATH, [])
        history.append(result)
        save_json(HISTORY_PATH, history)


def compute_stats(history):
    """Vistas/aciertos por pregunta, calculado a partir del historial (sin archivo/tabla aparte)."""
    stats = {}
    for h in history:
        for item in h["detalle"]:
            if not item["respondida"]:
                continue
            qid = item["id"]
            s = stats.setdefault(qid, {"vistas": 0, "aciertos": 0})
            s["vistas"] += 1
            if item["correcta"]:
                s["aciertos"] += 1
    return stats


# ---------- Carga de datos ----------

@st.cache_data
def load_questions():
    with open(QUESTIONS_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    df = pd.DataFrame(data)
    return df


# ---------- Construccion de simulacros ----------

REF_OPCION = re.compile(r"\b(opci[oó]n(?:es)?\s+)([ABCD](?:\s*(?:,|y|e)\s*[ABCD])*)\b", re.IGNORECASE)


def shuffle_options(q, rng):
    """Copia de la pregunta con las opciones en orden aleatorio y la respuesta reetiquetada.

    Las explicaciones que citan "opcion B" se reetiquetan con la nueva letra.
    """
    letras = sorted(q["opciones"])
    nuevo_orden = letras[:]
    rng.shuffle(nuevo_orden)
    mapa = {vieja: nueva for nueva, vieja in zip(letras, nuevo_orden)}
    opciones = {mapa[vieja]: q["opciones"][vieja] for vieja in nuevo_orden}

    def reetiquetar(m):
        letras_citadas = re.sub(r"\b[ABCD]\b", lambda x: mapa[x.group(0)], m.group(2))
        return m.group(1) + letras_citadas

    return {
        **q,
        "opciones": dict(sorted(opciones.items())),
        "respuesta": mapa[q["respuesta"]],
        "explicacion": REF_OPCION.sub(reetiquetar, q.get("explicacion", "")),
    }


def sample_pool(df, materia, n, rng):
    pool = df[df["materia"] == materia]
    n = min(n, len(pool))
    if n == 0:
        return [], 0
    picked = pool.sample(n=n, random_state=rng.randint(0, 10**6))
    return picked.to_dict("records"), n


def build_weighted_quiz(df, weights):
    rng = random.Random()
    questions = []
    shortfall = {}
    for materia, quota in weights.items():
        picked, n = sample_pool(df, materia, quota, rng)
        questions.extend(picked)
        if n < quota:
            shortfall[materia] = (n, quota)
    rng.shuffle(questions)
    return questions, shortfall


def build_topic_quiz(df, materias, n_total):
    rng = random.Random()
    pool = df[df["materia"].isin(materias)]
    n_total = min(n_total, len(pool))
    if n_total == 0:
        return []
    picked = pool.sample(n=n_total, random_state=rng.randint(0, 10**6))
    return picked.to_dict("records")


def build_review_quiz(df, stats, n_total):
    weak_ids = [
        qid for qid, s in stats.items()
        if s.get("vistas", 0) > 0 and s.get("aciertos", 0) < s.get("vistas", 0)
    ]
    if not weak_ids:
        return []
    weak_ids.sort(
        key=lambda qid: stats[qid]["aciertos"] / stats[qid]["vistas"]
    )
    weak_ids = weak_ids[: max(n_total * 3, n_total)]
    pool = df[df["id"].isin(weak_ids)]
    n_total = min(n_total, len(pool))
    if n_total == 0:
        return []
    picked = pool.sample(n=n_total)
    return picked.to_dict("records")


# ---------- Calificacion ----------

def grade_quiz(questions, answers):
    detalle = []
    por_materia = defaultdict(lambda: {"correctas": 0, "total": 0})
    for q in questions:
        qid = q["id"]
        materia = q["materia"]
        selected = answers.get(qid)
        correcta = selected == q["respuesta"]
        detalle.append({"id": qid, "materia": materia, "correcta": correcta, "respondida": selected is not None})
        por_materia[materia]["total"] += 1
        if correcta:
            por_materia[materia]["correctas"] += 1
    return detalle, dict(por_materia)


def bloque_summary(por_materia, weights):
    correctas = sum(por_materia.get(m, {}).get("correctas", 0) for m in weights)
    total = sum(por_materia.get(m, {}).get("total", 0) for m in weights)
    score = correctas / total if total else 0.0
    minimo = round(PASS_THRESHOLD * total)
    return {"correctas": correctas, "total": total, "score": score, "minimo": minimo, "aprobado": correctas >= minimo}


# ---------- Temporizador ----------

def render_countdown(deadline_epoch):
    """Cuenta regresiva en el navegador (no recarga la app ni borra las respuestas marcadas)."""
    components.html(
        f"""
        <div id="t" style="font-family:sans-serif;font-size:1.4rem;font-weight:600;"></div>
        <script>
          const fin = {deadline_epoch * 1000};
          const el = document.getElementById("t");
          function tick() {{
            const s = Math.round((fin - Date.now()) / 1000);
            if (s <= 0) {{
              el.textContent = "Tiempo agotado: califica ahora";
              el.style.color = "#c62828";
              return;
            }}
            const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), ss = s % 60;
            el.textContent = "Tiempo restante: " + h + ":" + String(m).padStart(2, "0") + ":" + String(ss).padStart(2, "0");
            el.style.color = s < 600 ? "#c62828" : "inherit";
            setTimeout(tick, 1000);
          }}
          tick();
        </script>
        """,
        height=45,
    )


# ---------- UI ----------

st.set_page_config(page_title="Simulador AMV - Operador", layout="wide")

df = load_questions()

if "quiz" not in st.session_state:
    st.session_state.quiz = None
if "submitted" not in st.session_state:
    st.session_state.submitted = False
if "start_time" not in st.session_state:
    st.session_state.start_time = None
if "result" not in st.session_state:
    st.session_state.result = None
if "usuario" not in st.session_state:
    st.session_state.usuario = ""

st.sidebar.title("Simulador AMV - Operador")

modo_nube = supabase_config() is not None
if modo_nube:
    usuario_input = st.sidebar.text_input(
        "Tu nombre",
        value=st.session_state.usuario,
        help="Usa siempre el mismo nombre para que tu progreso se acumule. Cada persona ve solo su propio historial.",
    )
    st.session_state.usuario = usuario_input.strip()
    usuario = st.session_state.usuario
    if not usuario:
        st.sidebar.info("Escribe tu nombre para empezar.")
        st.title("Simulador de examen AMV - Operador")
        st.markdown("Escribe tu nombre en el menu lateral para comenzar. Cada persona lleva su propio progreso por separado.")
        st.stop()
else:
    # Uso local individual: sin login, historial no separado por usuario.
    usuario = "local"

modo = st.sidebar.radio(
    "Modo",
    [MODO_COMPLETO, MODO_BASICO, MODO_ESPECIALIZADO, MODO_MATERIA, MODO_FALLOS, MODO_HISTORIAL],
)

if modo != MODO_HISTORIAL:
    st.sidebar.markdown("---")

    if modo == MODO_MATERIA:
        materias_sel = st.sidebar.multiselect(
            "Materias",
            ALL_MATERIAS,
            default=["Regulacion"],
            format_func=lambda m: NOMBRES_MATERIA[m],
        )
        max_disponibles = len(df[df["materia"].isin(materias_sel)]) if materias_sel else 0
        n_preguntas = st.sidebar.slider(
            "Numero de preguntas", min_value=1, max_value=max(max_disponibles, 1),
            value=min(10, max(max_disponibles, 1)),
        )
    elif modo == MODO_FALLOS:
        n_preguntas = st.sidebar.slider("Numero de preguntas", min_value=1, max_value=50, value=10)

    generar = st.sidebar.button("Generar", type="primary")

    if generar:
        stats = compute_stats(load_history(usuario))
        bloques = BLOQUES_POR_MODO.get(modo)
        if bloques:
            weights = {m: n for w in bloques.values() for m, n in w.items()}
            questions, shortfall = build_weighted_quiz(df, weights)
            if shortfall:
                faltantes = ", ".join(f"{NOMBRES_MATERIA[m]}: {n}/{q}" for m, (n, q) in shortfall.items())
                st.sidebar.warning(f"Banco insuficiente en: {faltantes}. Simulacro reducido a {len(questions)} preguntas.")
        elif modo == MODO_MATERIA:
            questions = build_topic_quiz(df, materias_sel, n_preguntas)
        else:
            questions = build_review_quiz(df, stats, n_preguntas)
            if not questions:
                st.sidebar.info("Aun no hay fallos registrados en el historial. Responde algunos quices primero.")

        rng = random.Random()
        questions = [shuffle_options(q, rng) for q in questions]
        # Solo los simulacros llevan limite de tiempo, proporcional al examen real.
        minutos = round(len(questions) * MINUTOS_POR_PREGUNTA) if bloques else None

        st.session_state.quiz = {
            "modo": modo,
            "questions": questions,
            "bloques": bloques,
            "minutos": minutos,
            "nonce": uuid.uuid4().hex[:8],
        }
        st.session_state.submitted = False
        st.session_state.result = None
        st.session_state.start_time = datetime.now()
        st.session_state.deadline = time.time() + minutos * 60 if minutos else None

quiz = st.session_state.quiz

if modo == MODO_HISTORIAL:
    st.title("Historial de progreso" + (f" - {usuario}" if modo_nube else ""))
    history = load_history(usuario)
    if not history:
        st.info("Todavia no hay simulacros registrados. Genera uno desde el menu lateral.")
    else:
        hist_df = pd.DataFrame([
            {
                "Fecha": h["timestamp"][:16].replace("T", " "),
                "Modo": h["modo"],
                "Preguntas": h["n_preguntas"],
                "Score global": round(h["score_global"] * 100, 1),
            }
            for h in history
        ])
        st.dataframe(hist_df, width="stretch")
        st.line_chart(hist_df.set_index("Fecha")["Score global"])

        st.subheader("Desempeno acumulado por materia")
        acumulado = defaultdict(lambda: {"correctas": 0, "total": 0})
        for h in history:
            for materia, res in h["por_materia"].items():
                acumulado[materia]["correctas"] += res["correctas"]
                acumulado[materia]["total"] += res["total"]
        resumen = pd.DataFrame([
            {
                "Materia": NOMBRES_MATERIA.get(m, m),
                "% Acierto": round(100 * v["correctas"] / v["total"], 1) if v["total"] else 0,
                "Preguntas respondidas": v["total"],
            }
            for m, v in acumulado.items()
        ]).sort_values("% Acierto")
        st.dataframe(resumen, width="stretch")

elif quiz is None:
    st.title("Simulador de examen AMV - Operador")
    st.markdown(
        f"""
        Selecciona un modo en el menu lateral y presiona **Generar** para empezar.

        - **Simulacro Completo (170)**: el examen real, 3 h 40 min. Se califica cada componente por separado.
        - **Simulacro Basico (110)**: Regulacion 30, Autorregulacion 15, Etica 15, Analisis Economico 15,
          Riesgos 25, Matematicas Financieras 10. Aprueba con 77 correctas (70%).
        - **Simulacro Especializado (60)**: Administracion de Portafolios 20, Fondos de Pensiones 20,
          FIC 20. Aprueba con 42 correctas (70%).
        - **Repaso por materia**: elige uno o varios temas y cuantas preguntas quieres (sin limite de tiempo).
        - **Repaso de fallos**: repite las preguntas que has fallado en intentos anteriores.

        Los simulacros parciales tienen un tiempo proporcional al del examen real
        ({MINUTOS_POR_PREGUNTA:.2f} min por pregunta). El orden de las opciones cambia en cada intento.
        Banco actual: {len(df)} preguntas.
        """
    )

elif not quiz["questions"]:
    st.warning("No hay preguntas disponibles para esta seleccion todavia.")

elif not st.session_state.submitted:
    st.title(quiz["modo"])
    caption = f"{len(quiz['questions'])} preguntas - inicio: {st.session_state.start_time.strftime('%H:%M:%S')}"
    if quiz["minutos"]:
        caption += f" - limite: {quiz['minutos']} min"
        render_countdown(st.session_state.deadline)
    st.caption(caption)

    with st.form("quiz_form"):
        respuestas = {}
        materia_actual = None
        for i, q in enumerate(quiz["questions"], start=1):
            if q["materia"] != materia_actual:
                materia_actual = q["materia"]
                st.markdown(f"### {NOMBRES_MATERIA.get(materia_actual, materia_actual)}")
            st.markdown(f"**{i}. {q['pregunta']}**")
            opciones = q["opciones"]
            labels = [f"{k}) {v}" for k, v in opciones.items()]
            keys = list(opciones.keys())
            choice = st.radio(
                "Selecciona una opcion", labels, key=f"radio_{quiz['nonce']}_{q['id']}",
                index=None, label_visibility="collapsed",
            )
            respuestas[q["id"]] = keys[labels.index(choice)] if choice else None
            st.markdown("---")

        submitted = st.form_submit_button("Calificar", type="primary")

    if submitted:
        detalle, por_materia = grade_quiz(quiz["questions"], respuestas)
        score_global = sum(1 for d in detalle if d["correcta"]) / len(detalle)
        minutos_usados = (datetime.now() - st.session_state.start_time).total_seconds() / 60

        result = {
            "timestamp": datetime.now().isoformat(),
            "modo": quiz["modo"],
            "n_preguntas": len(quiz["questions"]),
            "score_global": score_global,
            "por_materia": por_materia,
            "detalle": detalle,
            "minutos_usados": round(minutos_usados, 1),
        }

        save_result(usuario, result)

        st.session_state.result = result
        st.session_state.answers = respuestas
        st.session_state.submitted = True
        st.rerun()

else:
    result = st.session_state.result
    answers = st.session_state.answers
    questions_by_id = {q["id"]: q for q in quiz["questions"]}

    st.title("Resultados")
    col1, col2 = st.columns(2)
    col1.metric("Score global", f"{result['score_global']*100:.1f}%")
    col2.metric("Tiempo usado", f"{result['minutos_usados']:.0f} min" + (f" de {quiz['minutos']}" if quiz["minutos"] else ""))
    if quiz["minutos"] and result["minutos_usados"] > quiz["minutos"]:
        st.warning(
            f"Te pasaste del tiempo por {result['minutos_usados'] - quiz['minutos']:.0f} min. "
            "En el examen real las preguntas sin responder al cierre cuentan como incorrectas."
        )

    if quiz["bloques"]:
        for nombre, weights in quiz["bloques"].items():
            summary = bloque_summary(result["por_materia"], weights)
            estado = "APROBADO" if summary["aprobado"] else "NO APROBADO"
            st.subheader(
                f"{nombre}: {summary['correctas']}/{summary['total']} ({summary['score']*100:.1f}%) - "
                f"{estado} (minimo {summary['minimo']})"
            )

    st.subheader("Desempeno por materia")
    materia_df = pd.DataFrame([
        {
            "Materia": NOMBRES_MATERIA.get(m, m),
            "% Acierto": round(100 * v["correctas"] / v["total"], 1) if v["total"] else 0,
            "Correctas": v["correctas"],
            "Total": v["total"],
        }
        for m, v in result["por_materia"].items()
    ]).sort_values("% Acierto")
    st.dataframe(materia_df, width="stretch")
    st.bar_chart(materia_df.set_index("Materia")["% Acierto"])

    st.subheader("Revision pregunta por pregunta")
    solo_fallos = st.checkbox("Mostrar solo las incorrectas", value=True)
    for d in result["detalle"]:
        if solo_fallos and d["correcta"]:
            continue
        q = questions_by_id[d["id"]]
        with st.expander(f"{'OK' if d['correcta'] else 'X'} - {q['pregunta'][:90]}"):
            for k, v in q["opciones"].items():
                marca = ""
                if k == q["respuesta"]:
                    marca = " -> Correcta"
                if k == answers.get(d["id"]) and k != q["respuesta"]:
                    marca += " -> Tu respuesta"
                st.write(f"{k}) {v}{marca}")
            st.info(q.get("explicacion", ""))

    if st.button("Nuevo simulacro"):
        st.session_state.quiz = None
        st.session_state.submitted = False
        st.session_state.result = None
        st.rerun()
