// =====================================================================
//  eq_contador.v  ·  Miter: RTL contra netlist del contador (sesión 4)
//  Las mismas entradas a los dos; el solver busca una diferencia.
// =====================================================================
module eq_contador (input wire clk, input wire rst_n, input wire servir);
    wire [3:0] c_rtl, c_net;
    wire       d_rtl, d_net;

    contador_rtl     rtl (.clk(clk), .rst_n(rst_n), .servir(servir), .cuenta(c_rtl), .docena(d_rtl));
    contador_churros net (.clk(clk), .rst_n(rst_n), .servir(servir), .cuenta(c_net), .docena(d_net));

    reg f_started = 1'b0;
    always @(posedge clk) f_started <= 1'b1;
    always @(posedge clk) if (!f_started) assume (!rst_n);

    always @(posedge clk)
        if (f_started) assert ({c_rtl, d_rtl} == {c_net, d_net});
endmodule
