# churros.sdc · Restricciones del contador de churros (ejemplo de la sesión 5)
# El mismo reloj del curso: 20 ns (50 MHz)
create_clock -name clk -period 20 [get_ports clk]
set_input_delay  4 -clock clk [get_ports servir]
set_output_delay 4 -clock clk [get_ports {cuenta[*] docena}]
set_false_path -from [get_ports rst_n]
