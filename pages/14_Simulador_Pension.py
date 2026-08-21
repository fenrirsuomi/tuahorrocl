import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.tema import inyectar_css, encabezado
from core.datos import AFPS_ACTUALES, cargar_comisiones, tabla_mortalidad_disponible

st.set_page_config(page_title="Simulador de Pensión", page_icon="👴", layout="wide")
inyectar_css()
encabezado(
    "👴 Simulador de Pensión",
    "Obligatorio + Aporte Empleador (Ley 21.735) + APV + PGU + BAC + CEV — proyección con Glidepath Generacional.",
)

with st.expander("ℹ️ ¿Qué significa cada sigla? (APV, PGU, BAC, CEV)"):
    st.markdown("""
    * **APV (Ahorro Previsional Voluntario):** Ahorro adicional al 10% obligatorio, con beneficios fiscales (Régimen A o B).
    * **PGU (Pensión Garantizada Universal):** Aporte del Estado independiente de los ahorros individuales (desde los 65 años).
    * **BAC (Beneficio por Años Cotizados):** Componente solidario de la reforma que premia la densidad de cotizaciones continuas.
    * **CEV (Compensación por Expectativa de Vida):** Bono compensatorio dirigido a mujeres para equilibrar el impacto actuarial de su mayor longevidad.
    """)

if not tabla_mortalidad_disponible():
    st.error(
        "Esta página necesita el archivo **`data/articles-99359_recurso_1.xlsx`** (tablas de mortalidad "
        "RV-2020/CB-2020, hojas `Vejez-Hombres` y `Vejez-Mujeres`) para calcular el factor actuarial (CNU) "
        "que convierte tu saldo en una pensión mensual."
    )
    st.stop()

from core.pension import (  # noqa: E402  (import diferido: requiere el archivo de mortalidad)
    simular_pension, calcular_pension_liquida, valor_nominal_futuro_uf, fmt_clp,
    UF_2026, EDAD_PGU, CRECIMIENTO_SUELDO_PCT, CRECIMIENTO_UF_UTM_DEFAULT, INFLACION_SIMPLE_DEFAULT,
    ANIOS_COT_SIMPLE_DEFAULT, ANIO_ACTUAL, CEV_MIN_UF,
)

df_voluntaria, _, _ = cargar_comisiones()

modo = st.radio("Modo", ["Simple", "Avanzado"], horizontal=True)

col1, col2, col3 = st.columns(3)
with col1:
    sexo = st.selectbox("Sexo", ["Hombre", "Mujer"])
    edad = st.number_input("Tu edad", min_value=18, max_value=99, value=35)
    edad_jub = st.selectbox("Edad de jubilación", list(range(60, 76)), index=5)
with col2:
    sueldo = st.number_input("Sueldo imponible ($/mes)", min_value=0, value=1_000_000, step=50_000)
    cap_ini = st.number_input("Saldo actual obligatorio ($)", min_value=0, value=35_500_000, step=500_000)
    afp_sel = st.selectbox("AFP", AFPS_ACTUALES)
with col3:
    if modo == "Avanzado":
        anios_cot = st.number_input("Años cotizados (para BAC)", min_value=0, max_value=70, value=30)
        inflacion = st.number_input("Inflación anual supuesta (%)", value=INFLACION_SIMPLE_DEFAULT, step=0.1)
        crecimiento_ufutm = st.number_input("Crecimiento histórico UF/UTM/PGU (%)", value=CRECIMIENTO_UF_UTM_DEFAULT, step=0.1)
        incluir_emp = st.selectbox("Incluir aporte empleador (reforma)", ["Sí", "No"]) == "Sí"
    else:
        anios_cot = ANIOS_COT_SIMPLE_DEFAULT
        inflacion = INFLACION_SIMPLE_DEFAULT
        crecimiento_ufutm = CRECIMIENTO_UF_UTM_DEFAULT
        incluir_emp = True
        st.info(
            f"ℹ️ Modo simple: inflación {INFLACION_SIMPLE_DEFAULT:.1f}%, {ANIOS_COT_SIMPLE_DEFAULT} años "
            "cotizados, incluye aporte del empleador, sin APV."
        )

tiene_apv = False
regimen_apv, aporte_apv, saldo_apv_ini, renta_liq = "A", 0, 0, 0
if modo == "Avanzado":
    st.markdown("**APV (opcional)**")
    ac1, ac2, ac3, ac4 = st.columns(4)
    with ac1:
        tiene_apv = st.selectbox("¿Tienes APV?", ["No", "Sí"]) == "Sí"
    with ac2:
        regimen_apv_label = st.selectbox("Régimen APV", ["Régimen A (bono 15%)", "Régimen B (rebaja tributaria)"],
                                          disabled=not tiene_apv)
        regimen_apv = "A" if regimen_apv_label.startswith("Régimen A") else "B"
    with ac3:
        aporte_apv = st.number_input("Aporte APV mensual ($)", min_value=0, value=0, step=10_000, disabled=not tiene_apv)
        saldo_apv_ini = st.number_input("Saldo APV actual ($)", min_value=0, value=0, step=100_000, disabled=not tiene_apv)
    with ac4:
        renta_liq = st.number_input("Renta líquida ($, solo Rég. B)", min_value=0, value=0, step=100_000,
                                     disabled=not (tiene_apv and regimen_apv == "B"))

calcular = st.button("CALCULAR MI PENSIÓN", type="primary", use_container_width=True)

if not calcular:
    st.info("Completa los datos y presiona **CALCULAR MI PENSIÓN** para ver la proyección.")
    st.stop()

if edad >= edad_jub:
    st.error(f"⚠️ Con {edad} años ya alcanzaste la edad de jubilación considerada ({edad_jub}). "
             "Ingresa una edad menor o una edad de jubilación mayor.")
    st.stop()

r = simular_pension(sexo, edad, anios_cot, sueldo, afp_sel, inflacion, edad_jub, cap_ini,
                     incluir_emp, tiene_apv, regimen_apv, aporte_apv, saldo_apv_ini, renta_liq,
                     crecimiento_ufutm, df_voluntaria)

reemplazo = 100 * r["pension_autofin"] / sueldo if sueldo else 0
reemplazo_total = 100 * r["total_65"] / sueldo if sueldo else 0
hay_apv = r["apv"] is not None
anos_x = r["anos"]
liq = calcular_pension_liquida(r["pension_autofin"], r["pgu"], r["bac"], r["cev"], r["factor_pgu"])
anio_jubilacion = ANIO_ACTUAL + anos_x
pgu_nominal = valor_nominal_futuro_uf(r["pgu"], anos_x, crecimiento_ufutm)
bac_nominal = valor_nominal_futuro_uf(r["bac"], anos_x, crecimiento_ufutm)
cev_min_pesos = CEV_MIN_UF * r["factor_pgu"] * UF_2026
cev_en_piso = (sexo == "Mujer") and abs(r["cev"] - cev_min_pesos) < 1
cev_nominal = valor_nominal_futuro_uf(r["cev"], anos_x, crecimiento_ufutm) if sexo == "Mujer" else 0

st.divider()

# ==============================================================================
# 1. TABLA RESUMEN — justo debajo del simulador
# ==============================================================================
st.markdown(f"##### Modo {modo} · {sexo} · jubila a los **{r['edad_ret']}** · {r['anos']} años acumulando · "
            f"{r['anios_cot']} años cotizados (BAC) · AFP {afp_sel}")

tabla_md = "| | |\n|---|---:|\n"
tabla_md += f"| Saldo obligatorio al jubilar | **{fmt_clp(r['saldo_ob'])}** |\n"
if incluir_emp:
    tabla_md += f"| ↳ incluye aporte empleador acumulado | {fmt_clp(r['aporte_emp_total'])} |\n"
if hay_apv:
    tabla_md += f"| Saldo APV al jubilar (Rég. {r['regimen_apv']}) | **{fmt_clp(r['saldo_apv'])}** |\n"
tabla_md += f"| CNU (factor actuarial mensual) | {r['cnu']:.1f} |\n"
tabla_md += f"| **Pensión obligatoria** | **{fmt_clp(r['pension_ob'])}** |\n"
if hay_apv:
    tabla_md += f"| + Pensión financiada por APV | + {fmt_clp(r['pension_apv'])} |\n"
tabla_md += f"| + PGU | + {fmt_clp(r['pgu'])} |\n"
tabla_md += f"| + BAC (años cotizados) | + {fmt_clp(r['bac'])} |\n"
if sexo == "Mujer":
    tabla_md += f"| + CEV (expectativa de vida) | + {fmt_clp(r['cev'])} |\n"
tabla_md += f"| **Pensión total ({r['edad_ret']}+)** | **{fmt_clp(r['total_65'])}** |\n"
st.markdown(tabla_md)

c1, c2 = st.columns(2)
with c1:
    st.markdown(
        f"""<div style="border-radius:8px; padding:14px 18px; background-color:rgba(128,128,128,0.10);
                    text-align:center;">
            <div style="font-size:12px; color:#888;">PENSIÓN BRUTA (inicial)</div>
            <div style="font-size:24px; font-weight:700;">{fmt_clp(liq['bruto'])}</div>
        </div>""",
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        f"""<div style="border-radius:8px; padding:14px 18px; background-color:rgba(44,160,44,0.15);
                    border:1px solid #2ca02c; text-align:center;">
            <div style="font-size:12px; color:#1a6e1a;">PENSIÓN LÍQUIDA estimada</div>
            <div style="font-size:24px; font-weight:700; color:#1a6e1a;">{fmt_clp(liq['liquido'])}</div>
            <div style="font-size:11px; color:#1a6e1a;">poder de compra en pesos de hoy</div>
        </div>""",
        unsafe_allow_html=True,
    )

salud_txt = "(exento, recibe PGU)" if liq["recibe_pgu"] else fmt_clp(-liq["salud"])
impuesto_txt = "$0 (tramo exento)" if liq["impuesto"] == 0 else fmt_clp(-liq["impuesto"])
st.caption(f"Descuentos: salud 7% {salud_txt} · impuesto {impuesto_txt}")
st.caption(f"Tasa de reemplazo: **{reemplazo:.0f}%** autofinanciada · **{reemplazo_total:.0f}%** con todos los "
           "beneficios (sobre pensión bruta).")

if abs(r["factor_pgu"] - 1) > 0.005:
    direccion = "más altos" if r["factor_pgu"] > 1 else "más bajos"
    st.caption(f"PGU, BAC, CEV y el tope del bono APV se reajustaron con un factor de {r['factor_pgu']:.2f}x "
               f"(UF/UTM histórico {crecimiento_ufutm:.1f}% vs. tu inflación supuesta {inflacion:.1f}%), "
               f"por eso quedan {direccion} que hoy.")
if r["edad_ret"] < EDAD_PGU:
    st.warning(f"Entre los {r['edad_ret']} y los 64 recibes solo la pensión autofinanciada "
               f"({fmt_clp(r['pension_autofin'])}). PGU, BAC y CEV se suman desde los 65.")

st.divider()

# ==============================================================================
# 2. GRÁFICOS — pie (izquierda, título debajo, sin leyenda) + acumulación (derecha, con puntos por año)
# ==============================================================================
col_pie, col_acum = st.columns(2)

with col_pie:
    nombres, valores, colores = ["Pensión obligatoria"], [r["pension_ob"]], ["#1f77b4"]
    if hay_apv:
        nombres.append("Pensión APV"); valores.append(r["pension_apv"]); colores.append("#9467bd")
    nombres += ["PGU", "BAC (años cotizados)"]
    valores += [r["pgu"], r["bac"]]
    colores += ["#2ca02c", "#ff7f0e"]
    if sexo == "Mujer":
        nombres.append("CEV (expectativa de vida)"); valores.append(r["cev"]); colores.append("#d62728")

    fig_comp = go.Figure(data=[go.Pie(
        labels=nombres, values=valores, marker=dict(colors=colores),
        textinfo="label+percent", hovertemplate="%{label}<br><b>$ %{value:,.0f}</b><extra></extra>",
        hole=0.35,
    )])
    fig_comp.update_layout(template="plotly_white", height=420, showlegend=False,
                            margin=dict(t=10, b=10, l=10, r=10))
    st.plotly_chart(fig_comp, use_container_width=True)
    st.markdown(
        f"<div style='text-align:center; font-weight:600;'>Composición de tu pensión mensual "
        f"(desde los {r['edad_ret']})</div>",
        unsafe_allow_html=True,
    )

with col_acum:
    anos_eje = np.arange(0, r["meses"] + 1) / 12
    idx = np.arange(0, len(anos_eje), 12)
    edades_x = edad + anos_eje[idx]
    if hay_apv:
        df_area = pd.DataFrame({
            "Edad": np.concatenate([edades_x, edades_x]),
            "Saldo": np.concatenate([np.array(r["traj_ob"])[idx] * UF_2026 / 1e6,
                                      np.array(r["apv"]["traj_uf"])[idx] * UF_2026 / 1e6]),
            "Cuenta": ["Obligatorio"] * len(idx) + ["APV"] * len(idx),
        })
        fig_acum = px.area(df_area, x="Edad", y="Saldo", color="Cuenta",
                            color_discrete_map={"Obligatorio": "#1f77b4", "APV": "#9467bd"},
                            labels={"Saldo": "Saldo (millones $ hoy)"})
    else:
        fig_acum = px.area(x=edades_x, y=np.array(r["traj_ob"])[idx] * UF_2026 / 1e6,
                            labels={"x": "Edad", "y": "Saldo (millones $ hoy)"})
        fig_acum.update_traces(fillcolor="rgba(31,119,180,0.15)")
    # Puntos marcando cada año en la escala
    fig_acum.update_traces(mode="lines+markers", line=dict(width=3), marker=dict(size=6))
    emp_txt = " · aporte empleador" if incluir_emp else ""
    fig_acum.update_layout(
        template="plotly_white", separators=",.", yaxis_ticksuffix=" M", height=420,
        margin=dict(t=40, b=10, l=10, r=10),
        title=dict(text=f"Acumulación — {afp_sel}<br><sup>Glidepath {r['tramos_str']}{emp_txt}</sup>", font=dict(size=13)),
    )
    st.plotly_chart(fig_acum, use_container_width=True)

if hay_apv:
    detalle = (f"bono estatal reinvertido {fmt_clp(r['apv']['bono_total_uf'] * UF_2026)}"
               if r["regimen_apv"] == "A"
               else f"rebaja tributaria {fmt_clp(r['apv']['ahorro_trib_anual'])}/año a tu bolsillo (no al fondo)")
    st.caption(f"APV comisión {r['apv']['com_pct']:.2f}% anual sobre saldo promedio · {detalle}.")

if sexo == "Mujer" and cev_en_piso:
    st.caption("↳ CEV en el piso legal (0,25 UF): tu pensión autofinanciada supera el techo de 18 UF, "
               "la brecha compensada da 0 y solo aplica el mínimo garantizado.")

st.caption(
    "**Supuestos:** afiliado sin beneficiarios, densidad 100%, montos en pesos de hoy (términos reales). "
    f"El sueldo imponible se reajusta {CRECIMIENTO_SUELDO_PCT:.0f}% anual. El aporte del empleador se "
    "aproxima con la rampa legal (0,1% hasta 2027, 6% en 2033). El Fondo (A-E) se asigna con el Glidepath "
    "Generacional según años restantes para jubilar. Estimación referencial, no reemplaza un cálculo "
    "oficial de tu AFP."
)
