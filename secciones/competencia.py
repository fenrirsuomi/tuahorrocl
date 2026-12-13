import pandas as pd
import streamlit as st

from core.calculos import cagr_moderno, fmt_pct
from core.datos import FONDOS
from core.tema import COLOR_AFP, encabezado, mostrar, barras_h, tabla as tabla_ui, pie_de_pagina

encabezado(
    "Las 7 AFP en la misma cancha, 2020–2025",
    "Desde 2020 las 7 AFP vigentes compiten en el mismo periodo (UNO entró a fines de 2019), así que esta es la "
    "comparación justa. Rentabilidad anual compuesta (CAGR) nominal entre el primer día de 2020 y el último dato.",
)

tabla = cagr_moderno()

ganadores = pd.DataFrame({
    "Fondo": [f"Fondo {f}" for f in FONDOS],
    "AFP ganadora": [tabla[f].idxmax() for f in FONDOS],
    "CAGR": [tabla[f].max() for f in FONDOS],
    "Ventaja sobre la segunda": [tabla[f].nlargest(2).diff().abs().iloc[-1] for f in FONDOS],
})
st.subheader("La ganadora de cada fondo", anchor=False)
tabla_ui(ganadores.rename(columns={"CAGR": "CAGR 2020–2025"}),
         {"CAGR 2020–2025": "{:.2f}%", "Ventaja sobre la segunda": "{:.3f} puntos"})
st.caption("El ganador se elige con todos los decimales: con dos, algunas AFP empatan. Una ventaja de pocas "
           "centésimas no es una diferencia que debas perseguir.")

st.subheader("Ranking por fondo", anchor=False)
cols = st.columns(2, gap="large")
for i, f in enumerate(FONDOS):
    serie = tabla[f].dropna().sort_values(ascending=False)
    with cols[i % 2]:
        st.markdown(f"**Fondo {f}**")
        fig = barras_h(serie.index, serie.values, [COLOR_AFP[a] for a in serie.index],
                       [fmt_pct(v) for v in serie.values])
        fig.update_xaxes(range=[0, serie.max() * 1.18])
        mostrar(fig, height=300, key=f"comp_{f}")

st.subheader("Tabla completa", anchor=False)
tabla_ui(tabla.rename(columns=lambda f: f"Fondo {f}"), "{:.2f}%", hide_index=False)

pie_de_pagina()
