// logica_auto.v
// Maquina de estados del modo Auto: avanza en linea recta, y si algun
// VL53L0X detecta un obstaculo cerca, se detiene, decide hacia que lado
// girar (el lado donde el sensor mide MAS distancia libre), gira hasta
// que el camino vuelva a estar despejado, y sigue avanzando. Si el
// obstaculo esta MUY cerca de ambos lados a la vez (no hay espacio para
// girar sin chocar), retrocede un poco primero.
//
// "angulo_auto"/"velocidad_auto" son setpoints, en el MISMO formato que
// usan selector_fuente.v / modo_selector.v y los lazos de control --
// este modulo NO maneja motores directamente, solo decide "hacia donde"
// y "que tan rapido", como si fuera un joystick fantasma.
module logica_auto #(
    parameter CLK_FREQ             = 27_000_000,
    parameter DISTANCIA_MINIMA_MM  = 16'd300, // por debajo de esto, hay que reaccionar
    parameter DISTANCIA_CRITICA_MM = 16'd120, // por debajo de esto en AMBOS lados, mejor retroceder primero
    parameter signed [7:0] VELOCIDAD_AVANCE = 8'sd60, // setpoint de velocidad al avanzar recto
    parameter signed [7:0] VELOCIDAD_GIRO   = 8'sd40, // setpoint de velocidad mientras gira (mas lento = mas control)
    parameter signed [7:0] ANGULO_GIRO      = 8'sd30, // magnitud del angulo de giro al esquivar
    parameter CICLOS_PAUSA     = CLK_FREQ / 5, // ~200ms de pausa antes de decidir hacia donde girar
    parameter CICLOS_RETROCESO = CLK_FREQ / 2  // ~500ms retrocediendo antes de intentar girar
)(
    input  wire clk,
    input  wire rst_n,
    input  wire modo_auto,   // 1 = el modo Auto esta activo de verdad (desde modo_selector.v)

    input  wire [15:0] distancia_izq_mm,
    input  wire [15:0] distancia_der_mm,

    output reg signed [7:0] angulo_auto,
    output reg signed [7:0] velocidad_auto
);
    localparam S_AVANZAR    = 3'd0,
               S_DETENER    = 3'd1,
               S_GIRAR      = 3'd2,
               S_RETROCEDER = 3'd3;

    reg [2:0]  estado = S_AVANZAR;
    reg [31:0] contador = 0;
    reg        girar_a_la_derecha = 1'b0; // hacia donde se decidio girar esta vez

    wire obstaculo_izq          = (distancia_izq_mm < DISTANCIA_MINIMA_MM);
    wire obstaculo_der          = (distancia_der_mm < DISTANCIA_MINIMA_MM);
    wire obstaculo_critico_izq  = (distancia_izq_mm < DISTANCIA_CRITICA_MM);
    wire obstaculo_critico_der  = (distancia_der_mm < DISTANCIA_CRITICA_MM);
    wire camino_despejado       = !obstaculo_izq && !obstaculo_der;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            estado         <= S_AVANZAR;
            contador       <= 0;
            angulo_auto    <= 8'sd0;
            velocidad_auto <= 8'sd0;
        end else if (!modo_auto) begin
            // el modo Auto no esta activo ahora mismo -- se mantiene
            // "listo" en S_AVANZAR para que, apenas se active, empiece
            // desde cero revisando los sensores, en vez de retomar a la
            // mitad de un giro viejo de la ultima vez que estuvo activo
            estado         <= S_AVANZAR;
            contador       <= 0;
            angulo_auto    <= 8'sd0;
            velocidad_auto <= 8'sd0;
        end else begin
            case (estado)

                S_AVANZAR: begin
                    angulo_auto    <= 8'sd0;
                    velocidad_auto <= VELOCIDAD_AVANCE;
                    if (obstaculo_izq || obstaculo_der) begin
                        contador <= 0;
                        estado   <= (obstaculo_critico_izq && obstaculo_critico_der)
                                    ? S_RETROCEDER : S_DETENER;
                    end
                end

                S_RETROCEDER: begin
                    angulo_auto    <= 8'sd0;
                    velocidad_auto <= -VELOCIDAD_AVANCE; // reversa
                    if (contador >= CICLOS_RETROCESO - 1) begin
                        contador <= 0;
                        estado   <= S_DETENER;
                    end else begin
                        contador <= contador + 1'b1;
                    end
                end

                S_DETENER: begin
                    angulo_auto    <= 8'sd0;
                    velocidad_auto <= 8'sd0;
                    if (contador >= CICLOS_PAUSA - 1) begin
                        // gira hacia el lado que mida MAS distancia libre
                        girar_a_la_derecha <= (distancia_der_mm > distancia_izq_mm);
                        contador <= 0;
                        estado   <= S_GIRAR;
                    end else begin
                        contador <= contador + 1'b1;
                    end
                end

                S_GIRAR: begin
                    velocidad_auto <= VELOCIDAD_GIRO;
                    angulo_auto    <= girar_a_la_derecha ? ANGULO_GIRO : -ANGULO_GIRO;
                    if (camino_despejado) begin
                        estado <= S_AVANZAR;
                    end
                end

                default: estado <= S_AVANZAR;
            endcase
        end
    end
endmodule
