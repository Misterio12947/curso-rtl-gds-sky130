---
titulo: Sesión 5 · Place & Route
autor: Cesar Otamendi
autor_corto: C. Otamendi
color: morado
---

<!-- layout: portada -->
## Delicioso como el pastel de 3 leches…
# Sesión 5 · Place & Route

![portada](img/portada_pnr.png)

<!-- notas:
"Place and Route, un urbanismo del silicio". Hoy la lista de celdas de la sesión 4 se vuelve geometría:
celdas colocadas en filas y cables de metal de verdad. Teoría en bloques: entradas y salidas (5), floorplan
(10), PDN (10), celdas físicas (5), placement (10), CTS (10), routing y salidas (10). La práctica es el
lab05: parte A, OpenROAD etapa por etapa; parte B, LibreLane.
-->

---

<!-- layout: contenido -->
<!-- color: morado -->
# ¿Qué te llevas hoy?

- Qué **entra** y qué **sale** del place & route: netlist, LEF, tech LEF, `.lib`, SDC → DEF, SPEF, GDS
- Las **etapas**: floorplan, PDN, placement, CTS y routing, y qué hace cada una
- Las **tres leches**: power, reloj y señales compitiendo por el mismo espacio
- Por qué aquí aparecen los **cables reales** y el timing deja de ser una estimación
- Un layout con **DRC limpio**, hecho a mano y con un flujo automático (LibreLane)

> Entregable: el GDS a mano y el de LibreLane, una captura por etapa y la tabla de utilización

![pastel](img/pastel_tres_leches.png)

<!-- notas:
Recordar dónde estamos: el netlist del lab04 (44 celdas) y el SDC del lab02 son la entrada. Lo que sale hoy
(DEF, SPEF, netlist ruteado y el run de LibreLane) es la entrada de la sesión 6: no borren build/ ni
librelane/runs/ de su contenedor.
-->

---

<!-- layout: diagrama -->
<!-- color: cian -->
# ¿Dónde estamos en el flujo?

![flujo](diagramas/pnr_en_flujo.mmd)

> La síntesis dijo **qué** celdas; el place & route dice **dónde van** y **cómo se conectan**

<!-- notas:
El PnR toma una lista (el netlist) y la vuelve un plano físico fabricable. Es el paso donde más se nota que
el chip es un objeto: área, distancias, capas de metal. El SDC que entró en síntesis viaja aquí sin cambios.
-->

---

<!-- layout: diagrama -->
<!-- color: amarillo -->
# Entradas y salidas

![entradas](diagramas/entradas_salidas.mmd)

> El `.odb` es la base de datos de OpenROAD: la geometría completa hasta cada etapa

<!-- notas:
Tres entradas son del diseño (netlist, SDC) y tres son vistas del PDK (las del lab01): el .lib dice cuánto
tarda cada celda, el LEF de celdas su tamaño y dónde están sus pines, y el tech LEF las capas de metal, sus
pistas y sus vías. OpenROAD no escribe GDS: escribe DEF, y Magic lo funde con la geometría real de cada
celda (el GDS de la librería). El SPEF son los parásitos extraídos del layout: lo usa la sesión 6.
-->

---

<!-- layout: contenido -->
<!-- color: verde -->
# Las vistas LEF: lo que el PnR ve de cada celda

| Vista | Qué trae | Ejemplo en sky130 |
| --- | --- | --- |
| **LEF de celdas** | La caja de cada celda, sus pines y obstrucciones (sin transistores) | `nand2_1`: 1.38 × 2.72 µm, pines A, B, Y, VPWR, VGND |
| **tech LEF** | Capas de routing, dirección, pitch, ancho mínimo, vías | met1 horizontal, pitch 0.34 µm; met2 vertical, 0.46 µm |
| **GDS de celdas** | Todos los polígonos de verdad (difusión, poly, contactos) | Lo usa Magic al final, no el PnR |

> El PnR trabaja con **cajas y pines**: no necesita ver los transistores

<!-- notas:
Callback al lab01: el nand2_1 de 3.7536 µm² (1.38 × 2.72) que sacaron del LEF. El PnR es como un urbanista
que acomoda casas por su huella y sus puertas, sin entrar a ver cómo están por dentro. El tech LEF es el
reglamento de construcción: qué capas hay, hacia dónde corre cada una y qué tan juntas pueden ir las pistas.
-->

---

<!-- layout: diagrama -->
<!-- color: 1F6FE0 -->
# Las etapas del place & route

![etapas](diagramas/etapas_pnr.mmd)

> Primero el terreno, luego la luz, luego las casas, que el reloj llegue parejo y al final las calles

<!-- notas:
Entre etapa y etapa la herramienta optimiza: mueve celdas y cambia tamaños para seguir cumpliendo el reloj
mientras todo cabe y se puede cablear.
En el lab cada etapa es un script y guarda su .odb: pueden abrir cualquier etapa en la GUI y ver qué cambió.
En ParteDigital el PDN venía dentro del floorplan; aquí lo separamos porque la demo del evento no lo hacía y
es una de las partes que más pesa en un chip real.
-->

---

<!-- layout: contenido -->
<!-- color: cian -->
# Las tres leches…

- **Power** · la malla de alimentación (PDN) que le da corriente a todo
- **Clock** · el árbol de reloj (CTS): que el tic llegue parejo a cada flip-flop
- **Signal** · las rutas de datos que conectan las compuertas

> Las tres atraviesan el mismo espacio y compiten por lugar: si no caben o se estorban, hay **congestión**

<!-- notas:
El tres leches es un pastel empapado de tres cosas que lo atraviesan. En el chip: power, reloj y señal. Las
tres usan las mismas capas de metal. Por eso el orden importa: power primero (es lo más grueso y no se mueve),
reloj después (es lo más sensible) y señales al final (se acomodan en lo que queda).
-->

---

<!-- layout: seccion -->
<!-- color: negro -->
## Delicioso como el pastel de 3 leches…
# Floorplan: el terreno

> Cuánto mide el chip y dónde va cada cosa, antes de colocar una sola celda

<!-- notas:
Bloque de floorplan, 10 minutos.
-->

---

<!-- layout: contenido -->
<!-- color: 1F6FE0 -->
# Die, core y utilización

- **Die**: el rectángulo completo del bloque
- **Core**: la zona donde caben las celdas; entre core y die quedan el **anillo** de power y los **pines**
- **Utilización** = área de las celdas / área del core
  - Baja: sobra espacio para rutear, pero el chip es más grande (más caro)
  - Alta: chip chico, pero celdas apretadas y cables difíciles
- **Aspect ratio**: alto / ancho del core (1 = cuadrado)

> En el ejemplo de churros: 40 % de utilización → core de 28 × 27 µm con **10 filas**

![floorplan](img/churros_1_floorplan.png)

<!-- notas:
La imagen es el contador de churros de la sesión 4 (W = 8, 27 celdas) al 40 %: cada franja horizontal es una
fila; la rejilla vertical son los sitios. Los pines (abajo) son la única conexión con el exterior.
Ojo: la utilización del floorplan solo cuenta las celdas del netlist. No adelanten qué pasa al subirla: es el
experimento A.6 del lab (y la R5).
-->

---

<!-- layout: contenido -->
<!-- color: 1F6FE0 -->
# Filas, sitios y pines

- Las celdas estándar miden lo mismo de **alto**: 2.72 µm en `sky130_fd_sc_hd`
- El core se llena de **filas**; cada fila es una cadena de **sitios** `unithd` de 0.46 × 2.72 µm
- Una celda ocupa un número entero de sitios (`nand2_1` = 3, `dfrtp_1` = 20)
- Filas vecinas van **volteadas**: comparten el riel de VDD o de VSS
- **Pines de IO** en el borde del die, en met2 y met3
- **Macros** (una SRAM, un bloque analógico) se colocan a mano en el floorplan, antes que las celdas

> El floorplan decide el terreno; un mal floorplan no lo arregla ninguna etapa posterior

<!-- notas:
Callback al lab01: todas las celdas miden 2.72 µm de alto y por eso caben en filas. Lo de las filas volteadas
explica por qué los rieles se comparten. Las macros: mencionar la SRAM de 1 KB con OpenRAM como ejemplo de
hard macro (no la vemos en el curso). En el lab los pines quedan todos de un lado: buena pregunta para el
grupo (no hay placement todavía cuando se colocan).
-->

---

<!-- layout: seccion -->
<!-- color: E00000 -->
## La primera leche
# PDN: power

> Que cada celda reciba su VDD y su VSS sin que el voltaje se caiga en el camino

<!-- notas:
Bloque de PDN, 10 minutos. La demo del evento (galletas-y-postres) lo omitía; aquí sí se construye.
-->

---

<!-- layout: contenido -->
<!-- color: E00000 -->
# La malla de alimentación

| Pieza | Capa | Para qué |
| --- | --- | --- |
| **Rails** | met1, en el borde de cada fila | Ahí tocan VPWR y VGND de todas las celdas |
| **Anillo** | met4 y met5, alrededor del core | Lleva VDD y VSS alrededor del bloque |
| **Stripes** | met4 vertical, met5 horizontal | Bajan la corriente del anillo a los rails |
| **Vías** | met1 ↔ met4 ↔ met5 | Conectan las capas donde se cruzan |

> `pdngen` arma todo a partir de unas cuantas reglas: capa, ancho, pitch y offset

![pdn](img/churros_2_pdn.png)

<!-- notas:
En la imagen: el anillo doble (uno para VDD y otro para VSS) en met4 rojo-vino y met5 azul claro, los stripes
cruzando el core y las líneas rojas finas de met1 sobre cada fila. Las metales de arriba son más gruesas y
tienen menos resistencia: por eso la potencia viaja arriba y solo baja al final.
-->

---

<!-- layout: contenido -->
<!-- color: E00000 -->
# ¿Por qué una malla? IR drop

- Cada cable tiene resistencia: si pasa corriente, **cae voltaje** (V = I · R)
- Una celda lejos de la fuente recibe **menos de 1.8 V**: se vuelve más lenta
- Una malla da **muchos caminos en paralelo**: menos resistencia, caída pareja
- Más stripes = menos IR drop, pero **menos pistas** para las señales
- Electromigración: demasiada corriente por un cable delgado lo **desgasta** con los años

> Diseñar la PDN es negociar: voltaje parejo contra espacio para rutear

<!-- notas:
En un chip grande el IR drop se analiza con herramientas de signoff (Voltus, RedHawk, PrimePower). En el
semáforo es despreciable, pero la malla se construye igual: es el mismo flujo. La relación con el timing: el
.lib supone 1.8 V en tt; si a una celda le llegan 1.7 V, tarda más de lo que dice la tabla.
-->

---

<!-- layout: contenido -->
<!-- color: verde -->
# Celdas físicas: sin lógica, pero indispensables

| Celda | En sky130 | Para qué |
| --- | --- | --- |
| **Tapcell** | `tapvpwrvgnd_1`, cada 14 µm | Amarra el pozo N y el sustrato a VDD/VSS: evita **latch-up** |
| **Endcap** | `decap_3` al final de cada fila | Cierra la fila y protege los bordes |
| **Decap** | `decap_3` … `decap_12` | Capacitor entre VDD y VSS: un depósito de carga contra el ruido |
| **Fill** | `fill_1`, `fill_2` | Rellena los huecos para que las capas queden continuas |

> No vienen en el netlist: las agrega el PnR (tapcells y endcaps antes del placement; decap y fill al final)

<!-- notas:
Latch-up: un tiristor parásito entre el NMOS y el PMOS que, si se dispara, cortocircuita VDD con VSS. Las
tapcells mantienen el pozo y el sustrato bien polarizados. ⚠️ No conecten estas celdas con lo que pasa al
subir la utilización: es la R5 del lab (lo descubren en el experimento A.6).
-->

---

<!-- layout: seccion -->
<!-- color: negro -->
## Delicioso como el pastel de 3 leches…
# Placement: las casas

> Dónde vive cada celda: cerca de sus vecinas, sin amontonarse

<!-- notas:
Bloque de placement, 10 minutos.
-->

---

<!-- layout: diagrama -->
<!-- color: amarillo -->
# Placement en cuatro pasos

![placement](diagramas/placement.mmd)

> El global minimiza el largo de los cables (HPWL) cuidando la densidad de cada zona

<!-- notas:
Legalización y detallado: sitios enteros, sin encimarse, con ajustes finos entre vecinas.
El placement global piensa las celdas como cargas que se atraen (cada red quiere ser corta) y se repelen
(no pueden ocupar el mismo lugar): por eso se le pide una densidad objetivo. HPWL = half-perimeter wire
length, la estimación clásica del largo de una red. La legalización es "aterrizar" el resultado en la
rejilla de sitios.
-->

---

<!-- layout: contenido -->
<!-- color: amarillo -->
# Placement guiado por el timing

- Con las celdas colocadas ya se puede **estimar** el cable de cada red
- **Resizing**: cambia una celda por una más fuerte (`_1` → `_2`, `_4`) si maneja mucha carga
- **Buffering**: parte una red larga con buffers
- **Timing-driven**: acerca las celdas de las rutas críticas
- El mapa de **densidad** dice dónde quedaron más apretadas

> Hasta aquí los cables son **estimados**: el timing todavía no es el definitivo

![placement](img/churros_3_place.png)

<!-- notas:
La imagen es el heatmap de densidad del placement de los churros (Heat Maps → Placement Density en la GUI):
rojo = zona apretada, azul = vacía. En el lab, repair_design corre después del placement global con
parásitos estimados.
-->

---

<!-- layout: seccion -->
<!-- color: verde -->
## La segunda leche
# CTS: el reloj

> Que el tic llegue a cada flip-flop casi al mismo tiempo

<!-- notas:
Bloque de CTS, 10 minutos.
-->

---

<!-- layout: diagrama -->
<!-- color: verde -->
# El árbol de reloj

![arbol](diagramas/arbol_reloj.mmd)

- **Latencia** (insertion delay): cuánto tarda el reloj del pin a un flip-flop
- **Skew**: la diferencia de latencia entre dos flip-flops (t₂ − t₁)

<!-- notas:
Un solo cable de reloj a todos los FF tendría una carga enorme y un flanco lento. CTS construye un árbol de
buffers equilibrado: a cada rama la misma latencia. El skew nunca es cero, pero se mantiene chico. En la GUI:
Windows → Clock Tree Viewer dibuja el árbol con las latencias.
-->

---

<!-- layout: contenido -->
<!-- color: verde -->
# Reloj ideal contra reloj real

- Antes de CTS el reloj es **ideal**: llega a todos los flip-flops en el mismo instante
- Después de CTS es **real** (`set_propagated_clock`): cada flip-flop lo recibe con su latencia
- **Setup**: el dato debe llegar **antes** del siguiente flanco de captura
- **Hold**: el dato **no** debe cambiar demasiado pronto después del flanco
- Con skew, un flip-flop puede capturar **tarde**: una ruta muy corta puede pisar el dato
- Por eso el hold se revisa y se arregla **después** de CTS: buffers de retardo en las rutas cortas

> Setup se arregla haciendo la lógica más rápida; hold, haciéndola más lenta

![cts](img/churros_4_cts.png)

<!-- notas:
La imagen: solo la red de reloj ya ruteada (verde) y los buffers de reloj del contador de churros. Esto es lo
que pide el temario ("por qué aquí aparecen los problemas de hold"); en el lab es la R4: pueden explicarlo,
pero no digan la letra. A 50 MHz al semáforo le sobra slack: el hold no les va a fallar, pero verán que el
número cambia antes y después del árbol. Las ecuaciones de setup y hold son de la sesión 6.
-->

---

<!-- layout: seccion -->
<!-- color: morado -->
## La tercera leche
# Routing: las calles

> Cables de metal de verdad, en sus pistas, con sus vías

<!-- notas:
Bloque de routing y salidas, 10 minutos.
-->

---

<!-- layout: diagrama -->
<!-- color: morado -->
# Routing global y detallado

![routing](diagramas/routing.mmd)

> El global planea y mide la congestión; el detallado pone el metal y repite pasadas hasta 0 violaciones

<!-- notas:
Global: reparte las redes en una cuadrícula de GCells y mide la congestión. Detallado: pone el metal en las
pistas del tech LEF y repite pasadas hasta 0 violaciones de DRC.
El global es el plan de la ciudad (qué avenida toma cada ruta); el detallado pone el asfalto carril por
carril. Overflow = más redes que pistas en una GCell: si el global no cierra, el detallado no tiene salvación.
En el log del lab verán "Number of violations = N" en cada pasada del detallado: tiene que terminar en 0.
-->

---

<!-- layout: contenido -->
<!-- color: morado -->
# DRC, antenas y congestión

- **DRC** (design rule check): anchos, separaciones y vías que exige la fábrica
- **Antena**: un cable largo conectado a una compuerta junta carga durante la fabricación y la puede romper
  - Se arregla subiendo de capa o con un diodo
- **Congestión**: zonas con más redes que pistas
  - Se mide en el routing global; el **heatmap** de la GUI la pinta
- Al final, los huecos de las filas se rellenan con **decap** y **fill**

> Un layout sin DRC limpio no se fabrica: el detallado no termina hasta llegar a 0

![congestion](img/churros_5_congestion.png)

<!-- notas:
La imagen: el heatmap de congestión del contador (Heat Maps → Routing Congestion). Los colores son relativos:
en un diseño así de chico usa muy pocas pistas aunque se vea rojo en el centro. El DRC de verdad (signoff) lo
corre Magic o KLayout sobre el GDS: en el lab, make gds da el DRC de Magic.
-->

---

<!-- layout: contenido -->
<!-- color: rosa -->
# Aquí aparecen los cables reales

- Hasta ahora el timing era **estimado** (cables imaginarios)
- El routing pone metal real → aparecen **R** y **C** (parásitos)
- Esos parásitos cambian el timing: un cable largo **tarda**
- **OpenRCX** extrae los parásitos del layout → **SPEF**
- Después del PnR el timing ya no se estima: se **firma** con el SPEF

> Ese es el relevo hacia la Cajeta (STA y signoff)

![parasitos](img/gato_parasitos.png)

<!-- notas:
El SPEF (Standard Parasitic Exchange Format) tiene la R y la C de cada red. En el lab, make salidas extrae
con las reglas de OpenRCX que trae el PDK (libs.tech/librelane) y vuelve a medir el timing: el slack baja un
poco respecto a lo estimado. En la sesión 6 lo leen con read_spef en OpenSTA.
-->

---

<!-- layout: diagrama -->
<!-- color: cian -->
# Del DEF al GDS, y el relevo

![relevo](diagramas/relevo_sta.mmd)

- **Magic** lee el DEF y le pone la geometría real de cada celda (el GDS de la librería) → **GDS**
- La sesión 6 firma el **timing** (STA con SPEF) y el **layout** (DRC, LVS, antenas)

<!-- notas:
OpenROAD no escribe GDS: escribe DEF con las celdas como cajas. Magic (o KLayout, como hace LibreLane)
reemplaza cada caja por sus polígonos. El netlist ruteado trae los buffers que agregó el PnR: es distinto al
de la sesión 4. El que lleva power (con VPWR/VGND) sirve para el LVS.
-->

---

<!-- layout: contenido -->
<!-- color: amarillo -->
# A mano contra automático

| | OpenROAD por etapas (parte A) | LibreLane Classic (parte B) | IC Compiler II (Synopsys) |
| --- | --- | --- | --- |
| Cómo se corre | 6 scripts Tcl, uno por etapa | un `config.json` y un comando | scripts Tcl con `place_opt`, `clock_opt`, `route_opt` |
| Síntesis | viene de la sesión 4 | la hace él (Yosys) | aparte (Design Compiler) |
| Etapas | las que escribes | ~80, de síntesis a signoff | las que escribes |
| Signoff | DRC de Magic | DRC Magic y KLayout, LVS, antenas, STA por corner | PrimeTime, IC Validator, StarRC |

> A mano entiendes cada etapa; el flujo automático la repite sin errores

<!-- notas:
LibreLane es el sucesor de OpenLane (el flujo de los shuttles de Efabless y de Tiny Tapeout). Por dentro usa
las mismas herramientas que la parte A: OpenROAD para el PnR, Magic y KLayout para el GDS y el DRC, Netgen
para el LVS. El equivalente comercial: IC Compiler II de Synopsys (o Innovus de Cadence), con PrimeTime para
el signoff de timing. No hay demo comercial en esta sesión.
-->

---

<!-- layout: codigo -->
<!-- color: amarillo -->
# Hagamos un ejemplo…

```bash Open Source — OpenROAD por etapas
cd slides/sesion5/ejemplos
make pnr              # síntesis + 6 etapas, un .odb por etapa
make gui ETAPA=2_pdn  # abrir una etapa en la GUI
make gds              # Magic: DEF -> GDS + DRC
make klayout          # el GDS con los colores de sky130
```

```bash Open Source — LibreLane
make librelane        # el mismo contador con config.json
make klayout-ll       # el GDS de LibreLane
```

- Como **PD Engineer** haces floorplan, placement, CTS y routing hasta cerrar el diseño físico

<!-- notas:
Demo con el contador de churros de la sesión 4 (W = 8), no con el semáforo, para no adelantar el lab.
make pnr tarda ~10 s; imprime filas, tapcells, el hold antes y después del árbol, el DRC del routing y el
timing con SPEF. make librelane tarda unos minutos: lánzalo al principio de la demo y regresa al final.
⚠️ El contador también agrega buffers de reloj: no digas el número en voz alta (la R3 del lab sale de su
corrida).
-->

---

<!-- layout: contenido -->
<!-- color: 1F6FE0 -->
# Así se ve cada etapa

- **Floorplan**: die, core y filas
- **PDN**: anillo, stripes y rails
- **Placement**: celdas en filas y su densidad
- **CTS**: la red de reloj y sus buffers
- **Routing**: todo el metal

> En el lab sacas una imagen por etapa con `make capturas` (es parte del entregable)

![route](img/churros_5_route.png)

<!-- notas:
La imagen: el contador de churros ruteado, sin la malla de power para que se vean las señales. Las celdas
FILLER_ son el relleno (decap y fill). En el lab, make capturas saca 6 imágenes de su propio layout sin
abrir la GUI.
-->

---

<!-- layout: diagrama -->
<!-- color: cian -->
# El ciclo de hoy

![flujo](diagramas/flujo_lab05.mmd)

> Hoy no se rompe nada a mano: el experimento de utilización corre en su propia carpeta

<!-- notas:
La práctica completa está en labs/lab05-pnr/README.md. Primero git pull upstream main desde su rama.
Morado = juntos (A.1-A.2 y la parte B); rosa = tú solo (A.3 a A.6). La tabla de utilización se revisa
volviendo a correr cada utilización con su netlist: no se puede copiar la de otro.
-->

---

<!-- layout: cierre -->
## ¡A hornear el tres leches!
# Práctica de hoy

- Parte A: `make floorplan` … `make route` y cada etapa en la GUI
- `make salidas` y `make gds`: SPEF, DEF y GDS con DRC en 0
- Experimento: utilización 35 → 60 → 85 % y tu tabla
- Parte B: `librelane/config.json` y `make librelane`
- Comparación A contra B y `make capturas`
- Próxima sesión: **Cajeta**, STA y signoff

<!-- notas:
Avisos: la GUI se cierra para regresar a la terminal; UTIL=60 sin espacios; la tabla se llena con el renglón
que imprime make util; en config.json los números van sin comillas. No borren build/u35 ni
librelane/runs/lab05: la sesión 6 los usa.
-->
