# Lab 06 · fmax y slack por corner

**Nombre:** Cesar Otamendi

Tu netlist ruteado y tu SPEF del lab05, con tu SDC (I/O delay = 20 % del periodo).
Los slacks son los de **20 ns**; el periodo mínimo es el más chico con el que el setup
todavía cumple (slack entre 0 y 0.005 ns). Escribe solo números, con 3 decimales.
`make tabla` lo recalcula con tu diseño.

| Corner | Setup a 20 ns (ns) | Hold a 20 ns (ns) | Periodo mínimo (ns) | fmax (MHz) |
| --- | --- | --- | --- | --- |
| tt (tt_025C_1v80) | 15.101 | 0.497 | 1.764 | 566.9 |
| ss (ss_100C_1v60) | 14.183 | 0.999 | 3.600 | 277.8 |
| ff (ff_n40C_1v95) | 15.434 | 0.302 | 1.101 | 908.3 |

## Qué observas

ss limita la fmax (277.8 MHz, periodo mínimo 3.600 ns) y ff tiene el hold más justo (0.302 ns).
A 20 ns la ruta crítica va de un flip-flop a la salida red; en el periodo mínimo es entre dos
flip-flops (cnt hacia state, pasando por el comparador). Al bajar el periodo el hold también
baja, porque la copia del SDC achica el input delay de ped_req.
