// medidor_velocidad.v
// Convierte los pulsos que entrega quad_decoder.v en una medida de
// velocidad real: cuenta cuantos pulsos hubo en una ventana de tiempo
// fija (por defecto 50ms), y esa cantidad de pulsos ES la "velocidad
// real" que se compara contra el setpoint en control_traccion.v.
//
// Entre mas rapido gire el motor, mas pulsos van a caber en la misma
// ventana de 50ms -- por eso este numero sirve directamente como medida
// de velocidad, sin necesidad de calcular RPM ni distancia todavia.
module medidor_velocidad #(
    parameter CLK_FREQ   = 27_000_000,
    parameter VENTANA_MS = 50
)(
    input  wire       clk,
    input  wire       rst_n,
    input  wire       step_pulse,  // viene de quad_decoder.v
    output reg  [7:0] velocidad    // pulsos contados en la ultima ventana (saturado en 255)
);
    localparam integer CICLOS_VENTANA = (CLK_FREQ / 1000) * VENTANA_MS;

    reg [31:0] contador_tiempo = 0;
    reg [7:0]  contador_pulsos = 0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            contador_tiempo <= 0;
            contador_pulsos <= 0;
            velocidad       <= 0;
        end else if (contador_tiempo >= CICLOS_VENTANA - 1) begin
            contador_tiempo <= 0;
            velocidad       <= contador_pulsos; // "publica" el resultado de la ventana que acaba de cerrar
            contador_pulsos <= 0;
        end else begin
            contador_tiempo <= contador_tiempo + 1'b1;
            if (step_pulse && contador_pulsos != 8'hFF) begin
                contador_pulsos <= contador_pulsos + 1'b1;
            end
        end
    end
endmodule
