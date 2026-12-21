# P05 · Plan de análisis (pre-registro)

**Escrito el 7 de diciembre de 2026, antes de calcular cualquier cifra venezolana.** Hasta este momento solo se comprobó que las fuentes existen, en qué fechas y con qué formato, y que el lector de MRT funciona en Windows (550 mil rutas en 2,3 s). No se contó ningún ASN venezolano ni se miró ningún resultado.

Este documento fija **antes** de mirar los datos qué se mide, con qué umbrales, qué cuenta como acuerdo entre fuentes y qué se publicaría en cada escenario. Después se reporta contra él, incluido lo que salga en contra. **Cualquier cambio posterior se anota al final, en "Cambios al plan", con su fecha y su motivo**, sin reescribir lo de arriba.

**La pregunta:** ¿cuántas redes propias tiene hoy el internet venezolano, cómo cambió ese número en el tiempo y cuánto podemos equivocarnos al contarlas?

**Encuadre:** infraestructura de red, no mercado (ver [`LICENCIAS.md`](LICENCIAS.md): las fuentes de RIPE NCC y LACNIC excluyen la investigación de mercado). No se usan "mercado", "participación", "competencia", "líder", "mejor" ni "peor".

## 0. Reglas de cómputo

- **Semilla `2026`** en todo lo aleatorio. Antes de muestrear, se ordena siempre por ASN (y, si aplica, por colector, par y prefijo).
- **Fecha de corte:** 1 de diciembre de 2026, 00:00 UTC. **Ventana de actividad:** 30 días, del 2 de noviembre al 1 de diciembre de 2026, con una foto diaria a las 00:00 UTC.
- **Archivos de LACNIC:** `delegated-lacnic-extended-20261201` para el corte. Para la historia, el archivo diario más cercano al **15 de junio** de cada año, de 2004 a 2026 (el formato *extended* existe desde 2013; antes se usa `delegated-lacnic`).
- **Cada descarga tiene caché por archivo**, reintentos con espera creciente y se retoma donde quedó. De cada MRT se guarda solo lo filtrado (parquet chico en `data/p05/`) y el crudo se borra.
- **Sin datos personales:** no se consulta el RDAP (ver `LICENCIAS.md`).

## 1. Puntos de observación (fijados antes de mirar)

| Proyecto | Colectores | Por qué |
|---|---|---|
| **RIPE RIS** | `rrc00` (Ámsterdam, multihop global), `rrc25` (Ámsterdam, multihop global), `rrc24` (Montevideo, multihop región LACNIC), `rrc15` (São Paulo, IX.br), `rrc16` (Miami, Equinix) | Dos vistas globales, la región y Miami, que es la puerta habitual de América Latina hacia EE. UU. |
| **RouteViews** | `route-views2` (Oregón, multihop), `route-views3` (multihop), `route-views.saopaulo`, `route-views.chile`, `route-views.flix` (Florida) | La misma lógica, con colectores y pares distintos |

- **Corte (V):** los 10 colectores.
- **Ventana de 30 días (A):** `rrc00`, `rrc24`, `route-views2` y `route-views.flix`, para acotar la descarga (unos 30 GB en flujo, sin guardar crudos). La sensibilidad de A al subconjunto de colectores se mide el día del corte, comparando V con los 10 colectores frente a V con estos 4.
- **Historia (Q2-Q4, Q6):** `rrc00` y `route-views2`, los únicos con datos desde 2004, en la foto del 15 de junio de cada año (00:00 UTC; si falta, la más cercana dentro de ±3 días).

**Par con tabla completa (*full table*):** un par cuenta si, en esa foto, anuncia al menos el **90% de los prefijos IPv4** del par con más prefijos de su mismo colector (IPv6 aparte, con la misma regla). Sensibilidad: 80% y 95%. Solo cuentan los pares con tabla completa: los parciales no ven todo internet y bajarían artificialmente la visibilidad.

## 2. Definiciones operativas: el embudo

| Nivel | Definición | Fuente principal | Contraste |
|---|---|---|---|
| **R · Registradas** | ASN con país `VE` y estado `allocated` o `assigned` en el archivo de LACNIC del corte | `delegated-lacnic-extended` | `nro-delegated-stats` de la misma fecha (**prueba de consistencia**: la NRO se arma con los archivos de los registros) |
| **V · Visibles** | ASN de R que **origina** al menos un prefijo visto por ≥ *k*% de los pares con tabla completa | RIS + RouteViews, el día del corte | Cada proyecto por separado (RIS frente a RouteViews) |
| **A · Activas** | ASN de R visible (con el *k* primario) en ≥ *d*% de los días de la ventana | Los 4 colectores de la ventana | RIS frente a RouteViews dentro de la ventana |

- **Valores primarios (fijados ahora):** ***k* = 10%** y ***d* = 90%**.
- **Rejilla de sensibilidad:** *k* ∈ {1 par, 5%, 10%, 25%, 50%} × *d* ∈ {50%, 90%, 100%} × umbral de tabla completa ∈ {80%, 90%, 95%}.
- **Zona de estabilidad:** *k* ∈ {5%, 10%, 25%, 50%}. "1 par" se reporta pero queda fuera de la zona: es demasiado permisivo (deja pasar fugas de rutas).
- **Unidad del titular:** el **ASN** ("red propia"). Como dato secundario, también se cuentan las **organizaciones**: ASN agrupados por el identificador opaco del archivo *extended*, sin nombres. Una organización puede tener varios ASN.

**Casos borde (decididos ahora):**

| Caso | Decisión |
|---|---|
| ASN venezolano que anuncia solo espacio registrado fuera de Venezuela | **Cuenta** en V (la red es venezolana). Se marca y se reporta cuántos son; sensibilidad sin ellos |
| Espacio registrado en Venezuela anunciado por un ASN extranjero (alquiler de IPv4, CDN) | **No cuenta** como red venezolana. En Q4 se reporta aparte: "espacio venezolano anunciado desde redes extranjeras" |
| ASN de 32 bits | Válidos, cuentan |
| ASN privados o reservados en los caminos (registro de uso especial de IANA: 0, 23456, 64496-131071, 4200000000-4294967295) | Se eliminan del camino. Si el **origen** es privado o reservado, la ruta se descarta |
| Prefijos más específicos que /24 (IPv4) o /48 (IPv6), rutas por defecto y bogons (registros de uso especial de IANA) | Se descartan |
| AS_SET | Si está en el origen, la ruta se descarta (origen ambiguo). Si está en medio del camino, el camino no se usa para Q5 |
| Anteponer el propio AS varias veces (*prepending*) | Se colapsa a una sola aparición |
| País de un AS extranjero (Q5) | El del archivo combinado de la NRO del corte |
| Redes extranjeras que dan servicio en Venezuela (por ejemplo, satelitales) | **Fuera** del conteo principal. Sin fuente limpia para evaluarlas, no se tratan en P05 |

## 3. Preguntas, métricas y qué se publicaría

### Q1. ¿Cuántas hay hoy?

- **Métricas:** R, V y A en el corte, con la rejilla completa.
- ***Bootstrap* sobre los puntos de vista:** se remuestrean los **pares** con tabla completa, con reposición, B = 2.000, y se recalcula V (y A, con sus 4 colectores). IC del 95% por percentiles.
  - Sensibilidad por **colector** (*bootstrap* por conglomerados). Con 10 colectores es una sensibilidad, no el intervalo principal, porque son pocos.
- **Banda de ruido diaria:** desviación estándar y rango de V en los 30 días.
- **RIS frente a RouteViews:**
  - índice de Jaccard entre los conjuntos de V;
  - diferencia relativa;
  - la lista de los ASN que solo ve un proyecto, explicando todos los que anuncien al menos un /22 equivalente.
- **LACNIC frente a la NRO en R:** los dos conjuntos de ASN con `VE`. Se lista y explica cada diferencia.
- **Expectativa declarada:** creemos que una parte no menor de R no se ve en BGP (ASN "dormidos"). No fijamos un valor.

### Q2. ¿Cómo cambió en el tiempo? (2004-2026)

- **Series anuales:**
  - **nuevas asignaciones**: los ASN `VE` que aparecen en la foto de junio de un año y no estaban en la del anterior;
  - **stock registrado** al 15 de junio;
  - **ASN visibles** al 15 de junio (`rrc00` + `route-views2`, con el *k* primario).
- **Sesgo de supervivencia:** se comparan las asignaciones por año reconstruidas con las fotos históricas contra las que se deducen de las fechas del archivo de hoy (que solo trae los ASN vigentes). Se reporta cuántos ASN asignados alguna vez ya no figuran.
- **Modelo de las nuevas asignaciones por año:**
  - Poisson con tendencia log-lineal.
  - Si hay sobredispersión, binomial negativa. Sobredispersión: χ² de Pearson / gl > 1,5, o prueba de Cameron-Trivedi con p < 0,05.
  - Se reporta la tasa anual de cambio con su IC del 95%.
- **Quiebres:**
  - PELT (`ruptures`, costo `l2`, penalización BIC = σ̂²·ln(n), con σ̂ estimada por la MAD de las diferencias).
  - Robustez: segmentación binaria con penalización ×2, y PELT con costo `rbf`.
  - **Un quiebre se reporta solo si los dos métodos lo encuentran a ±1 año.**
  - Con unos 23 años, la potencia es baja: si no aparece un quiebre, se dice "no detectamos", no "no hubo".
- **Comparación regional** (Colombia, Perú, Ecuador, Chile, Argentina; Brasil aparte, como escala):
  - ASN registrados (NRO) y visibles (mismos colectores y mismo *k*) por millón de habitantes, 2026.
  - Para la comparación, Venezuela también sale de la NRO, para usar una sola fuente.
  - **Venezuela va como rango con dos denominadores:** ONU WPP 2024 = 28.633,7 miles (1-jul-2026, variante media) e INE = ≈34,77 millones (interpolación geométrica 2025-2030 del INE; sensibilidad con 2025 = 34.446.036).
  - Los otros países usan WPP 2024 (Colombia 53.936,2; Perú 34.922,1; Ecuador 18.444,5; Chile 19.945,8; Argentina 46.003,7; Brasil 213.562,7 miles).

### Q3. ¿Cuánto tarda una red en "nacer" y cuánto dura?

- **Cohorte:** ASN `VE` asignados desde 2004, porque antes no hay fotos BGP comparables (truncamiento por la izquierda).
- **Tiempo hasta el primer anuncio visible:** en años, con la resolución de las fotos anuales. Censura a la derecha si nunca se vio hasta el corte.
- **Vida visible:** del primer al último año visible. Censura si sigue visible en el corte.
- **Kaplan-Meier** por cohorte de asignación (2004-2009, 2010-2015, 2016-2020, 2021-2026) y prueba *log-rank*.
  - **Modelo de Cox** solo si cada cohorte tiene ≥ 30 eventos y se cumple la proporcionalidad (Schoenfeld, p > 0,05).
- **ASN dormidos:** en R al corte y nunca vistos, ni en las fotos anuales ni en la ventana de 30 días. El intervalo sale de la rejilla de *k* y del *bootstrap* de pares del corte.
- **Limitación declarada:** con fotos anuales, un ASN que vivió menos de un año entre dos fotos puede no verse nunca. Los dormidos son una **cota superior** y se dice así.

### Q4. ¿Qué tan concentrado está el espacio de direcciones?

- **Métrica:** espacio IPv4 **anunciado** por cada ASN de V, en equivalentes /24 y sin doble conteo. Cada dirección se atribuye al origen del prefijo **más específico** que la cubre, como hace el ruteo. IPv6 aparte, en /48.
- **Indicadores:** HHI (0-10.000), Gini, CR1, CR4 y la curva de Lorenz.
  - Tendencia con las fotos anuales.
  - Sensibilidad: solo los prefijos registrados en Venezuela, frente a todo lo que anuncian los ASN venezolanos.
- **Incertidumbre:** con la rejilla de §2 y con el *bootstrap* de pares.
- **Sin etiquetas antimonopolio:** los umbrales del HHI que se usan en competencia ("altamente concentrado") no se aplican: esto es espacio de direcciones, no clientes ni ventas. Se describen el CR1 y el CR4 en palabras.
- **Advertencia en negrita en todos lados:** direcciones IP ≠ clientes. Con CGNAT, una red puede atender a muchos clientes con pocas IPv4. Se dice "**espacio de direcciones anunciado**".
- **Ajuste de distribuciones de tamaño** (Clauset-Shalizi-Newman, ley de potencias frente a lognormal, con razón de verosimilitud): **solo un anexo**, nunca el titular (lección de P02).

### Q5. ¿Cómo se conecta Venezuela con el mundo?

- **Vecino aguas arriba observado** de un ASN venezolano: el AS inmediatamente a la izquierda del origen en el camino (hacia el colector), después de la limpieza de §2.
  - Una adyacencia cuenta si la ven ≥ 2 pares con tabla completa.
  - Sensibilidad: 1 par, 5% y 10% de los pares.
- **Primer AS extranjero:** recorriendo el camino desde el origen hacia el colector, el primer AS cuyo país (NRO) no es `VE`.
- **Métricas:**
  - % de ASN de V con **un solo vecino aguas arriba observado**, con IC por *bootstrap* de pares y su sensibilidad al umbral;
  - cantidad de AS extranjeros distintos que aparecen como primera salida, y su concentración (HHI por espacio);
  - **"dependencia"**: la fracción del espacio venezolano anunciado cuyos caminos pasan por cada AS extranjero. El espacio de cada prefijo se reparte en proporción a los pares que lo ven por cada salida.
- **Contraste:** RIS frente a RouteViews.
  - Acuerdo por ASN en la clasificación "un solo vecino / más de uno": kappa de Cohen entre proyectos.
  - Diferencia en el % de ASN con un solo vecino.
- **Limitación conocida, declarada:** los colectores no ven bien los enlaces de respaldo ni muchos acuerdos de intercambio entre pares, así que **"vemos un solo proveedor" es una cota superior** de "tiene un solo proveedor".
- **Tono:** no se usan "vulnerabilidad" ni "riesgo"; es infraestructura descrita con datos.

### Q6. IPv6

- **Métrica:** % de los ASN de V que originan al menos un prefijo IPv6 visible (mismo *k*, sobre los pares IPv6 con tabla completa). Serie anual desde 2004 y comparación con los países de Q2, con el mismo método.
- **Segunda fuente del lado del usuario:** no hay ninguna limpia y gratuita (APNIC Labs no publica términos; M-Lab es CC0, pero se consulta por BigQuery y queda solo si Roberto lo aprueba). **Q6 queda 🟡 (solo BGP)** salvo esa decisión.

### Q7. ¿Qué tipo de redes son?

- **Señales limpias, sin nombres:**
  - el estado del registro de la organización: `allocated` = miembro proveedor de internet, `assigned` = usuario final (según LACNIC: banca, gobierno, universidades). Se enlaza por el identificador opaco del archivo *extended*;
  - el rol que se ve en BGP: si tiene ASN venezolanos aguas abajo;
  - el tamaño (espacio anunciado).
- **No se afirma el medio de acceso** (fibra, radio, satélite): no se ve desde datos públicos. Una categoría que no se pueda sostener no existe.
- **Muestra para codificar:** `muestra_codificacion.csv`, **n = 72 ASN**.
  - 8 estratos × 9 ASN: estado del registro (2) × tamaño (3 terciles de espacio anunciado entre los visibles, más "no visible").
  - Selección aleatoria con semilla 2026 después de ordenar por ASN.
  - Columnas vacías para **dos codificadores independientes**: Roberto y Daniel. Categorías: internet fijo, móvil, inalámbrico o satelital, empresa, gobierno, academia, banca, hosting o nube, otro, "no sé".
  - Guía de una página.
  - **La planilla del repo no trae nombres:** cada codificador consulta el ASN en el WHOIS público de LACNIC.
- **`codificacion.py`** (cuando vuelva la planilla):
  - kappa de Cohen;
  - precisión y sensibilidad de la heurística por clase, contra el consenso;
  - % de proveedores de internet con un estimador estratificado e IC de Wilson (y *bootstrap* como contraste).
- **Umbral:** kappa ≥ 0,60 para publicar categorías. Mientras la planilla no vuelva, Q7 es **🟡 provisional** y no entra al titular.

### Q8. ¿Dónde nacen las redes?

- **Fuente:** el campo `city` de `lacnic.db` (política LAC-2018-3) para cada ASN de R, no el RDAP.
- **Asignación a estados:** una tabla escrita a mano de cada texto de ciudad distinto → estado, con un estado "ambiguo" para los nombres que existen en más de un estado.
- **Caracas:** "Caracas" puede ser el Distrito Capital o municipios de Miranda (Chacao, Baruta, Sucre). Por eso **Distrito Capital y Miranda se unen en "Gran Caracas"** y el análisis se hace con 24 unidades.
- **Regla de descarte (fijada ahora):** si la ciudad está vacía o es ambigua en **más del 20% de R**, Q8 se descarta y se cuenta en "Lo que descartamos". Se reporta también el % sobre V.
- **Cruce con `estados.json` (P01):**
  - ASN por cada 100 mil construcciones;
  - correlación de Spearman con construcciones y con población (censo 2011 y GHS-POP 2010), con IC por *bootstrap* sobre las unidades (B = 2.000).
  - **Con solo 24 unidades, los intervalos serán anchos:** se publican igual.
- **Advertencia obligatoria:** la ciudad del registro es la **sede declarada**, no la cobertura. Sirve para "dónde nacen las redes", no para "dónde llega internet".
- **Licencia:** el cruce se publica en **ODbL**, porque deriva de P01.
- Si resiste, es material para la web, no para el titular.

## 4. Tolerancias y semáforo (declaradas antes de mirar)

| Prueba | 🟢 Publicable | 🟡 Con advertencia o como rango | 🔴 Descartada |
|---|---|---|---|
| **T-R** · LACNIC frente a la NRO (R) | Diferencia ≤ máx(3 ASN; 0,5%) y cada diferencia explicada | Diferencias explicadas, pero mayores | Diferencias sin explicación |
| **T-V1** · RIS frente a RouteViews (V, *k* primario) | Jaccard ≥ 0,90 **y** diferencia relativa ≤ 5% | Jaccard 0,80-0,90 o diferencia 5-10% → se publica el rango de los dos | Peor → se investiga; no hay titular con V |
| **T-V2** · rejilla de *k* (5-50%) y de tabla completa | (máx - mín) ≤ 5% del valor primario → un número redondeado | Si no → rango mín-máx de la zona | — |
| **T-V3** · *bootstrap* de pares (B = 2.000) | Ancho del IC del 95% ≤ 4% del valor | Más ancho → se publica el IC como rango | — |
| **T-V4** · ruido diario (30 días) | Desviación estándar ≤ 2% de V | Mayor → el titular usa A, o un rango | — |
| **T-A** · rejilla de *d* | (máx - mín) ≤ 5% del primario | Si no → rango | — |
| **T-Q5** · RIS frente a RouteViews (un solo vecino) | kappa ≥ 0,60 y diferencia ≤ 5 puntos | kappa 0,40-0,60 o diferencia 5-10 puntos | Peor |
| **T-Q7** · dos codificadores | kappa ≥ 0,60 | Sin planilla → provisional | kappa < 0,40 |
| **T-Q8** · cobertura de la ciudad | ≤ 20% vacía o ambigua | — | > 20% |

- **🟢 Publicable:** las dos fuentes coinciden dentro de la tolerancia, la cifra es estable en la rejilla y se reproduce.
- **🟡 Con advertencia o como rango:** solo una fuente, o la cifra es sensible a la definición.
- **🔴 Descartada:** va a `descartes.json` con el motivo.
- **Redondeo:** ninguna cifra se publica con más precisión de la que resiste. Si es estable, a la decena ("unas N"); si no, el rango.

## 5. Pruebas de cordura

1. **Los grandes aparecen.** AS8048, la red conocida públicamente como la de CANTV, está en R y es visible en los dos proyectos. Los 10 ASN con más espacio anunciado son visibles en RIS y en RouteViews.
2. **Reproducibilidad.**
   - Se borran de la caché 3 archivos elegidos al azar (semilla 2026) y se vuelve a correr todo: los JSON de `output/` tienen que salir idénticos.
   - Se repite con DuckDB 1.5.x.
3. **Prueba hacia atrás (15-jun-2015):** el método aplicado a esa fecha.
   - Ningún ASN visible puede faltar en el R de 2015, salvo los que se expliquen (por ejemplo, un cambio de país).
   - Se reportan V/R en 2015 y su coherencia con la serie de Q2.
4. **Sin datos personales:** un escaneo automático de `output/` busca correos, teléfonos y los campos `lacnic_legalRepresentative`, `vcard`, `email` y `tel`. Tiene que dar cero.
5. **Exploratorio:** el desfase entre "visible" y "con usuarios" no se ve desde el registro ni desde BGP. Solo si Roberto aprueba M-Lab se contrasta con su actividad por ASN, anotando costo y acceso. La velocidad por tipo de red queda para P06.

## 6. Qué publicaríamos en cada escenario

| Escenario | Condición | Titular |
|---|---|---|
| **A** | V pasa T-V1 a T-V4 en 🟢 | "Unas N redes propias se ven hoy en el internet venezolano", con el embudo R → V → A al lado |
| **B** | V es 🟡 (sensible a *k* o al proyecto) | "Entre X e Y redes propias se ven hoy…", con la explicación de por qué es un rango |
| **C** | V es inestable pero R y los dormidos resisten | Titular sobre el embudo: "De las R redes registradas en Venezuela, solo una parte se anuncia en internet", con su rango |
| **D** | Ningún nivel del embudo resiste | Sin titular de conteo. Se evalúan Q5 (conexión al exterior) o Q2 (historia) si están en 🟢 |

En el **CHECKPOINT 2** se presentan **tres titulares candidatos** que hayan pasado el semáforo, cada uno con su margen de error, y una recomendación. Entre ellos puede haber uno de conteo (Q1), uno del embudo o los dormidos (Q1 y Q3), uno de conexión al exterior (Q5) y uno de historia (Q2).

## 7. Guía de lenguaje (inicial; se completa en `VALIDACION.md`)

| Evitar | Usar | Por qué |
|---|---|---|
| "proveedores activos", "empresas de internet" | "redes propias (sistemas autónomos) visibles en internet" | Un ASN no es una empresa ni un proveedor: hay bancos, universidades y organismos |
| "participación de mercado", "el más grande del mercado", "competencia" | "espacio de direcciones anunciado" | IP ≠ clientes (CGNAT), y las fuentes excluyen la investigación de mercado |
| "lo confirman dos fuentes independientes" (para R) | "coinciden el archivo de LACNIC y el consolidado de la NRO, que se arma con los archivos de los registros" | No son independientes |
| "dos fuentes independientes" (para BGP) | "dos redes de colectores distintas (RIPE RIS y RouteViews)" | Distintos puntos de vista del mismo sistema de ruteo |
| "tiene un solo proveedor", "es vulnerable" | "vemos un solo vecino aguas arriba" | Los colectores no ven los enlaces de respaldo |
| "la red llega a…", "cobertura en el estado X" | "su sede registrada está en…" | La ciudad del registro no es la cobertura |
| "fibra", "inalámbrico" (por el nombre) | Nada | El medio de acceso no se ve en datos públicos |
| Causas: crisis, sanciones, emigración, regulación | Nada | P05 no mide causas |
| Bloqueos, cortes de luz o de internet, el sismo del 24-jun-2026 como gancho | Solo descripción con datos, si aparece, nunca como titular | Temas sensibles (regla 6 del prompt) |

## 8. Diferencias con el prompt (la realidad manda)

1. **RIPEstat fuera:** sus términos prohíben redistribuir. Todo sale de los MRT de RIS y RouteViews (ver `LICENCIAS.md`).
2. **RDAP fuera de lo publicado:** prohíbe redistribuir sin autorización escrita. Q8 se hace con `lacnic.db`. **Los nombres de las organizaciones quedan pendientes de una decisión de Roberto** (pedir autorización a LACNIC o publicar sin nombres).
3. **PeeringDB y CAIDA fuera:** Q7 se apoya en el registro y en la codificación humana; Q5, en los caminos BGP.
4. **Q6 sin segunda fuente limpia:** 🟡.
5. **La NRO no es independiente de LACNIC,** y su archivo empieza en octubre de 2019.
6. **INE 2026:** interpolación declarada.
7. **Disco:** hay 123 GB libres en C: (el prompt decía 15-20 GB). Igual se procesa en flujo y se borran los crudos.
8. **Tipografía:** el video de P04 usó Segoe UI. P05 usará **Poppins** (y Poppins SemiBold Italic para títulos) desde la carpeta de marca.

## Cambios al plan

**7-dic-2026 · CHECKPOINT 1 aprobado por Roberto:**

1. La tabla de licencias y este pre-registro quedan aprobados tal cual.
2. **Sin nombres de organizaciones.** No se pide autorización a LACNIC. La API y "Busca tu proveedor" funcionan por número de ASN y por ciudad.
3. **M-Lab queda fuera de P05:** ese análisis ya se hizo en otro proyecto de Kaimind. La prueba exploratoria de §5.5 no se hace, y Q6 queda 🟡 (solo BGP).
4. **Encuadre de infraestructura confirmado** (§7): nada de "mercado", "participación" ni "competencia".
5. **Usar nuestra propia API** (pedido de Roberto, "importante"). P05 la usa como **insumo** y también la amplía como **salida**:
   - **Insumo:** los scripts leen la API v0 publicada (`https://geopendatos.kaimindconsulting.com/api/v0/`), no copias a mano.
     - `estados.json`: construcciones (P01) y población (censo 2011, GHS-POP 2010) por estado, para Q8.
     - `indicadores.json`: `construcciones_total` (P01), para la tasa nacional.
     - `ciudades.json`: las 11 ciudades de P03 con sus municipios.
     - Si la API no responde, se usa la copia del repo (`web/public/api/v0/`). El script registra de cuál leyó y comprueba que sean idénticas: el 7-dic lo eran en `index`, `estados`, `ciudades` e `indicadores`.
   - **Métricas nuevas, fijadas antes de mirar:**
     - **N1:** redes visibles (V) por cada 100 mil construcciones a nivel nacional, con el mismo rango que V. Es contexto, no titular.
     - **N2:** redes con sede registrada en cada una de las 11 ciudades de P03. Es solo descriptiva: no hay prueba que la valide, va 🟡 con la advertencia de "sede, no cobertura", y solo si Q8 no se descarta.
   - **Salida:** P05 agrega a la misma API v0 los endpoints `redes.json`, `series/redes.json`, `redes/asn/{asn}.json` y sus entradas en `descartes.json`, como pide el prompt (§7.2).

**7-dic-2026 · Disponibilidad de datos (antes de procesar):**

6. **`route-views.chile` dejó de archivar a mitad de 2026** (la última carpeta es `2026.07`; no hay `2026.12`). Lo reemplaza **`route-views.peru`**, el colector regional de RouteViews más cercano a Venezuela con datos del 1-dic-2026. Los otros 9 colectores tienen su foto del 1-dic-2026 a las 00:00.
7. **Memoria:** la máquina tiene 15,8 GB de RAM con ~2 GB libres. Cada MRT se procesa en flujo, por lotes, con DuckDB limitado en memoria. Esto no cambia ningún método.

**7-dic-2026 · Durante la exploración (paso 2), antes de calcular cada cosa:**

8. **Sensibilidad agregada en V: tabla completa contra el máximo global.** `rrc15` solo tiene pares IPv4 y su mejor par trae ~75% del máximo global, así que la regla "θ × máximo del colector" deja entrar tablas parciales. El primario no cambia. Se reporta V con θ sobre el máximo global de cada familia, y las diferencias.
9. **Ventana:** un día cuenta para A solo si están los 4 colectores. Un día incompleto bajaría A, así que no entra y se informa.
10. **Q7, estratos:** el registro trae 3 señales (`allocated` 230, `assigned` 25, `sin_bloques` 55), no 2. Los estratos usan `allocated` frente a "otro" (`assigned` + `sin_bloques`). El estrato "otro × tercil 2" tiene 6 ASN: entran todos y la muestra queda en **n = 69**. Hay dos copias de la planilla, una por codificador, para que sean independientes, y la clave de estratos va aparte: los codificadores no ven las señales. La agrupación de categorías para las proporciones se fija en `codificacion.py` antes de ver respuestas.
11. **Q5, advertencia:** "primer AS extranjero" usa el país de **registro** del AS (NRO), no la ubicación física de sus enlaces. Un AS registrado en otro país puede tener equipos en Venezuela (dos de las primeras salidas son ASN que antes estaban registrados en VE).
12. **Q4-bis (nuevo, exploratorio): país de registro del espacio IPv4 que anuncian las redes venezolanas.** En la exploración apareció que 90 de 208 redes anuncian solo espacio IPv4 que **no** está en los bloques VE del archivo *extended* de LACNIC. Antes de calcular nada más, se fija lo siguiente:
    - **Métrica:** el espacio propio (/24, regla del más específico, k y θ primarios) de cada red visible, repartido por el país de registro del bloque según el archivo combinado de la **NRO** al corte (segunda fuente: cubre los 5 registros). El espacio que no cae en ningún bloque registrado se cuenta como "sin registro".
    - **Indicadores:**
      - % del espacio anunciado registrado en VE;
      - cantidad y % de redes visibles que anuncian **solo** espacio registrado fuera de VE;
      - lo mismo por cohorte del año de asignación del ASN (≤2015, 2016-2020, 2021-2026).
    - **Tolerancia (fijada antes de calcular):**
      - 🟢 si LACNIC y la NRO coinciden en el espacio "VE" con diferencia ≤ 2% y el % de redes "solo fuera" varía ≤ 5 puntos en la zona de la rejilla;
      - 🟡 si varía 5-10 puntos;
      - 🔴 si varía más.
    - **Lenguaje:** "registrado en otro país" describe el registro, no la propiedad ni el uso. No se afirma "arriendo" ni "compra": eso no se ve en los datos.
    - Es **exploratorio**: puede ir al post como dato secundario si queda 🟢. No es candidato a titular sin un OK explícito de Roberto.
    - **Nota de transparencia:** el rango en la rejilla **por cohorte** se agregó **después** de ver la cifra de la cohorte 2021-2026 (79,8%). Se le aplica la misma regla declarada (≤ 5 puntos). No es una tolerancia nueva.

**7-dic-2026 (18:20) · Fotos históricas incompletas en el origen (antes de analizar la historia):**

13. **Una foto cortada cuenta como faltante.** El registro de la descarga mostró que la foto de `rrc00` del 15-jun-2013 tenía 164 filas con origen venezolano, contra ~21-24 mil en los años vecinos. *Nota de transparencia:* la alarma vino de un conteo venezolano. Por eso se investigó el **archivo**, no la cifra: el volcado de RIS termina en `143.83.128.0/17`, sin el resto de IPv4 ni IPv6, y el gzip está íntegro. Todos los volcados de `rrc00` del 12-jun 16:00 al 18-jun-2013 están cortados igual (~20 MB, contra ~48 MB los completos). Antes de analizar la historia se fija un criterio que **no mira datos venezolanos** y se aplica a **todas** las fotos:
    - **Foto completa en IPv4:** su par con más prefijos IPv4 tiene al menos el **90%** (el mismo θ de tabla completa) de los prefijos del par con más prefijos entre los dos colectores ese año.
    - **IPv6:** `route-views2` es solo IPv4 por diseño. Una foto de `rrc00` sin ningún prefijo IPv6 queda **sin dato IPv6** para Q6 (no en 0%).
    - Una foto incompleta en IPv4 **cuenta como faltante** y se aplica la regla de §1: la más cercana dentro de ±3 días que sí sea completa, con el mismo criterio. **Empate:** la anterior al 15-jun.
    - Lo hace `03_historia.py revisar`, que guarda el resultado en `data/p05/registro/completitud_historia.json`. 04, 06 y el análisis de 03 leen las fotos con los reemplazos.
    - **Revisión manual de 2004-2017 (antes de escribir el código):**
      - todas las fotos cumplen (razón de 0,97 a 1,03), salvo `rrc00` 2013 (0,495);
      - el reemplazo esperado es `bview.20130612.0800`, 2 días y 16 h antes. Se verificó completo: 496.795 registros IPv4 y 14.056 IPv6, hasta `2c0f:ffd8::/32`.
    - **`rrc00` 2006 no trae IPv6** (formato TABLE_DUMP v1). Se verificó en 4 de los 21 volcados de ±3 días, que pesan lo mismo. En Q6, 2006 queda sin dato. En V, la foto de 2006 vale solo por IPv4, igual que todas las de `route-views2`.

**7-dic-2026 (20:30) · Descargas cortadas en silencio: un error nuestro (antes de analizar la ventana y de rehacer el corte):**

14. **Descargas cortadas sin aviso.**
    - **El error:** si el servidor cierra la conexión antes de terminar, `http.client` de Python no siempre lanza un error; a veces devuelve "fin del archivo". `descargar` aceptaba entonces un archivo cortado como completo, y el lector de MRT se detenía en silencio donde terminaba. Así pasó con:
      - **`rrc15` del corte:** su mejor par llegaba al 74% del máximo y no traía IPv6. El archivo de RIS está completo: se volvió a bajar y se recorrió hasta el final (1.155.386 prefijos IPv4 y 275.406 IPv6).
      - **`rrc00` del 15-jun-2026:** en RIS pesa 404 MB, como las fotos vecinas.
    - **Corrección del cambio 8:** se había atribuido el "máximo bajo" de `rrc15` a pares con tablas parciales. La causa real era la descarga cortada. La sensibilidad del cambio 8 se mantiene, pero su motivo era otro.
    - **Corrección del cambio 13 para 2026:** la foto no venía cortada de origen. El reemplazo por `20260614.1600` se revierte si al volver a bajarla sale completa. **2013 sí viene cortada de origen:** se verificó contra el archivo de RIS (los ~20 MB de la lista y el recorrido hasta el final). La falta de IPv6 de 2006 también se verificó en el origen.
    - **Arreglo en `comun.descargar`:** compara el tamaño bajado con el que anuncia el servidor (`Content-Length` o `Content-Range`). Si falta, retoma con Range. Se probó con una descarga normal y con una retomada a la mitad: los dos archivos salen idénticos byte por byte. Además, `ok.json` ahora guarda los bytes del crudo.
    - **Criterio de completitud para el corte y la ventana** (`02_bgp_visibilidad.py revisar`; no mira datos venezolanos):
      - por día, una foto es completa si su par con más prefijos tiene al menos el 90% del máximo de ese día entre los colectores, en IPv4 y también en IPv6 (salvo `route-views2`, que es solo IPv4);
      - una foto incompleta se **vuelve a bajar una vez**. Si sigue incompleta, viene cortada de origen y cuenta como **faltante**: en el corte, el colector falta y se informa; en la ventana, el día no cuenta (cambio 9);
      - en la historia, `03_historia.py revisar` también vuelve a bajar la foto antes de buscar un reemplazo en ±3 días (cambio 13).
    - **Alcance:** la historia ya pasó el criterio del cambio 13, salvo 2013 y 2026; su IPv6 crece de forma pareja de 2014 a 2025. En el corte, solo `rrc15` queda fuera del 90% (todas las demás fotos dan entre 0,94 y 1,00). Como esta revisión se hizo después de ver los resultados del corte, el corte se **rehace entero** (02, 04, 05, 06, 07, 08) con `rrc15` bien bajado, y se informa si alguna cifra cambia.

**8-dic-2026 · CHECKPOINT 2 aprobado por Roberto** (informe en `CHECKPOINT_2.md`):

15. **Titular:** "7 de cada 10 redes propias del internet venezolano nacieron desde 2019" (Q2). El embudo R → V → A (Q1) va en el cuerpo, y Q4-bis como dato técnico.
16. **Q4-bis aprobado para el post** (OK explícito, como pedía el cambio 12). Se dice "coincide con" el agotamiento de IPv4 en LACNIC, no "se debe a".
17. **Quiebres:** se publica solo el de 2020 en las nuevas asignaciones. Los de la serie de visibles (2009, 2014, 2019, 2024) pasan la regla de §3 al pie de la letra, pero son escalones cada 5 años exactos sobre una serie con tendencia: la regla de cambio de nivel no está pensada para eso. No se publican, y se informan en "Lo que descartamos" con este motivo.
18. **Q7:** la planilla de codificación se le entrega a Daniel junto con todo el paquete terminado, y se le pide que agregue la codificación. Mientras no haya dos codificaciones independientes no hay kappa, y Q7 sigue 🟡 provisional y fuera del post.

**8-dic-2026 · Producción:**

19. **Coordenadas de las ciudades: GeoNames (CC BY 4.0), solo para dibujar.** El mapa del video y la capa de GeoLibre ponen cada red en la ciudad de su sede (`lacnic.db`). Las coordenadas salen de GeoNames: lugar poblado con el mismo nombre en el mismo estado, el más poblado si hay varios. Ninguna cifra sale de GeoNames. Natural Earth, prevista para el mapa base, al final no se usó. Licencia verificada y citada en `LICENCIAS.md`.
