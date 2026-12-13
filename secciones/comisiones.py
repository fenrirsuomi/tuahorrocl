import plotly.graph_objects as go
import streamlit as st

from core.calculos import fmt_clp, fmt_pct
from core.datos import cargar_comisiones_historicas, comision_obligatoria, comision_voluntaria, tope_imponible_mensual
from core.tema import (COLOR_AFP, CONTEXTO, ORO, PINO, CRISIS_COLOR, encabezado, mostrar, barras_h, monto,
                       veredicto, tabla as tabla_ui, pie_de_pagina)

encabezado(
    "Comisiones: lo que pagas por que te administren",
    "En la cuenta obligatoria la comisión es un porcentaje de tu sueldo imponible que se paga aparte del 10%: "
    "no reduce lo que se invierte, pero sale de tu bolsillo todos los meses. En el ahorro voluntario (Cuenta 2 y "
    "APV) es un porcentaje anual sobre el saldo, y esa sí se come la rentabilidad.",
)

tope = tope_imponible_mensual()
ob = comision_obligatoria()

st.header("Cuánto pagas tú al año", anchor=False)
c1, c2 = st.columns([2, 3], gap="large")
with c1:
    sueldo = monto("Sueldo bruto mensual ($)", 2_040_000, key="com_sueldo")
imponible = min(sueldo, tope)
tabla = sorted(((a, c * imponible * 12) for a, c in ob.items()), key=lambda x: x[1])
barata, cara = tabla[0], tabla[-1]
colores = [PINO if a == barata[0] else CRISIS_COLOR if a == cara[0] else CONTEXTO for a, _ in tabla]
fig = barras_h([a for a, _ in tabla], [v for _, v in tabla], colores,
               [f"{fmt_clp(v)}  ({fmt_pct(ob[a] * 100)} del sueldo)" for a, v in tabla],
               titulo_x="Comisión anual (pesos)")
fig.update_xaxes(tickformat=",.0f")
with c2:
    veredicto(f"Con un sueldo imponible de <b>{fmt_clp(imponible)}</b>, pagas <b>{fmt_clp(barata[1])}</b> al año en "
              f"{barata[0]} y <b>{fmt_clp(cara[1])}</b> en {cara[0]}: una diferencia de "
              f"<b>{fmt_clp(cara[1] - barata[1])}</b> al año, sin que cambie lo que rinde tu fondo.")
    if sueldo > tope:
        st.caption(f"Tu sueldo supera el tope imponible (90 UF = {fmt_clp(tope)}). La comisión se calcula sobre "
                   "el tope, no sobre el sueldo completo.")
mostrar(fig)
st.caption("Comisión anual = % de comisión × mínimo(sueldo, tope imponible) × 12. Verde: la más barata; "
           "rojo: la más cara.")

st.header("Cómo han bajado en el tiempo", anchor=False)
df_hist, afp_cols = cargar_comisiones_historicas()
anual = df_hist.groupby(df_hist["FECHA"].dt.year)[afp_cols].mean() * 100
fig = go.Figure()
for afp in afp_cols:
    s = anual[afp].dropna()
    fig.add_trace(go.Scatter(x=s.index, y=s, name=afp, mode="lines", line=dict(color=COLOR_AFP[afp], width=2),
                             hovertemplate=f"{afp}: %{{y:.2f}}%<extra></extra>"))
fig.update_yaxes(ticksuffix="%", rangemode="tozero", title_text="Comisión obligatoria (% del sueldo)")
fig.update_layout(hovermode="x unified")
mostrar(fig, height=420)
st.caption("Promedio anual de la comisión obligatoria de cada AFP vigente desde 1988 (los años sin datos quedan "
           "en blanco). Desde los años 80 las comisiones han bajado cerca de un 70%.")
with st.expander("Ver tabla por año"):
    tabla_ui(anual.set_axis(anual.index.astype(str)).rename_axis("Año"), "{:.2f}%", hide_index=False)

st.header("Comisión vigente del ahorro voluntario", anchor=False)
vol = sorted(comision_voluntaria().items(), key=lambda x: x[1])
fig = barras_h([a for a, _ in vol], [v * 100 for _, v in vol], [COLOR_AFP[a] for a, _ in vol],
               [fmt_pct(v * 100) + " anual" for _, v in vol], titulo_x="% anual sobre el saldo")
mostrar(fig)
st.caption("Cuenta 2 y APV: se cobra cada año sobre el saldo promedio, como el costo de un fondo mutuo. Un fondo "
           "mutuo bancario suele cobrar entre 1,5% y 3,5%.")

pie_de_pagina()
