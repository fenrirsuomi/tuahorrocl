import streamlit as st

from core.tema import inyectar_css, encabezado, grafico_barras_horizontal, COLOR_AFP
from core.calculos import tabla_cagr_moderna, ganadores_por_fondo
from core.datos import FONDOS

st.set_page_config(page_title="Competencia 2020-2025", page_icon="⚔️", layout="wide")
inyectar_css()
encabezado(
    "⚔️ Competencia 2020–2025 — Las 7 AFP en el mismo periodo",
    "Comparación justa: todas las AFP vigentes llevan el mismo número de años operando desde que "
    "AFP UNO (la última en entrar) inició operaciones en 2019. "
    "CAGR (por sus siglas en inglés, Compound Annual Growth Rate, o Tasa de Crecimiento Anual Compuesta)"
    "es básicamente la 'tasa de la verdad' cuando quieres medir cómo le fue a una inversión durante varios años.",
)

tabla = tabla_cagr_moderna()

st.subheader("Rentabilidad Promedio (CAGR) 2020–2025 por AFP y Fondo")
cols = st.columns(3)
for i, fondo in enumerate(FONDOS):
    with cols[i % 3]:
        sub = tabla[tabla["Fondo"] == fondo].sort_values("CAGR (%)", ascending=False)
        fig = grafico_barras_horizontal(sub, "CAGR (%)", "AFP", "AFP", COLOR_AFP,
                                         f"Fondo {fondo}", height=300)
        st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("🥇 Ganadora de cada Fondo (2020–2025)")
df_gan = ganadores_por_fondo()
cols2 = st.columns(len(df_gan))
for i, row in df_gan.reset_index(drop=True).iterrows():
    with cols2[i]:
        st.metric(f"Fondo {row['Fondo']}", row["AFP Ganadora"], f"{row['CAGR (%)']:.2f}% CAGR")

st.divider()
st.subheader("Tabla completa (AFP × Fondo)")
tabla_pivot = tabla.pivot(index="AFP", columns="Fondo", values="CAGR (%)")
try:
    st.dataframe(
        tabla_pivot.style.format("{:.2f}%").background_gradient(cmap="RdYlGn", axis=None),
        use_container_width=True,
    )
except ImportError:
    st.dataframe(tabla_pivot.style.format("{:.2f}%"), use_container_width=True)
