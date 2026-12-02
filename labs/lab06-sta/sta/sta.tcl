# =====================================================================
#  sta.tcl · STA de firma del semáforo (Cajeta)
#  netlist ruteado + .lib del corner + SDC + SPEF  ->  setup, hold, slack
#
#  No se corre solo: lo lanza scripts/revisar.py (make sta) con estas
#  variables de entorno (todas en relativo a labs/lab06-sta):
#    LIB       la .lib del corner (tt, ss o ff; las da scripts/env.sh)
#    NETLIST   el netlist ruteado del lab05 (semaforo_pnr.v)
#    SDC       una COPIA de tu SDC con el periodo que pediste (build/sdc/)
#    SPEF      los parásitos del lab05 (vacío = sin parásitos)
#    OUT       carpeta donde quedan los reportes
# =====================================================================
set TOP semaforo
set OUT $::env(OUT)

# ---- Lo que necesita para firmar: celdas, netlist, plazo y cables ----
# (Si esto corre dentro de openroad y no en sta, OpenROAD pide también los LEF.)
if {[llength [info commands ord::get_db]] > 0} {
  read_lef $::env(TECHLEF)
  read_lef $::env(CELLLEF)
}
read_liberty $::env(LIB)
read_verilog $::env(NETLIST)
link_design  $TOP
read_sdc     $::env(SDC)

# Después del CTS el reloj ya es real: llega a cada FF con su latencia.
set_propagated_clock [all_clocks]

if {$::env(SPEF) ne ""} {
  read_spef $::env(SPEF)
  puts "==> Parásitos: $::env(SPEF)"
} else {
  puts "==> Parásitos: ninguno (solo la capacitancia de los pines)"
}

# ---- Los reportes (los mismos que lees en la parte 1) ----------------
set campos {slew cap input_pins net fanout}
report_checks -path_delay max -format full_clock_expanded -fields $campos -digits 3 > $OUT/setup.rpt
report_checks -path_delay min -format full_clock_expanded -fields $campos -digits 3 > $OUT/hold.rpt
report_checks -path_delay max -group_path_count 5 -endpoint_path_count 1 -format end -digits 3 > $OUT/setup_top5.rpt
report_clock_skew -digits 3 > $OUT/skew.rpt
report_check_types -max_slew -max_capacitance -max_fanout -violators > $OUT/drv.rpt

# ---- Los números (los lee revisar.py) --------------------------------
proc nombre {pin} { return [get_full_name $pin] }

# Un pin de un puerto del chip no tiene "/" (ped_req); el de una celda sí (_47_/D).
proc es_puerto {pin} { return [expr {[string first "/" [nombre $pin]] < 0}] }

proc tipo_ruta {path} {
  set ini [expr {[es_puerto [get_property $path startpoint]] ? "in" : "reg"}]
  set fin [expr {[es_puerto [get_property $path endpoint]]   ? "out" : "reg"}]
  return "$ini-$fin"
}

proc peor {tipo} {
  set p [lindex [find_timing_paths -path_delay $tipo -group_path_count 1] 0]
  if {$p eq ""} { return [list "" "" "" ""] }
  return [list [get_property $p slack] [nombre [get_property $p startpoint]] \
               [nombre [get_property $p endpoint]] [tipo_ruta $p]]
}

lassign [peor max] s_setup ini fin tipo
lassign [peor min] s_hold  hini hfin htipo
set tns [sta::format_time [sta::total_negative_slack_cmd max] 3]

set periodo [get_property [get_clocks clk] period]
set f [open $OUT/resumen.json w]
puts $f "\{"
puts $f "  \"periodo_ns\": $periodo,"
puts $f "  \"setup_ns\": $s_setup,"
puts $f "  \"tns_ns\": $tns,"
puts $f "  \"hold_ns\": $s_hold,"
puts $f "  \"inicio\": \"$ini\","
puts $f "  \"fin\": \"$fin\","
puts $f "  \"tipo\": \"$tipo\","
puts $f "  \"hold_inicio\": \"$hini\","
puts $f "  \"hold_fin\": \"$hfin\""
puts $f "\}"
close $f

# ---- Solo para el revisor: el periodo mínimo exacto ------------------
#  La copia del SDC pone el I/O delay al 20 % del periodo. Para cada ruta:
#    reg->reg : slack = T - D            in->reg o reg->out : slack = 0.8 T - D
#  Con el peor camino de cada endpoint se despeja D y T mínimo = máx(D / c).
if {[info exists ::env(REVISION)] && $::env(REVISION) eq "1"} {
  set tmin 0.0; set tipo_min ""; set fin_min ""
  foreach p [find_timing_paths -path_delay max -group_path_count 100000 -endpoint_path_count 100000] {
    set t [tipo_ruta $p]
    set c [expr {1.0 - ([string match "in-*" $t] ? 0.2 : 0.0) - ([string match "*-out" $t] ? 0.2 : 0.0)}]
    set d [expr {$c * $periodo - [get_property $p slack]}]
    if {$d / $c > $tmin} {
      set tmin [expr {$d / $c}]; set tipo_min $t; set fin_min [nombre [get_property $p endpoint]]
    }
  }
  set f [open $OUT/tmin.json w]
  puts $f "\{\"tmin_ns\": $tmin, \"tipo\": \"$tipo_min\", \"fin\": \"$fin_min\"\}"
  close $f
}

puts [format "  · setup: peor slack %.3f ns   (%s -> %s, %s)" $s_setup $ini $fin $tipo]
puts [format "  · hold : peor slack %.3f ns   (%s -> %s)" $s_hold $hini $hfin]
puts "  · TNS  : $tns ns"
