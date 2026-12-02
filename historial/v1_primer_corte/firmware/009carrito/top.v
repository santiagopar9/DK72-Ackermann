// top.v
// Modulo principal: une el driver del ADS1115, el decodificador del
// joystick, la logica combinacional de los dos ejes, y el PWM de
// velocidad, y los conecta a los pines fisicos de la Tang Nano 9K.

module top (
    input  wire clk,          // 27 MHz, oscilador de la placa (pin 52)
    input  wire rst_n,        // boton S2, activo en bajo (pin 3)
    input  wire en_general,   // interruptor fisico ON/OFF (pin 41)
    input  wire limite_izq,   // final de carrera izquierdo (pin 35)
    input  wire limite_der,   // final de carrera derecho   (pin 40)
    input  wire encoder_a_trasero,
    input  wire encoder_b_trasero,
    input  wire encoder_a_delantero,
    input  wire encoder_b_delantero,

    inout  wire sda,          // I2C hacia el ADS1115 (pin 28)
    output wire scl,          // I2C hacia el ADS1115 (pin 27)

    output wire in1_trasero,  // al L298N            (pin 29)
    output wire in2_trasero,  // al L298N            (pin 30)
    output wire ena_trasero,  // PWM velocidad        (pin 25)

    output wire in3_delantero, // al L298N            (pin 26)
    output wire in4_delantero, // al L298N            (pin 33)
    output wire enb_delantero, // PWM direccion        (pin 34)

    // -------- LEDs de debug: muestran en vivo lo que decide el
    // decodificador del joystick, sin pasar por motores ni mecanica.
    // Usan 4 de los 6 LEDs integrados de la Tang Nano 9K (activos en
    // bajo, por eso se invierten en el assign de mas abajo).
    output wire led_izq,  // pin 11 -- prendido = sw_izq activo
    output wire led_der,  // pin 13 -- prendido = sw_der activo
    output wire led_f,    // pin 14 -- prendido = sw_f (adelante) activo
    output wire led_r     // pin 15 -- prendido = sw_r (reversa) activo
);

    wire rst = ~rst_n;

    // en_general esta cableado con pull-up + switch a GND (igual que los
    // finales de carrera). Eso significa que un cable desconectado se lee
    // como 1. Si "1" significara directamente "sistema encendido", un cable
    // suelto dejaria el carro habilitado por accidente -- justo al reves de
    // lo que se quiere en un interruptor de seguridad. Por eso se invierte
    // aqui: "en" real queda en 1 solo cuando el switch fisico conecta el
    // pin a GND a proposito. Con el cable desconectado, en=0 (apagado) de
    // forma segura.
    wire en = ~en_general;

    // -------- lectura del joystick por I2C --------
    wire [15:0] joy_x, joy_y;
    wire        joy_data_valid;

    i2c_ads1115 lector_joystick (
        .clk        (clk),
        .rst        (rst),
        .sda        (sda),
        .scl        (scl),
        .joy_x      (joy_x),
        .joy_y      (joy_y),
        .data_valid (joy_data_valid)
    );

    // -------- decodificar el joystick a señales digitales --------
    wire sw_izq, sw_der, sw_f, sw_r;
    wire [1:0] speed_in;

    // CENTER_X/DEADZONE_X y CENTER_Y/DEADZONE_Y se calibran por separado
    // con los valores reales medidos en tu joystick (ver instrucciones).
    // Placeholder mientras mides: ajusta estos 4 numeros con los valores
    // reales de tu joystick antes de la siguiente prueba.
    joystick_decoder #(
        .CENTER_X   (16'd13000),
        .DEADZONE_X (16'd1500),
        .CENTER_Y   (16'd13000),
        .DEADZONE_Y (16'd1500)
    ) decodificador (
        .joy_x    (joy_x),
        .joy_y    (joy_y),
        .sw_izq   (sw_izq),
        .sw_der   (sw_der),
        .sw_f     (sw_f),
        .sw_r     (sw_r),
        .speed_in (speed_in)
    );

    // LEDs de debug -- activos en bajo, por eso se invierten
    assign led_izq = ~sw_izq;
    assign led_der = ~sw_der;
    assign led_f   = ~sw_f;
    assign led_r   = ~sw_r;

    // -------- eje trasero: traccion --------
    wire [1:0] speed_out;

    eje_trasero_sentido trasero_sentido (
        .en   (en),
        .sw_f (sw_f),
        .sw_r (sw_r),
        .in1  (in1_trasero),
        .in2  (in2_trasero)
    );

    eje_trasero_velocidad trasero_velocidad (
        .en        (en),
        .speed_in  (speed_in),
        .speed_out (speed_out)
    );

    // truco de replicacion: repite los 2 bits de velocidad 4 veces para
    // llenar un PWM de 8 bits (00->0, 01->85, 10->170, 11->255)
    pwm pwm_trasero (
        .clk     (clk),
        .duty    ({4{speed_out}}),
        .pwm_out (ena_trasero)
    );

    // -------- eje delantero: direccion --------
    eje_delantero_sentido delantero_sentido (
        .en         (en),
        .sw_izq     (sw_izq),
        .sw_der     (sw_der),
        .limite_izq (limite_izq),
        .limite_der (limite_der),
        .in1        (in3_delantero),
        .in2        (in4_delantero)
    );

    // -------- encoders de los dos motores --------
    wire [15:0] enc_count_trasero, enc_count_delantero;
    wire        enc_step_trasero,  enc_step_delantero; // no se usan aun, solo declarados

    quad_decoder #(.WIDTH(16)) decoder_trasero (
        .clk        (clk),
        .rst_n      (rst_n),
        .enc_a      (encoder_a_trasero),
        .enc_b      (encoder_b_trasero),
        .count      (enc_count_trasero),
        .step_pulse (enc_step_trasero)
    );

    quad_decoder #(.WIDTH(16)) decoder_delantero (
        .clk        (clk),
        .rst_n      (rst_n),
        .enc_a      (encoder_a_delantero),
        .enc_b      (encoder_b_delantero),
        .count      (enc_count_delantero),
        .step_pulse (enc_step_delantero)
    );

    // el motor de direccion se mueve a velocidad REDUCIDA y fija (no a
    // maxima potencia): el mecanismo Ackermann de palanca+bielas solo
    // tiene 36 grados de recorrido total (+-18 grados), asi que ir a full
    // velocidad arriesga golpear el tope mecanico antes de que el motor
    // alcance a frenar tras activarse el final de carrera.
    localparam [1:0] VELOCIDAD_DIRECCION = 2'b01; // ~33% de potencia (00=quieto, 01=lenta, 10=media, 11=full)

    pwm pwm_delantero (
        .clk     (clk),
        .duty    ({4{VELOCIDAD_DIRECCION}}),
        .pwm_out (enb_delantero)
    );

endmodule
