# Lab 05 · Place & Route (Tres leches)

Al salir, llevaste **tu** netlist del lab04 a un **layout con DRC limpio**, viste cada etapa del
place & route en la GUI y sabes qué hace cada una. Lo hiciste dos veces: **a mano**, etapa por
etapa con OpenROAD (parte A), y **con un flujo automático**, LibreLane (parte B). Lo que sale de
aquí (DEF, GDS, SPEF y los reportes de LibreLane) es la entrada de la sesión 6 (STA y signoff).

| Parte | Tiempo | Qué haces | Cómo sabes que quedó |
| --- | --- | --- | --- |
| Arranque | 5 min | Traer el lab y revisar que el netlist del lab04 esté | `make check` |
| A.1 · Floorplan | 5 min | Die, core, filas y pines | `make floorplan` |
| A.2 · PDN | 5 min | La malla de power: rails, anillo y stripes | `make pdn` |
| A.3 · Placement | 5 min | Tapcells, placement global y detallado | `make place` |
| A.4 · CTS | 5 min | El árbol de reloj y el hold | `make cts` |
| A.5 · Routing y salidas | 5 min | Cables de verdad, DRC, SPEF y GDS | `make route` → `make gds` |
| A.6 · Experimento | 10 min | Utilización 35 % → 60 % → 85 %, en parejas | `make tabla` → 4/4 |
| B · LibreLane | 20 min | El mismo semáforo con un flujo automático | `make comparacion` |
| Cerrar | en casa | Capturas, commit, push y revisión | `make entrega` |

Las partes marcadas **[Juntos]** se hacen al mismo tiempo que el instructor en el proyector;
las marcadas **[Tú solo]** las resuelves por tu cuenta (el instructor pasa a ayudar).

**Entregable:** en tu rama `alumno/<tu-nombre>`, el GDS hecho a mano y el de LibreLane (los dos
se regeneran: el revisor vuelve a correr la parte A con tu netlist), una captura por etapa y la
tabla de utilización contra resultado, más `respuestas.txt` y la comparación A contra B.

**Los archivos que vas a editar** (todos son nuevos de este lab):

| Archivo (desde esta carpeta) | Qué le haces |
| --- | --- |
| `respuestas.txt` | Contestar 5 preguntas (parte A) |
| `entrega/tabla_utilizacion.md` | Llenar la tabla del experimento y escribir qué se rompió primero (A.6) |
| `librelane/config.json` | Llenar los 5 `TODO` de la configuración de LibreLane (parte B) |
| `entrega/comparacion.md` | Comparar tu parte A contra tu parte B (parte B) |

Dos archivos los **genera** un comando y tú solo les haces commit: `entrega/capturas/*.png`
(`make capturas`) y `entrega/librelane_metrics.json` (`make librelane`).

**No se tocan** (`make entrega` revisa que estén igual que en el curso): los scripts de
`pnr/`. Tu RTL y tu SDC tampoco cambian: el netlist sale del lab04 tal como quedó.

---

## Antes de empezar · [Juntos]

En Docker Desktop, *Containers* → ▶ en `TallerRTL2GDS` (**no** vuelvas a dar Run a la imagen) →
`http://localhost:8080`. En una terminal del escritorio, trae el lab nuevo **desde tu rama**:

```bash
cd /foss/designs/curso-rtl-gds-sky130
git switch alumno/<tu-nombre>
git fetch upstream
git pull upstream main          # si abre un editor con un mensaje de "Merge", guarda y cierra
cd labs/lab05-pnr
make check
make netlist
make help
```

`make check` debe mostrar OpenROAD, Magic, KLayout, LibreLane y Yosys en OK, las vistas del PDK
que usa el place & route, tu RTL con `ped_req`, tu SDC con su `set_input_delay` y tu rama
`alumno/...`. `make netlist` usa el netlist del lab04 (`../lab04-sintesis/build/semaforo_netlist.v`);
si no existe, o si tu RTL es más nuevo, lo vuelve a generar con `make netlist` del lab04.

**Qué entra al place & route:**

| Entrada | Archivo | Qué le dice a la herramienta |
| --- | --- | --- |
| Netlist | `../lab04-sintesis/build/semaforo_netlist.v` | Qué celdas hay y cómo se conectan |
| `.lib` | `sky130_fd_sc_hd__tt_025C_1v80.lib` | Cuánto tarda cada celda |
| LEF de celdas | `sky130_fd_sc_hd.lef` | El tamaño de cada celda y dónde están sus pines |
| Tech LEF | `sky130_fd_sc_hd__nom.tlef` | Las capas de metal, sus pistas y sus vías |
| SDC | `../../common/sdc/semaforo.sdc` | El reloj de 20 ns y los retardos de E/S |

---

## Parte A · OpenROAD por etapas

Cada etapa es un script de `pnr/` que **abre el `.odb` de la etapa anterior**, hace su trabajo y
guarda el suyo en `build/u35/` (`u35` = utilización de 35 %). El `.odb` es la base de datos de
OpenROAD: la geometría completa del diseño hasta esa etapa. Así puedes abrir cualquier etapa en
la GUI y ver qué cambió.

```text
netlist → 1_floorplan.odb → 2_pdn.odb → 3_place.odb → 4_cts.odb → 5_route.odb → DEF, SPEF → GDS
```

Cada `make <etapa>` imprime el comando real y los números que importan (renglones con `·`); el
log completo queda en `build/u35/<etapa>.log`. Si corres una etapa sin haber corrido las de antes,
corre las que falten. Para ver una etapa en la GUI:

```bash
make gui ETAPA=1_floorplan
```

En la GUI: a la izquierda está el panel **Display Control** (capas, redes, instancias y mapas de
calor: palomea o quita lo que quieras ver), la rueda del ratón hace zoom y un clic sobre algo te
dice qué es. **Cierra la ventana** para regresar a la terminal.

### A.1 · Floorplan: el terreno (5 min) · [Juntos]

```bash
make floorplan
make gui ETAPA=1_floorplan
```

`initialize_floorplan -utilization 35` calcula un **core** cuyo 35 % lo ocupan las celdas del
netlist, le deja 8 µm de margen hasta el borde del **die** y lo llena de **filas** de sitios
`unithd` (0.46 × 2.72 µm: todas las celdas miden 2.72 µm de alto, ¿te acuerdas del lab01?). Al
final pone los **pines** de E/S en el borde.

En la GUI: palomea **Rows** en Display Control para ver las filas. ¿Dónde quedaron los pines?
Contesta **R1** en `respuestas.txt` (gedit) con lo que imprimió `make floorplan`.

### A.2 · PDN: la primera leche, power (5 min) · [Juntos]

```bash
make pdn
make gui ETAPA=2_pdn
```

`pdngen` construye la malla de alimentación:

| Pieza | Capa | Para qué |
| --- | --- | --- |
| Rails | met1, en cada borde de fila | Ahí tocan los pines VPWR y VGND de **todas** las celdas |
| Anillo | met4 y met5, alrededor del core | Lleva VDD y VSS alrededor del bloque |
| Stripes | met4 vertical, met5 horizontal | Bajan la corriente del anillo a los rails, cada 20 µm |
| Vías | met1 ↔ met4 ↔ met5 | Conectan las capas donde se cruzan |

En la GUI, en Display Control → **Nets**, quita y pon **Power** y **Ground**. ¿Por qué la malla
tiene tantas tiras y no un solo cable? Piensa en la caída de voltaje (IR drop).

### A.3 · Placement: las casas (5 min) · [Tú solo]

```bash
make place
make gui ETAPA=3_place
```

Primero las **celdas físicas**: una **tapcell** cada 14 µm en cada fila (amarra el pozo N y el
sustrato a VDD y VSS para evitar latch-up) y un **endcap** al final de cada fila. Luego el
**placement global** (reparte las celdas buscando cables cortos sin amontonarlas), **resizing**
(cambia tamaños de celdas o agrega buffers si una red lo necesita) y el **placement detallado**
(legaliza: cada celda en un sitio de una fila, sin encimarse).

En la GUI: Display Control → **Heat Maps** → **Placement Density**. ¿Dónde están más apretadas
las celdas? Contesta **R2**.

### A.4 · CTS: la segunda leche, el reloj (5 min) · [Tú solo]

```bash
make cts
make gui ETAPA=4_cts
```

Hasta aquí el reloj era **ideal**: llegaba a los 11 flip-flops en el mismo instante.
`clock_tree_synthesis` construye un árbol de buffers para que el flanco llegue parejo, y a partir
de aquí el reloj es **real** (`set_propagated_clock`): cada flip-flop lo recibe con una latencia
distinta, y esa diferencia es el **skew**. Después `repair_timing -hold` agrega buffers de retardo
si alguna ruta quedó demasiado rápida.

Compara el hold que imprime antes y después del árbol. En la GUI: menú **Windows** → **Clock Tree
Viewer**. Contesta **R3** y **R4**.

### A.5 · Routing y salidas: la tercera leche, las señales (5 min) · [Tú solo]

```bash
make route
make gui ETAPA=5_route
```

El **routing global** divide el core en celdas de una cuadrícula (GCells) y decide por qué región
y en qué capa va cada red; reporta qué tan llenas quedan las pistas (congestión). El **routing
detallado** pone el metal de verdad en las pistas, con sus vías, y repite pasadas hasta que no
quedan **violaciones de DRC**. Al final se revisan las **antenas** y los huecos de las filas se
rellenan con **decaps** y **fill**.

Fíjate en las pasadas del routing detallado: `Number of violations = ...` debe terminar en 0.

```bash
make salidas
make gds
make klayout
```

`make salidas` extrae los **parásitos reales** del layout con OpenRCX (`build/u35/semaforo.spef`,
el que usa la sesión 6), vuelve a medir el timing con ellos y escribe el DEF y el netlist ruteado.
`make gds` le pide a Magic que funda el DEF con la geometría real de cada celda
(`build/u35/semaforo.gds`) y corre el DRC de Magic sobre el GDS: debe dar 0. `make klayout` lo
abre con los colores de SKY130.

> Hasta el placement, el timing era una **estimación** (cables imaginarios). Desde el routing hay
> metal de verdad, con resistencia y capacitancia: por eso la sesión 6 firma el timing con el SPEF.

### A.6 · Experimento en parejas: utilización 35 % → 60 % → 85 % (10 min) · [Tú solo]

¿Qué pasa si aprietas el core? Corre el flujo con otras utilizaciones (cada una en su carpeta,
`build/u60/`, `build/u85/`):

```bash
make util UTIL=60
make util UTIL=85
```

Abre la tabla y llena los tres renglones (el de 35 % es tu corrida de A.1 a A.5). Si una corrida
**se rompe**, escribe en su renglón la etapa donde se rompió. Mira lo que pasó en la GUI
(`make gui ETAPA=3_place UTIL=60`) y escribe, bajo **Qué se rompió primero**, 2 o 3 renglones con
tus palabras.

```bash
gedit entrega/tabla_utilizacion.md &
make tabla
```

`make tabla` **vuelve a correr cada utilización con tu netlist** y compara. Luego contesta **R5**
y revisa todo:

```bash
make respuestas
```

> `UTIL=60`, sin espacios. Cuando termines, regresa a la corrida de 35 %: las demás partes y la
> entrega usan `build/u35/`.

---

## Parte B · LibreLane: el mismo semáforo, en automático (20 min) · [Juntos]

Lo que hiciste en la parte A con 6 scripts, LibreLane lo hace con un archivo de configuración y
un comando: unas 80 etapas, de la síntesis hasta el DRC y el LVS de signoff (el flujo *Classic*).
Es el equivalente abierto de un flujo comercial con IC Compiler II.

### B.1 · La configuración

Abre `librelane/config.json` y cambia los 5 `TODO`:

```bash
gedit librelane/config.json &
```

```json
  "DESIGN_NAME": "semaforo",
  "VERILOG_FILES": ["dir::../../../common/rtl/semaphore/rtl/semaphore.v"],
  "CLOCK_PORT": "clk",
  "CLOCK_PERIOD": 20,
  "FP_CORE_UTIL": 35,
```

- `dir::` quiere decir "relativo a la carpeta donde está este `config.json`" (`librelane/`): por
  eso son **tres** `../` para llegar a la raíz del repo.
- Los números van **sin comillas**. La última línea antes de `}` no lleva coma.
- LibreLane **sintetiza otra vez** desde tu RTL, con su propio script de Yosys: no usa el netlist
  del lab04.
- El resto ya viene puesto: el SDC del curso (el mismo de la parte A y de la sesión 6) y una malla
  de power más fina que la de omisión, porque el semáforo es muy chico.

### B.2 · Correrlo

```bash
make librelane
```

Tarda unos minutos. El avance sale en la terminal (`Classic - Stage NN - ...`). El aviso de
`Lint warnings found` viene de los modelos de las celdas del PDK: se ignora. Al terminar, `make
librelane` copia los números principales a `entrega/librelane_metrics.json`. Todo el run queda en
`librelane/runs/lab05/` (no va a git: la sesión 6 lo lee en tu contenedor).

Mientras corre, explora qué va dejando:

```bash
ls librelane/runs/lab05/
```

Cada carpeta numerada es una etapa (`...-openroad-floorplan`, `...-openroad-globalplacement`,
`...-openroad-cts`, `...-magic-drc`, `...-netgen-lvs`...); `final/` tiene las vistas finales (GDS,
DEF, SPEF por corner, netlist) y `final/metrics.json` todos los números.

### B.3 · El GDS de LibreLane y la comparación

```bash
make klayout GDS=librelane
gedit entrega/comparacion.md &
make comparacion
```

Llena los dos renglones (A con lo que imprimieron `make salidas` y `make route`; B con
`entrega/librelane_metrics.json`) y escribe, bajo **Qué cambia**, por qué no salen los mismos
números si es el mismo RTL y el mismo PDK.

---

## Cerrar · en casa · [Tú solo]

```bash
make capturas
git add respuestas.txt entrega librelane/config.json
git commit -m "Lab05: place and route a mano y con LibreLane"
git push
make entrega
```

`make capturas` deja una imagen de cada etapa de tu corrida al 35 % en `entrega/capturas/` (sin
abrir ventanas): ábrelas con `firefox entrega/capturas/*.png &` (una pestaña por imagen; el aviso `Sandbox ... EPERM` se ignora).

`make entrega` vuelve a correr la parte A completa con tu netlist (en `build/revision/`) y revisa:
las 6 etapas, DRC del routing y de Magic en 0, timing con parásitos reales sin violaciones, tus
respuestas, tu tabla (recalculada), tu `config.json`, tu comparación (A recalculada; B contra tu
`librelane_metrics.json`, con DRC y LVS de LibreLane en 0), las capturas y git. Tarda un par de
minutos: el place & route es más lento que la síntesis.

## Errores comunes

| Síntoma | Qué hacer |
| --- | --- |
| `[MAL] tu RTL tiene ped_req` o `tu SDC tiene el set_input_delay` | Estás en otra rama o no terminaste el lab02: `git switch alumno/<tu-nombre>` |
| `make netlist` falla | `cd ../lab04-sintesis && make netlist` y lee el error |
| `make: *** empty variable name` | Sin espacios: `UTIL=60`, `ETAPA=3_place` |
| `ETAPA no existe` | Usa `1_floorplan`, `2_pdn`, `3_place`, `4_cts` o `5_route` (o `floorplan`, `place`...) |
| La GUI no regresa a la terminal | Cierra la ventana de OpenROAD |
| `make librelane`: `config.json no es JSON válido` | Revisa comas y comillas; la última línea antes de `}` no lleva coma |
| `make librelane`: `CLOCK_PERIOD = '20'` en MAL | El número va sin comillas: `20` |
| `make klayout`: no se ven bien las capas, o carga librerías `sg13g2` | Tu terminal quedó con el PDK de IHP: `make klayout` ya pone el entorno de sky130; si abres KLayout a mano, antes `sak-pdk sky130A` |
| KLayout imprime `ERROR: no PDK info found for tech sky130A[1]` | Lo imprimen las macros de sky130 de KLayout; el GDS se ve bien: se ignora |
| `make comparacion`: no cuadra B | Copia los números de `entrega/librelane_metrics.json` del run más nuevo |
| `make entrega`: `librelane_metrics.json con commit` en MAL | `git add entrega/librelane_metrics.json` y commit |

## Origen

Basado en `galletas-y-postres-chips`: `flows/opensource/07-pnr` (`pnr.tcl`, `run_pnr.sh`,
`def2gds.tcl`), dividido por etapas y con la PDN que la demo del evento omitía. Los valores de RC
por capa y de pistas son los de la plataforma `sky130hd` de OpenROAD-flow-scripts.
