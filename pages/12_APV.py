import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from core.tema import inyectar_css, encabezado
from core.datos import AFPS_ACTUALES, cargar_comisiones
from core.pension import (
    simular_apv_glide, calcular_impuesto_unico_mensual, fmt_clp,
    TOPE_BONO_PESOS, PCT_BONO_A, TOPE_MENSUAL_B_PESOS, CRECIMIENTO_UF_UTM_DEFAULT,
    INFLACION_SIMPLE_DEFAULT,
)

st.set_page_config(page_title="APV", page_icon="🏛️", layout="wide")
inyectar_css()
encabezado(
    "🏛️ Ahorro Previsional Voluntario (APV) — Régimen A vs. Régimen B",
    "Mecanismo complementario para mejorar o anticipar tu pensión mediante incentivos tributarios y estatales (D.L. 3.500).",
)

df_voluntaria, _, _ = cargar_comisiones()

with st.expander("⚖️ Cuadro comparativo rápido"):
    st.markdown(
        """
| Criterio | Régimen A (Bonificación 15%) | Régimen B (Rebaja Tributaria) |
|---|---|---|
| Incentivo | Premio del 15% del Estado | Descuento directo de impuestos |
| Tope | 6 UTM anuales (~$430.000) | 600 UF anuales / 50 UF mensuales |
| Perfil ideal | Tramos de impuesto < 15% | Tramos de impuesto ≥ 15% |
| Penalización retiro anticipado | Pierdes el bono estatal | Impuestos diferidos + sobretasa 3–7% |
"""
    )

col1, col2 = st.columns(2)
with col1:
    regimen_label = st.radio("Régimen APV", ["Régimen A (bono 15%)", "Régimen B (rebaja tributaria)"], horizontal=True)
    regimen = "A" if regimen_label.startswith("Régimen A") else "B"
    cap_ini = st.number_input("Capital Inicial APV ($)", min_value=0, value=0, step=100_000, key="apv_cap")
    aporte = st.number_input("Aporte Mensual ($)", min_value=0, value=100_000, step=10_000, key="apv_aporte")
    renta_liquida = st.number_input(
        "Renta Líquida Mensual ($) — solo Régimen B", min_value=0, value=0, step=100_000, key="apv_renta",
        disabled=(regimen == "A"),
    )
with col2:
    sexo = st.selectbox("Sexo", ["Hombre", "Mujer"], key="apv_sexo")
    edad = st.number_input("Tu edad", min_value=18, max_value=100, value=35, key="apv_edad")
    afp_sel = st.selectbox("AFP a simular", AFPS_ACTUALES, key="apv_afp")
    varianza = st.slider("Varianza (+/- %)", 0.0, 5.0, 0.0, 0.1, key="apv_var")
    calcular = st.button("CALCULAR PROYECCIÓN APV", type="primary", use_container_width=True)

edad_jub = 65 if sexo == "Hombre" else 60
anos = max(edad_jub - edad, 1)

if regimen == "A":
    aporte_anual = aporte * 12
    tope_aporte_bono = TOPE_BONO_PESOS / PCT_BONO_A
    if aporte_anual > tope_aporte_bono:
        st.caption(
            f"⚠️ Tu aporte anual ({fmt_clp(aporte_anual)}) supera el monto que maximiza el bono estatal "
            f"({fmt_clp(tope_aporte_bono)}). El excedente igual se invierte, pero sin bono adicional."
        )

if calcular:
    filas = []
    for afp in AFPS_ACTUALES:
        try:
            r = simular_apv_glide(sexo, edad, edad_jub, aporte, afp, INFLACION_SIMPLE_DEFAULT, regimen,
                                   df_voluntaria, renta_liquida, cap_ini, CRECIMIENTO_UF_UTM_DEFAULT)
        except Exception:
            continue
        saldo_final = r["saldo_uf"] * 40800.0
        # traj_uf tiene resolución MENSUAL (meses+1 puntos); nos quedamos solo con
        # los cierres de año (cada 12 meses) para que calce con el eje "Año".
        traj_anual = [v * 40800.0 for v in r["traj_uf"][0::12]]
        filas.append({"AFP": afp, "Saldo_Final": saldo_final, "Trayectoria": traj_anual,
                       "Comision_pct": r["com_pct"], "Comision_Total": r["com_total_uf"] * 40800.0,
                       "Bono_Total": r["bono_total_uf"] * 40800.0, "Ahorro_Trib_Anual": r["ahorro_trib_anual"]})
    df_rank = pd.DataFrame(filas).sort_values("Saldo_Final", ascending=False).reset_index(drop=True)

    if df_rank.empty or afp_sel not in df_rank["AFP"].values:
        st.error("No hay datos suficientes para simular esa AFP.")
    else:
        ganador = df_rank.iloc[0]
        fila_sel = df_rank[df_rank["AFP"] == afp_sel].iloc[0]
        es_ganador = afp_sel == ganador["AFP"]
        diff = ganador["Saldo_Final"] - fila_sel["Saldo_Final"]

        eje_x = np.arange(0, anos + 1)
        val_capital = [cap_ini + aporte * 12 * y for y in range(anos + 1)]
        data_plot = {"Año": eje_x, "Capital Aportado": val_capital, f"Esperado — {afp_sel}": fila_sel["Trayectoria"]}
        if not es_ganador:
            data_plot[f"🏆 Mejor opción: {ganador['AFP']}"] = ganador["Trayectoria"]
        df_plot = pd.DataFrame(data_plot)
        df_melt = df_plot.melt(id_vars="Año", var_name="Escenario", value_name="Monto")
        df_melt["Millones"] = df_melt["Monto"] / 1e6

        fig = px.line(df_melt, x="Año", y="Millones", color="Escenario", markers=True, custom_data=["Monto"],
                      title=f"APV Régimen {regimen} — Proyección {afp_sel}")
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
        c1.metric("Saldo final esperado", fmt_clp(fila_sel["Saldo_Final"]))
        c2.metric("Comisión total pagada", fmt_clp(fila_sel["Comision_Total"]))
        if regimen == "A":
            c3.metric("Bono estatal total (reinvertido)", fmt_clp(fila_sel["Bono_Total"]))
            st.caption(
                "El bono estatal se suma al saldo cada año y sigue rentando (interés compuesto sobre el bono). "
                "El bono es igual para todas las AFP; la diferencia la marca la rentabilidad neta de comisión."
            )
        else:
            c3.metric("Devolución tributaria anual estimada", fmt_clp(fila_sel["Ahorro_Trib_Anual"]))
            st.caption(
                "La devolución tributaria va a tu cuenta bancaria (Operación Renta), no al fondo — no se suma "
                "al capital invertido. Es igual para todas las AFP; el ranking compara cuánto crece el fondo."
            )
else:
    st.info("Completa los datos y presiona **CALCULAR PROYECCIÓN APV** para ver la simulación.")
