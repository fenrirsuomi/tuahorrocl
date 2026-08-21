import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from core.tema import inyectar_css, encabezado
from core.calculos import (
    fmt_clp, fondo_generacional_por_edad, tasa_fondo, cagr_por_fondo_y_afp,
    promedio_por_fondo, aporte_empleador_ci_pct, ANIO_ACTUAL, INICIO_ERA_MODERNA,
)
from core.datos import AFPS_ACTUALES, cargar_comisiones, tope_imponible_mensual

st.set_page_config(page_title="Interés Compuesto", page_icon="🧮", layout="wide")
inyectar_css()
encabezado(
    "🧮 Calculadora de Interés Compuesto — Ahorro Obligatorio",
    "Proyección con Simulacion Fondos Generacionales (Fondo A→E según años para jubilar) + aporte adicional del "
    "empleador (Ley 21.735, rampa a 6% en 2033).",
)

_, df_obligatorio, _ = cargar_comisiones()
TOPE_IMPONIBLE_MENSUAL = tope_imponible_mensual()
TASA_APORTE_OBLIGATORIO = 0.10

CAGR_TABLA = cagr_por_fondo_y_afp(INICIO_ERA_MODERNA)
CAGR_PROMEDIO = promedio_por_fondo()


def calcular_anos_restantes(edad, sexo):
    edad_jub = 65 if sexo == "Hombre" else 60
    return max(edad_jub - edad, 1), edad_jub


col1, col2 = st.columns(2)
with col1:
    cap_ini = st.number_input("Capital Inicial ($)", min_value=0, value=0, step=100_000)
    sueldo_bruto = st.number_input("Sueldo Bruto Mensual ($)", min_value=0, value=1_000_000, step=50_000)
    sexo = st.selectbox("Sexo", ["Hombre", "Mujer"])
    edad = st.number_input("Tu edad", min_value=18, max_value=100, value=35)
with col2:
    afp_sel = st.selectbox("AFP a simular", AFPS_ACTUALES, index=0)
    varianza = st.slider("Varianza optimista/pesimista (+/- %)", 0.0, 5.0, 0.0, 0.1)
    calcular = st.button("CALCULAR PROYECCIÓN", type="primary", use_container_width=True)

if calcular:
    sueldo_imponible = min(sueldo_bruto, TOPE_IMPONIBLE_MENSUAL)
    supera_tope = sueldo_bruto > TOPE_IMPONIBLE_MENSUAL
    excedente = max(0, sueldo_bruto - TOPE_IMPONIBLE_MENSUAL)
    aporte_trabajador = sueldo_imponible * TASA_APORTE_OBLIGATORIO
    anos, edad_jubilacion = calcular_anos_restantes(edad, sexo)

    comision_row = df_obligatorio.loc[df_obligatorio["AFP_CODE"] == afp_sel, "Comisión mensual (%)"]
    comision_pct = comision_row.values[0] if len(comision_row) else 0.0

    def tasa_mensual(t_anual):
        return (1 + t_anual / 100) ** (1 / 12) - 1 if t_anual != 0 else 0

    def simular(afp, ajuste_var=0.0):
        meses_totales = anos * 12
        saldo = cap_ini
        aporte_emp_acum = 0.0
        aporte_trab_acum = 0.0
        trayectoria = []
        for m in range(1, meses_totales + 1):
            edad_actual = edad + (m - 1) // 12
            fondo = fondo_generacional_por_edad(edad_actual, edad_jubilacion)
            tasa_anual_pct = tasa_fondo(afp, fondo, CAGR_TABLA, CAGR_PROMEDIO, ajuste_var)
            tm = tasa_mensual(tasa_anual_pct)
            anio_cal = ANIO_ACTUAL + (m - 1) // 12
            aporte_emp_mensual = sueldo_imponible * (aporte_empleador_ci_pct(anio_cal) / 100)
            saldo = saldo * (1 + tm) + aporte_trabajador + aporte_emp_mensual
            aporte_emp_acum += aporte_emp_mensual
            aporte_trab_acum += aporte_trabajador
            if m % 12 == 0:
                trayectoria.append({"anio": m // 12, "saldo": saldo, "fondo": fondo,
                                     "aporte_emp_acum": aporte_emp_acum, "aporte_trab_acum": aporte_trab_acum})
        return saldo, trayectoria

    vf_sel, traj_normal = simular(afp_sel, 0.0)
    _, traj_opt = simular(afp_sel, varianza)
    _, traj_pes = simular(afp_sel, -varianza)

    resultados_por_afp = {a: simular(a, 0.0)[0] for a in AFPS_ACTUALES}
    afp_ganadora = max(resultados_por_afp, key=resultados_por_afp.get)
    es_la_mejor = afp_sel == afp_ganadora
    diferencia = resultados_por_afp[afp_ganadora] - vf_sel

    eje_x = np.arange(0, anos + 1)
    val_capital = [cap_ini] + [cap_ini + r["aporte_trab_acum"] + r["aporte_emp_acum"] for r in traj_normal]
    val_normal = [cap_ini] + [r["saldo"] for r in traj_normal]
    val_opt = [cap_ini] + [r["saldo"] for r in traj_opt]
    val_pes = [cap_ini] + [r["saldo"] for r in traj_pes]

    df_plot = pd.DataFrame({
        "Año": eje_x,
        "Capital Aportado (Trabajador + Empleador)": val_capital,
        f"Pesimista (-{varianza:.1f}%)": val_pes,
        f"Esperado — {afp_sel}": val_normal,
        f"Optimista (+{varianza:.1f}%)": val_opt,
    })
    df_melt = df_plot.melt(id_vars="Año", var_name="Escenario", value_name="Monto")
    df_melt["Millones"] = df_melt["Monto"] / 1e6

    colores = {
        "Capital Aportado (Trabajador + Empleador)": "#7f7f7f",
        f"Pesimista (-{varianza:.1f}%)": "#d62728",
        f"Esperado — {afp_sel}": "#1f77b4",
        f"Optimista (+{varianza:.1f}%)": "#2ca02c",
    }
    fig = px.line(df_melt, x="Año", y="Millones", color="Escenario", markers=True,
                  color_discrete_map=colores, custom_data=["Monto"],
                  title=f"Proyección {afp_sel} — Simulación Generacional A→E + Aporte Empleador")
    fig.update_layout(template="plotly_white", hovermode="x unified", separators=",.",
                       yaxis_title="Monto Acumulado (Millones $)", xaxis_title="Años de Inversión")
    fig.update_traces(hovertemplate="%{fullData.name}<br><b>$ %{customdata[0]:,.0f}</b><extra></extra>",
                       line=dict(width=3))
    st.plotly_chart(fig, use_container_width=True)

    if es_la_mejor:
        st.success(f"✅ **{afp_sel}** es la mejor opción entre las 7 AFP para este ejercicio. "
                   f"Saldo final proyectado: **{fmt_clp(vf_sel).replace('$', r'\$')}**.")
    else:
        monto_ganadora = fmt_clp(resultados_por_afp[afp_ganadora]).replace('$', r'\$')
        monto_sel = fmt_clp(vf_sel).replace('$', r'\$')
        monto_dif = fmt_clp(diferencia).replace('$', r'\$')
        
        st.warning(f"⚠️ Con la misma simulación, **{afp_ganadora}** termina con **{monto_ganadora}** "
                   f"vs los **{monto_sel}** de {afp_sel} — una diferencia de **{monto_dif}**.")

    if supera_tope:
        st.caption(
            f"⚠️ Tu sueldo bruto supera el tope imponible (90 UF = {fmt_clp(TOPE_IMPONIBLE_MENSUAL)}). "
            f"El aporte se calcula sobre {fmt_clp(sueldo_imponible)}; el excedente ({fmt_clp(excedente)}) "
            "no cotiza adicional."
        )
    st.caption(f"Comisión Ahorro Obligatorio {afp_sel}: {comision_pct * 100:.2f}% del sueldo bruto, por mes.")
else:
    st.info("Completa los datos y presiona **CALCULAR PROYECCIÓN** para ver la simulación.")
