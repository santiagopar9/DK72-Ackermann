// selector_fuente.v
// Elige de donde viene el setpoint de angulo y de velocidad: del joystick
// fisico (leido por el ADS1115 + joystick_decoder.v) o del programa de PC
// (recibido por UART). "fuente" es la señal del switch fisico de 2
// posiciones: 0 = joystick, 1 = PC.
module selector_fuente #(
    parameter WIDTH = 8
)(
    input  wire                    fuente,
    input  wire signed [WIDTH-1:0] angulo_joystick,
    input  wire signed [WIDTH-1:0] velocidad_joystick,
    input  wire signed [WIDTH-1:0] angulo_uart,
    input  wire signed [WIDTH-1:0] velocidad_uart,
    output wire signed [WIDTH-1:0] angulo_setpoint,
    output wire signed [WIDTH-1:0] velocidad_setpoint
);
    assign angulo_setpoint    = fuente ? angulo_uart    : angulo_joystick;
    assign velocidad_setpoint = fuente ? velocidad_uart : velocidad_joystick;
endmodule
