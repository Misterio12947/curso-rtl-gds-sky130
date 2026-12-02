# Lab 05 · Parte A (OpenROAD a mano) contra parte B (LibreLane)

- **A**: tu corrida al 35 %. Los números los imprime `make salidas` (celdas lógicas, su área,
  die y setup) y `make route` (DRC).
- **B**: tu run de LibreLane. `make librelane` copia los números a `entrega/librelane_metrics.json`
  (`celdas_logicas`, `area_logica_um2`, `die_um2`, `drc_ruteo`, `wns_ns`).

**Celdas lógicas** son las que hacen el circuito (las del netlist más los buffers que agregó el
PnR); no cuentan las físicas (tapcells, decaps y fill). Copia los números con 2 decimales
(WNS con 3).

No cambies la primera columna: `make comparacion` (y `make entrega`) revisa los números contra
tu corrida y tu run.

| Flujo | Celdas lógicas | Área lógica (µm²) | Die (µm²) | DRC | WNS setup (ns) |
| --- | --- | --- | --- | --- | --- |
| A · OpenROAD a mano | 48 | 497.98 | 2763.08 | 0 | 15.109 |
| B · LibreLane | 54 | 593.07 | 2822.83 | 0 | 14.031 |

## Qué cambia

<!-- 2 o 3 renglones en tus palabras: ¿por qué no salen los mismos números si es el mismo RTL y
     el mismo PDK? Pista: ¿de dónde sale el netlist de cada uno? ¿qué hace LibreLane que tu
     script no hace? -->

El RTL y el PDK son los mismos, pero el netlist no: LibreLane vuelve a sintetizar con su propio
script de Yosys, y su placement y su CTS agregan más buffers (de reloj y de reparación de
timing), por eso tiene más celdas lógicas y un poco menos de slack. Además calcula el core con
otras reglas, así que el die sale algo más grande. Los dos terminan con DRC en 0 y timing limpio.
