// =====================================================================
//  eq_top.v  ·  Miter de equivalencia: RTL contra netlist (lab04, parte 5)
//  NO LO MODIFIQUES: make entrega revisa que esté igual que en el curso.
//
//  Es la misma idea que eqy o Formality: se ponen los dos diseños lado a
//  lado, con las MISMAS entradas, y se le pide al solver que demuestre que
//  las salidas nunca difieren. Si encuentra un caso en que difieren, da el
//  contraejemplo (igual que la Gelatina del lab03).
//
//    semaforo_rtl : tu RTL (make equiv lo renombra al leerlo)
//    semaforo     : el netlist de celdas SKY130 que sale de make netlist
// =====================================================================
module eq_top (input wire clk, input wire rst_n, input wire ped_req);

    wire r_rtl, y_rtl, g_rtl;
    wire r_net, y_net, g_net;

    semaforo_rtl rtl (.clk(clk), .rst_n(rst_n), .ped_req(ped_req),
                      .red(r_rtl), .yellow(y_rtl), .green(g_rtl));

    semaforo     net (.clk(clk), .rst_n(rst_n), .ped_req(ped_req),
                      .red(r_net), .yellow(y_net), .green(g_net));

    // arranque: reset activo el primer ciclo; luego el solver mueve rst_n y
    // ped_req como quiera (también puede dar resets a medio estado)
    reg f_started = 1'b0;
    always @(posedge clk) f_started <= 1'b1;
    always @(posedge clk) if (!f_started) assume (!rst_n);

    // propiedad: las luces del RTL y del netlist son SIEMPRE iguales
    always @(posedge clk)
        if (f_started) assert ({r_rtl, y_rtl, g_rtl} == {r_net, y_net, g_net});

endmodule
