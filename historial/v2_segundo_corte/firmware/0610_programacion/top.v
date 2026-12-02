// top.v (Segundo Corte) — Carrito Ackermann con Tang Nano 9K
// Integra: bus I2C compartido (ADS1115 + AS5600 + 2×VL53L0X + OLED) a
// traves del arbitro; control proporcional en direccion y traccion;
// joystick fisico + app de celular como fuentes de control (elegidas por
// switch); modo Manual/Auto; direccionales y buzzer.
//
// ================= CAMBIOS DE ESTA REVISION (depuracion) =================
//  1. as5600_a_grados recibe clk/rst_n: autocalibra el centro al
//     arrancar. PROCEDIMIENTO: centrar la direccion a mano y RECIEN AHI
//     presionar reset (S2). Esa posicion queda como el cero.
//  2. ESCALA_ANGULO del joystick bajada de 90 a 18 grados: el recorrido
//     mecanico real es ~20 grados; pedir 90 hacia que el lazo nunca
//     entrara en tolerancia y el motor empujara contra el tope sin parar.
//  3. El angulo que llega por la app (+-127) se escala a +-18 grados
//     antes de entrar a selector_fuente, por la misma razon.
//  4. DUTY_MIN se MANTIENEN en 110 (direccion) y 160 (traccion): son los
//     valores ya validados contra la friccion real. Bajarlos hacia que
//     los motores no arrancaran. Lo que arregla el ON/OFF es la ganancia
//     de los modulos de control, no el piso.
//  5. Las direccionales vuelven a mirar angulo_final en vez del joystick
//     crudo, para que tambien funcionen manejando por app.
//  6. CAUSA DE FONDO DE QUE NADA I2C FUNCIONARA: cada driver expone
//     ahora una señal "quiere" hacia el arbitro, en alto solo cuando de
//     verdad espera su transaccion. Antes el arbitro les reejecutaba la
//     transaccion vieja mientras esperaban -- al ADS1115 le reiniciaba la
//     conversion sin parar (joystick siempre en basura), a los VL53L0X
//     les hablaba apagados, y al OLED le mandaba pasos fuera de
//     secuencia. Ver i2c_arbitro.v para el detalle.
//  7. VALIDACION POR ACK EN TODA LA CADENA DE SENSORES. Ningun dato se
//     usa si el dispositivo no contesto. Esto cierra tres agujeros que
//     hacian que el carro se moviera solo al arrancar:
//       - joy_x/joy_y arrancaban en 0 y joystick_decoder resta el centro
//         (10006), asi que un 0 se leia como joystick DESVIADO A FONDO.
//         Ahora los setpoints quedan en 0 hasta tener lecturas validas.
//       - angulo_crudo en 0 daba angulo_real = +127 permanente y el motor
//         de direccion empujaba sin parar. Ahora la direccion queda
//         BLOQUEADA hasta tener un angulo confiable.
//       - el modo Auto arrancaba con distancias en 0 mm (= obstaculo
//         pegado). Ahora queda bloqueado hasta que ambos VL53L0X midan.
//
// NOTA DE PINES: las señales de este corte usan pines del banco de 3.3V.
// NO usar 10/11/13/14/15/16, cableados a 1.8V (Banco 3, con la PSRAM).
// Los pines 54, 55 y 56 son del grupo SSPI: hay que activar
// Project -> Configuration -> Dual-Purpose Pin -> "Use SSPI as regular IO".

module top (
    input  wire clk,          // 27 MHz, oscilador de la placa (pin 52)
    input  wire rst_n,        // boton S2, activo en bajo (pin 3)
    // en_general ELIMINADO a proposito: el carro queda siempre habilitado
    // mientras la FPGA tenga alimentacion. Se pierde el corte de
    // emergencia por switch fisico -- decision consciente, no un descuido.

    // -------- I2C compartido: ADS1115 + AS5600 + 2×VL53L0X + OLED --------
    inout  wire sda,          // pin 28
    output wire scl,          // pin 27

    // -------- L298N --------
    output wire in1_trasero, output wire in2_trasero, output wire ena_trasero,      // traccion (29,30,25)
    output wire in3_delantero, output wire in4_delantero, output wire enb_delantero, // direccion (26,33,34)

    // -------- encoders --------
    input  wire encoder_a_trasero, input wire encoder_b_trasero,     // pines 42,51
    input  wire encoder_a_delantero, input wire encoder_b_delantero, // pines 53,54 (no participan del lazo: el AS5600 da el angulo real)

    // -------- Bluetooth (HC-06) --------
    input  wire uart_rx,      // TX del HC-06 -> RX de la FPGA (pin 35)
    output wire uart_tx,      // RX del HC-06 <- TX de la FPGA (pin 40)

    // -------- anti-choques --------
    output wire xshut_izquierdo,  // pin 36
    output wire xshut_derecho,    // pin 37

    // -------- selector de fuente de control --------
    input  wire switch_fuente,    // pin 38. 0=joystick fisico, 1=app (PULL_MODE=UP: sin switch queda en app)

    // -------- DEBUG TEMPORAL --------
    output wire debug_joy_atras,  // eje Y del joystick: 1 = reversa -- pin 41

    // -------- señalizacion --------
    output wire led_direccional_izq,  // LED EXTERNO con resistencia de 330 ohm (pin 55)
    output wire led_direccional_der,  // LED EXTERNO con resistencia de 330 ohm (pin 56)
    output wire buzzer                // pin 39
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
        .busy(m_busy), .done(m_done), .ack_error(m_ack_error), .ack_etapa(), .data_out(m_data_out),
        .sda(sda), .scl(scl)
    );

    // lineas de cada cliente hacia el arbitro
    wire [6:0] ads_addr, as5600_addr, vlI_addr, vlD_addr;
    wire [7:0] ads_reg, as5600_reg, vlI_reg, vlD_reg;
    wire       ads_rw, as5600_rw, vlI_rw, vlD_rw;
    wire [2:0] ads_nb, as5600_nb, vlI_nb, vlD_nb;
    wire [31:0] ads_din, as5600_din, vlI_din, vlD_din;
    wire        ads_quiere, as5600_quiere, vlI_quiere, vlD_quiere;
    wire        ads_done, as5600_done, vlI_done, vlD_done;
    wire        oled_done_nc, oled_err_nc;  // el arbitro los entrega aunque no se usen
    wire        ads_err, as5600_err, vlI_err, vlD_err;
    wire [31:0] arb_data_out;

    // El canal del ADS1115 queda AMARRADO EN CERO. El joystick fisico se
    // elimino, asi que ese chip ni siquiera esta conectado -- pero el
    // driver seguia pidiendo el bus, y el arbitro es rotativo estricto:
    // le daba 1 de cada 4 turnos para interrogar un chip que no existe.
    // Cada intento fallaba, pero gastaba su turno completo (~400 us).
    //
    // Quitarlo le devuelve ese 25% del bus a los VL53L0X, que son los que
    // de verdad lo necesitan: cada uno gasta ~231 transacciones I2C solo
    // en inicializarse, y arrancan en secuencia. Eso es lo que hacia que
    // el modo Auto tardara en habilitarse.
    i2c_arbitro #(.MAX_BYTES(4)) u_arbitro (
        .clk(clk), .rst_n(rst_n),
        .ads_quiere(1'b0), .ads_slave_addr(7'd0), .ads_reg_addr(8'd0), .ads_rw(1'b0), .ads_num_bytes(3'd0), .ads_data_in(32'd0), .ads_done(ads_done), .ads_ack_error(ads_err),
        .as5600_quiere(as5600_quiere), .as5600_slave_addr(as5600_addr), .as5600_reg_addr(as5600_reg), .as5600_rw(as5600_rw), .as5600_num_bytes(as5600_nb), .as5600_data_in(as5600_din), .as5600_done(as5600_done), .as5600_ack_error(as5600_err),
        .vlI_quiere(vlI_quiere), .vlI_slave_addr(vlI_addr), .vlI_reg_addr(vlI_reg), .vlI_rw(vlI_rw), .vlI_num_bytes(vlI_nb), .vlI_data_in(vlI_din), .vlI_done(vlI_done), .vlI_ack_error(vlI_err),
        .vlD_quiere(vlD_quiere), .vlD_slave_addr(vlD_addr), .vlD_reg_addr(vlD_reg), .vlD_rw(vlD_rw), .vlD_num_bytes(vlD_nb), .vlD_data_in(vlD_din), .vlD_done(vlD_done), .vlD_ack_error(vlD_err),
        .oled_quiere(1'b0), .oled_slave_addr(7'd0), .oled_reg_addr(8'd0), .oled_rw(1'b0), .oled_num_bytes(3'd0), .oled_data_in(32'd0), .oled_done(oled_done_nc), .oled_ack_error(oled_err_nc),
        .data_out(arb_data_out),
        .m_start(m_start), .m_slave_addr(m_slave_addr), .m_reg_addr(m_reg_addr), .m_rw(m_rw), .m_num_bytes(m_num_bytes), .m_data_in(m_data_in),
        .m_busy(m_busy), .m_done(m_done), .m_ack_error(m_ack_error), .m_data_out(m_data_out)
    );

    // =====================================================================
    // CAPA 2: drivers de cada dispositivo I2C
    // =====================================================================
    wire [15:0] joy_x, joy_y;
    wire        joy_dato_valido;   // pulso por cada eje actualizado
    wire        joy_validos;       // 1 = X e Y tienen lecturas confiables
    ads1115_driver #(.MAX_BYTES(4)) u_ads (
        .clk(clk), .rst_n(rst_n),
        .quiere(ads_quiere), .slave_addr(ads_addr), .reg_addr(ads_reg), .rw(ads_rw), .num_bytes(ads_nb), .data_in(ads_din),
        .done(ads_done), .ack_error(ads_err), .data_out(arb_data_out),
        .joy_x(joy_x), .joy_y(joy_y), .dato_valido(joy_dato_valido), .datos_validos(joy_validos)
    );

    wire [11:0] angulo_crudo;
    wire        angulo_crudo_valido;
    as5600_driver #(.MAX_BYTES(4)) u_as5600 (
        .clk(clk), .rst_n(rst_n),
        .quiere(as5600_quiere), .slave_addr(as5600_addr), .reg_addr(as5600_reg), .rw(as5600_rw), .num_bytes(as5600_nb), .data_in(as5600_din),
        .done(as5600_done), .ack_error(as5600_err), .data_out(arb_data_out),
        .angulo_crudo(angulo_crudo), .dato_valido(angulo_crudo_valido)
    );

    // Autocalibra el centro con la primera lectura VALIDA tras el reset.
    // "direccion_lista" cae si el sensor deja de contestar.
    wire signed [7:0] angulo_real;
    wire              direccion_lista;
    as5600_a_grados #(.CENTRO_CRUDO(12'd2048)) u_as5600_grados (
        .clk(clk), .rst_n(rst_n),
        .angulo_crudo(angulo_crudo), .valido(angulo_crudo_valido),
        .angulo_grados(angulo_real), .listo(direccion_lista)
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
    wire        vlI_valida, vlD_valida;
    vl53l0x_driver #(.MAX_BYTES(4), .DIRECCION_ARRANQUE(7'h29), .DIRECCION_FINAL(7'h30), .REASIGNAR(1)) u_vl_izq (
        .clk(clk), .rst_n(rst_n), .habilitar(hab_izq),
        .quiere(vlI_quiere), .slave_addr(vlI_addr), .reg_addr(vlI_reg), .rw(vlI_rw), .num_bytes(vlI_nb), .data_in(vlI_din),
        .done(vlI_done), .ack_error(vlI_err), .data_out(arb_data_out),
        .distancia_mm(distancia_izq_mm), .listo(izquierdo_listo), .medicion_valida(vlI_valida), .paso_max(), .ultimo_dato()
    );
    vl53l0x_driver #(.MAX_BYTES(4), .DIRECCION_ARRANQUE(7'h29), .DIRECCION_FINAL(7'h29), .REASIGNAR(0)) u_vl_der (
        .clk(clk), .rst_n(rst_n), .habilitar(hab_der),
        .quiere(vlD_quiere), .slave_addr(vlD_addr), .reg_addr(vlD_reg), .rw(vlD_rw), .num_bytes(vlD_nb), .data_in(vlD_din),
        .done(vlD_done), .ack_error(vlD_err), .data_out(arb_data_out),
        .distancia_mm(distancia_der_mm), .listo(), .medicion_valida(vlD_valida), .paso_max(), .ultimo_dato()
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

    // SEGURIDAD: el modo Auto solo se permite si AMBOS VL53L0X estan
    // midiendo de verdad. Sin esto, con los sensores mudos las distancias
    // valen 0 mm -- que la logica interpreta como "obstaculo pegado" y
    // dispara el retroceso apenas arranca.
    wire auto_permitido = modo_auto & vlI_valida & vlD_valida;

    // La app manda el angulo en +-127, pero el mecanismo solo llega a
    // +-20 grados. Sin este escalado el lazo pide un angulo imposible,
    // nunca entra en tolerancia y el motor empuja sin parar.
    wire signed [15:0] ang_uart_esc16   = ($signed(angulo_uart) * 16'sd18) >>> 7;
    wire signed [7:0]  angulo_uart_grad = ang_uart_esc16[7:0];

    wire [7:0] telem_dato;
    wire       telem_enviar, telem_ocupado;
    wire [7:0] velocidad_real_u8; // ver medidor_velocidad mas abajo
    wire signed [7:0] velocidad_real_signed = $signed(velocidad_real_u8); // cast aparte: $signed() en linea dentro de una conexion de puerto rompe la sintesis en Yosys
    telemetria_tx #(.CLK_FREQ(27_000_000), .INTERVALO_MS(200)) u_telemetria (
        .clk(clk), .rst_n(rst_n),
        .velocidad_real(velocidad_real_signed), .angulo_real(angulo_real), .modo_auto(auto_permitido),
        // banderas de estado: sin pantalla, esto es lo unico que dice
        // por que la direccion no se mueve o por que el modo Auto no entra
        .direccion_lista(direccion_lista),
        .vl_izq_valida(vlI_valida), .vl_der_valida(vlD_valida),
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
    // CALIBRADO: centro real medido con multimetro (~1.25V en reposo).
    // Con PGA=+-4.096V del ADS1115: codigo = (1.25/4.096)*32768 = ~10006.
    // ESCALA_ANGULO en 18 grados = recorrido mecanico real.
    // El centro ya NO es un parametro fijo: se autocalibra promediando
    // las primeras 16 lecturas validas. DEJAR EL JOYSTICK QUIETO Y
    // CENTRADO al encender o al presionar reset.
    wire joystick_calibrado;
    joystick_decoder #(
        .DEADZONE(8'd4),
        .RANGO_SHIFT(6),
        .ESCALA_ANGULO(8'sd18),
        .ESCALA_VELOCIDAD(8'sd100)
    ) u_joystick (
        .clk(clk), .rst_n(rst_n),
        .joy_x(joy_x), .joy_y(joy_y), .muestra_valida(joy_dato_valido),
        .angulo_setpoint(angulo_joystick), .velocidad_setpoint(velocidad_joystick),
        .calibrado(joystick_calibrado)
    );

    // SEGURIDAD: hasta que el ADS1115 entregue lecturas validas de AMBOS
    // ejes, el joystick se reporta CENTRADO. Sin esto, joy_x/joy_y en 0
    // se interpretan como desviacion a fondo (porque el decoder resta el
    // centro 10006) y el carro arranca solo.
    wire joystick_ok = joy_validos & joystick_calibrado;
    wire signed [7:0] angulo_joystick_seguro    = joystick_ok ? angulo_joystick    : 8'sd0;
    wire signed [7:0] velocidad_joystick_seguro = joystick_ok ? velocidad_joystick : 8'sd0;

    // DEBUG TEMPORAL: pin 41 muestra el eje Y del joystick ya validado:
    // 1 = moviendo a reversa, 0 = adelante o centro.
    assign debug_joy_atras = velocidad_joystick_seguro[7];

    // =====================================================================
    // Seleccion de fuente (joystick fisico / app) y de modo (Manual/Auto)
    // =====================================================================
    wire signed [7:0] angulo_manual, velocidad_manual;
    selector_fuente #(.WIDTH(8)) u_selector_fuente (
        .fuente(switch_fuente),
        .angulo_joystick(angulo_joystick_seguro), .velocidad_joystick(velocidad_joystick_seguro),
        .angulo_uart(angulo_uart_grad), .velocidad_uart(velocidad_uart),
        .angulo_setpoint(angulo_manual), .velocidad_setpoint(velocidad_manual)
    );

    wire signed [7:0] angulo_auto, velocidad_auto;
    logica_auto #(.CLK_FREQ(27_000_000)) u_logica_auto (
        .clk(clk), .rst_n(rst_n), .modo_auto(auto_permitido),
        .distancia_izq_mm(distancia_izq_mm), .distancia_der_mm(distancia_der_mm),
        .angulo_auto(angulo_auto), .velocidad_auto(velocidad_auto)
    );

    // =====================================================================
    // SEGURIDAD: pediste Auto -> la app deja de mandar, pase lo que pase
    // =====================================================================
    // SINTOMA: en modo Auto el control de la app seguia moviendo el carro.
    //
    // CAUSA: el selector usa "auto_permitido", que exige los DOS VL53L0X
    // midiendo. Si un sensor se caia un instante, auto_permitido bajaba a
    // 0 y el selector volvia al toque a los setpoints MANUALES -- los
    // ultimos que hubiera mandado la app. No es que Auto dejara pasar el
    // control: es que Auto se estaba cayendo y nadie se daba cuenta.
    //
    // ARREGLO: si el usuario PIDIO Auto (byte 0xFE) pero los sensores no
    // estan listos, los setpoints manuales se fuerzan a cero. El carro se
    // queda quieto en vez de arrancar solo con un valor viejo de la app.
    // Para volver a manejarlo hay que pedir Manual explicitamente (0xFD).
    wire auto_pedido_sin_sensores = modo_auto & ~auto_permitido;

    wire signed [7:0] angulo_manual_seguro    = auto_pedido_sin_sensores ? 8'sd0 : angulo_manual;
    wire signed [7:0] velocidad_manual_seguro = auto_pedido_sin_sensores ? 8'sd0 : velocidad_manual;

    wire signed [7:0] angulo_final, velocidad_final;
    modo_selector #(.WIDTH(8)) u_modo_selector (
        .modo_auto(auto_permitido),
        .angulo_manual(angulo_manual_seguro), .velocidad_manual(velocidad_manual_seguro),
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
    // extra, pero NO participa del lazo de control de direccion -- eso ya
    // lo resuelve el AS5600 directamente
    wire [15:0] enc_count_delantero;
    wire        enc_step_delantero;
    quad_decoder #(.WIDTH(16)) u_decoder_delantero (
        .clk(clk), .rst_n(rst_n),
        .enc_a(encoder_a_delantero), .enc_b(encoder_b_delantero),
        .count(enc_count_delantero), .step_pulse(enc_step_delantero)
    );

    // =====================================================================
    // Lazos de control (direccion y traccion)
    // =====================================================================
    wire ctrl_dir_in1, ctrl_dir_in2;
    wire [7:0] ctrl_dir_duty;
    // DUTY_MIN en 110: piso ya validado contra la friccion real. Con la
    // ganancia x2 del modulo corregido, el duty recorre 110..180 de forma
    // proporcional al error.
    // NOTA: si el motor se dispara sin parar hacia un lado, el sentido
    // esta invertido -> intercambiar in1/in2 dentro de control_direccion.v
    // GRADOS_POR_SEG es la rampa del setpoint: bajalo si la direccion se
    // siente brusca desde la app, subelo si responde muy lento.
    // TOLERANCIA subida de 2 a 5 grados: con el iman descentrado, la
    // lectura del AS5600 tiembla varios grados aunque la direccion este
    // quieta. Con tolerancia de 2 ese temblor cruzaba el umbral y el
    // motor arrancaba solo, se pasaba, volvia -- el "se mueve solo" sin
    // obstaculo. Con 5 el ruido ya no alcanza a dispararlo.
    //
    // Es una MITIGACION, no el arreglo: cuesta precision de posicion.
    // Cuando el iman quede bien montado, bajala otra vez a 2 o 3.
    control_direccion #(.WIDTH(8), .DUTY_MIN(8'd110), .GRADOS_POR_SEG(25), .TOLERANCIA(8'd5)) u_control_direccion (
        .clk(clk), .rst_n(rst_n),
        .angulo_setpoint(angulo_final), .angulo_real(angulo_real),
        .in1(ctrl_dir_in1), .in2(ctrl_dir_in2), .duty(ctrl_dir_duty)
    );

    // compuerta de seguridad: nunca dejar que el lazo siga empujando mas
    // alla del limite mecanico real, sin importar el setpoint
    wire puede_izq, puede_der;
    eje_delantero_posicion #(.LIMITE_GRADOS(8'sd20)) u_posicion_delantera (
        .angulo_real(angulo_real), .puede_izq(puede_izq), .puede_der(puede_der)
    );

    // =====================================================================
    // DIRECCION EN LAZO ABIERTO -- provisional, hasta montar el AS5600
    // =====================================================================
    // El lazo cerrado necesita que el AS5600 este FIJO mirando un iman
    // FIJO en la punta del eje de direccion. Mientras eso no este armado,
    // el angulo que reporta no corresponde a la posicion real y el lazo
    // se vuelve inestable: el motor persigue un numero que no significa
    // nada. Eso es lo que se veia como "se mueve solo" y "se vuelve loco".
    //
    // Con LAZO_ABIERTO en 1, el control de la app va DIRECTO al motor:
    // el signo del angulo da el sentido y su magnitud da el duty. No se
    // usa el AS5600 para nada. Se pierde precision de posicion -- el carro
    // no "va a 12 grados", solo "gira a la izquierda mientras lo pidas" --
    // pero el motor, el puente H y la app si se pueden probar.
    //
    // CUANDO TERMINES LA PARTE MECANICA: pon esto en 1'b0 y vuelve el
    // lazo cerrado, que es el que de verdad posiciona la direccion.
    localparam LAZO_ABIERTO = 1'b1;

    // --- PROTECCION DE LA CREMALLERA (solo hace falta en lazo abierto) ---
    // Sin realimentacion de posicion, nada impide que el motor empuje la
    // cremallera contra su tope mecanico y se quede ahi forzando. Este
    // contador corta el motor despues de MS_MAX_EMPUJE empujando seguido;
    // se rearma al soltar el control o al cambiar de sentido.
    localparam integer MS_MAX_EMPUJE = 800;
    localparam integer CICLOS_MAX_EMPUJE = (27_000_000 / 1000) * MS_MAX_EMPUJE;

    wire signed [7:0] dir_abierta   = angulo_final;
    wire [7:0]        dir_magnitud  = dir_abierta[7] ? (-dir_abierta) : dir_abierta;
    wire              dir_pide_izq  = LAZO_ABIERTO & dir_abierta[7]  & (dir_magnitud > 8'd3);
    wire              dir_pide_der  = LAZO_ABIERTO & ~dir_abierta[7] & (dir_magnitud > 8'd3);
    wire              dir_empujando = dir_pide_izq | dir_pide_der;

    reg        dir_cortado = 1'b0;
    reg        dir_sentido = 1'b0;   // ultimo sentido pedido
    reg [31:0] cnt_empuje  = 0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            dir_cortado <= 1'b0; cnt_empuje <= 0; dir_sentido <= 1'b0;
        end else if (!dir_empujando || (dir_pide_izq != dir_sentido)) begin
            // solto el control, o cambio de sentido: se rearma
            dir_cortado <= 1'b0;
            cnt_empuje  <= 0;
            dir_sentido <= dir_pide_izq;
        end else if (cnt_empuje >= CICLOS_MAX_EMPUJE - 1) begin
            dir_cortado <= 1'b1;      // lleva demasiado empujando: cortar
        end else begin
            cnt_empuje <= cnt_empuje + 1'b1;
        end
    end

    wire dir_abierta_ok = dir_empujando & ~dir_cortado;

    // --- lazo cerrado (el definitivo, cuando el AS5600 este montado) ---
    // SEGURIDAD: el motor solo se energiza si el AS5600 ya esta calibrado
    // Y respondiendo. Sin angulo confiable, moverlo seria a ciegas.
    wire direccion_habilitada = en & direccion_lista;

    assign in3_delantero = LAZO_ABIERTO ? (dir_abierta_ok & dir_pide_izq)
                                        : (direccion_habilitada & ctrl_dir_in1 & puede_izq);
    assign in4_delantero = LAZO_ABIERTO ? (dir_abierta_ok & dir_pide_der)
                                        : (direccion_habilitada & ctrl_dir_in2 & puede_der);

    // en lazo abierto el duty sale de la magnitud del control de la app,
    // mapeada al rango util del motor (110..200)
    wire [15:0] duty_abierto_calc = 16'd110 + ((dir_magnitud * 16'd90) >> 7);
    wire [7:0]  duty_abierto = dir_empujando ? duty_abierto_calc[7:0] : 8'd0;

    pwm #(.WIDTH(8)) u_pwm_delantero (
        .clk(clk), .duty(LAZO_ABIERTO ? duty_abierto : ctrl_dir_duty), .pwm_out(enb_delantero)
    );

    wire ctrl_trac_in1, ctrl_trac_in2;
    wire [7:0] ctrl_trac_duty;
    // DUTY_MIN en 160: piso ya validado (con menos, el motor no vence la
    // friccion). El modulo mapea el setpoint directo al duty, recorriendo
    // 160..255 proporcionalmente.
    control_traccion #(.WIDTH(8), .DUTY_MIN(8'd160)) u_control_traccion (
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

    wire pulso_dir_izq, pulso_dir_der;
    parpadeo #(.CLK_FREQ(27_000_000), .FREQ_HZ(2)) u_direccional_izq (
        .clk(clk), .rst_n(rst_n),
        .activo(angulo_final < -UMBRAL_DIRECCIONAL),
        .pulso(pulso_dir_izq)
    );
    parpadeo #(.CLK_FREQ(27_000_000), .FREQ_HZ(2)) u_direccional_der (
        .clk(clk), .rst_n(rst_n),
        .activo(angulo_final > UMBRAL_DIRECCIONAL),
        .pulso(pulso_dir_der)
    );

    // =====================================================================
    // LOS LEDS HACEN DOBLE OFICIO
    // =====================================================================
    // Al quitar la pantalla no quedo ninguna forma de ver POR QUE el modo
    // Auto no arranca. Y ahora que el carro se queda quieto en vez de
    // volver a obedecer la app, quedarse sin diagnostico es peor.
    //
    // Solucion: cuando pediste Auto pero los sensores no estan listos
    // -- el unico momento en que las direccionales no hacen falta, porque
    // el carro esta detenido -- los LEDs se convierten en indicadores:
    //
    //     LED izquierdo FIJO  = el VL53L0X IZQUIERDO esta midiendo
    //     LED derecho   FIJO  = el VL53L0X DERECHO   esta midiendo
    //
    //     los dos apagados  -> ninguno mide: bus I2C o alimentacion
    //     uno encendido     -> ese sirve, el otro no
    //     los dos encendidos pero el carro quieto -> se acaban de validar,
    //                          Auto entra en el proximo ciclo
    //
    // En cualquier otro momento son las direccionales de siempre.
    // -----------------------------------------------------------------
    // MODO DIAGNOSTICO -- ponlo en 0 cuando el carro ya funcione
    // -----------------------------------------------------------------
    // En 1, los LEDs y el buzzer dejan de ser direccionales y pasan a
    // reportar el estado interno SIN AMBIGUEDAD:
    //
    //   LED izquierdo  = el VL53L0X IZQUIERDO esta midiendo
    //   LED derecho    = el VL53L0X DERECHO   esta midiendo
    //   BUZZER pitando = llego el byte 0xFE, o sea la app SI pidio Auto
    //
    // El buzzer es la pieza que faltaba: sin el, dos LEDs apagados podian
    // significar "los sensores no miden" O "la app nunca pidio Auto", y
    // no habia forma de distinguirlo.
    localparam MODO_DIAGNOSTICO = 1'b1;

    wire tono_diag = cnt_tono_diag[23];
    reg [23:0] cnt_tono_diag = 0;
    always @(posedge clk) cnt_tono_diag <= cnt_tono_diag + 1'b1;

    assign led_direccional_izq = MODO_DIAGNOSTICO ? vlI_valida
                               : (auto_pedido_sin_sensores ? vlI_valida : pulso_dir_izq);
    assign led_direccional_der = MODO_DIAGNOSTICO ? vlD_valida
                               : (auto_pedido_sin_sensores ? vlD_valida : pulso_dir_der);
    wire pulso_reversa;
    parpadeo #(.CLK_FREQ(27_000_000), .FREQ_HZ(3)) u_buzzer_reversa (
        .clk(clk), .rst_n(rst_n),
        .activo(velocidad_final < 8'sd0),
        .pulso(pulso_reversa)
    );
    // en diagnostico el buzzer dice si la app pidio Auto (byte 0xFE)
    assign buzzer = MODO_DIAGNOSTICO ? (modo_auto & tono_diag) : pulso_reversa;

    // =====================================================================
    // Pantalla OLED: ELIMINADA
    // =====================================================================
    // El OLED se retiro del montaje. Toda la informacion que mostraba
    // (velocidad, angulo real, setpoint y modo) ahora sale por la
    // telemetria Bluetooth, que ademas agrega tres banderas de estado
    // que la pantalla no daba.
    //
    // Su turno en el arbitro I2C queda amarrado en cero mas arriba, asi
    // que el bus ya no gasta ciclos en el. Con eso quedan solo cuatro
    // clientes activos: ADS1115 (sin uso), AS5600 y los dos VL53L0X.
    //
    // Para volver a ponerla: devolver las conexiones del canal oled_* del
    // arbitro y reinstanciar oled_driver.v con esas mismas señales.

endmodule
