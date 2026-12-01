---
titulo: Sesión 4 · Síntesis
autor: Cesar Otamendi
autor_corto: C. Otamendi
color: morado
---

<!-- layout: portada -->
## Rico como Polvorón…
# Sesión 4 · Síntesis

![portada](img/portada_sintesis.png)

<!-- notas:
Hoy arranca el bloque de diseño físico: es la mitad del curso. La meta: al salir, cada quien tiene un
netlist de celdas SKY130 que simula igual que su RTL y sabe leer un reporte de área.
Teoría en 4 bloques de 15 min: las 3 fases, el .lib por dentro, SDC básico, y PPA + "¿cómo sé que el
netlist hace lo mismo?". La práctica es el lab04.
-->

---

<!-- layout: contenido -->
<!-- color: morado -->
# ¿Qué te llevas hoy?

- Las **3 fases** de la síntesis: elaboración, optimización y mapeo
- Leer un **`.lib`**: función, área, tablas de retardo y potencia, corners
- Un **SDC** básico: el reloj, los retardos de entrada/salida y el reset
- Leer un **reporte de área** y negociar el **PPA**
- Saber si el netlist **hace lo mismo** que tu RTL: GLS y equivalencia
- Lo que le pasas a la sesión 5: **netlist + SDC**

> Entregable: tabla de área contra CW y la simulación gate-level en PASS, en tu rama

![cientifico](img/cientifico_netlist.jpg)

<!-- notas:
Recordar dónde estamos: el RTL ya tiene ped_req (lab02), lint en cero y pasa sus tests (lab03). Hoy el RTL
no se toca: se sintetiza tal como quedó. Lo que se edita en el lab son una tabla y 4 respuestas.
-->

---

<!-- layout: diagrama -->
<!-- color: cian -->
# ¿Dónde estamos en el flujo?

![flujo](diagramas/sintesis_en_flujo.mmd)

> Hasta aquí todo era RTL; desde hoy, todo son celdas del PDK

<!-- notas:
La síntesis es la frontera: antes de ella el diseño es comportamiento (el QUÉ); después, una lista de celdas
reales del PDK (el CON QUÉ). El SDC entra aquí y viaja sin cambios a PnR (sesión 5) y a STA (sesión 6).
El .lib es la misma vista del PDK que exploramos en el lab01.
-->

---

<!-- layout: seccion -->
<!-- color: negro -->
## Rico como Polvorón…
# Las 3 fases de la síntesis

> Idénticos, salidos del mismo molde, en serie

<!-- notas:
Bloque A, 15 minutos.
-->

---

<!-- layout: contenido -->
<!-- color: amarillo -->
# El chip no sabe Verilog

- La síntesis traduce el **QUÉ** (RTL) al **CON QUÉ** (celdas del PDK)
- Entra: **RTL** + **`.lib`** (catálogo) + **SDC** (el plazo)
- Sale: un **netlist** (celdas conectadas) y **reportes** (área, celdas, timing)
- El netlist **repite las mismas celdas** muchas veces: polvorones del mismo molde
- Las herramientas: **Yosys** (open source) y **Design Compiler** (Synopsys)

> Como Synthesis Engineer escribes las restricciones, corres la síntesis y entregas un netlist equivalente al RTL

![polvoron](img/polvoron.png)

<!-- notas:
El polvorón: idénticos, salidos del mismo molde, en serie. La síntesis arma el netlist repitiendo celdas
estándar: un nand2_1 de SKY130 es exactamente el mismo dondequiera que aparezca.
Rol: el Synthesis Engineer vive de reportes de timing, slack, área, potencia y violaciones.
-->

---

<!-- layout: diagrama -->
<!-- color: cian -->
# Entradas y salidas

![entradas](diagramas/entradas_salidas.mmd)

> Sin .lib no sabe con qué construir; sin SDC no sabe qué tan rápido

<!-- notas:
Las tres entradas contestan tres preguntas: qué hace el circuito (RTL), con qué piezas se puede construir
(.lib) y qué tan rápido tiene que ir (SDC). El netlist es la entrada de la sesión 5; los reportes son lo que
se lee para decidir si la síntesis quedó bien.
-->

---

<!-- layout: diagrama -->
<!-- color: morado -->
# Las 3 fases, una tras otra

![fases](diagramas/tres_fases.mmd)

> Elaboración: operadores genéricos · Optimización: simplifica · Mapeo: celdas reales del .lib

<!-- notas:
Un solo ejemplo de punta a punta: cuenta + 1. En la elaboración es un sumador genérico ($add); la optimización
lo baja a compuertas genéricas ($_XOR_, $_AND_); el mapeo escoge celdas de SKY130 (xor2_1, and3_1...) y los
registros se vuelven flip-flops del PDK (dfrtp_1: D flip-flop con reset, salida Q).
En el lab, syn/sintesis.ys trae las tres fases marcadas con comentarios.
-->

---

<!-- layout: codigo -->
<!-- color: morado -->
# Fase 1 · Elaboración: los parámetros se congelan

```verilog En el RTL: un parámetro
module contador_churros #(parameter integer W = 4) (
    ...
    output reg [W-1:0] cuenta
);
```

```bash En la síntesis: se escoge UN valor
read_verilog contador_churros.v
chparam -set W 8 contador_churros    # W = 8, para siempre
hierarchy -check -top contador_churros
```

- Después de elaborar, **W ya no existe**: hay 8 flip-flops y su lógica
- El netlist **no tiene parámetros**: un chip no se reconfigura con `#(...)`

<!-- notas:
Esto tiene consecuencias en la práctica: un testbench que instancia el diseño con #(.W(4)) no puede instanciar
el netlist así. En el lab, make gls lo resuelve sintetizando un netlist con los mismos parámetros que usa el
TB y quitándole el #(...) a una copia del TB.
En la vida real: los parámetros sirven para reusar RTL entre proyectos; cada chip congela los suyos.
-->

---

<!-- layout: contenido -->
<!-- color: rosa -->
# Fase 2 · Optimización

- **Propaga constantes:** `x & 1'b0` → `0` (y desaparece la compuerta)
- **Quita lógica repetida** y lo que no llega a ninguna salida
- **Recodifica la FSM:** la herramienta puede cambiar tu codificación

| Estado | Binaria (2 FF) | One-hot (3 FF) |
| --- | --- | --- |
| ESPERA | `00` | `001` |
| FREIR | `01` | `010` |
| AZUCAR | `10` | `100` |

<!-- notas:
One-hot: más flip-flops, pero cada estado se reconoce mirando un solo bit (menos lógica para decodificar).
Yosys detecta máquinas de estado (fsm) y por omisión las recodifica, casi siempre a one-hot: más registros,
menos lógica para decodificar el estado. Design Compiler por omisión respeta la codificación del RTL.
Por eso dos sintetizadores con el mismo RTL dan distinto número de flip-flops.
En el lab, al buscar los flip-flops en el netlist, van a ver esto. NO expliquen todavía qué pasa con el
reset en one-hot: es la pregunta R3 del lab.
-->

---

<!-- layout: codigo -->
<!-- color: cian -->
# Fase 3 · Mapeo tecnológico

```bash Yosys: flip-flops y luego lógica
dfflibmap -liberty sky130_fd_sc_hd__tt_025C_1v80.lib \
          -dont_use *lpflow* -dont_use *probe*
abc       -liberty sky130_fd_sc_hd__tt_025C_1v80.lib \
          -dont_use *lpflow* -dont_use *probe*
```

- **dfflibmap:** cada registro → un flip-flop del `.lib` (`dfrtp`, `dfxtp`...)
- **abc:** la lógica combinacional → las celdas que mejor cubren la función
- **dont_use:** celdas que están en el `.lib` pero **no** se usan para lógica normal
  - `lpflow_*`: aislamiento y power gating (pines de alimentación extra)
  - `probe_*`: puntas de prueba

<!-- notas:
Historia real del curso: en la validación del lab, ABC escogió dos celdas lpflow (inputiso1p e isobufsrc)
porque su función le servía. Son celdas de power gating: en PnR darían problemas. LibreLane y los flujos
comerciales traen su lista de dont_use; nosotros la pusimos a mano.
Lección: el .lib trae TODO lo que el fabricante caracterizó, no todo es para usarse en síntesis.
-->

---

<!-- layout: seccion -->
<!-- color: negro -->
## Un catálogo con letra chiquita
# El .lib por dentro

> El catálogo de celdas del fabricante

<!-- notas:
Bloque B, 15 minutos. El .lib es una de las vistas del PDK del lab01 (libs.ref/sky130_fd_sc_hd/lib).
-->

---

<!-- layout: codigo -->
<!-- color: verde -->
# Una celda en el .lib

```text sky130_fd_sc_hd__tt_025C_1v80.lib (recortado)
cell ("sky130_fd_sc_hd__nor2_1") {
    area : 3.7536;                     /* µm² */
    cell_leakage_power : 0.0019697;    /* nW: fuga */
    pin ("A") { direction : "input"; capacitance : 0.002373; }
    pin ("Y") {
        direction : "output";
        function : "(!A&!B)";          /* lo que hace */
        timing () {
            related_pin : "A";
            cell_rise ("del_1_7_7") { values (...7 x 7...) }
        }
        internal_power () { ... }
    }
}
```

- **function:** para que la síntesis sepa qué celda cubre qué lógica
- **area:** lo que suma `stat` en el reporte
- **capacitance:** cuánta carga le pone a quien la maneja
- **timing / power:** tablas, no un solo número

<!-- notas:
En el lab01 sacaron el área y los pines de varias celdas con grep sobre este mismo archivo. Hoy lo leemos
como lo lee la herramienta: function para el mapeo, area para el reporte, capacitance y las tablas para el
timing. Las unidades están al inicio del .lib (time_unit 1ns, capacitive_load_unit 1pF, leakage en nW).
-->

---

<!-- layout: diagrama -->
<!-- color: amarillo -->
# NLDM: el retardo es una tabla

![nldm](diagramas/nldm.mmd)

- **NLDM** = *Non-Linear Delay Model*: tablas de 7 × 7
- Renglones: **slew** de entrada · columnas: **carga** de salida
- La herramienta **interpola** entre los puntos de la tabla

> nor2_1 en tt, entrada rápida y casi sin carga: 0.054 ns · con la carga máxima: 1.09 ns

<!-- notas:
El retardo de una celda no es un número: depende de qué tan lenta le llega la entrada (slew o transición) y de
cuánto tiene que cargar a la salida (cables + pines de las celdas que maneja). Hay tablas cell_rise/cell_fall
(retardo) y rise/fall_transition (slew de salida, que es la entrada de la siguiente celda).
Los números son de la primera y la última columna del primer renglón de cell_rise de nor2_1 (tt, pin A).
Existen modelos más finos (CCS, ECSM: los archivos _ccsnoise del lab01) para nodos avanzados.
-->

---

<!-- layout: contenido -->
<!-- color: rosa -->
# Potencia en el .lib

- **Fuga** (`cell_leakage_power`): se gasta aunque nada se mueva
- **Interna** (`internal_power`): tablas por transición, también por slew × carga
- **Conmutación:** cargar y descargar los cables, ½·C·V²·f (la calcula la herramienta)
- Menos conmutación y menos fuga → **menos consumo**

> La potencia, como el retardo, cambia con el corner

<!-- notas:
La síntesis no simula: estima la potencia con una actividad supuesta (toggle rate). La potencia "de verdad"
sale con actividad de simulación (VCD/SAIF) en signoff. Para este curso basta con saber de dónde salen los
números.
-->

---

<!-- layout: contenido -->
<!-- color: cian -->
# Corners PVT: tres .lib de la misma librería

| Corner | Proceso | Temperatura | Voltaje | Para qué |
| --- | --- | --- | --- | --- |
| `tt_025C_1v80` | típico | 25 °C | 1.80 V | el caso normal |
| `ss_100C_1v60` | lento | 100 °C | 1.60 V | **setup**: lo más lento |
| `ff_n40C_1v95` | rápido | −40 °C | 1.95 V | **hold** y fuga |

- El nombre del archivo **dice** el corner: proceso, temperatura, voltaje
- Cambian las **tablas de retardo y de potencia**
- nor2_1, entrada rápida y sin carga: **0.054 ns** en tt · **0.037 ns** en ff

> En la práctica sintetizas con los tres: compara tú qué cambia en el reporte

<!-- notas:
Proceso: los transistores salen de fábrica más lentos o más rápidos que el típico. Temperatura: en SKY130 el
caliente es lento. Voltaje: menos voltaje, más lento. ss es el peor caso de setup (sesión 6) y ff el de hold.
Hay 16 corners en el PDK (lab01); el curso usa estos tres. Los números de la slide son de cell_rise de nor2_1.
NO digan qué pasa con el área entre corners: es la pregunta R4 del lab (la contestan con su tabla).
-->

---

<!-- layout: portada -->
## .lib dice con qué construir; SDC dice qué cumplir…
# SDC básico

![panas](img/lib_sdc_panas.png)

<!-- notas:
Bloque C, 15 minutos. Es un adelanto de STA (sesión 6): el mismo archivo viaja a PnR y a signoff.
-->

---

<!-- layout: contenido -->
<!-- color: verde -->
# ¿Para qué un SDC?

- **SDC** = *Synopsys Design Constraints*: un estándar de facto (Tcl)
- Le dice a las herramientas **qué tan rápido** debe ir el circuito
- Sin SDC no hay "lento" ni "rápido": no se puede optimizar timing
- El **mismo archivo** lo leen síntesis, PnR y STA
- En el curso: `common/sdc/semaforo.sdc`, reloj de **20 ns** (50 MHz)

> Yosys en el lab no lee el SDC; OpenROAD (sesión 5) y OpenSTA (sesión 6) sí. Design Compiler lo lee al sintetizar

<!-- notas:
SDC nació en Synopsys y hoy lo leen casi todas las herramientas (OpenROAD, OpenSTA, Innovus, Vivado con XDC
que es SDC con extras). Yosys mapea con ABC sin restricciones de timing en nuestro script; por eso en el lab
el SDC solo se usa a partir de la sesión 5. En el lab02 agregaron set_input_delay de ped_req a este archivo.
-->

---

<!-- layout: diagrama -->
<!-- color: morado -->
# El reloj y los retardos de E/S

![sdc](diagramas/sdc_tiempo.mmd)

> Periodo de 20 ns (create_clock) − 4 ns de afuera (set_input/output_delay) = 16 ns para tu lógica

<!-- notas:
create_clock: el periodo, 20 ns. set_input_delay: lo que ya se gastó afuera antes de llegar al puerto.
set_output_delay: lo que se gastará afuera después del puerto. A la lógica le quedan 20 - 4 = 16 ns.
El chip no vive solo: ped_req viene de otro circuito que ya consumió parte del ciclo; las luces van a otro
circuito que necesita su parte. El 4 ns (20 % del periodo) es una suposición razonable cuando no sabes quién
está afuera. En STA (sesión 6) van a ver estos 16 ns como "required time".
-->

---

<!-- layout: codigo -->
<!-- color: amarillo -->
# El SDC del curso

```tcl common/sdc/semaforo.sdc
set CLK_PERIOD 20.0
set IO_DELAY   4.0

create_clock -name clk -period $CLK_PERIOD [get_ports clk]

# El reset es asíncrono: no se analiza como ruta de datos
set_false_path -from [get_ports rst_n]

set_input_delay  $IO_DELAY -clock clk [get_ports ped_req]
set_output_delay $IO_DELAY -clock clk [get_ports {red yellow green}]
```

- `set_false_path`: "no revises esta ruta" (aquí, el reset asíncrono)
- Un false path mal puesto **esconde** violaciones: se usa con cuidado

<!-- notas:
Es el archivo de su rama (con la línea de ped_req que descomentaron en el lab02). get_ports, get_pins y
get_cells son la forma de señalar objetos del diseño. Otros comandos que verán en signoff: set_clock_uncertainty
(jitter y skew), set_load y set_driving_cell (el mundo eléctrico de afuera), set_multicycle_path.
-->

---

<!-- layout: seccion -->
<!-- color: negro -->
## Optimizar es negociar
# PPA y reportes

> Mejorar uno suele empeorar otro: el SDC decide hacia dónde se inclina la balanza

<!-- notas:
Bloque D, 15 minutos: PPA, cómo leer un reporte, Yosys contra DC, cómo sé que el netlist hace lo mismo y el
relevo a PnR.
-->

---

<!-- layout: contenido -->
<!-- color: morado -->
# Área, timing y potencia

- **A · Área:** menos celdas y más chicas → chip más barato
- **T · Timing:** la ruta más lenta debe caber en el periodo del SDC
- **P · Potencia:** menos conmutación y menos fuga → menos consumo
- Para ir más rápido: celdas más grandes (más área, más potencia)
- Para gastar menos: celdas chicas y lentas (menos margen de timing)

> En un semáforo a 50 MHz sobra timing: la síntesis puede buscar el área mínima

<!-- notas:
La negociación la decide el SDC. Con un reloj holgado (20 ns para un semáforo) el sintetizador no tiene
presión de timing y puede usar las celdas más pequeñas. En la sesión 6 bajan el periodo hasta romper el timing
y ahí se ve la negociación.
-->

---

<!-- layout: codigo -->
<!-- color: verde -->
# Cómo se lee un reporte de área (Yosys)

```text stat -liberty · contador_churros con W = 4
       15  170.163 cells
        2    10.01   sky130_fd_sc_hd__a21oi_1
        2   12.512   sky130_fd_sc_hd__and3_1
        1    8.758   sky130_fd_sc_hd__and4_1
        4  100.096   sky130_fd_sc_hd__dfrtp_1
        1    8.758   sky130_fd_sc_hd__xor2_1
      ...
   Chip area for module '\contador_churros': 170.163200
     of which used for sequential elements: 100.096000 (58.82%)
```

- Cada renglón: **cuántas** celdas, **cuánta área** juntas y **cuál** celda
- `cells`: el total · `Chip area`: el área con todos los decimales
- Con **W = 8**: 27 celdas, 8 `dfrtp`, 325.31 µm² (~39 µm² por bit)

> En diseños chicos, los flip-flops se comen más de la mitad del área

<!-- notas:
Ejemplo real: slides/sesion4/ejemplos, make synth y make synth W=8. Un dfrtp_1 mide 25.024 µm²: seis veces
un nand2_1 (lab01). Por eso el contador crece casi lineal con W: un flip-flop más y un poco de lógica del +1
y de la comparación por cada bit. El sufijo _1, _2, _4 es la fuerza (drive strength) de la celda.
En el lab hacen la misma tabla con su semáforo (CW = 8, 16, 32): sus números son otros.
-->

---

<!-- layout: contenido -->
<!-- color: cian -->
# Yosys contra Design Compiler

| | Yosys + ABC | Design Compiler |
| --- | --- | --- |
| Licencia | open source | comercial (Synopsys) |
| Lee el SDC | no, en nuestro script | sí: optimiza para cumplirlo |
| FSM | recodifica (casi siempre one-hot) | respeta la del RTL |
| Reportes | `stat`: celdas y área | área, timing, potencia, QoR |
| Equivalencia | eqy / sby | Formality (con su archivo SVF) |

- Mismo RTL, misma `.lib`: **números parecidos, no idénticos**
- Lo que importa en ambos: el netlist **hace lo mismo** que el RTL

<!-- notas:
Design Compiler con compile_ultra hace síntesis guiada por timing (timing-driven): escoge celdas y estructuras
para cumplir el SDC y reporta slack. Yosys con ABC mapea buscando área/retardo sin restricciones en nuestro
script. LibreLane usa Yosys con un objetivo de retardo sacado del periodo.
El SVF es la bitácora de lo que hizo DC (por ejemplo, si recodificó una FSM): Formality lo lee para comparar.
-->

---

<!-- layout: contenido -->
<!-- color: amarillo -->
# ¿El netlist hace lo mismo? · Simulación gate-level

- El **mismo testbench**, ahora con el netlist y los **modelos Verilog** de las celdas
- `primitives.v` + `sky130_fd_sc_hd.v` con `-DFUNCTIONAL -DUNIT_DELAY=#1`
- `FUNCTIONAL`: solo la función · `UNIT_DELAY`: 1 ns por celda
- El netlist **no tiene parámetros**: el TB ya no puede pasar `#(...)`
- Las **X** se propagan distinto: una entrada sin conectar que en RTL "pasa de suerte" en el netlist sale en **x**

> La GLS prueba los casos que tu TB visita, ni uno más

<!-- notas:
En la industria la GLS se hace con retardos reales (SDF, después de PnR) para ver problemas de timing y de
reset; aquí es funcional. Lo de las X: en RTL, un if con una condición x toma la rama else y el diseño parece
funcionar; las celdas del netlist propagan la x hasta las salidas. Por eso la GLS es más pesimista y más
parecida al silicio. En el lab, make gls compara las luces del RTL y del netlist ciclo a ciclo.
-->

---

<!-- layout: diagrama -->
<!-- color: verde -->
# ¿El netlist hace lo mismo? · Equivalencia

![miter](diagramas/miter.mmd)

- La **Gelatina** del lab03, con **dos diseños** lado a lado
- Open source: **eqy** o un miter con **sby**
- Comercial: **Formality**, **Conformal**

<!-- notas:
Callback a la sesión 3: simular es probar casos (flan); formal es demostrar para todos los casos (gelatina).
Aquí la propiedad es "las salidas del RTL y del netlist son iguales". Detalle fino: si la síntesis recodificó la
FSM, la inducción simple no cierra (los dos diseños tienen estados que nunca se alcanzan); PDR/IC3 (abc pdr)
sí. Formality lo resuelve leyendo el SVF de Design Compiler.
En la imagen 2026.09 eqy no corre (le falta un plugin): en el lab el miter está armado a mano con sby, que es
lo que eqy hace por dentro.
-->

---

<!-- layout: codigo -->
<!-- color: rosa -->
# Hagamos un ejemplo…

```bash Open Source — Yosys + SKY130
cd slides/sesion4/ejemplos
make synth            # stat del contador (W=4)
make synth W=8        # más bits: más área
head -30 build/netlist_w4.v
```

```bash Open Source — Icarus + SymbiYosys
make sim              # TB con el RTL         -> PASS
make gls              # el mismo TB, netlist  -> PASS
make equiv            # RTL == netlist        -> PASS
make equiv-bug        # contador_bug.v        -> contraejemplo
```

- Como **Synthesis Engineer** escribes restricciones, corres la síntesis y entregas un netlist **equivalente** al RTL

<!-- notas:
Demo en vivo con el contador de churros (no con el semáforo, para no adelantar el lab). contador_bug.v avisa
la docena con el churro 11: su TB también pasa (solo revisa que la cuenta no pase de 11 y que haya docena),
pero la equivalencia contra el netlist bueno da contraejemplo. Buena pregunta para el grupo: ¿por qué el TB
no lo atrapó? (no revisa en qué churro llega la docena).
-->

---

<!-- layout: diagrama -->
<!-- color: cian -->
# El relevo: lo que sale de hoy

![relevo](diagramas/relevo_pnr.mmd)

> netlist + SDC son la entrada de la sesión 5 (Tres leches)

<!-- notas:
En PnR se agrega la vista física del PDK: el LEF (tamaño y pines de cada celda) y el tech LEF (capas). El
netlist del lab queda en labs/lab04-sintesis/build/semaforo_netlist.v (build/ no va en git: se regenera con
make netlist) y el SDC es el de su rama. Lo que hoy es una lista se vuelve geometría.
-->

---

<!-- layout: diagrama -->
<!-- color: morado -->
# El ciclo de hoy

![flujo](diagramas/flujo_lab04.mmd)

> Hoy no se rompe nada: tu RTL se sintetiza tal como quedó en el lab02

<!-- notas:
La práctica completa está en labs/lab04-sintesis/README.md. Primero git pull upstream main desde su rama.
Morado = juntos (1, 2.1 y 4); rosa = tú solo (2.2 y 3); gris = opcional. La tabla de la parte 3 se revisa
re-sintetizando cada renglón con su RTL: no se puede copiar la de otro.
-->

---

<!-- layout: cierre -->
## ¡A sacar polvorones del molde!
# Práctica de hoy

- `make synth` y leer el `stat`
- `make netlist`: encontrar los flip-flops y a qué registro pertenecen
- Tabla de área para `CW` = 8, 16 y 32 y para los corners ss y ff
- `make gls`: el mismo TB sobre el netlist, con luces iguales
- Opcional: `make equiv` y su contraejemplo
- Próxima sesión: **Tres leches**, place & route

<!-- notas:
Avisos: FF = todas las celdas que empiezan con df; el área con 2 decimales; las ediciones a mano no vienen en
los bloques de comandos. Si make check dice que su RTL no tiene ped_req, no pueden seguir: terminen el lab02.
-->
