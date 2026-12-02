module eje_delantero_posicion (
    input  wire limite_izq,
    input  wire limite_der,
    output wire puede_izq,
    output wire puede_der
);

    assign puede_izq = ~limite_izq;
    assign puede_der = ~limite_der;

endmodule