# =====================================================================
#  3_place.tcl · Etapa 3: las casas
#  Celdas físicas (tapcells y endcaps) + placement global, resizing y
#  placement detallado (legalización: cada celda en un sitio de una fila).
#  Sale: $RUN/3_place.odb
# =====================================================================
source pnr/comun.tcl
abre_etapa 2_pdn.odb

paso "3/6 Celdas físicas: tapcells cada 14 µm y endcaps al final de cada fila"
# tapcell: une el pozo N y el sustrato a VDD/VSS (evita latch-up)
# endcap : cierra cada fila (en sky130 se usa una decap_3)
tapcell -distance 14 \
        -tapcell_master sky130_fd_sc_hd__tapvpwrvgnd_1 \
        -endcap_master  sky130_fd_sc_hd__decap_3
conecta_power

# La densidad objetivo tiene que ser mayor que la utilización real
set densidad [expr {min(0.95, $UTIL / 100.0 + 0.10)}]

paso "3/6 Placement global (densidad objetivo [format %.2f $densidad])"
global_placement -density $densidad

paso "3/6 Resizing y buffering con parásitos estimados"
estimate_parasitics -placement
repair_design

paso "3/6 Placement detallado (legalizar)"
detailed_placement
check_placement -verbose

# ---- Lo que hay que ver ---------------------------------------------
set taps    [cuenta_celdas sky130_fd_sc_hd__tapvpwrvgnd_1]
set endcaps [cuenta_nombres PHY_*]
set cel     [area_celdas]
set uso     [expr {100.0 * $cel / [area_core]}]
estimate_parasitics -placement
set wns [peor_slack max]
puts "  · tapcells: $taps   endcaps: $endcaps"
puts [format "  · utilización real (con celdas físicas): %.1f %%" $uso]
puts [format "  · peor slack de setup (estimado): %.3f ns" $wns]
metricas 3_place [list util $UTIL densidad $densidad tapcells $taps endcaps $endcaps \
                   celdas [llength [[ord::get_db_block] getInsts]] area_celdas_um2 $cel \
                   util_real $uso wns_ns $wns]

guarda_etapa 3_place
