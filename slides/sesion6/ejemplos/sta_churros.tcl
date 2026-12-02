# =====================================================================
#  sta_churros.tcl · STA de firma del contador de churros (sesión 6)
#  netlist ruteado + .lib del corner + SDC + SPEF -> setup, hold y slack
#  Variables (las pone el Makefile): LIB, SDC, REPORTE (1 = imprime la ruta),
#  RUTA (reg = solo registro -> registro)
# =====================================================================
read_liberty $::env(LIB)
read_verilog build/churros_pnr.v
link_design  contador_churros
read_sdc     $::env(SDC)
set_propagated_clock [all_clocks]                 ;# reloj real (después del CTS)
read_spef    ../../sesion5/ejemplos/build/contador_churros.spef

if {$::env(REPORTE) eq "1"} {
  if {$::env(RUTA) eq "reg"} {
    # solo las rutas registro -> registro (de flip-flop a flip-flop)
    report_checks -path_delay max -from [all_registers -clock_pins] -to [all_registers -data_pins] -format full_clock_expanded -fields {cap slew net} -digits 3
  } else {
    report_checks -path_delay max -format full_clock_expanded -fields {cap slew net} -digits 3
  }
}
set s [get_property [lindex [find_timing_paths -path_delay max] 0] slack]
set h [get_property [lindex [find_timing_paths -path_delay min] 0] slack]
set p [get_property [get_clocks clk] period]
puts [format "RESUMEN periodo %6.2f ns · setup %8.3f ns · hold %7.3f ns · %s" $p $s $h \
      [expr {$s < 0 || $h < 0 ? "VIOLA" : "CUMPLE"}]]
