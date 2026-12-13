import plotly.graph_objects as go
import streamlit as st

from core.datos import valor_cuota, AFPS_ACTUALES
from core.tema import COLOR_AFP, encabezado, mostrar, sombrear_crisis, selector_fondo, pie_de_pagina

encabezado(
    "23 años en perspectiva",
    "En un periodo tan largo la escala normal engaña: agranda las crisis recientes y achica las antiguas. "
    "En escala logarítmica la misma distancia vertical es el mismo porcentaje de cambio, así que se ve la "
    "tendencia real del crecimiento compuesto.",
)

fondo = selector_fondo("persp_fondo")
df = valor_cuota(fondo).loc["2002-08-01":]

st.subheader(f"Valor cuota del Fondo {fondo}, escala logarítmica", anchor=False)
fig = go.Figure()
for afp in AFPS_ACTUALES:
    s = df[afp].dropna()
    if s.empty:
        continue
    s = s.resample("W").last()
    fig.add_trace(go.Scatter(x=s.index, y=s, name=afp, line=dict(color=COLOR_AFP[afp], width=1.6),
                             hovertemplate=f"{afp}: $ %{{y:,.0f}}<extra></extra>"))
sombrear_crisis(fig)
tv = [10_000, 20_000, 40_000, 60_000, 100_000, 150_000]
fig.update_yaxes(type="log", tickvals=tv, ticktext=[f"{v:,}".replace(",", ".") for v in tv],
                 title_text="Valor cuota (pesos)")
fig.update_layout(hovermode="x unified", height=480)
mostrar(fig)
st.caption("A pesar de la crisis subprime y el COVID-19, la tendencia de fondo es alcista en todas las AFP: "
           "el tiempo en el mercado le ganó a las crisis. Toca un nombre en la leyenda para aislar esa AFP.")

pie_de_pagina()
