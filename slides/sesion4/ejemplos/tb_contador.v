`timescale 1ns / 1ps
// =====================================================================
//  tb_contador.v  ·  Testbench autoverificable del contador de churros
//  El mismo TB corre con el RTL (make sim) y con el netlist (make gls).
// =====================================================================
module tb_contador;
    reg  clk = 1'b0, rst_n = 1'b0, servir = 1'b0;
    wire [3:0] cuenta;
    wire       docena;
    integer errores = 0, docenas = 0, i;

    contador_churros dut (.clk(clk), .rst_n(rst_n), .servir(servir),
                          .cuenta(cuenta), .docena(docena));

    always #10 clk = ~clk;                        // reloj de 20 ns

    initial begin
        $dumpfile("contador.vcd");
        $dumpvars(0, tb_contador);
        #25 rst_n = 1'b1;
        for (i = 1; i <= 30; i = i + 1) begin     // 30 churros, con pausas
            @(negedge clk) servir = (i % 4 != 0);
            if (docena) docenas = docenas + 1;
            if (cuenta > 4'd11) begin
                $display("[%0t] FAIL: cuenta = %0d", $time, cuenta);
                errores = errores + 1;
            end
        end
        @(negedge clk) servir = 1'b0;
        if (docenas == 0) begin $display("FAIL: nunca hubo docena"); errores = errores + 1; end
        if (errores == 0) $display(">>> PASS: %0d docena(s) completa(s)", docenas);
        else              $display(">>> FAIL: %0d error(es)", errores);
        $finish;
    end
endmodule
