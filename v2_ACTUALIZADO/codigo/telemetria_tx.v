// telemetria_tx.v
// Cada cierto tiempo fijo, manda un frame de 4 bytes por uart_tx.v con
// el estado actual del carro: [0xFF][velocidad][angulo][modo]. La app
// del celular arma el mismo tipo de frame para leerlos en orden.
module telemetria_tx #(
    parameter CLK_FREQ        = 27_000_000,
    parameter INTERVALO_MS    = 200 // cada cuanto se manda un frame nuevo
)(
    input  wire clk,
    input  wire rst_n,

    input  wire signed [7:0] velocidad_real,
    input  wire signed [7:0] angulo_real,
    input  wire              modo_auto,

    output reg  [7:0] dato,
    output reg        enviar,
    input  wire        ocupado   // de uart_tx.v: no se puede pedir otro byte mientras este en 1
);
    localparam integer CICLOS_INTERVALO = (CLK_FREQ / 1000) * INTERVALO_MS;

    localparam S_ESPERA   = 3'd0,
               S_INICIO   = 3'd1,
               S_VELOCIDAD= 3'd2,
               S_ANGULO   = 3'd3,
               S_MODO     = 3'd4;

    reg [2:0]  estado = S_ESPERA;
    reg [31:0] contador = 0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            estado <= S_ESPERA; contador <= 0; enviar <= 1'b0;
        end else begin
            enviar <= 1'b0;
            case (estado)
                S_ESPERA: begin
                    if (contador >= CICLOS_INTERVALO - 1) begin
                        contador <= 0;
                        estado   <= S_INICIO;
                    end else begin
                        contador <= contador + 1'b1;
                    end
                end
                S_INICIO: begin
                    if (!ocupado) begin
                        dato <= 8'hFF; enviar <= 1'b1; estado <= S_VELOCIDAD;
                    end
                end
                S_VELOCIDAD: begin
                    if (!ocupado && !enviar) begin
                        dato <= velocidad_real; enviar <= 1'b1; estado <= S_ANGULO;
                    end
                end
                S_ANGULO: begin
                    if (!ocupado && !enviar) begin
                        dato <= angulo_real; enviar <= 1'b1; estado <= S_MODO;
                    end
                end
                S_MODO: begin
                    if (!ocupado && !enviar) begin
                        dato <= {7'd0, modo_auto}; enviar <= 1'b1; estado <= S_ESPERA;
                    end
                end
                default: estado <= S_ESPERA;
            endcase
        end
    end
endmodule
