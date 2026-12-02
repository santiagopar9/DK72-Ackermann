// control_direccion.v  -- VERSION 2 (con rampa de setpoint)
// Lazo de control proporcional para el eje de direccion: compara el
// angulo deseado (setpoint, con signo: negativo = izquierda, positivo =
// derecha) contra el angulo real medido por el AS5600, y ajusta el PWM
// del motor de direccion para reducir el error a cero.
//
// =====================================================================
// NOVEDAD DE LA VERSION 2: RAMPA DEL SETPOINT
// =====================================================================
// SINTOMA: la direccion se sentia "super sensible" desde la app -- un
// movimiento pequeño del control y el motor salia disparado.
//
// CAUSA: no habia rampa. Apenas el error superaba la tolerancia, el duty
// saltaba de 0 a DUTY_MIN (110), que ya es casi la mitad de la potencia.
// No existe un "moverse despacio": o esta quieto, o va a 110 como minimo.
// Si la app manda un salto grande con un toque pequeño, el motor lo
// ejecuta entero de golpe.
//
// ARREGLO: el setpoint que entra ya no se usa directo. Se persigue con
// una rampa interna a GRADOS_POR_SEG grados por segundo. Aunque la app
// mande un salto de 0 a 18 grados de un tiron, el objetivo interno se
// mueve suave y el motor lo sigue sin brincos.
//
// Esto NO depende de la app: arregla la sensibilidad venga el salto de
// donde venga. Y tampoco reduce el recorrido -- llega al mismo angulo
// final, solo que tarda un poquito.
//
// PARA AJUSTARLO: GRADOS_POR_SEG es la perilla.
//     mas bajo (15)  = mas suave, mas lento en responder
//     mas alto (40)  = mas rapido, mas parecido a como estaba
// Con 25 y un recorrido de 18 grados, ir de un extremo al otro toma
// unos 1.4 segundos.
//
// =====================================================================
// GANANCIA (de la version 1, se mantiene)
// =====================================================================
// Antes el termino proporcional DIVIDIA el error entre 4 (KP_SHIFT=2).
// Con un recorrido mecanico real de solo +-20 grados, el error maximo
// posible es ~40, asi que duty_prop nunca pasaba de 10 -- un rango de
// duty tan angosto que se sentia como ON/OFF. Ahora MULTIPLICA por 2.
//
// OJO CON LA ESCALA DEL SETPOINT: angulo_setpoint tiene que venir en la
// MISMA escala que angulo_real (grados, +-20 como maximo util). Eso se
// ajusta en top.v, no aqui.
//
// =====================================================================
// CAMBIO DE PUERTOS RESPECTO A LA VERSION 1
// =====================================================================
// La rampa necesita reloj, asi que este modulo ahora tiene "clk" y
// "rst_n". En top.v hay que agregarle esos dos a la instancia:
//
//     control_direccion #(.WIDTH(8), .DUTY_MIN(8'd110)) u_control_direccion (
//         .clk(clk), .rst_n(rst_n),                    <-- LINEA NUEVA
//         .angulo_setpoint(...), .angulo_real(...),
//         .in1(...), .in2(...), .duty(...)
//     );
module control_direccion #(
    parameter WIDTH          = 8,
    parameter TOLERANCIA     = 8'd2,    // error minimo para considerar "ya llego"
    parameter DUTY_MIN       = 8'd90,   // piso para vencer la friccion del motor
    parameter DUTY_MAX       = 8'd180,  // techo de seguridad del motor de direccion
    parameter CLK_FREQ       = 27_000_000,
    parameter GRADOS_POR_SEG = 25       // velocidad de la rampa del setpoint
)(
    input  wire                    clk,
    input  wire                    rst_n,
    input  wire signed [WIDTH-1:0] angulo_setpoint,
    input  wire signed [WIDTH-1:0] angulo_real,
    output wire                    in1,   // sentido: hacia la izquierda
    output wire                    in2,   // sentido: hacia la derecha
    output reg  [7:0]              duty   // PWM hacia enb_delantero
);
    // -----------------------------------------------------------------
    // Rampa: el objetivo interno persigue al setpoint de a un grado
    // -----------------------------------------------------------------
    localparam integer CICLOS_POR_GRADO = CLK_FREQ / GRADOS_POR_SEG;

    reg signed [WIDTH-1:0] objetivo = 0;
    reg [31:0]             cnt_rampa = 0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            objetivo  <= 0;
            cnt_rampa <= 0;
        end else if (cnt_rampa >= CICLOS_POR_GRADO - 1) begin
            cnt_rampa <= 0;
            if      (objetivo < angulo_setpoint) objetivo <= objetivo + 1'b1;
            else if (objetivo > angulo_setpoint) objetivo <= objetivo - 1'b1;
        end else begin
            cnt_rampa <= cnt_rampa + 1'b1;
        end
    end

    // -----------------------------------------------------------------
    // Lazo proporcional, igual que antes pero contra el objetivo rampado
    // -----------------------------------------------------------------
    wire signed [WIDTH:0] error     = objetivo - angulo_real; // 1 bit extra para no desbordar
    wire signed [WIDTH:0] error_abs = error[WIDTH] ? -error : error;

    wire fuera_de_tolerancia = (error_abs > TOLERANCIA);

    // error negativo (real > objetivo) -> gira a un lado; positivo -> al otro.
    // SI DESPUES DE CALIBRAR EL IMAN el motor se dispara sin parar hacia
    // un lado, intercambia estas dos lineas -- es el unico cambio que
    // hace falta para invertir el sentido.
    assign in1 = fuera_de_tolerancia &  error[WIDTH];
    assign in2 = fuera_de_tolerancia & ~error[WIDTH];

    // ganancia x2, con 10 bits para que la suma no se desborde antes de
    // compararla contra DUTY_MAX
    wire [9:0] duty_prop = {2'b00, error_abs[7:0]} << 1;
    wire [9:0] duty_sum  = DUTY_MIN + duty_prop;

    always @(*) begin
        if (!fuera_de_tolerancia)     duty = 8'd0;
        else if (duty_sum > DUTY_MAX) duty = DUTY_MAX;
        else                          duty = duty_sum[7:0];
    end
endmodule
