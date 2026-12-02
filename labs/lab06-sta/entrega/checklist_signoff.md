# Lab 06 · Checklist de signoff: ¿tu GDS está listo para fabricar?

**Nombre:** Cesar Otamendi

Los renglones 1 a 7 salen del run de LibreLane del lab05 (`make signoff` los imprime y los
deja en `entrega/signoff_librelane.json`). El renglón 8 es tu STA a mano (parte 3).
En **Valor** copia el número (o los números); en **¿Pasa?** escribe `sí` o `no`.
`make checklist` lo revisa.

| # | Revisión | Valor | ¿Pasa? |
| --- | --- | --- | --- |
| 1 | Setup: peor slack en todos los corners de LibreLane (ns) | 14.008 | sí |
| 2 | Hold: peor slack en todos los corners de LibreLane (ns) | 0.304 | sí |
| 3 | Violaciones de max slew / max cap / max fanout | 0 / 0 / 0 | sí |
| 4 | DRC de Magic (errores) | 0 | sí |
| 5 | DRC de KLayout (errores) | 0 | sí |
| 6 | LVS con Netgen (errores) | 0 | sí |
| 7 | Antenas (violaciones) | 0 | sí |
| 8 | Tu STA a 20 ns: setup en ss / hold en ff (ns) | 14.183 / 0.302 | sí |

**¿Listo para fabricar?** sí
