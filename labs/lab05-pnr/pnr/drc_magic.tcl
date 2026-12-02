# =====================================================================
#  drc_magic.tcl · DRC de Magic sobre el GDS final (lo lanza make gds)
#    magic -dnull -noconsole -rcfile $MAGICRC pnr/drc_magic.tcl
#  Lee el GDS (no el DEF): revisa lo que de verdad va a la fábrica.
#  Cuenta los errores de la celda top: el routing, la colocación y lo que
#  se tocan las celdas entre sí. (Las celdas del PDK vienen revisadas.)
#  Variables: RUN
# =====================================================================
gds readonly true
gds read $env(RUN)/semaforo.gds
load semaforo
select top cell
drc style drc(full)
drc on
drc check
drc catchup
set errores [drc listall why]
puts "DRC_MAGIC [drc list count total]"
if {[llength $errores] > 0} {
  foreach {regla cajas} $errores {
    puts "  [llength $cajas] x $regla"
  }
}
quit -noprompt
