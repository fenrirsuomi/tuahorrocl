"""Tema visual compartido: paleta de colores por AFP y CSS global."""
import streamlit as st

COLOR_AFP = {
    "HABITAT": "#0F4C81",
    "PROVIDA": "#E4572E",
    "CUPRUM": "#2E9E4C",
    "PLANVITAL": "#8E44AD",
    "UNO": "#F2A93B",
    "CAPITAL": "#17A2B8",
    "MODELO": "#C0392B",
}

COLOR_FONDO = {"A": "#D62728", "B": "#FF7F0E", "C": "#F2C744", "D": "#2CA02C", "E": "#1F77B4"}


def inyectar_css():
    """CSS global: fuerza contraste correcto del sidebar en dark mode y detalles varios."""
    st.markdown(
        """
        <style>
        /* Sidebar legible en dark mode */
        [data-testid="stSidebarNav"] span, [data-testid="stSidebarNav"] a {
            color: inherit !important;
        }
        section[data-testid="stSidebar"] { border-right: 1px solid rgba(128,128,128,0.2); }

        /* Botones primarios */
        button[kind="primary"] { font-weight: 600; }

        /* Tarjetas de resultado */
        .tarjeta-resultado {
            border: 1px solid rgba(128,128,128,0.35);
            border-radius: 10px;
            padding: 18px 22px;
            margin-bottom: 14px;
        }
        .tarjeta-veredicto-ok {
            border: 2px solid #2ca02c; border-radius: 8px; padding: 12px 16px;
            margin-bottom: 10px; background-color: rgba(44,160,44,0.12);
        }
        .tarjeta-veredicto-warn {
            border: 2px solid #d62728; border-radius: 8px; padding: 12px 16px;
            margin-bottom: 10px; background-color: rgba(214,39,40,0.10);
        }
        .metric-chip {
            display: inline-block; padding: 10px 16px; border-radius: 8px;
            margin-right: 8px; text-align: center;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def encabezado(titulo: str, subtitulo: str = ""):
    st.title(titulo)
    if subtitulo:
        st.caption(subtitulo)
    st.divider()


def grafico_barras_horizontal(df, x_col, y_col, color_col, color_map, title, height=340,
                               decimales=2, sufijo="%"):
    """Barras horizontales con el texto SIEMPRE visible (no se corta en el borde
    del gráfico), usado en rankings/comparadores. Evita el bug de plotly que
    recorta las etiquetas 'outside' contra el borde del área de trazado."""
    import plotly.express as px

    df = df.copy()
    texto = df[x_col].map(lambda v: f"{v:.{decimales}f}{sufijo}")
    fig = px.bar(df, x=x_col, y=y_col, color=color_col, color_discrete_map=color_map,
                 orientation="h", text=texto, title=title)
    xmin = min(0, float(df[x_col].min()))
    xmax = float(df[x_col].max())
    rango = (xmax - xmin) or 1.0
    fig.update_layout(
        template="plotly_white", showlegend=False, height=height,
        yaxis={"categoryorder": "total ascending"}, xaxis_title=x_col, yaxis_title="",
        margin=dict(t=50, b=10, l=10, r=50),
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_xaxes(range=[xmin - rango * 0.22, xmax + rango * 0.22])
    return fig
