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
  A. Descriptivos: estadísticos, DuPont por empresa, correlaciones y descomposición
     de la varianza del ROE en sus tres componentes DuPont.
  B. Pruebas previas: multicolinealidad (VIF) y raíz unitaria (ADF y Fisher-ADF de panel).
  C. Elección del estimador: MCO agrupado vs efectos fijos (prueba F),
     MCO agrupado vs efectos aleatorios (Breusch-Pagan LM) y fijos vs aleatorios (Hausman).
  D. Diagnóstico de los residuos: heterocedasticidad por grupos (Wald modificado),
     autocorrelación (Wooldridge), dependencia transversal (Pesaran CD) y normalidad (Jarque-Bera).
  E. Robustez: errores Driscoll-Kraay, ROE sin winsorizar, ROA, regresores rezagados,
     modelo dinámico, submuestras, efectos temporales y heterogeneidad por tipo de metal.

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
             "d_ln_cobre": "Var. ln(cobre)", "d_ln_oro": "Var. ln(oro)", "d_tipo_cambio": "Var. tipo de cambio"}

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

AZUL, NARANJA, GRIS, TINTA = "#257de0", "#f47230", "#8a8a8a", "#2b2b2b"
plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 300, "savefig.bbox": "tight",
    "font.family": "DejaVu Sans", "font.size": 9.5, "axes.titlesize": 10.5,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.labelcolor": TINTA,
    "axes.edgecolor": "#bdbdbd", "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#ececec", "grid.linewidth": 0.6,
    "xtick.color": "#555555", "ytick.color": "#555555", "legend.frameon": False,
})
FUENTE = "Fuente: SMV, BCRP y Yahoo Finance. Elaboración propia."


def guardar_tabla(tabla, nombre, indice=True):
    """Guarda una tabla en CSV y en LaTeX (para pegarla en el artículo)."""
    tabla.to_csv(DIR_SAL / f"{nombre}.csv", encoding="utf-8", index=indice)
    tabla.to_latex(DIR_SAL / f"{nombre}.tex", index=indice, float_format="%.3f")


def guardar_figura(fig, nombre):
    """Agrega la nota de fuente y guarda la figura en alta resolución."""
    fig.text(0.01, -0.01, FUENTE, fontsize=7.5, color="#777777", ha="left", va="top")
    fig.savefig(DIR_SAL / f"{nombre}.png")
    plt.close(fig)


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


panel = df.set_index(["empresa", "fecha"])
X1 = ["apalancamiento_w", "ln_cobre", "ln_activos", "tipo_cambio"]     # Modelo 1
X2 = ["apalancamiento_w", "ln_cobre", "ln_activos", "ln_oro"]          # Modelo 2
base = panel[["roe_w"] + X1 + ["ln_oro"]].dropna()                     # misma muestra en ambos
log.info(f"Muestra de estimación: {len(base)} observaciones")

# ============================================================================
# A. DESCRIPTIVOS
# ============================================================================
# Tabla 1. Estadísticos descriptivos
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
guardar_tabla(t1.round(3), "tabla01_descriptivos")

# Tabla 2. Descomposición DuPont promedio por empresa
t2 = (df.groupby("empresa")
        .agg(N=("roe", "count"), Periodo=("periodo", lambda s: f"{s.min()}-{s.max()}"),
             ROE=("roe", "mean"), Margen=("margen_neto", "mean"), Rotacion=("rotacion", "mean"),
             Multiplicador=("multiplicador", "mean"), Deuda_patrimonio=("apalancamiento", "mean"),
             Moneda=("moneda", lambda s: "/".join(sorted(s.unique()))))
        .sort_values("ROE", ascending=False).round(3))
guardar_tabla(t2, "tabla02_dupont_por_empresa")
chequeo = df["margen_neto"] * df["rotacion"] * df["multiplicador"] - df["roe"]
log.info(f"Identidad DuPont: error máximo absoluto = {np.nanmax(np.abs(chequeo)):.2e}")

# Tabla 3. Matriz de correlaciones (incluye el retorno bursátil de Yahoo Finance)
corr_vars = ["roe_w", "apalancamiento_w", "ln_activos", "ln_cobre", "ln_oro",
             "tipo_cambio", "retorno_accion"]
t3 = df[corr_vars].corr().round(3)
t3.index = t3.columns = [ETIQUETAS.get(v, "Retorno de la acción (%)") for v in corr_vars]
guardar_tabla(t3, "tabla03_correlaciones")

# Tabla 4. ¿Qué componente DuPont explica más la variación del ROE?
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
guardar_tabla(t4, "tabla04_varianza_dupont")
log.info(f"Descomposición de varianza DuPont (N={len(pos)}): {t4.to_dict()}")

# ============================================================================
# B. PRUEBAS PREVIAS
# ============================================================================
# Tabla 5. Factor de inflación de la varianza (VIF): > 10 indica multicolinealidad seria
filas = []
for nombre, X in [("Modelo 1", X1), ("Modelo 2", X2)]:
    Xc = sm.add_constant(base[X])
    for j, v in enumerate(X, start=1):
        filas.append({"Modelo": nombre, "Variable": ETIQUETAS[v],
                      "VIF": round(variance_inflation_factor(Xc.values, j), 3)})
t5 = pd.DataFrame(filas)
guardar_tabla(t5, "tabla05_vif", indice=False)

# Tabla 6. Raíz unitaria
#  - Variables de empresa: prueba de Fisher-ADF de panel (Maddala y Wu, 1999):
#    P = -2 * suma(ln p_i) ~ chi2(2N), con la ADF de cada empresa (H0: todas tienen raíz unitaria).
#  - Variables macro (una sola serie): ADF en niveles (H0: raíz unitaria).
filas = []
for v in ["roe_w", "apalancamiento_w", "ln_activos"]:
    pvals = []
    for _, g in df.groupby("empresa"):
        s = g[v].dropna()
        if len(s) >= 20:
            pvals.append(adfuller(s, regression="c", autolag="AIC", result_object=False)[1])
    pvals = np.clip(pvals, 1e-12, 1)
    P = -2 * np.sum(np.log(pvals))
    p = stats.chi2.sf(P, 2 * len(pvals))
    filas.append({"Variable": ETIQUETAS[v], "Prueba": f"Fisher-ADF de panel ({len(pvals)} empresas)",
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
guardar_tabla(t6, "tabla06_raiz_unitaria", indice=False)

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

t7 = pd.DataFrame([
    {"Prueba": "F de efectos de empresa (MCO agrupado vs EF)", "Estadístico": f_pool.stat,
     "p-valor": f_pool.pval, "Conclusión": conclusion(f_pool.pval, "Usar EF", "MCO agrupado")},
    {"Prueba": "Breusch-Pagan LM (MCO agrupado vs EA)", "Estadístico": lm, "p-valor": p_lm,
     "Conclusión": conclusion(p_lm, "Usar EA antes que MCO", "MCO agrupado")},
    {"Prueba": "Hausman (EF vs EA)", "Estadístico": hausman, "p-valor": p_haus,
     "Conclusión": conclusion(p_haus, "Usar EF", "Usar EA")},
]).round(4)
guardar_tabla(t7, "tabla07_eleccion_estimador", indice=False)
log.info(f"F={f_pool.stat:.2f} (p={f_pool.pval:.4f}); LM={lm:.2f} (p={p_lm:.4f}); "
         f"Hausman={hausman:.2f} (p={p_haus:.4f})")

# Tabla 8. Resultados principales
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
guardar_tabla(t8, "tabla08_resultados_principales")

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

# Jarque-Bera de normalidad de los residuos
jb, p_jb = stats.jarque_bera(resid["e"])[:2]

t9 = pd.DataFrame([
    {"Prueba": "Wald modificado (heterocedasticidad por grupos)", "Estadístico": W, "p-valor": p_wald,
     "Conclusión": conclusion(p_wald, "Hay heterocedasticidad", "Homocedasticidad")},
    {"Prueba": "Wooldridge (autocorrelación de primer orden)", "Estadístico": F_wool, "p-valor": p_wool,
     "Conclusión": conclusion(p_wool, "Hay autocorrelación", "Sin autocorrelación")},
    {"Prueba": "Pesaran CD (dependencia transversal)", "Estadístico": CD, "p-valor": p_cd,
     "Conclusión": conclusion(p_cd, "Hay dependencia transversal", "Independencia")},
    {"Prueba": "Jarque-Bera (normalidad de residuos)", "Estadístico": jb, "p-valor": p_jb,
     "Conclusión": conclusion(p_jb, "No normales", "Normales")},
]).round(4)
guardar_tabla(t9, "tabla09_diagnostico_residuos", indice=False)
log.info(f"Wald={W:.1f} (p={p_wald:.4f}); Wooldridge F={F_wool:.2f} (p={p_wool:.4f}); "
         f"CD={CD:.2f} (p={p_cd:.4f}); JB={jb:.1f}")
# Con heterocedasticidad, autocorrelación y dependencia transversal, los errores
# Driscoll-Kraay (robustos a las tres) son la inferencia preferida en la robustez.

# ============================================================================
# E. ROBUSTEZ (todas con efectos fijos de empresa y errores Driscoll-Kraay)
# ============================================================================
def ef_dk(datos, dep, X, efectos_tiempo=False):
    m = datos[[dep] + X].dropna()
    return PanelOLS(m[dep], m[X], entity_effects=True,
                    time_effects=efectos_tiempo).fit(cov_type="kernel", kernel="bartlett")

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
guardar_tabla(t10, "tabla10_robustez")

# Tabla 11. El efecto del apalancamiento sobre el ROE, con más detalle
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
guardar_tabla(t11, "tabla11_apalancamiento_detalle")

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
# FIGURAS
# ============================================================================
por_trim = df.groupby("fecha").agg(roe_med=("roe", "median"),
                                   roe_p25=("roe", lambda s: s.quantile(0.25)),
                                   roe_p75=("roe", lambda s: s.quantile(0.75)),
                                   cobre=("precio_cobre", "first"), oro=("precio_oro", "first"))

# Figura 1. ROE del panel (mediana y rango intercuartílico) y precio del cobre
fig, (a1, a2) = plt.subplots(2, 1, figsize=(8.5, 6), sharex=True,
                             gridspec_kw={"height_ratios": [1.3, 1]})
a1.fill_between(por_trim.index, por_trim["roe_p25"], por_trim["roe_p75"], color=AZUL,
                alpha=0.15, linewidth=0, label="Rango intercuartílico")
a1.plot(por_trim.index, por_trim["roe_med"], color=AZUL, lw=2, label="Mediana")
a1.axhline(0, color=GRIS, lw=0.8)
a1.set_ylabel("ROE trimestral (%)")
a1.set_title("a) ROE de las mineras peruanas")
a1.legend(loc="upper left", ncol=2)
a2.plot(por_trim.index, por_trim["cobre"], color=NARANJA, lw=2)
a2.set_ylabel("US$ por libra")
a2.set_title("b) Precio internacional del cobre (promedio trimestral)")
fig.tight_layout()
guardar_figura(fig, "figura01_roe_y_cobre")

# Figura 2. Componentes DuPont: mediana y rango intercuartílico
titulos = {"margen_neto": "a) Margen neto (%)", "rotacion": "b) Rotación de activos (veces)",
           "multiplicador": "c) Multiplicador de capital (veces)"}
fig, ejes = plt.subplots(3, 1, figsize=(8.5, 7.5), sharex=True)
for eje, (v, titulo) in zip(ejes, titulos.items()):
    g = df.groupby("fecha")[v]
    eje.fill_between(g.median().index, g.quantile(0.25), g.quantile(0.75), color=AZUL,
                     alpha=0.15, linewidth=0)
    eje.plot(g.median().index, g.median(), color=AZUL, lw=2)
    eje.set_title(titulo)
fig.tight_layout()
guardar_figura(fig, "figura02_componentes_dupont")

# Figura 3. Mapa de calor del ROE promedio anual por empresa (escala divergente centrada en 0)
mapa = df.pivot_table(index="empresa", columns="anio", values="roe_w", aggfunc="mean")
mapa = mapa.loc[mapa.mean(axis=1).sort_values(ascending=False).index]
cmap = LinearSegmentedColormap.from_list("div", ["#dc3c3d", "#efefef", "#257de0"])
lim = 15
fig, ax = plt.subplots(figsize=(10, 6))
im = ax.imshow(mapa.values, aspect="auto", cmap=cmap, vmin=-lim, vmax=lim)
ax.set_xticks(range(len(mapa.columns)), mapa.columns, rotation=90)
ax.set_yticks(range(len(mapa.index)), [e.title() for e in mapa.index])
ax.grid(False)
for s in ax.spines.values():
    s.set_visible(False)
barra = fig.colorbar(im, ax=ax, shrink=0.8, pad=0.01, extend="both")
barra.set_label("ROE trimestral promedio del año (%)")
ax.set_title("ROE promedio anual por empresa (gris: cerca de 0; blanco: sin datos)")
ax.set_facecolor("white")
fig.tight_layout()
guardar_figura(fig, "figura03_mapa_calor_roe")

# Figura 4. Distribución del ROE por empresa (cajas ordenadas por la mediana)
orden = df.groupby("empresa")["roe_w"].median().sort_values().index
fig, ax = plt.subplots(figsize=(8.5, 6.5))
ax.boxplot([df.loc[df["empresa"] == e, "roe_w"].dropna() for e in orden], orientation="horizontal",
           widths=0.55, patch_artist=True, showfliers=True,
           boxprops=dict(facecolor="#cce3fd", edgecolor=AZUL),
           medianprops=dict(color=TINTA, lw=1.5), whiskerprops=dict(color=GRIS),
           capprops=dict(color=GRIS), flierprops=dict(marker="o", ms=3, mfc=GRIS, mec="none", alpha=0.6))
ax.set_yticks(range(1, len(orden) + 1), [e.title() for e in orden])
ax.axvline(0, color=GRIS, lw=0.8)
ax.set_xlabel("ROE trimestral winsorizado (%)")
ax.set_title("Distribución del ROE por empresa, 2000-2025")
fig.tight_layout()
guardar_figura(fig, "figura04_roe_por_empresa")

# Figura 5. Relación intra-empresa entre apalancamiento y ROE (variables centradas en la media de cada empresa)
m = df[["empresa", "apalancamiento_w", "roe_w"]].dropna()
xc = m["apalancamiento_w"] - m.groupby("empresa")["apalancamiento_w"].transform("mean")
yc = m["roe_w"] - m.groupby("empresa")["roe_w"].transform("mean")
pend, corte = np.polyfit(xc, yc, 1)
fig, ax = plt.subplots(figsize=(7, 5))
ax.scatter(xc, yc, s=14, color=AZUL, alpha=0.45, edgecolor="white", linewidth=0.4)
xs = np.linspace(xc.min(), xc.max(), 50)
ax.plot(xs, pend * xs + corte, color=NARANJA, lw=2, label=f"Pendiente intra-empresa = {pend:.2f}")
ax.axhline(0, color=GRIS, lw=0.8)
ax.axvline(0, color=GRIS, lw=0.8)
ax.set_xlabel("Deuda / patrimonio (desviación respecto de la media de la empresa)")
ax.set_ylabel("ROE (desviación respecto de la media, %)")
ax.set_title("Apalancamiento y ROE dentro de cada empresa")
ax.legend(loc="upper left")
fig.tight_layout()
guardar_figura(fig, "figura05_apalancamiento_roe_intra")

# Figura 6. Coeficientes e intervalos de confianza al 95 % en las especificaciones de robustez
fig, ejes = plt.subplots(1, 2, figsize=(10, 5), sharey=True)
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
        eje.errorbar(b, k, xerr=1.96 * se, fmt="o", color=color, ecolor=color, ms=6, capsize=3, lw=1.6)
    eje.axvline(0, color=TINTA, lw=0.8)
    eje.set_title(titulo)
    eje.set_xlabel("Coeficiente (IC 95 %, Driscoll-Kraay)")
ejes[0].set_yticks(range(len(nombres)), nombres)
ejes[0].invert_yaxis()
fig.text(0.99, -0.01, "Azul: significativo al 5 %. Gris: no significativo.", fontsize=7.5,
         color="#777777", ha="right", va="top")
fig.tight_layout()
guardar_figura(fig, "figura06_coeficientes_robustez")

# Figura 7. Descomposición de la varianza del ROE en componentes DuPont
fig, ax = plt.subplots(figsize=(7, 4.2))
comps = [c for c in t4.index if c != "Suma"]
yy = np.arange(len(comps))
ax.barh(yy - 0.2, t4.loc[comps, "Total (%)"], height=0.38, color=AZUL, label="Total")
ax.barh(yy + 0.2, t4.loc[comps, "Dentro de cada empresa (%)"], height=0.38, color=NARANJA,
        label="Dentro de cada empresa")
for k, c in enumerate(comps):
    ax.text(t4.loc[c, "Total (%)"], k - 0.2, f" {t4.loc[c, 'Total (%)']:.1f}%", va="center", fontsize=8)
    ax.text(t4.loc[c, "Dentro de cada empresa (%)"], k + 0.2,
            f" {t4.loc[c, 'Dentro de cada empresa (%)']:.1f}%", va="center", fontsize=8)
ax.set_yticks(yy, comps)
ax.invert_yaxis()
ax.axvline(0, color=GRIS, lw=0.8)
ax.set_xlabel("Participación en la varianza de ln(ROE) (%)")
ax.set_title("¿Qué componente DuPont mueve el ROE?")
ax.legend(loc="lower right")
fig.tight_layout()
guardar_figura(fig, "figura07_varianza_dupont")

# Figura 8. ROE contable (SMV) frente al retorno bursátil (Yahoo Finance)
m = df[["roe_w", "retorno_accion"]].dropna()
r = m.corr().iloc[0, 1]
fig, ax = plt.subplots(figsize=(7, 5))
ax.scatter(m["roe_w"], m["retorno_accion"], s=14, color=AZUL, alpha=0.45, edgecolor="white", linewidth=0.4)
b1, b0 = np.polyfit(m["roe_w"], m["retorno_accion"], 1)
xs = np.linspace(m["roe_w"].min(), m["roe_w"].max(), 50)
ax.plot(xs, b1 * xs + b0, color=NARANJA, lw=2, label=f"Correlación = {r:.2f} (N = {len(m)})")
ax.axhline(0, color=GRIS, lw=0.8)
ax.axvline(0, color=GRIS, lw=0.8)
ax.set_xlabel("ROE trimestral (%)")
ax.set_ylabel("Retorno trimestral de la acción (%)")
ax.set_title("Rentabilidad contable y rentabilidad bursátil")
ax.legend(loc="upper left")
fig.tight_layout()
guardar_figura(fig, "figura08_roe_vs_retorno_accion")

log.info("11 tablas (CSV y LaTeX), detalle_modelos.txt y 8 figuras guardadas en /salidas")
