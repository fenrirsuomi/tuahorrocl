import pandas as pd
import streamlit as st

from core.calculos import real_2021_2025_afp, inflacion_2021_2025, nominal_vs_real, fmt_pct
from core.datos import FONDOS, fondos_apv_agf
from core.tema import COLOR_INSTITUCION, COLOR_AFP, encabezado, mostrar, barras_h, selector_fondo, tabla, pie_de_pagina

pi = inflacion_2021_2025()
encabezado(
    "Lo que de verdad ganaste: rentabilidad real",
    "Un fondo que rinde 6% con inflación de 6% no te hizo más rico. La rentabilidad real descuenta la UF y "
    "mide si tu poder de compra creció de verdad: 1 + real = (1 + nominal) / (1 + inflación).",
)

st.header("AFP vs. Fintual y SoyFocus, 2021–2025", anchor=False)
st.markdown(
    f"La comparación que importa para el APV: **misma ventana** (31-12-2020 al 31-12-2025) y **misma inflación** "
    f"(UF {fmt_pct(pi)} anual) para todas. A las AFP no se les descuenta aquí su comisión APV (~0,5% anual); "
    "las series de Fintual y SoyFocus ya vienen netas de su remuneración."
)

real = real_2021_2025_afp()
filas = [dict(Opcion=f"AFP Fondo {f} (promedio 7)", Tipo="AFP", Real=real[f].mean()) for f in FONDOS]
filas += [dict(Opcion=f"{agf}: {fondo.split(' - ')[0]}", Tipo=agf, Real=r)
          for agf, fondos in fondos_apv_agf().items() for fondo, r in fondos.items()]
df = pd.DataFrame(filas).sort_values("Real", ascending=False)
fig = barras_h(df["Opcion"], df["Real"], [COLOR_INSTITUCION[t] for t in df["Tipo"]],
               [fmt_pct(v) for v in df["Real"]], titulo_x="% real anual")
mostrar(fig)
st.caption("Gris: promedio de las 7 AFP; violeta: Fintual; naranjo: SoyFocus. Cinco años es poco para sacar "
           "conclusiones definitivas, y 2021–2025 fue especialmente bueno para la renta variable internacional y "
           "el dólar, donde las AGF están más expuestas.")

with st.expander("Ver rentabilidad real 2021–2025 de cada AFP y fondo"):
    tabla(real.rename(columns=lambda f: f"Fondo {f}"), "{:.2f}%", hide_index=False)

st.header("Nominal vs. real desde que existe cada AFP", anchor=False)
st.markdown("El valor cuota de cierre de cada año se divide por la UF de cierre de ese año (sin encadenar "
            "variaciones porcentuales). Así se ve cuánto de la rentabilidad fue inflación.")
fondo = selector_fondo("real_fondo")
nvr = nominal_vs_real(fondo)
fig2 = barras_h(nvr["AFP"], nvr["Real anual (%)"], [COLOR_AFP[a] for a in nvr["AFP"]],
                [f"{fmt_pct(r)} real ({fmt_pct(n)} nominal)" for r, n in zip(nvr["Real anual (%)"], nvr["Nominal anual (%)"])],
                titulo_x="% real anual")
mostrar(fig2)
tabla(nvr.astype({"Desde": str, "Hasta": str}).rename(columns={"Años": "Tiempo (años)"}),
      {c: "{:.2f}%" for c in nvr.columns if "(%)" in c})
st.caption("Ojo con comparar filas: cada AFP se mide desde su entrada. UNO y Modelo no vivieron la subprime.")

pie_de_pagina()
