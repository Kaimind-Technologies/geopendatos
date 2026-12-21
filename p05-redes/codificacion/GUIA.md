# Guía de codificación · P05 · ¿Qué tipo de redes son?

**Para:** Roberto y Daniel, cada uno por su cuenta. **Tiempo:** unos 2 minutos por ASN; 72 ASN.

## Qué hacer

1. Abre **tu** planilla: `muestra_codificacion_roberto.csv` o `muestra_codificacion_daniel.csv`. No mires la del otro ni lo comenten hasta que los dos terminen: el acuerdo entre ustedes es la prueba (kappa).
2. Para cada fila, busca el ASN en el WHOIS público de LACNIC (`whois -h whois.lacnic.net AS8048`, o el buscador WHOIS de lacnic.net) y, si hace falta, la web de la organización.
3. Llena tres columnas:
   - **`categoria`**: una sola, copiada tal cual de la lista de abajo.
   - **`seguridad_1a3`**: 1 = casi adivinando, 2 = probable, 3 = seguro.
   - **`nota`**: en pocas palabras, por qué. **Sin nombres de organizaciones ni de personas** (por ejemplo: "la web ofrece fibra para hogares").
4. Guarda el CSV en UTF-8, en la misma carpeta.

## Categorías (copiar exactamente)

| Categoría | Cuándo |
|---|---|
| `internet fijo` | Vende acceso a internet a hogares o empresas por cable, fibra o DSL |
| `móvil` | Operador de telefonía o datos móviles |
| `inalámbrico o satelital` | Vende acceso por radioenlaces (antenas) o por satélite |
| `hosting o nube` | Centro de datos, alojamiento web, nube, CDN |
| `empresa` | Compañía que usa internet para su propia operación (no lo revende) |
| `gobierno` | Ministerio, gobernación, alcaldía, ente o empresa pública que no vende internet |
| `academia` | Universidad, instituto de investigación o red académica |
| `banca` | Bancos y servicios financieros |
| `otro` | Ninguna de las anteriores (medios, ONG, iglesia…) |
| `no sé` | No hay información suficiente para decidir |

## Casos difíciles

- **Hace dos cosas** (fijo y móvil, acceso y hosting): elige la principal según lo que más ofrece al público. Si no se distingue, elige la de acceso.
- **Empresa pública que vende internet:** cuenta por lo que hace (`internet fijo`, `móvil`…), no por ser pública.
- **No hay web ni datos claros:** `no sé`, con seguridad 1. Es una respuesta válida y útil.
- **Revende internet en una urbanización o un edificio:** `internet fijo` o `inalámbrico o satelital`, según el medio que declare.

## Lo que no se hace

- No se escriben nombres en la planilla: el repositorio no guarda nombres (decisión del 7-dic).
- No se adivina el medio de acceso de una red solo por su tamaño.
- No se corrige la planilla del otro. Cuando los dos terminen, los desacuerdos se conversan y la categoría acordada va a `consenso.csv` (`id,categoria`).

Después se corre `py -3.11 -P -E p05-redes/codificacion.py`.
