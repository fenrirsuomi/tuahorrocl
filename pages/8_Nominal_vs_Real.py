import streamlit as st

from core.tema import inyectar_css, encabezado
from core.calculos import valor_cuota_real_uf
from core.datos import FONDOS

st.set_page_config(page_title="Nominal vs Real", page_icon="💱", layout="wide")
inyectar_css()
encabezado(
    "💱 Rendimiento Nominal vs. Real (ajustado por UF/inflación)",
    "El valor cuota se divide por el valor de cierre de la UF de cada año, descontando el efecto de la "
    "inflación sin encadenar variaciones porcentuales año a año.",
)

fondo = st.selectbox("Fondo", FONDOS, index=0, format_func=lambda f: f"Fondo {f}")

comparacion = valor_cuota_real_uf(fondo)

try:
    st.dataframe(
        comparacion.style.format({
            "Desde": "{:.0f}", "Hasta": "{:.0f}", "Tiempo (Años)": "{:.0f}",
            "Rend. Nominal Total (%)": "{:.2f}%", "Rend. Real Total (%)": "{:.2f}%",
            "Rend. Nominal Anual (%)": "{:.2f}%", "Rend. Real Anual (%)": "{:.2f}%",
        }).background_gradient(subset=["Rend. Real Anual (%)"], cmap="RdYlGn"),
        use_container_width=True,
    )
except ImportError:
    st.dataframe(
        comparacion.style.format({
            "Desde": "{:.0f}", "Hasta": "{:.0f}", "Tiempo (Años)": "{:.0f}",
            "Rend. Nominal Total (%)": "{:.2f}%", "Rend. Real Total (%)": "{:.2f}%",
            "Rend. Nominal Anual (%)": "{:.2f}%", "Rend. Real Anual (%)": "{:.2f}%",
        }),
        use_container_width=True,
    )

st.caption(
    "**Real vs. Nominal:** el rendimiento nominal es lo que ves en pesos; el rendimiento real descuenta "
    "la inflación (UF) y refleja el aumento real de poder adquisitivo. La diferencia entre ambos, "
    "compuesta durante décadas, es sustancial."
)
