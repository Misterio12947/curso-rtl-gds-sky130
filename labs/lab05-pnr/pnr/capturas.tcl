# =====================================================================
#  capturas.tcl · Una imagen de una etapa, sin abrir ventanas (make capturas)
#  OpenROAD carga un solo .odb por proceso: make capturas lo llama una vez
#  por imagen:
#    QT_QPA_PLATFORM=offscreen FOTO=3_place openroad -no_init -exit pnr/capturas.tcl
#  Variables: RUN, FOTO (1_floorplan ... 5_route, 5_congestion), SALIDA
# =====================================================================
source pnr/comun.tcl

set foto $::env(FOTO)
set odb  [expr {$foto eq "5_congestion" ? "5_route" : $foto}]
abre_etapa $odb.odb [expr {[lsearch {4_cts 5_route} $odb] >= 0}]

# Todo el die, 900 píxeles de ancho
set d [[ord::get_db_block] getDieArea]
set area [list [um [$d xMin]] [um [$d yMin]] [um [$d xMax]] [um [$d yMax]]]

# Qué se ve en cada imagen (los nombres son los del panel Display Control de la GUI)
set ver {}
switch $foto {
  1_floorplan { set ver {{Rows/unithd true}} }
  2_pdn       { set ver {{Nets/Signal false}} }
  3_place     { set ver {{Nets/Power false} {Nets/Ground false} {"Heat Maps/Placement Density" true}} }
  4_cts       { set ver {{Nets/Signal false} {Nets/Power false} {Nets/Ground false}
                         {Instances/StdCells/Combinational false} {Instances/Physical/Fill\ cell false} {Instances/Physical/Endcap false} {Instances/Physical/Welltap false}} }
  5_route     { set ver {{Nets/Power false} {Nets/Ground false}} }
  5_congestion {
    set_routing_layers -signal met1-met5 -clock met1-met5
    set_global_routing_layer_adjustment met1-met5 0.3
    global_route
    set ver {{Nets/Signal false} {Nets/Power false} {Nets/Ground false} {Nets/Clock false} {Instances/Physical/Fill\ cell false} {Instances/Physical/Endcap false} {Instances/Physical/Welltap false} {"Heat Maps/Routing Congestion" true}}
  }
}
# La rejilla de sitios solo se ve en el floorplan
if {$foto ne "1_floorplan"} { lappend ver {Rows/unithd false} }
set opciones {}
foreach v $ver { lappend opciones -display_option $v }

save_image -area $area -width 900 {*}$opciones $::env(SALIDA)/$foto.png
puts "==> $::env(SALIDA)/$foto.png"
