`timescale 1ns / 1ps
// =====================================================================
//  contador_churros.v  ·  Ejemplo de las sesiones 4 (Polvorón) y 5 (Tres leches)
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

    localparam [W-1:0] ULTIMO = 11;      // 0..11 = 12 churros

    assign docena = (cuenta == ULTIMO);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)      cuenta <= {W{1'b0}};
        else if (servir) cuenta <= docena ? {W{1'b0}} : cuenta + 1'b1;
    end

endmodule
