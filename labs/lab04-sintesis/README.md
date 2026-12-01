# Lab 04 · Síntesis (Polvorón)

Al salir, tienes un **netlist de celdas SKY130 que simula igual que tu RTL** y sabes **leer un
reporte de área**. Aquí arranca el bloque de diseño físico: el netlist y el SDC que salen de este
lab son la entrada de la sesión 5 (place & route).

| Parte | Tiempo | Qué haces | Cómo sabes que quedó |
| --- | --- | --- | --- |
| 1 · Sintetizar | 10 min | Pasar tu semáforo por Yosys y leer el reporte `stat` | `make synth` |
| 2 · El netlist | 10 min | Encontrar los flip-flops y relacionarlos con `state` y `cnt` | `make respuestas` → 3/4 |
| 3 · Explorar | 15 min | Tabla de área para `CW` = 8, 16 y 32 y para los corners ss y ff | `make tabla` → 6/6 |
| 4 · Gate-level | 15 min | Correr el mismo testbench sobre el netlist | `make gls` → PASS |
| 5 · Equivalencia (opcional) | 10 min | Demostrar que RTL y netlist son iguales, y ver un contraejemplo | `make equiv` |
| Cerrar | en casa | Commit, push y revisión | `make entrega` |

Las partes marcadas **[Juntos]** se hacen al mismo tiempo que el instructor en el proyector;
las marcadas **[Tú solo]** las resuelves por tu cuenta (el instructor pasa a ayudar).

**Entregable:** en tu rama `alumno/<tu-nombre>`, la tabla de área contra `CW` llena y la
simulación gate-level en PASS (con el TB base y con `tb_ped_req`), más `respuestas.txt`.

**Los archivos que vas a editar** (los dos son nuevos de este lab):

| Archivo (desde esta carpeta) | Qué le haces |
| --- | --- |
| `respuestas.txt` | Contestar 4 preguntas (partes 2 y 3) |
| `entrega/tabla_area.md` | Llenar la tabla de área y escribir qué observas (parte 3) |

**No se tocan** (`make entrega` revisa que estén igual que en el curso): `syn/sintesis.ys`,
`gls/traza.v`, `gls/run_gls.py` y `equiv/eq_top.v`. Tu `semaphore.v` tampoco cambia en este lab:
la síntesis lo lee tal como quedó en el lab02.

---

## Antes de empezar · [Juntos]

En Docker Desktop, *Containers* → ▶ en `TallerRTL2GDS` (**no** vuelvas a dar Run a la imagen) →
`http://localhost:8080`. En una terminal del escritorio, trae el lab nuevo **desde tu rama**:

```bash
cd /foss/designs/curso-rtl-gds-sky130
git switch alumno/<tu-nombre>
git fetch upstream
git pull upstream main          # si abre un editor con un mensaje de "Merge", guarda y cierra
cd labs/lab04-sintesis
make check
make help
```

`make check` debe mostrar Yosys e Icarus en OK, las tres `.lib` (tt, ss y ff) y los dos modelos
Verilog de las celdas (`sky130_fd_sc_hd.v` y `primitives.v`), tu RTL con `ped_req` y tu rama
`alumno/...`. Las rutas del PDK las encuentra `../../scripts/env.sh`, el mismo del lab01.

---

## Parte 1 · Sintetizar y leer `stat` (10 min) · [Juntos]

```bash
make synth
```

Corre Yosys con **tu** `semaphore.v`, `CW=8` y la `.lib` del corner **tt**. El script que corrió
quedó en `build/synth_tt_cw8/sintesis.ys`: ábrelo.

```bash
gedit build/synth_tt_cw8/sintesis.ys &
```

Tiene las tres fases de la síntesis, una tras otra:

| Fase | Comandos de Yosys | Qué pasa |
| --- | --- | --- |
| 1 · Elaboración | `read_verilog`, `chparam`, `hierarchy` | Lee el RTL y **congela los parámetros** (`CW`, `T_GREEN`...) |
| 2 · Optimización | `synth -run coarse:` | Simplifica, recodifica la FSM y lo deja en compuertas genéricas |
| 3 · Mapeo | `dfflibmap`, `abc` | Cambia cada compuerta genérica por una **celda real** del `.lib` |

Al final, `stat` imprime el reporte. Cómo se lee:

| Renglón del reporte | Qué es |
| --- | --- |
| `37  402.886 cells` | Total: número de celdas y su área en µm² |
| `8  200.192  sky130_fd_sc_hd__dfrtp_1` | 8 celdas de ese tipo, que juntas miden 200.192 µm² |
| `Chip area for module '\semaforo'` | El área total con todos los decimales |
| `of which used for sequential elements` | Cuánta de esa área son flip-flops |

> Los números de esta tabla son de otro diseño: los tuyos salen de tu RTL.

Contesta en voz alta con el grupo: ¿qué tipo de celda ocupa más área? ¿Qué porcentaje del área
son flip-flops? Recuerda el lab01: un `dfrtp_1` mide lo mismo que 6 `nand2_1`.

> Yosys en este lab **no lee el SDC**: escoge celdas viendo la `.lib`. El SDC lo usan
> OpenROAD (sesión 5) y OpenSTA (sesión 6). Design Compiler sí lo lee al sintetizar.

---

## Parte 2 · El netlist por dentro (10 min)

### 2.1 · Generarlo · [Juntos]

```bash
make netlist
```

Deja `build/semaforo_netlist.v`: el semáforo con los parámetros por omisión de tu RTL, `CW=8`,
corner tt. **Ese es el archivo que entra a place & route en la sesión 5.** Además de las tres
fases, el script lo prepara para OpenROAD: las constantes 0/1 pasan a la celda `conb_1` y los
buses de los puertos se separan en bits.

Míralo:

```bash
head -40 build/semaforo_netlist.v
grep -c 'sky130_fd_sc_hd__' build/semaforo_netlist.v
grep -A5 'sky130_fd_sc_hd__df' build/semaforo_netlist.v | less
```

Cada instancia es una celda del PDK con sus pines conectados a cables (`_12_`, `\cnt[3]`...).
En un flip-flop, `.Q(...)` es lo que guarda: así sabes **qué registro del RTL es**. Con `q` sales
de `less`.

### 2.2 · Preguntas · [Tú solo]

Abre `respuestas.txt` con gedit, contesta R1, R2 y R3 después de los dos puntos y guarda.

```bash
gedit respuestas.txt &
```

Luego revisa:

```bash
make respuestas
```

R1 y R2 se revisan contra **tu** netlist. Pista para R3: busca en el netlist el flip-flop que es
`dfstp` (y no `dfrtp`) y mira a qué está conectado su `.Q`.

---

## Parte 3 · Explorar: área contra `CW` y contra el corner (15 min) · [Tú solo]

Corre la síntesis cinco veces, una por renglón de la tabla:

```bash
make synth CW=8  CORNER=tt
make synth CW=16 CORNER=tt
make synth CW=32 CORNER=tt
make synth CW=8  CORNER=ss
make synth CW=8  CORNER=ff
```

Cada corrida deja su reporte en `build/synth_<corner>_cw<CW>/stat.txt`. Abre la tabla y llena
cada renglón. Celdas es el número del renglón `cells`. FF es la **suma** de todas las celdas que
empiezan con `df`. Área es `Chip area for module`, con 2 decimales o más.

```bash
gedit entrega/tabla_area.md &
```

En la misma tabla, bajo **Qué observas**, escribe 2 o 3 renglones con tus palabras: cuánto crece
el área por cada bit de `CW`, qué celdas crecen y qué pasó al cambiar de corner. Guarda y revisa:

```bash
make tabla
```

`make tabla` **vuelve a sintetizar cada renglón con tu RTL** y lo compara con lo que escribiste:
si un número no cuadra, te dice qué renglón y qué columna.

Por último, contesta R4 en `respuestas.txt` (usa tu tabla) y vuelve a correr `make respuestas`.

> **Corners:** tt = típico, 25 °C, 1.80 V · ss = lento, 100 °C, 1.60 V · ff = rápido, −40 °C,
> 1.95 V. Son tres `.lib` de la misma librería; lo que cambia entre ellos lo verás en la sesión 6.

---

## Parte 4 · Simulación gate-level (15 min) · [Juntos]

La síntesis reacomodó todo: ¿el netlist sigue haciendo lo mismo que tu RTL? La forma directa de
saberlo es simularlo con **el mismo testbench**, usando los modelos Verilog de las celdas del
PDK (`primitives.v` y `sky130_fd_sc_hd.v`) con `-DFUNCTIONAL -DUNIT_DELAY=#1`: modelos de
función, con 1 ns de retardo por celda.

Hay un detalle: el TB instancia `semaforo #(.T_GREEN(3), ...) dut`, pero **el netlist ya no tiene
parámetros**: se congelaron en la elaboración. Por eso `make gls`, para cada testbench:

1. Corre el TB con tu RTL, como siempre.
2. Lee con qué parámetros instancia el TB al semáforo y sintetiza **un netlist con esos valores**.
3. Hace una copia del TB en `build/` que instancia `semaforo dut` sin el `#(...)`. Tu
   `tb_semaphore.v` no se toca.
4. Corre esa copia con el netlist y los modelos de las celdas.
5. Compara las luces de las dos corridas, ciclo a ciclo (las escribe `gls/traza.v`).

```bash
make gls
```

Lo hace con el TB base y con `tb_ped_req` del lab02, que sí aprieta el botón. Las dos deben
decir PASS en RTL y en netlist, y las luces deben ser **iguales** en todos los ciclos.

Mira la diferencia entre el TB original y la copia, y abre la onda del netlist (las señales
internas ya no se llaman `cnt` o `state`: son cables con nombres como `_12_`):

```bash
diff ../../common/rtl/semaphore/tb/tb_semaphore.v build/gls/tb_semaphore/tb_gls.v
gtkwave build/gls/tb_semaphore/dump.vcd &
```

**(Opcional)** Tus tests de cocotb del lab03, ahora sobre el netlist (mismo banco y mismos
tests, sin copiar nada):

```bash
make gls-cocotb
```

---

## Parte 5 · Equivalencia (opcional, 10 min) · [Juntos]

La simulación prueba los casos que el TB alcanza a visitar. La **equivalencia formal** demuestra
que RTL y netlist dan las mismas salidas para **cualquier** secuencia de entradas. Es la Gelatina
del lab03, ahora con dos diseños lado a lado: `equiv/eq_top.v` los conecta a las mismas entradas
y afirma que las luces nunca difieren.

```bash
make equiv
```

Debe decir **EQUIVALENTES**. Ahora el caso malo: el mutante m4 del lab03 (el botón no hace nada)
contra **tu** netlist.

```bash
make equiv-bug
```

Debe decir **DIFERENTES** y dejar un contraejemplo. Ábrelo:

```bash
gtkwave build/equiv/equiv_bug_prove/engine_0/trace.vcd &
```

En la onda, `rtl` es el mutante y `net` es tu netlist: busca el ciclo en que `ped_req` vale 1 en
verde. Tu netlist pasa a amarillo (`y_net`) y el mutante se queda en verde (`g_rtl`).

> Si `make equiv` dice que tu imagen no trae `yosys-abc`, usa `make equiv MODO=bmc`: revisa
> 40 ciclos desde el reset (acotado, no es demostración completa). La herramienta de YosysHQ
> para esto es `eqy`; en la imagen del curso viene incompleta, por eso armamos el chequeo con
> sby (es lo que eqy hace por dentro). `make eqy` la intenta y te dice si sirve.

En la industria esto lo hacen Formality (Synopsys) o Conformal (Cadence) después de cada síntesis.

---

## Cerrar (en casa) · [Tú solo]

```bash
git add respuestas.txt entrega/tabla_area.md
git commit -m "lab04: tabla de área y respuestas"
git push
make entrega
```

`make entrega` revisa: las respuestas, que **cada renglón de tu tabla cuadre con tu RTL** (lo
vuelve a sintetizar), la GLS en PASS con luces iguales para el TB base y `tb_ped_req`, que los
archivos del curso estén sin cambios y que todo esté en commit y en GitHub. Debe terminar en
**`LISTO para entregar`**.

---

## Errores comunes

| Síntoma | Causa | Arreglo |
| --- | --- | --- |
| `No encuentro el PDK` | `env.sh` no halla `sky130A` | Revisa el lab01: `source ../../scripts/env.sh` debe imprimir `PDK_ROOT` |
| `CORNER=TT no existe` | Mayúsculas | `CORNER=tt`, `ss` o `ff` |
| `make: *** empty variable name` | `CW = 16` con espacios | `CW=16` |
| `make tabla`: no cuadra FF | Contaste solo los `dfrtp` | FF = **todas** las celdas `df...` |
| `make tabla`: no cuadra área | Pusiste el área con 1 decimal o el de una celda | El número de `Chip area for module`, con 2 decimales o más |
| `make gls`: netlist en FAIL con luces en `x` | `ped_req` sin conectar en el TB base | `.ped_req(1'b0)` en `tb_semaphore.v` (lab02) |
| `make entrega`: `../../common sin cambios pendientes` en MAL | Cambiaste el RTL sin commit | La tabla se recalcula con tu RTL: commit, y vuelve a correr `make tabla` |

## Origen

Basado en galletas-y-postres-chips: `flows/opensource/06-sintesis/Makefile` (Yosys + SKY130).
