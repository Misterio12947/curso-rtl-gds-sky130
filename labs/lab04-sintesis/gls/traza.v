// =====================================================================
//  traza.v  ·  Bitácora de las luces para comparar RTL contra netlist (lab04)
//  NO LO MODIFIQUES: make entrega revisa que esté igual que en el curso.
//
//  Es un segundo módulo "top" que se compila junto al testbench: no toca
//  tu TB. En cada flanco de BAJADA del reloj (a la mitad del ciclo, cuando
//  las salidas ya se asentaron) escribe una línea:
//        <tiempo en ps> <rst_n> <rojo><amarillo><verde>
//  make gls corre el mismo TB dos veces (con tu RTL y con el netlist) y
//  compara las dos bitácoras renglón por renglón.
//
//  `TB    = nombre del módulo del testbench (tb_semaphore, tb_ped_req)
//  `TRAZA = archivo de salida (entre comillas)
// =====================================================================
`timescale 1ns / 1ps
module traza;
    integer f;
    initial f = $fopen(`TRAZA);
    always @(negedge `TB.clk)
        $fdisplay(f, "%0t %b %b%b%b", $time, `TB.rst_n, `TB.red, `TB.yellow, `TB.green);
endmodule
