"""Punto de entrada: configura la página, el estilo y la navegación superior."""
import streamlit as st

st.set_page_config(
    page_title="Tu ahorro · ¿Qué tan bien cuidan las AFP tu ahorro?",
    page_icon="static/favicon.png",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from core.tema import inyectar_css  # noqa: E402  (registra la plantilla Plotly)

inyectar_css()

inicio = st.Page("secciones/inicio.py", title="Inicio", default=True)
pasado = [
    st.Page("secciones/perspectiva.py", title="23 años en perspectiva", url_path="perspectiva"),
    st.Page("secciones/riesgo.py", title="Riesgo: caídas y volatilidad", url_path="riesgo"),
    st.Page("secciones/competencia.py", title="Las 7 AFP, 2020–2025", url_path="competencia"),
    st.Page("secciones/real.py", title="Rentabilidad real y APV", url_path="rentabilidad-real"),
    st.Page("secciones/comisiones.py", title="Comisiones", url_path="comisiones"),
    st.Page("secciones/ytd.py", title="2026 en curso", url_path="2026"),
]
futuro = [
    st.Page("secciones/interes_compuesto.py", title="Interés compuesto", url_path="interes-compuesto"),
    st.Page("secciones/cuenta2.py", title="Cuenta 2", url_path="cuenta-2"),
    st.Page("secciones/apv.py", title="APV", url_path="apv"),
    st.Page("secciones/pension.py", title="Calcula tu pensión", url_path="pension"),
]

st.session_state["paginas"] = {"pasado": pasado, "futuro": futuro}

nav = st.navigation({"": [inicio], "El pasado": pasado, "El futuro": futuro}, position="top")
nav.run()
