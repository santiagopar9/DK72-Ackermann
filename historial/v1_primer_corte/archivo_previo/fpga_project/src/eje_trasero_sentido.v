module eje_trasero_sentido (
    input  wire en,
    input  wire sw_f,
    input  wire sw_r,
    output wire in1,
    output wire in2
);

    assign in1 = en & sw_f  & ~sw_r;
    assign in2 = en & ~sw_f & sw_r;

endmodule