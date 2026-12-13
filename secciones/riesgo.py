import plotly.graph_objects as go
import streamlit as st

from core.calculos import rentabilidad_anual, drawdown, volatilidad
from core.datos import AFPS_ACTUALES
from core.tema import (COLOR_AFP, ESCALA_DIVERGENTE, TINTA2, encabezado, mostrar, sombrear_crisis,
                       selector_fondo, pie_de_pagina)

encabezado(
    "El precio de la rentabilidad: riesgo",
    "El Fondo A es el más rentable a largo plazo porque es el más expuesto a acciones, y por eso cae fuerte en "
    "las crisis. Tres miradas al mismo riesgo.",
)

fondo = selector_fondo("riesgo_fondo")
t1, t2, t3 = st.tabs(["Año a año", "Caída desde el máximo", "Volatilidad"])

with t1:
    rent = rentabilidad_anual(fondo).loc[2003:]
    rent = rent[rent.count().sort_values(ascending=False).index]          # más antiguas a la izquierda
    lim = float(min(abs(rent.min().min()), rent.max().max(), 40))
    fig = go.Figure(go.Heatmap(
        z=rent.values, x=rent.columns, y=rent.index, colorscale=ESCALA_DIVERGENTE, zmid=0, zmin=-lim, zmax=lim,
        text=rent.round(1).map(lambda v: "" if v != v else f"{v:.1f}".replace(".", ",")).values,
        texttemplate="%{text}", textfont=dict(size=11), xgap=2, ygap=2,
        hovertemplate="%{x}, %{y}: <b>%{z:.2f}%</b><extra></extra>",
        colorbar=dict(title=dict(text="%", side="top"), thickness=10, len=0.6),
    ))
    fig.update_yaxes(autorange="reversed", dtick=1, showgrid=False)
    fig.update_xaxes(side="top", showgrid=False, ticks="")
    mostrar(fig, height=640)
    st.caption("Azul son años de ganancia y rojo de pérdida. Los años malos son pocos y los buenos muchos, y "
               "todas las AFP se mueven juntas: el mercado pesa más que la gestión individual. AFP Capital partió "
               "en enero de 2009 y su primer año se mide desde su primer valor cuota.")
    if fondo == "A":
        st.caption("El valor atípico de PlanVital en 2004 es un ajuste contable por la fusión con AFP Magíster, "
                   "no una pérdida real: a los afiliados se les ajustó el número de cuotas.")

with t2:
    dd = drawdown(fondo).loc["2002-08-01":].resample("W").min()
    fig = go.Figure()
    for afp in AFPS_ACTUALES:
        fig.add_trace(go.Scatter(x=dd.index, y=dd[afp], name=afp, line=dict(color=COLOR_AFP[afp], width=1.4),
                                 hovertemplate=f"{afp}: %{{y:.1f}}%<extra></extra>"))
    fig.add_hline(y=0, line=dict(color=TINTA2, width=1))
    sombrear_crisis(fig)
    fig.update_yaxes(ticksuffix="%", title_text="Caída desde el máximo previo")
    fig.update_layout(hovermode="x unified")
    mostrar(fig, height=460)
    st.caption("0% significa que el fondo está en su máximo histórico. La subprime fue la peor caída (cerca de "
               "−40% en el Fondo A) y tardó años en recuperarse; el COVID-19 fue abrupto pero con forma de V. "
               "Quien vendió en el fondo de la crisis transformó una pérdida transitoria en permanente.")

with t3:
    vol = volatilidad(fondo).loc["2002-08-01":].resample("W").last()
    fig = go.Figure()
    for afp in AFPS_ACTUALES:
        fig.add_trace(go.Scatter(x=vol.index, y=vol[afp], name=afp, line=dict(color=COLOR_AFP[afp], width=1.2),
                                 hovertemplate=f"{afp}: %{{y:.1f}}%<extra></extra>"))
    sombrear_crisis(fig)
    fig.update_yaxes(ticksuffix="%", title_text="Volatilidad anualizada")
    fig.update_layout(hovermode="x unified")
    mostrar(fig, height=460)
    st.caption("Desviación estándar de los retornos diarios en una ventana móvil de 90 días, anualizada con "
               "√252 días hábiles. Mide qué tan nervioso está el fondo, al alza o a la baja; los peaks "
               "coinciden con las crisis.")

pie_de_pagina()
