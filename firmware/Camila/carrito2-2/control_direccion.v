// control_direccion.v
// Lazo de control proporcional para el eje de direccion: compara el
// angulo deseado (setpoint, con signo: negativo = izquierda, positivo =
// derecha) contra el angulo real medido por el AS5600, y ajusta el PWM
// del motor de direccion para reducir el error a cero. Esto es lo que
// hace que "mover un poquito el joystick = girar un poquito la
// direccion", en vez del ON/OFF del Corte 1.
//
// El "Kp" se implementa como un corrimiento de bits (division entre
// potencias de 2, vía KP_SHIFT) en lugar de una multiplicacion, para que
// sea facil de ajustar sin depender de un multiplicador de hardware.
// Mas KP_SHIFT = respuesta mas suave / menos agresiva.
module control_direccion #(
    parameter WIDTH      = 8,
    parameter TOLERANCIA = 8'd2,   // error minimo para considerar "ya llego" (evita vibrar en el punto exacto)
    parameter KP_SHIFT   = 2,
    parameter DUTY_MIN   = 8'd60,  // duty minimo para vencer la friccion del motor y que si se mueva
    parameter DUTY_MAX   = 8'd180  // duty maximo permitido para el motor de direccion (ver Nota de seguridad en top.v)
)(
    input  wire signed [WIDTH-1:0] angulo_setpoint,
    input  wire signed [WIDTH-1:0] angulo_real,
    output wire                    in1,   // sentido: hacia la izquierda
    output wire                    in2,   // sentido: hacia la derecha
    output reg  [7:0]              duty   // PWM hacia enb_delantero
);
    wire signed [WIDTH:0] error     = angulo_setpoint - angulo_real; // 1 bit extra para no desbordar
    wire signed [WIDTH:0] error_abs = error[WIDTH] ? -error : error;

    wire fuera_de_tolerancia = (error_abs > TOLERANCIA);

    // error negativo (real > setpoint) -> gira a un lado; positivo -> al otro.
    // OJO: revisar en las pruebas con osciloscopio que in1/in2 correspondan
    // a izquierda/derecha reales segun el cableado del L298N -- si estan
    // invertidos, solo hay que intercambiar estas dos lineas.
    assign in1 = fuera_de_tolerancia & error[WIDTH];
    assign in2 = fuera_de_tolerancia & ~error[WIDTH];

    wire [7:0] duty_prop = error_abs[7:0] >> KP_SHIFT;

    always @(*) begin
        if (!fuera_de_tolerancia) begin
            duty = 8'd0;
        end else if (duty_prop < DUTY_MIN) begin
            duty = DUTY_MIN;
        end else if (duty_prop > DUTY_MAX) begin
            duty = DUTY_MAX;
        end else begin
            duty = duty_prop;
        end
    end
endmodule
