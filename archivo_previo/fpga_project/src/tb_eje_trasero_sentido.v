`timescale 1ns/1ps

module tb_eje_trasero_sentido;

    reg  en, sw_f, sw_r;
    wire in1, in2;

    eje_trasero_sentido dut (
        .en   (en),
        .sw_f (sw_f),
        .sw_r (sw_r),
        .in1  (in1),
        .in2  (in2)
    );

    initial begin
        $dumpfile("tb_eje_trasero_sentido.vcd");
        $dumpvars(0, tb_eje_trasero_sentido);

        en = 0; sw_f = 0; sw_r = 0; #10;
        en = 0; sw_f = 0; sw_r = 1; #10;
        en = 0; sw_f = 1; sw_r = 0; #10;
        en = 0; sw_f = 1; sw_r = 1; #10;
        en = 1; sw_f = 0; sw_r = 0; #10;
        en = 1; sw_f = 0; sw_r = 1; #10;
        en = 1; sw_f = 1; sw_r = 0; #10;
        en = 1; sw_f = 1; sw_r = 1; #10;

        $finish;
    end

endmodule
