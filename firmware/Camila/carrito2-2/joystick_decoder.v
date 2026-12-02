// joystick_decoder.v (actualizado — Segundo Corte)
// Convierte los dos numeros de 16 bits que entrega el ADS1115 (uno por
// eje del joystick fisico) en dos SETPOINTS CON SIGNO, proporcionales a
// cuanto se aleja el joystick del centro. Ya no entrega señales de 1 bit
// (sw_izq/sw_der/sw_f/sw_r) como en el Corte 1 -- ahora es "mover un
// poquito el joystick = pedir un angulo/velocidad chiquito", que es la
// base del control proporcional.
//
// La salida queda en el MISMO formato que usa selector_fuente.v (y de
// ahi los lazos de control): angulo_setpoint con signo (negativo =
// izquierda, positivo = derecha) y velocidad_setpoint con signo
// (negativo = reversa, positivo = adelante).
//
// IMPORTANTE: cada eje tiene su propio CENTER/DEADZONE/RANGO porque el
// joystick real no tiene el mismo comportamiento electrico en X que en
// Y (igual que en el Corte 1). RANGO_X/RANGO_Y y ESCALA_* son valores
// de partida -- calibrar con el joystick real igual que se hizo con
// CENTER_X/CENTER_Y en su momento.
module joystick_decoder #(
    parameter [15:0] CENTER_X   = 16'd13000,
    parameter [15:0] DEADZONE_X = 16'd1500,
    parameter [15:0] CENTER_Y   = 16'd13000,
    parameter [15:0] DEADZONE_Y = 16'd1500,
    parameter [15:0] RANGO_X    = 16'd13000, // distancia esperada del centro al extremo del joystick en X
    parameter [15:0] RANGO_Y    = 16'd13000, // lo mismo para Y
    parameter signed [7:0] ESCALA_ANGULO    = 8'sd90,  // setpoint de angulo (grados) en el extremo del joystick
    parameter signed [7:0] ESCALA_VELOCIDAD = 8'sd100  // setpoint de velocidad en el extremo del joystick
)(
    input  wire [15:0] joy_x,
    input  wire [15:0] joy_y,
    output reg  signed [7:0] angulo_setpoint,
    output reg  signed [7:0] velocidad_setpoint
);
    // -------- eje X: angulo de direccion --------
    wire dentro_deadzone_x = (joy_x > (CENTER_X - DEADZONE_X)) && (joy_x < (CENTER_X + DEADZONE_X));
    wire signed [16:0] diff_x     = $signed({1'b0, joy_x}) - $signed({1'b0, CENTER_X});
    wire signed [24:0] producto_x = diff_x * ESCALA_ANGULO;
    wire signed [24:0] valor_angulo_amplio =
        dentro_deadzone_x ? 25'sd0 : (producto_x / $signed({1'b0, RANGO_X}));

    // -------- eje Y: velocidad de traccion --------
    wire dentro_deadzone_y = (joy_y > (CENTER_Y - DEADZONE_Y)) && (joy_y < (CENTER_Y + DEADZONE_Y));
    wire signed [16:0] diff_y     = $signed({1'b0, joy_y}) - $signed({1'b0, CENTER_Y});
    wire signed [24:0] producto_y = diff_y * ESCALA_VELOCIDAD;
    wire signed [24:0] valor_vel_amplio =
        dentro_deadzone_y ? 25'sd0 : (producto_y / $signed({1'b0, RANGO_Y}));

    // Satura a 8 bits con signo (-128..127) por si el joystick real se
    // pasa un poco del rango esperado en RANGO_X/RANGO_Y
    always @(*) begin
        if (valor_angulo_amplio > 25'sd127)       angulo_setpoint = 8'sd127;
        else if (valor_angulo_amplio < -25'sd128) angulo_setpoint = -8'sd128;
        else                                       angulo_setpoint = valor_angulo_amplio[7:0];

        if (valor_vel_amplio > 25'sd127)          velocidad_setpoint = 8'sd127;
        else if (valor_vel_amplio < -25'sd128)    velocidad_setpoint = -8'sd128;
        else                                        velocidad_setpoint = valor_vel_amplio[7:0];
    end
endmodule
