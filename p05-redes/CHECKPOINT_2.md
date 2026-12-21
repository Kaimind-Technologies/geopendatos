# P05 · CHECKPOINT 2 · Lo que dicen los datos

**8 de diciembre de 2026.** Este informe compara los resultados con el pre-registro (`PLAN_ANALISIS.md`). Todo sale de `output/*.json`. **No se pasa a producción sin el OK de Roberto.**

## 0. En corto

- **El conteo resiste.** Venezuela tiene **310 redes propias registradas** (sistemas autónomos, ASN). **217 se ven hoy en internet**: el intervalo es 217-218, y RIS y RouteViews ven exactamente las mismas. Todas las pruebas de V dan 🟢: se puede decir "unas 220".
- **La historia es el hallazgo más fuerte.** **7 de cada 10 redes registradas hoy nacieron desde 2019.** Las nuevas asignaciones crecen +16,8% por año (IC 13,0-20,8) y hay un quiebre robusto en 2020.
- **El dato técnico (exploratorio):** de las redes nacidas desde 2021, **8 de cada 10 anuncian solo direcciones IPv4 registradas en otro país**. Entre las de 2016-2020 no hay ninguna. Coincide con el agotamiento de IPv4 en LACNIC (agosto de 2020).
- **Lo que no está listo:** la clasificación por tipo de red (Q7) espera la planilla de Roberto y Daniel. IPv6 solo tiene una fuente (BGP).

## 1. Estado de los datos

| Conjunto | Estado |
|---|---|
| Corte (1-dic-2026, 10 colectores) | 10 de 10 fotos completas. `rrc15` se volvió a bajar entera: el corte en silencio era un error nuestro (cambio 14) |
| Ventana (2-nov a 1-dic, 4 colectores) | 119 de 120 fotos. A `route-views.flix` le falta el 3-nov: RouteViews no tiene ese RIB entre las 00:00 y las 04:04. Por la regla 9, ese día no cuenta: **29 días** |
| Historia (2004-2026, `rrc00` + `route-views2`) | 46 de 46 fotos. `rrc00` 2013 venía cortada en el origen y se reemplazó por `20130612.0800` (cambio 13). `rrc00` 2006 no tiene IPv6 |
| Registro (LACNIC frente a la NRO) | Idénticos: 310 = 310, sin diferencias |
| Datos personales en `output/` | El escaneo automático no encontró ninguno |

## 2. El embudo, con intervalos y sensibilidad

| Nivel | Valor primario | Intervalo / rango | Sensibilidad |
|---|---|---|---|
| **R · Registradas** | **310** ASN (300 organizaciones) | LACNIC = NRO | No son fuentes independientes: la NRO se arma con los archivos de los registros |
| **V · Visibles hoy** (k = 10%) | **217** (70% de R) | *Bootstrap* de pares: [217, 218]. Por colectores: [217, 218] | k entre 5% y 50% → 217-218. Con 1 par → 220. θ entre 80% y 95% → sin cambio |
| **A · Activas en el mes** (≥ 90% de los días) | **206** | Con d entre 50% y 100% → **195-218** | k y θ casi no la mueven (206-207). Todo el rango viene de cuántos días se exige |
| **Dormidas** (nunca vistas) | **67** (22% de R) | Es una **cota superior**: con fotos anuales, una red que vivió menos de un año puede no aparecer | Ninguna apareció en la ventana de 30 días |

- **V día a día** (4 colectores, 29 días): media 214, desvío 2,8 (1,3% de V), mínimo 207 y máximo 218. Sube suavemente a lo largo del mes, de ~210 a ~217.
- **Los 10 colectores frente a los 4 de la ventana, el 1-dic:** 217 en los dos casos, así que A no queda sesgada por usar solo 4.
- **Contexto (N1):** hay 2,0 redes visibles por cada 100 mil construcciones (P01, leído de nuestra API).

## 3. RIS frente a RouteViews

| Medida | RIS | RouteViews | Acuerdo |
|---|---|---|---|
| V al corte | 217 | 217 | Jaccard 1,000: no hay ASN que vea solo un proyecto |
| A (d = 90%) | 206 | 207 | Jaccard 0,995 (difieren en 1 ASN: AS273857) |
| Q5 · % con un solo vecino aguas arriba observado | 48,4% | 47,5% | kappa 0,98; diferencia de 0,9 puntos |
| Q6 · % de V con IPv6 | 64,5% | 65,0% | 0,5 puntos |

## 4. Semáforo (contra las tolerancias declaradas antes de mirar)

| Prueba | Resultado | Veredicto |
|---|---|---|
| T-R · LACNIC frente a la NRO | 0 diferencias | 🟢 |
| T-V1 · RIS frente a RouteViews | Jaccard 1,0; diferencia 0% | 🟢 |
| T-V2 · rejilla de k y θ | 217-218 (0,5%) | 🟢 |
| T-V3 · *bootstrap* de pares (B = 2.000) | IC [217, 218] (0,5%) | 🟢 |
| T-V4 · ruido diario | Desvío del 1,3% de V (límite: 2%) | 🟢 |
| T-A · rejilla de d | 195-218 (11% del primario; límite: 5%) | 🟡 → A se publica como rango |
| T-Q5 · un solo vecino, RIS frente a RouteViews | kappa 0,98; 0,9 puntos | 🟢 |
| Q4-bis · registro del espacio IPv4 | LACNIC = NRO; la rejilla mueve 0,2 puntos (cohorte 2021-26: 79,8-80,2) | 🟢 |
| Q6 · IPv6 | Solo BGP, sin fuente del lado del usuario | 🟡 |
| T-Q7 · dos codificadores | Falta la planilla | 🟡 provisional |
| T-Q8 · ciudad del registro | 9,7% vacía o ambigua (límite: 20%) | 🟢 |

**Escenario A del plan:** V pasa T-V1 a T-V4 en 🟢 → "Unas 220 redes propias se ven hoy en el internet venezolano", con el embudo al lado.

## 5. El resto de los resultados

- **Q2 · Historia**
  - Registradas: **88 en junio de 2018 → 310 al corte.** Visibles en las fotos anuales (2 colectores, mismo método todos los años): 18 en 2004, 59 en 2019 y 197 en 2026.
  - Desde 2019 nacieron **entre 222 y 227 de las 310** (71,6-73,2%), según se mida por la fecha del registro o por la primera foto anual en que aparecen. Las dos medidas coinciden en 305 de 310 ASN.
  - **Modelo de las nuevas asignaciones** (binomial negativa por sobredispersión): **+16,8% por año, IC 13,0-20,8**.
  - **Quiebre en 2020:** lo encuentran los tres métodos.
  - **Quiebres en la serie de visibles (2009, 2014, 2019, 2024):** pasan la regla al pie de la letra, pero son escalones cada 5 años exactos, cortados sobre una serie con tendencia. Creo que son un artefacto del método (ver la decisión 3).
- **Q2 · Región, 2026** (ASN registrados por millón de habitantes)
  - Venezuela tiene **8,9-10,8** según el denominador (INE o ONU). Queda cerca de Colombia (11,6) y por encima de Perú (7,8).
  - Está por debajo de Ecuador (16,2), Chile (23,0), Argentina (29,7) y Brasil (43,0).
- **Q3 · Nacer y durar**
  - En la cohorte 2021-2026, el 65% ya era visible al primer año; en la de 2016-2020, el 81%. La prueba *log-rank* da p = 0,046.
  - El 89,7% de las redes que llegan a verse siguen visibles a los 5 años. No hay modelo de Cox: ninguna cohorte vieja llega a 30 eventos.
- **Q4 · Espacio de direcciones IPv4 anunciado** (no son clientes: con CGNAT, pocas IP pueden atender a muchos usuarios)
  - **Hoy:** CR1 de 38,4%, CR4 de 75,9% y HHI de 2.246. Es estable en la rejilla y en el *bootstrap*.
  - **En el tiempo:** la red más grande anunciaba el 71,6% del espacio en 2009 y el 37,8% en 2026.
  - **Todavía no sirve como titular:** entre 2023 y 2024 el CR1 cae de golpe (51% → 38%), y antes de usarlo hay que explicar ese salto.
- **Q4-bis · País de registro del espacio IPv4**
  - El 87,1% del espacio anunciado está registrado en Venezuela; el resto, en EE. UU. (8,9%), Seychelles (3,3%) y España (0,7%).
  - **90 de 208 redes (43%) anuncian solo espacio registrado afuera.** Por año de asignación del ASN:

    | Cohorte | Redes | Solo espacio registrado afuera |
    |---|---|---|
    | Hasta 2015 | 43 | 3 |
    | 2016-2020 | 56 | **0** |
    | 2021-2026 | 109 | **87 (79,8%)** |
- **Q5 · Conexión con el exterior**
  - **47,5% de las redes visibles** (IC 47,0-48,4; sensibilidad 47,0-49,8) **se ven con un solo vecino aguas arriba.** Es una cota superior: los colectores no ven los enlaces de respaldo.
  - El 71% se conecta, en lo que se ve, solo con vecinos venezolanos.
  - **Primera salida al exterior:** aparecen 66 AS extranjeros distintos. El 73% del espacio sale primero por un AS registrado en EE. UU.; el 15%, en Colombia; el 6%, en Italia. Un solo AS concentra el 41% y los dos primeros, el 62%.
- **Q6 · IPv6**
  - **64,5% de las redes visibles anuncian IPv6.** En 2019 eran el 30,5%.
  - En la región: Perú 77,8%, Ecuador 75,4%, Colombia 75,0%, Brasil 87,0%, Argentina 38,2% y Chile 37,9%.
- **Q7 · Tipo de red (provisional)**
  - La heurística del registro dice que el 85% de las visibles prestan internet a terceros. **No entra al post** hasta que vuelva la planilla.
- **Q8 · Dónde está la sede registrada** (la sede, no la cobertura)
  - **Gran Caracas concentra el 38,7% de las redes visibles**; con Carabobo y Zulia, las 3 primeras suman el 62,7%.
  - 4 unidades no tienen ninguna red visible con sede: Amazonas, Delta Amacuro, Dependencias Federales y Guárico.
  - La correlación de Spearman entre redes visibles y población (censo 2011) es 0,88 (IC 0,70-0,98). Es material para la web y para el mapa del video.

## 6. Tres titulares candidatos

| # | Titular | Margen honesto | Semáforo |
|---|---|---|---|
| **1 · Historia** | **"7 de cada 10 redes propias del internet venezolano nacieron desde 2019"** | 222-227 de 310 (72-73%) según el método. Registradas: 88 (2018) → 310 (hoy). +16,8%/año (13,0-20,8) | 🟢 |
| **2 · Conteo** | **"Unas 220 redes propias se ven hoy en el internet venezolano"** | 217 (IC 217-218). Embudo: 310 registradas → 217 visibles → 195-218 activas en el mes; 67 nunca vistas (cota superior) | 🟢 |
| **3 · Técnico** | **"8 de cada 10 redes venezolanas nacidas desde 2021 anuncian solo direcciones IPv4 registradas en otro país"** | 87 de 109 (79,8-80,2%), frente a 0 de 56 en 2016-2020. "Coincide con" el agotamiento de IPv4 en LACNIC, no "se debe a" | 🟢, pero es exploratorio: **necesita tu OK explícito** (cambio 12) |

**Mi recomendación:**
- **El titular es el 1:** es el más sorprendente, se entiende sin saber de redes y le da al video su animación de 2006 a 2026.
- **El 2 va en el cuerpo, como el embudo:** es la cifra ancla y la más sólida.
- **El 3 va como el dato técnico del post:** cumple el pedido de "más tecnicismo" y explica cómo consiguen direcciones las redes nuevas.
- **Q5 (un solo vecino) queda para la web:** en un post se lee fácilmente como "vulnerabilidad", y el plan lo prohíbe.

## 7. Planilla de codificación (Roberto y Daniel)

- **Archivos:**
  - `codificacion/muestra_codificacion_roberto.csv` y `codificacion/muestra_codificacion_daniel.csv`: n = 69 ASN, la misma muestra en las dos copias, sin nombres;
  - `codificacion/GUIA.md`: guía de una página.
- **Cómo:**
  - cada uno busca el ASN en el WHOIS público de LACNIC y llena `categoria`, `seguridad_1a3` y `nota`;
  - **por separado y sin comparar**, porque si no el kappa no vale.
- **Categorías:** internet fijo, móvil, inalámbrico o satelital, empresa, gobierno, academia, banca, hosting o nube, otro, "no sé".
- **Después:** con las dos planillas de vuelta, `codificacion.py` calcula el kappa. Si llega a ≥ 0,60, Q7 pasa a publicable.
- No bloquea el post: si no llega a tiempo, Q7 queda fuera.

## 8. Lo que falta antes de producción

1. **Intervalo de los dormidos**, con la rejilla de k y el *bootstrap* del corte. Hoy solo está el valor primario (67).
2. **_Bootstrap_ de pares para A.** Hoy A tiene la rejilla completa, pero no tiene IC.
3. **Prueba de reproducibilidad** (§5.2): borrar 3 archivos de la caché al azar, rehacer todo y verificar que los JSON salgan idénticos.
4. **Explicar en `VALIDACION.md`:**
   - los 4 ASN visibles que ya no están registrados en Venezuela (7908, 14187, 19978 y 52320), que por definición no cuentan;
   - el ASN 14187 en la prueba hacia atrás de 2015;
   - el salto del CR1 entre 2023 y 2024.
5. **Opcional:** el anexo de distribuciones de tamaño de Q4.

## 9. Decisiones que necesito

1. **Titular:** ¿vamos con mi recomendación (1 de titular, 2 en el cuerpo, 3 como dato técnico)?
2. **Q4-bis:** ¿OK para usarlo en el post (es exploratorio)?
3. **Quiebres de la serie de visibles:** ¿OK para no publicarlos y quedarnos solo con el quiebre de 2020 en las nuevas asignaciones? Pasan la regla, pero creo que son un artefacto. La decisión quedaría anotada en "Cambios al plan".
4. **Planilla:** ¿se la pasas a Daniel?
5. **Producción:** con tu OK paso al paso 3 (`VALIDACION.md`, API, web, figuras, lámina y el **video en GeoLibre**).
