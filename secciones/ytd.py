import streamlit as st

from core.calculos import fmt_pct
from core.datos import cargar_ytd_2026, FONDOS, ANIO_ACTUAL
from core.tema import COLOR_AFP, encabezado, mostrar, barras_h, tabla as tabla_ui, pie_de_pagina

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]

df, primera, ultima = cargar_ytd_2026()
if df.empty:
    encabezado(f"{ANIO_ACTUAL} en curso")
    st.warning("No hay archivos de valores cuota 2026 en data/valores_2026. Agrega los vcfA…E2026-2026.csv de la "
               "Superintendencia de Pensiones y vuelve a cargar la página.")
    st.stop()

encabezado(
    f"{ANIO_ACTUAL} en curso",
    f"Lo que rindió cada fondo desde el {primera.day} de {MESES[primera.month - 1]} hasta el {ultima.day} de "
    f"{MESES[ultima.month - 1]} de {ultima.year}, último valor cuota publicado. No está anualizado.",
)

prom = df.groupby("Fondo")["YTD (%)"].mean()
st.markdown("En promedio de las 7 AFP: " + ", ".join(f"Fondo {f} **{fmt_pct(prom[f])}**" for f in FONDOS) + ".")

cols = st.columns(2, gap="large")
for i, f in enumerate(FONDOS):
    sub = df[df["Fondo"] == f].sort_values("YTD (%)", ascending=False)
    with cols[i % 2]:
        st.markdown(f"**Fondo {f}**")
        fig = barras_h(sub["AFP"], sub["YTD (%)"], [COLOR_AFP[a] for a in sub["AFP"]],
                       [fmt_pct(v) for v in sub["YTD (%)"]])
        mostrar(fig, height=300, key=f"ytd_{f}")

st.subheader("Tabla resumen", anchor=False)
tabla = df.pivot(index="AFP", columns="Fondo", values="YTD (%)")
tabla_ui(tabla.rename(columns=lambda f: f"Fondo {f}"), "{:.2f}%", hide_index=False)
st.caption("Los archivos de la Superintendencia traen valores confirmados y provisorios; para cada fecha se usa "
           "el último valor publicado. Para actualizar, reemplaza los CSV de data/valores_2026 y haz push.")

pie_de_pagina()
