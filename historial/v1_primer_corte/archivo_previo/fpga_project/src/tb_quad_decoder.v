`timescale 1ns/1ps
// tb_quad_decoder.v
//
// Simula una secuencia de pulsos de cuadratura: primero gira "hacia adelante"
// 8 pasos completos, luego "hacia atras" 3 pasos. Verifica que el contador
// del quad_decoder termine exactamente en 8 - 3 = 5.

module tb_quad_decoder;

    reg  clk = 0;
    reg  rst_n = 0;
    reg  a = 0, b = 0;
    wire [15:0] count;
    wire        step_pulse;

    quad_decoder #(.WIDTH(16)) dut (
        .clk        (clk),
        .rst_n      (rst_n),
        .enc_a      (a),
        .enc_b      (b),
        .count      (count),
        .step_pulse (step_pulse)
    );

    always #10 clk = ~clk; // ~50MHz, no importa la frecuencia exacta para esta prueba

    // Un "paso adelante": recorre 00 -> 01 -> 11 -> 10 -> 00
    task paso_adelante;
        begin
            {a,b} = 2'b01; repeat (4) @(posedge clk);
            {a,b} = 2'b11; repeat (4) @(posedge clk);
            {a,b} = 2'b10; repeat (4) @(posedge clk);
            {a,b} = 2'b00; repeat (4) @(posedge clk);
        end
    endtask

    // Un "paso atras": recorre 00 -> 10 -> 11 -> 01 -> 00
    task paso_atras;
        begin
            {a,b} = 2'b10; repeat (4) @(posedge clk);
            {a,b} = 2'b11; repeat (4) @(posedge clk);
            {a,b} = 2'b01; repeat (4) @(posedge clk);
            {a,b} = 2'b00; repeat (4) @(posedge clk);
        end
    endtask

    integer i;

    initial begin
        $dumpfile("tb_quad_decoder.vcd");
        $dumpvars(0, tb_quad_decoder);

        rst_n = 0;
        repeat (4) @(posedge clk);
        rst_n = 1;
        repeat (4) @(posedge clk);

        $display("--- Girando 8 pasos hacia adelante ---");
        for (i = 0; i < 8; i = i + 1) paso_adelante;
        $display("count tras 8 adelante = %0d (esperado: 8)", count);

        $display("--- Girando 3 pasos hacia atras ---");
        for (i = 0; i < 3; i = i + 1) paso_atras;
        $display("count tras 3 atras = %0d (esperado: 5)", count);

        if (count == 5)
            $display("EXITO: el contador quedo exactamente en 5");
        else
            $display("REVISAR: se esperaba 5, dio %0d", count);

        $finish;
    end

endmodule
