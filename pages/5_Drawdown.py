import plotly.express as px
import streamlit as st

from core.tema import inyectar_css, encabezado, COLOR_AFP
from core.calculos import drawdown_fondo
from core.datos import FONDOS

st.set_page_config(page_title="Drawdown Histórico", page_icon="📉", layout="wide")
inyectar_css()
encabezado(
    "📉 Drawdown Histórico",
    "Porcentaje de pérdida respecto al máximo histórico anterior — mide el 'dolor financiero' de las crisis.",
)

fondo = st.selectbox("Fondo", FONDOS, index=0, format_func=lambda f: f"Fondo {f}")

dd = drawdown_fondo(fondo)
df_plot = dd.reset_index().melt(id_vars="Fecha", var_name="AFP", value_name="Drawdown (%)").dropna()

fig = px.line(df_plot, x="Fecha", y="Drawdown (%)", color="AFP", color_discrete_map=COLOR_AFP,
              title=f"Drawdown Histórico — Fondo {fondo}")
fig.add_hline(y=0, line_color="black", line_width=1)
fig.add_vrect(x0="2008-01-01", x1="2009-05-01", fillcolor="red", opacity=0.12, line_width=0,
              annotation_text="Crisis Subprime", annotation_position="bottom left",
              annotation_yref="paper", annotation_y=0.02)
fig.add_vrect(x0="2020-02-01", x1="2020-10-01", fillcolor="red", opacity=0.12, line_width=0,
              annotation_text="COVID-19", annotation_position="bottom left",
              annotation_yref="paper", annotation_y=0.02)
fig.update_layout(template="plotly_white", hovermode="x unified", separators=",.")
st.plotly_chart(fig, use_container_width=True)

st.caption(
    "**Crisis Subprime (2008):** la caída más profunda del sistema, cerca del 40% desde el máximo. "
    "**COVID-19 (2020):** caída abrupta pero de recuperación rápida (forma de 'V')."
)
