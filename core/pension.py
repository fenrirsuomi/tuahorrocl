"""
Motor de pensión: acumulación (obligatorio + aporte empleador + APV), PGU, BAC,
CEV, impuesto único y CNU actuarial (RV-2020/CB-2020).
Traslado directo de la Sección 12 de analisis_afp_v14.ipynb.

Requiere el archivo data/articles-99359_recurso_1.xlsx con las hojas
'Vejez-Hombres' y 'Vejez-Mujeres' (tablas de mortalidad). Si no está presente,
usar `tabla_mortalidad_disponible()` (core.datos) para desactivar esta página
en la UI en vez de fallar.
"""
import numpy as np
import pandas as pd
import streamlit as st
from openpyxl import load_workbook

from core.datos import AFPS_ACTUALES, ruta_tabla_mortalidad, tope_imponible_mensual
from core.calculos import (
    fondo_generacional_por_edad, cagr_por_fondo_y_afp, promedio_por_fondo,
    aporte_empleador_ci_pct, ANIO_ACTUAL, INICIO_ERA_MODERNA,
)

# --- Constantes base ---
UF_2026 = 40800.0
TOPE_IMPONIBLE_UF = 90.0
CUOTA_MORTUORIA_UF = 15.0
EDAD_MAX_TABLA = 110
TASA_TECNICA = 3.45
EDAD_PGU = 65

PGU_MONTO_MAX = 231732.0
PGU_PB_SUPERIOR = 789139.0
PGU_PB_MAXIMA = 1252602.0

BAC_UF_POR_ANO = 0.1
BAC_TOPE_UF = 2.5
BAC_TOPE_ANOS = 25
BAC_MIN_MUJERES = 10
BAC_MIN_HOMBRES = 20

CEV_PCT_POR_EDAD = {60: 0.05, 61: 0.15, 62: 0.25, 63: 0.50, 64: 0.75, 65: 1.00}
CEV_MIN_UF = 0.25
CEV_TOPE_BASE_UF = 18.0

CRECIMIENTO_SUELDO_PCT = 3.0
CRECIMIENTO_UF_UTM_DEFAULT = 4.1
INFLACION_SIMPLE_DEFAULT = 4.1
ANIOS_COT_SIMPLE_DEFAULT = 30

UTM_2026 = 71649.0
PCT_BONO_A = 0.15
TOPE_BONO_UTM = 6
TOPE_BONO_PESOS = TOPE_BONO_UTM * UTM_2026
TOPE_MENSUAL_B_UF = 50.0
TOPE_MENSUAL_B_PESOS = TOPE_MENSUAL_B_UF * UF_2026

TRAMOS_SII_2026 = [
    (0, 967261.50, 0.0, 0.0),
    (967261.51, 2149470.00, 0.04, 38690.46),
    (2149470.01, 3582450.00, 0.08, 124669.26),
    (3582450.01, 5015430.00, 0.135, 321704.01),
    (5015430.01, 6448410.00, 0.23, 798169.86),
    (6448410.01, 8597880.00, 0.304, 1275352.20),
    (8597880.01, 22211190.00, 0.35, 1670854.68),
    (22211190.01, float("inf"), 0.4, 2781414.18),
]


def fmt_clp(x):
    return f"$ {x:,.0f}".replace(",", ".")


def factor_ajuste_uf_utm(anos, inflacion, crecimiento_uf_utm=CRECIMIENTO_UF_UTM_DEFAULT):
    """Factor que ajusta montos ligados por ley a UF/UTM (PGU, BAC, CEV, bono APV,
    tramos de impuesto) para expresarlos en pesos de HOY."""
    return (1 + crecimiento_uf_utm / 100) ** anos / (1 + inflacion / 100) ** anos


def valor_nominal_futuro_uf(valor_hoy_pesos, anos, crecimiento_uf_utm=CRECIMIENTO_UF_UTM_DEFAULT):
    return valor_hoy_pesos * (1 + crecimiento_uf_utm / 100) ** anos


def fondo_por_edad(edad_actual, edad_jubilacion):
    return fondo_generacional_por_edad(edad_actual, edad_jubilacion)


@st.cache_data(show_spinner=False)
def _tablas_cagr():
    return cagr_por_fondo_y_afp(INICIO_ERA_MODERNA), promedio_por_fondo()


def ret_real_mensual_fondo(afp, fondo, inflacion_pct):
    cagr_tabla, promedio = _tablas_cagr()
    tabla_fondo = cagr_tabla.get(fondo, {})
    nominal_anual = tabla_fondo.get(afp)
    if nominal_anual is None or (isinstance(nominal_anual, float) and np.isnan(nominal_anual)):
        nominal_anual = promedio.get(fondo, 0.0)
    real_anual = (1 + nominal_anual / 100) / (1 + inflacion_pct / 100) - 1
    rm = (1 + real_anual) ** (1 / 12) - 1
    return rm, nominal_anual


# ==============================================================================
# 1. Tablas de mortalidad + CNU
# ==============================================================================
@st.cache_data(show_spinner=False)
def _cargar_qx_2020(sheet):
    path = ruta_tabla_mortalidad()
    wb = load_workbook(path, read_only=True)
    ws = wb[sheet]
    qx = {}
    for r in ws.iter_rows(min_row=4, values_only=True):
        edad, q = r[12], r[13]
        if isinstance(edad, (int, float)) and isinstance(q, (int, float)):
            qx[int(edad)] = float(q)
    return qx


def calcular_cnu_mensual(qx, edad_pension, tasa_tecnica_pct):
    r = tasa_tecnica_pct / 100.0
    v = 1.0 / (1.0 + r)
    lx = {edad_pension: 1.0}
    e = edad_pension
    while e < EDAD_MAX_TABLA:
        lx[e + 1] = lx[e] * (1.0 - qx.get(e, 1.0))
        e += 1
    cnu = 0.0
    A_muerte = 0.0
    prev = 1.0
    for m in range(1, (EDAD_MAX_TABLA - edad_pension) * 12 + 1):
        edad_frac = edad_pension + m / 12.0
        base = int(edad_frac)
        frac = edad_frac - base
        surv = 0.0 if base >= EDAD_MAX_TABLA else lx.get(base, 0.0) * (1.0 - frac * qx.get(base, 1.0))
        disc = v ** (m / 12.0)
        cnu += disc * surv
        A_muerte += disc * max(0.0, prev - surv)
        prev = surv
    return cnu, A_muerte


# ==============================================================================
# 2. Beneficios estatales
# ==============================================================================
def calcular_pgu(pension_base_pesos, factor_ajuste=1.0):
    max_aj = PGU_MONTO_MAX * factor_ajuste
    sup_aj = PGU_PB_SUPERIOR * factor_ajuste
    tope_aj = PGU_PB_MAXIMA * factor_ajuste
    if pension_base_pesos <= sup_aj:
        return max_aj
    if pension_base_pesos >= tope_aj:
        return 0.0
    return max_aj * (tope_aj - pension_base_pesos) / (tope_aj - sup_aj)


def calcular_bac_uf(sexo, anios_cotizados, factor_ajuste=1.0):
    req = BAC_MIN_MUJERES if sexo == "Mujer" else BAC_MIN_HOMBRES
    if anios_cotizados < req:
        return 0.0
    tope_aj = BAC_TOPE_UF * factor_ajuste
    return min(BAC_UF_POR_ANO * min(anios_cotizados, BAC_TOPE_ANOS), tope_aj)


def calcular_cev_uf(saldo_uf, edad_jubilacion, factor_ajuste=1.0):
    qx_m = _cargar_qx_2020("Vejez-Mujeres")
    qx_h = _cargar_qx_2020("Vejez-Hombres")
    cnu_m, A_m = calcular_cnu_mensual(qx_m, edad_jubilacion, TASA_TECNICA)
    cnu_h, A_h = calcular_cnu_mensual(qx_h, edad_jubilacion, TASA_TECNICA)
    pension_mujer = max(0.0, (saldo_uf - CUOTA_MORTUORIA_UF * A_m) / cnu_m)
    pension_hombre = max(0.0, (saldo_uf - CUOTA_MORTUORIA_UF * A_h) / cnu_h)
    tope_base_aj = CEV_TOPE_BASE_UF * factor_ajuste
    cev_min_aj = CEV_MIN_UF * factor_ajuste
    brecha = max(0.0, min(pension_hombre, tope_base_aj) - min(pension_mujer, tope_base_aj))
    pct = CEV_PCT_POR_EDAD.get(edad_jubilacion, 1.0 if edad_jubilacion >= 65 else 0.0)
    return max(cev_min_aj, brecha * pct)


def calcular_impuesto_unico_mensual(renta, factor_ajuste=1.0):
    if renta is None or renta <= 0:
        return 0.0
    for desde, hasta, tasa, rebaja in TRAMOS_SII_2026:
        d, h, reb = desde * factor_ajuste, hasta * factor_ajuste, rebaja * factor_ajuste
        if d <= renta <= h:
            return max(0.0, renta * tasa - reb)
    u = TRAMOS_SII_2026[-1]
    return max(0.0, renta * u[2] - u[3] * factor_ajuste)


def calcular_pension_liquida(pension_autofin, pgu, bac, cev, factor_ajuste=1.0):
    total_bruto = pension_autofin + pgu + bac + cev
    recibe_pgu = pgu > 0
    salud = 0.0 if recibe_pgu else 0.07 * pension_autofin
    base_trib = max(0.0, pension_autofin - salud)
    impuesto = calcular_impuesto_unico_mensual(base_trib, factor_ajuste)
    liquido = total_bruto - salud - impuesto
    return dict(bruto=total_bruto, salud=salud, impuesto=impuesto, liquido=liquido, recibe_pgu=recibe_pgu)


# ==============================================================================
# 3. Comisión APV
# ==============================================================================
def comision_apv_pct(afp, df_comision_voluntaria):
    df = df_comision_voluntaria
    row = df.loc[df["AFP_CODE"] == afp, "Comision"]
    return row.values[0] * 100 if len(row) else 0.0


# ==============================================================================
# 4. Acumulación APV
# ==============================================================================
def simular_apv_glide(sexo, edad, edad_ret, aporte_apv, afp, inflacion, regimen,
                       df_comision_voluntaria, renta_liquida=0, cap_apv_ini=0,
                       crecimiento_uf_utm=CRECIMIENTO_UF_UTM_DEFAULT):
    meses = (edad_ret - edad) * 12
    aporte_uf = aporte_apv / UF_2026
    saldo = cap_apv_ini / UF_2026
    traj = [saldo]
    com_pct = comision_apv_pct(afp, df_comision_voluntaria)
    com_total = 0.0
    bono_total = 0.0
    saldos_ano = []
    anio_contrib = 0
    for m in range(meses):
        fondo = fondo_por_edad(edad + m / 12, edad_ret)
        rm, _ = ret_real_mensual_fondo(afp, fondo, inflacion)
        saldo = saldo * (1 + rm) + aporte_uf
        saldos_ano.append(saldo)
        if (m + 1) % 12 == 0:
            anio_contrib += 1
            com = np.mean(saldos_ano) * (com_pct / 100)
            saldo -= com
            com_total += com
            if regimen == "A":
                factor_bono = factor_ajuste_uf_utm(anio_contrib, inflacion, crecimiento_uf_utm)
                tope_bono_uf_aj = (TOPE_BONO_PESOS * factor_bono) / UF_2026
                bono_anual_uf = min(aporte_apv * 12 * PCT_BONO_A / UF_2026, tope_bono_uf_aj)
                saldo += bono_anual_uf
                bono_total += bono_anual_uf
            saldos_ano = []
        traj.append(saldo)
    res = dict(saldo_uf=saldo, traj_uf=traj, com_total_uf=com_total, bono_total_uf=bono_total,
               com_pct=com_pct, ahorro_trib_anual=0.0, aporte_deducible=0.0)
    if regimen == "B":
        ded = min(aporte_apv, TOPE_MENSUAL_B_PESOS)
        res["aporte_deducible"] = ded
        if renta_liquida:
            ahorro_mes = (calcular_impuesto_unico_mensual(renta_liquida)
                          - calcular_impuesto_unico_mensual(renta_liquida - ded))
            res["ahorro_trib_anual"] = ahorro_mes * 12
    return res


# ==============================================================================
# 5. Simulación combinada (obligatorio + aporte empleador + APV)
# ==============================================================================
def simular_pension(sexo, edad, anios_cotizados, sueldo_imponible, afp, inflacion,
                     edad_jubilacion=65, cap_ini_pesos=0, incluir_aporte_empleador=True,
                     tiene_apv=False, regimen_apv="A", aporte_apv=0, cap_apv_ini=0, renta_liquida=0,
                     crecimiento_uf_utm=CRECIMIENTO_UF_UTM_DEFAULT, df_comision_voluntaria=None):
    edad_ret = edad_jubilacion
    meses = (edad_ret - edad) * 12
    qx = _cargar_qx_2020("Vejez-Hombres" if sexo == "Hombre" else "Vejez-Mujeres")

    tope_imponible_uf = tope_imponible_mensual() / UF_2026

    saldo = cap_ini_pesos / UF_2026
    traj_ob = [saldo]
    tramos = {}
    aporte_emp_total_uf = 0.0
    sueldo_actual = sueldo_imponible
    imp_uf = min(sueldo_actual / UF_2026, tope_imponible_uf)
    for m in range(meses):
        anio = ANIO_ACTUAL + m // 12
        if m > 0 and m % 12 == 0:
            sueldo_actual *= (1 + CRECIMIENTO_SUELDO_PCT / 100)
        imp_uf = min(sueldo_actual / UF_2026, tope_imponible_uf)
        pct_emp = (aporte_empleador_ci_pct(anio) / 100) if incluir_aporte_empleador else 0.0
        aporte_uf = (0.10 + pct_emp) * imp_uf
        aporte_emp_total_uf += pct_emp * imp_uf
        fondo = fondo_por_edad(edad + m / 12, edad_ret)
        rm, nominal = ret_real_mensual_fondo(afp, fondo, inflacion)
        saldo = saldo * (1 + rm) + aporte_uf
        traj_ob.append(saldo)
        t = tramos.setdefault(fondo, {"meses": 0, "nominal": nominal})
        t["meses"] += 1
    saldo_ob = saldo

    cnu, A_muerte = calcular_cnu_mensual(qx, edad_ret, TASA_TECNICA)

    apv = None
    saldo_apv = 0.0
    if tiene_apv and (aporte_apv > 0 or cap_apv_ini > 0):
        apv = simular_apv_glide(sexo, edad, edad_ret, aporte_apv, afp, inflacion, regimen_apv,
                                 df_comision_voluntaria, renta_liquida, cap_apv_ini, crecimiento_uf_utm)
        saldo_apv = apv["saldo_uf"]

    pension_ob_uf = max(0.0, (saldo_ob - CUOTA_MORTUORIA_UF * A_muerte) / cnu)
    pension_apv_uf = saldo_apv / cnu
    pension_autofin_pesos = (pension_ob_uf + pension_apv_uf) * UF_2026

    anos_x = edad_ret - edad
    factor_limites = factor_ajuste_uf_utm(anos_x, inflacion, crecimiento_uf_utm)
    pgu = calcular_pgu(pension_autofin_pesos, factor_limites)
    bac = calcular_bac_uf(sexo, anios_cotizados, factor_limites) * UF_2026
    cev = (calcular_cev_uf(saldo_ob, edad_ret, factor_limites) * UF_2026) if sexo == "Mujer" else 0.0

    tramos_str = " → ".join(
        f"{f} ({tramos[f]['meses'] // 12}a, {tramos[f]['nominal']:.1f}% nom)"
        for f in ["A", "B", "C", "D", "E"] if f in tramos
    )
    total_65 = pension_autofin_pesos + pgu + bac + cev
    return dict(edad_ret=edad_ret, anos=anos_x, meses=meses, anios_cot=anios_cotizados,
                saldo_ob=saldo_ob * UF_2026, saldo_apv=saldo_apv * UF_2026,
                aporte_emp_total=aporte_emp_total_uf * UF_2026,
                cnu=cnu, imp_uf=imp_uf, pension_ob=pension_ob_uf * UF_2026,
                pension_apv=pension_apv_uf * UF_2026, pension_autofin=pension_autofin_pesos,
                pgu=pgu, bac=bac, cev=cev, total_65=total_65, factor_pgu=factor_limites,
                traj_ob=traj_ob, tramos_str=tramos_str, apv=apv, regimen_apv=regimen_apv)
