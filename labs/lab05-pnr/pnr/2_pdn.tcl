# =====================================================================
#  2_pdn.tcl · Etapa 2: la primera leche (power)
#  Malla de alimentación con pdngen: rails de met1 sobre las filas,
#  anillo met4/met5 alrededor del core y stripes met4/met5 que bajan a met1.
#  Sale: $RUN/2_pdn.odb
# =====================================================================
source pnr/comun.tcl
abre_etapa 1_floorplan.odb

paso "2/6 Conectar los pines de power de cada celda a VDD y VSS"
conecta_power

paso "2/6 PDN: rails, anillo y stripes"
set_voltage_domain -name CORE -power VDD -ground VSS
define_pdn_grid -name grid -voltage_domains CORE

# Rails: una tira de met1 en cada borde de fila (ahí tocan VPWR y VGND de las celdas)
add_pdn_stripe -grid grid -layer met1 -width 0.48 -followpins

# Anillo: dos pistas (VDD y VSS) en met4/met5 rodeando el core
add_pdn_ring -grid grid -layers {met4 met5} -widths {1.6 1.6} -spacings {1.7 1.7} -core_offsets {1.6 1.6}

# Stripes: met4 vertical y met5 horizontal, cada 20 µm (ORFS usa ~27 µm; el
# semáforo es tan chico que con eso no caben al apretar el core)
add_pdn_stripe -grid grid -layer met4 -width 1.6 -pitch 20 -offset 4 -extend_to_core_ring
add_pdn_stripe -grid grid -layer met5 -width 1.6 -pitch 20 -offset 4 -extend_to_core_ring

# Vías entre capas: met1 <-> met4 <-> met5
add_pdn_connect -grid grid -layers {met1 met4}
add_pdn_connect -grid grid -layers {met4 met5}

pdngen

# ---- Lo que hay que ver ---------------------------------------------
set vdd [[ord::get_db_block] findNet VDD]
set swires [llength [$vdd getSWires]]
puts "  · VDD y VSS creados; pdngen terminó (ve los anillos y stripes en la GUI)"
metricas 2_pdn [list util $UTIL pdn 1 swires_vdd $swires]

guarda_etapa 2_pdn
