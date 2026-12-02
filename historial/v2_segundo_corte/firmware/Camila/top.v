// top.v (Segundo Corte) — Carrito Ackermann con Tang Nano 9K
// Integra: bus I2C compartido (ADS1115 + AS5600 + 2×VL53L0X + OLED) a
// traves del arbitro; control proporcional de lazo cerrado en direccion
// y traccion; joystick fisico + app de celular como fuentes de control
// (elegidas por switch); modo Manual/Auto; direccionales y buzzer.
//
// NOTA DE PINES: 6 señales nuevas de este corte (uart_rx, uart_tx,
// xshut_izquierdo, xshut_derecho, switch_fuente, buzzer) necesitan
// pines de la Tang Nano 9K que sean del banco de 3.3V normal -- NO usar
// los pines 10/11/13/14/15/16, que estan cableados a 1.8V (Banco 3,
// compartido con la PSRAM, ver Resumen_Proyecto_Carrito_FPGA.md,
// problema #5). De esos pines 1.8V si se reutilizan 2 para las
// direccionales (led_direccional_izq/der), porque son los LEDs
// integrados de la placa, ya pensados para esa tension.
//
// De las 6 señales que necesitan banco 3.3V: uart_rx y uart_tx pueden ir
// en los pines 35 y 40 (los que quedaron libres al quitar los finales
// de carrera). Las otras 4 (xshut_izquierdo, xshut_derecho,
// switch_fuente, buzzer) quedan con pines "por asignar": hay que
// revisar el pinout oficial de la Tang Nano 9K y completarlos en
// tangnano9k.cst antes de sintetizar para hardware real.

module top (
    input  wire clk,          // 27 MHz, oscilador de la placa (pin 52)
    input  wire rst_n,        // boton S2, activo en bajo (pin 3)
    // en_general ELIMINADO a proposito: el carro queda siempre habilitado
    // mientras la FPGA tenga alimentacion. Se pierde el corte de emergencia
    // por switch fisico -- decision consciente de Camila, no un descuido.

    // -------- I2C compartido: ADS1115 + AS5600 + 2×VL53L0X + OLED --------
    inout  wire sda,          // pin 28
    output wire scl,          // pin 27

    // -------- L298N --------
    output wire in1_trasero, output wire in2_trasero, output wire ena_trasero,   // traccion (pines 29,30,25)
    output wire in3_delantero, output wire in4_delantero, output wire enb_delantero, // direccion (pines 26,33,34)

    // -------- encoders --------
    input  wire encoder_a_trasero, input wire encoder_b_trasero,     // pines 42,51
    input  wire encoder_a_delantero, input wire encoder_b_delantero, // pines 53,54 (no se usa en el lazo de control; AS5600 ya da el angulo real)

    // -------- joystick fisico --------
    // (VX/VY van al ADS1115 externo, que habla I2C -- no ocupan pines propios de la FPGA)

    // -------- Bluetooth (HC-06) --------
    input  wire uart_rx,      // TX del HC-06 -> RX de la FPGA (pin 35, reutilizado)
    output wire uart_tx,      // RX del HC-06 <- TX de la FPGA (pin 40, reutilizado)

    // -------- anti-choques --------
    output wire xshut_izquierdo,  // PENDIENTE asignar pin (banco 3.3V)
    output wire xshut_derecho,    // PENDIENTE asignar pin (banco 3.3V)

    // -------- selector de fuente de control --------
    input  wire switch_fuente,    // 0=joystick fisico, 1=app — PENDIENTE asignar pin (banco 3.3V)

    // -------- señalizacion --------
    output wire led_direccional_izq,  // reutiliza LED integrado (pin 11, banco 1.8V, ya apto)
    output wire led_direccional_der,  // reutiliza LED integrado (pin 13, banco 1.8V, ya apto)
    output wire buzzer                // PENDIENTE asignar pin (banco 3.3V)
);

    // Sin switch general: el sistema siempre esta habilitado mientras la
    // FPGA tenga alimentacion (ver nota junto al puerto eliminado arriba).
    wire en = 1'b1;

    // =====================================================================
    // CAPA 1 + 1.5: bus I2C compartido
    // =====================================================================
    wire        m_start, m_busy, m_done, m_ack_error;
    wire [6:0]  m_slave_addr;
    wire [7:0]  m_reg_addr;
    wire        m_rw;
    wire [2:0]  m_num_bytes;
    wire [31:0] m_data_in, m_data_out;

    i2c_master_generico #(.CLK_FREQ(27_000_000), .I2C_FREQ(100_000), .MAX_BYTES(4)) u_i2c_master (
        .clk(clk), .rst_n(rst_n),
        .start(m_start), .slave_addr(m_slave_addr), .reg_addr(m_reg_addr),
        .rw(m_rw), .num_bytes(m_num_bytes), .data_in(m_data_in),
        .busy(m_busy), .done(m_done), .ack_error(m_ack_error), .data_out(m_data_out),
        .sda(sda), .scl(scl)
    );

    // lineas de cada cliente hacia el arbitro
    wire [6:0] ads_addr, as5600_addr, vlI_addr, vlD_addr, oled_addr;
    wire [7:0] ads_reg, as5600_reg, vlI_reg, vlD_reg, oled_reg;
    wire       ads_rw, as5600_rw, vlI_rw, vlD_rw, oled_rw;
    wire [2:0] ads_nb, as5600_nb, vlI_nb, vlD_nb, oled_nb;
    wire [31:0] ads_din, as5600_din, vlI_din, vlD_din, oled_din;
    wire        ads_done, as5600_done, vlI_done, vlD_done, oled_done;
    wire        ads_err, as5600_err, vlI_err, vlD_err, oled_err;
    wire [31:0] arb_data_out;

    i2c_arbitro #(.MAX_BYTES(4)) u_arbitro (
        .clk(clk), .rst_n(rst_n),
        .ads_slave_addr(ads_addr), .ads_reg_addr(ads_reg), .ads_rw(ads_rw), .ads_num_bytes(ads_nb), .ads_data_in(ads_din), .ads_done(ads_done), .ads_ack_error(ads_err),
        .as5600_slave_addr(as5600_addr), .as5600_reg_addr(as5600_reg), .as5600_rw(as5600_rw), .as5600_num_bytes(as5600_nb), .as5600_data_in(as5600_din), .as5600_done(as5600_done), .as5600_ack_error(as5600_err),
        .vlI_slave_addr(vlI_addr), .vlI_reg_addr(vlI_reg), .vlI_rw(vlI_rw), .vlI_num_bytes(vlI_nb), .vlI_data_in(vlI_din), .vlI_done(vlI_done), .vlI_ack_error(vlI_err),
        .vlD_slave_addr(vlD_addr), .vlD_reg_addr(vlD_reg), .vlD_rw(vlD_rw), .vlD_num_bytes(vlD_nb), .vlD_data_in(vlD_din), .vlD_done(vlD_done), .vlD_ack_error(vlD_err),
        .oled_slave_addr(oled_addr), .oled_reg_addr(oled_reg), .oled_rw(oled_rw), .oled_num_bytes(oled_nb), .oled_data_in(oled_din), .oled_done(oled_done), .oled_ack_error(oled_err),
        .data_out(arb_data_out),
        .m_start(m_start), .m_slave_addr(m_slave_addr), .m_reg_addr(m_reg_addr), .m_rw(m_rw), .m_num_bytes(m_num_bytes), .m_data_in(m_data_in),
        .m_busy(m_busy), .m_done(m_done), .m_ack_error(m_ack_error), .m_data_out(m_data_out)
    );

    // =====================================================================
    // CAPA 2: drivers de cada dispositivo I2C
    // =====================================================================
    wire [15:0] joy_x, joy_y;
    wire        joy_dato_valido;
    ads1115_driver #(.MAX_BYTES(4)) u_ads (
        .clk(clk), .rst_n(rst_n),
        .slave_addr(ads_addr), .reg_addr(ads_reg), .rw(ads_rw), .num_bytes(ads_nb), .data_in(ads_din),
        .done(ads_done), .data_out(arb_data_out),
        .joy_x(joy_x), .joy_y(joy_y), .dato_valido(joy_dato_valido)
    );

    wire [11:0] angulo_crudo;
    as5600_driver #(.MAX_BYTES(4)) u_as5600 (
        .clk(clk), .rst_n(rst_n),
        .slave_addr(as5600_addr), .reg_addr(as5600_reg), .rw(as5600_rw), .num_bytes(as5600_nb), .data_in(as5600_din),
        .done(as5600_done), .data_out(arb_data_out),
        .angulo_crudo(angulo_crudo)
    );
    wire signed [7:0] angulo_real;
    as5600_a_grados #(.CENTRO_CRUDO(12'd2048)) u_as5600_grados ( // CALIBRAR CENTRO_CRUDO
        .angulo_crudo(angulo_crudo), .angulo_grados(angulo_real)
    );

    wire izquierdo_listo;
    wire hab_izq, hab_der;
    vl53l0x_bringup #(.CLK_FREQ(27_000_000)) u_vl_bringup (
        .clk(clk), .rst_n(rst_n),
        .izquierdo_listo(izquierdo_listo),
        .xshut_izquierdo(xshut_izquierdo), .xshut_derecho(xshut_derecho),
        .habilitar_izquierdo(hab_izq), .habilitar_derecho(hab_der)
    );
    wire [15:0] distancia_izq_mm, distancia_der_mm;
    vl53l0x_driver #(.MAX_BYTES(4), .DIRECCION_ARRANQUE(7'h29), .DIRECCION_FINAL(7'h30), .REASIGNAR(1)) u_vl_izq (
        .clk(clk), .rst_n(rst_n), .habilitar(hab_izq),
        .slave_addr(vlI_addr), .reg_addr(vlI_reg), .rw(vlI_rw), .num_bytes(vlI_nb), .data_in(vlI_din),
        .done(vlI_done), .data_out(arb_data_out),
        .distancia_mm(distancia_izq_mm), .listo(izquierdo_listo)
    );
    vl53l0x_driver #(.MAX_BYTES(4), .DIRECCION_ARRANQUE(7'h29), .DIRECCION_FINAL(7'h29), .REASIGNAR(0)) u_vl_der (
        .clk(clk), .rst_n(rst_n), .habilitar(hab_der),
        .slave_addr(vlD_addr), .reg_addr(vlD_reg), .rw(vlD_rw), .num_bytes(vlD_nb), .data_in(vlD_din),
        .done(vlD_done), .data_out(arb_data_out),
        .distancia_mm(distancia_der_mm), .listo()
    );

    // =====================================================================
    // Bluetooth (HC-06): recepcion de comandos + envio de telemetria
    // =====================================================================
    wire [7:0] uart_dato_rx;
    wire       uart_dato_valido;
    uart_rx #(.CLK_FREQ(27_000_000), .BAUD(9600)) u_uart_rx (
        .clk(clk), .rst_n(rst_n), .rx(uart_rx),
        .dato(uart_dato_rx), .dato_valido(uart_dato_valido)
    );

    wire signed [7:0] angulo_uart, velocidad_uart;
    wire              modo_auto;
    protocolo_app u_protocolo (
        .clk(clk), .rst_n(rst_n),
        .dato(uart_dato_rx), .dato_valido(uart_dato_valido),
        .angulo_uart(angulo_uart), .velocidad_uart(velocidad_uart), .modo_auto(modo_auto)
    );

    wire [7:0] telem_dato;
    wire       telem_enviar, telem_ocupado;
    wire [7:0] velocidad_real_u8; // ver medidor_velocidad mas abajo
    wire signed [7:0] velocidad_real_signed = $signed(velocidad_real_u8); // cast aparte: $signed() en linea dentro de una conexion de puerto rompe la sintesis en Yosys (assert conocido del frontend)
    telemetria_tx #(.CLK_FREQ(27_000_000), .INTERVALO_MS(200)) u_telemetria (
        .clk(clk), .rst_n(rst_n),
        .velocidad_real(velocidad_real_signed), .angulo_real(angulo_real), .modo_auto(modo_auto),
        .dato(telem_dato), .enviar(telem_enviar), .ocupado(telem_ocupado)
    );
    uart_tx #(.CLK_FREQ(27_000_000), .BAUD(9600)) u_uart_tx (
        .clk(clk), .rst_n(rst_n),
        .dato(telem_dato), .enviar(telem_enviar), .tx(uart_tx), .ocupado(telem_ocupado)
    );

    // =====================================================================
    // Joystick fisico: decodificacion proporcional
    // =====================================================================
    wire signed [7:0] angulo_joystick, velocidad_joystick;
    joystick_decoder u_joystick (
        .joy_x(joy_x), .joy_y(joy_y),
        .angulo_setpoint(angulo_joystick), .velocidad_setpoint(velocidad_joystick)
    );

    // =====================================================================
    // Seleccion de fuente (joystick fisico / app) y de modo (Manual/Auto)
    // =====================================================================
    wire signed [7:0] angulo_manual, velocidad_manual;
    selector_fuente #(.WIDTH(8)) u_selector_fuente (
        .fuente(switch_fuente),
        .angulo_joystick(angulo_joystick), .velocidad_joystick(velocidad_joystick),
        .angulo_uart(angulo_uart), .velocidad_uart(velocidad_uart),
        .angulo_setpoint(angulo_manual), .velocidad_setpoint(velocidad_manual)
    );

    wire signed [7:0] angulo_auto, velocidad_auto;
    logica_auto #(.CLK_FREQ(27_000_000)) u_logica_auto (
        .clk(clk), .rst_n(rst_n), .modo_auto(modo_auto),
        .distancia_izq_mm(distancia_izq_mm), .distancia_der_mm(distancia_der_mm),
        .angulo_auto(angulo_auto), .velocidad_auto(velocidad_auto)
    );

    wire signed [7:0] angulo_final, velocidad_final;
    modo_selector #(.WIDTH(8)) u_modo_selector (
        .modo_auto(modo_auto),
        .angulo_manual(angulo_manual), .velocidad_manual(velocidad_manual),
        .angulo_auto(angulo_auto), .velocidad_auto(velocidad_auto),
        .angulo_final(angulo_final), .velocidad_final(velocidad_final)
    );

    // =====================================================================
    // Encoders y medicion de velocidad real (traccion)
    // =====================================================================
    wire [15:0] enc_count_trasero;
    wire        enc_step_trasero;
    quad_decoder #(.WIDTH(16)) u_decoder_trasero (
        .clk(clk), .rst_n(rst_n),
        .enc_a(encoder_a_trasero), .enc_b(encoder_b_trasero),
        .count(enc_count_trasero), .step_pulse(enc_step_trasero)
    );
    medidor_velocidad #(.CLK_FREQ(27_000_000), .VENTANA_MS(50)) u_medidor_velocidad (
        .clk(clk), .rst_n(rst_n),
        .step_pulse(enc_step_trasero), .velocidad(velocidad_real_u8)
    );

    // encoder delantero: se deja cableado por si se usa para telemetria
    // extra (ej. pulsos_a_grados.v), pero NO participa del lazo de
    // control de direccion -- eso ya lo resuelve el AS5600 directamente
    wire [15:0] enc_count_delantero;
    wire        enc_step_delantero;
    quad_decoder #(.WIDTH(16)) u_decoder_delantero (
        .clk(clk), .rst_n(rst_n),
        .enc_a(encoder_a_delantero), .enc_b(encoder_b_delantero),
        .count(enc_count_delantero), .step_pulse(enc_step_delantero)
    );

    // =====================================================================
    // Lazos de control (dirección y tracción)
    // =====================================================================
    wire ctrl_dir_in1, ctrl_dir_in2;
    wire [7:0] ctrl_dir_duty;
    control_direccion #(.WIDTH(8)) u_control_direccion (
        .angulo_setpoint(angulo_final), .angulo_real(angulo_real),
        .in1(ctrl_dir_in1), .in2(ctrl_dir_in2), .duty(ctrl_dir_duty)
    );

    // compuerta de seguridad: nunca dejar que el lazo de control siga
    // empujando mas alla del limite mecanico real, sin importar el setpoint
    wire puede_izq, puede_der;
    eje_delantero_posicion #(.LIMITE_GRADOS(8'sd20)) u_posicion_delantera (
        .angulo_real(angulo_real), .puede_izq(puede_izq), .puede_der(puede_der)
    );
    assign in3_delantero = en & ctrl_dir_in1 & puede_izq;
    assign in4_delantero = en & ctrl_dir_in2 & puede_der;

    pwm #(.WIDTH(8)) u_pwm_delantero (
        .clk(clk), .duty(ctrl_dir_duty), .pwm_out(enb_delantero)
    );

    wire ctrl_trac_in1, ctrl_trac_in2;
    wire [7:0] ctrl_trac_duty;
    control_traccion #(.WIDTH(8)) u_control_traccion (
        .velocidad_setpoint(velocidad_final), .velocidad_real(velocidad_real_u8),
        .in1(ctrl_trac_in1), .in2(ctrl_trac_in2), .duty(ctrl_trac_duty)
    );
    assign in1_trasero = en & ctrl_trac_in1;
    assign in2_trasero = en & ctrl_trac_in2;

    pwm #(.WIDTH(8)) u_pwm_trasero (
        .clk(clk), .duty(ctrl_trac_duty), .pwm_out(ena_trasero)
    );

    // =====================================================================
    // Señalizacion: direccionales y buzzer
    // =====================================================================
    localparam signed [7:0] UMBRAL_DIRECCIONAL = 8'sd5;
    parpadeo #(.CLK_FREQ(27_000_000), .FREQ_HZ(2)) u_direccional_izq (
        .clk(clk), .rst_n(rst_n),
        .activo(angulo_final < -UMBRAL_DIRECCIONAL),
        .pulso(led_direccional_izq)
    );
    parpadeo #(.CLK_FREQ(27_000_000), .FREQ_HZ(2)) u_direccional_der (
        .clk(clk), .rst_n(rst_n),
        .activo(angulo_final > UMBRAL_DIRECCIONAL),
        .pulso(led_direccional_der)
    );
    parpadeo #(.CLK_FREQ(27_000_000), .FREQ_HZ(3)) u_buzzer_reversa (
        .clk(clk), .rst_n(rst_n),
        .activo(velocidad_final < 8'sd0),
        .pulso(buzzer)
    );

    // =====================================================================
    // Pantalla OLED: muestra velocidad, angulo y modo en vivo
    // =====================================================================
    wire [7:0] vel_mostrar = velocidad_final[7] ? $unsigned(-velocidad_final) : $unsigned(velocidad_final); // magnitud para la barra
    oled_driver #(.MAX_BYTES(4)) u_oled (
        .clk(clk), .rst_n(rst_n),
        .slave_addr(oled_addr), .reg_addr(oled_reg), .rw(oled_rw), .num_bytes(oled_nb), .data_in(oled_din),
        .done(oled_done),
        .velocidad_mostrar(vel_mostrar), .angulo_mostrar(angulo_final), .modo_auto(modo_auto)
    );

endmodule
