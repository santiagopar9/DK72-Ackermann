// vl53l0x_driver.v
// CAPA 2: cliente del arbitro I2C para UN sensor VL53L0X (laser ToF,
// anti-choques). Se instancia 2 veces (izquierdo y derecho) con
// parametros distintos -- ver vl53l0x_bringup.v para como se coordina
// el encendido de ambos sin que choquen en la misma direccion I2C.
//
// =====================================================================
// INICIALIZACION COMPLETA DE ST  (el cambio grande de esta version)
// =====================================================================
// SINTOMA QUE LO MOTIVO: en la prueba aislada, los dos sensores
// contestaban por I2C (hay ACK) pero NUNCA avisaban que tenian una
// medicion lista. El modo Auto quedaba bloqueado para siempre.
//
// CAUSA: el VL53L0X no mide con solo mandarle "SYSRANGE_START". Antes
// necesita la secuencia de inicializacion oficial de ST: DataInit,
// lectura y recorte del mapa de SPADs de referencia, ~80 registros de
// ajuste (DefaultTuningSettings), configuracion de la interrupcion y dos
// calibraciones de referencia (VHV y fase). La version anterior se
// saltaba todo eso a proposito, y el sensor simplemente no rangeaba.
//
// FUENTE: transcrita de VL53L0X::init() y startContinuous() de la
// biblioteca de Pololu (github.com/pololu/vl53l0x-arduino), que a su vez
// sigue la API oficial de ST (STSW-IMG005). Verificada byte por byte.
//
// COMO ESTA HECHA: en vez de ~160 estados sueltos, la secuencia vive en
// una TABLA DE MICROCODIGO (funcion rom, abajo): cada fila es una
// operacion {tipo, registro, valor}. Un interprete pequeño la recorre.
// Asi cada escritura queda en una linea legible y comparable contra la
// fuente original.
//
// DIFERENCIAS CONSCIENTES CON POLOLU:
//   * Prologo: al principio se escribe 0xFF=0x00 y 0x80=0x00. Si la
//     inicializacion se reintenta tras un fallo a mitad de camino, esto
//     devuelve el sensor a la pagina normal de registros. En un arranque
//     limpio son escrituras sin efecto (ya valen 0).
//   * El mapa de SPADs se lee y escribe BYTE A BYTE (6+6 operaciones) en
//     vez de en bloques. Las lecturas de 4 bytes nunca se probaron en
//     este maestro I2C; asi no se depende de ellas.
//   * Se omite el recalculo del "timing budget" despues de deshabilitar
//     MSRC y TCC (requiere aritmetica de timeouts muy pesada para
//     hardware). El sensor mide igual; cada medicion simplemente toma un
//     poco menos de los ~33 ms por defecto.
//   * Se usa medicion CONTINUA (back-to-back): una vez arrancada, el
//     sensor mide solo; aqui solo se pregunta si hay dato, se lee y se
//     limpia la interrupcion.
//
// -------- Correcciones anteriores que se conservan --------
//   * Señal "quiere" hacia el arbitro: alta SOLO mientras hay una
//     transaccion esperando ejecutarse (estado S_TX).
//   * "listo" y "medicion_valida" reflejan comunicacion REAL con ACK.
//   * Medicion lista = bits 2:0 de RESULT_INTERRUPT_STATUS (mascara
//     0x07), no solo el bit 0.
//
// LECTURAS DE DOS BYTES (hallazgo de depuracion)
// Este driver es el PRIMER dispositivo del proyecto que hace lecturas de
// UN SOLO byte: el AS5600 y el ADS1115 leen de a 2, y el OLED solo
// escribe. Justamente las lecturas de 1 byte son las que fallaban aqui
// (devolvian 0xFF, o sea, nadie manejando la linea de datos), mientras
// las escrituras si funcionaban.
// Por eso ahora cada lectura pide BYTES_LECTURA bytes (2 por defecto) y
// se queda solo con el primero. El VL53L0X autoincrementa el registro,
// asi que se lee tambien el siguiente y se descarta -- leer registros de
// este chip no tiene efectos secundarios.
// Si se comprueba que las lecturas de 1 byte si funcionan, basta con
// poner BYTES_LECTURA = 3'd1 para volver atras.
//
// SEÑAL NUEVA DE DIAGNOSTICO: "paso_max" = el paso mas alto de la tabla
// al que llego la inicializacion. Si todo va bien termina en 157 (FIN).
// Si se queda trabado, ese numero dice EXACTAMENTE donde:
//     0        -> el chip no contesta en absoluto (cableado, XSHUT, VCC)
//     2        -> contesta, pero no es un VL53L0X (ID distinto de 0xEE)
//     26       -> no termina la lectura de info de SPADs
//     140      -> no termina la calibracion VHV
//     145      -> no termina la calibracion de fase
//     157      -> inicializacion completa, midiendo
module vl53l0x_driver #(
    parameter MAX_BYTES          = 4,
    parameter [6:0] DIRECCION_ARRANQUE = 7'h29, // direccion de fabrica
    parameter [6:0] DIRECCION_FINAL    = 7'h29, // direccion final de ESTE sensor
    parameter       REASIGNAR          = 0,     // 1 = cambiar de direccion al arrancar
    parameter       CLK_FREQ           = 27_000_000,
    // Cuantos bytes pedir en cada lectura de 1 byte. Ver la nota
    // "LECTURAS DE DOS BYTES" en la cabecera: se piden 2 y se usa solo el
    // primero. Poner 3'd1 para volver al comportamiento anterior.
    parameter [2:0] BYTES_LECTURA      = 3'd2
)(
    input  wire clk,
    input  wire rst_n,
    input  wire habilitar,   // desde vl53l0x_bringup.v

    // hacia i2c_arbitro.v
    output wire                   quiere,
    output reg  [6:0]             slave_addr,
    output reg  [7:0]             reg_addr,
    output reg                    rw,
    output reg  [2:0]             num_bytes,
    output reg  [MAX_BYTES*8-1:0] data_in,
    input  wire                   done,
    input  wire                   ack_error,
    input  wire [MAX_BYTES*8-1:0] data_out,

    output reg  [15:0] distancia_mm,
    output reg          listo,            // 1 = el chip confirmo su identidad en su direccion final
    output reg          medicion_valida,  // 1 = distancia_mm viene de una medicion real con ACK
    output reg  [7:0]   paso_max,         // diagnostico: hasta donde llego la inicializacion
    output reg  [7:0]   ultimo_dato       // diagnostico: ultimo byte leido del sensor
);
    // =====================================================================
    // Tipos de operacion del microcodigo
    // =====================================================================
    localparam [3:0] OP_W     = 4'd0,  // escribir 1 byte: reg <= val
                     OP_OR    = 4'd1,  // leer-modificar-escribir: reg <= reg | val
                     OP_AND   = 4'd2,  // leer-modificar-escribir: reg <= reg & val
                     OP_POLL  = 4'd3,  // repetir lectura hasta que (reg & val) != 0
                     OP_RSTOP = 4'd4,  // leer reg y guardarlo como stop_variable
                     OP_WSTOP = 4'd5,  // escribir stop_variable en reg
                     OP_RSPAD = 4'd6,  // leer reg y guardarlo como info de SPADs
                     OP_RMAP  = 4'd7,  // leer 1 byte del mapa de SPADs (reg 0xB0..0xB5)
                     OP_WMAP  = 4'd8,  // escribir 1 byte del mapa de SPADs
                     OP_SPAD  = 4'd9,  // recortar el mapa (interno, sin I2C)
                     OP_RID   = 4'd12, // leer reg y exigir que valga val
                     OP_FIN   = 4'd15; // fin de la inicializacion

    // =====================================================================
    // TABLA DE MICROCODIGO: {operacion, registro, valor}
    // Generada a partir de VL53L0X::init() + startContinuous() de Pololu.
    // =====================================================================
    function [19:0] rom(input [7:0] i);
        begin
            case (i)
            // ---- Prologo: restaurar paginas de registros ----
            8'd0  : rom = {OP_W    , 8'hFF, 8'h00};
            8'd1  : rom = {OP_W    , 8'h80, 8'h00};
            // ---- Verificar que el chip sea un VL53L0X (ID 0xEE) ----
            8'd2  : rom = {OP_RID  , 8'hC0, 8'hEE};
            // ---- DataInit: I/O en modo 2V8 ----
            8'd3  : rom = {OP_OR   , 8'h89, 8'h01};
            8'd4  : rom = {OP_W    , 8'h88, 8'h00};
            8'd5  : rom = {OP_W    , 8'h80, 8'h01};
            8'd6  : rom = {OP_W    , 8'hFF, 8'h01};
            8'd7  : rom = {OP_W    , 8'h00, 8'h00};
            8'd8  : rom = {OP_RSTOP, 8'h91, 8'h00};
            8'd9  : rom = {OP_W    , 8'h00, 8'h01};
            8'd10 : rom = {OP_W    , 8'hFF, 8'h00};
            8'd11 : rom = {OP_W    , 8'h80, 8'h00};
            8'd12 : rom = {OP_OR   , 8'h60, 8'h12};
            8'd13 : rom = {OP_W    , 8'h44, 8'h00};
            8'd14 : rom = {OP_W    , 8'h45, 8'h20};
            8'd15 : rom = {OP_W    , 8'h01, 8'hFF};
            // ---- getSpadInfo: leer cantidad y tipo de SPADs de referencia ----
            8'd16 : rom = {OP_W    , 8'h80, 8'h01};
            8'd17 : rom = {OP_W    , 8'hFF, 8'h01};
            8'd18 : rom = {OP_W    , 8'h00, 8'h00};
            8'd19 : rom = {OP_W    , 8'hFF, 8'h06};
            8'd20 : rom = {OP_OR   , 8'h83, 8'h04};
            8'd21 : rom = {OP_W    , 8'hFF, 8'h07};
            8'd22 : rom = {OP_W    , 8'h81, 8'h01};
            8'd23 : rom = {OP_W    , 8'h80, 8'h01};
            8'd24 : rom = {OP_W    , 8'h94, 8'h6B};
            8'd25 : rom = {OP_W    , 8'h83, 8'h00};
            8'd26 : rom = {OP_POLL , 8'h83, 8'hFF};
            8'd27 : rom = {OP_W    , 8'h83, 8'h01};
            8'd28 : rom = {OP_RSPAD, 8'h92, 8'h00};
            8'd29 : rom = {OP_W    , 8'h81, 8'h00};
            8'd30 : rom = {OP_W    , 8'hFF, 8'h06};
            8'd31 : rom = {OP_AND  , 8'h83, 8'hFB};
            8'd32 : rom = {OP_W    , 8'hFF, 8'h01};
            8'd33 : rom = {OP_W    , 8'h00, 8'h01};
            8'd34 : rom = {OP_W    , 8'hFF, 8'h00};
            8'd35 : rom = {OP_W    , 8'h80, 8'h00};
            // ---- Leer el mapa de SPADs (6 bytes) ----
            8'd36 : rom = {OP_RMAP , 8'hB0, 8'h00};
            8'd37 : rom = {OP_RMAP , 8'hB1, 8'h00};
            8'd38 : rom = {OP_RMAP , 8'hB2, 8'h00};
            8'd39 : rom = {OP_RMAP , 8'hB3, 8'h00};
            8'd40 : rom = {OP_RMAP , 8'hB4, 8'h00};
            8'd41 : rom = {OP_RMAP , 8'hB5, 8'h00};
            // ---- set_reference_spads ----
            8'd42 : rom = {OP_W    , 8'hFF, 8'h01};
            8'd43 : rom = {OP_W    , 8'h4F, 8'h00};
            8'd44 : rom = {OP_W    , 8'h4E, 8'h2C};
            8'd45 : rom = {OP_W    , 8'hFF, 8'h00};
            8'd46 : rom = {OP_W    , 8'hB6, 8'hB4};
            // ---- Recortar el mapa a la cantidad de SPADs indicada ----
            8'd47 : rom = {OP_SPAD , 8'h00, 8'h00};
            // ---- Escribir el mapa recortado ----
            8'd48 : rom = {OP_WMAP , 8'hB0, 8'h00};
            8'd49 : rom = {OP_WMAP , 8'hB1, 8'h00};
            8'd50 : rom = {OP_WMAP , 8'hB2, 8'h00};
            8'd51 : rom = {OP_WMAP , 8'hB3, 8'h00};
            8'd52 : rom = {OP_WMAP , 8'hB4, 8'h00};
            8'd53 : rom = {OP_WMAP , 8'hB5, 8'h00};
            // ---- DefaultTuningSettings de ST (80 escrituras) ----
            8'd54 : rom = {OP_W    , 8'hFF, 8'h01};
            8'd55 : rom = {OP_W    , 8'h00, 8'h00};
            8'd56 : rom = {OP_W    , 8'hFF, 8'h00};
            8'd57 : rom = {OP_W    , 8'h09, 8'h00};
            8'd58 : rom = {OP_W    , 8'h10, 8'h00};
            8'd59 : rom = {OP_W    , 8'h11, 8'h00};
            8'd60 : rom = {OP_W    , 8'h24, 8'h01};
            8'd61 : rom = {OP_W    , 8'h25, 8'hFF};
            8'd62 : rom = {OP_W    , 8'h75, 8'h00};
            8'd63 : rom = {OP_W    , 8'hFF, 8'h01};
            8'd64 : rom = {OP_W    , 8'h4E, 8'h2C};
            8'd65 : rom = {OP_W    , 8'h48, 8'h00};
            8'd66 : rom = {OP_W    , 8'h30, 8'h20};
            8'd67 : rom = {OP_W    , 8'hFF, 8'h00};
            8'd68 : rom = {OP_W    , 8'h30, 8'h09};
            8'd69 : rom = {OP_W    , 8'h54, 8'h00};
            8'd70 : rom = {OP_W    , 8'h31, 8'h04};
            8'd71 : rom = {OP_W    , 8'h32, 8'h03};
            8'd72 : rom = {OP_W    , 8'h40, 8'h83};
            8'd73 : rom = {OP_W    , 8'h46, 8'h25};
            8'd74 : rom = {OP_W    , 8'h60, 8'h00};
            8'd75 : rom = {OP_W    , 8'h27, 8'h00};
            8'd76 : rom = {OP_W    , 8'h50, 8'h06};
            8'd77 : rom = {OP_W    , 8'h51, 8'h00};
            8'd78 : rom = {OP_W    , 8'h52, 8'h96};
            8'd79 : rom = {OP_W    , 8'h56, 8'h08};
            8'd80 : rom = {OP_W    , 8'h57, 8'h30};
            8'd81 : rom = {OP_W    , 8'h61, 8'h00};
            8'd82 : rom = {OP_W    , 8'h62, 8'h00};
            8'd83 : rom = {OP_W    , 8'h64, 8'h00};
            8'd84 : rom = {OP_W    , 8'h65, 8'h00};
            8'd85 : rom = {OP_W    , 8'h66, 8'hA0};
            8'd86 : rom = {OP_W    , 8'hFF, 8'h01};
            8'd87 : rom = {OP_W    , 8'h22, 8'h32};
            8'd88 : rom = {OP_W    , 8'h47, 8'h14};
            8'd89 : rom = {OP_W    , 8'h49, 8'hFF};
            8'd90 : rom = {OP_W    , 8'h4A, 8'h00};
            8'd91 : rom = {OP_W    , 8'hFF, 8'h00};
            8'd92 : rom = {OP_W    , 8'h7A, 8'h0A};
            8'd93 : rom = {OP_W    , 8'h7B, 8'h00};
            8'd94 : rom = {OP_W    , 8'h78, 8'h21};
            8'd95 : rom = {OP_W    , 8'hFF, 8'h01};
            8'd96 : rom = {OP_W    , 8'h23, 8'h34};
            8'd97 : rom = {OP_W    , 8'h42, 8'h00};
            8'd98 : rom = {OP_W    , 8'h44, 8'hFF};
            8'd99 : rom = {OP_W    , 8'h45, 8'h26};
            8'd100: rom = {OP_W    , 8'h46, 8'h05};
            8'd101: rom = {OP_W    , 8'h40, 8'h40};
            8'd102: rom = {OP_W    , 8'h0E, 8'h06};
            8'd103: rom = {OP_W    , 8'h20, 8'h1A};
            8'd104: rom = {OP_W    , 8'h43, 8'h40};
            8'd105: rom = {OP_W    , 8'hFF, 8'h00};
            8'd106: rom = {OP_W    , 8'h34, 8'h03};
            8'd107: rom = {OP_W    , 8'h35, 8'h44};
            8'd108: rom = {OP_W    , 8'hFF, 8'h01};
            8'd109: rom = {OP_W    , 8'h31, 8'h04};
            8'd110: rom = {OP_W    , 8'h4B, 8'h09};
            8'd111: rom = {OP_W    , 8'h4C, 8'h05};
            8'd112: rom = {OP_W    , 8'h4D, 8'h04};
            8'd113: rom = {OP_W    , 8'hFF, 8'h00};
            8'd114: rom = {OP_W    , 8'h44, 8'h00};
            8'd115: rom = {OP_W    , 8'h45, 8'h20};
            8'd116: rom = {OP_W    , 8'h47, 8'h08};
            8'd117: rom = {OP_W    , 8'h48, 8'h28};
            8'd118: rom = {OP_W    , 8'h67, 8'h00};
            8'd119: rom = {OP_W    , 8'h70, 8'h04};
            8'd120: rom = {OP_W    , 8'h71, 8'h01};
            8'd121: rom = {OP_W    , 8'h72, 8'hFE};
            8'd122: rom = {OP_W    , 8'h76, 8'h00};
            8'd123: rom = {OP_W    , 8'h77, 8'h00};
            8'd124: rom = {OP_W    , 8'hFF, 8'h01};
            8'd125: rom = {OP_W    , 8'h0D, 8'h01};
            8'd126: rom = {OP_W    , 8'hFF, 8'h00};
            8'd127: rom = {OP_W    , 8'h80, 8'h01};
            8'd128: rom = {OP_W    , 8'h01, 8'hF8};
            8'd129: rom = {OP_W    , 8'hFF, 8'h01};
            8'd130: rom = {OP_W    , 8'h8E, 8'h01};
            8'd131: rom = {OP_W    , 8'h00, 8'h01};
            8'd132: rom = {OP_W    , 8'hFF, 8'h00};
            8'd133: rom = {OP_W    , 8'h80, 8'h00};
            // ---- Interrupcion: "nueva muestra lista" ----
            8'd134: rom = {OP_W    , 8'h0A, 8'h04};
            8'd135: rom = {OP_AND  , 8'h84, 8'hEF};
            8'd136: rom = {OP_W    , 8'h0B, 8'h01};
            // ---- Secuencia: deshabilitar MSRC y TCC ----
            8'd137: rom = {OP_W    , 8'h01, 8'hE8};
            // ---- Calibracion de referencia VHV ----
            8'd138: rom = {OP_W    , 8'h01, 8'h01};
            8'd139: rom = {OP_W    , 8'h00, 8'h41};
            8'd140: rom = {OP_POLL , 8'h13, 8'h07};
            8'd141: rom = {OP_W    , 8'h0B, 8'h01};
            8'd142: rom = {OP_W    , 8'h00, 8'h00};
            // ---- Calibracion de referencia de fase ----
            8'd143: rom = {OP_W    , 8'h01, 8'h02};
            8'd144: rom = {OP_W    , 8'h00, 8'h01};
            8'd145: rom = {OP_POLL , 8'h13, 8'h07};
            8'd146: rom = {OP_W    , 8'h0B, 8'h01};
            8'd147: rom = {OP_W    , 8'h00, 8'h00};
            8'd148: rom = {OP_W    , 8'h01, 8'hE8};
            // ---- Arrancar medicion continua ----
            8'd149: rom = {OP_W    , 8'h80, 8'h01};
            8'd150: rom = {OP_W    , 8'hFF, 8'h01};
            8'd151: rom = {OP_W    , 8'h00, 8'h00};
            8'd152: rom = {OP_WSTOP, 8'h91, 8'h00};
            8'd153: rom = {OP_W    , 8'h00, 8'h01};
            8'd154: rom = {OP_W    , 8'hFF, 8'h00};
            8'd155: rom = {OP_W    , 8'h80, 8'h00};
            8'd156: rom = {OP_W    , 8'h00, 8'h02};
            // ---- Inicializacion completa: a medir ----
            8'd157: rom = {OP_FIN  , 8'h00, 8'h00};
            default: rom = {OP_FIN, 8'h00, 8'h00};
            endcase
        end
    endfunction

    // =====================================================================
    // Tiempos
    // =====================================================================
    localparam integer CICLOS_TIMEOUT_INIT  = (CLK_FREQ / 1000) * 500; // espera de un POLL de init
    localparam integer CICLOS_TIMEOUT_RANGO = (CLK_FREQ / 1000) * 250; // espera de una medicion
    localparam integer CICLOS_PAUSA         = (CLK_FREQ / 1000) * 50;  // antes de reintentar

    // =====================================================================
    // Estados
    // =====================================================================
    localparam [2:0] S_ESPERA_HAB = 3'd0,  // sensor apagado (XSHUT en bajo)
                     S_INIT_PASO  = 3'd1,  // interpretar la fila actual de la tabla
                     S_TX         = 3'd2,  // transaccion esperando al arbitro
                     S_SPAD       = 3'd3,  // recortando el mapa de SPADs
                     S_PAUSA      = 3'd4;  // pausa antes de reintentar

    // Que hacer cuando termine la transaccion en curso
    localparam [2:0] A_REASIG = 3'd0,  // cambio de direccion
                     A_ROM    = 3'd1,  // una fila de la tabla de inicializacion
                     A_RPOLL  = 3'd2,  // medicion: ¿hay dato listo?
                     A_RLEER  = 3'd3,  // medicion: leer distancia
                     A_RCLEAR = 3'd4;  // medicion: limpiar interrupcion

    reg [2:0]  estado      = S_ESPERA_HAB;
    reg [2:0]  accion      = A_ROM;
    reg [7:0]  pc          = 8'd0;   // fila actual de la tabla
    reg        fase        = 1'b0;   // leer-modificar-escribir: 0 leyendo, 1 escribiendo
    reg [7:0]  stop_var    = 8'd0;
    reg [7:0]  spad_info   = 8'd0;   // bit 7 = tipo apertura, bits 6:0 = cantidad
    reg [47:0] mapa        = 48'd0;  // mapa de SPADs de referencia
    reg [5:0]  i_spad      = 6'd0;
    reg [6:0]  spads_on    = 7'd0;
    reg [31:0] t_espera    = 0;
    reg [31:0] t_pausa     = 0;
    reg        usar_final  = 1'b0;
    reg        pausa_a_hab = 1'b0;   // tras la pausa: 1 = volver a reasignar, 0 = reiniciar init

    wire [19:0] inst  = rom(pc);
    wire [3:0]  op    = inst[19:16];
    wire [7:0]  r_reg = inst[15:8];
    wire [7:0]  r_val = inst[7:0];

    wire [6:0]  dir_actual  = usar_final ? DIRECCION_FINAL : DIRECCION_ARRANQUE;
    wire [5:0]  primer_spad = spad_info[7] ? 6'd12 : 6'd0; // 12 = primer SPAD de apertura
    wire [5:0]  base_mapa   = {r_reg[2:0], 3'b000};         // byte del mapa segun 0xB0..0xB5

    // Solo pido el bus cuando hay una transaccion cargada esperando
    assign quiere = (estado == S_TX);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            estado <= S_ESPERA_HAB; accion <= A_ROM; pc <= 8'd0; fase <= 1'b0;
            stop_var <= 8'd0; spad_info <= 8'd0; mapa <= 48'd0;
            i_spad <= 6'd0; spads_on <= 7'd0;
            t_espera <= 0; t_pausa <= 0;
            usar_final  <= (REASIGNAR == 0);
            pausa_a_hab <= 1'b0;
            listo <= 1'b0; medicion_valida <= 1'b0;
            distancia_mm <= 16'd0; paso_max <= 8'd0; ultimo_dato <= 8'd0;
            slave_addr <= DIRECCION_ARRANQUE; reg_addr <= 8'd0;
            rw <= 1'b1; num_bytes <= 3'd1; data_in <= 0;
        end else begin
            t_espera <= t_espera + 1'b1;      // siempre cuenta; se reinicia donde hace falta
            if (pc > paso_max) paso_max <= pc;

            case (estado)

                // ---------------------------------------------------------
                S_ESPERA_HAB: begin
                    if (habilitar) begin
                        if (REASIGNAR && !usar_final) begin
                            // cambiar de 0x29 a la direccion final ANTES de
                            // inicializar (el otro sensor todavia esta apagado)
                            slave_addr <= DIRECCION_ARRANQUE;
                            reg_addr   <= 8'h8A;   // I2C_SLAVE_DEVICE_ADDRESS
                            rw         <= 1'b0;
                            num_bytes  <= 3'd1;
                            data_in    <= {{(MAX_BYTES*8-8){1'b0}}, 1'b0, DIRECCION_FINAL};
                            accion     <= A_REASIG;
                            estado     <= S_TX;
                        end else begin
                            pc <= 8'd0; fase <= 1'b0; t_espera <= 0;
                            estado <= S_INIT_PASO;
                        end
                    end
                end

                // ---------------------------------------------------------
                // Cargar la transaccion que pide la fila actual de la tabla
                S_INIT_PASO: begin
                    slave_addr <= dir_actual;
                    accion     <= A_ROM;
                    case (op)
                        OP_W: begin
                            reg_addr <= r_reg; rw <= 1'b0; num_bytes <= 3'd1;
                            data_in  <= {{(MAX_BYTES*8-8){1'b0}}, r_val};
                            estado   <= S_TX;
                        end
                        OP_WSTOP: begin
                            reg_addr <= r_reg; rw <= 1'b0; num_bytes <= 3'd1;
                            data_in  <= {{(MAX_BYTES*8-8){1'b0}}, stop_var};
                            estado   <= S_TX;
                        end
                        OP_WMAP: begin
                            reg_addr <= r_reg; rw <= 1'b0; num_bytes <= 3'd1;
                            data_in  <= {{(MAX_BYTES*8-8){1'b0}}, mapa[base_mapa +: 8]};
                            estado   <= S_TX;
                        end
                        OP_OR, OP_AND, OP_POLL, OP_RSTOP, OP_RSPAD, OP_RMAP, OP_RID: begin
                            // todas empiezan con una lectura; se piden
                            // BYTES_LECTURA y se usa solo el primero
                            reg_addr <= r_reg; rw <= 1'b1; num_bytes <= BYTES_LECTURA;
                            estado   <= S_TX;
                        end
                        OP_SPAD: begin
                            i_spad <= 6'd0; spads_on <= 7'd0;
                            estado <= S_SPAD;
                        end
                        default: begin
                            // OP_FIN: la inicializacion termino. A medir.
                            t_espera <= 0;
                            reg_addr <= 8'h13;   // RESULT_INTERRUPT_STATUS
                            rw       <= 1'b1; num_bytes <= BYTES_LECTURA;
                            accion   <= A_RPOLL;
                            estado   <= S_TX;
                        end
                    endcase
                end

                // ---------------------------------------------------------
                // Esperar a que el arbitro ejecute la transaccion
                S_TX: begin
                    if (done) begin
                        if (rw) ultimo_dato <= data_out[7:0];   // para diagnostico
                        if (ack_error) begin
                            // el sensor no contesto: pausa y reintento
                            medicion_valida <= 1'b0;
                            if (accion == A_REASIG) begin
                                listo       <= 1'b0;
                                pausa_a_hab <= 1'b1;
                            end else begin
                                pausa_a_hab <= 1'b0;
                            end
                            t_pausa <= 0;
                            estado  <= S_PAUSA;
                        end else begin
                            case (accion)
                                A_REASIG: begin
                                    usar_final <= 1'b1;
                                    pc <= 8'd0; fase <= 1'b0; t_espera <= 0;
                                    estado <= S_INIT_PASO;
                                end

                                A_ROM: begin
                                    case (op)
                                        OP_OR, OP_AND: begin
                                            if (!fase) begin
                                                // ya se leyo: escribir el valor modificado
                                                // (se queda en S_TX con la transaccion nueva)
                                                reg_addr <= r_reg; rw <= 1'b0; num_bytes <= 3'd1;
                                                data_in  <= {{(MAX_BYTES*8-8){1'b0}},
                                                             ((op == OP_OR) ? (data_out[7:0] | r_val)
                                                                            : (data_out[7:0] & r_val))};
                                                fase <= 1'b1;
                                            end else begin
                                                fase <= 1'b0;
                                                pc <= pc + 1'b1; t_espera <= 0;
                                                estado <= S_INIT_PASO;
                                            end
                                        end
                                        OP_POLL: begin
                                            if ((data_out[7:0] & r_val) != 8'h00) begin
                                                pc <= pc + 1'b1; t_espera <= 0;
                                                estado <= S_INIT_PASO;
                                            end else if (t_espera >= CICLOS_TIMEOUT_INIT) begin
                                                pausa_a_hab <= 1'b0; t_pausa <= 0;
                                                estado <= S_PAUSA;
                                            end
                                            // si no: se queda en S_TX y repite la lectura
                                        end
                                        OP_RSTOP: begin
                                            stop_var <= data_out[7:0];
                                            pc <= pc + 1'b1; t_espera <= 0; estado <= S_INIT_PASO;
                                        end
                                        OP_RSPAD: begin
                                            spad_info <= data_out[7:0];
                                            pc <= pc + 1'b1; t_espera <= 0; estado <= S_INIT_PASO;
                                        end
                                        OP_RMAP: begin
                                            mapa[base_mapa +: 8] <= data_out[7:0];
                                            pc <= pc + 1'b1; t_espera <= 0; estado <= S_INIT_PASO;
                                        end
                                        OP_RID: begin
                                            if (data_out[7:0] == r_val) begin
                                                listo <= 1'b1;   // es un VL53L0X y contesta donde debe
                                                pc <= pc + 1'b1; t_espera <= 0; estado <= S_INIT_PASO;
                                            end else begin
                                                pausa_a_hab <= 1'b0; t_pausa <= 0;
                                                estado <= S_PAUSA;
                                            end
                                        end
                                        default: begin
                                            // escrituras simples (OP_W, OP_WSTOP, OP_WMAP)
                                            pc <= pc + 1'b1; t_espera <= 0; estado <= S_INIT_PASO;
                                        end
                                    endcase
                                end

                                A_RPOLL: begin
                                    if (data_out[2:0] != 3'b000) begin
                                        // hay medicion: leer la distancia (2 bytes, MSB primero)
                                        reg_addr <= 8'h1E; rw <= 1'b1; num_bytes <= 3'd2;
                                        accion   <= A_RLEER;
                                    end else if (t_espera >= CICLOS_TIMEOUT_RANGO) begin
                                        // dejo de medir: reinicializar
                                        medicion_valida <= 1'b0;
                                        pausa_a_hab <= 1'b0; t_pausa <= 0;
                                        estado <= S_PAUSA;
                                    end
                                    // si no: repite la misma lectura
                                end

                                A_RLEER: begin
                                    distancia_mm    <= {data_out[7:0], data_out[15:8]};
                                    medicion_valida <= 1'b1;
                                    reg_addr <= 8'h0B;  // SYSTEM_INTERRUPT_CLEAR
                                    rw <= 1'b0; num_bytes <= 3'd1;
                                    data_in  <= {{(MAX_BYTES*8-8){1'b0}}, 8'h01};
                                    accion   <= A_RCLEAR;
                                end

                                default: begin
                                    // A_RCLEAR: volver a preguntar por la siguiente medicion
                                    t_espera <= 0;
                                    reg_addr <= 8'h13; rw <= 1'b1; num_bytes <= BYTES_LECTURA;
                                    accion   <= A_RPOLL;
                                end
                            endcase
                        end
                    end
                end

                // ---------------------------------------------------------
                // Recortar el mapa de SPADs, un bit por ciclo (48 ciclos).
                // Igual al bucle de set_reference_spads de Pololu/ST.
                S_SPAD: begin
                    if (i_spad == 6'd48) begin
                        pc <= pc + 1'b1; t_espera <= 0;
                        estado <= S_INIT_PASO;
                    end else begin
                        if ((i_spad < primer_spad) || (spads_on == spad_info[6:0]))
                            mapa[i_spad] <= 1'b0;
                        else if (mapa[i_spad])
                            spads_on <= spads_on + 1'b1;
                        i_spad <= i_spad + 1'b1;
                    end
                end

                // ---------------------------------------------------------
                S_PAUSA: begin
                    if (t_pausa >= CICLOS_PAUSA - 1) begin
                        if (pausa_a_hab) begin
                            estado <= S_ESPERA_HAB;
                        end else begin
                            pc <= 8'd0; fase <= 1'b0; t_espera <= 0;
                            estado <= S_INIT_PASO;
                        end
                    end else begin
                        t_pausa <= t_pausa + 1'b1;
                    end
                end

                default: estado <= S_ESPERA_HAB;
            endcase
        end
    end
endmodule
