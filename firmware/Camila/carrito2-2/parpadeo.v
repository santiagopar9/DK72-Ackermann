// parpadeo.v
// Generador de parpadeo generico: cuando "activo" esta en alto, la salida
// "pulso" alterna encendido/apagado a la frecuencia definida por FREQ_HZ.
// Se usa tanto para las luces direccionales (izq/der) como para el buzzer
// de reversa: un mismo modulo, instanciado varias veces con distinta
// frecuencia si hace falta.
module parpadeo #(
    parameter CLK_FREQ = 27_000_000,
    parameter FREQ_HZ  = 2   // veces por segundo que parpadea completo (on+off)
)(
    input  wire clk,
    input  wire rst_n,
    input  wire activo,   // 1 = debe estar parpadeando; 0 = salida siempre apagada
    output reg  pulso
);
    localparam integer MEDIO_PERIODO = CLK_FREQ / (FREQ_HZ * 2);
    reg [31:0] contador = 0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            contador <= 0;
            pulso    <= 1'b0;
        end else if (!activo) begin
            // si no esta activo, se queda apagado y el contador en cero,
            // para que siempre arranque el parpadeo "en fase" al activarse
            contador <= 0;
            pulso    <= 1'b0;
        end else if (contador >= MEDIO_PERIODO - 1) begin
            contador <= 0;
            pulso    <= ~pulso;
        end else begin
            contador <= contador + 1'b1;
        end
    end
endmodule
