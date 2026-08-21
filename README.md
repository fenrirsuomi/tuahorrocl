# Análisis AFP Chile — App Streamlit

App multipágina que analiza el desempeño histórico del sistema de multifondos AFP en Chile
(2002–2026) y simula ahorro, Cuenta 2, APV y proyección de pensión.

Basada en `analisis_afp_v14.ipynb`.

## Estructura

```
Home.py                    ← página principal
core/
  datos.py                 ← carga y limpieza de todos los datos crudos
  calculos.py               ← CAGR, drawdown, volatilidad, glidepath
  pension.py                ← motor actuarial (PGU, BAC, CEV, impuestos, CNU)
  tema.py                   ← colores por AFP y CSS
pages/                     ← 14 páginas (evolución, ranking, heatmap, simuladores, etc.)
data/                      ← todos los archivos de datos (csv/xlsx/xls)
requirements.txt
.streamlit/config.toml
```

## 1. Subir a GitHub

```bash
cd analisis-afp-chile          # esta carpeta descomprimida
git init
git add .
git commit -m "App AFP Chile v14"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/TU_REPO.git
git push -u origin main
```

Si prefieres no usar terminal: crea un repo nuevo en GitHub (público o privado), y arrastra
todos estos archivos y carpetas en la interfaz web de "Add file → Upload files" (mantén la
estructura de carpetas `core/`, `pages/`, `data/`, `.streamlit/`).

> **Nota:** dos archivos de datos superan el límite de "drag and drop" del uploader web de GitHub
> en algunos navegadores (`comisiones_afp_historico.xls` ~1MB, ningún archivo supera 50MB así que
> no debería haber problema real, pero si falla el upload web usa `git push` por línea de comandos).

## 2. Desplegar en Streamlit Community Cloud

1. Ve a [share.streamlit.io](https://share.streamlit.io) e inicia sesión con GitHub.
2. **New app** → selecciona tu repo, branch `main`.
3. **Main file path:** `Home.py`
4. Deploy. La primera carga puede tardar 1-2 minutos mientras instala `requirements.txt`.

La app queda pública en una URL tipo `https://tu-app.streamlit.app`.

## 3. Actualizar la app después de cambios

Cada `git push` a `main` redespliega automáticamente en Streamlit Community Cloud (puede tardar
uno o dos minutos en reflejarse).

## Datos requeridos (todos ya incluidos en `data/`)

| Archivo | Uso |
|---|---|
| `Fondo_A..E_Valor_Cuota_Final.csv` | Serie histórica valor cuota por Fondo |
| `UF.xlsx` | UF de cierre anual (para deflactar) |
| `comision_afp.xlsx` | Comisiones vigentes (obligatorio, voluntario, montos de pago) |
| `comisiones_afp_historico.xls` | Serie histórica mensual de comisión obligatoria |
| `montos_maximos_minimos.xlsx` | Tope imponible (90 UF) y otros montos legales |
| `Ranking_2020_2025.xlsx` | Ranking de referencia (usado como chequeo de sanidad) |
| `valores_2026/vcf*.csv` | Valores confirmados 2026 para el cálculo YTD |
| `articles-99359_recurso_1.xlsx` | Tablas de mortalidad RV-2020/CB-2020 (Simulador de Pensión) |

Si en algún momento falta `articles-99359_recurso_1.xlsx`, la app entera sigue funcionando:
solo la página **Simulador de Pensión** muestra un aviso en vez de fallar.

## Correr localmente

```bash
pip install -r requirements.txt
streamlit run Home.py
```
