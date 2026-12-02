# =====================================================================
#  def2gds.tcl · Magic: del DEF ruteado al GDS final
#  OpenROAD no escribe GDS: Magic lee el DEF y le pone la geometría REAL
#  de cada celda (sky130_fd_sc_hd.gds). Es lo mismo que hace LibreLane.
#
#  Lo lanza scripts/revisar.py:
#    magic -dnull -noconsole -rcfile $MAGICRC pnr/def2gds.tcl
#  Variables: RUN, TECHLEF, CELLGDS
# =====================================================================
drc off
gds readonly true
gds rescale false

# 1) Tech LEF: capas y vías del routing (sin esto Magic tira las vías del DEF)
lef read $env(TECHLEF)

# 2) Las celdas estándar de verdad
gds read $env(CELLGDS)

# 3) El diseño colocado y ruteado
def read $env(RUN)/semaforo.def
load semaforo
select top cell

# 4) El GDS final: celdas + routing
gds write $env(RUN)/semaforo.gds
puts "GDS escrito: $env(RUN)/semaforo.gds"

quit -noprompt
