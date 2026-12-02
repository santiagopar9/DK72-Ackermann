// i2c_arbitro.v
// Reparte la unica instancia de i2c_master_generico.v entre los 5
// dispositivos I2C del proyecto, en turnos fijos (round-robin):
// ADS1115 -> AS5600 -> VL53L0X izquierdo -> VL53L0X derecho -> OLED ->
// repite. Esto resuelve el punto pendiente de la seccion 5 de
// Interfaz_Maestro_I2C_Generico.md ("arbitraje entre los 5
// consumidores").
//
// Cada driver de capa 2 expone TODO EL TIEMPO la transaccion que le
// gustaria hacer (slave_addr/reg_addr/rw/num_bytes/data_in) -- no hace
// falta que "pida permiso" activamente. El arbitro la ejecuta cuando le
// toca el turno, y le avisa a ESE driver (y solo a ese) con un pulso en
// su propia señal de "done".
//
// Se usan puertos individuales por dispositivo (no arrays) a proposito:
// el flujo de sintesis de este proyecto (Yosys + nextpnr-himbaechel) no
// soporta de forma confiable puertos tipo array en Verilog clasico.
module i2c_arbitro #(
    parameter MAX_BYTES = 4
)(
    input  wire clk,
    input  wire rst_n,

    // ---- Cliente 0: ADS1115 (joystick fisico) ----
    input  wire [6:0]             ads_slave_addr,
    input  wire [7:0]             ads_reg_addr,
    input  wire                   ads_rw,
    input  wire [2:0]             ads_num_bytes,
    input  wire [MAX_BYTES*8-1:0] ads_data_in,
    output reg                    ads_done,
    output reg                    ads_ack_error,

    // ---- Cliente 1: AS5600 (angulo de direccion) ----
    input  wire [6:0]             as5600_slave_addr,
    input  wire [7:0]             as5600_reg_addr,
    input  wire                   as5600_rw,
    input  wire [2:0]             as5600_num_bytes,
    input  wire [MAX_BYTES*8-1:0] as5600_data_in,
    output reg                    as5600_done,
    output reg                    as5600_ack_error,

    // ---- Cliente 2: VL53L0X izquierdo (anti-choques front-left) ----
    input  wire [6:0]             vlI_slave_addr,
    input  wire [7:0]             vlI_reg_addr,
    input  wire                   vlI_rw,
    input  wire [2:0]             vlI_num_bytes,
    input  wire [MAX_BYTES*8-1:0] vlI_data_in,
    output reg                    vlI_done,
    output reg                    vlI_ack_error,

    // ---- Cliente 3: VL53L0X derecho (anti-choques front-right) ----
    input  wire [6:0]             vlD_slave_addr,
    input  wire [7:0]             vlD_reg_addr,
    input  wire                   vlD_rw,
    input  wire [2:0]             vlD_num_bytes,
    input  wire [MAX_BYTES*8-1:0] vlD_data_in,
    output reg                    vlD_done,
    output reg                    vlD_ack_error,

    // ---- Cliente 4: OLED (pantalla) ----
    input  wire [6:0]             oled_slave_addr,
    input  wire [7:0]             oled_reg_addr,
    input  wire                   oled_rw,
    input  wire [2:0]             oled_num_bytes,
    input  wire [MAX_BYTES*8-1:0] oled_data_in,
    output reg                    oled_done,
    output reg                    oled_ack_error,

    // dato leido, compartido por los 5: valido en el mismo ciclo que el
    // "done" del cliente que hizo la transaccion (los demas lo ignoran
    // porque su propio "done" no se activo ese ciclo)
    output reg [MAX_BYTES*8-1:0] data_out,

    // ---- hacia i2c_master_generico.v (unica instancia) ----
    output reg                    m_start,
    output reg  [6:0]             m_slave_addr,
    output reg  [7:0]             m_reg_addr,
    output reg                    m_rw,
    output reg  [2:0]             m_num_bytes,
    output reg  [MAX_BYTES*8-1:0] m_data_in,
    input  wire                   m_busy,
    input  wire                   m_done,
    input  wire                   m_ack_error,
    input  wire [MAX_BYTES*8-1:0] m_data_out
);
    localparam S_ESPERA      = 1'b0;
    localparam S_TRANSACCION = 1'b1;

    reg       estado = S_ESPERA;
    reg [2:0] turno  = 3'd0; // 0=ADS1115, 1=AS5600, 2=VL53L0X izq, 3=VL53L0X der, 4=OLED

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            estado  <= S_ESPERA;
            turno   <= 3'd0;
            m_start <= 1'b0;
            ads_done <= 1'b0; as5600_done <= 1'b0;
            vlI_done <= 1'b0; vlD_done    <= 1'b0; oled_done <= 1'b0;
        end else begin
            m_start  <= 1'b0;
            ads_done <= 1'b0; as5600_done <= 1'b0;
            vlI_done <= 1'b0; vlD_done    <= 1'b0; oled_done <= 1'b0;

            case (estado)
                S_ESPERA: begin
                    // solo arranca una transaccion nueva si el maestro
                    // generico esta libre
                    if (!m_busy) begin
                        case (turno)
                            3'd0: begin
                                m_slave_addr <= ads_slave_addr;
                                m_reg_addr   <= ads_reg_addr;
                                m_rw         <= ads_rw;
                                m_num_bytes  <= ads_num_bytes;
                                m_data_in    <= ads_data_in;
                            end
                            3'd1: begin
                                m_slave_addr <= as5600_slave_addr;
                                m_reg_addr   <= as5600_reg_addr;
                                m_rw         <= as5600_rw;
                                m_num_bytes  <= as5600_num_bytes;
                                m_data_in    <= as5600_data_in;
                            end
                            3'd2: begin
                                m_slave_addr <= vlI_slave_addr;
                                m_reg_addr   <= vlI_reg_addr;
                                m_rw         <= vlI_rw;
                                m_num_bytes  <= vlI_num_bytes;
                                m_data_in    <= vlI_data_in;
                            end
                            3'd3: begin
                                m_slave_addr <= vlD_slave_addr;
                                m_reg_addr   <= vlD_reg_addr;
                                m_rw         <= vlD_rw;
                                m_num_bytes  <= vlD_num_bytes;
                                m_data_in    <= vlD_data_in;
                            end
                            3'd4: begin
                                m_slave_addr <= oled_slave_addr;
                                m_reg_addr   <= oled_reg_addr;
                                m_rw         <= oled_rw;
                                m_num_bytes  <= oled_num_bytes;
                                m_data_in    <= oled_data_in;
                            end
                            default: begin
                                m_slave_addr <= 7'd0; m_reg_addr <= 8'd0;
                                m_rw <= 1'b0; m_num_bytes <= 3'd1; m_data_in <= 0;
                            end
                        endcase
                        m_start <= 1'b1;
                        estado  <= S_TRANSACCION;
                    end
                end

                S_TRANSACCION: begin
                    if (m_done) begin
                        data_out <= m_data_out;
                        case (turno)
                            3'd0: begin ads_done    <= 1'b1; ads_ack_error    <= m_ack_error; end
                            3'd1: begin as5600_done <= 1'b1; as5600_ack_error <= m_ack_error; end
                            3'd2: begin vlI_done    <= 1'b1; vlI_ack_error    <= m_ack_error; end
                            3'd3: begin vlD_done    <= 1'b1; vlD_ack_error    <= m_ack_error; end
                            3'd4: begin oled_done   <= 1'b1; oled_ack_error   <= m_ack_error; end
                        endcase
                        turno  <= (turno == 3'd4) ? 3'd0 : turno + 3'd1;
                        estado <= S_ESPERA;
                    end
                end
                default: estado <= S_ESPERA;
            endcase
        end
    end
endmodule
