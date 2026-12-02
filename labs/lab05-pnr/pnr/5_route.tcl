# =====================================================================
#  5_route.tcl · Etapa 5: las calles (la tercera leche, signal)
#  Routing global (GCells, congestión) -> detallado (pistas, vías, DRC),
#  revisión de antenas y relleno de huecos con decaps y fill.
#  Sale: $RUN/5_route.odb y $RUN/route_drc.rpt
# =====================================================================
source pnr/comun.tcl
abre_etapa 4_cts.odb 1

paso "5/6 Routing global (met1 a met5)"
set_routing_layers -signal met1-met5 -clock met1-met5
set_global_routing_layer_adjustment met1-met5 0.3
global_route -congestion_report_file $RUN/congestion.rpt -verbose

estimate_parasitics -global_routing
set wns [peor_slack max]
puts [format "  · peor slack de setup tras el routing global: %.3f ns" $wns]

paso "5/6 Routing detallado (cables y vías de verdad + DRC)"
detailed_route -output_drc $RUN/route_drc.rpt -verbose 1

paso "5/6 Antenas"
check_antennas -report_file $RUN/antenas.rpt

paso "5/6 Relleno: decaps y fill en los huecos de las filas"
filler_placement {sky130_fd_sc_hd__decap_12 sky130_fd_sc_hd__decap_8 sky130_fd_sc_hd__decap_6 \
                  sky130_fd_sc_hd__decap_4 sky130_fd_sc_hd__decap_3 \
                  sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_1}
conecta_power
check_placement -verbose

# ---- Lo que hay que ver ---------------------------------------------
set drc 0
if {[file exists $RUN/route_drc.rpt]} {
  set f [open $RUN/route_drc.rpt]
  foreach l [split [read $f] "\n"] { if {[string match "*violation type*" $l]} { incr drc } }
  close $f
}
set decaps [cuenta_celdas sky130_fd_sc_hd__decap_*]
set fills  [cuenta_celdas sky130_fd_sc_hd__fill_*]
puts "  · violaciones de DRC tras el routing: $drc   (detalle en $RUN/route_drc.rpt)"
puts "  · celdas de relleno: $decaps decap + $fills fill"
metricas 5_route [list util $UTIL drc $drc wns_ns $wns decaps $decaps fills $fills \
                   celdas [llength [[ord::get_db_block] getInsts]]]

guarda_etapa 5_route
