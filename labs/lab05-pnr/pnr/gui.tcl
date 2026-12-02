# =====================================================================
#  gui.tcl · Abre una etapa en la GUI de OpenROAD (make gui ETAPA=...)
#  Lee también la .lib y el SDC para que el timing funcione en la GUI.
#  Variables: RUN, ETAPA (p. ej. 3_place)
# =====================================================================
source pnr/comun.tcl
set reloj [expr {[lsearch {4_cts 5_route} $::env(ETAPA)] >= 0}]
abre_etapa $::env(ETAPA).odb $reloj
puts "==> Abierta $RUN/$::env(ETAPA).odb"
