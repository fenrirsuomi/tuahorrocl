"""Portada: la pregunta, la línea de 23 años y el mapa del análisis."""
import plotly.graph_objects as go
import streamlit as st

from core.calculos import (
    indice_sistema, cagr_moderno, tasa_mensual, real_2021_2025_afp, inflacion_2021_2025, fmt_pct,
)
from core.tema import TINTA, PINO, TINTA2, sombrear_crisis, mostrar, pie_de_pagina


def _millones(x):
    return f"{x / 1e6:,.1f}".replace(".", ",")


# ------------------------------------------------------------------------------
# Datos de la portada
# ------------------------------------------------------------------------------
idx = indice_sistema("A")
nominal_fin, real_fin = idx["Nominal"].iloc[-1], idx["Real"].iloc[-1]
fecha_ini, fecha_fin = idx.index[0], idx.index[-1]
multiplo_real = real_fin / 1e6

dd = idx["Nominal"] / idx["Nominal"].cummax() - 1
fondo_2008 = dd.loc["2008":"2009"].idxmin()
caida_2008 = dd.loc[fondo_2008] * 100
pico = idx["Nominal"].loc[:fondo_2008].idxmax()
recupera = idx["Nominal"].loc[fondo_2008:][idx["Nominal"].loc[fondo_2008:] >= idx["Nominal"][pico]].index[0]
meses_recuperar = round((recupera - fondo_2008).days / 30.44)

cagr_a = cagr_moderno()["A"].dropna()
meses = 30 * 12
vf = {afp: 100_000 * ((1 + tasa_mensual(r)) ** meses - 1) / tasa_mensual(r) for afp, r in cagr_a.items()}
vf_prom = 100_000 * ((1 + tasa_mensual(cagr_a.mean())) ** meses - 1) / tasa_mensual(cagr_a.mean())
pct_rentabilidad = (1 - 36_000_000 / vf_prom) * 100
mejor, peor = max(vf, key=vf.get), min(vf, key=vf.get)
brecha = vf[mejor] - vf[peor]

real = real_2021_2025_afp().mean()
pi = inflacion_2021_2025()

# ------------------------------------------------------------------------------
# Portada
# ------------------------------------------------------------------------------
st.html(
    '<h1 class="portada-titulo">¿Qué tan bien cuidan las AFP tu ahorro?</h1>'
    '<p class="portada-bajada">Cada mes, el 10% de tu sueldo va a una cuenta a tu nombre que administra una AFP. '
    "Lo que tengas al jubilar depende de cuánto aportas, cuánto tiempo lo dejas trabajar y cuánto rinde. "
    "Aquí están 23 años de datos reales de las 7 AFP vigentes, y simuladores para proyectar tu caso.</p>"
)

st.html(
    f'<p class="hero-lectura">Un millón de pesos invertido en el Fondo A en enero de {fecha_ini.year} '
    f"se convirtió en <b>${_millones(nominal_fin)} millones</b> a fines de {fecha_fin.year}. Descontada la inflación, "
    f"tu poder de compra se multiplicó por {str(round(multiplo_real, 1)).replace('.', ',')}.</p>"
)

fig = go.Figure()
fig.add_trace(go.Scatter(
    x=idx.index, y=idx["Nominal"] / 1e6, name="En pesos de cada año", line=dict(color=TINTA, width=2.2),
    hovertemplate="%{x|%b %Y}<br>Nominal: <b>$ %{y:,.2f} millones</b><extra></extra>",
))
fig.add_trace(go.Scatter(
    x=idx.index, y=idx["Real"] / 1e6, name=f"En pesos de {fecha_ini.year} (descontada la UF)",
    line=dict(color=PINO, width=2.2),
    hovertemplate="%{x|%b %Y}<br>Real: <b>$ %{y:,.2f} millones</b><extra></extra>",
))
for col, color, txt in [("Nominal", TINTA, "nominal"), ("Real", PINO, "real")]:
    y = idx[col].iloc[-1] / 1e6
    fig.add_annotation(x=fecha_fin, y=y, text=f"<b>$ {_millones(idx[col].iloc[-1])} M</b> {txt}",
                       showarrow=False, xanchor="right", yanchor="bottom", yshift=6,
                       font=dict(color=color, size=13), bgcolor="rgba(243,245,240,0.85)")
fig.add_hline(y=1, line=dict(color=TINTA2, width=1, dash="dot"))
sombrear_crisis(fig)
fig.update_layout(showlegend=False, height=430, hovermode="x unified", margin=dict(t=30, r=8, b=30, l=8))
fig.update_xaxes(range=[fecha_ini, fecha_fin])
fig.update_yaxes(ticksuffix=" M", rangemode="tozero", title_text="Saldo (millones de pesos)")
mostrar(fig)

st.html(
    '<p class="hero-nota">Promedio simple de las AFP vigentes cada día (retornos diarios del valor cuota, Fondo A). '
    "La línea verde divide por la UF: muestra cuántos pesos de 2003 vale tu saldo. Las bandas rojas son la "
    f"crisis subprime (caída de {abs(caida_2008):.0f}% desde el máximo) y el COVID-19.</p>"
)

# ------------------------------------------------------------------------------
# Cuatro ideas
# ------------------------------------------------------------------------------
st.header("Cuatro ideas que se repiten en todo el análisis", anchor=False)
ideas = [
    ("El tiempo es el activo más valioso.",
     f"Si aportas $100.000 al mes durante 30 años con la rentabilidad 2020–2025 del Fondo A, terminas con "
     f"cerca de ${_millones(vf_prom)} millones. Tú pusiste $36 millones: el <b>{pct_rentabilidad:.0f}%</b> del saldo "
     "lo generó la rentabilidad compuesta."),
    ("Una diferencia chica, sostenida, se vuelve enorme.",
     f"En ese mismo ejercicio, entre {mejor} ({fmt_pct(cagr_a[mejor])} anual) y {peor} "
     f"({fmt_pct(cagr_a[peor])}) hay <b>${_millones(brecha)} millones</b> de diferencia al jubilar."),
    ("Lo que importa es la rentabilidad real.",
     f"Entre 2021 y 2025 la UF subió {fmt_pct(pi)} al año. Descontada la inflación, el Fondo A rindió en promedio "
     f"<b>{fmt_pct(real['A'])}</b> real al año y el Fondo E <b>{fmt_pct(real['E'])}</b>: el fondo conservador "
     "apenas empató con el IPC."),
    ("El riesgo se paga con paciencia.",
     f"En la crisis subprime el Fondo A cayó <b>{abs(caida_2008):.0f}%</b> desde su máximo. Tardó {meses_recuperar} "
     "meses en volver a ese nivel desde el fondo de la caída. Quien vendió en el peor momento hizo permanente "
     "una pérdida transitoria."),
]
st.html("".join(f'<div class="idea"><h3>{t}</h3><p>{p}</p></div>' for t, p in ideas))

# ------------------------------------------------------------------------------
# Índice
# ------------------------------------------------------------------------------
st.header("Recorre el análisis", anchor=False)
paginas = st.session_state.get("paginas", {})
desc_pasado = [
    "El valor cuota de las 7 AFP en escala logarítmica, con las crisis marcadas.",
    "Rentabilidad año a año, caídas desde el máximo y volatilidad.",
    "Las 7 AFP en el mismo periodo y la ganadora de cada fondo.",
    "Nominal vs. real, y las AFP frente a Fintual y SoyFocus.",
    "Cuánto han bajado y cuánto pagas tú al año en cada AFP.",
    "Lo que va rindiendo cada fondo este año.",
]
desc_futuro = [
    "Cuánto del saldo final lo pones tú y cuánto la rentabilidad.",
    "Ahorro de libre disposición: rentabilidad neta de comisión.",
    "Régimen A o B, y en qué administradora te conviene.",
    "Obligatorio, aporte del empleador, APV, PGU, BAC y CEV.",
]
c1, c2 = st.columns(2, gap="large")
with c1:
    st.html('<p class="indice-parte">El pasado</p>'
            '<p class="indice-intro">Cómo les ha ido a las AFP con tu plata.</p>')
    for pagina, d in zip(paginas.get("pasado", []), desc_pasado):
        st.page_link(pagina, label=pagina.title)
        st.html(f'<p class="indice-desc">{d}</p>')
with c2:
    st.html('<p class="indice-parte">El futuro</p>'
            '<p class="indice-intro">Lo que sí puedes controlar.</p>')
    for pagina, d in zip(paginas.get("futuro", []), desc_futuro):
        st.page_link(pagina, label=pagina.title)
        st.html(f'<p class="indice-desc">{d}</p>')

# ------------------------------------------------------------------------------
# Conclusiones
# ------------------------------------------------------------------------------
st.header("Lo que dicen los datos", anchor=False)
st.html(f"""
<div class="idea"><h3>Las décimas importan.</h3><p>Las diferencias entre AFP parecen marginales año a año, pero con
interés compuesto se vuelven millones. Lo mismo con las comisiones: entre la más barata y la más cara hay casi el
triple.</p></div>
<div class="idea"><h3>En el APV la administradora pesa, y mucho.</h3><p>Con la misma ventana y la misma inflación,
las series APV de Fintual y SoyFocus rindieron bastante más que las AFP en sus perfiles arriesgado y moderado
(≈ 5%–8% real vs. ≈ 1%–4%). Cinco años es poco para darlo por seguro, pero la brecha justifica revisar dónde tienes
tu APV.</p></div>
<div class="idea"><h3>La reforma ayuda, pero no reemplaza tu ahorro.</h3><p>El aporte del empleador, la PGU, el BAC
y la CEV mejoran las pensiones bajas y medias. Para mantener tu nivel de vida, el ahorro voluntario sigue siendo la
palanca que depende de ti.</p></div>
""")

pie_de_pagina()
