`timescale 1ns/1ps

module tb_eje_trasero_velocidad;

    reg        en;
    reg  [1:0] speed_in;
    wire [1:0] speed_out;

    eje_trasero_velocidad dut (
        .en        (en),
        .speed_in  (speed_in),
        .speed_out (speed_out)
    );

    integer i;

    initial begin
        $dumpfile("tb_eje_trasero_velocidad.vcd");
        $dumpvars(0, tb_eje_trasero_velocidad);

        for (i = 0; i < 8; i = i + 1) begin
            {en, speed_in} = i[2:0];
            #10;
        end

        $finish;
    end

endmodule
