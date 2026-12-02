# =====================================================================
#  pnr_churros.tcl · Place & route del contador de churros, de un jalón
#  (ejemplo de la teoría de la sesión 5). Guarda un .odb por etapa en
#  build/ para abrir cada una con:  make gui ETAPA=3_place
#  Variables (las pone el Makefile): TECHLEF CELLLEF LIB_TT RCX_RULES UTIL
# =====================================================================
proc paso {m} { puts "\n==> $m" }
proc guarda {e} { write_db build/$e.odb }
proc um {d} { return [expr {double($d) / [[ord::get_db_tech] getDbUnitsPerMicron]}] }
proc cuenta {patron} {
  set n 0
  foreach i [[ord::get_db_block] getInsts] {
    if {[string match $patron [[$i getMaster] getName]]} { incr n }
  }
  return $n
}

# ---- Entradas: tech LEF, LEF de celdas, .lib, netlist y SDC ----------
read_lef     $::env(TECHLEF)
read_lef     $::env(CELLLEF)
read_liberty $::env(LIB_TT)
read_verilog build/netlist.v
link_design  contador_churros
read_sdc     churros.sdc
set_wire_rc -signal -layer met2
set_wire_rc -clock  -layer met3

# ---- 1 · Floorplan ----------------------------------------------------
paso "1 · Floorplan: utilización $::env(UTIL) %"
initialize_floorplan -utilization $::env(UTIL) -aspect_ratio 1.0 -core_space 8 -site unithd
make_tracks
place_pins -hor_layers met3 -ver_layers met2
set c [[ord::get_db_block] getCoreArea]
puts [format "  · core %.2f x %.2f µm · %d filas" [um [$c dx]] [um [$c dy]] [llength [[ord::get_db_block] getRows]]]
guarda 1_floorplan

# ---- 2 · PDN (power) --------------------------------------------------
paso "2 · PDN: rails met1 + anillo y stripes met4/met5"
proc conecta {} {
  add_global_connection -net VDD -pin_pattern {^VPWR$} -power
  add_global_connection -net VDD -pin_pattern {^VPB$}
  add_global_connection -net VSS -pin_pattern {^VGND$} -ground
  add_global_connection -net VSS -pin_pattern {^VNB$}
  global_connect
}
conecta
set_voltage_domain -name CORE -power VDD -ground VSS
define_pdn_grid -name grid -voltage_domains CORE
add_pdn_stripe -grid grid -layer met1 -width 0.48 -followpins
add_pdn_ring   -grid grid -layers {met4 met5} -widths {1.6 1.6} -spacings {1.7 1.7} -core_offsets {1.6 1.6}
add_pdn_stripe -grid grid -layer met4 -width 1.6 -pitch 20 -offset 4 -extend_to_core_ring
add_pdn_stripe -grid grid -layer met5 -width 1.6 -pitch 20 -offset 4 -extend_to_core_ring
add_pdn_connect -grid grid -layers {met1 met4}
add_pdn_connect -grid grid -layers {met4 met5}
pdngen
guarda 2_pdn

# ---- 3 · Celdas físicas y placement ----------------------------------
paso "3 · Tapcells, endcaps y placement"
tapcell -distance 14 -tapcell_master sky130_fd_sc_hd__tapvpwrvgnd_1 -endcap_master sky130_fd_sc_hd__decap_3
conecta
global_placement -density [expr {min(0.95, $::env(UTIL) / 100.0 + 0.10)}]
estimate_parasitics -placement
repair_design
detailed_placement
puts "  · tapcells [cuenta sky130_fd_sc_hd__tapvpwrvgnd_1]"
guarda 3_place

# ---- 4 · CTS (reloj) --------------------------------------------------
paso "4 · Árbol de reloj"
puts [format "  · hold con reloj ideal: %.3f ns" [sta::worst_slack -min]]
clock_tree_synthesis -root_buf sky130_fd_sc_hd__clkbuf_4 -buf_list {sky130_fd_sc_hd__clkbuf_4 sky130_fd_sc_hd__clkbuf_8} -sink_clustering_enable
set_propagated_clock [all_clocks]
estimate_parasitics -placement
puts [format "  · hold con reloj real : %.3f ns" [sta::worst_slack -min]]
repair_timing -hold
detailed_placement
set b 0
foreach i [[ord::get_db_block] getInsts] { if {[string match clkbuf_* [$i getName]]} { incr b } }
puts "  · buffers de reloj: $b"
guarda 4_cts

# ---- 5 · Routing ------------------------------------------------------
paso "5 · Routing global y detallado"
set_routing_layers -signal met1-met5 -clock met1-met5
set_global_routing_layer_adjustment met1-met5 0.3
global_route
detailed_route -output_drc build/route_drc.rpt
set drc 0
if {[file exists build/route_drc.rpt]} {
  set f [open build/route_drc.rpt]
  foreach l [split [read $f] "\n"] { if {[string match "*violation type*" $l]} { incr drc } }
  close $f
}
puts "  · violaciones de DRC tras el routing: $drc"
check_antennas
filler_placement {sky130_fd_sc_hd__decap_12 sky130_fd_sc_hd__decap_8 sky130_fd_sc_hd__decap_6 sky130_fd_sc_hd__decap_4 sky130_fd_sc_hd__decap_3 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_1}
conecta
guarda 5_route

# ---- 6 · Parásitos reales y salidas -----------------------------------
paso "6 · SPEF (OpenRCX), timing con cables de verdad y DEF"
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $::env(RCX_RULES)
write_spef build/contador_churros.spef
read_spef  build/contador_churros.spef
puts [format "  · setup %.3f ns · hold %.3f ns (con SPEF)" [sta::worst_slack -max] [sta::worst_slack -min]]
write_def build/contador_churros.def
puts "  · [llength [[ord::get_db_block] getInsts]] celdas en el layout"
