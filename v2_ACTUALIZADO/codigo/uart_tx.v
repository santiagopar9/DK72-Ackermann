`timescale 1ns/1ps
// uart_tx.v
// Transmisor UART estandar 8N1. Se le entrega un byte en "dato" junto con
// un pulso de 1 ciclo en "enviar", y el modulo se encarga de mandarlo por
// "tx" con el timing correcto (bit de start, 8 bits de datos, bit de
// stop). "ocupado" indica que no se puede aceptar un byte nuevo todavia
// (hay que esperar a que termine de mandar el actual antes de pulsar
// "enviar" de nuevo). Este es el modulo que manda la telemetria
// (velocidad, angulo, modo) de vuelta al programa de PC por el HC-05.
module uart_tx #(
    parameter CLK_FREQ = 27_000_000,
    parameter BAUD     = 9600
)(
    input  wire       clk,
    input  wire       rst_n,
    input  wire [7:0] dato,
    input  wire       enviar,
    output reg        tx,
    output wire       ocupado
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

    assign ocupado = (estado != S_IDLE);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            estado <= S_IDLE;
            tx     <= 1'b1; // linea en reposo = alto
        end else begin
            case (estado)
                S_IDLE: begin
                    tx <= 1'b1;
                    if (enviar) begin
                        registro        <= dato;
                        contador_ciclos <= 0;
                        indice_bit      <= 0;
                        estado          <= S_START;
                    end
                end

                S_START: begin
                    tx <= 1'b0; // bit de start = bajo
                    if (contador_ciclos >= CICLOS_POR_BIT - 1) begin
                        contador_ciclos <= 0;
                        estado          <= S_DATOS;
                    end else begin
                        contador_ciclos <= contador_ciclos + 1'b1;
                    end
                end

                S_DATOS: begin
                    tx <= registro[indice_bit];
                    if (contador_ciclos >= CICLOS_POR_BIT - 1) begin
                        contador_ciclos <= 0;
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
                    tx <= 1'b1; // bit de stop = alto
                    if (contador_ciclos >= CICLOS_POR_BIT - 1) begin
                        estado <= S_IDLE;
                    end else begin
                        contador_ciclos <= contador_ciclos + 1'b1;
                    end
                end

                default: estado <= S_IDLE;
            endcase
        end
    end
endmodule
