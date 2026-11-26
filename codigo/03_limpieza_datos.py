# Nombres y apellidos: Nils Georgia Chávez Vílchez
# Código de matrícula: 2024200493L
# Tema N.º 87: Apalancamiento y rentabilidad de las mineras peruanas: descomposición DuPont
# Fecha de extracción: 2026-11-25
"""
03_limpieza_datos.py
Depura los tres crudos, los armoniza a frecuencia TRIMESTRAL y los une por la
llave común (empresa, anio, trimestre):

  datos_crudos_2024200493L.csv  (SMV, scraping)  -> cuentas contables por empresa-trimestre
  api_bcrp_crudo.csv            (BCRP, API)      -> cobre, oro y tipo de cambio (mensual -> trimestral)
  api_yfinance_crudo.csv        (Yahoo, API)     -> precio diario -> retorno trimestral de la acción

Luego calcula el ROE, sus tres componentes DuPont y las variables del modelo,
trata faltantes y valores extremos, y guarda datos_procesados_2024200493L.csv.
"""

import re
import logging
from pathlib import Path

import numpy as np
import pandas as pd

FECHA_INICIO = "2000-01-01"
FECHA_CORTE = "2025-12-31"
CODIGO = "2024200493L"

RAIZ = Path(__file__).resolve().parent.parent
DIR_CRUDOS = RAIZ / "datos_crudos"
DIR_PROC = RAIZ / "datos_procesados"
DIR_PROC.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | 03_limpieza_datos | %(message)s",
    handlers=[logging.FileHandler(RAIZ / "log_ejecucion.txt", encoding="utf-8"),
              logging.StreamHandler()],
)
log = logging.getLogger()

# Cuentas que se toman de la SMV. El nombre de las cuentas cambió con los años
# (plan contable antiguo hasta 2010, NIIF desde 2011, formato actual desde 2016),
# por eso cada variable tiene una LISTA de patrones en orden de prioridad:
# se usa el primero que aparezca en el estado de esa empresa-trimestre.
CUENTAS = {
    "activos": ("situacion_financiera", [r"^total (de )?activos?$"]),
    "pasivos": ("situacion_financiera", [r"^total (de )?pasivos?$"]),
    "patrimonio": ("situacion_financiera", [r"^total patrimonio( neto)?$"]),
    "ingresos": ("resultados", [r"^total de ingresos de actividades ordinarias$",   # 2011-2015
                                r"^ingresos de actividades ordinarias$",            # 2016-2025
                                r"^ventas netas \(ingresos operacionales\)$"]),    # 2000-2010
    "utilidad_neta": ("resultados", [r"^(utilidad|ganancia) \(p[ée]rdida\) neta del ejercicio$"]),
}


def texto_a_numero(valor):
    """Convierte '1,234' -> 1234 y '(5,678)' -> -5678 (los paréntesis son negativos)."""
    if pd.isna(valor):
        return np.nan
    v = str(valor).strip().replace(",", "")
    if v in ("", "-"):
        return np.nan
    negativo = v.startswith("(") and v.endswith(")")
    v = v.strip("()")
    try:
        numero = float(v)
    except ValueError:
        return np.nan
    return -numero if negativo else numero


# ----------------------------------------------------------------------------
# 1. SMV: de formato largo (una fila por cuenta) a una fila por empresa-trimestre
# ----------------------------------------------------------------------------
smv = pd.read_csv(DIR_CRUDOS / f"datos_crudos_{CODIGO}.csv", dtype={"cod_smv": str})
log.info(f"SMV crudo leído: {len(smv)} filas")

# Columna 1 = periodo actual: saldo al cierre (balance) o flujo "Específico" del trimestre (resultados)
smv = smv[smv["num_columna"] == 1].copy()
smv["cuenta_norm"] = (smv["cuenta"].str.lower()
                      .str.replace(r"\s+", " ", regex=True).str.strip())

partes = []
for variable, (estado, patrones) in CUENTAS.items():
    sel = smv[smv["estado"] == estado].copy()
    # prioridad = posición del primer patrón que coincide (99 = ninguno)
    sel["prioridad"] = 99
    for k, patron in reversed(list(enumerate(patrones))):
        sel.loc[sel["cuenta_norm"].str.match(patron), "prioridad"] = k
    sel = sel[sel["prioridad"] < 99]
    # por empresa-trimestre: el patrón de mayor prioridad y, si se repite, la primera fila
    sel = (sel.sort_values(["prioridad", "orden"])
              .groupby(["cod_smv", "anio", "trimestre"]).head(1))
    sel = sel[["cod_smv", "empresa", "anio", "trimestre", "unidad", "valor_texto"]].copy()
    sel[variable] = sel["valor_texto"].map(texto_a_numero)
    partes.append(sel.drop(columns="valor_texto").set_index(
        ["cod_smv", "empresa", "anio", "trimestre", "unidad"]))
panel = pd.concat(partes, axis=1).reset_index()

# Volcan y El Brocal aparecen con un código antiguo y uno vigente. Si un mismo
# trimestre figura con los dos códigos, se conserva el del código vigente.
CODIGOS_ANTIGUOS = {"203", "20084"}
panel["es_antiguo"] = panel["cod_smv"].isin(CODIGOS_ANTIGUOS)
n_antes = len(panel)
panel = (panel.sort_values("es_antiguo")
              .drop_duplicates(["empresa", "anio", "trimestre"], keep="first")
              .drop(columns="es_antiguo"))
log.info(f"Trimestres duplicados por cambio de código SMV eliminados: {n_antes - len(panel)}")

# Moneda de presentación según el encabezado del estado financiero
panel["moneda"] = np.where(panel["unidad"].str.upper().str.contains("DOLAR|DÓLAR"), "USD", "PEN")
log.info(f"SMV: {len(panel)} empresa-trimestres; monedas: {panel['moneda'].value_counts().to_dict()}")

# ----------------------------------------------------------------------------
# 2. BCRP: mensual -> trimestral (promedio de los 3 meses)
# ----------------------------------------------------------------------------
MESES = {"Ene": 1, "Feb": 2, "Mar": 3, "Abr": 4, "May": 5, "Jun": 6,
         "Jul": 7, "Ago": 8, "Sep": 9, "Set": 9, "Oct": 10, "Nov": 11, "Dic": 12}
NOMBRES_BCRP = {"PN01652XM": "cobre", "PN01654XM": "oro", "PN01207PM": "tc"}

bcrp = pd.read_csv(DIR_CRUDOS / "api_bcrp_crudo.csv")
bcrp["valor"] = pd.to_numeric(bcrp["valor"], errors="coerce")       # "n.d." -> NaN
bcrp["anio"] = bcrp["periodo"].str[-4:].astype(int)
bcrp["mes"] = bcrp["periodo"].str[:3].map(MESES)
bcrp["trimestre"] = (bcrp["mes"] - 1) // 3 + 1
bcrp["serie"] = bcrp["codigo_serie"].map(NOMBRES_BCRP)
macro = (bcrp.pivot_table(index=["anio", "trimestre"], columns="serie",
                          values="valor", aggfunc="mean").reset_index())
macro.columns.name = None
macro["cobre"] = macro["cobre"] / 100        # ¢US$/lb -> US$/lb
macro = macro.rename(columns={"cobre": "precio_cobre", "oro": "precio_oro",
                              "tc": "tipo_cambio"})
log.info(f"BCRP: {len(macro)} trimestres armonizados")

# ----------------------------------------------------------------------------
# 3. Yahoo Finance: precio de cierre del último día del trimestre -> retorno trimestral
# ----------------------------------------------------------------------------
yfd = pd.read_csv(DIR_CRUDOS / "api_yfinance_crudo.csv", parse_dates=["Date"])
yfd = yfd.sort_values(["empresa", "Date"])
yfd["anio"] = yfd["Date"].dt.year
yfd["trimestre"] = yfd["Date"].dt.quarter
cierre = yfd.groupby(["empresa", "anio", "trimestre"])["Close"].last().reset_index()
cierre["retorno_accion"] = cierre.groupby("empresa")["Close"].pct_change() * 100
cierre = cierre.rename(columns={"Close": "precio_accion"})
log.info(f"yfinance: {len(cierre)} empresa-trimestres con precio de cierre")

# ----------------------------------------------------------------------------
# 4. Unión por la llave común
# ----------------------------------------------------------------------------
df = panel.merge(macro, on=["anio", "trimestre"], how="left")
df = df.merge(cierre, on=["empresa", "anio", "trimestre"], how="left")
df["periodo"] = df["anio"].astype(str) + "T" + df["trimestre"].astype(str)
df = df[(df["anio"] >= int(FECHA_INICIO[:4])) & (df["anio"] <= int(FECHA_CORTE[:4]))]

# ----------------------------------------------------------------------------
# 5. Variables del estudio
# ----------------------------------------------------------------------------
# Activos en millones de US$ (los estados en soles se convierten con el TC del trimestre)
factor_usd = np.where(df["moneda"] == "USD", 1.0, 1.0 / df["tipo_cambio"])
df["activos_musd"] = df["activos"] / 1000 * factor_usd
df["ln_activos"] = np.log(df["activos_musd"])

# DuPont (trimestral, en porcentaje): ROE = margen x rotación x multiplicador
df["roe"] = df["utilidad_neta"] / df["patrimonio"] * 100
df["roa"] = df["utilidad_neta"] / df["activos"] * 100
df["margen_neto"] = df["utilidad_neta"] / df["ingresos"] * 100
df["rotacion"] = df["ingresos"] / df["activos"]
df["multiplicador"] = df["activos"] / df["patrimonio"]
df["apalancamiento"] = df["pasivos"] / df["patrimonio"]          # deuda / patrimonio
df["ln_cobre"] = np.log(df["precio_cobre"])
df["ln_oro"] = np.log(df["precio_oro"])

# ----------------------------------------------------------------------------
# 6. Faltantes y valores extremos
# ----------------------------------------------------------------------------
n0 = len(df)
faltan = df[["activos", "pasivos", "patrimonio", "ingresos", "utilidad_neta"]].isna().any(axis=1)
log.info(f"Observaciones con alguna cuenta faltante (se eliminan): {int(faltan.sum())}")
df = df[~faltan]
# Con patrimonio negativo el ROE y el multiplicador no tienen interpretación económica:
# la fila se conserva (las cuentas son datos reales de la SMV), pero las razones quedan vacías
# y esas observaciones no entran a la regresión.
neg = df["patrimonio"] <= 0
log.info(f"Observaciones con patrimonio <= 0 (razones -> NaN, se conservan): {int(neg.sum())}")
df.loc[neg, ["roe", "multiplicador", "apalancamiento"]] = np.nan
# Total de activos igual a cero: el estado presentado es inconsistente (error de la
# fuente); la fila se conserva pero sus razones quedan vacías.
sin_activos = df["activos"] <= 0
log.info(f"Observaciones con activos <= 0 (estado inconsistente, razones -> NaN): {int(sin_activos.sum())}")
df.loc[sin_activos, ["roe", "roa", "margen_neto", "rotacion", "multiplicador",
                     "apalancamiento", "activos_musd", "ln_activos"]] = np.nan
sin_ventas = df["ingresos"] <= 0
log.info(f"Observaciones sin ingresos (margen no definido -> NaN): {int(sin_ventas.sum())}")
df.loc[sin_ventas, ["margen_neto"]] = np.nan

# Winsorización al 1 % y 99 % solo para las variables de la regresión (columnas *_w).
# Las razones originales se conservan para que la identidad DuPont siga cumpliéndose.
for v in ["roe", "apalancamiento"]:
    p1, p99 = df[v].quantile([0.01, 0.99])
    n_ext = int(((df[v] < p1) | (df[v] > p99)).sum())
    df[v + "_w"] = df[v].clip(p1, p99)
    log.info(f"Winsorización {v}: p1={p1:.3f}, p99={p99:.3f}, {n_ext} valores recortados")

# ----------------------------------------------------------------------------
# 7. Guardado
# ----------------------------------------------------------------------------
# Orden de columnas: Id, periodo (anio, periodo, trimestre), llave de la empresa y variables.
columnas = ["anio", "periodo", "trimestre", "empresa", "cod_smv", "moneda",
            "activos", "pasivos", "patrimonio", "ingresos", "utilidad_neta",
            "roe", "roa", "margen_neto", "rotacion", "multiplicador", "apalancamiento",
            "activos_musd", "ln_activos", "roe_w", "apalancamiento_w",
            "precio_cobre", "precio_oro", "tipo_cambio", "ln_cobre", "ln_oro",
            "precio_accion", "retorno_accion"]
df = (df[columnas].sort_values(["anio", "trimestre", "empresa"])
        .round(6).reset_index(drop=True))
df.insert(0, "Id", np.arange(1, len(df) + 1))     # identificador correlativo 1, 2, 3, ...
salida = DIR_PROC / f"datos_procesados_{CODIGO}.csv"
# separador punto y coma (;) y punto decimal, para abrirlo bien en Excel en español
df.to_csv(salida, index=False, sep=";", encoding="utf-8")
log.info(f"Procesado guardado: {salida.name} ({len(df)} filas de {n0}, "
         f"{df['empresa'].nunique()} empresas, {df['periodo'].nunique()} trimestres)")
