import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.tema import inyectar_css, encabezado, grafico_barras_horizontal, COLOR_AFP
from core.calculos import fmt_clp
from core.datos import cargar_comisiones, cargar_comisiones_historicas, tope_imponible_mensual

st.set_page_config(page_title="Comisiones", page_icon="💸", layout="wide")
inyectar_css()
encabezado("💸 Comisiones de las AFP", "Evolución histórica, comparación vigente y simulador anual")

df_hist, afp_cols = cargar_comisiones_historicas()

st.subheader("Comisión Histórica Promedio Anual (Ahorro Obligatorio)")
st.caption(
    "Promedio anual calculado desde 1988. Para años sin ningún dato registrado no se grafica; para años "
    "con datos parciales, el promedio usa solo los meses disponibles. Las comisiones han bajado un ~70% "
    "desde la implementación del sistema en los años 80."
)

df_hist_anual = df_hist.copy()
df_hist_anual["Año"] = df_hist_anual["FECHA"].dt.year
promedio_anual = df_hist_anual.groupby("Año")[afp_cols].mean() * 100

df_plot = promedio_anual.reset_index().melt(id_vars="Año", var_name="AFP", value_name="Comisión (%)").dropna()
fig = px.line(df_plot, x="Año", y="Comisión (%)", color="AFP", color_discrete_map=COLOR_AFP,
              markers=True, title="Comisión Promedio Anual por AFP — Ahorro Obligatorio")
fig.update_layout(template="plotly_white", hovermode="x unified", separators=",.")
st.plotly_chart(fig, use_container_width=True)

with st.expander("Ver tabla completa"):
    st.dataframe(promedio_anual.style.format("{:.2f}%", na_rep="sin información"), use_container_width=True)

st.divider()
st.subheader("Comisión Vigente — Comparador entre AFP")

df_voluntaria, df_obligatorio, _ = cargar_comisiones()
TOPE_IMPONIBLE_MENSUAL = tope_imponible_mensual()

col1, col2 = st.columns(2)
with col1:
    st.markdown("**Ahorro Obligatorio** (% del sueldo bruto, cada vez que se cotiza)")
    tabla_ob = df_obligatorio[["AFP_CODE", "Comisión mensual (%)"]].rename(columns={"AFP_CODE": "AFP"}).copy()
    # La columna viene como fracción (0.0049 = 0.49%), hay que multiplicar por 100 para mostrarla.
    tabla_ob["Comisión (%)"] = tabla_ob["Comisión mensual (%)"] * 100
    tabla_ob = tabla_ob.sort_values("Comisión (%)")
    fig_ob = grafico_barras_horizontal(tabla_ob, "Comisión (%)", "AFP", "AFP", COLOR_AFP, "", height=340)
    st.plotly_chart(fig_ob, use_container_width=True)

with col2:
    st.markdown("**Cuenta 2 / APV** (% anual sobre el saldo acumulado)")
    tabla_vol = df_voluntaria[["AFP_CODE", "Comision"]].rename(columns={"AFP_CODE": "AFP"}).copy()
    tabla_vol["Comisión (%)"] = tabla_vol["Comision"] * 100
    tabla_vol = tabla_vol.sort_values("Comisión (%)")
    fig_vol = grafico_barras_horizontal(tabla_vol, "Comisión (%)", "AFP", "AFP", COLOR_AFP, "", height=340)
    st.plotly_chart(fig_vol, use_container_width=True)

st.info(
    "**Dos mecánicas de comisión distintas:** en el **Ahorro Obligatorio** la comisión se cobra como % del "
    "sueldo bruto cada vez que cotizas — es un costo aparte, no reduce lo que se capitaliza. En **Cuenta 2 "
    "/ APV** la comisión se cobra como % anual sobre el saldo acumulado (como el TER de un fondo mutuo) — "
    "esta sí reduce directamente la rentabilidad neta."
)

st.divider()
st.subheader("🧮 Simulador: ¿Cuánto pagas de comisión al año?")
st.caption(
    "Compara cuánto paga cada AFP en comisión anual de Ahorro Obligatorio con tu sueldo. Algunas AFP cobran "
    "hasta el triple de comisión respecto a la más barata — el ahorro anual puede ser significativo."
)

sueldo_cc = st.number_input("Sueldo Bruto Mensual ($)", min_value=0, value=1_000_000, step=50_000, key="cc_sueldo")
comparar = st.button("COMPARAR COMISIÓN ANUAL POR AFP", type="primary", use_container_width=True)

if comparar:
    sueldo_imponible_cc = min(sueldo_cc, TOPE_IMPONIBLE_MENSUAL)
    supera_tope_cc = sueldo_cc > TOPE_IMPONIBLE_MENSUAL

    tabla_comisiones = df_obligatorio[["AFP_CODE", "Comisión mensual (%)"]].copy()
    tabla_comisiones["Comisión Mensual ($)"] = tabla_comisiones["Comisión mensual (%)"] * sueldo_imponible_cc
    tabla_comisiones["Comisión Anual ($)"] = tabla_comisiones["Comisión Mensual ($)"] * 12
    tabla_comisiones = tabla_comisiones.sort_values("Comisión Anual ($)", ascending=True).reset_index(drop=True)
    tabla_comisiones["Diferencia vs Más Barata ($)"] = (
        tabla_comisiones["Comisión Anual ($)"] - tabla_comisiones["Comisión Anual ($)"].min()
    )

    afp_mas_barata = tabla_comisiones.iloc[0]["AFP_CODE"]
    afp_mas_cara = tabla_comisiones.iloc[-1]["AFP_CODE"]
    diferencia_extremos = tabla_comisiones.iloc[-1]["Comisión Anual ($)"] - tabla_comisiones.iloc[0]["Comisión Anual ($)"]

    colores = ["#2ca02c" if afp == afp_mas_barata else ("#d62728" if afp == afp_mas_cara else "#1f77b4")
               for afp in tabla_comisiones["AFP_CODE"]]

    fig_cc = go.Figure()
    fig_cc.add_trace(go.Bar(
        x=tabla_comisiones["Comisión Anual ($)"], y=tabla_comisiones["AFP_CODE"], orientation="h",
        marker_color=colores, text=[fmt_clp(v) for v in tabla_comisiones["Comisión Anual ($)"]],
        textposition="outside", cliponaxis=False,
    ))
    xmax = tabla_comisiones["Comisión Anual ($)"].max()
    fig_cc.update_layout(
        title=f"Comisión Anual por AFP — Sueldo Imponible {fmt_clp(sueldo_imponible_cc)}",
        xaxis_title="Comisión Anual ($ CLP)", yaxis_title="", template="plotly_white", height=450,
        showlegend=False, margin=dict(t=70, b=40, l=10, r=60),
        yaxis={"categoryorder": "total ascending"},
    )
    fig_cc.update_xaxes(tickformat=",.0f", range=[0, xmax * 1.22])
    st.plotly_chart(fig_cc, use_container_width=True)

    c1, c2, c3 = st.columns(3)
    c1.metric("Más barata", afp_mas_barata)
    c2.metric("Más cara", afp_mas_cara)
    c3.metric("Diferencia anual", fmt_clp(diferencia_extremos))

    if supera_tope_cc:
        st.caption(f"⚠️ Tu sueldo bruto supera el tope imponible (90 UF = {fmt_clp(TOPE_IMPONIBLE_MENSUAL)}). "
                   f"La comisión se calcula sobre {fmt_clp(sueldo_imponible_cc)}, no sobre el sueldo completo.")

    tabla_show = tabla_comisiones.rename(columns={"AFP_CODE": "AFP"})[
        ["AFP", "Comisión mensual (%)", "Comisión Anual ($)", "Diferencia vs Más Barata ($)"]
    ]
    st.dataframe(
        tabla_show.style.format({
            "Comisión mensual (%)": "{:.2%}",
            "Comisión Anual ($)": lambda v: fmt_clp(v),
            "Diferencia vs Más Barata ($)": lambda v: fmt_clp(v),
        }),
        use_container_width=True, hide_index=True,
    )
