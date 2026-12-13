import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.calculos import fmt_clp, fmt_pct, instituciones_apv, opciones_fondo_apv, inflacion_2021_2025
from core.datos import AFPS_ACTUALES, ANIO_ACTUAL, tabla_mortalidad_disponible
from core.tema import (CONTEXTO, ORO, TINTA, TINTA2, PINO, encabezado, mostrar, monto, cifra, veredicto,
                       pie_de_pagina, esc)

encabezado(
    "Calcula tu pensión",
    "Aquí se junta todo: tu ahorro obligatorio, el nuevo aporte del empleador, tu APV si tienes y los beneficios "
    "del Estado, para llegar a una pensión mensual en pesos de hoy.",
)

if not tabla_mortalidad_disponible():
    veredicto("Falta el archivo data/articles-99359_recurso_1.xlsx (tablas de mortalidad 2020, hojas Vejez-Hombres "
              "y Vejez-Mujeres). Agrégalo al repositorio para activar esta calculadora.", "error")
    st.stop()

from core.pension import (  # noqa: E402  (requiere el archivo de mortalidad)
    simular_pension, calcular_pension_liquida, comparar_afp_obligatorio, valor_nominal_futuro_uf,
    inflacion_default, ANIOS_COT_SIMPLE_DEFAULT, CRECIMIENTO_SUELDO_PCT, EDAD_PGU, CEV_MIN_UF, UF_2026,
)

INFL = inflacion_default()

with st.expander("Cómo se calcula una pensión"):
    st.html("""
<table class="desglose" style="max-width:860px">
<tr><td style="width:22%"><b>Acumular</b></td><td style="text-align:left;white-space:normal">Mes a mes: 10% del sueldo más el aporte del empleador (0,1% hoy, sube hasta 6% en 2033), sueldo +3% al año con tope de 90 UF, y la rentabilidad real del fondo que te toca según tu edad: A cuando faltan más de 20 años, luego B, C, D y E en los últimos 5.</td></tr>
<tr><td><b>Saldo a pensión</b></td><td style="text-align:left;white-space:normal">El saldo se divide por el CNU (capital necesario unitario): cuántas UF se necesitan hoy para pagar 1 UF al mes de por vida, según las tablas de mortalidad 2020 y una tasa técnica de 3,45%.</td></tr>
<tr><td><b>Beneficios del Estado</b></td><td style="text-align:left;white-space:normal">PGU (completa si tu pensión es baja y decrece hasta 0), BAC (0,1 UF por año cotizado, tope 2,5 UF) y CEV para mujeres, que compensa su mayor expectativa de vida.</td></tr>
<tr><td><b>Líquido</b></td><td style="text-align:left;white-space:normal">Se descuenta 7% de salud (exento si recibes PGU) e impuesto único.</td></tr>
</table>""")
    st.caption("Todo se calcula en UF, así que los montos quedan en poder de compra de hoy.")

modo = st.segmented_control("Modo", ["Simple", "Avanzado"], default="Simple", key="p_modo") or "Simple"

c1, c2, c3 = st.columns(3, gap="medium")
with c1:
    sexo = st.radio("Sexo", ["Hombre", "Mujer"], horizontal=True, key="p_sexo")
    edad = st.number_input("Tu edad", 18, 74, 36, key="p_edad")
    edad_jub = st.selectbox("Edad de jubilación", list(range(60, 76)), index=5, key="p_jub")
with c2:
    sueldo = monto("Sueldo imponible ($ al mes)", 2_040_000, key="p_sueldo")
    cap = monto("Saldo actual en tu cuenta obligatoria ($)", 35_500_000, key="p_cap")
    afp = st.selectbox("Tu AFP", AFPS_ACTUALES, index=AFPS_ACTUALES.index("MODELO"), key="p_afp")
with c3:
    if modo == "Avanzado":
        anios_cot = st.number_input("Años cotizados al jubilar", 0, 70, 30, key="p_cot",
                                    help="Solo afecta el BAC: mínimo 20 años hombres y 10 mujeres.")
        inflacion = st.number_input("Inflación anual supuesta (%)", 0.0, 20.0, INFL, 0.1, key="p_infl")
        crec = st.number_input("Crecimiento anual de UF/UTM/PGU (%)", 0.0, 20.0, INFL, 0.1, key="p_crec")
        incluir_emp = st.toggle("Incluir aporte del empleador (reforma)", True, key="p_emp")
    else:
        anios_cot, inflacion, crec, incluir_emp = ANIOS_COT_SIMPLE_DEFAULT, INFL, INFL, True
        st.html(f'<p class="cifra-nota" style="margin-top:1.8rem">El modo simple supone inflación de '
                f'{fmt_pct(INFL)} anual (la UF 2020–2025), {ANIOS_COT_SIMPLE_DEFAULT} años cotizados, aporte del '
                "empleador y sin APV. Cambia a Avanzado para ajustar todo.</p>")

tiene_apv, apv_kw = False, {}
if modo == "Avanzado":
    tiene_apv = st.toggle("Tengo APV", False, key="p_apv")
    if tiene_apv:
        a1, a2, a3 = st.columns(3, gap="medium")
        with a1:
            inst = st.selectbox("Administradora del APV", instituciones_apv(),
                                index=AFPS_ACTUALES.index("MODELO"), key="p_inst")
            opciones = opciones_fondo_apv(inst)
            fondo_apv = st.selectbox("Fondo del APV", [v for _, v in opciones], key=f"p_fapv_{inst}",
                                     format_func=dict((v, e) for e, v in opciones).get)
        with a2:
            regimen = st.radio("Régimen", ["A", "B"], horizontal=True, key="p_reg",
                               format_func=lambda r: "A: bono 15%" if r == "A" else "B: rebaja tributaria")
            aporte_apv = monto("Aporte APV mensual ($)", 100_000, key="p_aporte_apv")
        with a3:
            saldo_apv = monto("Saldo APV actual ($)", 0, key="p_saldo_apv")
            renta = monto("Renta líquida mensual ($)", 0, key="p_renta", disabled=regimen == "A",
                          help="Solo Régimen B, para calcular la rebaja de impuesto.")
        apv_kw = dict(regimen_apv=regimen, aporte_apv=aporte_apv, cap_apv_ini=saldo_apv, renta_liquida=renta,
                      institucion_apv=inst, fondo_apv=fondo_apv)
        st.caption(f"APV comparable entre administradoras: fondo fijo y rentabilidad real 2021–2025 para todas "
                   f"(UF {fmt_pct(inflacion_2021_2025())} anual). Tu inflación supuesta no afecta al APV.")

if edad >= edad_jub:
    veredicto(f"Con {edad} años ya alcanzaste la edad de jubilación elegida ({edad_jub}). Ingresa una edad menor o "
              "una edad de jubilación mayor.", "error")
    st.stop()

p = dict(sexo=sexo, edad=int(edad), anios_cotizados=int(anios_cot), sueldo_imponible=sueldo, afp=afp,
         inflacion=inflacion, edad_jubilacion=int(edad_jub), cap_ini_pesos=cap, incluir_aporte_empleador=incluir_emp,
         tiene_apv=tiene_apv, crecimiento_uf_utm=crec, **apv_kw)
r = simular_pension(**p)
liq = calcular_pension_liquida(r["pension_autofin"], r["pgu"], r["bac"], r["cev"], r["factor"])
hay_apv = r["apv"] is not None
anio_jub = ANIO_ACTUAL + r["anos"]
nominal = lambda m: fmt_clp(valor_nominal_futuro_uf(m, r["anos"], crec))

st.header("Tu resultado", anchor=False)
izq, der = st.columns([2, 3], gap="large")
with izq:
    cifra(f"Pensión líquida estimada desde los {edad_jub}", fmt_clp(liq["liquido"]),
          "en pesos de hoy, ya descontada la inflación", liquida=True)
    cifra("Pensión bruta", fmt_clp(liq["bruto"]),
          f"salud: {'exento, recibes PGU' if liq['recibe_pgu'] else fmt_clp(liq['salud'])}; impuesto: "
          f"{'$ 0, tramo exento' if liq['impuesto'] == 0 else fmt_clp(liq['impuesto'])}")
    reemplazo = 100 * r["pension_autofin"] / sueldo if sueldo else 0
    reemplazo_total = 100 * r["total"] / sueldo if sueldo else 0
    cifra("Tasa de reemplazo", f"{reemplazo_total:.0f}%",
          f"{reemplazo:.0f}% solo con tu ahorro; {reemplazo_total:.0f}% con los beneficios del Estado")

with der:
    def fila(etq, val, clase=""):
        return f'<tr class="{clase}"><td>{etq}</td><td>{val}</td></tr>'

    filas = [fila("Saldo obligatorio al jubilar", fmt_clp(r["saldo_ob"]))]
    if incluir_emp:
        filas.append(fila(f"incluye {fmt_clp(r['aporte_emp_total'])} de aporte del empleador", "", "sub"))
    filas.append(fila(f"Fondos por los que pasa: {r['tramos_txt']}", "", "sub"))
    if hay_apv:
        filas.append(fila(f"Saldo APV al jubilar ({esc(r['apv']['institucion'])}, régimen {r['regimen_apv']})",
                          fmt_clp(r["saldo_apv"])))
        filas.append(fila(f"{esc(r['apv']['fondo_desc'])}, {fmt_pct(r['apv']['real_anual'])} real anual 2021–2025",
                          "", "sub"))
    filas.append(fila("CNU (factor actuarial)", f"{r['cnu']:.1f}".replace(".", ",")))
    filas.append(fila("Pensión de tu cuenta obligatoria", fmt_clp(r["pension_ob"])))
    if hay_apv:
        filas.append(fila("Pensión financiada con tu APV", "+ " + fmt_clp(r["pension_apv"])))
    filas.append(fila("PGU", "+ " + fmt_clp(r["pgu"])))
    if r["pgu"] > 0:
        filas.append(fila(f"en pesos de {anio_jub}: {nominal(r['pgu'])}", "", "sub"))
    filas.append(fila("BAC, por años cotizados", "+ " + fmt_clp(r["bac"])))
    if sexo == "Mujer":
        filas.append(fila("CEV, por expectativa de vida", "+ " + fmt_clp(r["cev"])))
        if abs(r["cev"] - CEV_MIN_UF * r["factor"] * UF_2026) < 1:
            filas.append(fila("en el piso legal de 0,25 UF: tu pensión supera el techo de 18 UF", "", "sub"))
    filas.append(fila(f"Pensión bruta total ({edad_jub}+)", fmt_clp(r["total"]), "total"))
    st.html(f'<table class="desglose">{"".join(filas)}</table>')

if hay_apv:
    det = (f"bono estatal reinvertido {fmt_clp(r['apv']['bono_total_uf'] * UF_2026)}" if r["regimen_apv"] == "A"
           else f"rebaja de impuesto {fmt_clp(r['apv']['ahorro_trib_anual'])} al año, a tu bolsillo")
    st.caption(f"APV: {det}.")
if abs(r["factor"] - 1) > 0.005:
    st.caption(f"PGU, BAC, CEV y el tope del bono APV se reajustaron por {r['factor']:.2f}".replace(".", ",") +
               f" (UF/UTM crece {fmt_pct(crec)} y tu inflación supuesta es {fmt_pct(inflacion)}).")
if edad_jub < EDAD_PGU:
    veredicto(f"Entre los {edad_jub} y los 64 recibes solo la pensión de tu ahorro "
              f"({fmt_clp(r['pension_autofin'])}). PGU, BAC y CEV se suman desde los 65.", "alerta")

# --- Gráficos ---
g1, g2 = st.columns(2, gap="large")
with g1:
    partes = [("Tu cuenta obligatoria", r["pension_ob"], TINTA)]
    if hay_apv:
        partes.append(("Tu APV", r["pension_apv"], "#6a4ce2"))
    partes += [("PGU", r["pgu"], PINO), ("BAC", r["bac"], ORO)]
    if sexo == "Mujer":
        partes.append(("CEV", r["cev"], "#f47230"))
    partes = [x for x in partes if x[1] > 0]
    fig = go.Figure(go.Pie(labels=[x[0] for x in partes], values=[x[1] for x in partes], hole=0.55, sort=False,
                           marker=dict(colors=[x[2] for x in partes], line=dict(color="#F3F5F0", width=2)),
                           textinfo="label+percent", textposition="outside",
                           hovertemplate="%{label}: <b>$ %{value:,.0f}</b><extra></extra>"))
    fig.update_layout(showlegend=False, height=380, margin=dict(t=30, b=30, l=30, r=30))
    mostrar(fig)
    st.html(f'<p class="cifra-nota" style="text-align:center">De dónde sale tu pensión bruta mensual</p>')
with g2:
    idx = np.arange(0, r["meses"] + 1, 12)
    edades = edad + idx / 12
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=edades, y=np.array(r["traj_ob"])[idx] * UF_2026 / 1e6, name="Obligatorio",
                             stackgroup="s", line=dict(color=TINTA, width=2), mode="lines+markers",
                             marker=dict(size=5), fillcolor="rgba(20,48,42,0.12)"))
    if hay_apv:
        fig.add_trace(go.Scatter(x=edades, y=np.array(r["apv"]["traj_uf"])[idx] * UF_2026 / 1e6, name="APV",
                                 stackgroup="s", line=dict(color="#6a4ce2", width=2), mode="lines+markers",
                                 marker=dict(size=5), fillcolor="rgba(106,76,226,0.15)"))
    fig.update_traces(hovertemplate="%{fullData.name}: $ %{y:,.1f} M<extra></extra>")
    fig.update_layout(hovermode="x unified", height=380, showlegend=hay_apv)
    fig.update_xaxes(title_text="Edad")
    fig.update_yaxes(ticksuffix=" M", title_text="Saldo (millones de pesos de hoy)")
    mostrar(fig)

# --- Las 7 AFP ---
st.subheader("Tu AFP frente a las otras 6", anchor=False)
cmp = comparar_afp_obligatorio(p)
mejor = cmp.iloc[0]
tuya = cmp.set_index("AFP").loc[afp]
if mejor["AFP"] == afp:
    veredicto(f"<b>{afp} es la AFP con mayor saldo proyectado</b> para tu perfil. Comisión: "
              f"{fmt_clp(tuya['Comision_mes'])} al mes.")
else:
    veredicto(f"<b>Con {mejor['AFP']} llegarías a {fmt_clp(mejor['Saldo'])}</b>, contra {fmt_clp(tuya['Saldo'])} en "
              f"{afp}: {fmt_clp(mejor['Saldo'] - tuya['Saldo'])} más, cerca de "
              f"{fmt_clp(mejor['Pension'] - tuya['Pension'])} más de pensión al mes. Comisión mensual: {afp} "
              f"{fmt_clp(tuya['Comision_mes'])}, {mejor['AFP']} {fmt_clp(mejor['Comision_mes'])} (se paga aparte "
              "del 10%).", "alerta")
fig = go.Figure(go.Bar(
    x=cmp["AFP"], y=cmp["Saldo"] / 1e6,
    marker=dict(color=[ORO if a == mejor["AFP"] else TINTA if a == afp else CONTEXTO for a in cmp["AFP"]],
                cornerradius=3),
    text=[f"{v / 1e6:,.0f} M".replace(",", ".") for v in cmp["Saldo"]], textposition="outside", cliponaxis=False,
    customdata=cmp[["Pension", "Comision_mes"]],
    hovertemplate="%{x}<br>Saldo: <b>$ %{y:,.1f} M</b><br>Pensión de la cuenta: $ %{customdata[0]:,.0f}"
                  "<br>Comisión: $ %{customdata[1]:,.0f} al mes<extra></extra>",
))
fig.update_yaxes(ticksuffix=" M", title_text="Saldo obligatorio al jubilar (millones de pesos de hoy)")
fig.update_layout(height=360, bargap=0.4)
mostrar(fig)
st.caption("Mismo afiliado y misma trayectoria de fondos; solo cambia la rentabilidad 2020–2025 de cada AFP. "
           "Dorado: mayor saldo; tinta: tu AFP.")

st.caption(
    "Supuestos: afiliado sin beneficiarios, cotiza todos los meses, UF a valor de hoy, sueldo imponible reajustado "
    f"{CRECIMIENTO_SUELDO_PCT:.0f}% anual, tablas de mortalidad 2020. El aporte del empleador a tu cuenta se aproxima "
    "con una rampa que llega a 6% en 2033 (en 2025–2027 es 0,1%; el resto financia PGU, BAC, CEV y SIS). La pensión "
    "es la inicial: en retiro programado se recalcula cada año y va bajando. Estimación referencial, no reemplaza "
    "el cálculo oficial de tu AFP."
)

# --- Caso de estudio y FAPP ---
st.header("El precipicio de la PGU", anchor=False)
st.markdown("El mismo afiliado en dos AFP muestra el único efecto no lineal del sistema: cuando tu pensión "
            "supera el umbral de la PGU, la pierdes **y además** empiezas a pagar el 7% de salud. Por eso más saldo "
            "no siempre significa la misma diferencia en tu pensión líquida.")
base = dict(sexo="Hombre", edad=35, anios_cotizados=30, sueldo_imponible=1_000_000, edad_jubilacion=65,
            cap_ini_pesos=35_500_000, incluir_aporte_empleador=True, inflacion=INFL, tiene_apv=False,
            crecimiento_uf_utm=INFL)
casos = {a: simular_pension(afp=a, **base) for a in ["CAPITAL", "MODELO"]}
liqs = {a: calcular_pension_liquida(x["pension_autofin"], x["pgu"], x["bac"], x["cev"], x["factor"])
        for a, x in casos.items()}
conceptos = [("Saldo obligatorio", "saldo_ob", casos), ("Pensión de tu ahorro", "pension_autofin", casos),
             ("PGU", "pgu", casos), ("BAC", "bac", casos), ("Pensión bruta", "total", casos),
             ("Salud descontada", "salud", liqs), ("Impuesto", "impuesto", liqs), ("Pensión líquida", "liquido", liqs)]
tabla = pd.DataFrame([{"Concepto": c, "CAPITAL": d["CAPITAL"][k], "MODELO": d["MODELO"][k]} for c, k, d in conceptos])
tabla["Diferencia"] = tabla["CAPITAL"] - tabla["MODELO"]
st.dataframe(tabla.set_index("Concepto").map(fmt_clp), width="stretch")
d = tabla.set_index("Concepto")["Diferencia"]
veredicto(f"Capital termina con <b>{fmt_clp(d['Saldo obligatorio'])}</b> más de saldo y "
          f"{fmt_clp(d['Pensión de tu ahorro'])} más de pensión propia, pero recibe {fmt_clp(-d['PGU'])} menos de "
          f"PGU. En la pensión líquida la ventaja se achica a <b>{fmt_clp(d['Pensión líquida'])}</b> al mes.", "alerta")
st.caption("Hombre de 35 años, sueldo de $1.000.000, saldo de $35,5 millones, jubila a los 65, modo simple.")

st.header("¿Qué es el FAPP?", anchor=False)
st.markdown(
    "El **Fondo Autónomo de Protección Previsional** es la gran novedad de la reforma: un fondo público, "
    "administrado por el Estado y no por las AFP, que funciona como el pilar social del sistema. Ahí va el aporte "
    "del empleador que no llega a tu cuenta individual, y con él se financian:\n\n"
    "- el **BAC** (beneficio por años cotizados),\n"
    "- la **CEV** (compensación por expectativa de vida de las mujeres),\n"
    "- el **SIS** (seguro de invalidez y sobrevivencia),\n"
    "- la **CRP** (cotización con rentabilidad protegida: 1,5% acreditado a tu nombre, que administra el FAPP con "
    "rentabilidad garantizada)."
)

pie_de_pagina()
