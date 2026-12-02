// vl53l0x_driver.v
// CAPA 2: cliente del arbitro I2C para UN sensor VL53L0X (laser ToF,
// anti-choques). Se instancia 2 veces (izquierdo y derecho) con
// parametros distintos -- ver vl53l0x_bringup.v para como se coordina
// el encendido de ambos sin que choquen en la misma direccion I2C de
// fabrica.
//
// SIMPLIFICACION A PROPOSITO (no es un descuido): no se replica la
// calibracion oficial de ST (SPAD map, ajuste de señal de referencia,
// etc.) porque no esta publicada en detalle y son miles de lineas de C.
// Este driver usa los valores de fabrica del sensor y solo dispara
// mediciones "single ranging" de forma repetida. Da una distancia algo
// menos precisa que el sensor calibrado oficialmente, pero es
// suficiente para decidir "hay algo cerca / no hay nada" en el modo
// Auto -- no hace falta precision de milimetros para esquivar un
// obstaculo.
//
// Secuencia en bucle infinito (despues de reasignar direccion, si aplica):
//   1. (Solo si REASIGNAR=1) Escribir la direccion nueva en el registro
//      0x8A, mientras el sensor todavia responde en su direccion de
//      fabrica (0x29).
//   2. Escribir 0x01 en el registro 0x00 (SYSRANGE_START) -> arranca
//      una medicion.
//   3. Leer el registro 0x13 (RESULT_INTERRUPT_STATUS) repetidamente
//      hasta que el bit 0 valga 1 (medicion lista).
//   4. Leer 2 bytes del registro 0x1E (distancia en mm, MSB primero).
//   5. Escribir 0x01 en el registro 0x0B (SYSTEM_INTERRUPT_CLEAR).
//   6. Volver al paso 2.
module vl53l0x_driver #(
    parameter MAX_BYTES          = 4,
    parameter [6:0] DIRECCION_ARRANQUE = 7'h29, // direccion de fabrica; todos los VL53L0X arrancan aqui
    parameter [6:0] DIRECCION_FINAL    = 7'h29, // direccion final de ESTE sensor (igual a la de arranque = no se reasigna)
    parameter       REASIGNAR          = 0      // 1 = este sensor necesita cambiar de direccion al arrancar
)(
    input  wire clk,
    input  wire rst_n,
    input  wire habilitar,   // desde vl53l0x_bringup.v: en 0 mientras no es el turno de este sensor

    // hacia i2c_arbitro.v -- este driver expone SIEMPRE la transaccion
    // que quiere hacer en este momento de su secuencia; el arbitro la
    // ejecuta cuando le toca el turno
    output reg  [6:0]             slave_addr,
    output reg  [7:0]             reg_addr,
    output reg                    rw,
    output reg  [2:0]             num_bytes,
    output reg  [MAX_BYTES*8-1:0] data_in,
    input  wire                   done,
    input  wire [MAX_BYTES*8-1:0] data_out,

    output reg  [15:0] distancia_mm,
    output reg          listo   // 1 = ya reasigno direccion (si aplicaba) y ya empezo a medir
);
    localparam REG_SYSRANGE_START    = 8'h00;
    localparam REG_SYSTEM_INT_CLEAR  = 8'h0B;
    localparam REG_RESULT_INT_STATUS = 8'h13;
    localparam REG_RESULT_RANGE_MM   = 8'h1E;
    localparam REG_I2C_SLAVE_ADDRESS = 8'h8A;

    localparam S_ESPERA_HABILITAR = 4'd0,
               S_REASIGNAR        = 4'd1,
               S_REASIGNAR_ESPERA = 4'd2,
               S_START_RANGE      = 4'd3,
               S_START_ESPERA     = 4'd4,
               S_POLL_STATUS      = 4'd5,
               S_POLL_ESPERA      = 4'd6,
               S_LEER_DIST        = 4'd7,
               S_LEER_ESPERA      = 4'd8,
               S_CLEAR_INT        = 4'd9,
               S_CLEAR_ESPERA     = 4'd10;

    reg [3:0] estado = S_ESPERA_HABILITAR;

    // direccion que usamos para hablar con el sensor: la de fabrica
    // mientras no se ha reasignado (o si este sensor no necesita
    // reasignarse, en cuyo caso ya "es" la final desde el arranque)
    reg usar_direccion_final;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            estado <= S_ESPERA_HABILITAR;
            listo  <= 1'b0;
            usar_direccion_final <= (REASIGNAR == 0);
            distancia_mm <= 16'd0;
            slave_addr <= DIRECCION_ARRANQUE;
            rw <= 1'b1; reg_addr <= REG_RESULT_INT_STATUS; num_bytes <= 3'd1; data_in <= 0;
        end else begin
            case (estado)

                S_ESPERA_HABILITAR: begin
                    if (habilitar) begin
                        if (REASIGNAR) begin
                            slave_addr <= DIRECCION_ARRANQUE;
                            reg_addr   <= REG_I2C_SLAVE_ADDRESS;
                            rw         <= 1'b0; // escritura
                            num_bytes  <= 3'd1;
                            data_in    <= {{(MAX_BYTES*8-8){1'b0}}, 1'b0, DIRECCION_FINAL};
                            estado     <= S_REASIGNAR;
                        end else begin
                            estado <= S_START_RANGE;
                        end
                    end
                end

                // el arbitro toma esta transaccion en su proximo turno
                // para este cliente; no hace falta hacer nada mas aqui
                S_REASIGNAR: estado <= S_REASIGNAR_ESPERA;

                S_REASIGNAR_ESPERA: begin
                    if (done) begin
                        usar_direccion_final <= 1'b1;
                        listo  <= 1'b1;
                        estado <= S_START_RANGE;
                    end
                end

                S_START_RANGE: begin
                    slave_addr <= usar_direccion_final ? DIRECCION_FINAL : DIRECCION_ARRANQUE;
                    reg_addr   <= REG_SYSRANGE_START;
                    rw         <= 1'b0;
                    num_bytes  <= 3'd1;
                    data_in    <= {{(MAX_BYTES*8-8){1'b0}}, 8'h01};
                    listo      <= 1'b1;
                    estado     <= S_START_ESPERA;
                end
                S_START_ESPERA: if (done) estado <= S_POLL_STATUS;

                S_POLL_STATUS: begin
                    slave_addr <= usar_direccion_final ? DIRECCION_FINAL : DIRECCION_ARRANQUE;
                    reg_addr   <= REG_RESULT_INT_STATUS;
                    rw         <= 1'b1;
                    num_bytes  <= 3'd1;
                    estado     <= S_POLL_ESPERA;
                end
                S_POLL_ESPERA: begin
                    if (done) begin
                        // bit 0 en 1 = medicion lista; si no, se vuelve a preguntar
                        estado <= data_out[0] ? S_LEER_DIST : S_POLL_STATUS;
                    end
                end

                S_LEER_DIST: begin
                    slave_addr <= usar_direccion_final ? DIRECCION_FINAL : DIRECCION_ARRANQUE;
                    reg_addr   <= REG_RESULT_RANGE_MM;
                    rw         <= 1'b1;
                    num_bytes  <= 3'd2;
                    estado     <= S_LEER_ESPERA;
                end
                S_LEER_ESPERA: begin
                    if (done) begin
                        distancia_mm <= {data_out[7:0], data_out[15:8]}; // MSB primero
                        estado <= S_CLEAR_INT;
                    end
                end

                S_CLEAR_INT: begin
                    slave_addr <= usar_direccion_final ? DIRECCION_FINAL : DIRECCION_ARRANQUE;
                    reg_addr   <= REG_SYSTEM_INT_CLEAR;
                    rw         <= 1'b0;
                    num_bytes  <= 3'd1;
                    data_in    <= {{(MAX_BYTES*8-8){1'b0}}, 8'h01};
                    estado     <= S_CLEAR_ESPERA;
                end
                S_CLEAR_ESPERA: if (done) estado <= S_START_RANGE; // vuelve a medir, en bucle

                default: estado <= S_ESPERA_HABILITAR;
            endcase
        end
    end
endmodule
