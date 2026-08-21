import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from core.tema import inyectar_css, encabezado
from core.calculos import fmt_clp, cagr_por_fondo_y_afp, INICIO_ERA_MODERNA
from core.datos import AFPS_ACTUALES, cargar_comisiones

st.set_page_config(page_title="Cuenta 2", page_icon="💼", layout="wide")
inyectar_css()

encabezado(
    "💼 Simulador Cuenta 2 (Ahorro Voluntario)",
    "Ahorro de libre disposición administrado por las AFP. No previsional, de bajo costo y con liquidez para tus proyectos a mediano o largo plazo.",
)

with st.expander("ℹ️ ¿Por qué usar la Cuenta 2? Beneficios y ventajas tributarias"):
    st.markdown("""
    La **Cuenta de Ahorro Voluntario (Cuenta 2)** es un instrumento de ahorro e inversión independiente de tu fondo obligatorio de pensión.

    **🌟 Principales Ventajas:**
    * **💧 Alta Liquidez:** Hasta **24 retiros al año** sin costo, con depósito a tu cuenta bancaria en 3 a 5 días hábiles.
    * **📉 Bajas Comisiones:** Comisiones anuales entre **0,16% y 0,95%**, muy inferiores al 1,5% – 3,5% de los fondos mutuos bancarios tradicionales.
    * **📈 Multifondos (A al E):** Acceso a las mismas carteras globales diversificadas que los fondos de pensiones.
    * **🎯 Sin Plazos Forzosos:** No exige montos mínimos ni cobra multas por retiro anticipado.

    **⚖️ Tratamiento Tributario:**
    * **Régimen General:** Solo tributas por la **ganancia real** al momento del retiro. Si la rentabilidad retirada en el año es menor a **30 UTM**, queda **100% exenta** de impuestos (Global Complementario).
    * **Régimen 54 bis:** Las ganancias no tributan mientras permanezcan reinvertidas en el fondo.
    """)

df_voluntaria, _, _ = cargar_comisiones()

# Rentabilidad Era Moderna (2020-2025) del Fondo A, por AFP (mismo criterio del notebook: promedio simple)
cagr_tabla = cagr_por_fondo_y_afp(INICIO_ERA_MODERNA)
promedios_modernos = pd.Series(cagr_tabla["A"])


def simular_cuenta2(cap_ini, aporte_mensual, anos, tasa_anual_pct, comision_anual_pct):
    tm = (1 + tasa_anual_pct / 100) ** (1 / 12) - 1
    saldo = cap_ini
    saldos_fin_de_ano = [cap_ini]
    comision_total = 0.0
    for _ in range(anos):
        saldos_del_ano = []
        for _ in range(12):
            saldo = saldo * (1 + tm) + aporte_mensual
            saldos_del_ano.append(saldo)
        saldo_prom = np.mean(saldos_del_ano)
        com = saldo_prom * (comision_anual_pct / 100)
        saldo -= com
        comision_total += com
        saldos_fin_de_ano.append(saldo)
    return saldos_fin_de_ano, comision_total


def ranking_neto(cap_ini, aporte, anos):
    filas = []
    for afp in AFPS_ACTUALES:
        if afp not in promedios_modernos.index or np.isnan(promedios_modernos[afp]):
            continue
        cm = df_voluntaria.loc[df_voluntaria["AFP_CODE"] == afp, "Comision"]
        if len(cm) == 0:
            continue
        tasa = promedios_modernos[afp]
        com_pct = cm.values[0] * 100
        saldos, com_total = simular_cuenta2(cap_ini, aporte, anos, tasa, com_pct)
        filas.append({"AFP": afp, "Tasa_Bruta": tasa, "Comision_pct": com_pct,
                       "Saldo_Final": saldos[-1], "Comision_Total": com_total, "Trayectoria": saldos})
    return pd.DataFrame(filas).sort_values("Saldo_Final", ascending=False).reset_index(drop=True)


col1, col2 = st.columns(2)
with col1:
    cap_ini = st.number_input("Capital Inicial ($)", min_value=0, value=0, step=100_000, key="c2_cap")
    aporte = st.number_input("Aporte Mensual ($)", min_value=0, value=100_000, step=10_000, key="c2_aporte")
    anos = st.number_input("Años de Inversión", min_value=1, max_value=60, value=30, key="c2_anos")
with col2:
    afp_sel = st.selectbox("AFP a simular", AFPS_ACTUALES, key="c2_afp")
    varianza = st.slider("Varianza (+/- %)", 0.0, 5.0, 0.0, 0.1, key="c2_var")
    calcular = st.button("CALCULAR PROYECCIÓN CUENTA 2", type="primary", use_container_width=True)

if calcular:
    df_rank = ranking_neto(cap_ini, aporte, anos)
    if df_rank.empty or afp_sel not in df_rank["AFP"].values:
        st.error("No hay datos suficientes de rentabilidad/comisión para esa AFP.")
    else:
        ganador = df_rank.iloc[0]
        fila_sel = df_rank[df_rank["AFP"] == afp_sel].iloc[0]
        es_ganador = afp_sel == ganador["AFP"]
        diff = ganador["Saldo_Final"] - fila_sel["Saldo_Final"]

        tasa_bruta = fila_sel["Tasa_Bruta"]
        comision_pct = fila_sel["Comision_pct"]
        val_normal = fila_sel["Trayectoria"]
        eje_x = np.arange(0, anos + 1)
        val_capital = [cap_ini + aporte * 12 * y for y in range(anos + 1)]

        data_plot = {"Año": eje_x, "Capital Aportado": val_capital, f"Esperado — {afp_sel}": val_normal}
        if varianza != 0:
            val_opt, _ = simular_cuenta2(cap_ini, aporte, anos, tasa_bruta + varianza, comision_pct)
            val_pes, _ = simular_cuenta2(cap_ini, aporte, anos, tasa_bruta - varianza, comision_pct)
            data_plot[f"Pesimista ({tasa_bruta - varianza:.2f}%)"] = val_pes
            data_plot[f"Optimista ({tasa_bruta + varianza:.2f}%)"] = val_opt
        if not es_ganador:
            data_plot[f"🏆 Mejor opción: {ganador['AFP']}"] = ganador["Trayectoria"]

        df_plot = pd.DataFrame(data_plot)
        df_melt = df_plot.melt(id_vars="Año", var_name="Escenario", value_name="Monto")
        df_melt["Millones"] = df_melt["Monto"] / 1e6

        fig = px.line(df_melt, x="Año", y="Millones", color="Escenario", markers=True,
                      custom_data=["Monto"],
                      title=f"Cuenta 2 — Proyección {afp_sel} · Comisión {comision_pct:.2f}% anual sobre saldo promedio")
        fig.update_layout(template="plotly_white", hovermode="x unified", separators=",.",
                           yaxis_title="Monto Acumulado (Millones $)", xaxis_title="Años de Inversión")
        fig.update_traces(hovertemplate="%{fullData.name}<br><b>$ %{customdata[0]:,.0f}</b><extra></extra>")
        st.plotly_chart(fig, use_container_width=True)

        if es_ganador:
            saldo_sel = fmt_clp(fila_sel['Saldo_Final']).replace('$', r'\$')
            st.success(f"✅ Estás en la mejor opción. Con **{afp_sel}** tu retorno neto (rentabilidad − comisión) "
                       f"es el más alto entre las 7 AFP. Saldo final: **{saldo_sel}**.")
        else:
            saldo_ganador = fmt_clp(ganador['Saldo_Final']).replace('$', r'\$')
            saldo_sel = fmt_clp(fila_sel['Saldo_Final']).replace('$', r'\$')
            diff_fmt = fmt_clp(diff).replace('$', r'\$')
            
            st.warning(f"⚠️ Podría convenirte cambiarte a **{ganador['AFP']}**: termina con "
                       f"**{saldo_ganador}** vs. los **{saldo_sel}** de {afp_sel} "
                       f"— diferencia de **{diff_fmt}**.")

        c1, c2, c3 = st.columns(3)
        c1.metric("Monto final esperado", fmt_clp(val_normal[-1]))
        c2.metric("Comisión total pagada", fmt_clp(fila_sel["Comision_Total"]))
        c3.metric("Rentabilidad bruta usada", f"{tasa_bruta:.2f}%")

        st.caption(
            "Tasa bruta: CAGR Fondo A, Era Moderna (2020-2025). La comisión de Cuenta 2/APV se descuenta "
            "anualmente sobre el saldo promedio del año — por eso el ranking es por saldo final, no por tasa bruta."
        )
else:
    st.info("Completa los datos y presiona **CALCULAR PROYECCIÓN CUENTA 2** para ver la simulación.")
