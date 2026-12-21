# P05 · ¿Cuántas redes tiene el internet venezolano?

**7 de cada 10 redes propias del internet venezolano nacieron desde 2019.** De las 310 redes (sistemas autónomos) registradas en Venezuela, entre 222 y 227 recibieron su número desde 2019; en junio de 2018 había 88. Hoy se ven en internet unas 220: las dos grandes redes de colectores de rutas, RIPE RIS y RouteViews, ven exactamente las mismas.

> **EN** · *How many networks does Venezuela's internet have?* 7 in 10 of Venezuela's own internet networks (autonomous systems, ASNs) were born in 2019 or later: 222-227 of the 310 registered today, up from 88 in June 2018. New registrations grow 16.8% a year (95% CI 13.0-20.8), with a break in 2020 that coincides with IPv4 exhaustion at LACNIC. About 220 are visible on the internet today (217, 95% CI 217-218), and RIPE RIS and RouteViews, two different collector networks, see exactly the same set. Since 2021, 8 in 10 new networks announce only IPv4 addresses registered in another country. We publish every figure with its margin of error, and we list what we **discarded** ([`VALIDACION.md`](VALIDACION.md)). No organisation names are published; the API serves one record per ASN.

## Ábrelo tú mismo

- **[Busca tu proveedor](https://geopendatos.kaimindconsulting.com/#redes)**: la ficha de cada red por su número (ASN) o por la ciudad de su sede, sin nombres de organizaciones.
- **[Abrir en GeoLibre](https://web.geolibre.app/?welcome=0&theme=light&url=https%3A%2F%2Fraw.githubusercontent.com%2FKaimind-Technologies%2Fvenezuela-datos-abiertos%2Fmain%2Fp05-redes%2Fgeolibre%2Fp05_explorar.geolibre.json)**: cada red es un punto en la ciudad de su sede registrada, y el Time Slider la hace aparecer el año en que se asignó su número (1994-2026). Azul: nacida antes de 2019. Verde: desde 2019. Violeta: desde 2019 y anuncia solo direcciones IPv4 registradas en otro país. Dentro de cada ciudad, los puntos se separan en una espiral fija: la posición exacta no significa nada.
- **API:** [`redes.json`](https://geopendatos.kaimindconsulting.com/api/v0/redes.json), [`series/redes.json`](https://geopendatos.kaimindconsulting.com/api/v0/series/redes.json) y `redes/asn/{asn}.json` (por ejemplo, [`8048.json`](https://geopendatos.kaimindconsulting.com/api/v0/redes/asn/8048.json)).

## Qué es una "red propia"

Un **sistema autónomo** es una red con número propio (ASN) que anuncia sus direcciones IP al resto de internet por **BGP**, el protocolo con el que las redes se dicen unas a otras cómo llegar a cada dirección. Una red no es una empresa ni un cliente: hay proveedores de internet, pero también bancos, universidades y organismos.

## Método en 5 líneas

1. **Registradas (R):** los ASN con país VE en el archivo de LACNIC del 1-dic-2026, contrastado con el consolidado de la NRO.
2. **Visibles (V):** las que originan al menos un prefijo visto por el 10% o más de los routers con tabla completa de 10 colectores (5 de RIPE RIS y 5 de RouteViews).
3. **Activas (A):** visibles en el 90% o más de los días entre el 2 de noviembre y el 1 de diciembre de 2026.
4. **Historia:** 23 fotos anuales del registro y de BGP (15 de junio, 2004-2026), un modelo binomial negativo y tres métodos de detección de quiebres.
5. **Cuánto podemos fallar:** cada cifra se recalcula con una rejilla de umbrales y con 2.000 réplicas que remuestrean los routers (*bootstrap*), y las tolerancias se fijaron antes de mirar ([`PLAN_ANALISIS.md`](PLAN_ANALISIS.md)).

## El embudo

| Nivel | Cifra | Cuánto podemos fallar | Semáforo |
|---|---|---|---|
| **Registradas** | **310** ASN (300 organizaciones) | LACNIC y la NRO dan las mismas | 🟢 |
| **Visibles hoy** | **217**: unas 220 | IC 95% 217-218; rejilla 217-218; RIS y RouteViews: las mismas 217 | 🟢 |
| **Activas en el mes** | **195-218** | Según cuántos días se exija (todos o la mitad); con el 90%, 206 (IC 206-207) | 🟡 rango |
| **Nunca vistas** | **67** | Igual con cualquier umbral; es una cota superior | 🟡 cota |

## Hallazgos que resistieron las verificaciones

| Hallazgo | Cifra | Cómo se verificó |
|---|---|---|
| **7 de cada 10 redes registradas hoy nacieron desde 2019** | 222-227 de 310 (71,6-73,2%); en junio de 2018 había 88 | Tres medidas: fecha de LACNIC, fecha de la NRO y primera aparición en las fotos anuales |
| Las nuevas redes crecen cada año, con un quiebre en 2020 | +16,8% por año (IC 13,0-20,8), 2005-2026 | Binomial negativa (hay sobredispersión); el quiebre lo encuentran los tres métodos. Coincide con el agotamiento de IPv4 en LACNIC (agosto de 2020) |
| Unas 220 redes se ven hoy en internet | 217 (IC 217-218) | Dos redes de colectores distintas, rejilla de umbrales, *bootstrap* y 29 días de ruido diario |
| **Desde 2021, 8 de cada 10 redes nuevas anuncian solo direcciones IPv4 registradas en otro país** | 87 de 109 (79,8%); en 2016-2020, 0 de 56 | País de registro de cada bloque según la NRO; LACNIC coincide. Exploratorio, aprobado para el post ([`VALIDACION.md`](VALIDACION.md#q4-y-q4-bis--el-espacio-de-direcciones-ipv4-anunciado)) |
| El 87% del espacio IPv4 anunciado está registrado en Venezuela | 87,1% | LACNIC y la NRO coinciden |
| El 64,5% de las redes visibles anuncia IPv6 | 64,5% (en 2019: 30,5%) | 🟡 Solo BGP: no dice cuántos usuarios lo usan |
| Gran Caracas concentra el 38,7% de las sedes de las redes visibles | 38,7%; con Carabobo y Zulia, 62,7% | 🟢 Ciudad del registro de LACNIC. **Sede, no cobertura** |

En la web y en la API también están: la conexión con el exterior (47,5% de las redes visibles se ven con un solo vecino aguas arriba, una cota superior), el espacio anunciado por red y la comparación con la región (Venezuela tiene 8,9-10,8 redes registradas por millón de habitantes; Colombia 11,6 y Perú 7,8).

![Redes registradas y visibles por año, y redes registradas hoy según el año en que nacieron](output/fig_historia.png)

## Lo que descartamos (y por qué)

| Lo que parecía | Por qué no se publica |
|---|---|
| Cambios bruscos en las redes visibles en 2009, 2014, 2019 y 2024 | Son escalones cada 5 años exactos sobre una serie que crece todos los años: una prueba de cambio de nivel corta así cualquier tendencia. Solo se publica el quiebre de 2020 en las nuevas asignaciones |
| "El 47,5% de las redes depende de un solo proveedor" | Los colectores no ven los enlaces de respaldo. Lo que se mide es "un solo vecino aguas arriba observado", una cota superior, y se publica así |
| "El 85,3% de las redes presta internet a terceros" | Es una heurística del registro y de BGP. Hasta que dos personas codifiquen la muestra por separado y coincidan, no se publican categorías |
| "Hay exactamente 206 redes activas" | Depende de cuántos días se exige: entre 195 y 218. Se publica el rango |
| Cuántas redes son de fibra, de radio o satelitales | No aparece en el registro ni en BGP |
| Cuántos usuarios navegan por IPv6 | No hay una fuente abierta del lado del usuario con términos claros |
| Nombres de las organizaciones | El RDAP de LACNIC prohíbe redistribuirlos sin autorización escrita. Se publica por número de ASN y por ciudad |

## El proceso

```mermaid
flowchart LR
    F["Registro<br/>LACNIC · NRO"] --> R["Registradas<br/>310"]
    B["Ruteo BGP<br/>RIPE RIS · RouteViews<br/>10 colectores"] --> V["Visibles<br/>217"]
    R --> V
    V --> A["Activas<br/>195-218"]
    V --> X["Pruebas<br/>dos proyectos · rejilla<br/>bootstrap · 29 días"]
    X --> P["✅ Se publica<br/>si resiste"]
    X --> D["❌ Se descarta<br/>si no"]
```

Las pruebas, los criterios y la guía de lenguaje están en [`VALIDACION.md`](VALIDACION.md). La bitácora, con cada problema y cada decisión, en [`PROCESO.md`](PROCESO.md). El pre-registro y sus cambios fechados, en [`PLAN_ANALISIS.md`](PLAN_ANALISIS.md). La lámina del post lo resume: [`output/como_verificamos.png`](output/como_verificamos.png).

## Limitaciones

- **Ver una red no es medir sus usuarios.** BGP dice qué redes anuncian direcciones, no cuánta gente las usa ni a qué velocidad.
- **Los colectores ven mucho, pero no todo.** Ven las rutas que les llegan por los routers que colaboran con ellos; los enlaces de respaldo y muchos acuerdos entre redes no se ven.
- **Las fotos son anuales** (15 de junio) para la historia: una red que vivió menos de un año puede no aparecer. Por eso las "nunca vistas" son una cota superior.
- **La sede es la ciudad declarada en el registro**, no la cobertura de la red; 20 redes no tienen ciudad y 10 la tienen ambigua.
- **El país de registro de un bloque IPv4 no es su ubicación** ni dice quién lo usa.
- **Sin nombres de organizaciones** (condiciones del RDAP de LACNIC). Una organización puede tener varios ASN.
- **IPv6 tiene una sola fuente** (BGP), y el tipo de red es provisional hasta la codificación de dos personas.

## Reproducir

```bash
pip install -r ../requirements.txt                  # Python 3.11 en Windows: py -3.11 -P -E
py -3.11 -P -E 01_registro.py                       # LACNIC, NRO, lacnic.db y fotos del registro 2004-2026
py -3.11 -P -E 02_bgp_visibilidad.py descargar --conjunto corte     # 10 colectores, 1-dic-2026 (en segundo plano)
py -3.11 -P -E 02_bgp_visibilidad.py revisar --conjunto corte       # fotos cortadas (cambio 14)
py -3.11 -P -E 03_historia.py descargar             # 46 fotos anuales (~horas; reanudable)
py -3.11 -P -E 03_historia.py revisar               # fotos cortadas de origen (cambio 13)
py -3.11 -P -E 02_bgp_visibilidad.py descargar --conjunto ventana   # 4 colectores × 30 días (~7-8 h)
py -3.11 -P -E 02_bgp_visibilidad.py revisar --conjunto ventana
py -3.11 -P -E 02_bgp_visibilidad.py analizar       # Q1: R, V, A, rejilla, bootstrap, RIS frente a RouteViews
py -3.11 -P -E 03_historia.py analizar              # Q2-Q3: series, modelo, quiebres, supervivencia, dormidos
py -3.11 -P -E 04_concentracion.py                  # Q4 y Q4-bis
py -3.11 -P -E 05_transito.py                       # Q5
py -3.11 -P -E 06_ipv6.py                           # Q6
py -3.11 -P -E 07_clasificacion.py                  # Q7 (heurística y planilla de codificación)
py -3.11 -P -E 08_territorio.py                     # Q8 (sedes, cruce con nuestra API)
py -3.11 -P -E reproducibilidad.py preparar         # opcional: prueba de §5.2 (ver el docstring)
py -3.11 -P -E 09_cifras.py                         # cifras, series, validación y fichas por ASN
py -3.11 -P -E 10_capas.py                          # capas GeoParquet de las sedes (GeoNames)
py -3.11 -P -E geolibre_project.py --base https://raw.githubusercontent.com/Kaimind-Technologies/venezuela-datos-abiertos/main
py -3.11 -P -E figuras.py                           # output/fig_historia.png
py -3.11 -P -E lamina_proceso.py                    # output/como_verificamos.png
py -3.11 -P -E verify_claims.py                     # cada cifra de los textos contra output/
py -3.11 -P -E ../api/build_api.py                  # la API v0, con P05
```

Los volcados MRT se procesan en flujo y se borran; en `data/p05/` quedan solo parquet chicos por foto. Hacen falta ~1-2 GB de RAM libres por proceso.

### Video

Se grabó dentro de GeoLibre: [`video/record_video.py`](video/record_video.py) abre el proyecto, esconde la interfaz y captura el mapa año por año con el Time Slider, y [`video/edit_video.py`](video/edit_video.py) dibuja los textos bilingües, el contador, la leyenda y el cierre. Para probar capas locales en GeoLibre hace falta un servidor con lectura por rangos: [`../common/serve_range.py`](../common/serve_range.py).

## Licencias y atribución

**Cifras, series y fichas por ASN: CC BY 4.0.** El cruce con las construcciones de P01 (redes por cada 100 mil construcciones, por estado) se publica en **ODbL**. Detalle de cada fuente, con sus términos citados: [`LICENCIAS.md`](LICENCIAS.md).

- **LACNIC y NRO:** estadísticas de asignación de LACNIC (ftp.lacnic.net/pub/stats/lacnic) y de la NRO; archivo de geolocalización de LACNIC (política LAC-2018-3).
- **ONU:** United Nations, Department of Economic and Social Affairs, Population Division (2024). World Population Prospects 2024. CC BY 3.0 IGO.
- **GeoNames** (geonames.org), CC BY 4.0: coordenadas de las ciudades del mapa. **geoBoundaries** (CC BY 3.0 IGO): límites.
- **IANA** (CC0): registros de uso especial.

**RIPE NCC RIS** · [https://www.ripe.net/ris](https://www.ripe.net/ris)

<img src="../web/public/logos/ripe-ncc.svg" alt="RIPE NCC" height="40">

> The RIPE Routing Information Service (RIS) is a RIPE NCC service. With the help of network operators all over the world, RIS employs a globally distributed set of Remote Route Collectors (RRCs), typically located at Internet Exchange Points, to collect and store Internet routing data. Volunteers peer with the RRCs using the BGP protocol and RIS stores the update and withdraw messages. RIS data can be accessed via: - RIPEstat, the "one-stop shop" for all available information about Internet number resources. RIPEstat uses individual widgets to display routing and other information; - RIS Live, a real time BGP streaming API allowing server-side filtering of BGP messages by prefix or autonomous system; - RIS Raw Data, available for each route collector, with state dumps and batches of updates made available periodically; - RISwhois, that searches the latest RIS data for details of an IP address using a plaintext "whois"-style interface. It is useful when querying RIS data using scripts.

**RouteViews** · [www.routeviews.org](https://www.routeviews.org) · DOI [10.7264/1y7v-2d90](https://doi.org/10.7264/1y7v-2d90)

<img src="../web/public/logos/routeviews.svg" alt="RouteViews" height="56">

> This Report utilizes data provided by RouteViews (www.routeviews.org). Use of this data is subject to the CC BY 4.0 license.
>
> With contributions from network operators and volunteers all over the world, RouteViews collects BGP data by direct peering at Internet Exchange Points (IXPs) or multi-hop peering. Data are archived and made publicly available for download at archive.routeviews.org, lg.routeviews.org, and api.routeviews.org.

Fuentes de toda la serie: [`../DATA_SOURCES.md`](../DATA_SOURCES.md).
