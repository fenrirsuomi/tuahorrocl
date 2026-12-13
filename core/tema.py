"""
Sistema visual de la app: tokens de color, CSS global, plantilla Plotly y piezas de interfaz.

Tokens
  papel  #F3F5F0  fondo (gris verdoso frío, como papel de cartola)
  tinta  #14302A  texto y titulares
  tinta2 #4A5D57  texto secundario
  pino   #1E6B55  acción / ganancia
  oro    #D9A21B  "la mejor opción"
  crisis #B23A3A  pérdidas y crisis
  niebla #D2DAD2  reglas y bordes
Tipografía: Bricolage Grotesque (titulares, ancho condensado) + Public Sans (texto y cifras).
"""
import html

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from core.datos import CRISIS

PAPEL = "#F3F5F0"
BLANCO = "#FFFFFF"
TINTA = "#14302A"
TINTA2 = "#4A5D57"
PINO = "#1E6B55"
ORO = "#D9A21B"
CRISIS_COLOR = "#B23A3A"
NIEBLA = "#D2DAD2"
CONTEXTO = "#B9C3BB"      # barras / líneas de contexto (las "otras" AFP)

# Paleta categórica validada (orden fijo, CVD-safe en pares adyacentes). Color = entidad, nunca ranking.
COLOR_AFP = {
    "HABITAT": "#257de0",
    "PROVIDA": "#f47230",
    "CUPRUM": "#00b894",
    "PLANVITAL": "#f2a600",
    "UNO": "#ee7fac",
    "CAPITAL": "#008a17",
    "MODELO": "#6a4ce2",
}
COLOR_INSTITUCION = {"AFP": "#7D8F86", "Fintual": "#6a4ce2", "SoyFocus": "#f47230"}

# Divergente para mapas de calor: pérdida (rojo) ↔ gris neutro ↔ ganancia (azul)
ESCALA_DIVERGENTE = [[0.0, "#9E2F2F"], [0.35, "#D99A92"], [0.5, "#EDEFEB"], [0.65, "#8DB3D6"], [1.0, "#1F5F8B"]]

FUENTE_TEXTO = "Public Sans, system-ui, sans-serif"
FUENTE_TITULO = "Bricolage Grotesque, Public Sans, sans-serif"

_CONFIG_PLOTLY = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
                  "locale": "es"}


def _registrar_plantilla():
    plantilla = go.layout.Template()
    plantilla.layout = go.Layout(
        font=dict(family=FUENTE_TEXTO, size=13, color=TINTA),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        colorway=list(COLOR_AFP.values()),
        separators=",.",
        margin=dict(t=24, r=16, b=40, l=8),
        hoverlabel=dict(bgcolor=BLANCO, bordercolor=NIEBLA, font=dict(family=FUENTE_TEXTO, size=13, color=TINTA)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    title_text="", font=dict(size=12, color=TINTA2), itemclick="toggleothers"),
        xaxis=dict(showgrid=False, linecolor=NIEBLA, ticks="outside", tickcolor=NIEBLA,
                   tickfont=dict(color=TINTA2), title=dict(font=dict(color=TINTA2, size=12))),
        yaxis=dict(gridcolor="#DFE5DE", zeroline=False, linecolor="rgba(0,0,0,0)",
                   tickfont=dict(color=TINTA2), title=dict(font=dict(color=TINTA2, size=12))),
        title=dict(font=dict(family=FUENTE_TITULO, size=17, color=TINTA), x=0, xanchor="left"),
    )
    plantilla.data.scatter = [go.Scatter(line=dict(width=2))]
    plantilla.data.bar = [go.Bar(marker=dict(line=dict(width=0)))]
    pio.templates["ahorro"] = plantilla
    pio.templates.default = "ahorro"


_registrar_plantilla()


_CSS = f"""
<style>
:root {{
  --papel: {PAPEL}; --tinta: {TINTA}; --tinta2: {TINTA2}; --pino: {PINO};
  --oro: {ORO}; --crisis: {CRISIS_COLOR}; --niebla: {NIEBLA};
}}
.block-container {{ max-width: 1160px; padding-top: 3.2rem; padding-bottom: 4rem; }}
@media (max-width: 720px) {{ .block-container {{ padding-top: 4.5rem; }} }}
h1, h2, h3 {{ font-family: {FUENTE_TITULO}; color: var(--tinta); letter-spacing: -0.015em; }}
h1 {{ font-stretch: 82%; line-height: 1.02; }}
h2 {{ font-stretch: 88%; margin-top: 2.4rem; }}
h3 {{ font-stretch: 90%; }}
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li {{ max-width: 72ch; }}
[data-testid="stCaptionContainer"] {{ color: var(--tinta2); max-width: 80ch; }}
[data-testid="stMetricValue"], [data-testid="stDataFrame"], .cifra {{ font-variant-numeric: tabular-nums; }}
a:focus-visible, button:focus-visible {{ outline: 3px solid var(--oro); outline-offset: 2px; }}

/* Portada */
.portada-titulo {{
  font-family: {FUENTE_TITULO}; font-weight: 800; font-stretch: 76%;
  font-size: clamp(2.7rem, 6.4vw, 5.6rem); line-height: 0.94; letter-spacing: -0.025em;
  color: var(--tinta); margin: 0 0 1.2rem 0; max-width: 15ch;
}}
.portada-bajada {{ font-size: 1.2rem; line-height: 1.55; color: var(--tinta2); max-width: 54ch; margin: 0; }}
.hero-lectura {{
  font-family: {FUENTE_TITULO}; font-stretch: 88%; font-weight: 600; font-size: 1.45rem;
  line-height: 1.3; color: var(--tinta); max-width: 40ch; margin: 0.4rem 0 0 0;
}}
.hero-lectura b {{ font-weight: 800; }}
.hero-nota {{ font-size: 0.85rem; color: var(--tinta2); margin-top: 0.6rem; max-width: 70ch; }}

/* Ideas: una fila por idea, regla fina entre ellas */
.idea {{ display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); gap: 2rem;
         padding: 1.25rem 0; border-top: 1px solid var(--niebla); align-items: baseline; }}
.idea:last-child {{ border-bottom: 1px solid var(--niebla); }}
.idea h3 {{ margin: 0; padding: 0; font-size: 1.5rem; font-stretch: 85%; font-weight: 700; line-height: 1.15; }}
.idea p {{ margin: 0; line-height: 1.6; color: var(--tinta); }}
@media (max-width: 720px) {{ .idea {{ grid-template-columns: 1fr; gap: 0.4rem; }} }}

/* Índice de secciones */
.indice-parte {{ font-family: {FUENTE_TITULO}; font-stretch: 85%; font-size: 1.6rem; font-weight: 700;
                 margin: 0 0 0.2rem 0; color: var(--tinta); }}
.indice-intro {{ color: var(--tinta2); margin: 0 0 0.8rem 0; }}
[data-testid="stPageLink"] a {{ padding: 0.5rem 0; border-radius: 0; border-bottom: 1px solid var(--niebla);
                               width: 100%; max-width: 100%; }}
[data-testid="stPageLink"] a:hover {{ background: #E6EBE4; }}
[data-testid="stPageLink"] p {{ font-weight: 600; color: var(--tinta); }}
.indice-desc {{ font-size: 0.9rem; color: var(--tinta2); margin: -0.6rem 0 0.4rem 0; }}

/* Encabezado de cada sección */
.lede {{ font-size: 1.15rem; line-height: 1.6; color: var(--tinta2); max-width: 64ch; margin: -0.2rem 0 1.6rem 0; }}

/* Veredictos y resultados */
.veredicto {{ border-left: 4px solid var(--pino); background: #E3EDE6; padding: 0.9rem 1.1rem;
              margin: 0.6rem 0 1rem 0; line-height: 1.55; max-width: 78ch; }}
.veredicto.alerta {{ border-left-color: var(--oro); background: #F6EFD9; }}
.veredicto.error {{ border-left-color: var(--crisis); background: #F4E4E2; }}
.cifra-bloque {{ padding: 0.2rem 0 1rem 0; }}
.cifra-etiqueta {{ font-size: 0.9rem; color: var(--tinta2); margin: 0; }}
.cifra {{ font-family: {FUENTE_TITULO}; font-stretch: 85%; font-weight: 800; font-size: 2.6rem;
          line-height: 1.05; color: var(--tinta); margin: 0.1rem 0; }}
.cifra.liquida {{ color: var(--pino); }}
.cifra-nota {{ font-size: 0.85rem; color: var(--tinta2); margin: 0; }}

.desglose {{ width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; max-width: 640px; }}
.desglose td {{ padding: 0.42rem 0; border-bottom: 1px solid var(--niebla); vertical-align: top; }}
.desglose td:last-child {{ text-align: right; white-space: nowrap; padding-left: 1rem; }}
.desglose tr.sub td {{ font-size: 0.82rem; color: var(--tinta2); border-bottom: none; padding-top: 0; }}
.desglose tr.total td {{ border-top: 2px solid var(--tinta); border-bottom: none; font-weight: 700; font-size: 1.1rem; }}

.pie {{ margin-top: 4rem; padding-top: 1.2rem; border-top: 1px solid var(--niebla); font-size: 0.85rem;
        color: var(--tinta2); line-height: 1.6; }}
.pie p {{ max-width: 90ch; margin: 0 0 0.4rem 0; }}
.pie a, .veredicto a {{ color: var(--pino) !important; }}

@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; transition: none !important; }} }}
</style>
"""


def inyectar_css():
    st.html(_CSS)


def encabezado(titulo: str, bajada: str = ""):
    st.title(titulo, anchor=False)
    if bajada:
        st.html(f'<p class="lede">{bajada}</p>')


def veredicto(contenido_html: str, tipo: str = "ok"):
    clase = {"ok": "", "alerta": " alerta", "error": " error"}[tipo]
    st.html(f'<div class="veredicto{clase}">{contenido_html}</div>')


def cifra(etiqueta: str, valor: str, nota: str = "", liquida: bool = False):
    clase = "cifra liquida" if liquida else "cifra"
    nota_html = f'<p class="cifra-nota">{nota}</p>' if nota else ""
    st.html(f'<div class="cifra-bloque"><p class="cifra-etiqueta">{etiqueta}</p>'
            f'<p class="{clase}">{valor}</p>{nota_html}</div>')


def mostrar(fig, height=None, key=None):
    if height:
        fig.update_layout(height=height)
    st.plotly_chart(fig, width="stretch", config=_CONFIG_PLOTLY, key=key)


def sombrear_crisis(fig, etiquetas=True):
    for nombre, (ini, fin) in CRISIS.items():
        fig.add_vrect(x0=ini, x1=fin, fillcolor=CRISIS_COLOR, opacity=0.08, line_width=0, layer="below")
        if etiquetas:
            fig.add_annotation(x=ini, y=0.01, yref="paper", xanchor="left", yanchor="bottom", text=nombre,
                               showarrow=False, font=dict(size=11, color=CRISIS_COLOR), xshift=4)
    return fig


def barras_h(etiquetas, valores, colores, texto, height=None, hover=None, titulo_x=""):
    """Barras horizontales con la etiqueta de valor siempre visible (no se recorta en el borde).
    Las filas se dibujan en el orden recibido, de arriba hacia abajo."""
    etiquetas, valores = list(etiquetas), list(valores)
    fig = go.Figure(go.Bar(
        x=valores, y=etiquetas, orientation="h", marker=dict(color=colores, cornerradius=3),
        text=texto, textposition="outside", cliponaxis=False,
        textfont=dict(color=TINTA, size=12),
        hovertemplate=hover or "%{y}: %{text}<extra></extra>",
    ))
    xmin, xmax = min(0.0, min(valores)), max(0.0, max(valores))
    rango = (xmax - xmin) or 1.0
    fig.update_xaxes(range=[xmin - (rango * 0.25 if xmin < 0 else 0), xmax + rango * 0.22],
                     showgrid=True, gridcolor="#DFE5DE", zeroline=True, zerolinecolor=TINTA2,
                     zerolinewidth=1, title_text=titulo_x)
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont=dict(color=TINTA, size=12))
    fig.update_layout(height=height or max(220, 38 * len(etiquetas) + 60), showlegend=False, bargap=0.32,
                      margin=dict(t=10, r=16, b=30, l=8))
    return fig


def pie_de_pagina():
    st.html(
        '<div class="pie">'
        "<p>Fuentes: valores cuota diarios, comisiones, topes imponibles, Ley 21.735 y tablas de mortalidad de la "
        "Superintendencia de Pensiones; impuesto único del SII; UF del Banco Central; series APV de Fintual y "
        "SoyFocus a partir de sus valores cuota publicados.</p>"
        "<p>Rentabilidades pasadas no garantizan rentabilidades futuras. Los simuladores proyectan supuestos, no "
        "predicciones, y no reemplazan la asesoría de tu AFP ni de un asesor previsional.</p>"
        '<p>Código y datos: <a href="https://github.com/fenrirsuomi/tuahorrocl">github.com/fenrirsuomi/tuahorrocl</a></p>'
        "</div>"
    )


def esc(texto) -> str:
    return html.escape(str(texto))


# ------------------------------------------------------------------------------
# Entradas
# ------------------------------------------------------------------------------
def _miles(n: int) -> str:
    return f"{int(n):,}".replace(",", ".")


def _leer_monto(texto) -> int:
    digitos = "".join(ch for ch in str(texto).split(",")[0] if ch.isdigit())
    return int(digitos) if digitos else 0


def monto(label: str, valor: int, key: str, help: str | None = None, disabled: bool = False) -> int:
    """Caja de texto para pesos con separador de miles (2.040.000). Devuelve el entero."""
    if key not in st.session_state:
        st.session_state[key] = _miles(valor)

    def _reformatear():
        st.session_state[key] = _miles(_leer_monto(st.session_state[key]))

    st.text_input(label, key=key, on_change=_reformatear, help=help, disabled=disabled)
    return _leer_monto(st.session_state[key])


def selector_fondo(key: str, default: str = "A", label: str = "Fondo") -> str:
    from core.datos import FONDOS
    valor = st.segmented_control(label, FONDOS, default=default, key=key,
                                 format_func=lambda f: f"Fondo {f}")
    return valor or default


def tabla(df, formatos=None, hide_index=True, height="auto"):
    """st.dataframe con formato chileno (coma decimal, punto de miles). Años: pásalos como texto."""
    sty = df.style
    if formatos:
        sty = sty.format(formatos, decimal=",", thousands=".", na_rep="—")
    st.dataframe(sty, hide_index=hide_index, width="stretch", height=height)
