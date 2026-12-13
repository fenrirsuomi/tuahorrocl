import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.calculos import cagr_moderno, tasa_mensual, fmt_clp, fmt_pct
from core.datos import AFPS_ACTUALES, comision_voluntaria
from core.tema import (CONTEXTO, ORO, TINTA, TINTA2, CRISIS_COLOR, PINO, encabezado, mostrar, monto, cifra,
                       veredicto, selector_fondo, pie_de_pagina)

encabezado(
    "Cuenta 2: ahorro voluntario de libre disposición",
    "Una cuenta de inversión en tu AFP, independiente de la pensión: retiras cuando quieras (hasta 24 giros al año "
    "sin costo), sin montos mínimos ni multas, en cualquiera de los cinco fondos. Su comisión, de 0,16% a 0,95% "
    "anual sobre el saldo, está entre las más bajas del mercado.",
)

with st.expander("Cómo tributa"):
    st.markdown("Solo pagas impuesto por la **rentabilidad real** que retiras. Si en el año retiras menos de "
                "**30 UTM** de rentabilidad real, queda exenta. Con el régimen 54 bis, la ganancia no tributa "
                "mientras siga invertida.")


def simular(cap_ini, aporte, anos, tasa_pct, com_pct):
    tm = tasa_mensual(tasa_pct)
    saldo, tray, com_total = cap_ini, [cap_ini], 0.0
    for _ in range(anos):
        saldos = []
        for _ in range(12):
            saldo = saldo * (1 + tm) + aporte
            saldos.append(saldo)
        com = np.mean(saldos) * com_pct / 100
        saldo -= com
        com_total += com
        tray.append(saldo)
    return tray, com_total


fondo = selector_fondo("c2_fondo")
c1, c2, c3 = st.columns(3, gap="medium")
with c1:
    cap = monto("Capital inicial ($)", 0, key="c2_cap")
    aporte = monto("Aporte mensual ($)", 100_000, key="c2_aporte")
with c2:
    anos = st.slider("Años invirtiendo", 1, 45, 20, key="c2_anos")
    afp_sel = st.selectbox("Tu AFP", AFPS_ACTUALES, index=AFPS_ACTUALES.index("MODELO"), key="c2_afp")
with c3:
    var = st.slider("Escenarios pesimista y optimista (± puntos)", 0.0, 4.0, 0.0, 0.5, key="c2_var")

tasas, com = cagr_moderno()[fondo], comision_voluntaria()
filas = []
for afp in AFPS_ACTUALES:
    if pd.isna(tasas.get(afp)) or afp not in com:
        continue
    tray, ct = simular(cap, aporte, anos, tasas[afp], com[afp] * 100)
    filas.append(dict(AFP=afp, tasa=tasas[afp], com=com[afp] * 100, final=tray[-1], com_total=ct, tray=tray))
rk = pd.DataFrame(filas).sort_values("final", ascending=False).reset_index(drop=True)
mejor, tuya = rk.iloc[0], rk.set_index("AFP").loc[afp_sel]

if mejor["AFP"] == afp_sel:
    veredicto(f"<b>{afp_sel} es la mejor opción</b> para este ejercicio: su rentabilidad menos su comisión es la más "
              f"alta de las 7 AFP. Saldo final: <b>{fmt_clp(tuya['final'])}</b>.")
else:
    veredicto(f"<b>En {mejor['AFP']} terminarías con {fmt_clp(mejor['final'])}</b>, contra {fmt_clp(tuya['final'])} "
              f"en {afp_sel}: <b>{fmt_clp(mejor['final'] - tuya['final'])}</b> más, por la combinación de "
              "rentabilidad y comisión.", "alerta")

k1, k2, k3 = st.columns(3)
with k1:
    cifra(f"Saldo final en {afp_sel}", fmt_clp(tuya["final"]), f"rentabilidad {fmt_pct(tuya['tasa'])} nominal anual")
with k2:
    cifra("Comisión total pagada", fmt_clp(tuya["com_total"]), f"{fmt_pct(tuya['com'])} anual sobre el saldo promedio")
with k3:
    cifra("Lo que aportaste", fmt_clp(cap + aporte * 12 * anos))

x = np.arange(anos + 1)
fig = go.Figure()
fig.add_trace(go.Scatter(x=x, y=[(cap + aporte * 12 * a) / 1e6 for a in x], name="Lo que aportaste",
                         line=dict(color=CONTEXTO, width=2)))
if var:
    for signo, nombre, color in [(-1, "Pesimista", CRISIS_COLOR), (1, "Optimista", PINO)]:
        t = tuya["tasa"] + signo * var
        fig.add_trace(go.Scatter(x=x, y=np.array(simular(cap, aporte, anos, t, tuya["com"])[0]) / 1e6,
                                 name=f"{nombre} ({fmt_pct(t)})", line=dict(color=color, width=1.5, dash="dot")))
if mejor["AFP"] != afp_sel:
    fig.add_trace(go.Scatter(x=x, y=np.array(mejor["tray"]) / 1e6, name=f"{mejor['AFP']} (mejor opción)",
                             line=dict(color=ORO, width=2.5, dash="dash")))
fig.add_trace(go.Scatter(x=x, y=np.array(tuya["tray"]) / 1e6, name=afp_sel, line=dict(color=TINTA, width=3)))
fig.update_traces(hovertemplate="%{fullData.name}: $ %{y:,.2f} M<extra></extra>")
fig.update_layout(hovermode="x unified", height=440)
fig.update_xaxes(title_text="Años")
fig.update_yaxes(ticksuffix=" M", title_text="Saldo (millones de pesos)")
mostrar(fig)
st.caption(f"Proyección mes a mes con la rentabilidad nominal 2020–2025 del Fondo {fondo} de cada AFP. Al cierre "
           "de cada año se descuenta la comisión sobre el saldo promedio; por eso a veces una comisión baja le gana "
           "a una rentabilidad bruta más alta.")

pie_de_pagina()
