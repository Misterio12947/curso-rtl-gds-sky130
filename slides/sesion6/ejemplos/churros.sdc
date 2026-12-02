# churros.sdc · Restricciones del contador de churros (ejemplos de las sesiones 5 y 6)
# El mismo reloj del curso: 20 ns (50 MHz). En la demo de la sesión 6 el periodo
# se cambia en una COPIA (make sta PERIODO=10): este archivo no se toca.
set CLK_PERIOD 20.0
set IO_DELAY   4.0   ;# 20 % del periodo

create_clock -name clk -period $CLK_PERIOD [get_ports clk]
set_input_delay  $IO_DELAY -clock clk [get_ports servir]
set_output_delay $IO_DELAY -clock clk [get_ports {cuenta[*] docena}]
set_false_path -from [get_ports rst_n]
