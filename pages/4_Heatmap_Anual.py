import plotly.express as px
import streamlit as st

from core.tema import inyectar_css, encabezado
from core.calculos import rentabilidad_anual
from core.datos import FONDOS

st.set_page_config(page_title="Heatmap Anual", page_icon="🔥", layout="wide")
inyectar_css()
encabezado("🔥 Mapa de Calor — Rentabilidad Nominal Anual", "Verde = ganancia · Rojo = pérdida")

fondo = st.selectbox("Fondo", FONDOS, index=0, format_func=lambda f: f"Fondo {f}")

df_rent = rentabilidad_anual(fondo)
df_heatmap = df_rent.copy()
df_heatmap.index = df_heatmap.index.year

# Ordenar por antigüedad en el sistema (más años de datos primero)
years_of_service = df_heatmap.count().sort_values(ascending=False)
df_heatmap = df_heatmap[years_of_service.index]

fig = px.imshow(
    df_heatmap.T, color_continuous_scale="RdYlGn", color_continuous_midpoint=0,
    labels=dict(x="Año", y="AFP", color="Rentabilidad (%)"),
    text_auto=".1f", aspect="auto",
)
fig.update_layout(
    title=f"Mapa de Calor — Rentabilidad Nominal Fondo {fondo} (Histórico Completo)",
    template="plotly_white", height=500,
)
st.plotly_chart(fig, use_container_width=True)

if fondo == "A":
    st.caption(
        "**Nota:** el dato atípico de 2004 en Planvital corresponde a la fusión por absorción con "
        "AFP Magíster: genera un ajuste contable en el valor cuota, no una pérdida real para el afiliado "
        "(se le ajustó el número de cuotas para mantener el saldo en pesos)."
    )
