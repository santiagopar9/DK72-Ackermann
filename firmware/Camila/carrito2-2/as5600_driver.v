// as5600_driver.v
// CAPA 2 (ver Interfaz_Maestro_I2C_Generico.md): cliente del arbitro I2C
// que quiere leer continuamente el angulo del AS5600 (registro RAW
// ANGLE, 0x0C/0x0D, 2 bytes, 12 bits utiles = 0-4095 -> 0-360 grados).
//
// A diferencia del driver del Corte 1 (i2c_ads1115.v), este modulo NO
// maneja scl/sda directamente -- solo le dice al arbitro que transaccion
// quiere hacer, y espera su turno. Por eso es mucho mas simple: casi
// toda la logica de protocolo I2C vive en i2c_master_generico.v.
module as5600_driver #(
    parameter MAX_BYTES = 4
)(
    input  wire        clk,
    input  wire        rst_n,

    // hacia i2c_arbitro.v -- este modulo pide SIEMPRE la misma
    // transaccion (leer el registro de angulo), el arbitro se encarga de
    // ejecutarla cuando le toca el turno
    output wire [6:0]             slave_addr,
    output wire [7:0]             reg_addr,
    output wire                   rw,
    output wire [2:0]             num_bytes,
    output wire [MAX_BYTES*8-1:0] data_in,
    input  wire                   done,       // pulso: el arbitro ya ejecuto esta lectura
    input  wire [MAX_BYTES*8-1:0] data_out,

    output reg  [11:0] angulo_crudo // 0-4095, proporcional a 0-360 grados
);
    assign slave_addr = 7'h36;               // direccion I2C del AS5600
    assign reg_addr   = 8'h0C;                // registro RAW ANGLE (empieza por el MSB)
    assign rw         = 1'b1;                 // lectura
    assign num_bytes  = 3'd2;                 // 2 bytes: MSB (4 bits utiles) + LSB (8 bits)
    assign data_in    = {(MAX_BYTES*8){1'b0}}; // no aplica en una lectura

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            angulo_crudo <= 12'd0;
        end else if (done) begin
            // data_out[7:0]  = primer byte leido  = MSB del angulo (solo 4 bits utiles)
            // data_out[15:8] = segundo byte leido = LSB del angulo (8 bits)
            angulo_crudo <= {data_out[3:0], data_out[15:8]};
        end
    end
endmodule
