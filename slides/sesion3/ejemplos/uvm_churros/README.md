# Demo UVM · máquina de churros con VCS (sesión 3, Flan)

Ambiente UVM 1.2 completo y pequeño para la demo de la teoría: el mismo DUT de los ejemplos
(`../maquina_churros.v`), con las piezas que se usan en la industria.

| Archivo | Pieza |
| --- | --- |
| `tb/churros_if.sv` | Interface con clocking block para el monitor |
| `tb/churros_item.sv` | Transacción con `rand` y `constraint` |
| `tb/churros_seqs.sv` | Secuencias: reset, aleatoria (300 ciclos) y dirigida |
| `tb/churros_driver.sv` | Driver: aplica cada item en el flanco de bajada |
| `tb/churros_monitor.sv` | Monitor: publica un item por ciclo |
| `tb/churros_scoreboard.sv` | Modelo de referencia + comparador (`uvm_error`) |
| `tb/churros_coverage.sv` | Covergroup con bins, `illegal_bins` y `cross` |
| `tb/churros_env.sv` | Agent y env |
| `tb/churros_tests.sv` | `churros_directed_test` y `churros_random_test` (PASSED/FAILED al final) |
| `tb/top.sv` | Reloj de 20 ns, DUT, `uvm_config_db` y `run_test()` |
| `rtl_bug/maquina_churros_bug.v` | El DUT con un bug: ignora `listo` si siguen pidiendo |

## Correr (máquina con licencia de VCS, no el contenedor de los alumnos)

```bash
cd slides/sesion3/ejemplos/uvm_churros/sim
make regress                                 # dirigido + 3 aleatorios + reporte URG
make sim TEST=churros_random_test SEED=7     # una corrida
make bug                                     # los mismos tests con el RTL con bug
make verdi                                   # cobertura en Verdi
make compile FSDB=1 && make sim              # con onda: verdi -ssf churros.fsdb
```

## Lo mismo con Questa (Siemens)

El ambiente de `tb/` es el mismo; solo cambia la carpeta de simulación (`questa/`, flujo
vlib → vlog → vopt → vsim con UVM 1.2 precompilada de Questa):

```bash
cd slides/sesion3/ejemplos/uvm_churros/questa
make regress                                 # dirigido + 3 aleatorios + vcover
make sim TEST=churros_random_test SEED=7     # una corrida
make bug                                     # los mismos tests con el RTL con bug
make sim WAVE=wlf && make wave               # onda clásica (o WAVE=qwavedb + make visualizer)
```

`QUESTA_ROOT` se deduce de dónde está `vsim`; si falla: `make regress QUESTA_ROOT=/opt/siemens/questasim-2025.3/questasim`.

| Paso | VCS (`sim/`) | Questa (`questa/`) |
| --- | --- | --- |
| UVM 1.2 | `-ntb_opts uvm-1.2` | `-L $QUESTA_ROOT/uvm-1.2` |
| Compilar | `vcs ... -o simv` (un paso) | `vlib` + `vlog` + `vopt` |
| Correr | `./simv +UVM_TESTNAME=...` | `vsim -c top_opt +UVM_TESTNAME=...` |
| Semilla | `+ntb_random_seed=7` | `-sv_seed 7` |
| Cobertura de código | `-cm line+cond+fsm+tgl+branch` | `+cover=sbcft` (vopt) + `-coverage` (vsim) |
| Reporte de cobertura | `urg` | `vcover merge` + `vcover report` |
| Ondas | FSDB + Verdi | WLF + `vsim -view` o qwave.db + Visualizer |

Esperado: con el RTL bueno, los 4 tests dicen `*** TEST PASSED ***`. Con `make bug`, el dirigido
pasa (nunca pide y avisa "listo" en el mismo ciclo) y el aleatorio da `UVM_ERROR ... [SCB]`.

Estado: **validado en los dos simuladores** (2026-11-28):

| | VCS V-2023.12-SP2-8 | Questa 2025.3 |
| --- | --- | --- |
| `make regress` | 4 × TEST PASSED, cobertura funcional 87.5 % (dirigido) y 100 % (aleatorios) | igual |
| Ciclos revisados (aleatorio, semillas 1-3) | 284 · 289 · 284 | 279 · 288 · 285 |
| `make bug`, dirigido | TEST PASSED | TEST PASSED |
| `make bug`, aleatorio semilla 1 | 32 `UVM_ERROR [SCB]`, el primero a los 390 ns | 44 `UVM_ERROR [SCB]`, el primero a los 330 ns |

La misma semilla da otra secuencia en cada simulador (cada uno tiene su generador), pero el veredicto
es idéntico: eso es lo que hace portable a un ambiente UVM.

Al leer un FAIL, empieza por el **primer** `UVM_ERROR`: después de la primera diferencia el modelo y el
DUT ya van desfasados y los errores siguientes son consecuencia (el resumen de `make sim` muestra solo
el primero).
