module eje_delantero_posicion (
    input  wire limite_izq,
    input  wire limite_der,
    output wire puede_izq,
    output wire puede_der
);

    // limite_izq/limite_der: pull-up + NC hacia GND (mismo patron que
    // en_general). En reposo (sin tocar el limite) leen 1, al activarse
    // (topar el limite fisico) leen 0. "puede_X" debe ser 1 mientras NO
    // se ha topado el limite -- por eso va SIN invertir.
    assign puede_izq = limite_izq;
    assign puede_der = limite_der;

endmodule