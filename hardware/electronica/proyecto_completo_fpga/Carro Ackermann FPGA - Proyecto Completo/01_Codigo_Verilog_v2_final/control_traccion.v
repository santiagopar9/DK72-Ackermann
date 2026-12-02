// control_traccion.v
// Lazo de control proporcional para el eje de traccion: compara la
// velocidad deseada (setpoint, con signo: positivo = adelante, negativo =
// reversa) contra la velocidad real medida (medidor_velocidad.v, a partir
// de los pulsos del encoder), y ajusta el PWM del motor de traccion.
// Mismo principio que control_direccion.v: "mover un poquito el
// joystick/manubrio = avanzar un poquito", proporcional, no ON/OFF.
module control_traccion #(
    parameter WIDTH      = 8,
    parameter TOLERANCIA = 8'd2,
    parameter KP_SHIFT   = 1,
    parameter DUTY_MIN   = 8'd50,
    parameter DUTY_MAX   = 8'd255
)(
    input  wire signed [WIDTH-1:0] velocidad_setpoint, // con signo: + adelante, - reversa
    input  wire        [WIDTH-1:0] velocidad_real,     // magnitud (siempre positiva, de medidor_velocidad.v)
    output wire                    in1,   // sentido: adelante
    output wire                    in2,   // sentido: reversa
    output reg  [7:0]              duty
);
    wire adelante = (velocidad_setpoint > 0);
    wire reversa  = (velocidad_setpoint < 0);

    wire signed [WIDTH-1:0] setpoint_abs = adelante ? velocidad_setpoint :
                                            (reversa ? -velocidad_setpoint : {WIDTH{1'b0}});

    wire signed [WIDTH:0] error     = $signed({1'b0, setpoint_abs}) - $signed({1'b0, velocidad_real});
    wire signed [WIDTH:0] error_abs = error[WIDTH] ? -error : error;

    wire fuera_de_tolerancia = (error_abs > TOLERANCIA) && (adelante || reversa);

    assign in1 = adelante;
    assign in2 = reversa;

    wire [7:0] duty_prop = error_abs[7:0] >> KP_SHIFT;

    always @(*) begin
        if (!adelante && !reversa) begin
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
