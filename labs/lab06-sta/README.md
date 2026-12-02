# Lab 06 · STA y signoff (Cajeta)

Al salir, sabes **leer una ruta crítica**, encontrar la **fmax** de tu diseño y decir si tu
**GDS está listo para fabricar**. Todo con lo que salió de tu lab05: el netlist ruteado, los
parásitos reales (SPEF) y el run de LibreLane. Es la última sesión: cerramos con el proyecto
final.

| Parte | Tiempo | Qué haces | Cómo sabes que quedó |
| --- | --- | --- | --- |
| Arranque | 5 min | Traer el lab y revisar que estén las salidas del lab05 | `make check` |
| 1 · Leer un reporte | 15 min | Startpoint, endpoint, arrival, required y slack; con y sin SPEF | `make respuestas` 3/6 |
| 2 · Romper el timing | 15 min | 20 → 10 → 2 → 1 ns, y el periodo mínimo (fmax) | renglón tt de la tabla |
| 3 · Multi-corner | 10 min | ss (setup) y ff (hold) | `make tabla` 4/4 |
| 4 · Signoff | 5 min | Los reportes de LibreLane: STA por corner, DRC, LVS y antenas | `make checklist` 9/9 |
| Cierre | 10 min | El proyecto final: menú, rúbrica y entrega | — |
| Cerrar | en casa | Commit, push y revisión | `make entrega` |

Las partes marcadas **[Juntos]** se hacen al mismo tiempo que el instructor en el proyector;
las marcadas **[Tú solo]** las resuelves por tu cuenta (el instructor pasa a ayudar).

**Entregable:** en tu rama `alumno/<tu-nombre>`, la tabla de fmax y slack por corner y la
checklist de signoff llena, más `respuestas.txt`. El revisor vuelve a correr el place & route
del lab05 con tu RTL y **recalcula** cada número con tu netlist y tu SPEF.

**Los archivos que vas a editar** (todos son nuevos de este lab):

| Archivo (desde esta carpeta) | Qué le haces |
| --- | --- |
| `respuestas.txt` | Contestar 6 preguntas (partes 1 a 3) |
| `entrega/tabla_corners.md` | Llenar slack, periodo mínimo y fmax de tt, ss y ff, y escribir qué observas |
| `entrega/checklist_signoff.md` | Llenar la checklist con los reportes de LibreLane y tu STA (parte 4) |

Un archivo lo **genera** un comando y tú solo le haces commit: `entrega/signoff_librelane.json`
(`make signoff`).

**No se tocan:** `sta/sta.tcl` (`make entrega` revisa que esté igual que en el curso) y **tu
SDC**: en la parte 2 el periodo se cambia con `PERIODO=` en una **copia**
(`build/sdc/semaforo_T10.sdc`), nunca en `../../common/sdc/semaforo.sdc`.

---

## Antes de empezar · [Juntos]

En Docker Desktop, *Containers* → ▶ en `TallerRTL2GDS` (**no** vuelvas a dar Run a la imagen) →
`http://localhost:8080`. En una terminal del escritorio, trae el lab nuevo **desde tu rama**:

```bash
cd /foss/designs/curso-rtl-gds-sky130
git switch alumno/<tu-nombre>
git fetch upstream
git pull upstream main          # si abre un editor con un mensaje de "Merge", guarda y cierra
cd labs/lab06-sta
make check
make entradas
make help
```

`make check` debe mostrar `sta` y `openroad` en OK, las tres `.lib` (tt, ss y ff), tu RTL con
`ped_req`, tu SDC a 20 ns, las **salidas del lab05** y el **run de LibreLane**. Si las salidas
del lab05 salen con `[ ?? ]` (las borraste o cambiaste tu RTL), `make entradas` vuelve a correr
el place & route del lab05 (~25 s). Si falta el run de LibreLane, lánzalo ya en **otra
terminal** (tarda ~5 min y lo necesitas hasta la parte 4):

```bash
cd /foss/designs/curso-rtl-gds-sky130/labs/lab05-pnr
make librelane
```

**Qué entra al STA** (las cuatro cosas de la slide "¿Qué necesita para firmar?"):

| Entrada | Archivo | De dónde viene |
| --- | --- | --- |
| Celdas y sus tiempos | `sky130_fd_sc_hd__tt_025C_1v80.lib` (o ss, ff) | El PDK (`scripts/env.sh`) |
| Netlist ruteado | `../lab05-pnr/build/u35/semaforo_pnr.v` | Lab05: trae los buffers de reloj del CTS |
| El plazo | una copia de `../../common/sdc/semaforo.sdc` | Tu SDC del lab02 |
| Los cables | `../lab05-pnr/build/u35/semaforo.spef` | Lab05: OpenRCX sobre el layout ruteado |

---

## Parte 1 · Leer un reporte · [Juntos] (15 min)

### 1.1 El primer STA de firma

```bash
make sta
```

`make sta` imprime el comando real (`sta ... sta/sta.tcl`), el peor slack de setup y de hold, la
ruta crítica y si **CUMPLE** o **VIOLA**. Los reportes completos quedan en `build/sta/tt_T20/`.
Abre el de setup:

```bash
gedit build/sta/tt_T20/setup.rpt &
```

Léelo de arriba abajo con el instructor:

| Lo que ves | Qué es |
| --- | --- |
| `Startpoint:` | Dónde **arranca** la ruta: un puerto de entrada (`ped_req`) o un flip-flop (`_52_`, *clocked by clk*) |
| `Endpoint:` | Dónde **termina**: el pin D de un flip-flop (`_47_/D`) o un puerto de salida (`red`) |
| `Path Type: max` | Es una revisión de **setup** (la señal no debe llegar tarde) |
| Bloque de arriba, hasta `data arrival time` | El **arrival**: el flanco que lanza el dato + la latencia del reloj + cada celda y cable del camino |
| Bloque de abajo, hasta `data required time` | El **required**: el siguiente flanco (20 ns) + la latencia del reloj de captura − el *setup* del flip-flop (o − el `output external delay` si termina en un puerto) |
| `slack (MET)` / `slack (VIOLATED)` | **required − arrival**: positivo cumple, negativo viola |
| Columnas `Cap`, `Slew`, `Delay`, `Time` | La carga que ve cada pin, qué tan lento sube la señal, cuánto tarda ese paso y la hora acumulada |
| Renglones con `(net)` | Los cables: ya traen la R y la C del SPEF |
| Renglones `clkbuf_...` | El reloj **real**: el flanco pasa por los buffers del árbol del CTS antes de llegar al flip-flop (no es ideal) |

Para saber qué registro es una instancia como `_47_`, busca su salida `Q` en el netlist:

```bash
grep -A6 " _47_ " ../lab05-pnr/build/u35/semaforo_pnr.v | grep "\.Q"
```

**Contesta R1, R2 y R3** en `respuestas.txt` (ábrelo con gedit, escribe y guarda) y revisa:

```bash
make respuestas
```

R1 a R3 en OK y R4 a R6 pendientes (son de las partes 2 y 3).

### 1.2 Sin parásitos contra con SPEF

```bash
make sta PARASITOS=no
```

Es el mismo STA **sin** leer el SPEF: los cables no cuestan nada. Compara el slack contra el de
1.1 y el renglón `(net)` de un mismo cable en `build/sta/tt_T20_sinspef/setup.rpt`. Con un
diseño tan chico la diferencia es pequeña, pero en un chip grande los cables pueden pesar más que
las celdas: por eso se **firma** con el SPEF y no con una estimación.

### 1.3 Hold y reloj real

Abre `build/sta/tt_T20/hold.rpt`: es `Path Type: min`, la señal no debe llegar **demasiado
pronto**, y el required ya no es el siguiente flanco sino el **mismo**. En
`build/sta/tt_T20/skew.rpt` ves el *skew* entre flip-flops que dejó el árbol de reloj del lab05.

---

## Parte 2 · Romper el timing · [Tú solo] (15 min)

### 2.0 Paso 0: tu SDC guardado

En esta parte bajas el reloj hasta que el diseño viole. Primero confirma que tu SDC está en un
commit y pide 20 ns:

```bash
make guardado
```

Debe terminar en `Listo`. Si dice que hay cambios sin commit, haz el commit que te indica.

### 2.1 Bajar el periodo

```bash
make sta PERIODO=10
make sta PERIODO=2
make sta PERIODO=1
```

Cada corrida escribe una **copia** de tu SDC con ese periodo (`build/sdc/semaforo_T10.sdc`, …).
La copia también pone el I/O delay en el 20 % del periodo, como dice el comentario del SDC
(`set IO_DELAY 4.0 ;# 20 % del periodo`): a 2 ns, las entradas y salidas tienen 0.4 ns. Compara
la copia contra tu SDC:

```bash
diff ../../common/sdc/semaforo.sdc build/sdc/semaforo_T2.sdc
```

Fíjate en tres cosas:

1. ¿En qué periodo el setup se vuelve **negativo** (VIOLA)?
2. ¿La ruta crítica (startpoint y endpoint) es la misma que a 20 ns?
3. ¿Qué le pasó al **hold**? Abre `build/sta/tt_T1/hold.rpt` y mira su Startpoint (R5).

### 2.2 El periodo mínimo y la fmax

Cada `make sta` imprime una estimación: **periodo mínimo ≈ T − WNS** (el periodo que probaste
menos el peor slack) y, en el renglón de abajo, el comando para probarla. Cópialo **solo a él**
(desde `make`) y repite hasta que el slack de setup quede **entre 0 y 0.005 ns**: `make sta` te
avisa en verde que ese es tu periodo mínimo. Casi siempre bastan dos o tres vueltas. La estimación es exacta para una ruta registro → registro; si la ruta crítica toca un
puerto, el I/O delay también se movió y hace falta otra vuelta.

```text
fmax (MHz) = 1000 / periodo mínimo (ns)
```

Escribe el renglón **tt** en `entrega/tabla_corners.md` (setup y hold de la corrida de 20 ns,
periodo mínimo y fmax) y **contesta R4 y R5**.

---

## Parte 3 · Multi-corner · [Tú solo] (10 min)

Repite la parte 2 en los otros dos corners:

```bash
make sta CORNER=ss
make sta CORNER=ff
```

Luego busca el periodo mínimo de cada uno con `make sta CORNER=ss PERIODO=<n>` (y lo mismo con
`ff`). Llena los renglones **ss** y **ff** de la tabla y escribe **Qué observas**. Revisa:

```bash
make tabla
make respuestas
```

`make tabla` corre tu STA en los tres corners y compara cada número (slack ±0.005 ns, periodo
mínimo ±0.01 ns). Si no cuadra, te dice si tu periodo mínimo es demasiado chico o demasiado
grande, no el valor. **Contesta R6.**

> **Una simplificación:** usamos el mismo SPEF (extraído con las reglas *nominales*) en los tres
> corners; solo cambia la `.lib`. Un flujo de firma extrae también un SPEF *min* y uno *max*
> (cables más rápidos y más lentos): por eso LibreLane revisa **9 corners** (3 de celdas × 3 de
> cables). Lo ves en la parte 4.

---

## Parte 4 · Signoff · [Juntos] (5 min)

```bash
make signoff
```

Lee el run de LibreLane del lab05 (`../lab05-pnr/librelane/runs/lab05/final/metrics.json`) e
imprime el peor setup y el peor hold de **todos** sus corners, las violaciones de max
slew/cap/fanout, el DRC de Magic y de KLayout, el LVS de Netgen y las antenas, más la ruta de cada
reporte para que lo abras. Copia lo mismo en `entrega/signoff_librelane.json`.

Abre con el instructor el resumen de STA por corner (la ruta la imprime `make signoff`): un
renglón por corner, con su setup y su hold.

Llena `entrega/checklist_signoff.md` con gedit: el valor de cada renglón, `sí` o `no` en
**¿Pasa?**, y al final **¿Listo para fabricar?** `sí` o `no`. El renglón 8 es tu STA de la
parte 3 (setup en ss y hold en ff, a 20 ns). Guarda y revisa:

```bash
make checklist
```

**Listo para fabricar** = STA limpio en todos los corners + DRC + LVS + antenas. Si un solo
renglón no pasa, la respuesta es `no`.

---

## Cierre · el proyecto final (10 min)

El instructor presenta `../../proyecto-final/README.md`: el menú de diseños, la rúbrica y la fecha
de entrega. Es el mismo flujo de estas seis sesiones con un diseño tuyo.

---

## Cerrar (en casa)

```bash
git add respuestas.txt entrega/tabla_corners.md entrega/checklist_signoff.md entrega/signoff_librelane.json
git commit -m "lab06: tabla de corners y checklist de signoff"
git push
make entrega
```

`make entrega` (~1 min) vuelve a correr el place & route del lab05 con tu RTL, el STA en tt, ss
y ff con tu SPEF, y revisa respuestas, tabla, checklist, rama, commits y push. Debe terminar en
`LISTO para entregar`.

---

## Si algo falla

| Síntoma | Qué hacer |
| --- | --- |
| `make check`: salidas del lab05 en `[ ?? ]` | `make entradas` (corre el place & route del lab05, ~25 s) |
| `make check`: no hay run de LibreLane | `cd ../lab05-pnr && make librelane` (~5 min) |
| `make: *** empty variable name` | Sin espacios: `PERIODO=10`, `CORNER=ss` |
| `make guardado`: tu SDC pide otro periodo | `git restore ../../common/sdc/semaforo.sdc`: el periodo se cambia con `PERIODO=` |
| `make tabla`: no cuadra el periodo mínimo | Sigue la pista (más grande o más chico) y vuelve a probar con `PERIODO=` |
| `make tabla`: no cuadra setup u hold | Los slacks son los de **20 ns** (`make sta CORNER=<c>` sin `PERIODO`) |
| `make checklist`: el valor no cuadra | Cópialo de `make signoff`; el renglón 8 de `make sta CORNER=ss` y `CORNER=ff` |
| `make entrega`: `Todo subido a GitHub` en MAL | `git push` |

---

## Origen

Basado en `galletas-y-postres-chips`: `flows/opensource/08-sta` (`sta.tcl`, `run_sta.sh`). Aquí
el STA lee el SPEF real del lab05 (en el evento se estimaban los parásitos con un ruteo global) y
se agregan el barrido del periodo, los tres corners y la checklist de signoff con LibreLane.
