import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.calculos import instituciones_apv, fmt_clp, fmt_pct, inflacion_2021_2025
from core.datos import tabla_mortalidad_disponible, fondos_apv_agf_por_perfil, AFPS_ACTUALES
from core.tema import (CONTEXTO, ORO, TINTA, encabezado, mostrar, monto, cifra, veredicto, barras_h,
                       pie_de_pagina)
from core.pension import (simular_apv, inflacion_default, impuesto_unico_mensual, TRAMOS_SII_2026,
                          TOPE_BONO_PESOS, PCT_BONO_A, UF_2026)

encabezado(
    "APV: tu ahorro voluntario con ayuda del Estado",
    "El Ahorro Previsional Voluntario complementa la pensión con incentivos tributarios. Aquí lo comparas en las "
    "7 AFP, Fintual y SoyFocus con la misma vara: rentabilidad real 2021–2025 y la comisión de cada una.",
)

st.html("""
<table class="desglose" style="max-width:860px">
<tr><td></td><td style="text-align:left"><b>Régimen A: bono 15%</b></td><td style="text-align:left"><b>Régimen B: rebaja tributaria</b></td></tr>
<tr><td>Beneficio</td><td style="text-align:left;white-space:normal">El Estado suma 15% de lo que ahorras en el año, y ese bono también rinde</td><td style="text-align:left;white-space:normal">El aporte se descuenta de tu base imponible: pagas menos impuesto</td></tr>
<tr><td>Tope</td><td style="text-align:left;white-space:normal">6 UTM al año de bono (se aprovecha completo aportando ~$239.000 al mes)</td><td style="text-align:left;white-space:normal">600 UF al año, 50 UF al mes</td></tr>
<tr><td>Conviene a</td><td style="text-align:left;white-space:normal">Ingresos medios y bajos (tramo exento o 4%)</td><td style="text-align:left;white-space:normal">Ingresos altos (tramo de 13,5% o más)</td></tr>
<tr><td>Si retiras antes</td><td style="text-align:left;white-space:normal">Pierdes el bono</td><td style="text-align:left;white-space:normal">Pagas el impuesto diferido más un recargo de 3% a 7%</td></tr>
</table>""")

st.header("Simula tu APV", anchor=False)
c1, c2, c3 = st.columns(3, gap="medium")
with c1:
    regimen = st.radio("Régimen", ["A", "B"], horizontal=True, key="apv_reg",
                       format_func=lambda r: "A: bono 15%" if r == "A" else "B: rebaja tributaria")
    cap = monto("Saldo APV actual ($)", 0, key="apv_cap")
    aporte = monto("Aporte mensual ($)", 100_000, key="apv_aporte")
with c2:
    edad = st.number_input("Tu edad", 18, 74, 36, key="apv_edad")
    edad_ret = st.number_input("Edad a la que lo retiras", 50, 75, 65, key="apv_ret")
    renta = monto("Renta líquida imponible mensual ($)", 2_500_000, key="apv_renta",
                  help="Solo se usa en el Régimen B, para calcular cuánto impuesto te ahorras.",
                  disabled=regimen == "A")
with c3:
    perfil = st.radio("Perfil de riesgo", ["Arriesgado", "Moderado", "Conservador"], key="apv_perfil",
                      help="AFP: Fondo A, C o E. Fintual y SoyFocus: su serie APV del mismo perfil.")
    inst_sel = st.selectbox("Tu administradora", instituciones_apv(), index=AFPS_ACTUALES.index("MODELO"),
                            key="apv_inst")

if edad >= edad_ret:
    veredicto("La edad de retiro tiene que ser mayor que tu edad actual.", "error")
    st.stop()

fondo_afp = {"Arriesgado": "A", "Moderado": "C", "Conservador": "E"}[perfil]
agf = fondos_apv_agf_por_perfil()
inflacion = inflacion_default()
filas = []
for inst in instituciones_apv():
    fondo = agf[inst][perfil] if inst in agf else fondo_afp
    r = simular_apv(edad, edad_ret, aporte, inst, inflacion, regimen, renta, cap, inflacion, fondo)
    filas.append(dict(inst=inst, final=r["saldo_uf"] * UF_2026, tray=np.array(r["traj_uf"][::12]) * UF_2026,
                      real=r["real_anual"], com=r["com_pct"], com_total=r["com_total_uf"] * UF_2026,
                      bono=r["bono_total_uf"] * UF_2026, ahorro=r["ahorro_trib_anual"], desc=r["fondo_desc"]))
rk = pd.DataFrame(filas).sort_values("final", ascending=False).reset_index(drop=True)
mejor, tuya = rk.iloc[0], rk.set_index("inst").loc[inst_sel]

if mejor["inst"] == inst_sel:
    veredicto(f"<b>{inst_sel} es la mejor opción</b> con perfil {perfil.lower()}: llegas a "
              f"<b>{fmt_clp(tuya['final'])}</b> en pesos de hoy.")
else:
    veredicto(f"<b>Con {mejor['inst']} llegarías a {fmt_clp(mejor['final'])}</b>, contra {fmt_clp(tuya['final'])} "
              f"en {inst_sel}: <b>{fmt_clp(mejor['final'] - tuya['final'])}</b> más en pesos de hoy, con el mismo "
              "aporte y el mismo perfil de riesgo.", "alerta")

k1, k2, k3 = st.columns(3)
with k1:
    cifra(f"Saldo al retirar en {inst_sel}", fmt_clp(tuya["final"]),
          f"{tuya['desc']}, {fmt_pct(tuya['real'])} real anual")
with k2:
    if regimen == "A":
        cifra("Bono estatal acumulado", fmt_clp(tuya["bono"]), "se suma al saldo cada año y sigue rentando")
    else:
        cifra("Impuesto que te ahorras al año", fmt_clp(tuya["ahorro"]),
              "vuelve a tu bolsillo en la Operación Renta, no al fondo")
with k3:
    cifra("Comisión pagada", fmt_clp(tuya["com_total"]),
          "ya descontada del valor cuota" if tuya["com"] == 0 else f"{fmt_pct(tuya['com'])} anual sobre el saldo")

if regimen == "A" and aporte * 12 * PCT_BONO_A > TOPE_BONO_PESOS:
    st.caption(f"Tu aporte supera lo que maximiza el bono (~{fmt_clp(TOPE_BONO_PESOS / PCT_BONO_A / 12)} al mes). "
               "El excedente se invierte igual, pero sin bono.")
if regimen == "B" and renta:
    tramo = next(f for h, f, _ in TRAMOS_SII_2026 if renta <= h) * 100
    if tramo < 13.5:
        st.caption(f"Con esa renta tu tramo de impuesto es {fmt_pct(tramo, 1)}: el Régimen A probablemente te "
                   "conviene más.")

c_rank, c_tray = st.columns([5, 6], gap="large")
with c_rank:
    st.subheader("Las 9 administradoras", anchor=False)
    colores = [ORO if i == mejor["inst"] else TINTA if i == inst_sel else CONTEXTO for i in rk["inst"]]
    fig = barras_h(rk["inst"], rk["final"] / 1e6, colores,
                   [f"$ {v / 1e6:,.1f} M".replace(".", ",") for v in rk["final"]])
    fig.update_xaxes(ticksuffix=" M")
    mostrar(fig, height=400)
with c_tray:
    st.subheader("Cómo crece", anchor=False)
    x = np.arange(len(tuya["tray"])) + edad
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=[(cap + aporte * 12 * a) / 1e6 for a in range(len(x))], name="Lo que aportaste",
                             line=dict(color=CONTEXTO, width=2)))
    if mejor["inst"] != inst_sel:
        fig.add_trace(go.Scatter(x=x, y=mejor["tray"] / 1e6, name=mejor["inst"], line=dict(color=ORO, width=2.5, dash="dash")))
    fig.add_trace(go.Scatter(x=x, y=tuya["tray"] / 1e6, name=inst_sel, line=dict(color=TINTA, width=3)))
    fig.update_traces(hovertemplate="%{fullData.name}: $ %{y:,.2f} M<extra></extra>")
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(title_text="Edad")
    fig.update_yaxes(ticksuffix=" M", title_text="Millones de pesos de hoy")
    mostrar(fig, height=400)

st.caption(f"Fondo fijo todo el periodo (sin cambio por edad) y rentabilidad real 2021–2025 para todas, descontando "
           f"la misma inflación (UF {fmt_pct(inflacion_2021_2025())} anual). A las AFP se les descuenta además su "
           "comisión APV sobre el saldo; Fintual y SoyFocus ya vienen netos de remuneración. Dorado: mayor "
           "saldo; tinta: tu administradora. Cinco años de historia son poco para proyectar décadas.")

pie_de_pagina()
