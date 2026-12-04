"""Interfaz visual interactiva (Streamlit) para el sistema experto bayesiano RAIN."""

from __future__ import annotations

import base64
import hashlib
from html import escape
import json
from pathlib import Path
import sys
import tempfile
from typing import Any, Dict, List

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

# Asegurar resolución de paquetes desde la raíz del proyecto
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.controller.real_data_loader import DataIngestionError, RealDataLoader
from src.model.dtos import (
    AstronomicalAlert,
    DiscretizationConfig,
    VALID_STATES,
    OBSERVABLE_NODES,
    ValidationError,
)
from src.model.transient_model import TransientModel
from src.view.visuals import (
    STYLE, CLASS_LABELS, NODE_LABELS,
    confusion_figure, reliability_figure,
)

from src.view import observatory as obs

st.set_page_config(
    page_title="RAIN | Diagnóstico Bayesiano de Transitorios",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(STYLE + obs.STYLE, unsafe_allow_html=True)


@st.cache_resource
def load_model() -> TransientModel:
    """Instancia y cachea el DAG de 12 nodos y el motor VariableElimination."""
    return TransientModel()


@st.cache_data
def load_discretization_config() -> DiscretizationConfig:
    """Carga los umbrales configurables desde config.json."""
    return DiscretizationConfig.from_json(PROJECT_ROOT / "config.json")


def show_figure(fig) -> None:
    st.pyplot(fig, width="stretch")
    plt.close(fig)


def callout(label: str, title: str, detail: str) -> None:
    st.markdown(
        f'<div class="rain-callout"><small>{escape(label)}</small>'
        f'<strong>{escape(title)}</strong><p>{escape(detail)}</p></div>',
        unsafe_allow_html=True,
    )


def info_card(col, tag: str, title: str, detail: str, accent: str) -> None:
    col.markdown(
        f'<div class="rain-card {accent}"><div class="tag">{escape(tag)}</div>'
        f'<h3>{escape(title)}</h3><p>{escape(detail)}</p></div>',
        unsafe_allow_html=True,
    )


def go_to(page: str) -> None:
    st.session_state["rain_page"] = page


@st.cache_data
def art_uri(name: str) -> str:
    data = (Path(__file__).parent / "assets" / f"{name}.jpg").read_bytes()
    return "data:image/jpeg;base64," + base64.b64encode(data).decode("ascii")


def render_home() -> None:
    st.html(obs.hero_html(art_uri("galaxy")))
    a, b = st.columns(2)
    a.button("Abrir consola de diagnóstico", type="primary", width="stretch", on_click=go_to, args=("Diagnóstico",))
    b.button("Explorar la red bayesiana", width="stretch", on_click=go_to, args=("Red bayesiana",))
    st.html(obs.kpis_html([("Clases", "4", "Hipótesis del modelo"), ("Red causal", "12", "Variables discretas"), ("Benchmark sintético", "300", "Objetos congelados"), ("Catálogo real", "185", "Objetos evaluados")]))
    st.html(obs.section_html("01", "Fuentes astrofísicas"))
    sources = [
        ("ia", "Explosión estelar", "Supernova Ia", "Explosión termonuclear de una enana blanca.", "#54d7f2"),
        ("ii", "Explosión estelar", "Supernova II", "Colapso del núcleo de una estrella masiva, con hidrógeno en su espectro.", "#b6a1ff"),
        ("agn", "Actividad galáctica", "AGN", "Núcleo activo alimentado por acreción sobre un agujero negro supermasivo.", "#f8c57b"),
        ("variable", "Variabilidad estelar", "Estrella variable", "Estrella cuyo brillo observado cambia con el tiempo.", "#68dab5"),
    ]
    st.html('<div class="obs-sources">' + ''.join(obs.source_html(art_uri(kind), tag, title, detail, color) for kind,tag,title,detail,color in sources) + '</div>')
    st.caption("Ilustraciones esquemáticas generadas localmente; no son observaciones ni datos del catálogo. Las cuatro clases no forman una taxonomía exhaustiva de transitorios.")
    st.html(obs.section_html("02", "De la alerta a la decisión"))
    a,b,c = st.columns(3)
    info_card(a,"01 · Evidencia", "Observaciones", "Introduce solo las mediciones disponibles.","cyan")
    info_card(b,"02 · Inferencia", "Diagnóstico", "Consulta las clases y las propiedades físicas latentes.","violet")
    info_card(c,"03 · Seguimiento", "Planificación", "Prioriza los observables pendientes por ganancia de información.","green")
    st.caption("Prototipo académico. Las recomendaciones dependen de las hipótesis del modelo.")


def render_network(model: TransientModel, alerta: AstronomicalAlert) -> None:
    st.title("Explorador de la red causal")
    evidence = alerta.to_evidence_dict()
    st.html(obs.kpis_html([("Nodos", len(model.red.nodes()), "Variables discretas"), ("Aristas", len(model.red.edges()), "Dependencias del modelo"), ("Evidencia", f"{len(evidence)}/7", "Observables disponibles"), ("CPT", len(model.red.get_cpds()), "Tablas de probabilidad")]))
    focus = st.selectbox("Destacar un nodo y sus dependencias directas", [None, *model.red.nodes()], format_func=lambda node: "Red completa" if node is None else NODE_LABELS[node])
    st.markdown("**Leyenda:** 🟦 evidencia conocida · ⬜ observable desconocido · 🟪 propiedad latente · 🟨 clase objetivo")
    st.image(obs.dag_svg(model.red.edges(), evidence, focus), width="stretch")
    if focus is not None:
        parents = list(model.red.predecessors(focus))
        children = list(model.red.successors(focus))
        a,b = st.columns(2)
        a.html(obs.panel_html("Padres directos", "Variables que condicionan este nodo", " · ".join(escape(NODE_LABELS[p]) for p in parents) or "Sin padres"))
        b.html(obs.panel_html("Hijos directos", "Variables dependientes de este nodo", " · ".join(escape(NODE_LABELS[p]) for p in children) or "Sin hijos"))
        if focus in evidence:
            st.info(f"Estado observado: {evidence[focus].replace('_', ' ')}")
        else:
            dist = model._consultar_nodo(focus, evidence)
            st.html(obs.panel_html("Distribución marginal", "Condicionada a la evidencia actual", ''.join(obs.bar_html(k.replace('_',' '), v) for k,v in dist.items())))
    with st.expander("Consultar todas las dependencias del modelo"):
        st.dataframe(pd.DataFrame([{"Variable": NODE_LABELS[n], "Padres": ", ".join(NODE_LABELS[p] for p in model.red.predecessors(n)) or "Sin padres"} for n in model.red.nodes()]), hide_index=True, width="stretch")
    st.caption("La selección destaca conexiones directas, no demuestra d-separación ni causalidad empírica.")


def build_alert_from_sidebar(cfg: DiscretizationConfig) -> AstronomicalAlert:
    """Construye el DTO AstronomicalAlert desde la barra lateral (discreto o continuo)."""
    st.sidebar.markdown('<div class="rain-brand">01 · TELEMETRÍA</div>', unsafe_allow_html=True)
    st.sidebar.subheader("Observaciones")
    mode = st.sidebar.radio(
        "Modo de entrada",
        ["Estados Discretos", "Mediciones Físicas Continuas"],
        help="Permite introducir evidencia categórica directa o magnitudes físicas reales.",
    )

    if mode == "Estados Discretos":
        st.sidebar.caption("Deja en 'No observado' cualquier sensor no disponible.")
        cases = json.loads((PROJECT_ROOT / "data/casos_prueba.json").read_text(encoding="utf-8"))
        fields = {
            "Galaxia_Anfitriona": "galaxia", "Ubicacion_Galactica": "ubicacion",
            "Color_Observado": "color", "Magnitud_Aparente": "magnitud",
            "Emision_RayosX": "rayos_x", "Anchura_Lineas": "anchura_lineas",
            "Forma_Curva_Luz": "curva_luz",
        }
        selected = st.sidebar.selectbox(
            "Caso de demostración", cases,
            format_func=lambda case: f"{case['id']} · {case['descripcion']}", index=3,
        )
        a, b = st.sidebar.columns(2)
        load = a.button("Cargar caso", width="stretch")
        clear = b.button("Limpiar", width="stretch")
        if load or clear:
            evidence = selected["evidencias"] if load else {}
            for node, field in fields.items():
                value = evidence.get(field, "No observado")
                st.session_state[f"rain_saved_{node}"] = value
                st.session_state[f"obs_{node}"] = value
        st.sidebar.divider()

        def _opt(label: str, node: str) -> str | None:
            key = f"obs_{node}"
            if key not in st.session_state:
                st.session_state[key] = st.session_state.get(f"rain_saved_{node}", "No observado")
            choice = st.sidebar.selectbox(label, ["No observado", *VALID_STATES[node]], key=key, format_func=lambda value: value.replace("_", " "))
            st.session_state[f"rain_saved_{node}"] = choice
            return None if choice == "No observado" else choice

        alerta = AstronomicalAlert(
            galaxia=_opt("Galaxia anfitriona", "Galaxia_Anfitriona"),
            ubicacion=_opt("Ubicación galáctica", "Ubicacion_Galactica"),
            color=_opt("Color observado (g - r)", "Color_Observado"),
            magnitud=_opt("Magnitud aparente (m_V)", "Magnitud_Aparente"),
            rayos_x=_opt("Emisión en Rayos X", "Emision_RayosX"),
            anchura_lineas=_opt("Anchura de líneas espectrales", "Anchura_Lineas"),
            curva_luz=_opt("Forma de curva de luz", "Forma_Curva_Luz"),
        )
        alerta.validar_estados()
        return alerta

    # Modo continuo con activación independiente por sensor (evidencia parcial real)
    st.sidebar.caption("Activa solo los instrumentos con lectura confirmada.")
    raw: Dict[str, Any] = {}

    gal = st.sidebar.selectbox("Galaxia anfitriona", ["No observado", *VALID_STATES["Galaxia_Anfitriona"]])
    if gal != "No observado":
        raw["galaxia"] = gal

    if st.sidebar.checkbox("Distancia al núcleo (r en kpc)", value=True):
        raw["r_kpc"] = st.sidebar.slider("r (kpc)", 0.0, 25.0, 4.5, 0.1)

    if st.sidebar.checkbox("Índice de color (g - r)", value=True):
        raw["g_minus_r"] = st.sidebar.slider("g - r (mag)", -0.8, 1.5, -0.15, 0.05)

    if st.sidebar.checkbox("Magnitud aparente (m_V)", value=True):
        raw["apparent_magnitude"] = st.sidebar.slider("m_V (mag)", 12.0, 24.0, 16.4, 0.1)

    if st.sidebar.checkbox("Rayos X + Redshift (F_X, z)", value=False):
        log_fx = st.sidebar.slider("log10(F_X [erg s^-1 cm^-2])", -17.0, -10.0, -14.5, 0.1)
        raw["x_ray_flux"] = 10.0 ** log_fx
        raw["redshift_z"] = st.sidebar.slider("Redshift (z)", 0.001, 1.0, 0.08, 0.005)

    if st.sidebar.checkbox("Velocidad / FWHM espectral (km/s)", value=False):
        raw["velocity_km_s"] = st.sidebar.slider("FWHM (km/s)", 0.0, 20000.0, 9500.0, 100.0)

    curva = st.sidebar.selectbox("Forma de curva de luz", ["No observado", *VALID_STATES["Forma_Curva_Luz"]])
    if curva != "No observado":
        raw["curva_luz"] = curva

    return AstronomicalAlert.from_continuous(raw, config=cfg)


def render_diagnosis_tab(model: TransientModel, alerta: AstronomicalAlert) -> None:
    """Display live results in a compact observatory console."""
    resultado = model.inferir(alerta)
    evidence = alerta.to_evidence_dict()
    st.title("Consola de diagnóstico")
    st.caption("Modifica la evidencia en el panel lateral. La inferencia se actualiza al cambiar una medición.")
    st.html(obs.kpis_html([
        ("Hipótesis principal", CLASS_LABELS[resultado.clase_predicha], "Clase de mayor posterior"),
        ("Confianza", f"{resultado.confianza:.1%}", "Probabilidad del modelo"),
        ("Entropía", f"{resultado.entropia_shannon:.3f} bits", "Incertidumbre posterior"),
        ("Cobertura", f"{len(evidence)} / 7", "Observables disponibles"),
    ]))
    if not evidence:
        st.info("Sin evidencia activa: se muestra la distribución a priori. Carga un caso oficial en el panel lateral para empezar.")
    st.html(obs.workspace_html(resultado, evidence, OBSERVABLE_NODES))
    st.caption("Las propiedades físicas son inferencias, no mediciones. La ganancia de información es una esperanza bajo el modelo, no una garantía de mejora.")


def render_explaining_away_tab(model: TransientModel) -> None:
    """Tab 2: Demostración interactiva de los colisionadores fotométricos."""
    st.subheader("Explaining away · sensibilidad condicional")
    callout("Una misma observación, varias causas", "¿Rojo porque es frío o por el polvo?", "Fija el color y el brillo; compara cómo cambia la inferencia al condicionar la extinción.")
    st.markdown(
        "Fija una alerta fotométrica enrojecida o atenuada y observa cómo variar la hipótesis "
        "sobre **Extincion_Polvo** redistribuye la probabilidad sobre **Temperatura_Intrinseca**, "
        "**Luminosidad_Pico** y **Tipo_Transitorio** (*explaining away*)."
    )

    c1, c2, c3 = st.columns(3)
    color = c1.selectbox("Color observado", VALID_STATES["Color_Observado"], index=2)
    magnitud = c2.selectbox("Magnitud aparente", VALID_STATES["Magnitud_Aparente"], index=2)
    galaxia = c3.selectbox("Galaxia anfitriona", ["No observado", *VALID_STATES["Galaxia_Anfitriona"]], index=1)

    base_ev: Dict[str, str] = {"Color_Observado": color, "Magnitud_Aparente": magnitud}
    if galaxia != "No observado":
        base_ev["Galaxia_Anfitriona"] = galaxia

    rows: List[Dict[str, Any]] = []
    for dust_state in VALID_STATES["Extincion_Polvo"]:
        ev = {**base_ev, "Extincion_Polvo": dust_state}
        p_temp = model._consultar_nodo("Temperatura_Intrinseca", ev)["Alta"]
        p_lum = model._consultar_nodo("Luminosidad_Pico", ev)["Muy_Alta"]
        p_trans = model._consultar_nodo("Tipo_Transitorio", ev)
        rows.append(
            {
                "Extincion_Polvo": dust_state,
                "P(Temp = Alta)": round(p_temp, 4),
                "P(Lum = Muy_Alta)": round(p_lum, 4),
                "P(SN_Ia)": round(p_trans["SN_Ia"], 4),
                "P(SN_II)": round(p_trans["SN_II"], 4),
                "P(AGN)": round(p_trans["AGN"], 4),
                "P(Var_Estelar)": round(p_trans["Variable_Estelar"], 4),
            }
        )

    df_ea = pd.DataFrame(rows)
    st.caption("Se mantiene fija la fotometría y se condiciona la red a diferentes niveles de polvo; no es una intervención causal.")
    chart = df_ea.set_index("Extincion_Polvo")[["P(Temp = Alta)", "P(Lum = Muy_Alta)"]]
    st.bar_chart(chart, color=["#54D7F2", "#B6A1FF"], stack=False)
    with st.expander("Distribuciones numéricas completas"):
        st.dataframe(df_ea, hide_index=True, width="stretch")

    delta_temp = df_ea.loc[2, "P(Temp = Alta)"] - df_ea.loc[0, "P(Temp = Alta)"]
    delta_lum = df_ea.loc[2, "P(Lum = Muy_Alta)"] - df_ea.loc[0, "P(Lum = Muy_Alta)"]
    delta_snia = df_ea.loc[2, "P(SN_Ia)"] - df_ea.loc[0, "P(SN_Ia)"]

    m1, m2, m3 = st.columns(3)
    m1.metric("Temperatura alta", f"{delta_temp*100:+.1f} pp")
    m2.metric("Luminosidad muy alta", f"{delta_lum*100:+.1f} pp")
    m3.metric("SN Ia", f"{delta_snia*100:+.1f} pp")
    st.caption("Cambio en puntos porcentuales al pasar de extinción baja a severa, con la fotometría fija.")


def render_batch_tab(model: TransientModel) -> None:
    """Run inference only on demand; use the same validated loader as the benchmark."""
    st.subheader("Diagnóstico por lotes")
    source = st.radio("Origen de los datos", ["Catálogo sintético", "Catálogo real", "CSV propio"], horizontal=True)
    uploaded = None
    if source == "CSV propio":
        uploaded = st.file_uploader("Archivo CSV", type=["csv"])
        st.caption("Columnas obligatorias: " + ", ".join(RealDataLoader.REQUIRED_COLUMNS))
        if uploaded is None:
            return
    use_percentiles = st.checkbox("Discretización por percentiles empíricos", value=False)
    if use_percentiles:
        st.caption("Configuración exploratoria; no comparable directamente con el benchmark congelado.")
    partial = source == "Catálogo real"
    if uploaded is not None:
        partial = st.checkbox("Admitir sensores ausentes", value=True)
        content = uploaded.getvalue()
    else:
        name = "real_ztf_catalog.csv" if partial else "validation_set.csv"
        content = (PROJECT_ROOT / "data" / name).read_bytes()
    signature = (source, hashlib.sha256(content).hexdigest(), use_percentiles, partial)
    if st.button("Ejecutar inferencia", type="primary"):
        st.session_state.pop("batch_result", None)
        tmp_file = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tf:
                tf.write(content)
                tmp_file = Path(tf.name)
            with st.spinner("Validando catálogo y calculando posteriores..."):
                loader = RealDataLoader(PROJECT_ROOT / "config.json", use_percentiles=use_percentiles)
                records = loader.load_dataset_csv(tmp_file, drop_invalid=False, allow_missing_sensors=partial)
                if not records:
                    st.warning("El catálogo no contiene registros válidos.")
                    return
                if len({rec.object_id for rec in records}) != len(records):
                    st.error("El catálogo contiene identificadores duplicados.")
                    return
                rows = []
                for rec in records:
                    res = model.inferir(rec.alert)
                    rows.append({
                        "object_id": rec.object_id, "true_class": rec.true_class or "—",
                        "pred_class": res.clase_predicha, "confianza": res.confianza,
                        "entropia_bits": res.entropia_shannon,
                        "observables": len(rec.alert.to_evidence_dict()),
                        "polvo_real": rec.dust_severity,
                        "P(Polvo=Severa)": res.fisica_latente["Extincion_Polvo"]["Severa"],
                    })
                st.session_state["batch_result"] = (signature, pd.DataFrame(rows))
        except (DataIngestionError, ValidationError, OSError) as exc:
            st.error(f"No se pudo procesar el catálogo: {exc}")
        finally:
            if tmp_file is not None:
                tmp_file.unlink(missing_ok=True)
    saved = st.session_state.get("batch_result")
    if saved is None or saved[0] != signature:
        st.info("Pulsa Ejecutar inferencia para analizar el catálogo seleccionado.")
        return
    df = saved[1]
    a, b, c, d = st.columns(4)
    a.metric("Objetos procesados", len(df))
    b.metric("Observables medios", f"{df['observables'].mean():.2f}/7")
    d.metric("Confianza media", f"{df['confianza'].mean():.1%}")
    labeled = df[df["true_class"] != "—"]
    if not labeled.empty:
        accuracy = (labeled["true_class"] == labeled["pred_class"]).mean()
        c.metric("Exactitud sobre etiquetados", f"{accuracy:.2%}")
    else:
        c.metric("Entropía media", f"{df['entropia_bits'].mean():.3f} bits")
    st.dataframe(df, hide_index=True, width="stretch", column_config={
        "confianza": st.column_config.NumberColumn("Confianza", format="%.3f"),
        "entropia_bits": st.column_config.NumberColumn("Entropía (bits)", format="%.3f"),
    })
    st.download_button("Descargar predicciones CSV", df.to_csv(index=False).encode("utf-8"),
                       file_name="rain_batch_predictions.csv", mime="text/csv")


def render_results() -> None:
    """Display versioned reports, without running a new benchmark."""
    st.subheader("Evaluación científica")
    st.caption("Resultados guardados de los catálogos congelados; no son una evaluación de generalización representativa.")
    selected = st.radio("Conjunto", ["Sintético · 300 objetos", "Real · 185 objetos"], horizontal=True)
    suffix = "_real" if selected.startswith("Real") else ""
    metrics_path = PROJECT_ROOT / f"reports/evaluation_metrics{suffix}.json"
    cal_path = PROJECT_ROOT / f"reports/calibration_metrics{suffix}.json"
    if not metrics_path.exists():
        st.info("No hay informe de evaluación guardado.")
        return
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    a, b, c, d = st.columns(4)
    a.metric("Objetos", metrics["n_evaluated"])
    b.metric("Exactitud", f"{metrics['global_accuracy']:.2%}")
    c.metric("F1 macro", f"{metrics['classification_metrics']['macro_avg']['f1_score']:.3f}")
    d.metric("Brier multiclase", f"{metrics['multiclass_brier_score']:.3f}")
    cal = None
    if cal_path.exists():
        cal = json.loads(cal_path.read_text(encoding="utf-8"))
        a, b, c = st.columns(3)
        a.metric("Confianza media", f"{cal['mean_confidence']:.2%}")
        b.metric("ECE (10 intervalos)", f"{cal['expected_calibration_error']:.3f}")
        c.metric("Confianza − exactitud", f"{100*cal['confidence_minus_accuracy']:+.2f} pp")
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("#### Matriz de confusión")
        show_figure(confusion_figure(metrics))
        st.caption("Recuento y porcentaje dentro de cada clase de referencia.")
    with right:
        st.markdown("#### Diagrama de fiabilidad")
        if cal is not None:
            show_figure(reliability_figure(cal))
            st.caption("Tamaño del punto proporcional al número de objetos del intervalo (más un mínimo visual).")
            with st.expander("Tamaños de los intervalos"):
                st.dataframe(pd.DataFrame(cal["bins"]), hide_index=True, width="stretch")
        else:
            st.info("No hay informe de calibración guardado.")
    if suffix:
        st.warning("En esta muestra, 48 de 50 estrellas variables se clasificaron como AGN. Los rayos X solo están disponibles en los 35 AGN; existe sesgo de selección.")
    with st.expander("Extinción por polvo"):
        fig = PROJECT_ROOT / f"docs/figures/explaining_away_dust_analysis{suffix}.png"
        if fig.exists():
            st.image(str(fig), width="stretch")



def main() -> None:
    st.sidebar.html(obs.logo_html())
    st.sidebar.caption("ESEI · Universidade de Vigo")
    page = st.sidebar.radio("Navegación", ["Inicio", "Diagnóstico", "Red bayesiana", "Explaining away", "Catálogos", "Resultados"], key="rain_page")
    st.sidebar.divider()
    st.html(obs.topbar_html(page))
    if page == "Inicio":
        render_home()
    elif page == "Resultados":
        render_results()
    elif page in {"Diagnóstico", "Red bayesiana"}:
        try:
            alerta = build_alert_from_sidebar(load_discretization_config())
            model = load_model()
            if page == "Diagnóstico":
                render_diagnosis_tab(model, alerta)
            else:
                render_network(model, alerta)
        except ValidationError as exc:
            st.error(f"Entrada física inválida: {exc}")
    elif page == "Explaining away":
        render_explaining_away_tab(load_model())
    else:
        render_batch_tab(load_model())
    st.divider()
    st.caption("Anxo Grandal Lama · Hugo Martínez Estévez | Razonamiento con Incertidumbre · Prototipo académico")


if __name__ == "__main__":
    main()
