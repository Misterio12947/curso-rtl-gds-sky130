# salidas_churros.tcl · Del layout de la sesión 5 al netlist ruteado que lee el STA
#  Entra: ../../sesion5/ejemplos/build/5_route.odb (make pnr de la sesión 5)
#  Sale:  build/churros_pnr.v  (con los buffers de reloj del CTS)
read_db ../../sesion5/ejemplos/build/5_route.odb
write_verilog build/churros_pnr.v
puts "==> build/churros_pnr.v"
