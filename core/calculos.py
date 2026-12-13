"""
Cálculos financieros reutilizados en toda la app (metodología de analisis_afp_v16.ipynb).
"""
import numpy as np
import pandas as pd
import streamlit as st

from core.datos import (
    AFPS_ACTUALES, FONDOS, INICIO_ERA_MODERNA, INICIO_HISTORICO, APV_FECHA_INICIO, APV_FECHA_FIN,
    DIAS_POR_ANIO, DIAS_HABILES_ANIO, cargar_uf, cargar_uf_diaria, valor_cuota, fondos_apv_agf,
)


# ------------------------------------------------------------------------------
# Formato
# ------------------------------------------------------------------------------
def fmt_clp(x) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    return f"$ {x:,.0f}".replace(",", ".")


def fmt_millones(x, decimales=1) -> str:
    return f"$ {x / 1e6:,.{decimales}f} millones".replace(",", "#").replace(".", ",").replace("#", ".")


def fmt_pct(x, decimales=2, signo=False) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    s = f"{x:+.{decimales}f}" if signo else f"{x:.{decimales}f}"
    return s.replace(".", ",") + "%"


def md_seguro(texto: str) -> str:
    """Escapa '$' para que Streamlit no lo interprete como LaTeX."""
    return texto.replace("$", r"\$")


# ------------------------------------------------------------------------------
# Rentabilidad
# ------------------------------------------------------------------------------
def cagr(serie: pd.Series) -> float:
    """CAGR (%) entre el primer y el último dato NO nulo (años = días / 365,25).
    Cada AFP se mide desde su propio primer dato (UNO, MODELO entraron después)."""
    s = serie.dropna()
    if len(s) < 2:
        return np.nan
    anios = (s.index.max() - s.index.min()).days / DIAS_POR_ANIO
    if anios <= 0:
        return np.nan
    return ((s.iloc[-1] / s.iloc[0]) ** (1 / anios) - 1) * 100


def tasa_mensual(tasa_anual_pct: float) -> float:
    return (1 + tasa_anual_pct / 100) ** (1 / 12) - 1


@st.cache_data(show_spinner=False)
def cagr_moderno() -> pd.DataFrame:
    """CAGR nominal (%) 2020→último dato. Filas: AFP, columnas: Fondo."""
    return pd.DataFrame({f: valor_cuota(f).loc[INICIO_ERA_MODERNA:].apply(cagr) for f in FONDOS}).reindex(AFPS_ACTUALES)


def cagr_promedio_fondo() -> pd.Series:
    return cagr_moderno().mean()


def tasa_fondo(afp: str, fondo: str) -> float:
    """CAGR nominal Era Moderna de una AFP en un fondo (si falta, el promedio del fondo)."""
    t = cagr_moderno()
    valor = t.at[afp, fondo] if afp in t.index else np.nan
    if pd.isna(valor):
        valor = cagr_promedio_fondo().get(fondo, 0.0)
    return float(valor)


@st.cache_data(show_spinner=False)
def rentabilidad_anual(fondo: str) -> pd.DataFrame:
    """Rentabilidad nominal año a año (%) con el valor cuota de cierre de cada año.
    AFP Capital partió el 01-01-2009: su primer año se mide desde su primer valor cuota."""
    df = valor_cuota(fondo)
    cierre = df.resample("YE").last()
    rent = (cierre / cierre.shift(1) - 1) * 100
    if "CAPITAL" in df.columns:
        s = df["CAPITAL"].dropna()
        inicio = s.index[0]
        idx = cierre.index[cierre.index.year == inicio.year]
        if inicio.month == 1 and len(idx):
            rent.loc[idx[0], "CAPITAL"] = (cierre.loc[idx[0], "CAPITAL"] / s.iloc[0] - 1) * 100
    rent.index = rent.index.year
    return rent


@st.cache_data(show_spinner=False)
def drawdown(fondo: str) -> pd.DataFrame:
    df = valor_cuota(fondo)
    return (df - df.cummax()) / df.cummax() * 100


@st.cache_data(show_spinner=False)
def volatilidad(fondo: str, ventana: int = 90) -> pd.DataFrame:
    ret = valor_cuota(fondo).pct_change(fill_method=None)
    return ret.rolling(ventana).std() * np.sqrt(DIAS_HABILES_ANIO) * 100


# ------------------------------------------------------------------------------
# Inflación y rentabilidad real
# ------------------------------------------------------------------------------
def _ultimo_valor_hasta(serie, fecha):
    s = serie.loc[:fecha].dropna()
    return (s.index[-1], s.iloc[-1]) if len(s) else (None, np.nan)


def cagr_ventana(serie, desde=APV_FECHA_INICIO, hasta=APV_FECHA_FIN) -> float:
    """CAGR (%) entre el cierre de 'desde' y el de 'hasta'."""
    (f0, v0), (f1, v1) = _ultimo_valor_hasta(serie, desde), _ultimo_valor_hasta(serie, hasta)
    if f0 is None or pd.isna(v0) or pd.isna(v1) or f1 <= f0:
        return np.nan
    return ((v1 / v0) ** (DIAS_POR_ANIO / (f1 - f0).days) - 1) * 100


@st.cache_data(show_spinner=False)
def cagr_uf_2020_2025() -> float:
    """Crecimiento anual compuesto de la UF 2020-2025: inflación por defecto de los simuladores."""
    uf = cargar_uf_diaria()["2020":"2025"]
    dias = (uf.index[-1] - uf.index[0]).days
    return ((uf.iloc[-1] / uf.iloc[0]) ** (DIAS_POR_ANIO / dias) - 1) * 100


@st.cache_data(show_spinner=False)
def inflacion_2021_2025() -> float:
    return cagr_ventana(cargar_uf_diaria())


@st.cache_data(show_spinner=False)
def real_2021_2025_afp() -> pd.DataFrame:
    """Rentabilidad REAL anual (%) 31-12-2020 → 31-12-2025, AFP × Fondo (Fisher con la UF)."""
    pi = inflacion_2021_2025()
    nominal = pd.DataFrame({f: {a: cagr_ventana(valor_cuota(f)[a]) if a in valor_cuota(f).columns else np.nan
                                for a in AFPS_ACTUALES} for f in FONDOS})
    return ((1 + nominal / 100) / (1 + pi / 100) - 1) * 100


@st.cache_data(show_spinner=False)
def nominal_vs_real(fondo: str) -> pd.DataFrame:
    """Rentabilidad nominal y real por AFP: valor cuota de cierre de año dividido por la UF de
    cierre (no se encadenan variaciones porcentuales)."""
    df = valor_cuota(fondo)
    anual = df.resample("YE").last()
    anual.index = anual.index.year
    uf = cargar_uf().set_index("Año")["Valor_UF_Dic"]
    anual = anual.loc[anual.index.isin(uf.index)]
    real = anual.div(uf.reindex(anual.index), axis=0)

    filas = []
    for afp in df.columns:
        n, r = anual[afp].dropna(), real[afp].dropna()
        if len(n) < 2:
            continue
        anios = n.index.max() - n.index.min()
        tot_n, tot_r = n.iloc[-1] / n.iloc[0] - 1, r.iloc[-1] / r.iloc[0] - 1
        filas.append({
            "AFP": afp, "Desde": int(n.index.min()), "Hasta": int(n.index.max()), "Años": int(anios),
            "Nominal total (%)": tot_n * 100, "Real total (%)": tot_r * 100,
            "Nominal anual (%)": ((1 + tot_n) ** (1 / anios) - 1) * 100,
            "Real anual (%)": ((1 + tot_r) ** (1 / anios) - 1) * 100,
        })
    return pd.DataFrame(filas).sort_values("Real anual (%)", ascending=False).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def indice_sistema(fondo: str = "A", desde: str = INICIO_HISTORICO) -> pd.DataFrame:
    """Qué pasó con $1.000.000 invertidos en el fondo: promedio simple de los retornos diarios de las
    AFP vigentes disponibles cada día. 'Real' = mismo saldo en pesos del día de inicio (deflactado con
    la UF de cierre de año interpolada), así ambas líneas parten del mismo millón."""
    df = valor_cuota(fondo).loc[desde:]
    ret = df.pct_change(fill_method=None).mean(axis=1, skipna=True).fillna(0)
    nominal = 1_000_000 * (1 + ret).cumprod()

    uf = cargar_uf().set_index("Año")["Valor_UF_Dic"]
    puntos = pd.Series({pd.Timestamp(f"{a}-12-31"): float(v) for a, v in uf.items()
                        if a >= pd.Timestamp(desde).year - 1})
    nominal = nominal.loc[:puntos.index.max()]
    idx = puntos.index.union(nominal.index)
    uf_d = np.exp(np.log(puntos).reindex(idx).interpolate("time")).reindex(nominal.index)
    real = nominal * uf_d.iloc[0] / uf_d
    return pd.DataFrame({"Nominal": nominal, "Real": real})


# ------------------------------------------------------------------------------
# APV: rentabilidad real 2021-2025 comparable (AFP vs Fintual / SoyFocus)
# ------------------------------------------------------------------------------
def instituciones_apv() -> list:
    return AFPS_ACTUALES + list(fondos_apv_agf())


def retorno_real_apv(institucion: str, fondo_apv: str) -> float:
    agf = fondos_apv_agf()
    if institucion in agf:
        return float(agf[institucion][fondo_apv])
    return float(real_2021_2025_afp().at[institucion, fondo_apv])


def opciones_fondo_apv(institucion: str) -> list:
    """[(etiqueta, valor)] del menú 'Fondo APV'."""
    agf = fondos_apv_agf()
    fondos = list(agf[institucion]) if institucion in agf else FONDOS
    salida = []
    for f in fondos:
        r = retorno_real_apv(institucion, f)
        if pd.isna(r):
            continue
        nombre = f.split(" - ")[0] if institucion in agf else f"Fondo {f}"
        salida.append((f"{nombre} ({fmt_pct(r)} real anual)", f))
    return salida


# ------------------------------------------------------------------------------
# Reglas del sistema
# ------------------------------------------------------------------------------
APORTE_EMP_INICIAL_PCT = 0.1
ANIO_INICIO_RAMPA_EMP = 2028
APORTE_EMP_MAX_PCT = 6.0
ANIO_TOPE_EMP = 2033


def aporte_empleador_ci_pct(anio: int) -> float:
    """% del sueldo que el empleador deposita en la cuenta individual (Ley 21.735):
    0,1% hasta 2027, rampa lineal 2028-2033 y 6% desde 2033."""
    if anio < ANIO_INICIO_RAMPA_EMP:
        return APORTE_EMP_INICIAL_PCT
    if anio >= ANIO_TOPE_EMP:
        return APORTE_EMP_MAX_PCT
    avance = (anio - ANIO_INICIO_RAMPA_EMP) / (ANIO_TOPE_EMP - ANIO_INICIO_RAMPA_EMP)
    return APORTE_EMP_INICIAL_PCT + avance * (APORTE_EMP_MAX_PCT - APORTE_EMP_INICIAL_PCT)


def fondo_generacional(edad_actual: float, edad_jubilacion: int) -> str:
    """> 20 años para jubilar -> A | 20-15 -> B | 15-10 -> C | 10-5 -> D | <= 5 -> E"""
    faltan = edad_jubilacion - edad_actual
    for umbral, fondo in [(20, "A"), (15, "B"), (10, "C"), (5, "D")]:
        if faltan > umbral:
            return fondo
    return "E"
