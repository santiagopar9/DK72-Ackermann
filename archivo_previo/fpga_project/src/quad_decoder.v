`timescale 1ns/1ps
// quad_decoder.v
//
// Decodificador de cuadratura: lee las señales A/B de un encoder
// incremental y lleva un contador con signo que sube o baja según el
// sentido de giro. Un mismo módulo sirve para el encoder del motor
// trasero (tracción) y el delantero (dirección) -- se instancia dos veces
// en top.v, una por motor.
//
// No asume una resolución de pulsos por vuelta específica -- eso depende
// del encoder físico (normalmente: dientes por vuelta x4, por decodificar
// las 4 transiciones válidas de cada ciclo completo A/B).

module quad_decoder #(
    parameter WIDTH = 16
)(
    input  wire              clk,
    input  wire              rst_n,
    input  wire              enc_a,      // señal A del encoder (cruda, sin sincronizar)
    input  wire              enc_b,      // señal B del encoder (cruda, sin sincronizar)
    output reg  [WIDTH-1:0]  count,      // contador de pulsos (con signo, complemento a 2)
    output reg               step_pulse  // pulso de 1 ciclo cada vez que cuenta (util para debug)
);

    // --- Sincronizador de 2 flip-flops para cada señal ---
    // Las señales del encoder son asincronas respecto al reloj de la FPGA;
    // sin este paso se corre riesgo de metaestabilidad.
    reg [1:0] sync_a, sync_b;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            sync_a <= 2'b00;
            sync_b <= 2'b00;
        end else begin
            sync_a <= {sync_a[0], enc_a};
            sync_b <= {sync_b[0], enc_b};
        end
    end

    wire a_sync = sync_a[1];
    wire b_sync = sync_b[1];

    // --- Registra el estado anterior (A,B) para comparar con el actual ---
    reg [1:0] ab_prev;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            ab_prev <= 2'b00;
        else
            ab_prev <= {a_sync, b_sync};
    end

    wire [1:0] ab_curr = {a_sync, b_sync};

    // --- Tabla de decodificacion de cuadratura ---
    // Secuencia en un sentido:  00 -> 01 -> 11 -> 10 -> 00  => cuenta +1
    // Secuencia en el otro:     00 -> 10 -> 11 -> 01 -> 00  => cuenta -1
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            count      <= {WIDTH{1'b0}};
            step_pulse <= 1'b0;
        end else begin
            step_pulse <= 1'b0; // por defecto; se activa 1 ciclo solo si hubo paso valido
            case ({ab_prev, ab_curr})
                4'b00_01, 4'b01_11, 4'b11_10, 4'b10_00: begin
                    count      <= count + 1'b1;
                    step_pulse <= 1'b1;
                end
                4'b00_10, 4'b10_11, 4'b11_01, 4'b01_00: begin
                    count      <= count - 1'b1;
                    step_pulse <= 1'b1;
                end
                default: begin
                    // sin cambio, o un salto invalido (ruido/rebote) -- se ignora
                end
            endcase
        end
    end

endmodule
