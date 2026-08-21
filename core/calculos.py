"""
Cálculos financieros y actuariales reutilizados en toda la app.
Metodología idéntica a analisis_afp_v14.ipynb.
"""
import numpy as np
import pandas as pd
import streamlit as st

from core.datos import AFPS_ACTUALES, FONDOS, INICIO_ERA_MODERNA, cargar_valores_cuota, cargar_uf


def fmt_clp(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    return f"$ {x:,.0f}".replace(",", ".")


def fmt_pct(x, decimales=2):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    return f"{x:.{decimales}f}%"


def cagr(serie: pd.Series) -> float:
    """CAGR (%) a partir del primer y último dato VÁLIDO de la serie (respeta
    que cada AFP entró al sistema en fechas distintas)."""
    s = serie.dropna()
    if len(s) < 2:
        return np.nan
    idx = pd.to_datetime(s.index)
    dias = (idx.max() - idx.min()).days
    anios = dias / 365.25
    if anios <= 0:
        return np.nan
    rend_total = (s.iloc[-1] / s.iloc[0]) - 1
    return ((1 + rend_total) ** (1 / anios) - 1) * 100


def _aplicar_fix_capital_2009(df_fondo: pd.DataFrame, df_rentabilidad: pd.DataFrame) -> pd.DataFrame:
    """AFP Capital inició operaciones el 01-01-2009: se calcula manualmente su
    rentabilidad de ese año usando el primer valor cuota transaccional."""
    if "CAPITAL" not in df_fondo.columns:
        return df_rentabilidad
    primer_dato = df_fondo["CAPITAL"].dropna()
    if primer_dato.empty or primer_dato.index[0].year != 2009:
        return df_rentabilidad
    try:
        data_2009 = df_fondo.loc["2009", "CAPITAL"].dropna()
        idx_2009 = df_rentabilidad.index[df_rentabilidad.index.year == 2009]
        if not data_2009.empty and not idx_2009.empty:
            p_ini = data_2009.iloc[0]
            df_anual = df_fondo[["CAPITAL"]].resample("YE").last()
            p_fin = df_anual.loc[idx_2009[0], "CAPITAL"]
            df_rentabilidad.loc[idx_2009[0], "CAPITAL"] = ((p_fin / p_ini) - 1) * 100
    except Exception:
        pass
    return df_rentabilidad


@st.cache_data(show_spinner=False)
def rentabilidad_anual(fondo: str) -> pd.DataFrame:
    """Rentabilidad nominal año a año (%) por AFP, para un Fondo dado, con fix Capital 2009."""
    fondos = cargar_valores_cuota()
    df = fondos[fondo]
    cols = [c for c in AFPS_ACTUALES if c in df.columns]
    df = df[cols]
    df_anual = df.resample("YE").last()
    df_rent = ((df_anual / df_anual.shift(1)) - 1) * 100
    df_rent = _aplicar_fix_capital_2009(df, df_rent)
    return df_rent


@st.cache_data(show_spinner=False)
def cagr_por_fondo_y_afp(desde: str = INICIO_ERA_MODERNA) -> dict:
    """{'A': {'HABITAT': 7.2, ...}, 'B': {...}, ...} — CAGR nominal por Fondo y AFP
    desde `desde` hasta el último dato disponible."""
    fondos = cargar_valores_cuota()
    resultado = {}
    for letra in FONDOS:
        df = fondos[letra]
        cols = [c for c in AFPS_ACTUALES if c in df.columns]
        resultado[letra] = df.loc[desde:, cols].apply(cagr).to_dict()
    return resultado


@st.cache_data(show_spinner=False)
def tabla_cagr_moderna() -> pd.DataFrame:
    """DataFrame largo: Fondo, AFP, CAGR (%) — Era Moderna 2020-2025."""
    tabla = cagr_por_fondo_y_afp(INICIO_ERA_MODERNA)
    filas = []
    for fondo, afps in tabla.items():
        for afp, valor in afps.items():
            if not np.isnan(valor):
                filas.append({"Fondo": fondo, "AFP": afp, "CAGR (%)": round(valor, 2)})
    return pd.DataFrame(filas)


@st.cache_data(show_spinner=False)
def ganadores_por_fondo() -> pd.DataFrame:
    tabla = tabla_cagr_moderna()
    filas = []
    for fondo in FONDOS:
        sub = tabla[tabla["Fondo"] == fondo]
        if sub.empty:
            continue
        fila = sub.loc[sub["CAGR (%)"].idxmax()]
        filas.append({"Fondo": fondo, "AFP Ganadora": fila["AFP"], "CAGR (%)": fila["CAGR (%)"]})
    return pd.DataFrame(filas)


@st.cache_data(show_spinner=False)
def cagr_historico_fondo_a() -> pd.DataFrame:
    """Ranking histórico completo (desde 2003) del Fondo A, con fix Capital 2009."""
    fondos = cargar_valores_cuota()
    df = fondos["A"]
    cols = [c for c in AFPS_ACTUALES if c in df.columns]
    df_hist = df.loc["2003-01-01":, cols]

    filas = []
    for afp in cols:
        s = df_hist[afp].dropna()
        if len(s) < 2:
            continue
        anios = s.index.max().year - s.index.min().year
        if anios <= 0:
            continue
        rend_total = (s.iloc[-1] / s.iloc[0]) - 1
        c = ((1 + rend_total) ** (1 / anios) - 1) * 100
        filas.append({
            "AFP": afp, "Rentabilidad Promedio": c,
            "Info Periodo": f"{s.index.min().year}-{s.index.max().year} ({anios} años)",
        })
    return pd.DataFrame(filas).sort_values("Rentabilidad Promedio", ascending=False).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def drawdown_fondo(fondo: str) -> pd.DataFrame:
    fondos = cargar_valores_cuota()
    df = fondos[fondo]
    cols = [c for c in AFPS_ACTUALES if c in df.columns]
    df = df[cols]
    return ((df - df.cummax()) / df.cummax()) * 100


@st.cache_data(show_spinner=False)
def volatilidad_rolling(fondo: str, ventana_dias: int = 90) -> pd.DataFrame:
    fondos = cargar_valores_cuota()
    df = fondos[fondo]
    cols = [c for c in AFPS_ACTUALES if c in df.columns]
    df = df[cols]
    retornos = df.pct_change()
    vol = retornos.rolling(ventana_dias).std() * np.sqrt(252) * 100
    return vol


@st.cache_data(show_spinner=False)
def valor_cuota_real_uf(fondo: str) -> pd.DataFrame:
    """Valor cuota anual denominado en UF (descontando inflación), y comparación
    de rendimiento nominal vs real por AFP."""
    fondos = cargar_valores_cuota()
    df = fondos[fondo]
    cols = [c for c in AFPS_ACTUALES if c in df.columns]
    df_anual_nominal = df[cols].resample("YE").last().copy()
    df_anual_nominal["Año"] = df_anual_nominal.index.year

    df_uf = cargar_uf()
    df_cruce = df_anual_nominal.merge(df_uf, on="Año", how="left").set_index("Año")
    df_vc_real = df_cruce[cols].div(df_cruce["Valor_UF_Dic"], axis=0)

    def stats(serie):
        s = serie.dropna()
        if len(s) < 2:
            return pd.Series({"Total (%)": np.nan, "Anual (%)": np.nan, "Desde": np.nan, "Hasta": np.nan})
        anios = s.index.max() - s.index.min()
        rend_total = (s.iloc[-1] / s.iloc[0]) - 1
        rend_anual = (1 + rend_total) ** (1 / anios) - 1 if anios > 0 else np.nan
        return pd.Series({
            "Total (%)": rend_total * 100, "Anual (%)": rend_anual * 100,
            "Desde": int(s.index.min()), "Hasta": int(s.index.max()),
        })

    nominal = df_cruce[cols].apply(stats).T
    real = df_vc_real[cols].apply(stats).T
    comparacion = pd.DataFrame({
        "Desde": nominal["Desde"].astype("Int64"),
        "Hasta": nominal["Hasta"].astype("Int64"),
        "Tiempo": (nominal["Hasta"] - nominal["Desde"]).astype("Int64"),
        "Rend. Nominal Total (%)": nominal["Total (%)"].round(2),
        "Rend. Real Total (%)": real["Total (%)"].round(2),
        "Rend. Nominal Anual (%)": nominal["Anual (%)"].round(2),
        "Rend. Real Anual (%)": real["Anual (%)"].round(2),
    }).sort_values("Rend. Real Anual (%)", ascending=False)
    return comparacion


# ==============================================================================
# Glidepath Generacional (Fondo A→E según años restantes para jubilar)
# ==============================================================================
def fondo_generacional_por_edad(edad_actual: float, edad_jubilacion: int) -> str:
    anos_para_jubilar = edad_jubilacion - edad_actual
    if anos_para_jubilar > 20:
        return "A"
    elif anos_para_jubilar > 15:
        return "B"
    elif anos_para_jubilar > 10:
        return "C"
    elif anos_para_jubilar > 5:
        return "D"
    return "E"


def tasa_fondo(afp: str, fondo: str, tabla_cagr: dict, promedio_fondo: dict, ajuste: float = 0.0) -> float:
    val = tabla_cagr.get(fondo, {}).get(afp)
    if val is None or (isinstance(val, float) and np.isnan(val)):
        val = promedio_fondo.get(fondo, 0.0)
    return val + ajuste


@st.cache_data(show_spinner=False)
def promedio_por_fondo() -> dict:
    tabla = cagr_por_fondo_y_afp(INICIO_ERA_MODERNA)
    return {letra: float(np.nanmean(list(valores.values()))) for letra, valores in tabla.items()}


# ==============================================================================
# Aporte adicional del EMPLEADOR (Ley 21.735 - Reforma de Pensiones)
# ==============================================================================
ANIO_ACTUAL = 2026
APORTE_EMP_MAX_PCT = 6.0
ANIO_TOPE_EMP = 2033


def aporte_empleador_ci_pct(anio: int) -> float:
    """% de cotización adicional del empleador que va a la Cuenta Individual.
    <2028: 0.1% | 2028-2033: rampa lineal | >=2033: 6% (régimen pleno)."""
    if anio < 2028:
        return 0.1
    if anio >= ANIO_TOPE_EMP:
        return APORTE_EMP_MAX_PCT
    frac = (anio - 2028) / (ANIO_TOPE_EMP - 2028)
    return 0.1 + frac * (APORTE_EMP_MAX_PCT - 0.1)
