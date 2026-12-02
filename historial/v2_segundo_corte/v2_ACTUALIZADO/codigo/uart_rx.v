`timescale 1ns/1ps
// uart_rx.v
// Receptor UART estandar 8N1 (8 bits de datos, sin paridad, 1 bit de
// stop). Cada vez que llega un byte completo, "dato_valido" se pone en 1
// durante un ciclo de reloj con el byte recibido en "dato". Este es el
// modulo que recibe los comandos del programa de PC a traves del HC-05
// (pin fisico "rx" conectado al TX del modulo Bluetooth).
module uart_rx #(
    parameter CLK_FREQ = 27_000_000,
    parameter BAUD     = 9600
)(
    input  wire       clk,
    input  wire       rst_n,
    input  wire       rx,
    output reg  [7:0] dato,
    output reg        dato_valido
);
    localparam integer CICLOS_POR_BIT = CLK_FREQ / BAUD;

    localparam S_IDLE  = 2'd0,
               S_START = 2'd1,
               S_DATOS = 2'd2,
               S_STOP  = 2'd3;

    reg [1:0]  estado          = S_IDLE;
    reg [15:0] contador_ciclos = 0;
    reg [2:0]  indice_bit      = 0;
    reg [7:0]  registro        = 0;

    // Sincronizador de 2 flip-flops: "rx" viene de otro dispositivo (el
    // HC-05), asincrono respecto al reloj de la FPGA, hay que sincronizarlo
    // antes de usarlo para evitar metaestabilidad.
    reg [1:0] rx_sync = 2'b11;
    always @(posedge clk) rx_sync <= {rx_sync[0], rx};
    wire rx_s = rx_sync[1];

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            estado          <= S_IDLE;
            contador_ciclos <= 0;
            indice_bit      <= 0;
            dato_valido     <= 1'b0;
        end else begin
            dato_valido <= 1'b0;
            case (estado)
                S_IDLE: begin
                    if (rx_s == 1'b0) begin // flanco de bajada = posible bit de start
                        estado          <= S_START;
                        contador_ciclos <= 0;
                    end
                end

                S_START: begin
                    // esperar medio periodo de bit para muestrear justo al
                    // centro del bit de start (mas confiable que muestrear
                    // en el borde)
                    if (contador_ciclos >= (CICLOS_POR_BIT/2 - 1)) begin
                        if (rx_s == 1'b0) begin
                            contador_ciclos <= 0;
                            indice_bit      <= 0;
                            estado          <= S_DATOS;
                        end else begin
                            estado <= S_IDLE; // fue ruido, no un start real
                        end
                    end else begin
                        contador_ciclos <= contador_ciclos + 1'b1;
                    end
                end

                S_DATOS: begin
                    if (contador_ciclos >= CICLOS_POR_BIT - 1) begin
                        contador_ciclos      <= 0;
                        registro[indice_bit] <= rx_s;
                        if (indice_bit == 3'd7) begin
                            estado <= S_STOP;
                        end else begin
                            indice_bit <= indice_bit + 1'b1;
                        end
                    end else begin
                        contador_ciclos <= contador_ciclos + 1'b1;
                    end
                end

                S_STOP: begin
                    if (contador_ciclos >= CICLOS_POR_BIT - 1) begin
                        dato        <= registro;
                        dato_valido <= 1'b1;
                        estado      <= S_IDLE;
                    end else begin
                        contador_ciclos <= contador_ciclos + 1'b1;
                    end
                end

                default: estado <= S_IDLE;
            endcase
        end
    end
endmodule
