`timescale 1ns/1ps

module tb_eje_delantero_sentido;

    reg en, sw_izq, sw_der, limite_izq, limite_der;
    wire in1, in2;

    eje_delantero_sentido dut (
        .en         (en),
        .sw_izq     (sw_izq),
        .sw_der     (sw_der),
        .limite_izq (limite_izq),
        .limite_der (limite_der),
        .in1        (in1),
        .in2        (in2)
    );

    integer i;

    initial begin
        $dumpfile("tb_eje_delantero_sentido.vcd");
        $dumpvars(0, tb_eje_delantero_sentido);

        for (i = 0; i < 32; i = i + 1) begin
            {en, sw_izq, sw_der, limite_izq, limite_der} = i[4:0];
            #10;
        end

        $finish;
    end

endmodule
