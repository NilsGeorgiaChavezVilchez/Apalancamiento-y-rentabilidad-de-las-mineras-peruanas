# Nombres y apellidos: Nils Georgia Chávez Vílchez
# Código de matrícula: 2024200493L
# Tema N.º 87: Apalancamiento y rentabilidad de las mineras peruanas: descomposición DuPont
# Fecha de extracción: 2026-11-25
"""
04_analisis.py
Genera, solo a partir de datos_procesados_2024200493L.csv, todas las tablas y
figuras del artículo y las guarda en /salidas (tablas en .csv y .tex, figuras en .png).

Modelo base (panel de empresas mineras i y trimestres t):
    ROE_it = a_i + b1*DeudaPatrimonio_it + b2*ln(Cobre)_t + b3*ln(Activos)_it
                 + b4*TipoCambio_t  (Modelo 1)   ó   + b4*ln(Oro)_t  (Modelo 2)  + e_it

Ruta del análisis:
  0. Clasificación de las variables (endógena, explicativa, exógenas, control,
     instrumentos) y auditoría de calidad de la base.
  A. Descriptivos: estadísticos, DuPont por empresa, correlaciones y descomposición
     de la varianza del ROE en sus tres componentes DuPont.
  B. Pruebas previas: multicolinealidad (VIF) y raíz unitaria (ADF y Fisher-ADF de panel).
  C. Elección del estimador: MCO agrupado vs efectos fijos (prueba F),
     MCO agrupado vs efectos aleatorios (Breusch-Pagan LM) y fijos vs aleatorios (Hausman).
  D. Diagnóstico de los residuos: heterocedasticidad por grupos (Wald modificado),
     autocorrelación (Wooldridge), dependencia transversal (Pesaran CD) y normalidad (Jarque-Bera).
  D2. Endogeneidad del apalancamiento: causalidad de Granger en panel, efectos fijos con
     variables instrumentales (Wu-Hausman, Sargan) y modelo dinámico de Anderson-Hsiao.
  Canales DuPont: regresiones con margen, rotación y multiplicador como DEPENDIENTES.
  E. Robustez: errores Driscoll-Kraay, ROE sin winsorizar, ROA, regresores rezagados,
     modelo dinámico, submuestras, efectos temporales, efecto palanca y tipo de metal.
  F. Bootstrap por bloques de empresa (1000 réplicas) de los coeficientes.
  G. Simulación de Monte Carlo (10 000 trayectorias del cobre para 2026) que se pasan por
     el modelo para obtener la distribución del ROE y la probabilidad de pérdidas.
Semilla aleatoria: 493 (últimos cuatro dígitos del código de matrícula, 0493).

Los componentes DuPont (margen, rotación, multiplicador) se usan solo de forma
descriptiva: NUNCA entran como regresores, porque su producto es el propio ROE.
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")                     # genera imágenes sin abrir ventanas
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.tsa.stattools import adfuller
from statsmodels.stats.diagnostic import het_breuschpagan
from linearmodels.iv import IV2SLS
from linearmodels.panel import PanelOLS, PooledOLS, RandomEffects

FECHA_INICIO = "2000-01-01"
FECHA_CORTE = "2025-12-31"
CODIGO = "2024200493L"

RAIZ = Path(__file__).resolve().parent.parent
DIR_SAL = RAIZ / "salidas"
DIR_SAL.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | 04_analisis | %(message)s",
    handlers=[logging.FileHandler(RAIZ / "log_ejecucion.txt", encoding="utf-8"),
              logging.StreamHandler()],
)
log = logging.getLogger()

# ----------------------------------------------------------------------------
# 0. Datos, nombres legibles y estilo de las figuras
# ----------------------------------------------------------------------------
df = pd.read_csv(RAIZ / "datos_procesados" / f"datos_procesados_{CODIGO}.csv", sep=";")
df["fecha"] = pd.PeriodIndex.from_fields(year=df["anio"], quarter=df["trimestre"],
                                         freq="Q").to_timestamp(how="start")
df["t"] = df["anio"] * 4 + df["trimestre"]          # contador de trimestres (para rezagos)
df = df.sort_values(["empresa", "t"]).reset_index(drop=True)
log.info(f"Procesado leído: {len(df)} filas, {df['empresa'].nunique()} empresas")

ETIQUETAS = {"roe_w": "ROE (%)", "roe": "ROE sin winsorizar (%)", "roa": "ROA (%)",
             "apalancamiento_w": "Deuda / patrimonio", "ln_cobre": "ln(precio del cobre)",
             "ln_oro": "ln(precio del oro)", "ln_activos": "ln(activos)",
             "tipo_cambio": "Tipo de cambio", "roe_w_l1": "ROE (t-1)",
             "apalancamiento_w_l1": "Deuda / patrimonio (t-1)", "ln_activos_l1": "ln(activos) (t-1)",
             "ln_cobre_x_cuprifera": "ln(cobre) x cuprífera", "ln_oro_x_aurifera": "ln(oro) x aurífera",
             "apal_x_cobre": "Deuda/patrimonio x ln(cobre) centrado",
             "apalancamiento_w2": "(Deuda / patrimonio)^2",
             "d_ln_cobre": "Var. ln(cobre)", "d_ln_oro": "Var. ln(oro)", "d_tipo_cambio": "Var. tipo de cambio",
             "roe_w_l2": "ROE (t-2)", "roe_w_l3": "ROE (t-3)", "roe_w_l4": "ROE (t-4)",
             "apalancamiento_w_l2": "Deuda / patrimonio (t-2)", "apalancamiento_w_l3": "Deuda / patrimonio (t-3)",
             "apalancamiento_w_l4": "Deuda / patrimonio (t-4)",
             "d_roe_w_l1": "Var. ROE (t-1)", "d_apalancamiento_w": "Var. deuda / patrimonio",
             "d_ln_cobre_f": "Var. ln(cobre)", "d_ln_activos_f": "Var. ln(activos)",
             "d_tipo_cambio_f": "Var. tipo de cambio", "retorno_accion": "Retorno de la acción (%)"}

# Empresas retiradas de la SMV y clasificación por metal principal (para robustez y heterogeneidad)
RETIRADAS = ["RAURA", "CONDESTABLE", "YANACOCHA", "GOLD FIELDS LA CIMA"]
CUPRIFERAS = ["CERRO VERDE", "SOUTHERN PERU", "CONDESTABLE"]
AURIFERAS = ["BUENAVENTURA", "PODEROSA", "YANACOCHA", "GOLD FIELDS LA CIMA"]
df["cuprifera"] = df["empresa"].isin(CUPRIFERAS).astype(int)
df["aurifera"] = df["empresa"].isin(AURIFERAS).astype(int)
df["ln_cobre_x_cuprifera"] = df["ln_cobre"] * df["cuprifera"]
df["ln_oro_x_aurifera"] = df["ln_oro"] * df["aurifera"]

# Efecto palanca: interacción del apalancamiento con el ciclo del cobre (ln cobre centrado
# en su media, para que el coeficiente de deuda/patrimonio se lea "a precio promedio").
df["apal_x_cobre"] = df["apalancamiento_w"] * (df["ln_cobre"] - df["ln_cobre"].mean())
df["apalancamiento_w2"] = df["apalancamiento_w"] ** 2     # no linealidad (teoría del trade-off)

# Variables macro en primeras diferencias (los precios y el TC tienen raíz unitaria en niveles)
macro_d = (df.groupby("t")[["ln_cobre", "ln_oro", "tipo_cambio"]].first().sort_index().diff()
             .rename(columns=lambda c: "d_" + c))
df = df.merge(macro_d, left_on="t", right_index=True, how="left")

# Rezagos de un trimestre: solo válidos si el trimestre anterior existe en la base
consecutivo = df.groupby("empresa")["t"].diff() == 1
for v in ["roe_w", "apalancamiento_w", "ln_activos"]:
    df[v + "_l1"] = df.groupby("empresa")[v].shift(1).where(consecutivo)

# Paleta coherente para todas las figuras (azul = ROE/empresas, naranja = cobre, verde agua = oro)
AZUL, AZUL_CLARO, NARANJA, VERDE = "#1f6fd1", "#cfe2fa", "#f47230", "#00a888"
ROJO, GRIS, GRIS_CLARO, TINTA = "#d64545", "#8c8c8c", "#e9e9e9", "#222222"
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)   # sin avisos de fuentes
plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.facecolor": "white",
    # Calibri en Windows; Carlito (equivalente libre) o DejaVu en otros sistemas
    "font.family": "sans-serif", "font.sans-serif": ["Calibri", "Carlito", "Segoe UI", "DejaVu Sans"],
    "font.size": 10.5, "axes.titlesize": 11.5, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.titlepad": 8, "axes.labelcolor": TINTA,
    "axes.labelsize": 10, "axes.edgecolor": "#c4c4c4", "axes.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRIS_CLARO, "grid.linewidth": 0.7,
    "xtick.color": "#555555", "ytick.color": "#555555", "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5, "legend.frameon": False, "legend.fontsize": 9.5,
    "lines.solid_capstyle": "round",
})
FUENTE = "Fuente: SMV, BCRP y Yahoo Finance. Elaboración propia."
SEMILLA = 493        # últimos cuatro dígitos del código de matrícula 2024200493L (0493)


def guardar_tabla(tabla, nombre, indice=True):
    """Guarda una tabla en CSV y en LaTeX (para pegarla en el artículo)."""
    tabla.to_csv(DIR_SAL / f"{nombre}.csv", encoding="utf-8", index=indice)
    tabla.to_latex(DIR_SAL / f"{nombre}.tex", index=indice, float_format="%.3f")


def encabezado(fig, titulo, subtitulo):
    """Título y subtítulo alineados a la izquierda, sobre toda la figura."""
    fig.subplots_adjust(top=0.85)          # deja espacio arriba para el título
    fig.text(0.0, 0.985, titulo, fontsize=14, fontweight="bold", color=TINTA, ha="left",
             va="top", transform=fig.transFigure)
    fig.text(0.0, 0.935, subtitulo, fontsize=10.5, color="#555555", ha="left",
             va="top", transform=fig.transFigure)


def guardar_figura(fig, nombre, nota=""):
    """Agrega la nota de fuente y guarda la figura en alta resolución."""
    texto = FUENTE + (f" {nota}" if nota else "")
    fig.text(0.0, -0.02, texto, fontsize=8.5, color="#777777", ha="left", va="top",
             transform=fig.transFigure)
    fig.savefig(DIR_SAL / f"{nombre}.png")
    plt.close(fig)


def eventos(ax, texto=True):
    """Sombrea episodios clave para la minería: crisis financiera 2008-09 y COVID-19."""
    for ini, fin, etiqueta in [("2008-07-01", "2009-03-31", "Crisis\nfinanciera"),
                               ("2020-01-01", "2020-06-30", "COVID-19")]:
        ax.axvspan(pd.Timestamp(ini), pd.Timestamp(fin), color="#f2f2f2", zorder=0)
        if texto:
            ax.text(pd.Timestamp(ini), 1.0, " " + etiqueta, transform=ax.get_xaxis_transform(),
                    fontsize=8, color="#777777", va="top", ha="left")


def estrellas(p):
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""


def conclusion(p, si_rechaza, si_no):
    return si_rechaza if p < 0.05 else si_no


def columna_resultado(res, variables, extra):
    """Arma la columna de una tabla de regresión: coeficiente con estrellas y (error estándar)."""
    col = {}
    for v in variables:
        if v in res.params.index:
            col[ETIQUETAS.get(v, v)] = f"{res.params[v]:.3f}{estrellas(res.pvalues[v])}"
            col[ETIQUETAS.get(v, v) + " "] = f"({res.std_errors[v]:.3f})"
    col["Observaciones"] = f"{int(res.nobs)}"
    col.update(extra)
    return col


def tabla_regresiones(columnas):
    """Une varias columnas de resultados en una tabla con las filas en orden."""
    tabla = pd.DataFrame(columnas)
    filas_coef = [f for f in tabla.index if f not in ("Observaciones", "Empresas", "R2 within",
                                                       "R2", "Efectos", "Errores estándar")]
    resto = [f for f in ["Observaciones", "Empresas", "R2 within", "R2", "Efectos",
                         "Errores estándar"] if f in tabla.index]
    return tabla.reindex(filas_coef + resto).fillna("")


def ef_dk(datos, dep, X, efectos_tiempo=False):
    """Efectos fijos de empresa con errores Driscoll-Kraay (robustos a heterocedasticidad,
    autocorrelación y dependencia transversal)."""
    m = datos[[dep] + X].dropna()
    return PanelOLS(m[dep], m[X], entity_effects=True,
                    time_effects=efectos_tiempo).fit(cov_type="kernel", kernel="bartlett")


def rezago(v, k):
    """Rezago k de la variable v dentro de cada empresa (vacío si faltan trimestres intermedios)."""
    previo = df.groupby("empresa")[v].shift(k)
    t_previo = df.groupby("empresa")["t"].shift(k)
    return previo.where(df["t"] - t_previo == k)


def matriz_correlacion(datos, metodo):
    """Correlaciones por pares con estrellas de significancia (Pearson o Spearman)."""
    cols = datos.columns
    salida = pd.DataFrame("", index=cols, columns=cols)
    f = stats.pearsonr if metodo == "pearson" else stats.spearmanr
    for a in cols:
        for b in cols:
            if a == b:
                salida.loc[a, b] = "1"
                continue
            par = datos[[a, b]].dropna()
            r, pv = f(par[a], par[b])
            salida.loc[a, b] = f"{r:.3f}{estrellas(pv)}"
    return salida


# Rezagos adicionales para las pruebas de endogeneidad y causalidad
for v in ["roe_w", "apalancamiento_w"]:
    for k in range(1, 5):
        df[f"{v}_l{k}"] = rezago(v, k)
for v in ["ln_cobre", "ln_activos", "tipo_cambio"]:
    df[f"d_{v}_f"] = df[v] - rezago(v, 1)          # primera diferencia dentro de la empresa
df["d_roe_w"] = df["roe_w"] - df["roe_w_l1"]
df["d_roe_w_l1"] = df["roe_w_l1"] - df["roe_w_l2"]
df["d_apalancamiento_w"] = df["apalancamiento_w"] - df["apalancamiento_w_l1"]

panel = df.set_index(["empresa", "fecha"])
X1 = ["apalancamiento_w", "ln_cobre", "ln_activos", "tipo_cambio"]     # Modelo 1
X2 = ["apalancamiento_w", "ln_cobre", "ln_activos", "ln_oro"]          # Modelo 2
base = panel[["roe_w"] + X1 + ["ln_oro"]].dropna()                     # misma muestra en ambos
log.info(f"Muestra de estimación: {len(base)} observaciones")

# ============================================================================
# 0. CLASIFICACIÓN DE LAS VARIABLES Y AUDITORÍA DE LA BASE
# ============================================================================
# Tabla 1. Tipo de cada variable en el modelo y por qué
t01 = pd.DataFrame([
    ["ROE (roe_w)", "Endógena (dependiente)", "SMV",
     "Es lo que el estudio quiere explicar: la rentabilidad para el accionista."],
    ["Deuda / patrimonio (apalancamiento_w)", "Explicativa principal (posible endógena)", "SMV",
     "Variable de interés del tema. La decide la empresa y puede responder a su ROE pasado "
     "(jerarquía financiera); por eso se prueba su endogeneidad (tablas 13 a 15)."],
    ["ln(precio del cobre)", "Exógena", "BCRP",
     "Precio fijado en la Bolsa de Metales de Londres; las mineras peruanas son tomadoras de precio."],
    ["ln(precio del oro)", "Exógena (especificación alternativa)", "BCRP",
     "Precio internacional; relevante para las auríferas. Sustituye al tipo de cambio en el Modelo 2."],
    ["Tipo de cambio", "Exógena (control macro)", "BCRP",
     "Lo determina el mercado cambiario, no una minera; afecta costos en soles e ingresos en dólares."],
    ["ln(activos)", "Control (predeterminada)", "SMV + BCRP",
     "Tamaño de la empresa: economías de escala y acceso al crédito."],
    ["Margen, rotación y multiplicador", "Descriptivas (identidad DuPont)", "SMV",
     "Su producto es el ROE; nunca entran como regresores. Se usan como variables dependientes "
     "en la tabla 16 para ver por qué canal actúan los determinantes."],
    ["ROA", "Dependiente alternativa (robustez)", "SMV", "Rentabilidad del activo, sin el efecto de la deuda."],
    ["ROE (t-1)", "Rezago de la endógena", "SMV", "Captura la persistencia de la rentabilidad (modelo dinámico)."],
    ["Deuda / patrimonio (t-2, t-3)", "Instrumentos", "SMV",
     "Valores pasados de la deuda: relacionados con la deuda actual, pero no con el choque actual del ROE."],
    ["Retorno de la acción", "Validación de mercado", "Yahoo Finance",
     "Contrasta la rentabilidad contable con la valoración bursátil."],
], columns=["Variable", "Tipo", "Fuente", "Justificación"])
guardar_tabla(t01, "tabla01_clasificacion_variables", indice=False)

# Tabla 2. Auditoría de la base: comprobaciones de calidad sobre los datos procesados
duplicados = int(df.duplicated(["empresa", "anio", "trimestre"]).sum())
dif_contable = ((df["activos"] - df["pasivos"] - df["patrimonio"]).abs()
                / df["activos"].where(df["activos"] > 0))
error_dupont = (df["margen_neto"] * df["rotacion"] * df["multiplicador"] - df["roe"]).abs()
t02 = pd.DataFrame([
    ["Observaciones empresa-trimestre", len(df)],
    ["Empresas", df["empresa"].nunique()],
    ["Trimestres (2000T1-2025T4)", df["periodo"].nunique()],
    ["Filas duplicadas (empresa, año, trimestre)", duplicados],
    ["Identidad contable activos = pasivos + patrimonio: desvío máximo (%)", round(100 * dif_contable.max(), 4)],
    ["Filas con desvío contable mayor a 1 %", int((dif_contable > 0.01).sum())],
    ["Identidad DuPont: error máximo absoluto (p.p.)", round(error_dupont.max(), 4)],
    ["Filas con patrimonio negativo (ROE no definido)", int((df["patrimonio"] <= 0).sum())],
    ["Filas con activos en cero (inconsistencia de la fuente)", int((df["activos"] <= 0).sum())],
    ["Filas con ingresos nulos o negativos (margen no definido)", int((df["ingresos"] <= 0).sum())],
    ["Observaciones utilizables en la regresión base", len(base)],
    ["Observaciones con retorno de la acción (Yahoo Finance)", int(df["retorno_accion"].notna().sum())],
], columns=["Comprobación", "Resultado"])
t02["Resultado"] = t02["Resultado"].map(lambda x: f"{x:g}")      # enteros sin ".0"
guardar_tabla(t02, "tabla02_auditoria_base", indice=False)
log.info(f"Auditoría: duplicados={duplicados}, desvío contable máx={100 * dif_contable.max():.4f} %")

# ============================================================================
# A. DESCRIPTIVOS
# ============================================================================
# Tabla 3. Estadísticos descriptivos
variables = {"roe": "ROE trimestral (%)", "roa": "ROA trimestral (%)",
             "margen_neto": "Margen neto (%)", "rotacion": "Rotación de activos (veces)",
             "multiplicador": "Multiplicador de capital (veces)",
             "apalancamiento": "Deuda / patrimonio (veces)",
             "activos_musd": "Activos totales (millones US$)",
             "precio_cobre": "Precio del cobre (US$/lb)", "precio_oro": "Precio del oro (US$/oz)",
             "tipo_cambio": "Tipo de cambio (S/ por US$)",
             "retorno_accion": "Retorno trimestral de la acción (%)"}
t1 = df[list(variables)].describe(percentiles=[0.25, 0.5, 0.75]).T
t1 = t1[["count", "mean", "std", "min", "25%", "50%", "75%", "max"]]
t1.columns = ["N", "Media", "Desv. est.", "Mínimo", "P25", "Mediana", "P75", "Máximo"]
t1["Asimetría"] = df[list(variables)].skew()
t1.index = [variables[v] for v in t1.index]
guardar_tabla(t1.round(3), "tabla03_descriptivos")

# Tabla 4. Descomposición DuPont promedio por empresa
t2 = (df.groupby("empresa")
        .agg(N=("roe", "count"), Periodo=("periodo", lambda s: f"{s.min()}-{s.max()}"),
             Cobertura=("t", lambda s: round(100 * len(s) / (s.max() - s.min() + 1), 1)),
             ROE=("roe", "mean"), Margen=("margen_neto", "mean"), Rotacion=("rotacion", "mean"),
             Multiplicador=("multiplicador", "mean"), Deuda_patrimonio=("apalancamiento", "mean"),
             Moneda=("moneda", lambda s: "/".join(sorted(s.unique()))))
        .sort_values("ROE", ascending=False).round(3))
guardar_tabla(t2, "tabla04_dupont_por_empresa")
chequeo = df["margen_neto"] * df["rotacion"] * df["multiplicador"] - df["roe"]
log.info(f"Identidad DuPont: error máximo absoluto = {np.nanmax(np.abs(chequeo)):.2e}")

# Tablas 5 y 6. Correlaciones de Pearson (lineal) y de Spearman (por rangos, robusta a
# valores extremos), con estrellas de significancia. Incluyen el retorno bursátil (Yahoo Finance).
corr_vars = ["roe_w", "apalancamiento_w", "ln_activos", "ln_cobre", "ln_oro",
             "tipo_cambio", "retorno_accion"]
for metodo, nombre in [("pearson", "tabla05_correlaciones_pearson"),
                       ("spearman", "tabla06_correlaciones_spearman")]:
    tabla_c = matriz_correlacion(df[corr_vars], metodo)
    tabla_c.index = tabla_c.columns = [ETIQUETAS[v] for v in corr_vars]
    guardar_tabla(tabla_c, nombre)

# Tabla 7. ¿Qué componente DuPont explica más la variación del ROE?
# Con ROE, margen > 0: ln(ROE) = ln(margen) + ln(rotación) + ln(multiplicador).
# La participación de cada componente es cov(ln componente, ln ROE) / var(ln ROE) y suman 1.
pos = df[(df["roe"] > 0) & (df["margen_neto"] > 0)].copy()
comp = {"Margen neto": np.log(pos["margen_neto"]), "Rotación": np.log(pos["rotacion"]),
        "Multiplicador": np.log(pos["multiplicador"])}
ln_roe = np.log(pos["roe"])
filas = {}
for nombre, serie in comp.items():
    total = np.cov(serie, ln_roe)[0, 1] / ln_roe.var()
    dentro_s = serie - serie.groupby(pos["empresa"]).transform("mean")    # variación intra-empresa
    dentro_r = ln_roe - ln_roe.groupby(pos["empresa"]).transform("mean")
    dentro = np.cov(dentro_s, dentro_r)[0, 1] / dentro_r.var()
    filas[nombre] = {"Total (%)": 100 * total, "Dentro de cada empresa (%)": 100 * dentro}
t4 = pd.DataFrame(filas).T.round(2)
t4.loc["Suma"] = t4.sum().round(2)
guardar_tabla(t4, "tabla07_varianza_dupont")
log.info(f"Descomposición de varianza DuPont (N={len(pos)}): {t4.to_dict()}")

# ============================================================================
# B. PRUEBAS PREVIAS
# ============================================================================
# Tabla 8. Factor de inflación de la varianza (VIF): > 10 indica multicolinealidad seria
filas = []
for nombre, X in [("Modelo 1", X1), ("Modelo 2", X2)]:
    Xc = sm.add_constant(base[X])
    for j, v in enumerate(X, start=1):
        filas.append({"Modelo": nombre, "Variable": ETIQUETAS[v],
                      "VIF": round(variance_inflation_factor(Xc.values, j), 3)})
t5 = pd.DataFrame(filas)
guardar_tabla(t5, "tabla08_vif", indice=False)

# Tabla 9. Raíz unitaria
#  - Variables de empresa: prueba de Fisher-ADF de panel (Maddala y Wu, 1999):
#    P = -2 * suma(ln p_i) ~ chi2(2N), con la ADF de cada empresa (H0: todas tienen raíz unitaria).
#  - Variables macro (una sola serie): ADF en niveles (H0: raíz unitaria).
filas = []
for v in ["roe_w", "apalancamiento_w", "ln_activos"]:
  for termino, txt in [("c", "constante"), ("ct", "constante y tendencia")]:
    pvals = []
    for _, g in df.groupby("empresa"):
        s = g[v].dropna()
        if len(s) >= 20:
            pvals.append(adfuller(s, regression=termino, autolag="AIC", result_object=False)[1])
    pvals = np.clip(pvals, 1e-12, 1)
    P = -2 * np.sum(np.log(pvals))
    p = stats.chi2.sf(P, 2 * len(pvals))
    filas.append({"Variable": ETIQUETAS[v], "Prueba": f"Fisher-ADF de panel, {txt} ({len(pvals)} empresas)",
                  "Estadístico": round(P, 3), "p-valor": round(p, 4),
                  "Conclusión": conclusion(p, "Estacionaria", "Raíz unitaria")})
macro = df.groupby("fecha")[["ln_cobre", "ln_oro", "tipo_cambio"]].first()
for v in ["ln_cobre", "ln_oro", "tipo_cambio"]:
    for nivel, serie in [("niveles", macro[v]), ("primeras diferencias", macro[v].diff().dropna())]:
        est, p = adfuller(serie, regression="c", autolag="AIC", result_object=False)[:2]
        filas.append({"Variable": f"{ETIQUETAS[v]} ({nivel})", "Prueba": "ADF (104 trimestres)",
                      "Estadístico": round(est, 3), "p-valor": round(p, 4),
                      "Conclusión": conclusion(p, "Estacionaria", "Raíz unitaria")})
t6 = pd.DataFrame(filas)
guardar_tabla(t6, "tabla09_raiz_unitaria", indice=False)

# ============================================================================
# C. ELECCIÓN DEL ESTIMADOR: MCO agrupado, efectos fijos (EF) y aleatorios (EA)
# ============================================================================
y = base["roe_w"]
res_pool = PooledOLS(y, sm.add_constant(base[X1])).fit(cov_type="clustered", cluster_entity=True)
res_ea = RandomEffects(y, sm.add_constant(base[X1])).fit(cov_type="clustered", cluster_entity=True)
res_ef = PanelOLS(y, base[X1], entity_effects=True).fit(cov_type="clustered", cluster_entity=True)
res_ef_dk = PanelOLS(y, base[X1], entity_effects=True).fit(cov_type="kernel", kernel="bartlett")
res_ef2 = PanelOLS(y, base[X2], entity_effects=True).fit(cov_type="clustered", cluster_entity=True)
res_ef2_dk = PanelOLS(y, base[X2], entity_effects=True).fit(cov_type="kernel", kernel="bartlett")
# EF con efectos de empresa y de tiempo: los efectos de tiempo absorben toda variable
# macro (cobre, oro, tipo de cambio), así que solo quedan las variables de empresa.
res_ef2v = PanelOLS(y, base[["apalancamiento_w", "ln_activos"]], entity_effects=True,
                    time_effects=True).fit(cov_type="clustered", cluster_entity=True)

# Prueba F de significancia conjunta de los efectos de empresa (H0: MCO agrupado es adecuado)
ef_sin_robustos = PanelOLS(y, base[X1], entity_effects=True).fit(cov_type="unadjusted")
f_pool = ef_sin_robustos.f_pooled

# Breusch-Pagan LM para panel no balanceado (Baltagi y Li, 1990). H0: varianza del efecto individual = 0
e = PooledOLS(y, sm.add_constant(base[X1])).fit().resids
n_obs = len(e)
T_i = e.groupby(level=0).size()
suma_por_empresa = e.groupby(level=0).sum()
lm = (n_obs ** 2 / (2 * ((T_i ** 2).sum() - n_obs))) * \
     ((suma_por_empresa ** 2).sum() / (e ** 2).sum() - 1) ** 2
p_lm = stats.chi2.sf(lm, 1)

# Hausman: H = (b_EF - b_EA)' [V_EF - V_EA]^-1 (b_EF - b_EA) ~ chi2(k). H0: EA es consistente
ea_sin_robustos = RandomEffects(y, sm.add_constant(base[X1])).fit(cov_type="unadjusted")
dif = ef_sin_robustos.params[X1] - ea_sin_robustos.params[X1]
v_dif = ef_sin_robustos.cov.loc[X1, X1] - ea_sin_robustos.cov.loc[X1, X1]
hausman = float(dif.T @ np.linalg.pinv(v_dif.values) @ dif)
p_haus = stats.chi2.sf(hausman, len(X1))

# Tabla 10. Pruebas para elegir el estimador
t7 = pd.DataFrame([
    {"Prueba": "F de efectos de empresa (MCO agrupado vs EF)", "Estadístico": f_pool.stat,
     "p-valor": f_pool.pval, "Conclusión": conclusion(f_pool.pval, "Usar EF", "MCO agrupado")},
    {"Prueba": "Breusch-Pagan LM (MCO agrupado vs EA)", "Estadístico": lm, "p-valor": p_lm,
     "Conclusión": conclusion(p_lm, "Usar EA antes que MCO", "MCO agrupado")},
    {"Prueba": "Hausman (EF vs EA)", "Estadístico": hausman, "p-valor": p_haus,
     "Conclusión": conclusion(p_haus, "Usar EF", "Usar EA")},
]).round(4)
guardar_tabla(t7, "tabla10_eleccion_estimador", indice=False)
log.info(f"F={f_pool.stat:.2f} (p={f_pool.pval:.4f}); LM={lm:.2f} (p={p_lm:.4f}); "
         f"Hausman={hausman:.2f} (p={p_haus:.4f})")

# Tabla 11. Resultados principales
t8 = tabla_regresiones({
    "(1) MCO agrupado": columna_resultado(res_pool, X1, {"Efectos": "Ninguno",
                                          "Errores estándar": "Cluster empresa", "R2": f"{res_pool.rsquared:.3f}"}),
    "(2) EA": columna_resultado(res_ea, X1, {"Efectos": "Aleatorios empresa",
                                "Errores estándar": "Cluster empresa", "R2": f"{res_ea.rsquared:.3f}"}),
    "(3) EF - Modelo 1": columna_resultado(res_ef, X1, {"Efectos": "Fijos empresa",
                                           "Errores estándar": "Cluster empresa",
                                           "R2 within": f"{res_ef.rsquared_within:.3f}"}),
    "(4) EF - Modelo 1": columna_resultado(res_ef_dk, X1, {"Efectos": "Fijos empresa",
                                           "Errores estándar": "Driscoll-Kraay",
                                           "R2 within": f"{res_ef_dk.rsquared_within:.3f}"}),
    "(5) EF - Modelo 2": columna_resultado(res_ef2, X2, {"Efectos": "Fijos empresa",
                                           "Errores estándar": "Cluster empresa",
                                           "R2 within": f"{res_ef2.rsquared_within:.3f}"}),
    "(6) EF - Modelo 2": columna_resultado(res_ef2_dk, X2, {"Efectos": "Fijos empresa",
                                           "Errores estándar": "Driscoll-Kraay",
                                           "R2 within": f"{res_ef2_dk.rsquared_within:.3f}"}),
    "(7) EF dos vías": columna_resultado(res_ef2v, X1, {"Efectos": "Fijos empresa y trimestre",
                                         "Errores estándar": "Cluster empresa",
                                         "R2 within": f"{res_ef2v.rsquared_within:.3f}"}),
})
t8.loc["Empresas"] = str(base.index.get_level_values(0).nunique())
guardar_tabla(t8, "tabla11_resultados_principales")

# Tabla 16. ¿Por qué canal DuPont actúan los determinantes del ROE?
# Cada componente pasa a ser variable DEPENDIENTE (nunca regresor). El margen se winsoriza
# al 1 % y 99 % por sus valores extremos. En el multiplicador no entra la deuda/patrimonio,
# porque multiplicador = 1 + deuda/patrimonio (sería una identidad).
p1, p99 = df["margen_neto"].quantile([0.01, 0.99])
df["margen_w"] = df["margen_neto"].clip(p1, p99)
panel = df.set_index(["empresa", "fecha"])
canales = {
    "ROE (%)": ef_dk(panel, "roe_w", X1),
    "Margen neto (%)": ef_dk(panel, "margen_w", X1),
    "Rotación (veces)": ef_dk(panel, "rotacion", X1),
    "Multiplicador (veces)": ef_dk(panel, "multiplicador", ["ln_cobre", "ln_activos", "tipo_cambio"]),
    "ROA (%)": ef_dk(panel, "roa", X1),
}
t16 = tabla_regresiones({k: columna_resultado(r, X1, {"R2 within": f"{r.rsquared_within:.3f}",
                                                     "Empresas": f"{int(r.entity_info['total'])}"})
                         for k, r in canales.items()})
guardar_tabla(t16, "tabla16_canales_dupont")

# ============================================================================
# D. DIAGNÓSTICO DE LOS RESIDUOS DEL MODELO DE EFECTOS FIJOS
# ============================================================================
resid = ef_sin_robustos.resids.rename("e").reset_index()
resid.columns = ["empresa", "fecha", "e"]

# Wald modificado de heterocedasticidad por grupos (Greene). H0: sigma_i^2 = sigma^2 para todo i
sigma2 = (resid["e"] ** 2).mean()
W = 0.0
for _, g in resid.groupby("empresa"):
    Ti = len(g)
    s2i = (g["e"] ** 2).mean()
    Vi = ((g["e"] ** 2 - s2i) ** 2).sum() / (Ti * (Ti - 1))
    W += (s2i - sigma2) ** 2 / Vi
n_emp = resid["empresa"].nunique()
p_wald = stats.chi2.sf(W, n_emp)

# Wooldridge (2002) de autocorrelación de primer orden en paneles. H0: sin autocorrelación.
# 1) se estima el modelo en primeras diferencias; 2) se regresa el residuo sobre su rezago;
# 3) bajo H0 ese coeficiente es -0.5.
d = df[["empresa", "t", "roe_w"] + X1].dropna().sort_values(["empresa", "t"])
ok = d.groupby("empresa")["t"].diff() == 1
dd = d.groupby("empresa")[["roe_w"] + X1].diff()[ok]
dd["empresa"] = d.loc[ok.index[ok], "empresa"]
mod_d = sm.OLS(dd["roe_w"], dd[X1]).fit()
dd["u"] = mod_d.resid
dd["t"] = d.loc[dd.index, "t"]
dd["u_l1"] = dd.groupby("empresa")["u"].shift(1).where(dd.groupby("empresa")["t"].diff() == 1)
aux = dd.dropna(subset=["u", "u_l1"])
mod_w = sm.OLS(aux["u"], aux[["u_l1"]]).fit(cov_type="cluster",
                                             cov_kwds={"groups": aux["empresa"].factorize()[0]})
F_wool = ((mod_w.params["u_l1"] + 0.5) / mod_w.bse["u_l1"]) ** 2
p_wool = stats.f.sf(F_wool, 1, aux["empresa"].nunique() - 1)

# Pesaran CD de dependencia transversal (versión para panel no balanceado). H0: independencia
ancho = resid.pivot(index="fecha", columns="empresa", values="e")
suma, n_pares = 0.0, 0
for a in range(ancho.shape[1]):
    for b in range(a + 1, ancho.shape[1]):
        par = ancho.iloc[:, [a, b]].dropna()
        if len(par) >= 8:
            rho = np.corrcoef(par.iloc[:, 0], par.iloc[:, 1])[0, 1]
            suma += np.sqrt(len(par)) * rho
            n_pares += 1
CD = np.sqrt(1 / n_pares) * suma
p_cd = 2 * stats.norm.sf(abs(CD))

# Breusch-Pagan de heterocedasticidad sobre los residuos del MCO agrupado (H0: varianza constante)
mco = sm.OLS(base["roe_w"], sm.add_constant(base[X1])).fit()
bp_stat, bp_p = het_breuschpagan(mco.resid, mco.model.exog)[:2]

# Jarque-Bera de normalidad de los residuos
jb, p_jb = stats.jarque_bera(resid["e"])[:2]

t9 = pd.DataFrame([
    {"Prueba": "Wald modificado (heterocedasticidad por grupos)", "Estadístico": W, "p-valor": p_wald,
     "Conclusión": conclusion(p_wald, "Hay heterocedasticidad", "Homocedasticidad")},
    {"Prueba": "Breusch-Pagan (heterocedasticidad, MCO agrupado)", "Estadístico": bp_stat, "p-valor": bp_p,
     "Conclusión": conclusion(bp_p, "Hay heterocedasticidad", "Homocedasticidad")},
    {"Prueba": "Wooldridge (autocorrelación de primer orden)", "Estadístico": F_wool, "p-valor": p_wool,
     "Conclusión": conclusion(p_wool, "Hay autocorrelación", "Sin autocorrelación")},
    {"Prueba": "Pesaran CD (dependencia transversal)", "Estadístico": CD, "p-valor": p_cd,
     "Conclusión": conclusion(p_cd, "Hay dependencia transversal", "Independencia")},
    {"Prueba": "Jarque-Bera (normalidad de residuos)", "Estadístico": jb, "p-valor": p_jb,
     "Conclusión": conclusion(p_jb, "No normales", "Normales")},
]).round(4)
guardar_tabla(t9, "tabla12_diagnostico_residuos", indice=False)
log.info(f"Wald={W:.1f} (p={p_wald:.4f}); Wooldridge F={F_wool:.2f} (p={p_wool:.4f}); "
         f"CD={CD:.2f} (p={p_cd:.4f}); JB={jb:.1f}")
# Con heterocedasticidad, autocorrelación y dependencia transversal, los errores
# Driscoll-Kraay (robustos a las tres) son la inferencia preferida en la robustez.

# ============================================================================
# D2. ENDOGENEIDAD DEL APALANCAMIENTO
# ============================================================================
# La deuda la decide la empresa: una minera rentable puede endeudarse menos (teoría de la
# jerarquía financiera). Si el ROE causa la deuda, el coeficiente de EF estaría sesgado.

# Tabla 13. Causalidad tipo Granger en panel (EF + Driscoll-Kraay, 4 rezagos)
#   Ecuación A: ¿la deuda pasada predice el ROE?   Ecuación B: ¿el ROE pasado predice la deuda?
L_roe = [f"roe_w_l{k}" for k in range(1, 5)]
L_apal = [f"apalancamiento_w_l{k}" for k in range(1, 5)]
filas = []
for dep, propios, otros, texto in [("roe_w", L_roe, L_apal, "Deuda/patrimonio -> ROE"),
                                   ("apalancamiento_w", L_apal, L_roe, "ROE -> Deuda/patrimonio")]:
    r = ef_dk(panel, dep, propios + otros)
    R = np.zeros((len(otros), len(r.params)))
    for j, v in enumerate(otros):
        R[j, list(r.params.index).index(v)] = 1
    w = r.wald_test(R, np.zeros(len(otros)))
    filas.append({"Hipótesis nula": f"{texto}: no hay causalidad", "Chi2 de Wald": w.stat,
                  "gl": len(otros), "p-valor": w.pval, "Suma de coeficientes": r.params[otros].sum(),
                  "Observaciones": int(r.nobs),
                  "Conclusión": conclusion(w.pval, "Hay causalidad de Granger", "No hay causalidad")})
t13 = pd.DataFrame(filas).round(4)
guardar_tabla(t13, "tabla13_causalidad_granger", indice=False)

# Tabla 14. Efectos fijos con variables instrumentales (MC2E sobre datos centrados por empresa)
# La deuda/patrimonio se instrumenta con sus rezagos t-2 y t-3.
ivd = df[["empresa", "roe_w", "apalancamiento_w", "ln_cobre", "ln_activos", "tipo_cambio",
          "apalancamiento_w_l2", "apalancamiento_w_l3"]].dropna().copy()
num = ["roe_w", "apalancamiento_w", "ln_cobre", "ln_activos", "tipo_cambio",
       "apalancamiento_w_l2", "apalancamiento_w_l3"]
ivd[num] = ivd[num] - ivd.groupby("empresa")[num].transform("mean")      # transformación within
grupos_iv = ivd["empresa"].factorize()[0]
exog_iv = ivd[["ln_cobre", "ln_activos", "tipo_cambio"]]
iv = IV2SLS(ivd["roe_w"], exog_iv, ivd[["apalancamiento_w"]],
            ivd[["apalancamiento_w_l2", "apalancamiento_w_l3"]])
res_iv = iv.fit(cov_type="clustered", clusters=grupos_iv)
res_iv_u = iv.fit(cov_type="unadjusted")                  # para las pruebas clásicas
primera = res_iv.first_stage.diagnostics
wu = res_iv_u.wu_hausman()
sargan = res_iv_u.sargan
col_iv = columna_resultado(res_iv, X1, {"Errores estándar": "Cluster empresa"})
col_iv.update({"F parcial de la primera etapa": f"{primera['f.stat'].iloc[0]:.2f}",
               "Wu-Hausman (p-valor)": f"{wu.stat:.2f} ({wu.pval:.3f})",
               "Sargan (p-valor)": f"{sargan.stat:.2f} ({sargan.pval:.3f})"})
t14 = tabla_regresiones({"EF (MCO)": columna_resultado(res_ef_dk, X1, {"Errores estándar": "Driscoll-Kraay"}),
                         "EF-VI (MC2E)": col_iv})
t14 = t14.reindex([i for i in t14.index if i not in ("F parcial de la primera etapa", "Wu-Hausman (p-valor)",
                   "Sargan (p-valor)")] + ["F parcial de la primera etapa", "Wu-Hausman (p-valor)",
                   "Sargan (p-valor)"]).fillna("")
guardar_tabla(t14, "tabla14_variables_instrumentales")
log.info(f"VI: F primera etapa={primera['f.stat'].iloc[0]:.1f}; Wu-Hausman p={wu.pval:.3f}; "
         f"Sargan p={sargan.pval:.3f}")

# Tabla 15. Modelo dinámico de Anderson y Hsiao (estimador VI en primeras diferencias)
# En diferencias desaparece el efecto fijo; Var.ROE(t-1) y Var.deuda se instrumentan con
# los niveles ROE(t-2) y deuda(t-2), que no están correlacionados con el choque diferenciado.
ah = df[["empresa", "d_roe_w", "d_roe_w_l1", "d_apalancamiento_w", "d_ln_cobre_f",
         "d_ln_activos_f", "d_tipo_cambio_f", "roe_w_l2", "apalancamiento_w_l2"]].dropna()
mod_ah = IV2SLS(ah["d_roe_w"], ah[["d_ln_cobre_f", "d_ln_activos_f", "d_tipo_cambio_f"]],
                ah[["d_roe_w_l1", "d_apalancamiento_w"]], ah[["roe_w_l2", "apalancamiento_w_l2"]])
res_ah = mod_ah.fit(cov_type="clustered", clusters=ah["empresa"].factorize()[0])
f_ah = res_ah.first_stage.diagnostics["f.stat"]
col_ah = columna_resultado(res_ah, ["d_roe_w_l1", "d_apalancamiento_w", "d_ln_cobre_f",
                                    "d_ln_activos_f", "d_tipo_cambio_f"], {"Errores estándar": "Cluster empresa"})
col_ah["F primera etapa: Var. ROE (t-1)"] = f"{f_ah.iloc[0]:.2f}"
col_ah["F primera etapa: Var. deuda/patrimonio"] = f"{f_ah.iloc[1]:.2f}"
t15 = pd.Series(col_ah, name="Anderson-Hsiao (VI en diferencias)").to_frame()
guardar_tabla(t15, "tabla15_dinamico_anderson_hsiao")

# ============================================================================
# E. ROBUSTEZ (todas con efectos fijos de empresa y errores Driscoll-Kraay)
# ============================================================================

panel_ret = panel[~panel.index.get_level_values(0).isin(RETIRADAS)]
X1_l1 = ["apalancamiento_w_l1", "ln_cobre", "ln_activos_l1", "tipo_cambio"]
robustez = {
    "(1) Base": ef_dk(panel, "roe_w", X1),
    "(2) ROE sin winsorizar": ef_dk(panel, "roe", X1),
    "(3) ROA": ef_dk(panel, "roa", X1),
    "(4) Regresores rezagados": ef_dk(panel, "roe_w", X1_l1),
    "(5) Dinámico": ef_dk(panel, "roe_w", ["roe_w_l1"] + X1),
    "(6) 2011-2025 (NIIF)": ef_dk(panel[panel["anio"] >= 2011], "roe_w", X1),
    "(7) 2000-2010": ef_dk(panel[panel["anio"] <= 2010], "roe_w", X1),
    "(8) Sin retiradas": ef_dk(panel_ret, "roe_w", X1),
    "(9) Macro en diferencias": ef_dk(panel, "roe_w", ["apalancamiento_w", "d_ln_cobre",
                                                       "ln_activos", "d_tipo_cambio"]),
}
cols = {}
for nombre, r in robustez.items():
    cols[nombre] = columna_resultado(r, ["roe_w_l1"] + X1 + X1_l1 + ["d_ln_cobre", "d_tipo_cambio"],
                                     {"R2 within": f"{r.rsquared_within:.3f}",
                                      "Empresas": f"{int(r.entity_info['total'])}"})
t10 = tabla_regresiones(cols)
guardar_tabla(t10, "tabla17_robustez")

# Tabla 19. Magnitud económica: ¿cuánto cambia el ROE si cada variable se mueve una
# desviación estándar dentro de la empresa? (coeficiente x desviación intra-empresa)
filas = []
for v in X1:
    intra = (base[v] - base[v].groupby(level=0).transform("mean")).std()
    b = res_ef_dk.params[v]
    filas.append({"Variable": ETIQUETAS[v], "Coeficiente": b, "Desv. est. intra-empresa": intra,
                  "Efecto de 1 desv. est. sobre el ROE (p.p.)": b * intra,
                  "Respecto del ROE medio (%)": 100 * b * intra / base["roe_w"].mean(),
                  "p-valor": res_ef_dk.pvalues[v]})
filas.append({"Variable": "Cobre +10 %", "Coeficiente": res_ef_dk.params["ln_cobre"],
              "Desv. est. intra-empresa": np.nan,
              "Efecto de 1 desv. est. sobre el ROE (p.p.)": res_ef_dk.params["ln_cobre"] * np.log(1.10),
              "Respecto del ROE medio (%)": 100 * res_ef_dk.params["ln_cobre"] * np.log(1.10) / base["roe_w"].mean(),
              "p-valor": res_ef_dk.pvalues["ln_cobre"]})
t19 = pd.DataFrame(filas).round(3)
guardar_tabla(t19, "tabla19_magnitud_economica", indice=False)

# Tabla 18. El efecto del apalancamiento sobre el ROE, con más detalle
#  (a) Efecto palanca: la deuda amplifica el ROE cuando la rentabilidad del activo supera
#      el costo de la deuda; en minería eso depende del ciclo del precio del cobre.
#  (b) No linealidad: según la teoría del trade-off, el beneficio de la deuda se revierte
#      a niveles altos de endeudamiento (término cuadrático).
#  (c) Heterogeneidad por metal: ¿el cobre pesa más en las cupríferas y el oro en las auríferas?
X_pal = X1 + ["apal_x_cobre"]
X_cuad = X1 + ["apalancamiento_w2"]
X_het = ["apalancamiento_w", "ln_cobre", "ln_cobre_x_cuprifera", "ln_oro", "ln_oro_x_aurifera",
         "ln_activos", "tipo_cambio"]
res_pal, res_cuad, res_het = ef_dk(panel, "roe_w", X_pal), ef_dk(panel, "roe_w", X_cuad), \
    ef_dk(panel, "roe_w", X_het)
cols = {}
for nombre, r, X in [("(a) Efecto palanca", res_pal, X_pal), ("(b) No linealidad", res_cuad, X_cuad),
                     ("(c) Metal principal", res_het, X_het)]:
    cols[nombre] = columna_resultado(r, list(dict.fromkeys(X_pal + X_cuad + X_het)),
                                     {"R2 within": f"{r.rsquared_within:.3f}",
                                      "Empresas": f"{int(r.entity_info['total'])}"})
t11 = tabla_regresiones(cols)
guardar_tabla(t11, "tabla18_apalancamiento_detalle")

# Detalle completo de los modelos (para revisar o citar en anexos)
with open(DIR_SAL / "detalle_modelos.txt", "w", encoding="utf-8") as f:
    f.write("Variable dependiente: ROE trimestral winsorizado (%). *** p<0.01, ** p<0.05, * p<0.10\n\n")
    for nombre, r in [("MCO agrupado", res_pool), ("Efectos aleatorios", res_ea),
                      ("EF Modelo 1 (cluster)", res_ef), ("EF Modelo 1 (Driscoll-Kraay)", res_ef_dk),
                      ("EF Modelo 2 (Driscoll-Kraay)", res_ef2_dk), ("EF dos vías", res_ef2v),
                      ("Efecto palanca", res_pal), ("No linealidad", res_cuad),
                      ("Heterogeneidad por metal", res_het)] + list(robustez.items()):
        f.write(f"===== {nombre} =====\n{r.summary}\n\n")


# ============================================================================
# F. BOOTSTRAP POR BLOQUES DE EMPRESA (robustez de la inferencia)
# ============================================================================
# Con solo 17 empresas, los errores agrupados pueden ser imprecisos. El bootstrap por
# bloques sortea empresas COMPLETAS con reemplazo (conserva la autocorrelación dentro de
# cada empresa), reestima el modelo base de efectos fijos y repite B veces.
B = 1000
rng = np.random.default_rng(SEMILLA)
datos_b = base[["roe_w"] + X1].reset_index()
empresas = datos_b["empresa"].unique()
grupos = {e: g for e, g in datos_b.groupby("empresa")}
coef_boot = []
for b in range(B):
    elegidas = rng.choice(empresas, size=len(empresas), replace=True)
    # cada empresa sorteada recibe un nombre nuevo para que las repetidas cuenten como distintas
    muestra = pd.concat([grupos[e].assign(empresa=f"{e}_{k}") for k, e in enumerate(elegidas)])
    muestra = muestra.set_index(["empresa", "fecha"])
    try:
        r = PanelOLS(muestra["roe_w"], muestra[X1], entity_effects=True).fit()
        coef_boot.append(r.params)
    except ValueError:      # muestra degenerada (raro): se descarta
        continue
coef_boot = pd.DataFrame(coef_boot)
t12 = pd.DataFrame({
    "Coeficiente": res_ef_dk.params[X1],
    "E.E. Driscoll-Kraay": res_ef_dk.std_errors[X1],
    "E.E. bootstrap": coef_boot.std(),
    "IC 95% inferior": coef_boot.quantile(0.025),
    "IC 95% superior": coef_boot.quantile(0.975),
    "% réplicas > 0": 100 * (coef_boot > 0).mean(),
}).round(3)
t12.index = [ETIQUETAS[v] for v in X1]
guardar_tabla(t12, "tabla20_bootstrap_bloques")
log.info(f"Bootstrap por bloques de empresa: {len(coef_boot)} réplicas válidas de {B}")

# ============================================================================
# G. SIMULACIÓN DE MONTE CARLO: ROE ESPERADO EN 2026 ANTE ESCENARIOS DEL COBRE
# ============================================================================
# 1) El ln(precio del cobre) sigue un paseo aleatorio con deriva, calibrado con las
#    variaciones trimestrales 2000-2025 (media y desviación estándar históricas).
# 2) Se simulan N_SIM trayectorias para los 4 trimestres de 2026 desde el precio de 2025T4.
# 3) Cada trayectoria pasa por el modelo base de efectos fijos (Driscoll-Kraay):
#       ROE_i = a_i + b1*Deuda/Patrimonio_i + b2*ln(Cobre) + b3*ln(Activos)_i + b4*TC + e_i
#    - deuda/patrimonio, activos y TC se fijan en su último valor observado;
#    - los coeficientes se sortean de su distribución estimada (incertidumbre de parámetros);
#    - e_i se sortea con la desviación de los residuos de cada empresa (choques propios).
# Resultado: distribución del ROE de 2026T4 por empresa y para el panel, su intervalo al
# 90 % y la probabilidad de que el ROE sea negativo.
N_SIM, HORIZONTE = 10_000, 4
rng = np.random.default_rng(SEMILLA)
d_cobre = df.groupby("t")["ln_cobre"].first().sort_index().diff().dropna()
mu, sigma = d_cobre.mean(), d_cobre.std()
ln_c0 = df.loc[df["t"] == df["t"].max(), "ln_cobre"].iloc[0]
choques = rng.normal(mu, sigma, size=(N_SIM, HORIZONTE))
trayectorias = ln_c0 + np.cumsum(choques, axis=1)          # ln(cobre) 2026T1 ... 2026T4
cobre_sim = np.exp(trayectorias)                          # US$ por libra

coef = res_ef_dk.params[X1]
coef_sim = rng.multivariate_normal(coef.values, res_ef_dk.cov.loc[X1, X1].values, size=N_SIM)
efectos = (base["roe_w"] - base[X1] @ coef).groupby(level=0).mean()   # a_i de cada empresa
sd_resid = res_ef_dk.resids.groupby(level=0).std()
tc_ultimo = df.loc[df["t"] == df["t"].max(), "tipo_cambio"].iloc[0]

activas = base.reset_index()
activas = activas[activas["fecha"].dt.year == 2025].groupby("empresa").last()
roe_sim = {}
for emp, fila in activas.iterrows():
    x_fijo = np.array([fila["apalancamiento_w"], 0.0, fila["ln_activos"], tc_ultimo])
    parte_fija = coef_sim[:, [0, 2, 3]] @ x_fijo[[0, 2, 3]]
    roe_sim[emp] = (efectos[emp] + parte_fija + coef_sim[:, 1] * trayectorias[:, -1]
                    + rng.normal(0, sd_resid[emp], N_SIM))
roe_sim = pd.DataFrame(roe_sim)
roe_panel = roe_sim.mean(axis=1)                          # ROE promedio del panel en cada simulación

esc = pd.DataFrame({"Percentil": ["P5", "P25", "P50", "P75", "P95"],
                    "Cobre 2026T4 (US$/lb)": np.percentile(cobre_sim[:, -1], [5, 25, 50, 75, 95]),
                    "ROE promedio del panel 2026T4 (%)": np.percentile(roe_panel, [5, 25, 50, 75, 95])})
esc = esc.set_index("Percentil").round(3)
esc.loc["Precio de partida 2025T4"] = [round(float(np.exp(ln_c0)), 3), np.nan]
guardar_tabla(esc, "tabla21_montecarlo_escenarios")

t14 = pd.DataFrame({
    "ROE mediano (%)": roe_sim.median(),
    "P5 (%)": roe_sim.quantile(0.05), "P95 (%)": roe_sim.quantile(0.95),
    "P(ROE < 0) (%)": 100 * (roe_sim < 0).mean(),
}).sort_values("ROE mediano (%)", ascending=False)
t14.loc["PANEL (promedio)"] = [roe_panel.median(), roe_panel.quantile(0.05),
                               roe_panel.quantile(0.95), 100 * (roe_panel < 0).mean()]
t14 = t14.round(2)
guardar_tabla(t14, "tabla22_montecarlo_roe_por_empresa")
log.info(f"Monte Carlo: {N_SIM} trayectorias, semilla {SEMILLA}; cobre: mu={mu:.4f}, "
         f"sigma={sigma:.4f}; P(ROE panel < 0) = {100 * (roe_panel < 0).mean():.1f} %")

# ============================================================================
# FIGURAS
# ============================================================================
por_trim = df.groupby("fecha").agg(roe_med=("roe", "median"),
                                   roe_p25=("roe", lambda s: s.quantile(0.25)),
                                   roe_p75=("roe", lambda s: s.quantile(0.75)),
                                   cobre=("precio_cobre", "first"))

# Figura 1. ROE del panel (mediana y rango intercuartílico) y precio del cobre
fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 6.2), sharex=True,
                             gridspec_kw={"height_ratios": [1.35, 1], "hspace": 0.25})
for a in (a1, a2):
    eventos(a, texto=(a is a1))
a1.fill_between(por_trim.index, por_trim["roe_p25"], por_trim["roe_p75"], color=AZUL_CLARO,
                linewidth=0, label="Rango intercuartílico (P25-P75)")
a1.plot(por_trim.index, por_trim["roe_med"], color=AZUL, lw=2.2, label="Mediana")
a1.axhline(0, color=GRIS, lw=0.9)
a1.set_ylabel("ROE trimestral (%)")
a1.set_title("a) ROE de las mineras")
a1.legend(loc="upper right", ncol=2)
a2.plot(por_trim.index, por_trim["cobre"], color=NARANJA, lw=2.2)
a2.fill_between(por_trim.index, por_trim["cobre"], por_trim["cobre"].min() * 0.9,
                color=NARANJA, alpha=0.08, linewidth=0)
pico = por_trim["cobre"].idxmax()
a2.annotate(f"Máximo: {por_trim['cobre'].max():.2f} US$/lb", xy=(pico, por_trim["cobre"].max()),
            xytext=(-120, -5), textcoords="offset points", fontsize=8.5, color=TINTA,
            arrowprops=dict(arrowstyle="-", color=GRIS, lw=0.8))
a2.set_ylabel("US$ por libra")
a2.set_title("b) Precio internacional del cobre (promedio trimestral)")
encabezado(fig, "La rentabilidad minera sigue al ciclo del cobre",
           "ROE trimestral de 17 mineras peruanas y precio del cobre, 2000-2025")
guardar_figura(fig, "figura01_roe_y_cobre")

# Figura 2. Componentes DuPont: mediana y rango intercuartílico
titulos = {"margen_neto": "a) Margen neto (%)", "rotacion": "b) Rotación de activos (veces)",
           "multiplicador": "c) Multiplicador de capital (veces)"}
fig, ejes = plt.subplots(3, 1, figsize=(9, 7.8), sharex=True, gridspec_kw={"hspace": 0.3})
for eje, (v, titulo) in zip(ejes, titulos.items()):
    eventos(eje, texto=(eje is ejes[0]))
    g = df.groupby("fecha")[v]
    eje.fill_between(g.median().index, g.quantile(0.25), g.quantile(0.75), color=AZUL_CLARO, linewidth=0)
    eje.plot(g.median().index, g.median(), color=AZUL, lw=2.2)
    eje.set_title(titulo)
encabezado(fig, "Los tres motores del ROE según DuPont",
           "Mediana (línea) y rango intercuartílico (banda) del panel, por trimestre")
guardar_figura(fig, "figura02_componentes_dupont")

# Figura 3. Mapa de calor del ROE promedio anual por empresa (escala divergente centrada en 0)
mapa = df.pivot_table(index="empresa", columns="anio", values="roe_w", aggfunc="mean")
mapa = mapa.loc[mapa.mean(axis=1).sort_values(ascending=False).index]
cmap = LinearSegmentedColormap.from_list("div", [ROJO, "#f4f4f4", AZUL])
cmap.set_bad("white")
fig, ax = plt.subplots(figsize=(11, 6.4))
im = ax.pcolormesh(np.ma.masked_invalid(mapa.values), cmap=cmap, vmin=-15, vmax=15,
                   edgecolors="white", linewidth=1.2)
ax.set_xticks(np.arange(len(mapa.columns)) + 0.5, mapa.columns, rotation=90)
ax.set_yticks(np.arange(len(mapa.index)) + 0.5, [e.title() for e in mapa.index])
ax.invert_yaxis()
ax.grid(False)
for s in ax.spines.values():
    s.set_visible(False)
ax.tick_params(length=0)
barra = fig.colorbar(im, ax=ax, shrink=0.75, pad=0.015, extend="both")
barra.set_label("ROE trimestral promedio del año (%)")
barra.outline.set_visible(False)
encabezado(fig, "Pocas mineras sostienen un ROE alto en el tiempo",
           "ROE promedio anual por empresa; rojo = pérdidas, azul = ganancias, blanco = sin datos")
guardar_figura(fig, "figura03_mapa_calor_roe")

# Figura 4. Distribución del ROE por empresa (cajas ordenadas por la mediana)
orden = df.groupby("empresa")["roe_w"].median().sort_values().index
fig, ax = plt.subplots(figsize=(9, 7))
cajas = ax.boxplot([df.loc[df["empresa"] == e, "roe_w"].dropna() for e in orden],
                   orientation="horizontal", widths=0.6, patch_artist=True,
                   medianprops=dict(color=TINTA, lw=1.8), whiskerprops=dict(color=GRIS),
                   capprops=dict(color=GRIS),
                   flierprops=dict(marker="o", ms=3, mfc=GRIS, mec="none", alpha=0.5))
for caja, emp in zip(cajas["boxes"], orden):
    mediana = df.loc[df["empresa"] == emp, "roe_w"].median()
    caja.set(facecolor=AZUL_CLARO if mediana >= 0 else "#f6d0d0",
             edgecolor=AZUL if mediana >= 0 else ROJO)
ax.set_yticks(range(1, len(orden) + 1), [e.title() for e in orden])
ax.axvline(0, color=GRIS, lw=0.9)
ax.grid(axis="x", color=GRIS_CLARO)
ax.grid(axis="y", visible=False)
ax.set_xlabel("ROE trimestral winsorizado (%)")
encabezado(fig, "Rentabilidad muy distinta entre mineras",
           "Distribución del ROE trimestral por empresa, 2000-2025 (ordenadas por la mediana)")
guardar_figura(fig, "figura04_roe_por_empresa")

# Figura 5. Relación intra-empresa entre apalancamiento y ROE (variables centradas en la media de cada empresa)
m = df[["empresa", "apalancamiento_w", "roe_w"]].dropna()
xc = m["apalancamiento_w"] - m.groupby("empresa")["apalancamiento_w"].transform("mean")
yc = m["roe_w"] - m.groupby("empresa")["roe_w"].transform("mean")
pend, corte = np.polyfit(xc, yc, 1)
fig, ax = plt.subplots(figsize=(8, 5.6))
ax.scatter(xc, yc, s=16, color=AZUL, alpha=0.35, edgecolor="none")
xs = np.linspace(xc.min(), xc.max(), 50)
ax.plot(xs, pend * xs + corte, color=NARANJA, lw=2.4)
ax.text(0.98, 0.97, f"Pendiente simple = {pend:.2f}\nEfectos fijos (Driscoll-Kraay): "
        f"{res_ef_dk.params['apalancamiento_w']:.2f}, p = {res_ef_dk.pvalues['apalancamiento_w']:.2f}",
        transform=ax.transAxes, ha="right", va="top", fontsize=9, color=TINTA,
        bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=GRIS_CLARO))
ax.axhline(0, color=GRIS, lw=0.9)
ax.axvline(0, color=GRIS, lw=0.9)
ax.grid(axis="x", color=GRIS_CLARO)
ax.set_xlabel("Deuda / patrimonio (desviación respecto de la media de la empresa)")
ax.set_ylabel("ROE (desviación respecto de la media, %)")
encabezado(fig, "Más deuda no se traduce en más ROE",
           "Relación dentro de cada empresa entre apalancamiento y ROE, empresa-trimestre")
guardar_figura(fig, "figura05_apalancamiento_roe_intra")

# Figura 6. Coeficientes e intervalos de confianza al 95 % en las especificaciones de robustez
fig, ejes = plt.subplots(1, 2, figsize=(11, 5.4), sharey=True, gridspec_kw={"wspace": 0.08})
nombres = list(robustez)
for eje, (vars_, titulo) in zip(ejes, [(["apalancamiento_w", "apalancamiento_w_l1"], "a) Deuda / patrimonio"),
                                        (["ln_cobre"], "b) ln(precio del cobre)")]):
    for k, nombre in enumerate(nombres):
        r = robustez[nombre]
        encontradas = [x for x in vars_ if x in r.params.index]
        if not encontradas:          # la especificación no incluye esta variable
            continue
        v = encontradas[0]
        b, se = r.params[v], r.std_errors[v]
        color = AZUL if abs(b / se) > 1.96 else GRIS
        eje.plot([b - 1.96 * se, b + 1.96 * se], [k, k], color=color, lw=2.4, alpha=0.6)
        eje.plot(b, k, "o", color=color, ms=8, mec="white", mew=1.2)
    eje.axvline(0, color=TINTA, lw=0.9, ls=(0, (3, 3)))
    eje.set_title(titulo)
    eje.set_xlabel("Coeficiente e IC 95 % (Driscoll-Kraay)")
    eje.grid(axis="x", color=GRIS_CLARO)
    eje.grid(axis="y", visible=False)
ejes[0].set_yticks(range(len(nombres)), nombres)
ejes[0].invert_yaxis()
encabezado(fig, "El cobre importa en todas las especificaciones; la deuda, no",
           "Coeficientes de efectos fijos en nueve especificaciones (en la 9 el cobre entra en variación y también es significativo)")
guardar_figura(fig, "figura06_coeficientes_robustez", "Azul: significativo al 5 %; gris: no significativo.")

# Figura 7. Descomposición de la varianza del ROE en componentes DuPont
fig, ax = plt.subplots(figsize=(8, 4.4))
comps = [c for c in t4.index if c != "Suma"]
yy = np.arange(len(comps))
for desp, col, color, etiqueta in [(-0.2, "Total (%)", AZUL, "Total del panel"),
                                   (0.2, "Dentro de cada empresa (%)", NARANJA, "Dentro de cada empresa")]:
    ax.barh(yy + desp, t4.loc[comps, col], height=0.38, color=color, label=etiqueta)
    for k, c in enumerate(comps):
        ax.text(t4.loc[c, col] + 1, k + desp, f"{t4.loc[c, col]:.1f} %", va="center", fontsize=9)
ax.set_yticks(yy, comps)
ax.invert_yaxis()
ax.grid(axis="x", color=GRIS_CLARO)
ax.grid(axis="y", visible=False)
ax.set_xlim(0, max(t4.loc[comps].max()) * 1.15)
ax.set_xlabel("Participación en la varianza de ln(ROE) (%)")
ax.legend(loc="lower right")
encabezado(fig, "El margen, no el apalancamiento, mueve el ROE",
           "Participación de cada componente DuPont en la varianza de ln(ROE)")
guardar_figura(fig, "figura07_varianza_dupont")

# Figura 8. ROE contable (SMV) frente al retorno bursátil (Yahoo Finance)
m = df[["roe_w", "retorno_accion"]].dropna()
r = m.corr().iloc[0, 1]
fig, ax = plt.subplots(figsize=(8, 5.6))
ax.scatter(m["roe_w"], m["retorno_accion"], s=16, color=AZUL, alpha=0.35, edgecolor="none")
b1, b0 = np.polyfit(m["roe_w"], m["retorno_accion"], 1)
xs = np.linspace(m["roe_w"].min(), m["roe_w"].max(), 50)
ax.plot(xs, b1 * xs + b0, color=NARANJA, lw=2.4, label=f"Recta de ajuste (correlación = {r:.2f}, N = {len(m)})")
ax.axhline(0, color=GRIS, lw=0.9)
ax.axvline(0, color=GRIS, lw=0.9)
ax.grid(axis="x", color=GRIS_CLARO)
ax.set_xlabel("ROE trimestral (%)")
ax.set_ylabel("Retorno trimestral de la acción (%)")
ax.legend(loc="upper left")
encabezado(fig, "El mercado premia la rentabilidad contable, pero con ruido",
           "ROE trimestral (SMV) y retorno de la acción en el mismo trimestre (Yahoo Finance)")
guardar_figura(fig, "figura08_roe_vs_retorno_accion")

# Figura 9. Monte Carlo: abanico de trayectorias del cobre en 2026
hist = por_trim["cobre"].loc["2018-01-01":]
fechas_sim = pd.date_range(hist.index[-1], periods=HORIZONTE + 1, freq="QS")
inicio = np.full((N_SIM, 1), np.exp(ln_c0))
completas = np.hstack([inicio, cobre_sim])
fig, ax = plt.subplots(figsize=(9, 5.2))
ax.plot(hist.index, hist.values, color=TINTA, lw=2.2, label="Observado")
for (lo, hi), alfa in [((5, 95), 0.18), ((25, 75), 0.35)]:
    ax.fill_between(fechas_sim, np.percentile(completas, lo, axis=0), np.percentile(completas, hi, axis=0),
                    color=NARANJA, alpha=alfa, linewidth=0, label=f"Simulado P{lo}-P{hi}")
for k in rng.choice(N_SIM, 30, replace=False):
    ax.plot(fechas_sim, completas[k], color=NARANJA, lw=0.5, alpha=0.35)
ax.plot(fechas_sim, np.median(completas, axis=0), color=NARANJA, lw=2.2, label="Mediana simulada")
ax.axvline(hist.index[-1], color=GRIS, lw=0.9, ls=(0, (3, 3)))
ax.set_ylabel("US$ por libra")
ax.legend(loc="upper left", ncol=2)
encabezado(fig, "Escenarios del cobre para 2026",
           f"{N_SIM:,} trayectorias de Monte Carlo calibradas con la volatilidad 2000-2025".replace(",", " "))
guardar_figura(fig, "figura09_montecarlo_cobre", f"Semilla {SEMILLA}.")

# Figura 10. Monte Carlo: ROE esperado en 2026T4 por empresa (mediana e intervalo al 90 %)
t14e = t14.drop(index="PANEL (promedio)").sort_values("ROE mediano (%)")
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(11.5, 6.2), gridspec_kw={"width_ratios": [1.6, 1], "wspace": 0.35})
yy = np.arange(len(t14e))
ax.hlines(yy, t14e["P5 (%)"], t14e["P95 (%)"], color=AZUL_CLARO, lw=6)
ax.plot(t14e["ROE mediano (%)"], yy, "o", color=AZUL, ms=7, mec="white", mew=1.2)
for k, (emp, fila) in enumerate(t14e.iterrows()):
    ax.text(fila["P95 (%)"] + 1, k, f"P(ROE<0) = {fila['P(ROE < 0) (%)']:.0f} %", va="center",
            fontsize=8.5, color=ROJO if fila["P(ROE < 0) (%)"] >= 50 else "#555555")
ax.axvline(0, color=TINTA, lw=0.9, ls=(0, (3, 3)))
ax.set_yticks(yy, [e.title() for e in t14e.index])
ax.grid(axis="x", color=GRIS_CLARO)
ax.grid(axis="y", visible=False)
ax.set_xlabel("ROE trimestral simulado 2026T4 (%)")
ax.set_title("a) Por empresa: mediana e intervalo al 90 %")
ax2.hist(roe_panel, bins=60, color=AZUL, alpha=0.85)
for q, est in [(0.05, ":"), (0.5, "-"), (0.95, ":")]:
    ax2.axvline(roe_panel.quantile(q), color=TINTA, lw=1.1, ls=est)
ax2.axvline(0, color=ROJO, lw=1.2)
ax2.set_title("b) ROE promedio del panel")
ax2.set_xlabel("ROE trimestral simulado 2026T4 (%)")
ax2.set_ylabel("Frecuencia")
ax2.text(0.97, 0.95, f"Mediana = {roe_panel.median():.1f} %\nIC 90 % = [{roe_panel.quantile(0.05):.1f}; "
         f"{roe_panel.quantile(0.95):.1f}]\nP(ROE<0) = {100 * (roe_panel < 0).mean():.1f} %",
         transform=ax2.transAxes, ha="right", va="top", fontsize=9,
         bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=GRIS_CLARO))
encabezado(fig, "¿Qué ROE cabe esperar en 2026?",
           "Simulación de Monte Carlo: escenarios del cobre pasados por el modelo de efectos fijos")
guardar_figura(fig, "figura10_montecarlo_roe", f"{N_SIM} simulaciones, semilla {SEMILLA}.")

# Figura 11. Bootstrap por bloques: distribución de los coeficientes clave
fig, ejes = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"wspace": 0.25})
for eje, v, color in [(ejes[0], "apalancamiento_w", AZUL), (ejes[1], "ln_cobre", NARANJA)]:
    eje.hist(coef_boot[v], bins=45, color=color, alpha=0.85)
    lo, hi = coef_boot[v].quantile([0.025, 0.975])
    eje.axvspan(lo, hi, color=color, alpha=0.08, zorder=0)
    eje.axvline(res_ef_dk.params[v], color=TINTA, lw=1.6, label="Estimación original")
    eje.axvline(0, color=ROJO, lw=1.1, ls=(0, (3, 3)), label="Cero")
    eje.set_title(f"{'a' if v == 'apalancamiento_w' else 'b'}) {ETIQUETAS[v]}")
    eje.set_xlabel(f"Coeficiente (IC 95 % bootstrap: [{lo:.2f}; {hi:.2f}])")
    eje.legend(loc="upper left")
ejes[0].set_ylabel("Réplicas")
encabezado(fig, "El bootstrap confirma los resultados",
           f"Distribución de {len(coef_boot)} réplicas sorteando empresas completas con reemplazo")
guardar_figura(fig, "figura11_bootstrap_coeficientes", f"Semilla {SEMILLA}.")

# Figura 12. Mapa de correlaciones (Pearson) con valores anotados
cm = df[corr_vars].corr()
etq = ["ROE", "Deuda/\npatrimonio", "ln(activos)", "ln(cobre)", "ln(oro)", "Tipo de\ncambio", "Retorno\nacción"]
mascara = np.triu(np.ones_like(cm, dtype=bool), k=1)
fig, ax = plt.subplots(figsize=(8, 6.6))
im = ax.imshow(np.ma.masked_where(mascara, cm.values), cmap=cmap, vmin=-1, vmax=1)
for i in range(len(cm)):
    for j in range(len(cm)):
        if j <= i:
            val = cm.values[i, j]
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=9.5,
                    color="white" if abs(val) > 0.55 else TINTA, fontweight="bold" if i == 0 or j == 0 else None)
ax.set_xticks(range(len(etq)), etq, fontsize=9)
ax.set_yticks(range(len(etq)), etq, fontsize=9)
ax.grid(False)
for s in ax.spines.values():
    s.set_visible(False)
ax.tick_params(length=0)
barra = fig.colorbar(im, ax=ax, shrink=0.8, pad=0.02)
barra.outline.set_visible(False)
barra.set_label("Coeficiente de correlación de Pearson")
encabezado(fig, "El ROE se mueve con el cobre y con la bolsa",
           "Correlaciones entre las variables del modelo (las significativas, en la tabla 5)")
guardar_figura(fig, "figura12_mapa_correlaciones")

# Figura 13. Canales DuPont: efecto de una desviación estándar de cada determinante sobre
# cada componente, medido en desviaciones estándar del componente (comparables entre sí)
deps = {"ROE (%)": "roe_w", "Margen neto (%)": "margen_w", "Rotación (veces)": "rotacion",
        "Multiplicador (veces)": "multiplicador"}
fig, ejes = plt.subplots(1, 3, figsize=(12, 4.6), sharey=True, gridspec_kw={"wspace": 0.08})
for eje, v, color in zip(ejes, ["ln_cobre", "ln_activos", "apalancamiento_w"], [NARANJA, VERDE, AZUL]):
    sd_x = base[v].std() if v in base else df[v].std()
    for k, (nombre, dep) in enumerate(deps.items()):
        r = canales[nombre]
        if v not in r.params.index:
            eje.text(-0.01, k, "no aplica (identidad)", ha="right", va="center", fontsize=8.5, color=GRIS)
            continue
        esc_ = sd_x / df[dep].std()
        b, se = r.params[v] * esc_, r.std_errors[v] * esc_
        col_ = color if abs(b / se) > 1.96 else GRIS
        eje.barh(k, b, color=col_, height=0.55, alpha=0.9)
        eje.errorbar(b, k, xerr=1.96 * se, color=TINTA, lw=1, capsize=3)
    eje.axvline(0, color=TINTA, lw=0.9)
    eje.set_title(ETIQUETAS[v])
    eje.grid(axis="x", color=GRIS_CLARO)
    eje.grid(axis="y", visible=False)
    eje.set_xlabel("Efecto estandarizado (IC 95 %)")
ejes[0].set_yticks(range(len(deps)), list(deps))
ejes[0].invert_yaxis()
encabezado(fig, "El cobre eleva el ROE sobre todo por el margen y la rotación",
           "Efecto de 1 desviación estándar de cada determinante sobre cada componente DuPont (EF, Driscoll-Kraay)")
guardar_figura(fig, "figura13_canales_dupont", "Gris: no significativo al 5 %.")

# Figura 14. El coeficiente del apalancamiento según el método de estimación
metodos = [("EF (Driscoll-Kraay)", res_ef_dk.params["apalancamiento_w"], res_ef_dk.std_errors["apalancamiento_w"]),
           ("EF (cluster empresa)", res_ef.params["apalancamiento_w"], res_ef.std_errors["apalancamiento_w"]),
           ("Efectos aleatorios", res_ea.params["apalancamiento_w"], res_ea.std_errors["apalancamiento_w"]),
           ("MCO agrupado", res_pool.params["apalancamiento_w"], res_pool.std_errors["apalancamiento_w"]),
           ("EF-VI (MC2E)", res_iv.params["apalancamiento_w"], res_iv.std_errors["apalancamiento_w"]),
           ("Anderson-Hsiao", res_ah.params["d_apalancamiento_w"], res_ah.std_errors["d_apalancamiento_w"]),
           ("Bootstrap por bloques", res_ef_dk.params["apalancamiento_w"], coef_boot["apalancamiento_w"].std())]
fig, ax = plt.subplots(figsize=(8.5, 5))
for k, (nombre, b, se) in enumerate(metodos):
    col_ = AZUL if abs(b / se) > 1.96 else (NARANJA if abs(b / se) > 1.645 else GRIS)
    ax.plot([b - 1.96 * se, b + 1.96 * se], [k, k], color=col_, lw=3, alpha=0.5, solid_capstyle="round")
    ax.plot(b, k, "o", color=col_, ms=10, mec="white", mew=1.5)
    ax.text(b + 1.96 * se + 0.15, k, f"{b:.2f}", va="center", fontsize=9, color=TINTA)
ax.axvline(0, color=TINTA, lw=0.9, ls=(0, (3, 3)))
ax.set_yticks(range(len(metodos)), [m[0] for m in metodos])
ax.invert_yaxis()
ax.grid(axis="x", color=GRIS_CLARO)
ax.grid(axis="y", visible=False)
ax.set_xlabel("Coeficiente de deuda / patrimonio sobre el ROE (IC 95 %)")
encabezado(fig, "El efecto de la deuda depende de cómo se trate su endogeneidad",
           "Coeficiente del apalancamiento con siete estimadores")
guardar_figura(fig, "figura14_apalancamiento_por_metodo",
               "Azul: significativo al 5 %; naranja: al 10 %; gris: no significativo.")

# Figura 15. Magnitud económica de cada determinante
mag = t19.set_index("Variable")
fig, ax = plt.subplots(figsize=(8.5, 4.3))
colores = [AZUL if pv < 0.05 else GRIS for pv in mag["p-valor"]]
ax.barh(range(len(mag)), mag["Efecto de 1 desv. est. sobre el ROE (p.p.)"], color=colores, height=0.6)
for k, (nombre, fila) in enumerate(mag.iterrows()):
    val = fila["Efecto de 1 desv. est. sobre el ROE (p.p.)"]
    ax.text(val + (0.1 if val >= 0 else -0.1), k, f"{val:+.2f} p.p.", va="center",
            ha="left" if val >= 0 else "right", fontsize=9.5, color=TINTA)
etiquetas_mag = [n if n == "Cobre +10 %" else f"{n} (+1 desv. est.)" for n in mag.index]
ax.set_yticks(range(len(mag)), etiquetas_mag)
ax.invert_yaxis()
ax.axvline(0, color=TINTA, lw=0.9)
ax.grid(axis="x", color=GRIS_CLARO)
ax.grid(axis="y", visible=False)
lim_ = mag["Efecto de 1 desv. est. sobre el ROE (p.p.)"].abs().max() * 1.35
ax.set_xlim(-lim_, lim_)
ax.set_xlabel("Cambio en el ROE trimestral (puntos porcentuales)")
encabezado(fig, "¿Cuánto mueve el ROE cada determinante?",
           f"Efecto estimado sobre el ROE (media del panel: {base['roe_w'].mean():.1f} %)")
guardar_figura(fig, "figura15_magnitud_economica", "Gris: no significativo al 5 %.")

# Figura 16. Trayectoria del ROE de cada empresa (pequeños múltiplos) frente a la mediana del panel
emp_orden = df.groupby("empresa")["roe_w"].median().sort_values(ascending=False).index
filas_f, cols_f = 5, 4
fig, ejes = plt.subplots(filas_f, cols_f, figsize=(13, 11), sharex=True, sharey=True,
                         gridspec_kw={"hspace": 0.45, "wspace": 0.12})
mediana_panel = df.groupby("fecha")["roe_w"].median()
for eje, emp in zip(ejes.flat, emp_orden):
    g = df[df["empresa"] == emp].set_index("fecha")["roe_w"]
    eje.plot(mediana_panel.index, mediana_panel.values, color=GRIS, lw=1, alpha=0.7)
    eje.fill_between(g.index, 0, g.values, where=g.values >= 0, color=AZUL, alpha=0.25, linewidth=0)
    eje.fill_between(g.index, 0, g.values, where=g.values < 0, color=ROJO, alpha=0.25, linewidth=0)
    eje.plot(g.index, g.values, color=AZUL, lw=1.3)
    eje.axhline(0, color=TINTA, lw=0.6)
    eje.set_title(emp.title(), fontsize=10, loc="left", pad=4)
    eje.set_ylim(-30, 45)
    eje.tick_params(labelbottom=True)      # años visibles en todos los paneles
for eje in list(ejes.flat)[len(emp_orden):]:
    eje.axis("off")
encabezado(fig, "Cada minera, su propia historia de rentabilidad",
           "ROE trimestral por empresa (azul) frente a la mediana del panel (gris), 2000-2025")
fig.subplots_adjust(top=0.88)
guardar_figura(fig, "figura16_roe_cada_empresa")

# Resumen automático de resultados clave (para redactar el artículo)
with open(DIR_SAL / "resumen_resultados.txt", "w", encoding="utf-8") as f:
    f.write("RESUMEN DE RESULTADOS CLAVE (generado por 04_analisis.py)\n\n")
    f.write(f"Muestra: {len(df)} observaciones, {df['empresa'].nunique()} empresas, 2000T1-2025T4; "
            f"regresión base con {len(base)} observaciones.\n")
    f.write(f"Varianza de ln(ROE): margen {t4.loc['Margen neto', 'Total (%)']:.1f} %, rotación "
            f"{t4.loc['Rotación', 'Total (%)']:.1f} %, multiplicador {t4.loc['Multiplicador', 'Total (%)']:.1f} %.\n")
    f.write(f"Hausman = {hausman:.2f} (p = {p_haus:.4f}); F efectos de empresa = {f_pool.stat:.2f}; "
            f"LM = {lm:.2f}.\n")
    f.write(f"Diagnóstico: Wald = {W:.1f}, Wooldridge F = {F_wool:.2f}, Pesaran CD = {CD:.2f} "
            f"(todas p < 0.05 si así lo indica la tabla 12).\n")
    for v in X1:
        f.write(f"EF Driscoll-Kraay - {ETIQUETAS[v]}: {res_ef_dk.params[v]:.3f} "
                f"(e.e. {res_ef_dk.std_errors[v]:.3f}, p = {res_ef_dk.pvalues[v]:.4f})\n")
    f.write(f"Granger: deuda -> ROE p = {t13.iloc[0]['p-valor']:.4f}; ROE -> deuda p = {t13.iloc[1]['p-valor']:.4f}\n")
    f.write(f"EF-VI: deuda = {res_iv.params['apalancamiento_w']:.3f} (p = {res_iv.pvalues['apalancamiento_w']:.4f}); "
            f"F primera etapa = {primera['f.stat'].iloc[0]:.1f}; Wu-Hausman p = {wu.pval:.4f}; Sargan p = {sargan.pval:.4f}\n")
    f.write(f"Anderson-Hsiao: persistencia ROE = {res_ah.params['d_roe_w_l1']:.3f}; "
            f"cobre = {res_ah.params['d_ln_cobre_f']:.3f}\n")
    f.write(f"Cobre +10 % -> ROE {res_ef_dk.params['ln_cobre'] * np.log(1.1):+.2f} p.p.\n")
    f.write(f"Monte Carlo 2026T4: ROE panel mediano {roe_panel.median():.2f} %, IC90 "
            f"[{roe_panel.quantile(0.05):.2f}; {roe_panel.quantile(0.95):.2f}], P(ROE<0) = "
            f"{100 * (roe_panel < 0).mean():.1f} %\n")

log.info("22 tablas (CSV y LaTeX), detalle_modelos.txt, resumen_resultados.txt y 16 figuras guardadas en /salidas")
