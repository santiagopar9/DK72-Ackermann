`timescale 1ns/1ps
// i2c_master_generico.v
// CAPA 1 (ver Interfaz_Maestro_I2C_Generico.md): motor de protocolo I2C
// generico y reutilizable. No sabe nada de a que dispositivo le esta
// hablando ni para que se usa el dato -- solo ejecuta la transaccion que
// le piden: direccion de esclavo, registro, lectura o escritura, y
// cuantos bytes. Los drivers de cada sensor (capa 2) le piden
// transacciones puntuales a traves de esta interfaz en vez de manejar
// scl/sda directamente, para que los 5 dispositivos del proyecto puedan
// compartir el mismo bus fisico sin pisarse.
//
// Soporta hasta MAX_BYTES bytes por transaccion, empacados en un bus
// plano de MAX_BYTES*8 bits (byte 0 = bits [7:0], byte 1 = bits [15:8],
// etc.) en vez de un array de Verilog, porque el flujo de sintesis de
// este proyecto (Yosys + nextpnr-himbaechel) no soporta de forma
// confiable puertos tipo array.
module i2c_master_generico #(
    parameter CLK_FREQ  = 27_000_000,
    parameter I2C_FREQ  = 100_000,
    parameter MAX_BYTES = 4
)(
    input  wire                        clk,
    input  wire                        rst_n,

    input  wire                        start,        // pulso de 1 ciclo: inicia la transaccion
    input  wire [6:0]                  slave_addr,
    input  wire [7:0]                  reg_addr,
    input  wire                        rw,           // 0 = escritura, 1 = lectura
    input  wire [2:0]                  num_bytes,    // 1..MAX_BYTES
    input  wire [MAX_BYTES*8-1:0]      data_in,      // valido si rw=0

    output reg                         busy,
    output reg                         done,         // pulso de 1 ciclo al terminar
    output reg                         ack_error,    // 1 = el esclavo no respondio (dispositivo desconectado, direccion mal)
    output reg  [MAX_BYTES*8-1:0]      data_out,     // valido si rw=1, en el ciclo de "done"

    inout  wire                        sda,
    output reg                         scl
);
    localparam integer DIVIDER = CLK_FREQ / (I2C_FREQ * 4);
    reg [15:0] clk_cnt = 0;
    reg        tick    = 0;
    always @(posedge clk) begin
        if (clk_cnt >= DIVIDER - 1) begin clk_cnt <= 0; tick <= 1'b1; end
        else begin clk_cnt <= clk_cnt + 1'b1; tick <= 1'b0; end
    end

    reg  sda_out = 1'b1;
    reg  sda_oe  = 1'b0;
    assign sda   = sda_oe ? sda_out : 1'bz;

    // Sincronizador de 2 flip-flops para sda_in, igual que se hace en
    // quad_decoder.v y uart_rx.v con sus entradas externas asincronas.
    // A 100kHz el margen de tiempo es enorme y en la practica casi nunca
    // daria un problema real de metaestabilidad, pero se agrega de
    // todas formas por consistencia con la regla del proyecto (toda
    // entrada externa se sincroniza, sin excepciones sin justificar).
    reg [1:0] sda_sync = 2'b11;
    always @(posedge clk) sda_sync <= {sda_sync[0], sda};
    wire sda_in = sda_sync[1];

    // ---- Bandera de captura de "start" ----
    // La FSM principal de mas abajo solo avanza durante los ciclos donde
    // tick=1 (1 de cada DIVIDER ciclos de reloj -- con CLK_FREQ=27MHz e
    // I2C_FREQ=100kHz, DIVIDER=67, o sea 1 de cada 67). Si quien pide la
    // transaccion (por ejemplo i2c_arbitro.v) manda "start" como un pulso
    // de un solo ciclo de reloj -- que es justo el contrato que dice
    // Interfaz_Maestro_I2C_Generico.md -- ese pulso casi seguro NO cae en
    // el ciclo exacto donde la FSM principal esta mirando "tick", y se
    // pierde: la FSM se queda esperando en S_IDLE para siempre y quien
    // pidio la transaccion se queda esperando un "done" que nunca llega.
    //
    // Esta bandera se activa en CUALQUIER ciclo de reloj en el que llega
    // "start" (no solo durante un tick), y se mantiene en 1 hasta que la
    // FSM principal la consume en su proximo tick disponible -- asi el
    // pulso de 1 ciclo nunca se pierde, sin importar en que fase del
    // divisor de reloj haya llegado.
    reg start_pending = 1'b0;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            start_pending <= 1'b0;
        else if (start && state == S_IDLE)
            start_pending <= 1'b1;                 // capturado, esperando su tick
        else if (tick && state == S_IDLE && start_pending)
            start_pending <= 1'b0;                 // consumido por la FSM principal
    end

    localparam S_IDLE         = 4'd0,
               S_START        = 4'd1,
               S_ADDR         = 4'd2,
               S_ADDR_ACK     = 4'd3,
               S_REGADDR      = 4'd4,
               S_REGADDR_ACK  = 4'd5,
               S_RSTART       = 4'd6,
               S_RADDR        = 4'd7,
               S_RADDR_ACK    = 4'd8,
               S_RXBYTE       = 4'd9,
               S_RXACK        = 4'd10,
               S_TXBYTE       = 4'd11,
               S_TXACK        = 4'd12,
               S_STOP         = 4'd13;

    reg [3:0] state = S_IDLE;
    reg [1:0] quad  = 0;
    reg [7:0] shift_reg = 0;
    reg [2:0] bit_idx  = 0;
    reg [2:0] byte_idx = 0;
    reg [2:0] total_bytes = 0;
    reg [6:0] addr_lat = 0;
    reg [7:0] reg_lat  = 0;
    reg       rw_lat   = 0;
    reg [MAX_BYTES*8-1:0] tx_data_lat = 0;
    reg [MAX_BYTES*8-1:0] rx_data_acc = 0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state <= S_IDLE; scl <= 1'b1; sda_oe <= 1'b0;
            busy <= 1'b0; done <= 1'b0; ack_error <= 1'b0; quad <= 0;
        end else if (tick) begin
            done <= 1'b0;
            quad <= quad + 1'b1;
            case (state)

                S_IDLE: begin
                    scl <= 1'b1; sda_oe <= 1'b1; sda_out <= 1'b1;
                    // se usa start_pending, no start directo -- ver el
                    // comentario junto a su declaracion mas arriba.
                    if (start_pending) begin
                        busy        <= 1'b1;
                        ack_error   <= 1'b0;
                        addr_lat    <= slave_addr;
                        reg_lat     <= reg_addr;
                        rw_lat      <= rw;
                        total_bytes <= (num_bytes == 3'd0) ? 3'd1 : num_bytes;
                        tx_data_lat <= data_in;
                        byte_idx    <= 0;
                        quad        <= 0;
                        state       <= S_START;
                    end else begin
                        busy <= 1'b0;
                    end
                end

                // condicion de START, y siempre se manda primero la
                // direccion en modo escritura (para poder mandar el
                // registro antes de leer, si aplica)
                S_START: begin
                    case (quad)
                        0: begin sda_oe<=1'b1; sda_out<=1'b1; scl<=1'b1; end
                        1: begin sda_out<=1'b0; end
                        2: begin scl<=1'b0; end
                        3: begin
                            shift_reg <= {addr_lat, 1'b0};
                            bit_idx   <= 3'd7;
                            state     <= S_ADDR;
                        end
                    endcase
                end

                S_ADDR: begin
                    case (quad)
                        0: begin scl<=1'b0; sda_oe<=1'b1; sda_out<=shift_reg[bit_idx]; end
                        1: begin scl<=1'b1; end
                        2: begin end
                        3: begin
                            scl<=1'b0;
                            if (bit_idx==0) state <= S_ADDR_ACK;
                            else bit_idx <= bit_idx - 1'b1;
                        end
                    endcase
                end

                S_ADDR_ACK: begin
                    case (quad)
                        0: begin scl<=1'b0; sda_oe<=1'b0; end
                        1: begin scl<=1'b1; end
                        2: begin if (sda_in) ack_error <= 1'b1; end
                        3: begin
                            scl<=1'b0; sda_oe<=1'b1;
                            shift_reg <= reg_lat; bit_idx <= 3'd7;
                            state <= S_REGADDR;
                        end
                    endcase
                end

                S_REGADDR: begin
                    case (quad)
                        0: begin scl<=1'b0; sda_oe<=1'b1; sda_out<=shift_reg[bit_idx]; end
                        1: begin scl<=1'b1; end
                        2: begin end
                        3: begin
                            scl<=1'b0;
                            if (bit_idx==0) state <= S_REGADDR_ACK;
                            else bit_idx <= bit_idx - 1'b1;
                        end
                    endcase
                end

                S_REGADDR_ACK: begin
                    case (quad)
                        0: begin scl<=1'b0; sda_oe<=1'b0; end
                        1: begin scl<=1'b1; end
                        2: begin if (sda_in) ack_error <= 1'b1; end
                        3: begin
                            scl <= 1'b0;
                            if (rw_lat) begin
                                // lectura: hace falta un RESTART antes de leer
                                sda_oe <= 1'b1;
                                state  <= S_RSTART;
                            end else begin
                                // escritura: sigue mandando los bytes de data_in
                                sda_oe    <= 1'b1;
                                shift_reg <= tx_data_lat[7:0];
                                bit_idx   <= 3'd7;
                                state     <= S_TXBYTE;
                            end
                        end
                    endcase
                end

                S_RSTART: begin
                    case (quad)
                        0: begin sda_oe<=1'b1; sda_out<=1'b1; scl<=1'b0; end
                        1: begin scl<=1'b1; end
                        2: begin sda_out<=1'b0; end
                        3: begin
                            scl<=1'b0;
                            shift_reg <= {addr_lat, 1'b1};
                            bit_idx   <= 3'd7;
                            state     <= S_RADDR;
                        end
                    endcase
                end

                S_RADDR: begin
                    case (quad)
                        0: begin scl<=1'b0; sda_oe<=1'b1; sda_out<=shift_reg[bit_idx]; end
                        1: begin scl<=1'b1; end
                        2: begin end
                        3: begin
                            scl<=1'b0;
                            if (bit_idx==0) state <= S_RADDR_ACK;
                            else bit_idx <= bit_idx - 1'b1;
                        end
                    endcase
                end

                S_RADDR_ACK: begin
                    case (quad)
                        0: begin scl<=1'b0; sda_oe<=1'b0; end
                        1: begin scl<=1'b1; end
                        2: begin if (sda_in) ack_error <= 1'b1; end
                        3: begin
                            scl<=1'b0; sda_oe<=1'b0;
                            bit_idx <= 3'd7;
                            state   <= S_RXBYTE;
                        end
                    endcase
                end

                S_RXBYTE: begin
                    case (quad)
                        0: begin scl<=1'b0; sda_oe<=1'b0; end
                        1: begin scl<=1'b1; end
                        2: begin shift_reg[bit_idx] <= sda_in; end
                        3: begin
                            scl<=1'b0;
                            if (bit_idx==0) state <= S_RXACK;
                            else bit_idx <= bit_idx - 1'b1;
                        end
                    endcase
                end

                S_RXACK: begin
                    case (quad)
                        0: begin
                            scl<=1'b0; sda_oe<=1'b1;
                            // ACK si todavia faltan bytes por leer, NACK si es el ultimo
                            sda_out <= (byte_idx == total_bytes-1) ? 1'b1 : 1'b0;
                        end
                        1: begin scl<=1'b1; end
                        2: begin end
                        3: begin
                            scl<=1'b0;
                            rx_data_acc[byte_idx*8 +: 8] <= shift_reg;
                            if (byte_idx == total_bytes-1) begin
                                sda_oe <= 1'b1;
                                state  <= S_STOP;
                            end else begin
                                byte_idx <= byte_idx + 1'b1;
                                sda_oe   <= 1'b0;
                                bit_idx  <= 3'd7;
                                state    <= S_RXBYTE;
                            end
                        end
                    endcase
                end

                S_TXBYTE: begin
                    case (quad)
                        0: begin scl<=1'b0; sda_oe<=1'b1; sda_out<=shift_reg[bit_idx]; end
                        1: begin scl<=1'b1; end
                        2: begin end
                        3: begin
                            scl<=1'b0;
                            if (bit_idx==0) state <= S_TXACK;
                            else bit_idx <= bit_idx - 1'b1;
                        end
                    endcase
                end

                S_TXACK: begin
                    case (quad)
                        0: begin scl<=1'b0; sda_oe<=1'b0; end
                        1: begin scl<=1'b1; end
                        2: begin if (sda_in) ack_error <= 1'b1; end
                        3: begin
                            scl<=1'b0;
                            if (byte_idx == total_bytes-1) begin
                                sda_oe <= 1'b1;
                                state  <= S_STOP;
                            end else begin
                                byte_idx  <= byte_idx + 1'b1;
                                sda_oe    <= 1'b1;
                                shift_reg <= tx_data_lat[(byte_idx+1)*8 +: 8];
                                bit_idx   <= 3'd7;
                                state     <= S_TXBYTE;
                            end
                        end
                    endcase
                end

                S_STOP: begin
                    case (quad)
                        0: begin sda_oe<=1'b1; sda_out<=1'b0; scl<=1'b0; end
                        1: begin scl<=1'b1; end
                        2: begin sda_out<=1'b1; end
                        3: begin
                            data_out <= rx_data_acc;
                            busy     <= 1'b0;
                            done     <= 1'b1;
                            state    <= S_IDLE;
                        end
                    endcase
                end

                default: state <= S_IDLE;
            endcase
        end
    end
endmodule
