// pwm.v
// Generador de PWM de 8 bits. Compara un contador que siempre esta corriendo
// contra el valor "duty" (0..255): mientras el contador sea menor, la salida
// esta en 1. Entre mas alto duty, mas tiempo pasa la salida en 1 por cada
// vuelta del contador -> mas "encendido" ve el motor en promedio.
module pwm #(
    parameter WIDTH = 8
)(
    input  wire             clk,
    input  wire [WIDTH-1:0] duty,
    output wire             pwm_out
);

    reg [WIDTH-1:0] contador = 0;

    always @(posedge clk) begin
        contador <= contador + 1'b1;
    end

    assign pwm_out = (contador < duty);

endmodule
