module eje_trasero_velocidad (
    input  wire       en,
    input  wire [1:0] speed_in,
    output wire [1:0] speed_out
);

    assign speed_out[1] = en & speed_in[1];
    assign speed_out[0] = en & speed_in[0];

endmodule