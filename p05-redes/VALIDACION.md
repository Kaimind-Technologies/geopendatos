# P05 · Validación antes de publicar

Cada cifra del [`README`](README.md) se sometió a las pruebas que fijamos **antes de mirar los datos**, en [`PLAN_ANALISIS.md`](PLAN_ANALISIS.md) §4. No buscamos confirmar los hallazgos: buscamos la variante razonable del método o de los datos que los cambia. Las cifras de este documento salen de `output/` (`p05_validacion.json` las resume con su veredicto).

## Cómo decidimos qué se publica

| Veredicto | Criterio | Cómo se publica |
|---|---|---|
| 🟢 **Se publica** | Las dos fuentes coinciden dentro de la tolerancia declarada, la cifra es estable en la rejilla de definiciones y se reproduce | Redondeada ("unas N") o con su intervalo, nunca con más precisión de la que resiste |
| 🟡 **Con advertencia o como rango** | Solo una fuente, o la cifra depende de la definición | Como rango o cota, con la advertencia al lado |
| 🔴 **Se descarta** | No resiste | Va a "Lo que descartamos" (`descartes.json` de la API) con el motivo |

Además, **ninguna afirmación dice más que la cifra**: sin causas (crisis, sanciones, emigración, regulación), sin "mercado" ni "participación", y una red (ASN) no es una empresa.

## 0. Reproducibilidad (8 de diciembre de 2026)

Se sacaron de la caché 3 fotos del corte elegidas al azar (semilla 2026): `route-views.flix`, `route-views.peru` y `rrc15` del 1-dic-2026. Se bajaron y procesaron de nuevo desde los archivos de RIS y RouteViews, y se rehízo todo el análisis (de `02_bgp_visibilidad.py` a `08_territorio.py`). **Los 13 JSON de `output/` salieron idénticos byte a byte** (`output/p05_reproducibilidad.json`). Son los 8 de resultados y los 5 consolidados. La prueba se repitió con el código final, después de agregar los últimos campos. Las fotos rehechas dieron las mismas filas venezolanas y los mismos 476 routers.

No se repitió con otra versión de DuckDB 1.5.x (solo hay una instalada): queda anotado.

## T-R · Redes registradas: LACNIC frente a la NRO

| | LACNIC (`delegated-lacnic-extended`) | NRO (`nro-delegated-stats`) |
|---|---|---|
| ASN con país VE, 1-dic-2026 | 310 | 310 |
| Diferencias | 0 | 0 |

🟢 **310 redes registradas** (300 organizaciones, sin nombres). Matiz de lenguaje: la NRO se arma con los archivos de los registros, así que **coinciden**, no son independientes.

## T-V1 a T-V4 · Redes visibles hoy (V)

Una red registrada es visible si origina al menos un prefijo visto por el **10%** o más de los routers con tabla completa (los que ven todo internet).

| Prueba | Resultado | Tolerancia | Veredicto |
|---|---|---|---|
| **T-V1** · RIPE RIS frente a RouteViews | 217 y 217; Jaccard 1,000 (ningún ASN lo ve un solo proyecto) | Jaccard ≥ 0,90 y diferencia ≤ 5% | 🟢 |
| **T-V2** · rejilla: k de 5% a 50% × tabla completa de 80% a 95% | 217-218 (con "1 par" basta: 220, fuera de la zona) | (máx − mín) ≤ 5% | 🟢 |
| **T-V3** · *bootstrap* de routers (B = 2.000) | IC 95% 217-218; por colectores, 217-218 | ancho ≤ 4% | 🟢 |
| **T-V4** · ruido diario (29 días, 4 colectores) | media 214, desvío 2,8 (1,3% de V), entre 207 y 218 | desvío ≤ 2% de V | 🟢 |

**Lectura:** 🟢 **unas 220 redes propias se ven hoy en el internet venezolano** (217, IC 217-218). Sensibilidades que no cambian nada: θ sobre el máximo global y no el del colector (217), y los 10 colectores frente a los 4 de la ventana el día del corte (217 los dos).

En la ventana, V sube suavemente durante noviembre (de ~210 a ~217). No se interpreta: puede ser la llegada de redes nuevas o cambios en los routers de los colectores.

## T-A · Redes activas en el mes (A)

Visibles (mismo criterio) en al menos el 90% de los días completos entre el 2 de noviembre y el 1 de diciembre de 2026. El 3-nov no cuenta: `route-views.flix` no tiene foto entre las 00:00 y las 04:04 (hueco de origen; regla del cambio 9). Quedan **29 días**.

| | Resultado |
|---|---|
| A con d = 90% | **206** (RIS 206, RouteViews 207; Jaccard 0,995) |
| *Bootstrap* de routers (B = 2.000) | IC 95% 206-207 |
| Según cuántos días se exige | 218 (50%) · 206 (90%) · 195 (100%) |
| Rejilla completa k × θ × d | 193-219 |

🟡 **T-A no pasa** (la rejilla de d mueve un 11%, el límite era 5%): A se publica **como rango, 195-218**, nunca como una cifra única. El *bootstrap* es estrecho; lo que mueve la cifra es la definición, no el azar.

## Q3 · Redes registradas que nunca se vieron

Registradas al corte y nunca vistas: ni en las 23 fotos anuales (2004-2026), ni el día del corte, ni en los 29 días de la ventana.

- **67** con todos los valores de k (incluso "1 par") y en las 2.000 réplicas del *bootstrap* del corte: ningún router las vio jamás.
- 🟡 Se publica como **cota superior**: con fotos anuales, una red que vivió menos de un año entre dos fotos puede no aparecer.

## Q2 · Historia: 7 de cada 10 redes nacieron desde 2019

| Medida | Redes de las 310 nacidas desde 2019 |
|---|---|
| Fecha de asignación en el archivo de LACNIC | 222 (71,6%) |
| Fecha en el consolidado de la NRO | 222 (71,6%) |
| Primera aparición en las fotos anuales del registro (15 de junio) | 227 (73,2%) |

La fecha de LACNIC y la primera foto anual clasifican igual 305 de los 310 ASN (los 5 restantes tienen fecha de 2018, después de la foto de junio o, en un caso, sin aparecer como venezolano hasta 2020). 🟢 **"7 de cada 10"** vale en todo el rango (71,6-73,2%).

- **Registradas al 15 de junio de 2018: 88.** Al corte: 310.
- **Modelo de las nuevas asignaciones por año (2005-2026):** hay sobredispersión (χ² de Pearson / gl = 2,02 > 1,5), así que se usa binomial negativa: **+16,8% por año, IC 95% 13,0-20,8**.
- **Quiebre en 2020:** lo encuentran PELT (BIC), la segmentación binaria con penalización ×2 y PELT con costo `rbf`. 🟢 Coincide con el agotamiento de IPv4 en LACNIC (19-ago-2020). Se dice "coincide con", no "se debe a".
- **Sesgo de supervivencia:** 324 ASN venezolanos aparecieron alguna vez en las fotos anuales; 14 ya no figuran. El titular habla de las redes **registradas hoy**.
- **Quiebres en la serie de redes visibles (2009, 2014, 2019 y 2024):** los encuentran PELT (BIC) y la segmentación binaria, así que pasan la regla de §3 al pie de la letra. Pero son escalones cada 5 años exactos sobre una serie que crece todos los años, y PELT con `rbf` solo encuentra 2019. Una prueba de cambio de nivel corta así cualquier tendencia. 🔴 **No se publican** (cambio 17, decidido por Roberto en el CHECKPOINT 2).

**Comparación regional, 2026** (ASN registrados por millón de habitantes; NRO para todos, ONU WPP 2024): Venezuela 8,9-10,8 (según el denominador: INE o ONU), Perú 7,8, Colombia 11,6, Ecuador 16,2, Chile 23,0, Argentina 29,6 y Brasil 43,0.

## Q4 y Q4-bis · El espacio de direcciones IPv4 anunciado

**Direcciones IP no son clientes**: con CGNAT, una red puede atender a muchos usuarios con pocas direcciones. Es espacio **anunciado**, no participación.

- **Concentración (Q4):** la red con más espacio anuncia el 38,4% (rejilla 38,3-38,4; *bootstrap* 38,3-38,4); las cuatro primeras, el 75,9%; HHI 2.246. 🟢 Estable, pero no es el foco del post.
- **El salto de 2024:** la red más grande anunciaba el 71,6% en 2009 y el 37,8% en 2026. La caída brusca entre 2023 (51,3%) y 2024 (37,5%) se explica: **la segunda red pasó de anunciar 2.436 a 6.560 bloques /24**, mientras la primera bajaba de 9.951 a 8.719. No es un error de medición.
- **País de registro del espacio (Q4-bis, exploratorio, cambio 12):**
  - el 87,1% del espacio anunciado está registrado en Venezuela; LACNIC y la NRO coinciden exactamente;
  - 90 de las 208 redes visibles con IPv4 (43,3%; rejilla 43,3-43,5) anuncian **solo** espacio registrado en otro país;
  - por año de asignación del ASN:

    | Cohorte | Redes | Solo espacio registrado afuera |
    |---|---|---|
    | Hasta 2015 | 43 | 3 (7,0%) |
    | 2016-2020 | 56 | **0** |
    | 2021-2026 | 109 | **87 (79,8%; rejilla 79,8-80,2)** |

  🟢 Pasa su tolerancia (la rejilla mueve 0,2 puntos; el límite era 5). Roberto aprobó usarlo en el post (cambio 16). **Lenguaje:** "registrado en otro país" describe el registro del bloque, no la propiedad ni el uso. No se afirma "arriendo" ni "compra": eso no se ve en los datos.

## T-Q5 · Conexión con el exterior

| | Resultado |
|---|---|
| Redes visibles con **un solo vecino aguas arriba observado** | **47,5%** (103 de 217); IC 95% 47,0-48,4; con otros umbrales, 47,0-49,8 |
| RIS frente a RouteViews | 48,4% y 47,5%; kappa 0,98; 0,9 puntos |
| Se conectan, en lo que se ve, solo con vecinos venezolanos | 71,0% |
| AS extranjeros distintos como primera salida | 66 |
| Espacio cuya primera salida es un AS registrado en EE. UU. / Colombia / Italia | 73,3% / 15,2% / 6,0% |

🟢 Pasa T-Q5, pero **"un solo vecino observado" es una cota superior de "un solo proveedor"**: los colectores no ven los enlaces de respaldo. Por eso "depende de un solo proveedor" está en los descartes, y este dato queda para la web, no para el post (en un post se lee como "vulnerabilidad", y el plan lo prohíbe). El país es el de registro del AS, no la ubicación física de sus enlaces.

## Q6 · IPv6

**64,5%** de las redes visibles anuncian IPv6 (rejilla 64,5-65,0; RIS y RouteViews a 0,5 puntos). En 2019 era el 30,5%. En la región: Perú 77,8%, Ecuador 75,4%, Colombia 75,0%, Brasil 87,0%, Argentina 38,2% y Chile 37,9%.

🟡 Solo BGP: anunciar IPv6 no dice cuántos usuarios lo usan, y no hay una fuente abierta del lado del usuario con términos claros (APNIC Labs no publica términos; M-Lab quedó fuera de P05 por decisión de Roberto).

## T-Q7 · Tipo de red

La heurística del registro y de BGP ("presta conectividad a terceros" si el registro dice `allocated` o si tiene redes venezolanas aguas abajo) marca el 85,3% de las visibles. 🟡 **Provisional:** no se publican categorías hasta que dos personas codifiquen la muestra por separado (n = 69, `codificacion/`) y coincidan con kappa ≥ 0,60. En la API, cada ficha lo dice como `tipo_provisional`.

## T-Q8 · Dónde está la sede registrada

- Ciudad vacía o ambigua: 9,7% de R (4,6% de V); el límite era 20%. 🟢
- **Gran Caracas** (Distrito Capital + Miranda) concentra el 38,7% de las redes visibles; con Carabobo y Zulia, el 62,7%. 4 unidades no tienen ninguna red visible con sede: Amazonas, Delta Amacuro, Dependencias Federales y Guárico.
- Spearman entre redes visibles y población (censo 2011): 0,88 (IC 0,70-0,98); con construcciones (P01): 0,83 (IC 0,58-0,96). Con 24 unidades, los intervalos son anchos.
- **Es la sede declarada, no la cobertura.** Sirve para "dónde nacen las redes", no para "dónde llega internet".

## Pruebas de cordura

1. **Los grandes aparecen.** AS8048 y las 10 redes con más espacio anunciado son visibles en los dos proyectos. ✅
2. **Reproducibilidad.** Ver §0. ✅
3. **Prueba hacia atrás (15-jun-2015).** R = 76, V = 45. El único ASN visible que no figuraba como venezolano ese año (AS14187) estuvo registrado en Venezuela solo en 2013 y hoy figura en Colombia: es un cambio de país de registro. ✅
4. **Visibles que no cuentan.** Cuatro ASN se ven con prefijos venezolanos pero hoy están registrados en otro país (AS7908 y AS19978 en Argentina; AS14187 y AS52320 en Colombia). Por definición no son parte de R. ✅
5. **Sin datos personales.** El escaneo automático de `output/` (correos, teléfonos, `lacnic_legalRepresentative`, `vcard`, `email`, `tel`) da cero. Las fichas de la API pasan una lista blanca de campos en `api/build_api.py`. ✅

## Guía de lenguaje

| Evitar | Usar | Por qué |
|---|---|---|
| "proveedores", "empresas de internet" | "redes propias (sistemas autónomos)" | Un ASN no es una empresa: hay bancos, universidades y organismos. "Busca tu proveedor" es solo el nombre del buscador |
| "participación de mercado", "el más grande del mercado", "competencia", "líder" | "espacio de direcciones anunciado" | IP no son clientes (CGNAT), y las condiciones de RIPE NCC y del RDAP de LACNIC excluyen la investigación de mercado |
| "lo confirman dos fuentes independientes" (para R) | "coinciden el archivo de LACNIC y el consolidado de la NRO" | No son independientes |
| "dos fuentes independientes" (para BGP) | "dos redes de colectores distintas (RIPE RIS y RouteViews)" | Distintos puntos de vista del mismo sistema de ruteo |
| "tiene un solo proveedor", "depende de", "es vulnerable" | "vemos un solo vecino aguas arriba" | Los colectores no ven los respaldos |
| "la red llega a…", "cobertura en el estado X" | "su sede registrada está en…" | La ciudad del registro no es la cobertura |
| "arrienda" o "compra" direcciones | "anuncia direcciones IPv4 registradas en otro país" | El registro no dice quién usa ni quién es dueño |
| "por la crisis", "por las sanciones", "por la emigración" | Nada | P05 no mide causas. El quiebre de 2020 "coincide con" el agotamiento de IPv4 |
| "fibra", "inalámbrico" (deducido del nombre) | Nada | El medio de acceso no se ve en datos públicos |
| Cortes de luz o de internet, bloqueos, el sismo del 24-jun-2026 como gancho | Solo descripción con datos, nunca como titular | Temas sensibles |

## Pendientes

- **Codificación de Q7:** las dos planillas (`codificacion/muestra_codificacion_roberto.csv` y `..._daniel.csv`), por separado. Después, `codificacion.py`.
- **Otra versión de DuckDB 1.5.x** para la prueba de reproducibilidad.
