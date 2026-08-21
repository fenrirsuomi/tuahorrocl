import streamlit as st

from core.tema import inyectar_css
from core.datos import AFPS_ACTUALES, tabla_mortalidad_disponible

st.set_page_config(
    page_title="Análisis AFP Chile",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)
inyectar_css()

st.title("📊 Análisis del Sistema de Multifondos AFP — Chile")
st.caption("Datos de la Superintendencia de Pensiones · 2002–2026 · Fondos A–E · 7 AFP vigentes")

st.markdown(
    """
El sistema de pensiones en Chile opera bajo un modelo de **capitalización individual**, donde cada
trabajador aporta obligatoriamente el 10% de su sueldo bruto a una cuenta personal administrada por una
AFP, con un esquema de **multifondos (A–E)** diferenciados por su nivel de riesgo.

Esta app analiza el desempeño histórico de las 7 AFP vigentes (**HABITAT, PROVIDA, CUPRUM, PLANVITAL,
UNO, CAPITAL, MODELO**) desde 2002 hasta hoy, e incluye simuladores interactivos de ahorro, Cuenta 2, APV
y proyección de pensión bajo la Reforma de Pensiones (Ley 21.735).
"""
)

if not tabla_mortalidad_disponible():
    st.warning(
        "⚠️ Falta el archivo `data/articles-99359_recurso_1.xlsx` (tablas de mortalidad RV-2020/CB-2020). "
        "El **Simulador de Pensión** y el cálculo de la **CEV** no estarán disponibles hasta agregarlo al repo.",
        icon="⚠️",
    )

st.subheader("Qué vas a encontrar")

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("#### 📈 Desempeño histórico")
    st.markdown(
        "- Evolución histórica valor cuota\n"
        "- Competencia 2020–2025\n"
        "- Heatmap anual de rentabilidad\n"
        "- Drawdown y volatilidad\n"
        "- Escala logarítmica de largo plazo\n"
        "- Nominal vs. Real (UF)\n"
        "- Rentabilidad YTD 2026"
    )
with col2:
    st.markdown("#### 💰 Comisiones")
    st.markdown(
        "- Comisión histórica promedio anual\n"
        "- Comparador de comisión vigente\n"
        "- Impacto de la comisión en el ahorro"
    )
with col3:
    st.markdown("#### 🧮 Simuladores")
    st.markdown(
        "- Interés compuesto (ahorro obligatorio)\n"
        "- Cuenta 2 (ahorro voluntario)\n"
        "- APV Régimen A vs. Régimen B\n"
        "- Simulador de Pensión (PGU + BAC + CEV)"
    )

st.divider()
st.markdown(
    "**AFP analizadas:** " + " · ".join(AFPS_ACTUALES)
    + "\n\n*Se excluyen administradoras históricas absorbidas o disueltas "
    "(Santa María, Summa Bansander, Magíster, Bansander) para reflejar el sistema vigente.*"
)

st.info(
    "Usa el menú de la izquierda para navegar entre secciones. Todos los gráficos son interactivos "
    "(zoom, hover, descarga como PNG)."
)
