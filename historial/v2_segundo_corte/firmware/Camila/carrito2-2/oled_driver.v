// oled_driver.v
// CAPA 2: cliente del arbitro I2C para la pantalla OLED SSD1306.
//
// SIMPLIFICACION A PROPOSITO: mostrar texto/numeros requiere una tabla
// de fuente (cada caracter dibujado pixel por pixel), que es bastante
// trabajo aparte. Esta version muestra los datos como 3 barras graficas
// horizontales, mas facil de leer de un vistazo y sin necesitar fuente:
//   - Fila 1 (pagina 0): velocidad -- barra que crece de izquierda a derecha.
//   - Fila 2 (pagina 2): angulo -- barra que crece desde el centro hacia
//     la izquierda (giro a la izquierda) o hacia la derecha (giro a la
//     derecha).
//   - Fila 3 (pagina 4): modo -- barra completa si esta en Auto, marca
//     corta en el centro si esta en Manual.
//
// Protocolo SSD1306 por I2C: el primer byte despues de la direccion de
// esclavo es un "byte de control" -- 0x00 si lo que sigue son comandos,
// 0x40 si lo que sigue son datos de pixeles. Eso encaja directo con nu
// campo "reg_addr" de la interfaz del arbitro (es literalmente el primer
// byte que se manda despues de la direccion).
module oled_driver #(
    parameter MAX_BYTES = 4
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

    // datos a mostrar
    input  wire [7:0]             velocidad_mostrar,  // 0-255
    input  wire signed [7:0]      angulo_mostrar,     // con signo, rango util aprox -63..+63
    input  wire                   modo_auto           // 0=Manual, 1=Auto
);
    localparam [6:0] DIRECCION_OLED = 7'h3C;
    localparam [7:0] CTRL_COMANDO   = 8'h00;
    localparam [7:0] CTRL_DATOS     = 8'h40;

    // -------- secuencia de inicializacion estandar del SSD1306 128x64 --------
    // (aplanada a bytes individuales; el chip los procesa uno a uno sin
    // problema, no hace falta agruparlos por comando en una transaccion)
    function [7:0] rom_init(input [4:0] idx);
        case (idx)
            5'd0:  rom_init = 8'hAE; // display off
            5'd1:  rom_init = 8'hD5; // clock
            5'd2:  rom_init = 8'h80;
            5'd3:  rom_init = 8'hA8; // multiplex ratio
            5'd4:  rom_init = 8'h3F;
            5'd5:  rom_init = 8'hD3; // display offset
            5'd6:  rom_init = 8'h00;
            5'd7:  rom_init = 8'h40; // start line 0
            5'd8:  rom_init = 8'h8D; // charge pump
            5'd9:  rom_init = 8'h14;
            5'd10: rom_init = 8'h20; // memory addressing mode
            5'd11: rom_init = 8'h00; // horizontal
            5'd12: rom_init = 8'hA1; // segment remap
            5'd13: rom_init = 8'hC8; // COM scan direction
            5'd14: rom_init = 8'hDA; // COM pins config
            5'd15: rom_init = 8'h12;
            5'd16: rom_init = 8'h81; // contraste
            5'd17: rom_init = 8'hCF;
            5'd18: rom_init = 8'hD9; // precharge
            5'd19: rom_init = 8'hF1;
            5'd20: rom_init = 8'hDB; // VCOMH deselect
            5'd21: rom_init = 8'h40;
            5'd22: rom_init = 8'hA4; // resume a contenido de RAM
            5'd23: rom_init = 8'hA6; // display normal (no invertido)
            default: rom_init = 8'hAF; // display ON (idx 24)
        endcase
    endfunction
    localparam integer TOTAL_INIT = 25;

    // -------- calculo del contenido de cada columna, segun la fila --------
    function [7:0] valor_columna(
        input [1:0]        fila, // 0=velocidad, 1=angulo, 2=modo
        input [6:0]         col,
        input [7:0]         vel,
        input signed [7:0]  ang,
        input                m_auto
    );
        reg [6:0] vel_cols;
        reg signed [7:0] ang_abs;
        reg [6:0] mag, inicio, fin;
        begin
            case (fila)
                2'd0: begin
                    vel_cols = (vel > 8'd127) ? 7'd127 : vel[6:0];
                    valor_columna = (col < vel_cols) ? 8'hFF : 8'h00;
                end
                2'd1: begin
                    ang_abs = ang[7] ? -ang : ang;
                    mag = (ang_abs > 8'd63) ? 7'd63 : ang_abs[6:0];
                    if (ang[7]) begin
                        inicio = 7'd64 - mag; fin = 7'd64;
                    end else begin
                        inicio = 7'd64; fin = 7'd64 + mag;
                    end
                    valor_columna = (col >= inicio && col <= fin) ? 8'hFF : 8'h00;
                end
                default: begin
                    valor_columna = m_auto ? 8'hFF :
                                    ((col >= 7'd60 && col <= 7'd67) ? 8'hFF : 8'h00);
                end
            endcase
        end
    endfunction

    localparam S_INIT           = 4'd0,
               S_INIT_ESPERA    = 4'd1,
               S_CMD_COLADDR    = 4'd2,
               S_CMD_COLADDR_E  = 4'd3,
               S_CMD_COLSTART   = 4'd4,
               S_CMD_COLSTART_E = 4'd5,
               S_CMD_COLEND     = 4'd6,
               S_CMD_COLEND_E   = 4'd7,
               S_CMD_PAGEADDR   = 4'd8,
               S_CMD_PAGEADDR_E = 4'd9,
               S_CMD_PAGESTART  = 4'd10,
               S_CMD_PAGESTART_E= 4'd11,
               S_CMD_PAGEEND    = 4'd12,
               S_CMD_PAGEEND_E  = 4'd13,
               S_STREAM         = 4'd14,
               S_STREAM_ESPERA  = 4'd15;

    reg [3:0] estado = S_INIT;
    reg [4:0] init_idx = 0;
    reg [1:0] fila_actual = 0;     // 0=vel, 1=ang, 2=modo
    reg [6:0] columna = 0;
    reg [3:0] pagina_actual = 0;

    // pagina de cada fila: 0=velocidad, 2=angulo, 4=modo (deja espacio entre ellas)
    function [3:0] pagina_de_fila(input [1:0] fila);
        case (fila)
            2'd0: pagina_de_fila = 4'd0;
            2'd1: pagina_de_fila = 4'd2;
            default: pagina_de_fila = 4'd4;
        endcase
    endfunction

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            estado <= S_INIT; init_idx <= 0;
            fila_actual <= 0; columna <= 0;
            slave_addr <= DIRECCION_OLED;
        end else begin
            case (estado)

                // -------- inicializacion, una vez al arrancar --------
                S_INIT: begin
                    slave_addr <= DIRECCION_OLED;
                    reg_addr   <= CTRL_COMANDO;
                    rw         <= 1'b0;
                    num_bytes  <= 3'd1;
                    data_in    <= {{(MAX_BYTES*8-8){1'b0}}, rom_init(init_idx)};
                    estado     <= S_INIT_ESPERA;
                end
                S_INIT_ESPERA: begin
                    if (done) begin
                        if (init_idx == TOTAL_INIT-1) estado <= S_CMD_COLADDR;
                        else begin init_idx <= init_idx + 1'b1; estado <= S_INIT; end
                    end
                end

                // -------- fijar rango de columnas: 0 a 127 --------
                S_CMD_COLADDR: begin
                    reg_addr <= CTRL_COMANDO; rw <= 1'b0; num_bytes <= 3'd1;
                    data_in  <= {{(MAX_BYTES*8-8){1'b0}}, 8'h21};
                    estado <= S_CMD_COLADDR_E;
                end
                S_CMD_COLADDR_E: if (done) estado <= S_CMD_COLSTART;

                S_CMD_COLSTART: begin
                    reg_addr <= CTRL_COMANDO; rw <= 1'b0; num_bytes <= 3'd1;
                    data_in  <= {{(MAX_BYTES*8-8){1'b0}}, 8'h00};
                    estado <= S_CMD_COLSTART_E;
                end
                S_CMD_COLSTART_E: if (done) estado <= S_CMD_COLEND;

                S_CMD_COLEND: begin
                    reg_addr <= CTRL_COMANDO; rw <= 1'b0; num_bytes <= 3'd1;
                    data_in  <= {{(MAX_BYTES*8-8){1'b0}}, 8'h7F};
                    estado <= S_CMD_COLEND_E;
                end
                S_CMD_COLEND_E: if (done) estado <= S_CMD_PAGEADDR;

                // -------- fijar la pagina (fila de 8 pixeles) de esta barra --------
                S_CMD_PAGEADDR: begin
                    reg_addr <= CTRL_COMANDO; rw <= 1'b0; num_bytes <= 3'd1;
                    data_in  <= {{(MAX_BYTES*8-8){1'b0}}, 8'h22};
                    estado <= S_CMD_PAGEADDR_E;
                end
                S_CMD_PAGEADDR_E: begin
                    if (done) begin
                        pagina_actual <= pagina_de_fila(fila_actual);
                        estado <= S_CMD_PAGESTART;
                    end
                end

                S_CMD_PAGESTART: begin
                    reg_addr <= CTRL_COMANDO; rw <= 1'b0; num_bytes <= 3'd1;
                    data_in  <= {{(MAX_BYTES*8-8){1'b0}}, pagina_actual};
                    estado <= S_CMD_PAGESTART_E;
                end
                S_CMD_PAGESTART_E: if (done) estado <= S_CMD_PAGEEND;

                S_CMD_PAGEEND: begin
                    reg_addr <= CTRL_COMANDO; rw <= 1'b0; num_bytes <= 3'd1;
                    data_in  <= {{(MAX_BYTES*8-8){1'b0}}, pagina_actual};
                    estado <= S_CMD_PAGEEND_E;
                end
                S_CMD_PAGEEND_E: begin
                    if (done) begin
                        columna <= 0;
                        estado  <= S_STREAM;
                    end
                end

                // -------- mandar los 128 bytes de pixeles de esta fila, de a 4 --------
                S_STREAM: begin
                    reg_addr  <= CTRL_DATOS;
                    rw        <= 1'b0;
                    num_bytes <= 3'd4;
                    data_in   <= { valor_columna(fila_actual, columna+7'd3, velocidad_mostrar, angulo_mostrar, modo_auto),
                                   valor_columna(fila_actual, columna+7'd2, velocidad_mostrar, angulo_mostrar, modo_auto),
                                   valor_columna(fila_actual, columna+7'd1, velocidad_mostrar, angulo_mostrar, modo_auto),
                                   valor_columna(fila_actual, columna,      velocidad_mostrar, angulo_mostrar, modo_auto) };
                    estado <= S_STREAM_ESPERA;
                end
                S_STREAM_ESPERA: begin
                    if (done) begin
                        if (columna + 7'd4 >= 7'd128) begin
                            // esta fila termino; pasa a la siguiente (vel -> angulo -> modo -> vel...)
                            fila_actual <= (fila_actual == 2'd2) ? 2'd0 : fila_actual + 1'b1;
                            estado <= S_CMD_COLADDR;
                        end else begin
                            columna <= columna + 7'd4;
                            estado  <= S_STREAM;
                        end
                    end
                end

                default: estado <= S_INIT;
            endcase
        end
    end
endmodule
