# P05 · Bitácora del proceso (borrador del paso 2)

Registro de cómo se construye P05 ("¿Cuántas redes tiene el internet venezolano?"): qué se probó, qué falló y qué se decidió. Se completa y se pule en la producción (paso 3).

## 1. Licencias: lo que cambió el método (paso 1)

- **RIPEstat, RDAP, PeeringDB y CAIDA quedaron fuera** por sus términos (ver `LICENCIAS.md`). En su lugar:
  - los volcados MRT crudos de RIS y RouteViews (los mismos datos que usa RIPEstat);
  - `lacnic.db` (política LAC-2018-3) para la ciudad de cada ASN;
  - el estado del registro y una codificación humana para el tipo de red.
- **Sin nombres de organizaciones** (decisión de Roberto, 7-dic): todo va por número de ASN y por ciudad.
- **M-Lab fuera:** ya se trabajó en otro proyecto de Kaimind. Q6 queda 🟡 (solo BGP).

## 2. Problemas técnicos y cómo se resolvieron

| Problema | Causa | Solución |
|---|---|---|
| `ModuleNotFoundError: comun` | `-P` no agrega la carpeta del script a la ruta de importación | Cada script agrega su propia carpeta (`sys.path.insert`) |
| `ValueError` con ASN como `4.768` (archivos de 2007) | Notación *asdot* de ASN de 32 bits | `asn_de` convierte `alto.bajo` → alto × 65.536 + bajo |
| Ciudades rotas (`M�rida`) | `lacnic.db` viene en Latin-1, no en UTF-8 | Se lee con `encoding="latin-1"` |
| El registro en segundo plano se cortaba en la primera línea | `-E` ignora `PYTHONIOENCODING`, y la consola cp1252 no acepta "→" | `comun.py` reconfigura stdout y stderr a UTF-8 |
| `route-views.chile` sin datos de dic-2026 | Dejó de archivar en jul-2026 | Se usa `route-views.peru` (PLAN, cambio 6) |
| Celdas de IANA como `192.0.0.170/32, 192.0.0.171/32` | El parser separaba por espacio antes que por coma | Expresión regular que extrae cada CIDR de la celda |
| Memoria al repartir el espacio IPv6 en /48 | Enumerar unidades: un /32 son 65.536 /48 | `visibilidad.propio`: tamaño del prefijo − tamaño de sus hijos directos. Es exacto y se comparó con fuerza bruta en 300 casos al azar (150 con intervalos) |
| `03_historia` emparejaba años y archivos por posición | Si faltaba un año, se corría la serie | Diccionario por año |
| La caché del *bootstrap* de Q4 nunca reutilizaba | La clave incluía los conteos | La clave es la máscara de prefijos visibles; los MOAS se resuelven con los conteos de la muestra completa |
| Descargas que fallan a veces (RIS, RouteViews) | Cortes de red transitorios | `descargar` reanuda (Range) con espera exponencial y hasta 10 intentos; en el corte todo se recuperó en ≤ 3 intentos |
| Un corte a mitad del procesamiento deja `_trabajo.duckdb` y su `.wal` | El reinicio de la PC (15:06) cortó route-views2 2018 mientras se procesaba | `procesar_mrt` borra la base y también el WAL antes de empezar, para que DuckDB no reproduzca un WAL viejo |
| `rrc00` 2013 con 164 filas venezolanas (contra ~21-24 mil los años vecinos) | El volcado de RIS viene **cortado de origen**: termina en `143.83.128.0/17`, sin el resto de IPv4 ni IPv6. Todos los de `rrc00` del 12-jun 16:00 al 18-jun-2013 están igual (~20 MB contra ~48 MB). El gzip está íntegro y el lector funciona bien: el MRT se recorrió a mano, registro por registro | Criterio de foto completa que no mira datos venezolanos y reemplazo por la más cercana completa en ±3 días: `bview.20130612.0800` (PLAN, cambio 13; `03_historia.py revisar`) |
| `rrc00` 2006 sin IPv6 | Los volcados de 2006 (formato TABLE_DUMP v1) solo traen IPv4; verificado en 4 de 21 en ±3 días | En Q6, 2006 queda sin dato (no en 0%). V no cambia: la historia de `route-views2` es solo IPv4 por diseño |
| `IndexError` en `visibilidad.matrices` al analizar la historia | En 2006 no hay ningún par IPv6, así que la tabla IPv6 queda vacía. Pandas devuelve un arreglo vacío de tipo float y numpy no lo acepta como índice | Se fuerza `int64` en los índices. No cambia ningún resultado con datos: solo evita el fallo en el caso vacío |
| **Descargas cortadas en silencio** (`rrc15` del corte, `rrc00` del 15-jun-2026) | Si el servidor cierra antes de tiempo, `http.client` a veces devuelve "fin del archivo" en vez de un error; `descargar` lo daba por completo y el lector de MRT paraba en silencio. Se detectó porque `rrc15` no traía IPv6, aunque el archivo de RIS sí lo trae (verificado hasta el final) | `descargar` compara con `Content-Length`/`Content-Range` y retoma si falta; probado con una descarga normal y otra retomada (idénticas). `revisar` (02 y 03) vuelve a bajar cada foto incompleta antes de darla por cortada de origen. PLAN, cambio 14 |

## 3. Cómputo

- **Máquina:** 4 núcleos y 15,8 GB de RAM, de los que quedan ~1-2 GB libres. Se usan 2 procesos.
- **Procesamiento de cada MRT:**
  - se lee en flujo con `pybgpkit_parser` (MIT) y DuckDB 1.5 limitado a 700 MB;
  - el crudo se borra al terminar;
  - quedan tres parquet chicos por foto: `pares` (rutas por par), `region` (orígenes de la región) y `ve` (rutas con origen venezolano).
- **Velocidad:** ~60 mil elementos por segundo. El corte de `rrc00` tarda ~20 min; los colectores chicos, 1-4 min.
- **Ventana de 30 días:** son 4 colectores × 30 días, ~7-8 h con 2 procesos. Se procesa del día más reciente hacia atrás, para tener días completos cuanto antes.

## 4. Decisiones tomadas durante la exploración

Están en `PLAN_ANALISIS.md`, "Cambios al plan", puntos 8-12. Cada una se escribió **antes** de calcular lo que afecta:

- **Punto 8:** sensibilidad de "tabla completa" contra el máximo global. `rrc15` solo tiene IPv4 y su mejor par trae ~75% del máximo.
- **Punto 9:** la ventana solo cuenta los días completos.
- **Punto 10:** los estratos de Q7 son `allocated` frente a "otro". La muestra queda en n = 69 y la planilla va en dos copias independientes.
- **Punto 11:** en Q5, "extranjero" es el país de registro del AS, no la ubicación física.
- **Punto 12:** Q4-bis, el país de registro del espacio IPv4 anunciado. Es nuevo, exploratorio y con tolerancia declarada antes de calcular.

## 5. Incidentes de cómputo

- **7-dic, 10:49 · Descarga de la historia detenida por falta de memoria.** Claude Code la detuvo porque el sistema quedó sin memoria mientras corrían a la vez:
  - los 2 procesos de descarga;
  - los análisis 02-08 en primer plano;
  - otras aplicaciones abiertas.
  
  Quedaron 3 de 46 fotos históricas, que están en caché: al reanudar no se repiten. Desde entonces no se corre ningún análisis mientras haya descargas en segundo plano.
- **7-dic, 11:02 · Se relanza la historia** (2 procesos, sin análisis en paralelo), con el OK de Roberto. La ventana de 30 días va después, cuando terminen los análisis de la historia.
- **7-dic, 15:06 · La PC se reinició.** La historia iba en 29 de 46 fotos (el log se cortó a las 11:34, con route-views2 2018 en proceso y rrc00 2019 a medio bajar). La ventana de 30 días no había arrancado.
- **7-dic, 18:01 · Se reanuda la historia** (2 procesos, sin análisis en paralelo). La caché por foto funcionó: no se repitió ninguna foto terminada, y el `.part` de rrc00 2019 se retomó con Range.

## 6. Contexto verificado (para el candidato 2, Q4-bis)

- **LACNIC agotó IPv4 el 19-ago-2020:** ese día anunció que había reservado el último bloque IPv4 disponible. Desde entonces solo asigna direcciones devueltas o recuperadas, por lista de espera. Fuentes:
  - comunicado de LACNIC: <https://www.lacnic.net/4848/2/lacnic/>;
  - "Fases de agotamiento de IPv4": <https://www.lacnic.net/1039/2/lacnic/phases-of-ipv4-exhaustion>.
- **Coincide con lo medido:** 0 de 56 redes de 2016-2020 anuncian solo espacio registrado fuera de VE, frente a 87 de 109 de 2021-2026.
- **Coincide con el quiebre:** hay un quiebre robusto en 2020 en la serie de ASN nuevos.
- **Coincidir no es causalidad.** En el texto se dice "coincide con", no "se debe a".
- **7-dic, 19:34 · Historia completa:** 46 de 46 fotos, sin errores.
- **7-dic, 19:42 · `revisar` detenido por falta de memoria del sistema** (Claude Code lo cortó; ~2 GB libres y 29 de 42,8 GB comprometidos, con Chrome y VS Code abiertos). Alcanzó a probar 6 candidatos de `rrc00` 2013: todos cortados (máx. IPv4 de un par ~225 mil, como el original). Quedan en caché, así que al relanzar no se repiten. Se espera el OK de Roberto para relanzar.
- **7-dic, 19:48 · `revisar` relanzado** con el OK de Roberto, después de cerrar Chrome (5,4 GB libres). Terminó a las 20:09, sin errores:
  - **2013:** los 17 candidatos más cercanos estaban cortados (par máximo ~225 mil prefijos IPv4). El 18.º, `20130612.0800`, está completo (467.650) y es el reemplazo previsto en el cambio 13.
  - **2026: `rrc00` del 15-jun-2026 00:00 también venía cortada de origen** (razón 0,345: 369 mil prefijos contra 1,07 millones). Se reemplaza por `20260614.1600` (completa: 1.094.534). Estaba empatada con `20260615.0800` y, por la regla de empate, gana la anterior. Sin este paso, el último año de la serie habría mostrado una caída que no existe.
  - **Comprobación manual:** `revisar` no recalcula la razón del otro colector cuando sube el máximo del año. Se verificó a mano que `route-views2` sigue completa: 0,975 en 2013 y 0,977 en 2026.
  - **IPv6:** las fotos que se analizan solo quedan sin IPv6 en 2006. El JSON también lista los originales de 2013 y 2026, pero esas fotos se reemplazaron por otras que sí traen IPv6.
- **7-dic, 20:12-20:17 · Primer intento de la ventana, detenido por nosotros** después de 1 foto nueva, al descubrir las descargas cortadas en silencio. Se corrigió `descargar` (cambio 14).
- **7-dic, 20:33 · Cadena relanzada en segundo plano:** `03 revisar` → `02 revisar` del corte → ventana de 30 días (2 procesos) → `02 revisar` de la ventana. Los análisis van después, sin descargas en paralelo, y **el corte se rehace entero**.
- **7-dic, 20:30 · `03 revisar` con el cambio 14:** `rrc00` del 15-jun-2026 se volvió a bajar y salió completa (par máximo: 1.094.441 IPv4 y 255.124 IPv6). Se usa la foto original, sin reemplazo. 2013 sigue cortada de origen (reemplazo `20130612.0800`). 2006 sigue sin IPv6.
- **7-dic, 20:34 · `02 revisar` del corte:** `rrc15` se volvió a bajar y salió completa (1.113.369 IPv4 y 267.475 IPv6, contra 833.958 y 0 antes). Las 10 fotos del corte quedan completas.
- **7-dic, ~20:36 · La ventana, detenida por falta de memoria** a los 2 minutos de arrancar (Claude Code la cortó; VS Code ocupaba ~4 GB). Se espera el OK de Roberto.

- **7-dic, 20:56 · Ventana relanzada** con el OK de Roberto (VS Code y Chrome cerrados, 7,3 GB libres). A las 00:06 iba en 89 de 120 fotos: días completos del 1-dic al 10-nov, más `rrc24` del 9-nov. Dos reintentos de red en `rrc00`, recuperados al primer intento.
- **8-dic, ~00:07 · La PC se apagó** con `rrc00` y `route-views2` del 9-nov a medio procesar. Los dos crudos ya estaban bajados completos (se verificaron con `gzip -t` y `bzip2 -t`). La caché por foto funcionó: no se repitió ninguna foto terminada.
- **8-dic, 01:04 · Primer intento de reanudar, fallido:** después del reinicio, la consola abre el Python 3.10, que no tiene `pybgpkit_parser`. Las 3 fotos con error no quedaron en caché. **Las librerías de P05 están en el Python 3.11 (Microsoft Store): correr siempre con `py -3.11`.**
- **8-dic, 01:05 · Ventana reanudada** con `py -3.11` (2 procesos, 8,4 GB libres). Faltan 31 fotos, ~1-1,5 h. Después corre `02 revisar --conjunto ventana`.
- **8-dic, 02:21 · Ventana terminada:** 119 de 120 fotos. Falta `route-views.flix` del 3-nov (HTTP 404). Se verificó en el índice de RouteViews: ese día el colector no tiene RIB de las 00:00 ni de las 02:00, y el primero es de las 04:04. **Es un hueco de origen.** Por el cambio 9 (fijado antes), el 3-nov no cuenta para A y se informa: quedan **29 días completos**.
- **8-dic, 02:21 · `02 revisar --conjunto ventana`:** 119 completas, 0 redescargas, 0 incompletas (`completitud_ventana.json`).
- **8-dic, ~02:25 · Se rehacen todos los análisis**, en cadena y sin descargas en paralelo: 02 → 03 → 04 → 05 → 06 → 07 → 08, con `py -3.11` (log: `analizar_8dic.log`). Se guardó aparte una copia de las salidas del 7-dic para comparar. Las planillas de codificación estaban en blanco, así que regenerarlas no pisa respuestas.
- **8-dic, 02:22-02:25 · Análisis rehechos** (02 → 08, todos con salida 0). Contra el 7-dic solo cambian la ventana (ahora hay A), los pares IPv6 de `rrc15` y la foto de `rrc00` 2026 (se usa la original). V, Q4, Q7 y Q8 quedan idénticos. Las planillas de codificación salen idénticas.
- **8-dic, 02:28 · Dos huecos del código contra el pre-registro, completados antes del CHECKPOINT 2** (el primario no cambia):
  - **02:** faltaban la rejilla de A (k × θ × d) y la comparación RIS frente a RouteViews dentro de la ventana. Ahora `rejilla_A`, `A_rango_zona_k_theta_d` y `T_A_ris_vs_routeviews`.
  - **03:** los dormidos no descontaban lo visto en la ventana, como pide Q3. Ahora lo hace con `data/p05/ventana_vistos_asn.json`; el resultado es el mismo (67).
- **8-dic · Escaneo de datos personales en `output/`:** 0 coincidencias.
- **8-dic · `CHECKPOINT_2.md` escrito.** Se espera el OK de Roberto.

## 7. Producción (8-dic, después del CHECKPOINT 2)

Decisiones de Roberto en el CHECKPOINT 2: `PLAN_ANALISIS.md`, cambios 15-18.

### Pendientes del análisis, cerrados antes de producir

- **IC de A:** *bootstrap* de routers con los mismos pares en todos los días de cada réplica (`bootstrap_A` en 02). Da 206-207.
- **Intervalo de los dormidos:** rejilla de k sobre las fotos anuales, el corte y la ventana, más las réplicas del *bootstrap* del corte. 02 las guarda en `data/p05/corte_bootstrap_visibles.npz`. Da 67 en todos los casos.
- **Reproducibilidad (PLAN §5.2), con `reproducibilidad.py`:** se rehicieron de cero 3 fotos del corte (route-views.flix, route-views.peru y rrc15). Los 8 JSON salieron idénticos.
- **Salto del CR1 entre 2023 y 2024:** la segunda red pasó de 2.436 a 6.560 bloques /24 (script aparte, sin cambios en el repo). Queda en `VALIDACION.md`.
- **Casos de la prueba hacia atrás y visibles que no cuentan:** son cambios de país de registro. Se verificaron en la NRO: AS7908 y AS19978 están en AR; AS14187 y AS52320, en CO.
- **Titular, tercera medida:** el consolidado de la NRO da 222 ASN desde 2019, igual que LACNIC; las fotos anuales dan 227.

### Lo que se produjo

| Pieza | Archivos | Notas |
|---|---|---|
| Cifras consolidadas | `09_cifras.py` → `output/p05_cifras.json`, `p05_series.json`, `p05_validacion.json`, `p05_asn.json` | Las fichas por ASN no tienen nombres. La ciudad sale normalizada con la misma función que Q8, con los tipeos corregidos |
| API v0 | `api/build_api.py`: `redes.json`, `series/redes.json`, `redes/asn/{asn}.json` (310), 13 indicadores y 6 descartes de P05 | Pruebas de coherencia nuevas (`pruebas_p05`), entre ellas una lista blanca de campos por privacidad. `--check` sin errores |
| Web | `web/src/components/Redes.jsx` ("Busca tu proveedor"), `cifras.js`, `Progress.jsx`, `Header.jsx`, `App.jsx`, `i18n.jsx`; logos en `web/public/logos/` | Atribución de RIS y RouteViews visible. `npm run build` sin errores, capturas sin errores de consola ni desbordes |
| Capas y GeoLibre | `10_capas.py` → `output/redes_sedes*.parquet`, `mar.parquet`, `vecinos.parquet`; `geolibre_project.py` → `geolibre/p05_video` y `p05_explorar.geolibre.json` | 279 de las 310 redes tienen una ciudad ubicable. Las otras 31 no tienen ciudad, la tienen ambigua o figura un estado. Coordenadas de GeoNames (cambio 19) |
| Video | `video/record_video.py` y `video/edit_video.py` → `video/p05_geolibre_bilingue.mp4` (1080 × 1350, 30 cuadros/s, 21,3 s) | Se graba solo el lienzo del mapa de GeoLibre, sin su interfaz. Mapa claro con el mar azul, sin mapa base de terceros |
| Lámina y figura | `lamina_proceso.py` → `output/como_verificamos.png`; `figuras.py` → `output/fig_historia.png` | Fondo claro, Poppins y paleta de la marca |

### Problemas y decisiones de producción

- **Paleta del video:** el turquesa de la marca (#7FD7C3) junto al verde (#4CAE7E) no pasa el validador (visión normal ΔE 14,5 < 15, y el turquesa casi se lee gris). El tercer grupo pasó al violeta (#635DC2). Azul #1F2AA5, verde y violeta pasan la separación para daltonismo y para visión normal en todos los pares. El azul queda fuera de la banda de luminosidad (es más oscuro): es el color de la marca y la leyenda lleva texto.
- **GeoLibre:** ⏮ retrocede un año (no vuelve al inicio), así que el grabador lo pulsa 32 veces. La primera carga falló por la red (más de 30 s) y se subió el tiempo de espera a 180 s.
- **Proyectos de GeoLibre:** se generan con `--base` local para grabar. **Antes del commit hay que regenerarlos con la URL raw de GitHub**: ninguna referencia a localhost en el repo.

### Cierre (8-dic, ~09:00)

- **Reproducibilidad repetida con el código final** (después de agregar `routers_corte`, `top2_espacio_24` y la concordancia de fechas): 13 de 13 JSON idénticos.
- **`verify_claims.py`:** las 24 afirmaciones exactas del post coinciden con `output/`, y todos los números del post, los comentarios, el `README` y `VALIDACION.md` están en `output/`. Encontró un redondeo mal escrito a mano en `VALIDACION.md` (Argentina: 29,7 → 29,6), que se corrigió.
- **`build_api.py --check`** al día (370 archivos). `npm run build` sin errores. Ninguna referencia a localhost en los proyectos de GeoLibre. El escaneo de datos personales en `output/` y en las fichas de la API da cero.
- **Commit:** ~3 MB, sin `exploracion-hoy/`, sin `data/` y sin el video (se sube directo a LinkedIn).
