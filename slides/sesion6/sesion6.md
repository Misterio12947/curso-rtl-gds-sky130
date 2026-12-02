---
titulo: Sesión 6 · STA y signoff
autor: Cesar Otamendi
autor_corto: C. Otamendi
color: E07B00
---

<!-- layout: portada -->
## Exacto pero rico como cajeta…
# Sesión 6 · STA y signoff

![portada](img/portada_sta.png)

<!-- notas:
Última sesión. Hoy el layout del lab05 se firma: ¿cumple el reloj en todas las condiciones y la fábrica lo
acepta? Teoría en bloques: qué es STA (10), setup y hold (20), reloj real (10), corners y parásitos (10),
arreglos y signoff (10). La práctica es el lab06 y cierra con la presentación del proyecto final.
-->

---

<!-- layout: contenido -->
<!-- color: E07B00 -->
# ¿Qué te llevas hoy?

- Qué es el **STA** y por qué no necesita vectores
- **Setup** y **hold**: arrival, required, slack, WNS y TNS
- Cómo se **lee una ruta crítica** y cómo se saca la **fmax** de un diseño
- **Reloj real**, **corners** y **parásitos**: por qué se firma en varias condiciones
- La **checklist** para decir que un GDS está listo para fabricar

> Entregable: la tabla de fmax y slack por corner y la checklist de signoff llena

<!-- notas:
La entrada es todo lo que salió del lab05: el netlist ruteado, el SPEF de OpenRCX y el run de LibreLane.
Si alguien borró build/u35, el lab06 lo regenera (make entradas, ~25 s); el run de LibreLane tarda ~5 min:
que lo lancen al principio de la práctica si no lo tienen.
-->

---

<!-- layout: diagrama -->
<!-- color: cian -->
# ¿Dónde estamos en el flujo?

![flujo](diagramas/sta_en_flujo.mmd)

> El último postre: después de la cajeta, el GDS se va a la fábrica

<!-- notas:
Todo lo anterior construyó el chip; esta etapa decide si se puede mandar a fabricar. En la industria es la
puerta del tape-out: nadie firma un GDS con una violación de timing, de DRC o de LVS.
-->

---

<!-- layout: seccion -->
<!-- color: E07B00 -->
# Qué es el STA

---

<!-- layout: contenido -->
<!-- color: E07B00 -->
# ¿Qué es el STA?

- **Static Timing Analysis**: revisa el timing de **todas** las rutas a la vez
- No simula con vectores: **calcula** estáticamente retardos y márgenes
- Dice si cada señal llega a tiempo, **y por cuánto** (el slack)
- Entra: netlist + `.lib` + SDC + SPEF · Sale: el veredicto (slack, WNS, TNS)

> La cajeta se logra en el punto exacto: ni cruda ni quemada. Ni tarde (setup) ni demasiado pronto (hold)

![cajeta](img/cajeta.png)

<!-- notas:
"Estático" quiere decir que no depende de qué datos entran: para cada camino toma el peor retardo posible.
Por eso no hace falta un testbench. La contraparte: no sabe si un camino de verdad se ejercita (para eso
están las excepciones, al final de la teoría).
-->

---

<!-- layout: diagrama -->
<!-- color: amarillo -->
# ¿Qué necesita para firmar?

![entradas](diagramas/entradas_sta.mmd)

> Con el SPEF el retardo ya no se estima: incluye el costo de los cables. Por eso esto es **signoff**

<!-- notas:
Las cuatro entradas, cada una de una sesión distinta: el .lib del PDK (sesión 1), el SDC del lab02, el
netlist ruteado y el SPEF del lab05. El netlist ruteado no es el del lab04: trae los buffers de reloj que
agregó el CTS. El STA es una herramienta aparte del PnR: lee archivos, no la base de datos de OpenROAD.
-->

---

<!-- layout: contenido -->
<!-- color: verde -->
# Simulación contra STA

| | Simulación | STA |
| --- | --- | --- |
| ¿Qué pregunta? | ¿Hace lo que pide la spec? | ¿Llega a tiempo? |
| ¿Qué necesita? | Testbench y vectores | Netlist, `.lib`, SDC y SPEF |
| ¿Qué cubre? | Lo que el TB visita | **Todas** las rutas |
| ¿Cuánto tarda? | Crece con los ciclos | Segundos, una sola pasada |
| ¿Qué no ve? | Los caminos que no ejercitas | La función lógica |

> Se complementan: la simulación dice **qué** hace el circuito; el STA dice **qué tan rápido** puede hacerlo

<!-- notas:
Callback a Flan: la GLS del lab04 simulaba el netlist con retardo unitario; no medía el timing real. Una
GLS con SDF existe, pero solo prueba lo que el TB visita. El STA no necesita vectores, y en un chip de
millones de celdas es la única forma práctica de firmar el timing.
-->

---

<!-- layout: diagrama -->
<!-- color: morado -->
# Los cuatro tipos de ruta

![tipos](diagramas/tipos_ruta.mmd)

> Toda ruta empieza en un puerto de entrada o en un flip-flop, y termina en un flip-flop o en un puerto de salida

<!-- notas:
in → reg: de un puerto (el SDC dice cuándo llega con set_input_delay) a un FF. reg → reg: entre dos FF del
mismo reloj, el caso clásico. reg → out: de un FF a un puerto (set_output_delay dice cuánto le queda al
de afuera). in → out: combinacional pura, de puerto a puerto. ⚠️ No digas de qué tipo es la ruta crítica
del semáforo: es R3 y R4 del lab.
-->

---

<!-- layout: diagrama -->
<!-- color: cian -->
# El grafo de timing

![grafo](diagramas/grafo_timing.mmd)

> El STA suma arcos: los de celda vienen del `.lib`, los de cable vienen del SPEF

<!-- notas:
Cada celda es un arco de entrada a salida con su retardo en una tabla (NLDM, sesión 4): depende del slew
de entrada y de la carga de salida. Cada cable es un arco con su R y su C. El STA propaga la hora de
llegada por todo el grafo y en cada FF la compara contra el reloj.
-->

---

<!-- layout: seccion -->
<!-- color: E07B00 -->
# Setup y hold

---

<!-- layout: contenido -->
<!-- color: E07B00 -->
# Setup contra hold: las dos ventanas

- **Setup (max):** la señal no debe llegar tarde: debe estar lista antes del **siguiente** flanco → limita la frecuencia máxima
- **Hold (min):** la señal no debe llegar demasiado pronto: no debe pisar el dato del flanco **actual** → se arregla con buffers, no con frecuencia
- El **slack** es el margen: positivo cumple, negativo viola
- El peor de todos es el **WNS**; la suma de los malos, el **TNS**

> El dato tiene que quedarse quieto en una ventana alrededor del flanco: el tiempo de setup antes y el de hold después

<!-- notas:
La slide del evento. Setup se revisa con el retardo máximo (path_delay max) y hold con el mínimo
(path_delay min). Si el dato cambia dentro de la ventana, el FF puede quedar metaestable.
⚠️ No digas qué le pasa al hold cuando bajas el periodo: es R5. Aquí basta con "hold se arregla con
buffers, no con frecuencia" (lo dice la slide del evento).
-->

---

<!-- layout: diagrama -->
<!-- color: amarillo -->
# Las ecuaciones

![ecuaciones](diagramas/setup_hold.mmd)

> El arrival es el mismo en las dos; cambia contra qué flanco se compara y con qué retardos (max o min)

<!-- notas:
Setup: el dato que salió en el flanco 0 tiene que llegar antes del flanco T, menos el tiempo de setup del FF
y la incertidumbre. Hold: el dato nuevo no puede llegar antes de que el FF de captura termine de guardar el
dato viejo, que capturó en el MISMO flanco 0. Por eso en la ecuación de hold no aparece T. Las latencias son
las del árbol de reloj (sesión 5): con reloj ideal valen cero.
-->

---

<!-- layout: contenido -->
<!-- color: verde -->
# Slack, WNS y TNS

- **slack = required − arrival** (setup) · **arrival − required** (hold)
- **WNS** (*worst negative slack*): el peor slack del diseño; si es positivo, todo cumple
- **TNS** (*total negative slack*): la suma de los slacks negativos; dice **cuánto** falta arreglar
- Un endpoint con −0.1 ns y mil con −0.1 ns tienen el mismo WNS, pero TNS muy distinto

> WNS dice qué tan mal está lo peor; TNS dice qué tan grande es el problema

<!-- notas:
En los reportes de LibreLane se llaman timing__setup__ws (worst slack) y timing__setup__tns. OpenSTA da
report_worst_slack y report_tns. Cuando el diseño cumple, TNS = 0.
-->

---

<!-- layout: codigo -->
<!-- color: morado -->
# Cómo se lee un reporte

```text make sta RUTA=reg · contador de churros, tt, 20 ns (resumido)
Startpoint: _37_ (rising edge-triggered flip-flop clocked by clk)
Endpoint: _44_ (rising edge-triggered flip-flop clocked by clk)
Path Type: max
   Cap   Slew  Delay    Time   Description
               0.000   0.000   clock clk (rise edge)
               0.246   0.246   clock network delay (2 clkbuf)
 0.021  0.119  0.438   0.684 v _37_/Q (dfrtp_1)   cuenta[4] (net)
 0.003  0.080  0.513   1.197 v _18_/X (or4b_1)
 0.011  0.362  0.305   1.502 ^ _19_/Y (nor3_1)
 0.003  0.100  0.130   1.631 v _26_/Y (a211oi_1) -> _44_/D
                       1.631   data arrival time
              20.000  20.000   clock clk (rise edge)
               0.246  20.246   clock network delay (2 clkbuf)
              -0.137  20.109   library setup time
                      20.109   data required time
                      -1.631   data arrival time
                      18.478   slack (MET)
```

- **Startpoint / Endpoint**: dónde empieza y dónde termina · **arrival** arriba, **required** abajo · **slack** al final

<!-- notas:
Lectura en vivo, de arriba abajo: Startpoint y Endpoint, los dos flip-flops; el flanco que lanza (0) y la
latencia del reloj propagado (0.246 ns, dos clkbuf); cada renglón es una celda con su carga (Cap), su slew y su
retardo, y la hora acumulada (Time) termina en data arrival time. Abajo: el flanco de captura (20), la latencia
de captura (la misma: skew 0) y el library setup time del FF: data required time. Slack = required − arrival.
El reporte real trae además un renglón por cable (net) y por pin de entrada: aquí está resumido. Es una ruta
registro → registro del contador de churros (make sta RUTA=reg). ⚠️ No adelantes la ruta del semáforo (R1-R3).
-->

---

<!-- layout: contenido -->
<!-- color: cian -->
# La fmax: ¿qué tan rápido puede ir?

- A 20 ns sobra slack: ¿cuánto se puede bajar el periodo?
- Para una ruta **reg → reg**: periodo mínimo = **T − WNS** · **fmax = 1 / periodo mínimo**
- Si la ruta toca un puerto, el I/O delay también se mueve con el reloj: se prueba otra vez hasta que el slack quede en ≈ 0
- Al bajar el periodo la **ruta crítica puede cambiar**: la que limita a 20 ns no siempre es la que limita la fmax

> El layout no cambia: se le pregunta al **mismo** GDS qué tan rápido aguanta

<!-- notas:
Ejemplo con números redondos: si a 20 ns el WNS de una ruta reg → reg es 17 ns, la ruta tarda 3 ns y el
periodo mínimo es 3 ns (333 MHz). En el lab el periodo se cambia en una COPIA del SDC, con el I/O delay al
20 % del periodo. ⚠️ No digas qué ruta limita la fmax del semáforo (R4) ni qué le pasa al hold (R5).
-->

---

<!-- layout: seccion -->
<!-- color: E07B00 -->
# Reloj real

---

<!-- layout: diagrama -->
<!-- color: verde -->
# Reloj ideal contra reloj propagado

![reloj](diagramas/reloj_real.mmd)

> Después del CTS el reloj es **real**: `set_propagated_clock` usa la latencia de cada FF

<!-- notas:
Callback a la sesión 5: antes del árbol de reloj todos los FF reciben el flanco al mismo tiempo (ideal).
Después, cada uno lo recibe por su rama del árbol: la latencia (insertion delay) y la diferencia entre dos
FF, el skew. Los números de la imagen son de ejemplo. En el STA de firma siempre va set_propagated_clock.
-->

---

<!-- layout: contenido -->
<!-- color: morado -->
# Skew, latencia e incertidumbre

- **Latencia:** cuánto tarda el flanco desde el pin `clk` hasta el FF (el árbol de buffers)
- **Skew:** diferencia de latencia entre el FF que lanza y el que captura
- Si el de captura recibe el flanco **tarde**, ayuda al setup y estorba al hold (y al revés)
- **Incertidumbre** (`set_clock_uncertainty`): margen para *jitter* del oscilador y lo que no se modela

> El skew no es bueno ni malo: le quita a una ventana lo que le da a la otra

<!-- notas:
Con el reloj ideal el skew vale cero y el hold casi siempre cumple de sobra; con el reloj real aparece. Hay
flujos que usan "useful skew" a propósito para ganar setup. El SDC del curso no pone incertidumbre: en un
chip real va (p. ej. 0.1-0.25 ns). En el lab, build/sta/tt_T20/skew.rpt muestra el skew del semáforo.
-->

---

<!-- layout: seccion -->
<!-- color: E07B00 -->
# Corners y parásitos

---

<!-- layout: contenido -->
<!-- color: amarillo -->
# Corners PVT: el mismo chip en tres mundos

| Corner | Proceso | Temperatura | Voltaje | Celdas |
| --- | --- | --- | --- | --- |
| `ss_100C_1v60` | lento | 100 °C | 1.60 V | las más lentas |
| `tt_025C_1v80` | típico | 25 °C | 1.80 V | nominales |
| `ff_n40C_1v95` | rápido | −40 °C | 1.95 V | las más rápidas |

- **Setup** se firma en el corner **lento**: ahí las rutas tardan más
- **Hold** se firma en el corner **rápido**: ahí el dato llega más pronto
- El chip tiene que funcionar en **todos**: no escoges en cuál vive

> Callback a la sesión 4: las tres `.lib` tienen las mismas celdas y la misma área; cambia el retardo

<!-- notas:
Proceso: variación de fabricación de oblea a oblea. Temperatura y voltaje: dónde y con qué fuente trabaja
el chip. ⚠️ El temario pide explicar por qué setup se firma en ss y hold en ff, y es R6: explícalo, no digas
la letra. En el lab repiten el STA con las tres .lib y llenan la tabla.
-->

---

<!-- layout: diagrama -->
<!-- color: cian -->
# Parásitos: los cables también tienen corners

![corners](diagramas/corners_rc.mmd)

> El SPEF también cambia con el proceso: metal más grueso o más delgado, dieléctrico distinto

<!-- notas:
OpenRCX (y StarRC del lado comercial) extrae con reglas min, nom y max. LibreLane cruza 3 corners de celdas
con 3 de cables: 9 corners de STA, que leen en la parte 4. En el lab, por simplicidad, usan el SPEF nominal
con las tres .lib (está dicho en el README). ⚠️ Mismo cuidado con R6.
-->

---

<!-- layout: contenido -->
<!-- color: verde -->
# OCV y derates

- Dentro del **mismo chip** las celdas no son idénticas: *on-chip variation* (OCV)
- El STA aplica **derates**: hace un poco más lenta la ruta de datos y más rápida la de reloj (o al revés) para cubrirlo
- Versiones más finas: **AOCV** y **POCV/LVF** (dependen de la profundidad de la ruta y de la estadística de cada celda)

> En nodos avanzados la variación pesa tanto como el corner: por eso existe el signoff estadístico

<!-- notas:
Solo una mención (lo pide el temario). En OpenSTA: set_timing_derate -early/-late. En PrimeTime es rutina
en 28 nm y abajo. Con GT2N (sesión 1) esto sería obligatorio. Para el semáforo a 50 MHz no cambia el
veredicto.
-->

---

<!-- layout: seccion -->
<!-- color: E07B00 -->
# Arreglos y signoff

---

<!-- layout: diagrama -->
<!-- color: morado -->
# ¿Y si no cumple?

![arreglos](diagramas/arreglos.mmd)

> Setup se arregla haciendo la ruta más **rápida**; hold, haciéndola más **lenta**

<!-- notas:
Callback a la sesión 5: repair_timing de OpenROAD hace resizing y buffering; repair_timing -hold inserta
buffers de retardo. Del lado comercial: place_opt, clock_opt, route_opt en ICC2, y el ECO de PrimeTime
(fix_eco_timing). Relajar el reloj es el último recurso porque baja el desempeño de todo el chip.
-->

---

<!-- layout: codigo -->
<!-- color: amarillo -->
# Excepciones: cuando el STA es demasiado pesimista

```tcl Rutas que no hay que revisar (o no en un ciclo)
# Una ruta que en la realidad no importa (el reset asíncrono del curso)
set_false_path -from [get_ports rst_n]

# Un cálculo que tiene 2 ciclos para terminar
set_multicycle_path 2 -setup -from [get_cells u_div/*] -to [get_cells u_res/*]
set_multicycle_path 1 -hold  -from [get_cells u_div/*] -to [get_cells u_res/*]
```

- Una excepción **mal puesta esconde un bug real**: se revisan igual que el RTL

<!-- notas:
El STA revisa todas las rutas como si cada una tuviera que llegar en un ciclo. Si el diseño garantiza otra
cosa (un reset asíncrono, una ruta entre relojes que se sincroniza, un cálculo de varios ciclos), se lo dices
con una excepción. El false path del reset ya está en el SDC del curso desde el lab02. El multicycle de hold
se pone en 1 para que el hold regrese al flanco correcto (un detalle clásico de entrevista).
-->

---

<!-- layout: diagrama -->
<!-- color: verde -->
# ¿Listo para fabricar?

![checklist](diagramas/checklist.mmd)

> Si un solo renglón no pasa, la respuesta es **no**

<!-- notas:
Esta es la checklist del lab (parte 4) con el run de LibreLane: STA en todos sus corners, violaciones
eléctricas (slew, capacitancia, fanout), DRC de Magic y KLayout, LVS de Netgen y antenas. En la industria
se suman más: densidad de metal, ERC, IR drop y electromigración, y las reglas propias de la fábrica.
-->

---

<!-- layout: contenido -->
<!-- color: cian -->
# Open source contra comercial

| Revisión | Open source (hoy) | Synopsys |
| --- | --- | --- |
| STA | OpenSTA (`sta`, dentro de OpenROAD) | PrimeTime |
| Extracción (SPEF) | OpenRCX | StarRC |
| DRC | Magic, KLayout | IC Validator |
| LVS | Netgen | IC Validator |
| Flujo automático | LibreLane | Fusion Compiler / ICC2 |

> Los comandos se parecen mucho: `read_verilog`, `link_design`, `read_sdc`, `read_parasitics`, `report_timing`

![pve](img/pve_detective.png)

<!-- notas:
El PVE (physical verification engineer) cierra el timing por corners y valida DRC/LVS para que la fábrica
acepte el chip. Sin demo comercial en esta sesión (decisión de Cesar); en el evento la demo fue con
PrimeTime leyendo el SPEF de ICC2.
-->

---

<!-- layout: codigo -->
<!-- color: amarillo -->
# Hagamos un ejemplo…

```bash Open Source — OpenSTA con el contador de churros
cd slides/sesion6/ejemplos
make sta                      # la ruta crítica en tt a 20 ns, con el SPEF de la sesión 5
make sta RUTA=reg             # la peor registro -> registro (la de la slide)
make barrido                  # 20 -> 10 -> 5 -> 2 -> 1 ns: ¿dónde se rompe?
make sta PERIODO=2            # el reporte cuando ya viola
make corners                  # tt, ss y ff a 20 ns
```

- Como **PVE** cierras el timing por corners y validas DRC/LVS para que la fábrica acepte el chip

<!-- notas:
Demo con el contador de churros de las sesiones 4 y 5 (no con el semáforo). Si no existe el layout de la
sesión 5, make sta lo genera (~12 s). Lo que debe salir (entorno de prueba, POR VALIDAR en la imagen):
make sta → _37_ → docena (reg → out), slack 14.307 · RUTA=reg → _37_ → _44_, 18.478 · barrido: 20 → 14.307,
10 → 6.307, 5 → 2.307, 2 → −0.093 VIOLA, 1 → −0.893 · corners a 20 ns: tt 14.307 / 0.488, ss 12.456 / 0.989,
ff 14.953 / 0.311. ⚠️ El barrido muestra que el hold también baja a 2 ns: si preguntan por qué, no lo expliques
(es R5). No compares con el semáforo ni digas qué tipo de ruta limita su fmax (R4).
-->

---

<!-- layout: diagrama -->
<!-- color: cian -->
# El ciclo de hoy

![flujo](diagramas/flujo_lab06.mmd)

> Paso 0 antes de romper el timing: `make guardado`. Tu SDC no se toca: el periodo va en una copia

<!-- notas:
La práctica completa está en labs/lab06-sta/README.md. Primero git pull upstream main desde su rama.
Morado = juntos (parte 1, parte 4 y el cierre); rosa = tú solo (partes 2 y 3). La tabla se revisa
recalculando el STA con su netlist y su SPEF: no se puede copiar la de otro.
-->

---

<!-- layout: cierre -->
## ¡A punto de cajeta!
# Práctica de hoy

- Parte 1: `make sta` y lee la ruta crítica; `PARASITOS=no` para comparar
- Parte 2: `make guardado` y luego `PERIODO=10`, `2`, `1`: encuentra la fmax
- Parte 3: `CORNER=ss` y `CORNER=ff`, y tu tabla
- Parte 4: `make signoff` y la checklist: ¿listo para fabricar?
- Al final: el proyecto final

<!-- notas:
Avisos: PERIODO=10 sin espacios; CORNER en minúsculas; los slacks de la tabla son los de 20 ns; el periodo
mínimo es el más chico con slack entre 0 y 0.005. Si no tienen el run de LibreLane, que lo lancen ya en
otra terminal (cd ../lab05-pnr && make librelane).
-->

---

<!-- layout: seccion -->
<!-- color: E07B00 -->
# Proyecto final

---

<!-- layout: contenido -->
<!-- color: morado -->
# Proyecto final: tu propio chip

- **Opcional y evaluable:** un diseño tuyo del RTL al GDSII con el flujo del curso, en un repo de GitHub
- **Restricciones:** SKY130 `sky130_fd_sc_hd`, reloj de **20 ns (50 MHz)**, menos de ~500 celdas
- **Menú** (dificultad parecida al semáforo):
    - Contador up/down de 8 bits con enable y carga paralela
    - Generador PWM de 8 bits con ciclo de trabajo programable
    - Transmisor UART 8N1 con divisor de baud parametrizable
    - Debouncer + contador de pulsos con salida a display de 7 segmentos
    - ALU registrada de 4 bits · o uno **libre**, aprobado antes

> Todo está en `proyecto-final/README.md`

<!-- notas:
El menú está pensado para que cada etapa del curso se pueda repetir sin sorpresas. El libre se aprueba
antes para revisar que no pase de ~500 celdas ni use cosas que el curso no cubrió (memorias, varios
relojes).
-->

---

<!-- layout: contenido -->
<!-- color: verde -->
# Rúbrica (100 pts)

| Criterio | Evidencia | Pts |
| --- | --- | --- |
| Especificación y README | Spec clara, pasos reproducibles con rutas relativas | 10 |
| RTL | Sintetizable, lint sin warnings, sin latches | 15 |
| Verificación | TB autocomprobante en PASS + 1 test aleatorio | 20 |
| Síntesis | Reporte de área/celdas + GLS en PASS | 15 |
| Place and Route | GDS + capturas, DRC limpio | 20 |
| STA y LVS | Sin violaciones setup/hold en tt, reporte ss/ff, LVS match | 15 |
| Git | Historia de commits con sentido y `.gitignore` correcto | 5 |

> Fecha de entrega y forma de entrega: las dice el instructor

<!-- notas:
Cada renglón es un lab: lab02 (RTL), lab03 (verificación), lab04 (síntesis y GLS), lab05 (PnR), lab06 (STA
y LVS), lab01 (git). Pendiente de definir: fecha de entrega y si es por Pull Request al repo del curso o por
enlace a su repo. Dilo en voz alta en la sesión.
-->

---

<!-- layout: diagrama -->
<!-- color: amarillo -->
# El recetario completo

![recetario](diagramas/recetario.mmd)

> El mismo flujo es el que usa **Tiny Tapeout** para fabricar diseños de este tamaño

<!-- notas:
Recorrido de las seis sesiones: el PDK y Linux, el RTL del semáforo, su verificación, la síntesis, el place
& route y hoy el signoff. Cada lab usó la salida del anterior. Tiny Tapeout junta diseños pequeños de mucha
gente en un solo chip con SKY130 o IHP: el proyecto final tiene el tamaño de un tile.
-->

---

<!-- layout: cierre -->
## Del RTL al GDSII
# ¡Gracias!

- Seis postres, un chip: del semáforo en Verilog a un GDS firmado
- Proyecto final: `proyecto-final/README.md`
- Respaldo de todo: tu rama en GitHub

![signoff](img/gds_signoff.png)

<!-- notas:
Cierre del curso. Recuérdales que su contenedor y su fork tienen todo el flujo: pueden repetirlo con
cualquier diseño. Preguntas y despedida.
-->
