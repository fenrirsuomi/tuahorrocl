# Tu ahorro — ¿Qué tan bien cuidan las AFP tu ahorro?

App Streamlit con estilo de landing page que porta `analisis_afp_v16.ipynb`: 23 años de valores cuota de las
7 AFP vigentes (HABITAT, PROVIDA, CUPRUM, PLANVITAL, UNO, CAPITAL, MODELO) y simuladores de ahorro, Cuenta 2,
APV (AFP vs. Fintual y SoyFocus) y pensión con la Ley 21.735.

## Estructura

```
Home.py                 ← punto de entrada: configura la página y la navegación superior (st.navigation)
core/
  datos.py              ← carga y limpieza de los datos crudos (cache_data)
  calculos.py           ← CAGR, drawdown, volatilidad, rentabilidad real, APV comparable
  pension.py            ← motor actuarial: CNU, PGU, BAC, CEV, salud, impuesto único, APV
  tema.py               ← tokens de color, CSS, plantilla Plotly y piezas de interfaz
secciones/
  inicio.py             ← portada
  perspectiva.py  riesgo.py  competencia.py  real.py  comisiones.py  ytd.py          (El pasado)
  interes_compuesto.py  cuenta2.py  apv.py  pension.py                              (El futuro)
static/                 ← tipografías (Bricolage Grotesque, Public Sans; licencia OFL) y favicon
data/                   ← datos de entrada
.streamlit/config.toml  ← tema (colores, tipografías) y static serving
```

## Datos (`data/`)

| Archivo | Uso |
|---|---|
| `Fondo_A..E_Valor_Cuota_Final.csv` | Valor cuota diario por fondo |
| `UF.xlsx` | UF al 31 de diciembre (1980–2025), para nominal vs. real y la portada |
| `UF/UF_2020.csv … UF_2025.csv` | UF diaria: inflación por defecto (CAGR 2020–2025) y ventana APV 2021–2025 |
| `agf/metricas_fondos_2021-2025.csv` | Series APV de Fintual y SoyFocus (retorno real neto) |
| `comision_afp.xlsx` | Comisiones vigentes (obligatoria y voluntaria) |
| `comisiones_afp_historico.xls` | Comisión obligatoria mensual desde 1988 |
| `montos_maximos_minimos.xlsx` | Tope imponible (90 UF) |
| `valores_2026/vcf*.csv` | Valores cuota 2026 para la página «2026 en curso» |
| `articles-99359_recurso_1.xlsx` | Tablas de mortalidad 2020 (Vejez-Hombres / Vejez-Mujeres) |

Para actualizar el año en curso, reemplaza los CSV de `data/valores_2026/` y haz push: el subtítulo toma la
última fecha automáticamente.

## Correr local

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
streamlit run Home.py
```

## Desplegar

Cada `git push` a `main` redespliega en Streamlit Community Cloud (main file: `Home.py`).
