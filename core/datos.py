"""
Carga y limpieza de los datos crudos (mismo pipeline que analisis_afp_v16.ipynb, sección 2).
Todo queda cacheado con st.cache_data para que la app sea rápida.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

AFPS_ACTUALES = ["HABITAT", "PROVIDA", "CUPRUM", "PLANVITAL", "UNO", "CAPITAL", "MODELO"]
FONDOS = ["A", "B", "C", "D", "E"]
INICIO_HISTORICO = "2003-01-01"      # multifondos partió en agosto 2002 -> 2002 queda incompleto
INICIO_ERA_MODERNA = "2020-01-01"    # las 7 AFP vigentes compiten en el mismo periodo (UNO entró en 2019)
APV_FECHA_INICIO, APV_FECHA_FIN = "2020-12-31", "2025-12-31"   # ventana común AFP vs Fintual/SoyFocus
DIAS_POR_ANIO = 365.25
DIAS_HABILES_ANIO = 252
ANIO_ACTUAL = 2026

CRISIS = {
    "Subprime": ("2008-01-01", "2009-05-01"),
    "COVID-19": ("2020-02-01", "2020-10-01"),
}

_MESES = {"Ene": 1, "Feb": 2, "Mar": 3, "Abr": 4, "May": 5, "Jun": 6,
          "Jul": 7, "Ago": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dic": 12}


def _path(*parts) -> Path:
    return DATA_DIR.joinpath(*parts)


# ------------------------------------------------------------------------------
# Valor cuota
# ------------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def cargar_valores_cuota() -> dict:
    """{'A': DataFrame indexado por Fecha, ...} con TODAS las columnas (incluye AFP históricas)."""
    fondos = {}
    for letra in FONDOS:
        df = pd.read_csv(_path(f"Fondo_{letra}_Valor_Cuota_Final.csv"))
        df["Fecha"] = pd.to_datetime(df["Fecha"])
        fondos[letra] = df.set_index("Fecha").sort_index()
    return fondos


def valor_cuota(fondo: str) -> pd.DataFrame:
    """Valor cuota de un fondo, solo las 7 AFP vigentes."""
    df = cargar_valores_cuota()[fondo]
    return df[[c for c in AFPS_ACTUALES if c in df.columns]]


# ------------------------------------------------------------------------------
# UF
# ------------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def cargar_uf() -> pd.DataFrame:
    """UF al 31 de diciembre de cada año (1980-2025)."""
    df_uf = pd.read_excel(_path("UF.xlsx"), skiprows=2)
    df_uf.columns = ["Año", "IPC_Anual", "Valor_UF_Dic"]
    df_uf["Año"] = df_uf["Año"].astype(int)
    return df_uf[["Año", "Valor_UF_Dic"]]


@st.cache_data(show_spinner=False)
def cargar_uf_diaria() -> pd.Series:
    """UF diaria 2020-2025 (un CSV por año: filas = día, columnas = mes, formato chileno)."""
    partes = []
    for archivo in sorted(_path("UF").glob("UF_*.csv")):
        anio = int(archivo.stem.split("_")[-1])
        tabla = pd.read_csv(archivo, sep=";", encoding="utf-8-sig", thousands=".", decimal=",")
        largo = tabla.melt(id_vars="Día", var_name="Mes", value_name="UF").dropna()
        largo["Fecha"] = pd.to_datetime(dict(year=anio, month=largo["Mes"].map(_MESES), day=largo["Día"]))
        partes.append(largo.set_index("Fecha")["UF"])
    return pd.concat(partes).sort_index().astype(float)


# ------------------------------------------------------------------------------
# Comisiones
# ------------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def cargar_comisiones():
    """(df_voluntaria, df_obligatorio): comisión APV/Cuenta 2 (fracción anual sobre saldo)
    y comisión obligatoria (fracción del sueldo imponible)."""
    archivo = _path("comision_afp.xlsx")
    df_vol = pd.read_excel(archivo, sheet_name="voluntario")
    df_vol["AFP_CODE"] = df_vol["A.F.P."].astype(str).str.upper().str.strip()
    df_ob = pd.read_excel(archivo, sheet_name="ahorro_obligatorio")
    df_ob["AFP_CODE"] = (df_ob["AFP"].astype(str).str.upper()
                         .str.replace("AFP ", "", regex=False).str.strip())
    return df_vol, df_ob


def comision_obligatoria() -> dict:
    """{'UNO': 0.0049, ...} fracción del sueldo imponible."""
    return cargar_comisiones()[1].set_index("AFP_CODE")["Comisión mensual (%)"].to_dict()


def comision_voluntaria() -> dict:
    """{'PLANVITAL': 0.0016, ...} fracción anual sobre el saldo (Cuenta 2 / APV)."""
    return cargar_comisiones()[0].set_index("AFP_CODE")["Comision"].to_dict()


@st.cache_data(show_spinner=False)
def cargar_comisiones_historicas():
    """Serie mensual de comisión obligatoria por AFP (1988 →). '-' y '' = sin dato."""
    df = pd.read_excel(_path("comisiones_afp_historico.xls"), sheet_name="comisiones")
    df.columns = [c if c == "FECHA" else str(c).strip() for c in df.columns]
    for col in df.columns[df.columns.duplicated(keep=False)].unique():
        fusion = df.loc[:, df.columns == col].replace({"-": np.nan, "": np.nan}).bfill(axis=1).iloc[:, 0]
        df = df.loc[:, df.columns != col]
        df[col] = fusion
    afp_cols = [c for c in AFPS_ACTUALES if c in df.columns]
    df = df[["FECHA"] + afp_cols].copy()
    df["FECHA"] = pd.to_datetime(df["FECHA"])
    df[afp_cols] = df[afp_cols].replace({"-": np.nan, "": np.nan}).apply(pd.to_numeric, errors="coerce")
    return df, afp_cols


# ------------------------------------------------------------------------------
# Montos legales
# ------------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def tope_imponible_mensual() -> float:
    """Máximo imponible mensual (90 UF) en pesos, leído del archivo oficial."""
    df = pd.read_excel(_path("montos_maximos_minimos.xlsx"))
    df["Descripción"] = df["Descripción"].astype(str).str.strip()
    fila = df[df["Descripción"].str.lower().str.startswith("máximo imponible mensual para trabajadores dep")]
    valor = fila["Monto $"].iloc[0]
    if isinstance(valor, str):
        valor = float(valor.replace("$", "").replace(" ", "").replace(".", "").replace(",", "."))
    return float(valor)


# ------------------------------------------------------------------------------
# Fintual / SoyFocus (series APV 2021-2025)
# ------------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def cargar_metricas_agf() -> pd.DataFrame:
    return pd.read_csv(_path("agf", "metricas_fondos_2021-2025.csv"))


def fondos_apv_agf() -> dict:
    """{'SoyFocus': {'Fondo Arriesgado - Serie APV': 8.31, ...}, 'Fintual': {...}}
    'Retorno real (%)' ya viene neto de su remuneración y de la UF."""
    df = cargar_metricas_agf()
    df = df[df["Tipo Serie"].str.strip().str.upper() == "APV"]
    return {agf: dict(zip(g["Fondo"], g["Retorno real (%)"])) for agf, g in df.groupby("AGF", sort=False)}


# ------------------------------------------------------------------------------
# Valores 2026 (YTD)
# ------------------------------------------------------------------------------
def _cargar_vcf(path: Path) -> pd.DataFrame:
    """Lee un archivo 'Valores Cuota' de la SP (múltiples bloques, formato numérico chileno)."""
    with open(path, encoding="utf-8") as f:
        lineas = [l.rstrip("\r\n") for l in f]
    bloques, i = [], 0
    while i < len(lineas):
        if not lineas[i].startswith("Fecha;"):
            i += 1
            continue
        fila_afp, fila_sub = lineas[i].split(";"), lineas[i + 1].split(";")
        n = max(len(fila_afp), len(fila_sub))
        fila_afp += [""] * (n - len(fila_afp))
        fila_sub += [""] * (n - len(fila_sub))
        afp_por_col, actual = [], ""
        for tok in fila_afp:
            actual = tok or actual
            afp_por_col.append(actual)
        cols_vc = [k for k in range(1, n) if fila_sub[k] == "Valor Cuota"]
        j, datos = i + 2, []
        while (j < len(lineas) and lineas[j].strip() and not lineas[j].startswith("Fecha;")
               and not lineas[j].startswith("Valores Provisorios")):
            datos.append(lineas[j].split(";"))
            j += 1
        bloque = {"Fecha": [d[0] for d in datos]}
        for k in cols_vc:
            bloque[afp_por_col[k]] = [d[k] if k < len(d) else None for d in datos]
        bloques.append(pd.DataFrame(bloque))
        i = j
    df = pd.concat(bloques, ignore_index=True)
    df["Fecha"] = pd.to_datetime(df["Fecha"], format="%Y-%m-%d")
    for col in df.columns.drop("Fecha"):
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(".", "", regex=False)
                                .str.replace(",", ".", regex=False), errors="coerce")
    return df.drop_duplicates(subset="Fecha", keep="last").sort_values("Fecha").set_index("Fecha")


@st.cache_data(show_spinner=False)
def cargar_ytd_2026():
    """(DataFrame Fondo/AFP/YTD (%), primera fecha, última fecha disponible)."""
    filas, primera, ultima = [], None, None
    for letra in FONDOS:
        archivo = _path("valores_2026", f"vcf{letra}2026-2026.csv")
        if not archivo.exists():
            continue
        df = _cargar_vcf(archivo)
        primera = min(primera or df.index.min(), df.index.min())
        ultima = max(ultima or df.index.max(), df.index.max())
        for afp in [c for c in AFPS_ACTUALES if c in df.columns]:
            s = df[afp].dropna()
            if len(s) >= 2:
                filas.append({"Fondo": letra, "AFP": afp, "YTD (%)": (s.iloc[-1] / s.iloc[0] - 1) * 100})
    return pd.DataFrame(filas), primera, ultima


# ------------------------------------------------------------------------------
# Tablas de mortalidad
# ------------------------------------------------------------------------------
def ruta_tabla_mortalidad() -> Path:
    return _path("articles-99359_recurso_1.xlsx")


def tabla_mortalidad_disponible() -> bool:
    return ruta_tabla_mortalidad().exists()


def fondos_apv_agf_por_perfil() -> dict:
    """{'Fintual': {'Arriesgado': 'Risky Norris - Serie APV', ...}, 'SoyFocus': {...}}"""
    df = cargar_metricas_agf()
    df = df[df["Tipo Serie"].str.strip().str.upper() == "APV"]
    return {agf: dict(zip(g["Perfil"], g["Fondo"])) for agf, g in df.groupby("AGF", sort=False)}
