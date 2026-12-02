# =====================================================================
#  6_salidas.tcl · Etapa 6: lo que se lleva la sesión 6 (Cajeta)
#  Extrae los parásitos reales del layout (SPEF con OpenRCX), mide el
#  timing con ellos y escribe DEF, netlist ruteado y reportes.
#  Sale: $RUN/semaforo.def, semaforo.spef, semaforo_pnr.v, timing.rpt
# =====================================================================
source pnr/comun.tcl
abre_etapa 5_route.odb 1

paso "6/6 Parásitos reales: OpenRCX con las reglas del PDK"
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $::env(RCX_RULES)
write_spef $RUN/semaforo.spef
read_spef  $RUN/semaforo.spef

paso "6/6 Timing con los cables de verdad"
report_checks -path_delay max -format full_clock_expanded -digits 3 > $RUN/timing_setup.rpt
report_checks -path_delay min -format full_clock_expanded -digits 3 > $RUN/timing_hold.rpt
set setup [peor_slack max]
set hold  [peor_slack min]
puts [format "  · setup: peor slack %.3f ns   (reporte: $RUN/timing_setup.rpt)" $setup]
puts [format "  · hold : peor slack %.3f ns   (reporte: $RUN/timing_hold.rpt)" $hold]

paso "6/6 Layout y netlist ruteado"
write_def     $RUN/semaforo.def
write_verilog $RUN/semaforo_pnr.v
write_verilog -include_pwr_gnd $RUN/semaforo_pnr_pg.v
report_design_area

set fisicas 0
foreach i [[ord::get_db_block] getInsts] { incr fisicas [es_fisica $i] }
set total   [llength [[ord::get_db_block] getInsts]]
set logicas [expr {$total - $fisicas}]
set a_log   [area_celdas 1]
puts "  · celdas en el layout: $total = $logicas lógicas + $fisicas físicas (tapcells, decaps y fill)"
puts [format "  · área de las celdas lógicas: %.2f µm²   die: %.2f µm²" $a_log [area_die]]
metricas 6_salidas [list util $UTIL wns_ns $setup hold_ns $hold celdas $total \
                     celdas_logicas $logicas area_logica_um2 $a_log \
                     area_celdas_um2 [area_celdas] die_um2 [area_die] core_um2 [area_core]]
puts "\n==> Listo: $RUN/semaforo.def (sigue make gds para el GDS)"
