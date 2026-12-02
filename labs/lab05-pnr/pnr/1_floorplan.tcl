# =====================================================================
#  1_floorplan.tcl · Etapa 1: el terreno
#  netlist + LEF + .lib + SDC  ->  die, core, filas de sitios y pines de IO
#  Sale: $RUN/1_floorplan.odb
# =====================================================================
source pnr/comun.tcl

paso "1/6 Leer el PDK, el netlist (lab04) y el SDC"
lee_pdk
read_verilog $::env(NETLIST)
link_design  $TOP
read_sdc     $::env(SDC)

paso "1/6 Floorplan: utilización $UTIL %, cuadrado, 8 µm entre core y die"
# -utilization: área de las celdas del netlist / área del core
# -core_space : margen entre el core y el borde del die (ahí va el anillo de power)
# -site unithd: el sitio de sky130_fd_sc_hd (0.46 x 2.72 µm)
initialize_floorplan -utilization $UTIL -aspect_ratio 1.0 -core_space 8 -site unithd

# Pistas de routing por capa (pitch y offset de sky130, como ORFS)
make_tracks li1  -x_offset 0.23 -x_pitch 0.46 -y_offset 0.17 -y_pitch 0.34
make_tracks met1 -x_offset 0.17 -x_pitch 0.34 -y_offset 0.17 -y_pitch 0.34
make_tracks met2 -x_offset 0.23 -x_pitch 0.46 -y_offset 0.23 -y_pitch 0.46
make_tracks met3 -x_offset 0.34 -x_pitch 0.68 -y_offset 0.34 -y_pitch 0.68
make_tracks met4 -x_offset 0.46 -x_pitch 0.92 -y_offset 0.46 -y_pitch 0.92
make_tracks met5 -x_offset 1.70 -x_pitch 3.40 -y_offset 1.70 -y_pitch 3.40

paso "1/6 Pines de IO en el borde del die (met3 horizontal, met2 vertical)"
place_pins -hor_layers met3 -ver_layers met2

# ---- Lo que hay que ver ---------------------------------------------
set filas [llength [[ord::get_db_block] getRows]]
set die   [area_die]
set core  [area_core]
set cel   [area_celdas]
puts [format "  · die  : %.2f µm²" $die]
puts [format "  · core : %.2f µm²   (celdas del netlist: %.2f µm²)" $core $cel]
puts "  · filas: $filas"
metricas 1_floorplan [list util $UTIL die_um2 $die core_um2 $core filas $filas \
                       celdas [llength [[ord::get_db_block] getInsts]] area_celdas_um2 $cel]

guarda_etapa 1_floorplan
