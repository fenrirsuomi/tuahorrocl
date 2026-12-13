import numpy as np
import plotly.graph_objects as go
import streamlit as st

from core.calculos import cagr_moderno, tasa_mensual, fmt_clp, fmt_pct
from core.tema import CONTEXTO, PINO, TINTA, encabezado, mostrar, monto, cifra, selector_fondo, pie_de_pagina

encabezado(
    "El poder del interés compuesto",
    "Tu esfuerzo es la base, pero el tiempo y la rentabilidad hacen la mayor parte del trabajo. Con un aporte "
    "constante y la rentabilidad 2020–2025 de cada AFP, el valor futuro sale de la fórmula de una anualidad: "
    "VF = A · ((1 + i)ⁿ − 1) / i.",
)

fondo = selector_fondo("ic_fondo")
c1, c2, _ = st.columns(3, gap="medium")
with c1:
    aporte = monto("Aporte mensual ($)", 100_000, key="ic_aporte", help="El 10% de un sueldo de $1.000.000.")
with c2:
    anos = st.slider("Años aportando", 5, 45, 30, key="ic_anos")

tasas = cagr_moderno()[fondo].dropna()
n = anos * 12
puesto = aporte * n
final = {afp: (aporte * ((1 + tasa_mensual(r)) ** n - 1) / tasa_mensual(r)) if r else puesto for afp, r in tasas.items()}
orden = sorted(final, key=final.get, reverse=True)
pct_gan = {a: (1 - puesto / final[a]) * 100 if final[a] else 0 for a in orden}
mejor, peor = orden[0], orden[-1]

k1, k2, k3 = st.columns(3, gap="medium")
with k1:
    cifra("Lo que pones tú", fmt_clp(puesto), f"{fmt_clp(aporte)} × {n} meses")
with k2:
    cifra(f"Lo que tendrías en {mejor}", fmt_clp(final[mejor]),
          f"{pct_gan[mejor]:.0f}% es rentabilidad ({fmt_pct(tasas[mejor])} anual)", liquida=True)
with k3:
    cifra(f"Diferencia con {peor}", fmt_clp(final[mejor] - final[peor]),
          f"por {fmt_pct(tasas[mejor] - tasas[peor])} de rentabilidad anual")

fig = go.Figure()
fig.add_trace(go.Bar(x=orden, y=[puesto / 1e6] * len(orden), name="Lo que aportaste", marker_color=CONTEXTO,
                     hovertemplate="%{x}<br>Aportes: $ %{y:,.1f} M<extra></extra>"))
fig.add_trace(go.Bar(x=orden, y=[(final[a] - puesto) / 1e6 for a in orden], name="Lo que generó la rentabilidad",
                     marker_color=PINO, marker=dict(line=dict(color="#F3F5F0", width=2)),
                     text=[f"{pct_gan[a]:.0f}%" for a in orden], textposition="inside",
                     insidetextanchor="middle", textfont=dict(color="white", size=12),
                     hovertemplate="%{x}<br>Rentabilidad: $ %{y:,.1f} M<extra></extra>"))
for a in orden:
    fig.add_annotation(x=a, y=final[a] / 1e6, text=f"<b>$ {final[a] / 1e6:,.1f} M</b>".replace(".", ","),
                       showarrow=False, yanchor="bottom", font=dict(color=TINTA, size=12))
fig.update_layout(barmode="stack", bargap=0.35, height=460, legend_traceorder="normal")
fig.update_yaxes(ticksuffix=" M", title_text="Saldo final (millones de pesos)")
mostrar(fig)
st.caption(f"Resultado nominal: no descuenta inflación y supone que la rentabilidad 2020–2025 del Fondo {fondo} "
           "se repite todos los años. La calculadora de pensión hace el cálculo en pesos de hoy, con cambio de "
           "fondo según tu edad y el aporte del empleador.")

pie_de_pagina()
