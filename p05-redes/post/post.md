🇻🇪 7 de cada 10 redes propias del internet venezolano nacieron desde 2019.
🇺🇸 7 in 10 of Venezuela's own internet networks were born in 2019 or later.

Una red propia es un "sistema autónomo": tiene número (ASN) y anuncia sus direcciones al resto de internet por BGP, el protocolo con el que las redes se dicen cómo llegar a cada dirección. Las contamos con el registro de LACNIC y las rutas que ven los colectores públicos.

📌 Hay 310 redes registradas en Venezuela. En junio de 2018 había 88: entre 222 y 227 nacieron desde 2019.
📌 Las nuevas crecen 16,8% al año (IC 13,0-20,8), con un quiebre en 2020 que coincide con el agotamiento de las direcciones IPv4 en LACNIC.
📌 Desde 2021, 8 de cada 10 redes nuevas anuncian solo direcciones IPv4 registradas en otro país: 87 de 109. En 2016-2020 no había ninguna (0 de 56).
📌 Unas 220 se ven hoy en internet. RIPE RIS y RouteViews, dos redes de colectores distintas, ven exactamente las mismas 217.

Cómo lo medimos y cuánto podemos fallar:
• Fijamos los umbrales antes de mirar los datos y probamos los razonables: siempre da 217-218 redes visibles.
• Repetimos el conteo 2.000 veces remuestreando los routers que miran: el intervalo es 217-218.
• Lo que depende de la definición va como rango: las activas en el mes son 195-218, según cuántos días se exija.

Lo que descartamos:
✗ "El 47,5% depende de un solo proveedor": los colectores no ven los enlaces de respaldo. Lo que medimos es una cota superior.
✗ Saltos en 2009, 2014, 2019 y 2024: eran un artefacto del método.
✗ Tipos de red (proveedor, banco, gobierno): falta que dos personas los clasifiquen por separado.

Una red no es una empresa: hay bancos, universidades y organismos. No publicamos nombres, pero puedes buscar cada red por su número o por la ciudad de su sede.

🔗 Datos, API y código en el primer comentario 👇

🇺🇸 Venezuela has 310 registered networks (ASNs); 222-227 were born in 2019 or later. About 220 are visible online today, and RIPE RIS and RouteViews see the same set. Since 2021, 8 in 10 new networks announce only IPv4 registered abroad. Every figure comes with its margin of error.

#DatosAbiertos #OpenData #BGP #Internet #Venezuela
