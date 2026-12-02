# =====================================================================
#  comun.tcl · Lo que comparten todas las etapas del lab05 (Tres leches)
#
#  No se corre solo: lo carga cada etapa (1_floorplan.tcl ... 6_salidas.tcl).
#  Las rutas llegan por variables de entorno (las pone scripts/revisar.py):
#    RUN       carpeta de la corrida, p. ej. build/u35 (un .odb por etapa)
#    UTIL      utilización del core en % (35 por omisión)
#    NETLIST   el netlist del lab04 (../lab04-sintesis/build/semaforo_netlist.v)
#    SDC       tu SDC (../../common/sdc/semaforo.sdc)
#    TECHLEF CELLLEF LIB_TT   las vistas del PDK (scripts/env.sh)
# =====================================================================
set TOP  semaforo
set RUN  $::env(RUN)
set UTIL $::env(UTIL)

proc paso {msg} { puts "\n==> $msg" }

# ---- Vistas del PDK: tech LEF (capas y vías), LEF de celdas, .lib ----
proc lee_pdk {} {
  read_lef     $::env(TECHLEF)
  read_lef     $::env(CELLLEF)
  read_liberty $::env(LIB_TT)
}

# ---- Resistencia y capacitancia por capa (valores de ORFS sky130hd) --
#  Sirven para ESTIMAR los parásitos antes de tener cables de verdad.
proc rc_sky130 {} {
  set_layer_rc -layer li1  -capacitance 1.499e-04   -resistance 7.176e-02
  set_layer_rc -layer met1 -capacitance 1.72375E-04 -resistance 1.20565E-03
  set_layer_rc -layer met2 -capacitance 1.36233E-04 -resistance 1.22132E-03
  set_layer_rc -layer met3 -capacitance 2.14962E-04 -resistance 1.66281E-04
  set_layer_rc -layer met4 -capacitance 1.48128E-04 -resistance 1.68093E-04
  set_layer_rc -layer met5 -capacitance 1.54087E-04 -resistance 1.83558E-05
  set_wire_rc -signal -layer met2
  set_wire_rc -clock  -layer met3
}

# ---- Abrir la etapa anterior -----------------------------------------
#  El .odb guarda la geometría (tech, celdas, colocación, cables) pero no
#  los tiempos: la .lib y el SDC se leen otra vez en cada etapa.
proc abre_etapa {odb {reloj_real 0}} {
  set f $::RUN/$odb
  if {![file exists $f]} {
    puts "ERROR: no existe $f (corre antes la etapa anterior)"
    exit 1
  }
  read_db      $f
  read_liberty $::env(LIB_TT)
  read_sdc     $::env(SDC)
  rc_sky130
  if {$reloj_real} { set_propagated_clock [all_clocks] }
}

proc guarda_etapa {nombre} {
  write_db $::RUN/$nombre.odb
  puts "==> Guardado: $::RUN/$nombre.odb   (ábrelo con: make gui ETAPA=$nombre)"
}

# ---- Conexión de power: todos los pines VPWR/VPB a VDD y VGND/VNB a VSS
proc conecta_power {} {
  add_global_connection -net VDD -inst_pattern {.*} -pin_pattern {^VPWR$} -power
  add_global_connection -net VDD -inst_pattern {.*} -pin_pattern {^VPB$}
  add_global_connection -net VSS -inst_pattern {.*} -pin_pattern {^VGND$} -ground
  add_global_connection -net VSS -inst_pattern {.*} -pin_pattern {^VNB$}
  global_connect
}

# ---- Ayudas para los números que se reportan -------------------------
proc um {dbu} { return [expr {double($dbu) / [[ord::get_db_tech] getDbUnitsPerMicron]}] }

# Cuántas instancias usan una celda cuyo nombre empieza con el patrón
proc cuenta_celdas {patron} {
  set n 0
  foreach i [[ord::get_db_block] getInsts] {
    if {[string match $patron [[$i getMaster] getName]]} { incr n }
  }
  return $n
}

# Cuántas instancias tienen un nombre que empieza con el patrón
proc cuenta_nombres {patron} {
  set n 0
  foreach i [[ord::get_db_block] getInsts] {
    if {[string match $patron [$i getName]]} { incr n }
  }
  return $n
}

# Celdas físicas: no hacen lógica (tapcells, endcaps/decaps y fill)
proc es_fisica {i} {
  set n [[$i getMaster] getName]
  return [expr {[string match *__tapvpwrvgnd_* $n] || [string match *__decap_* $n] \
                || [string match *__fill_* $n]}]
}

# Área de las instancias (µm²): todas, o solo las lógicas
proc area_celdas {{solo_logicas 0}} {
  set a 0.0
  foreach i [[ord::get_db_block] getInsts] {
    if {$solo_logicas && [es_fisica $i]} { continue }
    set m [$i getMaster]
    set a [expr {$a + [um [$m getWidth]] * [um [$m getHeight]]}]
  }
  return $a
}
proc area_core {} {
  set c [[ord::get_db_block] getCoreArea]
  return [expr {[um [$c dx]] * [um [$c dy]]}]
}
proc area_die {} {
  set d [[ord::get_db_block] getDieArea]
  return [expr {[um [$d dx]] * [um [$d dy]]}]
}

# Peor slack de setup (max) o de hold (min) en ns
proc peor_slack {tipo} {
  return [sta::worst_slack -$tipo]
}

# ---- Métricas de cada etapa a un JSON (las lee scripts/revisar.py) ---
proc metricas {etapa pares} {
  set f [open $::RUN/$etapa.json w]
  set items {}
  foreach {k v} $pares {
    if {[string is double -strict $v]} {
      lappend items "  \"$k\": $v"
    } else {
      lappend items "  \"$k\": \"$v\""
    }
  }
  puts $f "\{\n[join $items ",\n"]\n\}"
  close $f
}
