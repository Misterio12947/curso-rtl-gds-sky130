# def2gds.tcl · Magic: DEF ruteado -> GDS, y DRC de Magic sobre la celda top
#   magic -dnull -noconsole -rcfile $MAGICRC def2gds.tcl
drc off
gds readonly true
gds rescale false
lef read $env(TECHLEF)
gds read $env(CELLGDS)
def read build/contador_churros.def
load contador_churros
gds write build/contador_churros.gds
puts "GDS: build/contador_churros.gds"
drc style drc(full)
drc on
drc check
drc catchup
puts "DRC de Magic (celda top): [drc list count total]"
quit -noprompt
