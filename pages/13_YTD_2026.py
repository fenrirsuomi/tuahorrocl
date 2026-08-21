import streamlit as st

from core.tema import inyectar_css, encabezado, grafico_barras_horizontal, COLOR_AFP
from core.datos import cargar_ytd_2026, FONDOS

st.set_page_config(page_title="YTD 2026", page_icon="📅", layout="wide")
inyectar_css()
encabezado("📅 Rentabilidad YTD 2026 por AFP y Fondo",
           "Year-to-date (Acumulado año): desde enero 2026 hasta julio 2026.")

df_ytd = cargar_ytd_2026()

if df_ytd.empty:
    st.warning("No se encontraron datos YTD 2026 en `data/valores_2026/`.")
else:
    cols = st.columns(3)
    for i, fondo in enumerate(FONDOS):
        with cols[i % 3]:
            sub = df_ytd[df_ytd["Fondo"] == fondo].sort_values("YTD (%)", ascending=False)
            fig = grafico_barras_horizontal(sub, "YTD (%)", "AFP", "AFP", COLOR_AFP,
                                             f"Fondo {fondo}", height=300)
            st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("Tabla resumen (AFP × Fondo)")
    tabla = df_ytd.pivot(index="AFP", columns="Fondo", values="YTD (%)")
    try:
        st.dataframe(tabla.style.format("{:.2f}%").background_gradient(cmap="RdYlGn", axis=None),
                     use_container_width=True)
    except ImportError:
        st.dataframe(tabla.style.format("{:.2f}%"), use_container_width=True)
