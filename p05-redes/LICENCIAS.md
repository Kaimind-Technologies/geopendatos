# P05 · Licencias y términos de uso de las fuentes

**Revisión en vivo: 7 de diciembre de 2026.** Cada término se leyó en la página o el archivo oficial de la fuente ese día; las citas son textuales.

**Regla de la serie:** Kaimind es una empresa. Si una fuente es no comercial (NC), tiene términos dudosos, exige un acuerdo o prohíbe redistribuir lo que publicaríamos, **no se usa**, y se anota por qué. Usar datos gratis no la vuelve apta, ni siquiera "porque es open source".

## Resumen

| Fuente | Para qué en P05 | Licencia o términos | ¿Puede usarla una empresa y publicar lo derivado? | Decisión |
|---|---|---|---|---|
| **RIPE RIS, datos crudos (MRT)** | Visibilidad (V, A), historia, concentración, tránsito, IPv6 | *RIS Commercial Use Terms and Conditions*: permiso revocable por defecto, **también para derivados comerciales**, con logo + enlace + texto fijo | Sí, con la atribución completa | 🟢 **Entra** |
| **RouteViews (MRT)** | Segunda fuente de todo lo de BGP | **CC BY 4.0** + *Commercial Terms of Use* (atribución, logo, texto fijo) | Sí, con la atribución completa | 🟢 **Entra** |
| **LACNIC, `delegated-lacnic(-extended)`** + archivo diario 2004-2026 | Nivel R, historia de asignaciones, estado del registro (Q7) | Sin licencia explícita; el README no pone condiciones | Sí en los hechos (estadísticas públicas del registro); sin texto que lo autorice expresamente | 🟡 **Entra** (ver nota 1) |
| **NRO, estadísticas combinadas** (`nro-delegated-stats`) | Segunda fuente del nivel R, país de los AS extranjeros, comparación regional | Sin licencia explícita; propósito declarado: *"facilitate research on and analysis"* | Igual que LACNIC | 🟡 **Entra** (ver nota 1). **No es independiente de LACNIC** |
| **LACNIC, `lacnic.db` (política LAC-2018-3)** | Ciudad de cada ASN (Q8) | Política LAC-2018-3: *"available for the community to download freely"* | Sí | 🟢 **Entra** (reemplaza al RDAP en Q8) |
| **RIPEstat Data API** | El prompt lo proponía para casi todo | T&C art. 3.3: **prohíbe re-empaquetar, compilar o redistribuir**; uso comercial solo con permiso escrito; art. 3.2: toda investigación se notifica | No sin permiso escrito | 🔴 **Fuera** → se usan los MRT de RIS |
| **LACNIC RDAP / WHOIS** | Nombre de la organización, dirección | Uso aceptable: **prohíbe "investigaciones de mercado"** y **la redistribución**; publicar todo o parte exige **autorización previa y por escrito** | No sin autorización | 🔴 **Fuera de lo publicado** (ver nota 2) |
| **PeeringDB** | Tipo de red (`info_type`) | AUP: nada se reproduce ni almacena sin permiso salvo "Internet operational purposes"; excluye *"any other commercial application"* | No | 🔴 **Fuera** |
| **CAIDA** (AS Rank, AS Relationships) | Relaciones entre AS | Public AUA: licencia *"non-transferable"*, *"No license is granted for any other purpose"*; hay que citar **y reportar** cada publicación | Dudoso para redistribuir en una API | 🔴 **Fuera** → los vecinos se infieren de los caminos BGP |
| **APNIC Labs** (IPv6 por AS) | Segunda fuente de IPv6 del lado del usuario | No se encontraron términos publicados | Dudoso | 🔴 **Fuera** → Q6 queda 🟡 (solo BGP) |
| **M-Lab (NDT)** | Exploratorio: actividad por ASN, IPv6 del lado del usuario | **CC0 1.0** | Sí | ⚪ **No se usa en P05** (decisión de Roberto, 7-dic: ese análisis ya se hizo en otro proyecto de Kaimind) |
| **Ookla Open Data** | — | CC BY-NC-SA 4.0 | No (NC) | 🔴 **Fuera** (decisión previa) |
| **Google Earth Engine** | — | Uso comercial no permitido en el plan gratuito | No | 🔴 **Fuera** (decisión previa; no se volvió a revisar porque no se usa) |
| **ONU, World Population Prospects 2024** | Población (tasas por millón) | **CC BY 3.0 IGO** (verificado en la planilla oficial) | Sí | 🟢 **Entra** |
| **INE, Proyecciones de población 2000-2050** (base censo 2011) | Denominador alternativo para Venezuela | Publicación oficial; la web del INE dice "Todos los derechos reservados" | Se **cita** una cifra con su fuente, como en P03; no se redistribuye la tabla | 🟡 **Entra como cita** (ver nota 3) |
| **IANA**, registros de ASN y direcciones de uso especial | Limpiar ASN privados o reservados y bogons | **CC0 1.0** | Sí | 🟢 **Entra** |
| **Natural Earth** | Mapa base claro (mar y países vecinos) del video | **Dominio público** | Sí | ⚪ **Al final no se usó** (8-dic): el mar es un rectángulo y los países vecinos salen de geoBoundaries |
| **GeoNames** (`VE.zip`, `admin1CodesASCII.txt`) | Coordenadas de la ciudad de la sede de cada red, solo para dibujar los puntos del video y de la capa de GeoLibre | **CC BY 4.0** (verificado el 8-dic-2026) | Sí, con atribución | 🟢 **Entra** (agregada el 8-dic, en producción) |
| **geoBoundaries** ADM0/ADM1 (ya en el repo) | Silueta del país y estados | CC BY 3.0 IGO | Sí | 🟢 **Entra** |
| **P01, `estados.json`** (nuestra API) | Cruce territorial (Q8) | ODbL (derivado de Overture) | Sí, compartiendo igual | 🟢 **Entra**; el cruce se publica en ODbL |
| **Wikidata** | Posible respaldo para nombres | CC0 | Sí | ⚪ No sirve: **un solo** ítem venezolano tiene ASN |
| **Software:** `pybgpkit-parser` (MIT, probado en Windows), `lifelines` (MIT), `ruptures` (BSD-2), `statsmodels` (BSD-3), DuckDB (MIT), pandas (BSD-3) | Lectura de MRT y estadística | Licencias libres | Sí | 🟢 **Entra**. El *broker* de BGPKIT **no** se usa: las URL de RIS y RouteViews se arman a mano |
| **Tipografías:** Poppins (SIL OFL 1.1, verificada en la carpeta de marca), Source Code Pro (SIL OFL) | Figuras, lámina, video | OFL | Sí | 🟢 **Entra**. Caffie Lofie **no** se usa |

**Notas:**

1. **Estadísticas de LACNIC y NRO.** No traen una licencia escrita, pero son el formato estándar con el que los cinco registros publican sus asignaciones para la comunidad, y el README de LACNIC no impone condiciones. Contienen solo hechos del registro: número de ASN, país, fecha, estado y un identificador opaco. Se usan citando la fuente. 
2. **Nombres de las organizaciones.** Sin el RDAP, la API no puede publicar el nombre de la organización de cada ASN, y "Busca tu proveedor" funcionaría **por número de ASN y por ciudad**, no por nombre. **Decisión de Roberto (7-dic-2026): sin nombres.** No se pide autorización a LACNIC. Para la planilla de codificación (Q7), Roberto y Daniel consultan cada ASN uno por uno en el WHOIS público de LACNIC, como cualquier usuario. **Los nombres no se guardan en el repo** ni en `output/`.
3. **Población de Venezuela en 2026.** El INE publica su proyección en pasos de 5 años: **2025 = 34.446.036** y **2030 = 36.111.627** (*Proyecciones de población por edad y sexo, 2000-2050*, calculadas en 2013 con base en el censo 2011). **El valor de 2026 no está publicado.** La cifra "~34,8 millones" del prompt coincide con una interpolación geométrica entre 2025 y 2030 (≈34,77 millones), así que se publica como **interpolación nuestra, declarada**, con el valor de 2025 como sensibilidad.

## Lo que cambia respecto del prompt

| El prompt decía | La realidad | Cambio |
|---|---|---|
| Visibilidad, vecinos e historial con RIPEstat | Sus términos prohíben redistribuir y exigen permiso escrito para uso comercial | Todo sale de los **MRT de RIS y de RouteViews**: más descarga, misma información y términos limpios |
| Organización, ciudad y estado del ASN por RDAP | El RDAP prohíbe redistribuir y publicar sin autorización escrita | **Q8 con `lacnic.db`** (ciudad por ASN, de libre descarga). **Sin nombres** (decisión de Roberto, nota 2) |
| Tipo de red con PeeringDB | Su AUP excluye el uso comercial | **Q7 con el estado del registro** (`allocated` = miembro proveedor de internet, `assigned` = usuario final: banca, gobierno, universidades), el rol que se ve en BGP y la **codificación de Roberto y Daniel** |
| Relaciones de CAIDA "si la licencia lo permite" | No lo permite para una API pública | Los vecinos aguas arriba se infieren de los caminos BGP con reglas propias y declaradas |
| LACNIC frente a la NRO como dos fuentes del nivel R | La NRO **se arma con los archivos de los registros**, incluido el de LACNIC; su archivo empieza en octubre de 2019 | Es una **prueba de consistencia**, no una segunda fuente independiente; se dice así en el texto |
| INE ~34,8 millones para 2026 | No publicado | Interpolación declarada (nota 3) |
| "El mercado de proveedores de internet" | Las condiciones de RIPE NCC (art. 3.4) y del RDAP de LACNIC excluyen la **investigación de mercado** | **Encuadre de infraestructura:** "las redes", "cómo se conecta Venezuela". Nada de "mercado", "participación" ni "competencia" en los textos |

## Licencia de lo que publica P05

- **Cifras, series y fichas por ASN: CC BY 4.0.** Es compatible con RouteViews (CC BY 4.0), con la ONU (CC BY 3.0 IGO) y con las condiciones de RIS.
- **El cruce con P01** (ASN por cada 100 mil construcciones, por estado) deriva de datos ODbL, así que **se publica en ODbL**, igual que `estados.json`.

**Atribución obligatoria en la web, el README y la API.** Es parte de las condiciones de RIS y de RouteViews, no una cortesía:

- **RIPE NCC RIS:** logo de RIPE NCC, enlace a https://www.ripe.net/ris y este texto, sin cambios:
  > The RIPE Routing Information Service (RIS) is a RIPE NCC service. With the help of network operators all over the world, RIS employs a globally distributed set of Remote Route Collectors (RRCs), typically located at Internet Exchange Points, to collect and store Internet routing data. Volunteers peer with the RRCs using the BGP protocol and RIS stores the update and withdraw messages. RIS data can be accessed via: - RIPEstat, the "one-stop shop" for all available information about Internet number resources. RIPEstat uses individual widgets to display routing and other information; - RIS Live, a real time BGP streaming API allowing server-side filtering of BGP messages by prefix or autonomous system; - RIS Raw Data, available for each route collector, with state dumps and batches of updates made available periodically; - RISwhois, that searches the latest RIS data for details of an IP address using a plaintext "whois"-style interface. It is useful when querying RIS data using scripts.
- **RouteViews:** logo de RouteViews (https://www.routeviews.org/routeviews/logos/), enlace a www.routeviews.org, DOI 10.7264/1y7v-2d90 y:
  > This [Product/Report] utilizes data provided by RouteViews (www.routeviews.org). Use of this data is subject to the CC BY 4.0 license.
  >
  > With contributions from network operators and volunteers all over the world, RouteViews collects BGP data by direct peering at Internet Exchange Points (IXPs) or multi-hop peering. Data are archived and made publicly available for download at archive.routeviews.org, lg.routeviews.org, and api.routeviews.org.
- **ONU:** "United Nations, Department of Economic and Social Affairs, Population Division (2024). World Population Prospects 2024. CC BY 3.0 IGO."
- **LACNIC y NRO:** "Estadísticas de asignación de LACNIC (ftp.lacnic.net/pub/stats/lacnic) y de la NRO; archivo de geolocalización de LACNIC (política LAC-2018-3)."
- **IANA** (CC0), **Natural Earth** (dominio público) y **geoBoundaries** (CC BY 3.0 IGO), como en P01-P03.

## Privacidad

- `lacnic.db` y los archivos `delegated` **no traen datos personales**. Campos verificados en `lacnic.db`: `aut-num`, `inetnum`, `city`, `country`, `created`, `changed`, `status`, `remarks` y `source`. Antes de usar `remarks` (708 líneas en todo el archivo), se revisa que no tengan nombres ni contactos; si los tienen, se descartan.
- El RDAP de LACNIC **sí** trae datos personales: `lacnic_legalRepresentative` y contactos con correo y teléfono. P05 no lo consulta en ningún script. Si más adelante se usara con autorización, se guardaría solo el nombre de la organización y la ciudad, filtrados **antes** de escribir la caché.
- Todas las consultas usan el User-Agent genérico `kaimind-venezuela-datos-abiertos`, sin correos.

## Detalle por fuente (citas textuales)

**RIPE RIS, condiciones de uso comercial** — https://www.ripe.net/analyse/internet-measurements/routing-information-service-ris/commercial-use
> "in order to provide paid services, products, reports, or any other derivative based on RIPE RIS data to third parties, or to incorporate RIPE RIS data with other sources of data and package this as a commercial product, these additional conditions apply. The RIPE NCC grants by default a revocable permission to all organisations that adhere to the following rules: The organisation must accept the RIPE NCC Website and Publicly Available RIPE NCC Services Terms of Service. The organisation must acknowledge the RIPE NCC and RIPE RIS as the source […] Including the RIPE NCC logo […] Including a link to RIPE NCC website, specifically https://www.ripe.net/ris. Including this boilerplate description […]. Permission can be revoked at any time"

**RIPE NCC, términos de los servicios públicos** — https://www.ripe.net/about-us/legal/terms-of-service
> "3.4 The Use of the Website or of any of the Publicly Available RIPE NCC Services for advertising, direct marketing, and marketing research, is strictly forbidden unless with prior written permission of the RIPE NCC. 3.5 The User shall not re-package, download, compile, re-distribute or re-Use any or all of the data […] unless this is permitted as part of their Use of the Website or the particular Publicly Available RIPE NCC Service."
>
> En RIS, lo permiten sus condiciones de uso comercial (arriba).

**RIPEstat** — https://www.ripe.net/about-us/legal/ripestat-service-terms-and-conditions/
> "3.3 A User may not re-package, compile, re-distribute the RIPEstat Service and any (or all) of the RIPEstat Data. Use of the RIPEstat Service for commercial purposes, such as by providing paid services, products or any other derivatives that are based on the RIPEstat Service, or by incorporating the RIPEstat Data with other sources of data and packaging it as commercial product is not allowed unless permission to do so is granted in writing by the RIPE NCC."
>
> "3.2 […] If Users perform research using the RIPEstat Service, they must notify the RIPE NCC about the results of this research by sending an email to stat@ripe.net."

**RouteViews** — https://www.routeviews.org/routeviews/licenses/
> "Use of the data created and owned by RouteViews ("RouteViews Data") is licensed under a Creative Commons Attribution 4.0 International License (CC BY 4.0). When selling services, products, reports, or other derivative works based on RouteViews Data to third parties, you agree to provide attribution to RouteViews as follows: […] RouteViews permits revocable use of RouteViews Data to all organizations that adhere to the following requests: Source Attribution […] Include the RouteViews logo […] Include this boilerplate description"

**LACNIC, RDAP** — https://www.lacnic.net/676/2/lacnic/accessing-rdap
> "Access to Whois information via RDAP is subject to the same restrictions as traditional Whois queries."

**LACNIC, uso aceptable de las consultas masivas al RDAP** (formulario `solicitud-rdap-es.pdf`, 27-ago-2018) — https://www.lacnic.net/innovaportal/file/539/1/solicitud-rdap-es.pdf
> "Las consultas masivas al RDAP de LACNIC se deberá destinar únicamente a fines de investigación técnicas y/o operacionales de Internet […]. No podrá ser usada con fines de publicidad, mercadeo directo, investigaciones de mercado, y otros propósitos similares. […] La redistribución o retransmisión de la información por cualquier medio se encuentra expresamente prohibida. En el caso de que se tenga la intención de publicar todo o parte de la información proporcionada, se deberá requerir la autorización previa y por escrito de LACNIC."

**LACNIC, política LAC-2018-3 (geolocalización)** — https://politicas.lacnic.net/politicas/detail/id/LAC-2018-3/language/en · archivo: https://ftp.lacnic.net/lacnic/dbase/lacnic.db.gz
> "the assignments made by LACNIC and the sub-assignments made by its members will be published in a file along with information on the country in which the prefix was assigned. This file will be available for the community to download freely. Among other uses, this file may be used to geolocate an IP address."
>
> Página de LACNIC sobre el archivo (https://www.lacnic.net/4875/2/lacnic/lacnic-ip-geolocation-lac-2018-3-policy): "city: shows the city where the organization that received the block is located […] these might not match the actual location where the IP resources are being used."

**LACNIC, estadísticas** — https://ftp.lacnic.net/pub/stats/lacnic/README
> "This directory contains daily summary reports of the allocations and assignments of numeric Internet address resources within ranges originally delegated to LACNIC […]". Sin licencia ni condiciones. Archivo diario desde 2004 en `archive/2004/` … `archive/2026/` (verificado).

**NRO** — https://www.nro.net/about/rirs/statistics/
> "a joint Regional Internet Registry (RIR) project to provide consistent and accessible Internet number resource statistics to the global Internet community to facilitate research on and analysis of the global use of Internet number resources." Sin licencia. Archivo en https://ftp.ripe.net/pub/stats/ripencc/nro-stats/ desde el 7-oct-2019.

**PeeringDB** — https://www.peeringdb.com/aup
> "Except for Internet operational purposes approved by PeeringDB, no part of the PeeringDB data may be reproduced, stored in a retrieval system, or transmitted, in any form or by any means […] without prior permission of PeeringDB […]. It would not include compiling marketing lists, demographic mapping, or any other commercial application."

**CAIDA** — https://www.caida.org/about/legal/aua/public_aua/
> "CAIDA's authorization to access the data grants You a limited, non-exclusive, non-transferable, non-assignable, and terminable license to copy, modify, and use the data in accordance with this Public Agreement. No license is granted for any other purpose […]. You are required to report your publication to CAIDA with a copy of (or a link to) the publication."

**ONU, WPP 2024** — portada de `WPP2024_GEN_F01_DEMOGRAPHIC_INDICATORS_COMPACT.xlsx` (https://population.un.org/wpp/)
> "© July 2024 by United Nations, made available under a Creative Commons license CC BY 3.0 IGO: http://creativecommons.org/licenses/by/3.0/igo/"

**INE** — https://ine.gob.ve/wp-content/uploads/2024/08/Poblacion_por_edad_y_sexo.pdf
> "Proyección de la población al 30 de junio, según grupos de edad y sexo, 2000-2050 […] NOTA: al 30 de junio calculadas en el segundo trimestre del año 2013 con base al censo 2011. FUENTE: Instituto Nacional de Estadística, INE". Pie de https://ine.gob.ve/: "Todos los derechos reservados".

**IANA** — https://www.iana.org/help/licensing-terms
> "both IANA and IETF affirm that any applicable rights that they may have in the Protocol Registries are subject to the Creative Commons CC0 1.0 dedication"

**M-Lab** — https://www.measurementlab.net/data/
> "All data collected by M-Lab tests are available to the public without restriction under a No Rights Reserved Creative Commons Zero Waiver."

**Natural Earth** — https://www.naturalearthdata.com/about/terms-of-use/
> "All versions of Natural Earth raster + vector map data found on this website are in the public domain. […] use them for personal, educational, and commercial purposes."

**GeoNames** — https://www.geonames.org/about.html y https://download.geonames.org/export/dump/readme.txt (revisados el 8-dic-2026)
> "The GeoNames geographical database is available for download free of charge under a creative commons attribution license." · readme del volcado: "This work is licensed under a Creative Commons Attribution 4.0 License, see https://creativecommons.org/licenses/by/4.0/"
> Atribución: "GeoNames (geonames.org), CC BY 4.0". Solo se usan nombre, estado, población y coordenadas de lugares poblados (clase P), para ubicar la ciudad declarada de cada red; ninguna cifra sale de GeoNames.

**Wikidata** — https://www.wikidata.org/wiki/Wikidata:Licensing
> "All structured data from the main, Property, Lexeme, and EntitySchema namespaces is available under the Creative Commons CC0 License". Consulta del 7-dic-2026: 1 ítem venezolano con la propiedad P3797 (número de sistema autónomo).

**APNIC Labs** — https://stats.labs.apnic.net/ipv6 y https://labs.apnic.net/: no se encontraron términos de uso de los datos.
