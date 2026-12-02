# =====================================================================
#  4_cts.tcl · Etapa 4: la segunda leche (reloj)
#  Árbol de reloj: buffers para que el flanco llegue parejo a cada FF.
#  Aquí el reloj deja de ser ideal y aparece el hold.
#  Sale: $RUN/4_cts.odb
# =====================================================================
source pnr/comun.tcl
abre_etapa 3_place.odb

estimate_parasitics -placement
set hold_ideal [peor_slack min]
puts [format "  · antes de CTS (reloj ideal): peor slack de hold = %.3f ns" $hold_ideal]

paso "4/6 CTS: árbol de reloj con clkbuf_4 / clkbuf_8"
clock_tree_synthesis -root_buf sky130_fd_sc_hd__clkbuf_4 \
                     -buf_list {sky130_fd_sc_hd__clkbuf_4 sky130_fd_sc_hd__clkbuf_8} \
                     -sink_clustering_enable

paso "4/6 El reloj ya es real: latencia y skew de los buffers"
set_propagated_clock [all_clocks]
estimate_parasitics -placement
report_clock_skew
set hold_cts [peor_slack min]
puts [format "  · después de CTS (reloj real): peor slack de hold = %.3f ns" $hold_cts]

paso "4/6 Arreglar hold (si hace falta, agrega buffers de retardo)"
repair_timing -hold
detailed_placement
check_placement -verbose
estimate_parasitics -placement

# ---- Lo que hay que ver ---------------------------------------------
set bufs  [cuenta_nombres clkbuf_*]
set holds [cuenta_nombres hold*]
set hold  [peor_slack min]
set setup [peor_slack max]
puts "  · buffers de reloj que agregó CTS: $bufs   buffers de hold: $holds"
puts [format "  · slack: setup %.3f ns · hold %.3f ns" $setup $hold]
metricas 4_cts [list util $UTIL buffers_reloj $bufs buffers_hold $holds \
                 hold_ideal_ns $hold_ideal hold_cts_ns $hold_cts hold_ns $hold wns_ns $setup \
                 celdas [llength [[ord::get_db_block] getInsts]]]

guarda_etapa 4_cts
