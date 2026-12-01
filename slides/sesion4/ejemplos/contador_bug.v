`timescale 1ns / 1ps
// =====================================================================
//  contador_bug.v  ·  (BUG a propósito) Ejemplo de la teoría de la sesión 4 (Polvorón)
//  Cuenta los churros que se sirven y avisa cuando se completa la docena.
//  W = ancho del contador (parámetro): sirve para ver cómo crece el área.
//
//  Desde esta carpeta:  make help
// =====================================================================
module contador_churros #(
    parameter integer W = 4              // bits del contador (mínimo 4)
)(
    input  wire         clk,
    input  wire         rst_n,           // reset asíncrono, activo en bajo
    input  wire         servir,          // se sirvió un churro
    output reg  [W-1:0] cuenta,          // churros de la docena actual
    output wire         docena           // 1 con el churro número 12
);

    localparam [W-1:0] ULTIMO = 10;      // BUG: avisa con el churro 11

    assign docena = (cuenta == ULTIMO);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)      cuenta <= {W{1'b0}};
        else if (servir) cuenta <= docena ? {W{1'b0}} : cuenta + 1'b1;
    end

endmodule
