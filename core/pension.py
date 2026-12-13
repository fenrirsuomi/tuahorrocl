"""
Motor de pensión (sección 9 de analisis_afp_v16.ipynb): acumulación en UF (obligatorio + aporte
del empleador + APV), CNU actuarial con tablas 2020, PGU, BAC, CEV, salud e impuesto único.
Requiere data/articles-99359_recurso_1.xlsx (hojas 'Vejez-Hombres' y 'Vejez-Mujeres').
"""
from functools import lru_cache

import numpy as np
import pandas as pd
import streamlit as st
from openpyxl import load_workbook

from core.datos import AFPS_ACTUALES, ANIO_ACTUAL, ruta_tabla_mortalidad, comision_voluntaria, fondos_apv_agf
from core.calculos import (
    tasa_fondo, fondo_generacional, aporte_empleador_ci_pct, cagr_uf_2020_2025, retorno_real_apv,
)

# --- Indicadores y parámetros legales 2026 ---
UF_2026 = 40_800.0
UTM_2026 = 71_649.0
TASA_APORTE_OBLIGATORIO = 0.10
TOPE_IMPONIBLE_UF = 90.0

PCT_BONO_A = 0.15
TOPE_BONO_PESOS = 6 * UTM_2026
TOPE_MENSUAL_B_PESOS = 50 * UF_2026

TRAMOS_SII_2026 = [   # (hasta, factor, rebaja)
    (967_261.50, 0.0, 0.0),
    (2_149_470.00, 0.04, 38_690.46),
    (3_582_450.00, 0.08, 124_669.26),
    (5_015_430.00, 0.135, 321_704.01),
    (6_448_410.00, 0.23, 798_169.86),
    (8_597_880.00, 0.304, 1_275_352.20),
    (22_211_190.00, 0.35, 1_670_854.68),
    (float("inf"), 0.40, 2_781_414.18),
]

TASA_TECNICA = 3.45
CUOTA_MORTUORIA_UF = 15.0
EDAD_MAX_TABLA = 110
EDAD_PGU = 65

PGU_MONTO_MAX = 231_732.0
PGU_PB_SUPERIOR = 789_139.0
PGU_PB_MAXIMA = 1_252_602.0

BAC_UF_POR_ANO = 0.1
BAC_TOPE_UF = 2.5
BAC_TOPE_ANOS = 25
BAC_MIN_ANOS = {"Mujer": 10, "Hombre": 20}

CEV_PCT_POR_EDAD = {60: 0.05, 61: 0.15, 62: 0.25, 63: 0.50, 64: 0.75, 65: 1.00}
CEV_MIN_UF = 0.25
CEV_TOPE_BASE_UF = 18.0

CRECIMIENTO_SUELDO_PCT = 3.0
ANIOS_COT_SIMPLE_DEFAULT = 30
TASA_SALUD = 0.07


def inflacion_default() -> float:
    """CAGR de la UF 2020-2025: inflación y crecimiento UF/UTM por defecto."""
    return round(cagr_uf_2020_2025(), 2)


def impuesto_unico_mensual(renta, factor_ajuste=1.0):
    if renta is None or renta <= 0:
        return 0.0
    for hasta, factor, rebaja in TRAMOS_SII_2026:
        if renta <= hasta * factor_ajuste:
            return max(0.0, renta * factor - rebaja * factor_ajuste)
    return 0.0


def factor_ajuste_uf_utm(anos, inflacion, crecimiento_uf_utm):
    """Factor para expresar en pesos de HOY montos atados a UF/UTM (PGU, BAC, CEV, bono APV, tramos)."""
    return (1 + crecimiento_uf_utm / 100) ** anos / (1 + inflacion / 100) ** anos


def valor_nominal_futuro_uf(valor_hoy_pesos, anos, crecimiento_uf_utm):
    return valor_hoy_pesos * (1 + crecimiento_uf_utm / 100) ** anos


def ret_real_mensual_fondo(afp, fondo, inflacion_pct):
    nominal = tasa_fondo(afp, fondo)
    real_anual = (1 + nominal / 100) / (1 + inflacion_pct / 100) - 1
    return (1 + real_anual) ** (1 / 12) - 1, nominal


# ------------------------------------------------------------------------------
# Tablas de mortalidad y CNU
# ------------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def _qx(hoja: str) -> dict:
    ws = load_workbook(ruta_tabla_mortalidad(), read_only=True)[hoja]
    qx = {}
    for fila in ws.iter_rows(min_row=4, values_only=True):
        edad, q = fila[12], fila[13]
        if isinstance(edad, (int, float)) and isinstance(q, (int, float)):
            qx[int(edad)] = float(q)
    return qx


def _calcular_cnu(qx, edad_pension, tasa_tecnica_pct):
    v = 1.0 / (1.0 + tasa_tecnica_pct / 100.0)
    lx = {edad_pension: 1.0}
    for e in range(edad_pension, EDAD_MAX_TABLA):
        lx[e + 1] = lx[e] * (1.0 - qx.get(e, 1.0))
    cnu = a_muerte = 0.0
    previa = 1.0
    for m in range(1, (EDAD_MAX_TABLA - edad_pension) * 12 + 1):
        edad_frac = edad_pension + m / 12.0
        base, frac = int(edad_frac), edad_frac - int(edad_frac)
        surv = 0.0 if base >= EDAD_MAX_TABLA else lx.get(base, 0.0) * (1.0 - frac * qx.get(base, 1.0))
        desc = v ** (m / 12.0)
        cnu += desc * surv
        a_muerte += desc * max(0.0, previa - surv)
        previa = surv
    return cnu, a_muerte


@lru_cache(maxsize=None)
def cnu_por_sexo(sexo, edad_pension, tasa_tecnica_pct=TASA_TECNICA):
    hoja = "Vejez-Hombres" if sexo == "Hombre" else "Vejez-Mujeres"
    return _calcular_cnu(_qx(hoja), edad_pension, tasa_tecnica_pct)


# ------------------------------------------------------------------------------
# Beneficios estatales
# ------------------------------------------------------------------------------
def calcular_pgu(pension_base, factor=1.0):
    maximo, umbral, tope = PGU_MONTO_MAX * factor, PGU_PB_SUPERIOR * factor, PGU_PB_MAXIMA * factor
    if pension_base <= umbral:
        return maximo
    if pension_base >= tope:
        return 0.0
    return maximo * (tope - pension_base) / (tope - umbral)


def calcular_bac_uf(sexo, anios_cotizados, factor=1.0):
    if anios_cotizados < BAC_MIN_ANOS[sexo]:
        return 0.0
    return min(BAC_UF_POR_ANO * min(anios_cotizados, BAC_TOPE_ANOS), BAC_TOPE_UF * factor)


def calcular_cev_uf(saldo_uf, edad_jubilacion, factor=1.0):
    pension = {}
    for sexo in ("Mujer", "Hombre"):
        cnu, a_m = cnu_por_sexo(sexo, edad_jubilacion)
        pension[sexo] = max(0.0, (saldo_uf - CUOTA_MORTUORIA_UF * a_m) / cnu)
    tope = CEV_TOPE_BASE_UF * factor
    brecha = max(0.0, min(pension["Hombre"], tope) - min(pension["Mujer"], tope))
    pct = CEV_PCT_POR_EDAD.get(edad_jubilacion, 1.0 if edad_jubilacion >= 65 else 0.0)
    return max(CEV_MIN_UF * factor, brecha * pct)


def calcular_pension_liquida(pension_autofin, pgu, bac, cev, factor=1.0):
    bruto = pension_autofin + pgu + bac + cev
    recibe_pgu = pgu > 0
    salud = 0.0 if recibe_pgu else TASA_SALUD * pension_autofin
    impuesto = impuesto_unico_mensual(max(0.0, pension_autofin - salud), factor)
    return dict(bruto=bruto, salud=salud, impuesto=impuesto, liquido=bruto - salud - impuesto,
                recibe_pgu=recibe_pgu)


# ------------------------------------------------------------------------------
# APV (fondo fijo, rentabilidad real 2021-2025 comparable entre administradoras)
# ------------------------------------------------------------------------------
def comision_apv_pct(institucion):
    """Fintual/SoyFocus -> 0: su valor cuota ya viene neto de la remuneración."""
    return comision_voluntaria().get(institucion, 0.0) * 100


def simular_apv(edad, edad_ret, aporte_apv, institucion, inflacion, regimen, renta_liquida=0,
                cap_apv_ini=0, crecimiento_uf_utm=None, fondo_apv=None):
    crecimiento_uf_utm = inflacion_default() if crecimiento_uf_utm is None else crecimiento_uf_utm
    fondo_apv = fondo_apv or "A"
    real_anual = retorno_real_apv(institucion, fondo_apv)
    rm = (1 + real_anual / 100) ** (1 / 12) - 1
    meses = (edad_ret - edad) * 12
    aporte_uf, saldo = aporte_apv / UF_2026, cap_apv_ini / UF_2026
    traj, saldos_ano = [saldo], []
    com_pct = comision_apv_pct(institucion)
    com_total = bono_total = 0.0
    for m in range(meses):
        saldo = saldo * (1 + rm) + aporte_uf
        saldos_ano.append(saldo)
        if (m + 1) % 12 == 0:
            com = np.mean(saldos_ano) * com_pct / 100
            saldo -= com
            com_total += com
            if regimen == "A":
                tope_uf = TOPE_BONO_PESOS * factor_ajuste_uf_utm((m + 1) // 12, inflacion, crecimiento_uf_utm) / UF_2026
                bono = min(aporte_apv * 12 * PCT_BONO_A / UF_2026, tope_uf)
                saldo += bono
                bono_total += bono
            saldos_ano = []
        traj.append(saldo)
    es_agf = institucion in fondos_apv_agf()
    res = dict(saldo_uf=saldo, traj_uf=traj, com_total_uf=com_total, bono_total_uf=bono_total,
               com_pct=com_pct, ahorro_trib_anual=0.0, aporte_deducible=0.0, institucion=institucion,
               es_agf=es_agf, real_anual=real_anual,
               fondo_desc=fondo_apv.split(" - ")[0] if es_agf else f"Fondo {fondo_apv}")
    if regimen == "B":
        deducible = min(aporte_apv, TOPE_MENSUAL_B_PESOS)
        res["aporte_deducible"] = deducible
        if renta_liquida:
            res["ahorro_trib_anual"] = 12 * (impuesto_unico_mensual(renta_liquida)
                                             - impuesto_unico_mensual(renta_liquida - deducible))
    return res


# ------------------------------------------------------------------------------
# Simulación combinada
# ------------------------------------------------------------------------------
def simular_pension(sexo, edad, anios_cotizados, sueldo_imponible, afp, inflacion,
                    edad_jubilacion=65, cap_ini_pesos=0, incluir_aporte_empleador=True,
                    tiene_apv=False, regimen_apv="A", aporte_apv=0, cap_apv_ini=0, renta_liquida=0,
                    crecimiento_uf_utm=None, institucion_apv=None, fondo_apv=None):
    crecimiento_uf_utm = inflacion_default() if crecimiento_uf_utm is None else crecimiento_uf_utm
    edad_ret = edad_jubilacion
    meses = (edad_ret - edad) * 12

    saldo = cap_ini_pesos / UF_2026
    traj_ob, tramos = [saldo], {}
    aporte_emp_total_uf = 0.0
    sueldo = sueldo_imponible
    imp_uf = min(sueldo / UF_2026, TOPE_IMPONIBLE_UF)
    for m in range(meses):
        if m > 0 and m % 12 == 0:
            sueldo *= 1 + CRECIMIENTO_SUELDO_PCT / 100
        imp_uf = min(sueldo / UF_2026, TOPE_IMPONIBLE_UF)
        pct_emp = aporte_empleador_ci_pct(ANIO_ACTUAL + m // 12) / 100 if incluir_aporte_empleador else 0.0
        aporte_emp_total_uf += pct_emp * imp_uf
        fondo = fondo_generacional(edad + m // 12, edad_ret)
        rm, nominal = ret_real_mensual_fondo(afp, fondo, inflacion)
        saldo = saldo * (1 + rm) + (TASA_APORTE_OBLIGATORIO + pct_emp) * imp_uf
        traj_ob.append(saldo)
        tramos.setdefault(fondo, {"meses": 0, "nominal": nominal})["meses"] += 1
    saldo_ob = saldo

    apv, saldo_apv = None, 0.0
    if tiene_apv and (aporte_apv > 0 or cap_apv_ini > 0):
        apv = simular_apv(edad, edad_ret, aporte_apv, institucion_apv or afp, inflacion, regimen_apv,
                          renta_liquida, cap_apv_ini, crecimiento_uf_utm, fondo_apv)
        saldo_apv = apv["saldo_uf"]

    cnu, a_muerte = cnu_por_sexo(sexo, edad_ret)
    pension_ob_uf = max(0.0, (saldo_ob - CUOTA_MORTUORIA_UF * a_muerte) / cnu)
    pension_apv_uf = saldo_apv / cnu
    pension_autofin = (pension_ob_uf + pension_apv_uf) * UF_2026

    anos = edad_ret - edad
    factor = factor_ajuste_uf_utm(anos, inflacion, crecimiento_uf_utm)
    pgu = calcular_pgu(pension_autofin, factor)
    bac = calcular_bac_uf(sexo, anios_cotizados, factor) * UF_2026
    cev = calcular_cev_uf(saldo_ob, edad_ret, factor) * UF_2026 if sexo == "Mujer" else 0.0

    tramos_txt = ", ".join(f"{f} {tramos[f]['meses'] // 12} años" for f in "ABCDE" if f in tramos)
    return dict(edad_ret=edad_ret, anos=anos, meses=meses, anios_cot=anios_cotizados,
                saldo_ob=saldo_ob * UF_2026, saldo_apv=saldo_apv * UF_2026,
                aporte_emp_total=aporte_emp_total_uf * UF_2026, cnu=cnu, imp_uf=imp_uf,
                pension_ob=pension_ob_uf * UF_2026, pension_apv=pension_apv_uf * UF_2026,
                pension_autofin=pension_autofin, pgu=pgu, bac=bac, cev=cev,
                total=pension_autofin + pgu + bac + cev, factor=factor,
                traj_ob=traj_ob, tramos_txt=tramos_txt, apv=apv, regimen_apv=regimen_apv)


def comparar_afp_obligatorio(params: dict) -> pd.DataFrame:
    """El mismo afiliado en las 7 AFP (solo cuenta obligatoria)."""
    from core.datos import comision_obligatoria, tope_imponible_mensual
    com = comision_obligatoria()
    sueldo_cotiza = min(params["sueldo_imponible"], tope_imponible_mensual())
    filas = []
    for afp in AFPS_ACTUALES:
        r = simular_pension(**(params | dict(afp=afp, tiene_apv=False)))
        filas.append(dict(AFP=afp, Saldo=r["saldo_ob"], Pension=r["pension_ob"],
                          Comision_mes=com.get(afp, np.nan) * sueldo_cotiza))
    return pd.DataFrame(filas).sort_values("Saldo", ascending=False).reset_index(drop=True)
