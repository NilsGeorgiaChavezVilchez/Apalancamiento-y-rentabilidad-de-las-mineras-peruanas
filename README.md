# Carpeta N.º 3 – Base de datos y código

- **Estudiante:** Nils Georgia Chávez Vílchez
- **Código de matrícula:** 2024200493L
- **Curso:** Finanzas I (055D), UNCP, 2026-II, Unidad II
- **Tema N.º 87:** Apalancamiento y rentabilidad de las mineras peruanas: descomposición DuPont
- **Periodo:** `FECHA_INICIO = 2000-01-01`, `FECHA_CORTE = 2025-12-31` (2000T1 a 2025T4, 104 trimestres)
- **Fecha de extracción:** 25 y 26 de noviembre de 2026 (ver `log_ejecucion.txt`)
- **Repositorio GitHub:** https://github.com/NilsGeorgiaChavezVilchez/Apalancamiento-y-rentabilidad-de-las-mineras-peruanas

## Base obtenida

`datos_procesados/datos_procesados_2024200493L.csv`: panel no balanceado de **17 mineras, 2000T1-2025T4, 1489 observaciones empresa-trimestre**, 29 columnas separadas por punto y coma (`;`), con punto decimal. La primera columna es `Id` (1, 2, 3...), seguida de `anio`, `periodo` y `trimestre`; las filas están ordenadas por año, trimestre y empresa. Llave común: `empresa` + `anio` + `trimestre`.

- 13 mineras vigentes en la SMV y 4 que ya dejaron de reportar (Raura, Condestable, Yanacocha y Gold Fields La Cima). Incluir a las retiradas reduce el sesgo de supervivencia.
- Todas las filas son reales. Hay 31 trimestres con patrimonio negativo (Nexa Atacocha, Condestable y San Ignacio de Morococha) y 1 con activos totales en cero (Shougang 2005T1, inconsistencia de la fuente). En esas filas se conservan las cuentas, pero el ROE y las razones quedan vacías, así que la regresión usa **1457 observaciones**.
- Los estados de 2000-2010 siguen el plan contable anterior a las NIIF. Por eso `03_limpieza_datos.py` busca cada cuenta con varios nombres posibles (p. ej. "Ventas Netas (ingresos operacionales)" hasta 2010, "Ingresos de Actividades Ordinarias" desde 2011).

**SHA-256 de `datos_procesados_2024200493L.csv`:**

```
78bc3773ed2c2b9d869b47c35f1abf55d02caa11f0a4a90b2561b383c3851f91
```

## Fuentes y endpoints

| Vía | Fuente | Qué se extrae | Endpoint / URL |
|---|---|---|---|
| 1. API | BCRPData (BCRP) | Cobre LME (PN01652XM), oro LME (PN01654XM), tipo de cambio interbancario (PN01207PM); mensual | `https://estadisticas.bcrp.gob.pe/estadisticas/series/api/{codigo}/json/2000-1/2025-12` |
| 1. API | Yahoo Finance (yfinance) | Precio de cierre diario ajustado de 9 acciones (BVN.LM, CVERDEC1.LM, SCCO, MINSURI1.LM, VOLCABC1.LM, NEXAPEC1.LM, ATACOBC1.LM, BROCALI1.LM, CORAREI1.LM) | `yfinance.Ticker(t).history(start, end, interval="1d")` |
| 2. Scraping | SMV, Información Financiera | Estado de Situación Financiera y Estado de Resultados **individuales trimestrales** de 17 mineras (vigentes y retiradas) | `https://www.smv.gob.pe/SIMV/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12` → `Frm_DetalleInfoFinanciera.aspx` |

Empresas (código SMV). **Vigentes:** Buenaventura (50), Cerro Verde (93832), Southern Peru Copper Corporation, Sucursal del Perú (194), Minsur (168), Volcan (46703), Nexa Resources Perú (59), Nexa Resources Atacocha (74), El Brocal (255), Poderosa (300), Shougang Hierro Perú (76984), Santa Luisa (77), San Ignacio de Morococha (61) y Corona (14668). **Retiradas** (se consultan marcando la casilla "Retiradas" del portal): Raura (76), Condestable (75), Minera Yanacocha (112759), Gold Fields La Cima (112236), y los códigos antiguos de Volcan (203) y El Brocal (20084), que se unen a la serie de su código vigente.

Ninguna fuente necesita clave (`.env.example` se deja como plantilla). El scraping de la SMV usa una pausa de 1,5 s entre solicitudes y un User-Agent identificable. El `robots.txt` de www.smv.gob.pe redirige (301) a gob.pe/smv, y el de gob.pe no prohíbe la ruta `/SIMV/`. No hubo bloqueos, por eso no hay `incidencias_fuente.md`.

¿Por qué los estados financieros salen de la SMV y no de yfinance? yfinance solo entrega 4 o 5 trimestres de estados financieros, lo que no alcanza para 40 trimestres. Por eso yfinance se usa para los precios de las acciones (retorno trimestral, Tabla 3 y Figura 4).

## Orden de ejecución

Desde la carpeta del proyecto (Python 3.13):

```bash
pip install -r requirements.txt
python codigo/01_extraccion_api.py     # BCRP + yfinance  -> datos_crudos/api_*.csv / .json  (~30 s)
python codigo/02_scraping_web.py       # SMV              -> datos_crudos/smv_html/ y datos_crudos_2024200493L.csv (~3 a 4 h desde cero)
python codigo/03_limpieza_datos.py     # une y limpia     -> datos_procesados/datos_procesados_2024200493L.csv
python codigo/04_analisis.py           # tablas y figuras -> salidas/
```

`02_scraping_web.py` abre una sesión nueva del portal por empresa (si una consulta falla, la sesión ASP.NET queda inválida) y guarda cada página HTML descargada. Si los HTML ya existen en `datos_crudos/smv_html/`, no los vuelve a pedir (`USAR_CACHE = True`). Para una descarga completa desde cero, borra esa carpeta o pon `USAR_CACHE = False`.

## Estructura

```
codigo/            01_extraccion_api.py, 02_scraping_web.py, 03_limpieza_datos.py, 04_analisis.py
datos_crudos/      datos_crudos_2024200493L.csv (SMV, cuentas tal como aparecen en el portal, en texto)
                   smv_html/ (1490 páginas originales de la SMV), smv_indice_documentos.csv
                   api_bcrp_crudo.json / .csv, api_yfinance_crudo.csv
datos_procesados/  datos_procesados_2024200493L.csv
salidas/           tabla01 a tabla22 (.csv y .tex), detalle_modelos.txt, resumen_resultados.txt, figura01 a figura16 (.png, 300 dpi)
diccionario_variables.md, requirements.txt, .env.example, log_ejecucion.txt
```

## Modelo y análisis econométrico

ROE_it = a_i + b1·(Deuda/Patrimonio)_it + b2·ln(Cobre)_t + b3·ln(Activos)_it + b4·TC_t (o ln Oro_t) + e_it

La variable dependiente es el ROE trimestral, winsorizado al 1 % y 99 %, igual que la deuda/patrimonio. El margen, la rotación y el multiplicador DuPont solo se usan de forma descriptiva. Nunca entran como regresores, porque su producto es exactamente el ROE.

| Paso | Salida | Contenido |
|---|---|---|
| Descriptivos | tabla01 a tabla06, figuras 01 a 04, 12 y 16 | Estadísticos, DuPont por empresa, correlaciones, evolución del ROE y del cobre, mapa de calor y distribución del ROE por empresa |
| DuPont | tabla07, figura07 | Qué parte de la varianza de ln(ROE) explica cada componente (margen, rotación, multiplicador), total y dentro de cada empresa |
| Pruebas previas | tabla08, tabla09 | VIF (multicolinealidad); Fisher-ADF de panel (Maddala-Wu) y ADF de las series macro (raíz unitaria) |
| Elección del estimador | tabla10 | Prueba F (agrupado vs efectos fijos), Breusch-Pagan LM para panel no balanceado (agrupado vs aleatorios), Hausman (fijos vs aleatorios) |
| Resultados principales | tabla11 | MCO agrupado, efectos aleatorios, efectos fijos (Modelos 1 y 2, errores por cluster y Driscoll-Kraay) y efectos fijos de dos vías |
| Diagnóstico | tabla12 | Wald modificado (heterocedasticidad por grupos), Wooldridge (autocorrelación), Pesaran CD (dependencia transversal), Jarque-Bera |
| Robustez | tabla17, figura06 | ROE sin winsorizar, ROA, regresores rezagados, modelo dinámico, 2011-2025, 2000-2010, sin empresas retiradas, macro en diferencias |
| Apalancamiento en detalle | tabla18, figuras 05 y 14 | Efecto palanca (deuda × ciclo del cobre), no linealidad (deuda²) y heterogeneidad por metal principal |
| Mercado | figura08 | ROE contable frente al retorno bursátil |
| Causalidad y endogeneidad | tabla13, tabla14, tabla15 | Causalidad tipo Granger, variables instrumentales (MC2E) y modelo dinámico de Anderson-Hsiao |
| Canales DuPont | tabla16, figura13 | Por qué componente (margen, rotación o multiplicador) actúa el cobre sobre el ROE |
| Magnitud y bootstrap | tabla19, tabla20, figuras 11 y 15 | Magnitud económica de los efectos y bootstrap por bloques de empresa (semilla 493) |
| Monte Carlo | tabla21, tabla22, figuras 09 y 10 | Escenarios del precio del cobre y ROE simulado por empresa (semilla 493) |

`detalle_modelos.txt` guarda la salida completa de cada estimación.

## Uso de cada fuente en los resultados

- SMV: todas las tablas y figuras (ROE, DuPont, apalancamiento, tamaño).
- BCRP: tablas 01 a 03, 05, 06 y 08 a 22 (cobre, oro, tipo de cambio) y figuras 01, 05, 06 y 09 a 15 (cobre).
- Yahoo Finance: tablas 01 a 03, 05 y 06 y figuras 08 y 12 (retorno de la acción).

## Versiones

Python 3.13.18. Las librerías, con su versión exacta, están en `requirements.txt`.

## Citas (APA 7)

- Banco Central de Reserva del Perú. (2026). *BCRPData: Series estadísticas mensuales* [Base de datos]. Consultado el 25 de noviembre de 2026, de https://estadisticas.bcrp.gob.pe/estadisticas/series/api/
- Superintendencia del Mercado de Valores. (2026). *Información financiera de empresas emisoras* [Base de datos]. Consultado el 25 de noviembre de 2026, de https://www.smv.gob.pe/SIMV/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12
- Yahoo Finance. (2026). *Historical prices* [Base de datos, vía la librería yfinance 1.8.0]. Consultado el 25 de noviembre de 2026, de https://finance.yahoo.com/
