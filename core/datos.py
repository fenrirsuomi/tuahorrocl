"""
Carga y limpieza de todos los datos crudos del sistema AFP.
Replica exactamente el pipeline de limpieza de analisis_afp_v14.ipynb.
Todo queda cacheado con st.cache_data para que la app sea rápida.
"""
import os
import numpy as np
import pandas as pd
import streamlit as st

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

AFPS_ACTUALES = ["HABITAT", "PROVIDA", "CUPRUM", "PLANVITAL", "UNO", "CAPITAL", "MODELO"]
FONDOS = ["A", "B", "C", "D", "E"]
INICIO_ERA_MODERNA = "2020-01-01"  # AFP UNO (la última en entrar) parte en 2019
INICIO_HISTORICO = "2003-01-01"    # multifondos partió en agosto 2002 -> 2002 queda incompleto


def _path(*parts):
    return os.path.join(DATA_DIR, *parts)


@st.cache_data(show_spinner=False)
def cargar_valores_cuota():
    """Carga los 5 CSV de valor cuota (Fondo A-E), indexados por Fecha."""
    fondos = {}
    for letra in FONDOS:
        df = pd.read_csv(_path(f"Fondo_{letra}_Valor_Cuota_Final.csv"))
        df["Fecha"] = pd.to_datetime(df["Fecha"])
        df = df.set_index("Fecha").sort_index()
        fondos[letra] = df
    return fondos


@st.cache_data(show_spinner=False)
def cargar_uf():
    """UF de cierre de cada año (1980-2025)."""
    df_uf = pd.read_excel(_path("UF.xlsx"), skiprows=2)
    df_uf.columns = ["Año", "IPC_Anual", "Valor_UF_Dic"]
    df_uf["Año"] = df_uf["Año"].astype(int)
    return df_uf[["Año", "Valor_UF_Dic"]]


@st.cache_data(show_spinner=False)
def cargar_comisiones():
    """Comisiones vigentes: ahorro obligatorio, voluntario (Cuenta2/APV) y montos de pago de cotización."""
    archivo = _path("comision_afp.xlsx")
    df_voluntaria = pd.read_excel(archivo, sheet_name="voluntario")
    df_obligatorio = pd.read_excel(archivo, sheet_name="ahorro_obligatorio")
    df_pago_cotiz = pd.read_excel(archivo, sheet_name="Información para Pago de Cotiza", skiprows=1)

    df_voluntaria = df_voluntaria.copy()
    df_voluntaria["AFP_CODE"] = df_voluntaria["A.F.P."].astype(str).str.upper().str.strip()

    df_obligatorio = df_obligatorio.copy()
    df_obligatorio["AFP_CODE"] = (
        df_obligatorio["AFP"].astype(str).str.upper().str.replace("AFP ", "", regex=False).str.strip()
    )
    return df_voluntaria, df_obligatorio, df_pago_cotiz


@st.cache_data(show_spinner=False)
def cargar_comisiones_historicas():
    """Serie histórica mensual de comisión de ahorro obligatorio por AFP (1988-actualidad)."""
    df_hist = pd.read_excel(_path("comisiones_afp_historico.xls"), sheet_name="comisiones")
    df_hist.columns = [c.strip() if c != "FECHA" else c for c in df_hist.columns]

    # Combinar columnas duplicadas resultantes del strip (misma AFP, distintos periodos)
    cols_duplicadas = df_hist.columns[df_hist.columns.duplicated(keep=False)].unique()
    for col in cols_duplicadas:
        combinado = df_hist.loc[:, df_hist.columns == col].replace("-", pd.NA).bfill(axis=1).iloc[:, 0]
        df_hist = df_hist.loc[:, df_hist.columns != col]
        df_hist[col] = combinado

    afp_cols = [c for c in AFPS_ACTUALES if c in df_hist.columns]
    df_hist = df_hist[["FECHA"] + afp_cols].copy()
    df_hist["FECHA"] = pd.to_datetime(df_hist["FECHA"])
    df_hist[afp_cols] = df_hist[afp_cols].replace("-", pd.NA).apply(pd.to_numeric, errors="coerce")
    return df_hist, afp_cols


@st.cache_data(show_spinner=False)
def cargar_montos_maximos_minimos():
    return pd.read_excel(_path("montos_maximos_minimos.xlsx"))


@st.cache_data(show_spinner=False)
def cargar_ranking_2020_2025():
    return pd.read_excel(_path("Ranking_2020_2025.xlsx"))


def tope_imponible_mensual():
    """Máximo imponible mensual (90 UF) en pesos, leído del archivo oficial."""
    df = cargar_montos_maximos_minimos()
    df = df.copy()
    df["Descripción"] = df["Descripción"].astype(str).str.strip()
    fila = df[df["Descripción"].str.startswith("Máximo Imponible mensual para trabajadores Dep")]
    if fila.empty:
        fila = df[df["Descripción"].str.startswith("Máximo Imponible mensual para Trabajadores Dep")]
    valor = fila["Monto $"].values[0]
    if isinstance(valor, str):
        valor = float(valor.replace("$", "").replace(".", "").replace(",", ".").strip())
    return float(valor)


@st.cache_data(show_spinner=False)
def cargar_ytd_2026():
    """Rentabilidad Year-To-Date 2026 por Fondo (A-E) y AFP, desde los CSV 'Valores Confirmados'."""
    archivos_fondo = {
        "A": "vcfA2026-2026.csv", "B": "vcfB2026-2026.csv", "C": "vcfC2026-2026.csv",
        "D": "vcfD2026-2026.csv", "E": "vcfE2026-2026.csv",
    }

    def cargar_vcf(path):
        with open(path, encoding="utf-8") as f:
            lineas = [l.rstrip("\r\n") for l in f]

        bloques = []
        i = 0
        while i < len(lineas):
            if lineas[i].startswith("Fecha;"):
                fila_afp = lineas[i].split(";")
                fila_sub = lineas[i + 1].split(";")
                n = max(len(fila_afp), len(fila_sub))
                fila_afp += [""] * (n - len(fila_afp))
                fila_sub += [""] * (n - len(fila_sub))

                afp_actual = ""
                afps_por_col = []
                for tok in fila_afp:
                    if tok:
                        afp_actual = tok
                    afps_por_col.append(afp_actual)

                cols_valor_cuota = [k for k in range(1, n) if fila_sub[k] == "Valor Cuota"]

                filas_datos = []
                j = i + 2
                while (j < len(lineas) and lineas[j].strip() != ""
                       and not lineas[j].startswith("Fecha;")
                       and not lineas[j].startswith("Valores Provisorios")):
                    filas_datos.append(lineas[j].split(";"))
                    j += 1

                bloque = {"Fecha": [f[0] for f in filas_datos]}
                for k in cols_valor_cuota:
                    afp = afps_por_col[k]
                    bloque[afp] = [f[k] if k < len(f) else None for f in filas_datos]
                bloques.append(pd.DataFrame(bloque))
                i = j
            else:
                i += 1

        df = pd.concat(bloques, ignore_index=True)
        df["Fecha"] = pd.to_datetime(df["Fecha"])
        for col in df.columns:
            if col != "Fecha":
                df[col] = pd.to_numeric(
                    df[col].astype(str).str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
                    errors="coerce",
                )
        df = df.drop_duplicates(subset="Fecha", keep="last").sort_values("Fecha").reset_index(drop=True)
        return df

    resultados = []
    for letra, nombre_archivo in archivos_fondo.items():
        archivo = _path("valores_2026", nombre_archivo)
        if not os.path.exists(archivo):
            continue
        df_f = cargar_vcf(archivo).set_index("Fecha").sort_index()
        cols_validas = [c for c in AFPS_ACTUALES if c in df_f.columns]
        for afp in cols_validas:
            serie = df_f[afp].dropna()
            if len(serie) < 2:
                continue
            rendimiento_ytd = ((serie.iloc[-1] / serie.iloc[0]) - 1) * 100
            resultados.append({"Fondo": letra, "AFP": afp, "YTD (%)": round(rendimiento_ytd, 2)})
    return pd.DataFrame(resultados)


def ruta_tabla_mortalidad():
    """Ruta al archivo con las tablas RV-2020/CB-2020 (Vejez-Hombres / Vejez-Mujeres).
    Necesario para el Simulador de Pensión (cálculo del CNU actuarial)."""
    return _path("articles-99359_recurso_1.xlsx")


def tabla_mortalidad_disponible():
    return os.path.exists(ruta_tabla_mortalidad())
