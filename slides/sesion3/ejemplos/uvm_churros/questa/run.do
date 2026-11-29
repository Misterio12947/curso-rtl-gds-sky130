#-------------------------------------------------------------------------------
# run.do · Lo que hace vsim en modo batch (lo llama el Makefile)
#   $wave_mode = none | wlf | qwavedb     $ucdb_name = nombre del UCDB
#-------------------------------------------------------------------------------
onbreak {resume}

if {$wave_mode eq "wlf"} {
    log -r /*
}

# run_test() termina con $finish: -onexit guarda la cobertura aunque vsim salga ahí
coverage save -onexit ${ucdb_name}.ucdb

run -all
quit -f
