# Lab 05 · Tabla de utilización contra resultado

Llena cada renglón con lo que imprimen las etapas de `make util UTIL=<n>` (parte A.6).
El renglón de 35 % es tu corrida de la parte A (`make floorplan` ... `make route`).

- **Core (µm²)**: `core :` de la etapa 1 (floorplan), con 2 decimales.
- **Filas**: `filas:` de la etapa 1.
- **Utilización real (%)**: la de la etapa 3 (place), ya con tapcells y endcaps.
- **Routing global (%)**: `routing global: ... % de las pistas usadas` de la etapa 5.
- **1.ª pasada**: `violaciones en la 1.ª pasada` del routing detallado (etapa 5).
- **DRC final**: `violaciones de DRC tras el routing` de la etapa 5.

Si una corrida **se rompe** antes de terminar, escribe en ese renglón la etapa donde se rompió
(por ejemplo `place`) en lugar de los números.

No cambies la primera columna: `make tabla` (y `make entrega`) vuelve a correr cada utilización
con **tu** netlist y compara.

| Utilización (%) | Core (µm²) | Filas | Utilización real (%) | Routing global (%) | 1.ª pasada | DRC final |
| --- | --- | --- | --- | --- | --- | --- |
| 35 |  |  |  |  |  |  |
| 60 |  |  |  |  |  |  |
| 85 |  |  |  |  |  |  |

## Qué se rompió primero

<!-- 2 o 3 renglones en tus palabras: ¿qué cambió al apretar el core? ¿qué se rompió (o se
     acercó a romperse) primero? Míralo también en la GUI: make gui ETAPA=3_place UTIL=85 -->
