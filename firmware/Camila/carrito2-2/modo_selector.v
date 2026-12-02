// modo_selector.v
// Elige si el setpoint final que llega a los lazos de control viene del
// modo Manual (joystick fisico o PC, ya resuelto por selector_fuente.v) o
// del modo Auto (logica_auto.v, evasion de obstaculos con el VL53L0X).
// "modo_auto" tambien viene de un switch fisico o de un comando por UART.
module modo_selector #(
    parameter WIDTH = 8
)(
    input  wire                    modo_auto,   // 0 = Manual, 1 = Auto
    input  wire signed [WIDTH-1:0] angulo_manual,
    input  wire signed [WIDTH-1:0] velocidad_manual,
    input  wire signed [WIDTH-1:0] angulo_auto,
    input  wire signed [WIDTH-1:0] velocidad_auto,
    output wire signed [WIDTH-1:0] angulo_final,
    output wire signed [WIDTH-1:0] velocidad_final
);
    assign angulo_final    = modo_auto ? angulo_auto    : angulo_manual;
    assign velocidad_final = modo_auto ? velocidad_auto : velocidad_manual;
endmodule
