`timescale 1ns/1ps
// i2c_ads1115.v
//
// Driver maestro I2C que lee, alternando, los canales AIN0 (eje X del
// joystick, direccion) y AIN1 (eje Y del joystick, velocidad/traccion)
// del ADS1115, en modo single-shot.

module i2c_ads1115 #(
    parameter CLK_FREQ = 27_000_000,
    parameter I2C_FREQ = 50_000
)(
    input  wire        clk,
    input  wire        rst,
    inout  wire        sda,
    output reg         scl,
    output reg  [15:0] joy_x,
    output reg  [15:0] joy_y,
    output reg         data_valid
);

    localparam [6:0] DEVICE_ADDR = 7'h48;
    localparam [7:0] REG_CONFIG  = 8'h01;
    localparam [7:0] REG_CONV    = 8'h00;
    localparam [15:0] CFG_CH_X   = 16'hC383; // AIN0 vs GND, single-shot, 128SPS
    localparam [15:0] CFG_CH_Y   = 16'hD383; // AIN1 vs GND, single-shot, 128SPS

    // ---------------- generador de tick (4 fases por bit) ----------------
    localparam integer DIVIDER = CLK_FREQ / (I2C_FREQ * 4);
    reg [15:0] clk_cnt = 0;
    reg        tick    = 0;

    always @(posedge clk) begin
        if (clk_cnt >= DIVIDER - 1) begin
            clk_cnt <= 0;
            tick    <= 1'b1;
        end else begin
            clk_cnt <= clk_cnt + 1'b1;
            tick    <= 1'b0;
        end
    end

    // ---------------- control de la linea SDA (bidireccional) ----------------
    reg  sda_out = 1'b1;
    reg  sda_oe  = 1'b0;
    assign sda = sda_oe ? sda_out : 1'bz;
    wire sda_in = sda;

    // ---------------- estados principales ----------------
    localparam
        S_IDLE   = 4'd0,
        S_START  = 4'd1,
        S_BYTE   = 4'd2,
        S_ACK    = 4'd3,
        S_RSTART = 4'd4,
        S_STOP   = 4'd5,
        S_WAIT   = 4'd6;

    reg [3:0] state = S_IDLE;
    reg [1:0] quad  = 0;       // fase dentro del ciclo de reloj I2C: 0,1,2,3
    reg [3:0] phase = 0;       // en que parte de la transaccion completa vamos
    reg [7:0] shift_reg = 0;
    reg [2:0] bit_idx = 0;
    reg       read_active = 0;
    reg       ch_is_y = 0;
    reg [7:0] rx_msb = 0;
    reg [23:0] wait_cnt = 0;

    // CFG_CH_X/CFG_CH_Y configuran el ADS1115 a 128 muestras por segundo
    // (bits DR=100). A esa velocidad, el chip real tarda ~7.8-8ms en
    // terminar cada conversion -- muy distinto del ADS1115 de mentira usado
    // en simulacion, que respondia al instante. Sin esperar lo suficiente
    // aqui, se termina leyendo el resultado de la conversion ANTERIOR (del
    // otro canal), lo cual explica que un eje pareciera "controlar todo":
    // en realidad se estaba leyendo dato viejo, atrasado un ciclo.
    // 1 tick = 1/(I2C_FREQ*4) segundos. Para 12.5ms de espera (margen
    // comodo sobre los ~8ms reales): ticks = 0.0125 * I2C_FREQ * 4
    localparam integer CONV_WAIT_TICKS = (I2C_FREQ * 4 * 125) / 10000; // 12.5 ms

    always @(posedge clk) begin
        if (rst) begin
            state       <= S_IDLE;
            quad        <= 0;
            scl         <= 1'b1;
            sda_oe      <= 1'b0;
            data_valid  <= 1'b0;
            phase       <= 0;
            ch_is_y     <= 0;
        end else if (tick) begin
            quad       <= quad + 1'b1; // por defecto avanza de fase
            data_valid <= 1'b0;

            case (state)

                S_IDLE: begin
                    scl    <= 1'b1;
                    sda_oe <= 1'b1;
                    sda_out<= 1'b1;
                    phase  <= 0;
                    quad   <= 0;        // arranca S_START limpio, en fase 0
                    state  <= S_START;
                end

                // condicion de START: SDA baja mientras SCL esta en alto
                S_START: begin
                    case (quad)
                        0: begin sda_oe <= 1'b1; sda_out <= 1'b1; scl <= 1'b1; end
                        1: begin sda_out <= 1'b0; end
                        2: begin scl <= 1'b0; end
                        3: begin
                            case (phase)
                                0: shift_reg <= {DEVICE_ADDR, 1'b0};
                                5: shift_reg <= {DEVICE_ADDR, 1'b0};
                                default: shift_reg <= 8'h00;
                            endcase
                            read_active <= 1'b0;
                            bit_idx <= 3'd7;
                            state <= S_BYTE;
                        end
                    endcase
                end

                S_RSTART: begin
                    case (quad)
                        0: begin sda_oe <= 1'b1; sda_out <= 1'b1; scl <= 1'b0; end
                        1: begin scl <= 1'b1; end
                        2: begin sda_out <= 1'b0; end
                        3: begin
                            scl <= 1'b0;
                            shift_reg <= {DEVICE_ADDR, 1'b1};
                            read_active <= 1'b0;
                            bit_idx <= 3'd7;
                            state <= S_BYTE;
                        end
                    endcase
                end

                S_BYTE: begin
                    case (quad)
                        0: begin
                            scl <= 1'b0;
                            if (read_active) sda_oe <= 1'b0;
                            else begin sda_oe <= 1'b1; sda_out <= shift_reg[bit_idx]; end
                        end
                        1: begin scl <= 1'b1; end
                        2: begin
                            if (read_active) shift_reg[bit_idx] <= sda_in;
                        end
                        3: begin
                            scl <= 1'b0;
                            if (bit_idx == 0) state <= S_ACK;
                            else bit_idx <= bit_idx - 1'b1;
                        end
                    endcase
                end

                S_ACK: begin
                    case (quad)
                        0: begin
                            scl <= 1'b0;
                            if (read_active) begin
                                sda_oe  <= 1'b1;
                                sda_out <= (phase == 9) ? 1'b0 : 1'b1;
                            end else begin
                                sda_oe <= 1'b0;
                            end
                        end
                        1: begin scl <= 1'b1; end
                        2: begin
                            if (read_active && phase == 9) begin
                                rx_msb <= shift_reg;
                            end
                        end
                        3: begin
                            scl    <= 1'b0;
                            sda_oe <= 1'b1;
                            case (phase)
                                0: begin phase <= 1; shift_reg <= REG_CONFIG; bit_idx <= 3'd7; state <= S_BYTE; end
                                1: begin
                                    phase <= 2;
                                    shift_reg <= ch_is_y ? CFG_CH_Y[15:8] : CFG_CH_X[15:8];
                                    bit_idx <= 3'd7; state <= S_BYTE;
                                end
                                2: begin
                                    phase <= 3;
                                    shift_reg <= ch_is_y ? CFG_CH_Y[7:0] : CFG_CH_X[7:0];
                                    bit_idx <= 3'd7; state <= S_BYTE;
                                end
                                3: begin phase <= 4; state <= S_STOP; end
                                5: begin phase <= 6; shift_reg <= REG_CONV; bit_idx <= 3'd7; state <= S_BYTE; end
                                6: begin phase <= 7; state <= S_RSTART; end
                                7: begin phase <= 9; read_active <= 1'b1; bit_idx <= 3'd7; state <= S_BYTE; end
                                9: begin phase <= 10; read_active <= 1'b1; bit_idx <= 3'd7; state <= S_BYTE; end
                                10: begin
                                    if (ch_is_y) joy_y <= {rx_msb, shift_reg};
                                    else         joy_x <= {rx_msb, shift_reg};
                                    phase <= 11; state <= S_STOP;
                                end
                                default: state <= S_STOP;
                            endcase
                        end
                    endcase
                end

                S_STOP: begin
                    case (quad)
                        0: begin sda_oe <= 1'b1; sda_out <= 1'b0; scl <= 1'b0; end
                        1: begin scl <= 1'b1; end
                        2: begin sda_out <= 1'b1; end
                        3: begin
                            if (phase == 4) begin
                                phase    <= 5;
                                wait_cnt <= 0;
                                state    <= S_WAIT;
                            end else begin
                                data_valid <= 1'b1;
                                ch_is_y    <= ~ch_is_y;
                                phase      <= 0;
                                quad       <= 0;
                                state      <= S_START;
                            end
                        end
                    endcase
                end

                S_WAIT: begin
                    if (wait_cnt >= CONV_WAIT_TICKS) begin
                        quad  <= 0;
                        state <= S_START;
                    end else begin
                        wait_cnt <= wait_cnt + 1'b1;
                    end
                end

                default: state <= S_IDLE;
            endcase
        end
    end

endmodule