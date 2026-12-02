// joystick_decoder.v
//
// Convierte los dos numeros de 16 bits que entrega el ADS1115 (uno por
// eje del joystick) en las señales digitales que ya diseñaste con
// Karnaugh: sw_izq, sw_der, sw_f, sw_r, speed_in.
//
// IMPORTANTE: cada eje tiene su propio CENTER y DEADZONE porque en la
// practica el joystick real no tiene el mismo rango electrico ni el
// mismo "centro" exacto en X que en Y. Calibralos con tu joystick real:
// mide (con el ADC o con multimetro en los pines VX/VY) el valor en
// reposo (centro) y en los dos extremos de cada eje por separado.

module joystick_decoder #(
    parameter [15:0] CENTER_X   = 16'd13000,
    parameter [15:0] DEADZONE_X = 16'd1500,
    parameter [15:0] CENTER_Y   = 16'd13000,
    parameter [15:0] DEADZONE_Y = 16'd1500,
    parameter [15:0] BAND2      = 16'd4000,
    parameter [15:0] BAND3      = 16'd7000
)(
    input  wire [15:0] joy_x,
    input  wire [15:0] joy_y,
    output wire         sw_izq,
    output wire         sw_der,
    output wire         sw_f,
    output wire         sw_r,
    output wire [1:0]   speed_in
);

    assign sw_izq = (joy_x < (CENTER_X - DEADZONE_X));
    assign sw_der = (joy_x > (CENTER_X + DEADZONE_X));

    assign sw_f = (joy_y > (CENTER_Y + DEADZONE_Y));
    assign sw_r = (joy_y < (CENTER_Y - DEADZONE_Y));

    wire [15:0] diff = (joy_y >= CENTER_Y) ? (joy_y - CENTER_Y) : (CENTER_Y - joy_y);

    assign speed_in = (diff >= BAND3) ? 2'b11 :
                       (diff >= BAND2) ? 2'b10 :
                       (diff >= DEADZONE_Y) ? 2'b01 : 2'b00;

endmodule
