import plotly.express as px
import streamlit as st

from core.tema import inyectar_css, encabezado, COLOR_AFP
from core.datos import cargar_valores_cuota, AFPS_ACTUALES, FONDOS

st.set_page_config(page_title="Evolución Histórica", page_icon="📈", layout="wide")
inyectar_css()
encabezado("📈 Evolución Histórica del Valor Cuota", "Serie completa 2002–2025, por Fondo y AFP")

fondo = st.selectbox("Fondo", FONDOS, index=0, format_func=lambda f: f"Fondo {f}")

fondos = cargar_valores_cuota()
df = fondos[fondo]
cols = [c for c in AFPS_ACTUALES if c in df.columns]
descartadas = [c for c in df.columns if c not in AFPS_ACTUALES]

df_plot = df[cols].reset_index().melt(id_vars="Fecha", var_name="AFP", value_name="Valor Cuota").dropna()

fig = px.line(
    df_plot, x="Fecha", y="Valor Cuota", color="AFP", color_discrete_map=COLOR_AFP,
    title=f"Evolución Histórica Valor Cuota — Fondo {fondo} (7 AFP actuales)",
)
fig.update_layout(template="plotly_white", hovermode="x unified", yaxis_title="Valor Cuota ($ CLP)",
                   xaxis_title="Fecha", legend_title="AFP", separators=",.")
fig.update_traces(hovertemplate="%{fullData.name}<br><b>$ %{y:,.0f}</b><extra></extra>")
fig.update_yaxes(tickformat=",.0f")
st.plotly_chart(fig, use_container_width=True)

if descartadas:
    st.caption(f"AFP históricas excluidas (absorbidas/disueltas): {', '.join(descartadas)}")

st.divider()
st.subheader("Radiografía individual")
st.caption(
    "Aísla la trayectoria de cada AFP para comparar sin el ruido visual de las líneas superpuestas. "
    "Se aprecia que todas comparten la misma forma macro (caídas 2008 y 2020) — el riesgo sistémico pesa "
    "más que la gestión individual."
)
df_semanal = df[cols].resample("W").last().reset_index()
df_melt = df_semanal.melt(id_vars="Fecha", var_name="AFP", value_name="Valor Cuota").dropna()
fig2 = px.area(
    df_melt, x="Fecha", y="Valor Cuota", color="AFP", facet_col="AFP", facet_col_wrap=4,
    color_discrete_map=COLOR_AFP, title=f"Radiografía Individual — Fondo {fondo}",
)
fig2.update_yaxes(matches=None)
fig2.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
fig2.update_layout(showlegend=False, height=550, template="plotly_white")
st.plotly_chart(fig2, use_container_width=True)
