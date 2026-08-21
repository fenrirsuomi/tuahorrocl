import plotly.express as px
import streamlit as st

from core.tema import inyectar_css, encabezado, COLOR_AFP
from core.datos import cargar_valores_cuota, AFPS_ACTUALES, FONDOS

st.set_page_config(page_title="Escala Logarítmica", page_icon="🪜", layout="wide")
inyectar_css()
encabezado(
    "🪜 Visión de Largo Plazo — Escala Logarítmica",
    "En periodos largos (23+ años) la escala lineal puede ser engañosa. En escala logarítmica se "
    "aprecia la tendencia real de crecimiento compuesto: pese a las crisis, la tendencia es alcista.",
)

fondo = st.selectbox("Fondo", FONDOS, index=0, format_func=lambda f: f"Fondo {f}")

fondos = cargar_valores_cuota()
df = fondos[fondo]
cols = [c for c in AFPS_ACTUALES if c in df.columns]
df_plot = df[cols].reset_index().melt(id_vars="Fecha", var_name="AFP", value_name="Valor Cuota").dropna()

fig = px.line(df_plot, x="Fecha", y="Valor Cuota", color="AFP", color_discrete_map=COLOR_AFP,
              log_y=True, title=f"Evolución Valor Cuota Fondo {fondo} Nominal (Escala Logarítmica)")
fig.add_vrect(x0="2008-01-01", x1="2009-05-01", fillcolor="red", opacity=0.12, line_width=0,
              annotation_text="Crisis Subprime", annotation_position="top left")
fig.add_vrect(x0="2020-02-01", x1="2020-10-01", fillcolor="red", opacity=0.12, line_width=0,
              annotation_text="COVID-19", annotation_position="top left")
fig.update_layout(template="plotly_white", hovermode="x unified", yaxis_title="Valor Cuota ($ CLP, log)",
                   xaxis_title="Fecha", separators=",.")
fig.update_yaxes(tickformat=",.0f")
st.plotly_chart(fig, use_container_width=True)
