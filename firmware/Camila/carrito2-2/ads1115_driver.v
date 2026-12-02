// ads1115_driver.v
// CAPA 2: cliente del arbitro I2C que lee el joystick fisico a traves
// del ADS1115 (ADC de 16 bits), alternando entre los canales AIN0 (eje
// X) y AIN1 (eje Y) en modo single-shot. Mismo patron de conversion que
// el driver original del Corte 1 (i2c_ads1115.v), pero ahora como
// cliente del arbitro en vez de dueño exclusivo del bus -- reemplaza a
// ese archivo.
module ads1115_driver #(
    parameter MAX_BYTES = 4,
    parameter CLK_FREQ  = 27_000_000
)(
    input  wire clk,
    input  wire rst_n,

    // hacia i2c_arbitro.v
    output reg  [6:0]             slave_addr,
    output reg  [7:0]             reg_addr,
    output reg                    rw,
    output reg  [2:0]             num_bytes,
    output reg  [MAX_BYTES*8-1:0] data_in,
    input  wire                   done,
    input  wire [MAX_BYTES*8-1:0] data_out,

    output reg  [15:0] joy_x,
    output reg  [15:0] joy_y,
    output reg          dato_valido // pulso de 1 ciclo cada vez que se actualiza joy_x o joy_y
);
    localparam [6:0]  DIRECCION_ADS1115 = 7'h48;
    localparam [7:0]  REG_CONFIG = 8'h01;
    localparam [7:0]  REG_CONV   = 8'h00;
    localparam [15:0] CFG_CH_X   = 16'hC383; // AIN0 vs GND, single-shot, 128 SPS
    localparam [15:0] CFG_CH_Y   = 16'hD383; // AIN1 vs GND, single-shot, 128 SPS

    // A 128 SPS el ADS1115 real tarda ~8ms en convertir; se espera
    // 12.5ms de margen antes de leer, igual que en el driver del Corte 1
    // (ver Resumen_Proyecto_Carrito_FPGA.md, problema #1).
    localparam integer CICLOS_ESPERA_CONV = (CLK_FREQ / 1000) * 25 / 2;

    localparam ST_CONFIG_X        = 4'd0,
               ST_CONFIG_X_ESPERA = 4'd1,
               ST_ESPERA_CONV_X   = 4'd2,
               ST_LEER_X          = 4'd3,
               ST_LEER_X_ESPERA   = 4'd4,
               ST_CONFIG_Y        = 4'd5,
               ST_CONFIG_Y_ESPERA = 4'd6,
               ST_ESPERA_CONV_Y   = 4'd7,
               ST_LEER_Y          = 4'd8,
               ST_LEER_Y_ESPERA   = 4'd9;

    reg [3:0]  estado   = ST_CONFIG_X;
    reg [31:0] contador = 0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            estado      <= ST_CONFIG_X;
            contador    <= 0;
            joy_x       <= 16'd0;
            joy_y       <= 16'd0;
            dato_valido <= 1'b0;
            slave_addr  <= DIRECCION_ADS1115;
        end else begin
            dato_valido <= 1'b0;
            case (estado)

                // -------- canal X (eje del joystick) --------
                ST_CONFIG_X: begin
                    slave_addr <= DIRECCION_ADS1115;
                    reg_addr   <= REG_CONFIG;
                    rw         <= 1'b0;
                    num_bytes  <= 3'd2;
                    // primer byte enviado = MSB del registro de config
                    data_in    <= {{(MAX_BYTES*8-16){1'b0}}, CFG_CH_X[7:0], CFG_CH_X[15:8]};
                    estado     <= ST_CONFIG_X_ESPERA;
                end
                ST_CONFIG_X_ESPERA: if (done) begin contador <= 0; estado <= ST_ESPERA_CONV_X; end

                ST_ESPERA_CONV_X: begin
                    if (contador >= CICLOS_ESPERA_CONV - 1) estado <= ST_LEER_X;
                    else contador <= contador + 1'b1;
                end

                ST_LEER_X: begin
                    slave_addr <= DIRECCION_ADS1115;
                    reg_addr   <= REG_CONV;
                    rw         <= 1'b1;
                    num_bytes  <= 3'd2;
                    estado     <= ST_LEER_X_ESPERA;
                end
                ST_LEER_X_ESPERA: begin
                    if (done) begin
                        joy_x       <= {data_out[7:0], data_out[15:8]}; // MSB primero
                        dato_valido <= 1'b1;
                        estado      <= ST_CONFIG_Y;
                    end
                end

                // -------- canal Y (el otro eje del joystick) --------
                ST_CONFIG_Y: begin
                    slave_addr <= DIRECCION_ADS1115;
                    reg_addr   <= REG_CONFIG;
                    rw         <= 1'b0;
                    num_bytes  <= 3'd2;
                    data_in    <= {{(MAX_BYTES*8-16){1'b0}}, CFG_CH_Y[7:0], CFG_CH_Y[15:8]};
                    estado     <= ST_CONFIG_Y_ESPERA;
                end
                ST_CONFIG_Y_ESPERA: if (done) begin contador <= 0; estado <= ST_ESPERA_CONV_Y; end

                ST_ESPERA_CONV_Y: begin
                    if (contador >= CICLOS_ESPERA_CONV - 1) estado <= ST_LEER_Y;
                    else contador <= contador + 1'b1;
                end

                ST_LEER_Y: begin
                    slave_addr <= DIRECCION_ADS1115;
                    reg_addr   <= REG_CONV;
                    rw         <= 1'b1;
                    num_bytes  <= 3'd2;
                    estado     <= ST_LEER_Y_ESPERA;
                end
                ST_LEER_Y_ESPERA: begin
                    if (done) begin
                        joy_y       <= {data_out[7:0], data_out[15:8]};
                        dato_valido <= 1'b1;
                        estado      <= ST_CONFIG_X; // vuelve a empezar, en bucle
                    end
                end

                default: estado <= ST_CONFIG_X;
            endcase
        end
    end
endmodule
