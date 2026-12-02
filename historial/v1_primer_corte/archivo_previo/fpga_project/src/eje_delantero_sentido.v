module eje_delantero_sentido (
    input  wire en,
    input  wire sw_izq,
    input  wire sw_der,
    input  wire limite_izq,
    input  wire limite_der,
    output wire in1,
    output wire in2
);

    // Solo activa in1/in2 si "en" está activo, se presiona el switch y NO se topó el límite
    assign in1 = en && sw_izq && limite_izq;
    assign in2 = en && sw_der && limite_der;

endmodule