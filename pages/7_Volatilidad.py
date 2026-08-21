import plotly.express as px
import streamlit as st

from core.tema import inyectar_css, encabezado, COLOR_AFP
from core.calculos import volatilidad_rolling
from core.datos import FONDOS

st.set_page_config(page_title="Volatilidad", page_icon="🌡️", layout="wide")
inyectar_css()
encabezado(
    "🌡️ Análisis de Volatilidad Histórica (Rolling 90 días)",
    "Mide el 'nerviosismo' del fondo: la intensidad de las variaciones diarias, anualizada. "
    "A diferencia del Drawdown (pérdidas acumuladas), esto mide incertidumbre día a día.",
)

fondo = st.selectbox("Fondo", FONDOS, index=0, format_func=lambda f: f"Fondo {f}")

vol = volatilidad_rolling(fondo)
df_plot = vol.reset_index().melt(id_vars="Fecha", var_name="AFP", value_name="Volatilidad (%)").dropna()

fig = px.line(df_plot, x="Fecha", y="Volatilidad (%)", color="AFP", color_discrete_map=COLOR_AFP,
              title=f"Volatilidad Anualizada (ventana móvil 90 días) — Fondo {fondo}")
fig.add_vrect(x0="2008-01-01", x1="2009-05-01", fillcolor="red", opacity=0.12, line_width=0,
              annotation_text="Crisis Subprime", annotation_position="top left")
fig.add_vrect(x0="2020-02-01", x1="2020-10-01", fillcolor="red", opacity=0.12, line_width=0,
              annotation_text="COVID-19", annotation_position="top left")
fig.update_layout(template="plotly_white", hovermode="x unified", separators=",.")
st.plotly_chart(fig, use_container_width=True)

if fondo == "A":
    st.caption(
        "Se observan claramente los *clusters* de volatilidad en las crisis (Subprime 2008, COVID 2020), "
        "donde la volatilidad del Fondo A superó el 30–40%. El salto en Planvital 2004 corresponde a la "
        "fusión con AFP Magíster (ajuste contable, no pérdida real)."
    )
