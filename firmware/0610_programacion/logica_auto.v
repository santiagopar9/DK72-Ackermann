// logica_auto.v
// Modo automatico "frena y gira simultaneamente", tal como lo exige el
// CLAUDE.md (seccion "MODO AUTOMATICO - FRENA Y GIRA SIMULTANEAMENTE"):
// el carro NO decide con umbrales binarios (ese es el patron ON/OFF que el
// docente prohibio) -- en cada ciclo calcula DOS referencias continuas,
// proporcionales a las lecturas de los VL53L0X:
//
//   v_ref     = v_max * saturar( (d_min - d_freno) / (d_lento - d_freno) )
//   theta_ref = k * (d_derecha - d_izquierda), saturado a +/-ANGULO_MAX_GRADOS
//
// donde d_min es la MENOR de las dos lecturas (la que manda para frenar).
// REQUISITO VERIFICADO: cita textual del CLAUDE.md, formulas incluidas.
//
// La UNICA parte que sigue siendo una maquina de estados es la maniobra de
// reversa: el mecanismo Ackermann no gira sobre su propio eje (CLAUDE.md,
// "Restriccion cinematica"), asi que si AMBOS lados quedan criticamente
// cerca a la vez no hay espacio para girar sin chocar, y hace falta
// retroceder un poco antes de que la formula de arriba pueda volver a
// actuar. Esto NO es el patron prohibido: no reemplaza la respuesta
// proporcional a la distancia, es una maniobra de seguridad aparte para un
// caso fisico (quedar pegado al obstaculo) que ninguna formula continua
// puede resolver por si sola. El propio CLAUDE.md deja esto como decision
// pendiente y esta es la opcion que ya se habia elegido: implementar la
// reversa.
//
// "angulo_auto"/"velocidad_auto" son setpoints, en el MISMO formato y
// escala que usan selector_fuente.v y los lazos de control -- este modulo
// NO maneja motores directamente, solo decide "hacia donde" y "que tan
// rapido", como si fuera un joystick fantasma:
//   - angulo_auto:    grados con signo, misma escala que angulo_real de
//                      as5600_a_grados.v (negativo = izquierda).
//   - velocidad_auto: misma escala de pulsos/ventana que velocidad_real de
//                      medidor_velocidad.v (positivo = adelante, negativo =
//                      reversa).
//
// ARITMETICA DE PUNTO FIJO (documentado, como exige el CLAUDE.md):
// - La razon "saturar(...)" de la formula de velocidad se calcula en Q8
//   (fraccion de 8 bits: 0 = 0.0, 256 = 1.0).
// - Para que la division de la formula sea un CORRIMIENTO de bits exacto y
//   no un divisor de hardware (caro y lento en la Tang Nano), el rango
//   (d_lento - d_freno) = RANGO_FRENADO_MM DEBE ser una potencia de 2. Por
//   defecto es 512 mm, por eso RANGO_SHIFT = 9 (log2 de 512). Si cambian
//   RANGO_FRENADO_MM, tienen que actualizar RANGO_SHIFT a mano.
// - La ganancia angular "k" tambien se implementa como corrimiento
//   (ANGULO_SHIFT), no como multiplicacion -- mismo truco que usa
//   control_direccion.v con KP_SHIFT en vez de un Kp literal.
//
// SUPUESTO (marcar segun regla de clasificacion del CLAUDE.md): los valores
// por defecto de D_FRENO_MM, RANGO_FRENADO_MM, ANGULO_SHIFT y D_CRITICA_MM
// son de relleno, no vienen de ningun documento ni del docente -- hay que
// calibrarlos con el carro real y el alcance real del VL53L0X (~1.2 m, hasta
// ~2 m en modo largo, segun el propio CLAUDE.md).
module logica_auto #(
    // --- Formula de velocidad: v_ref = v_max * saturar((d_min - d_freno) / RANGO_FRENADO_MM)
    parameter [15:0] D_FRENO_MM         = 16'd150, // por debajo de esto, v_ref = 0 (ya deberia estar frenando)
    parameter [15:0] RANGO_FRENADO_MM   = 16'd512, // DEBE ser potencia de 2 -- ver RANGO_SHIFT arriba
    parameter        RANGO_SHIFT        = 9,       // log2(RANGO_FRENADO_MM). Actualizar a mano si cambia RANGO_FRENADO_MM
    parameter [7:0]  VELOCIDAD_MAX      = 8'd90,   // v_max: setpoint cuando d_min >= D_FRENO_MM + RANGO_FRENADO_MM

    // --- Via libre: por encima de esta distancia NO se esquiva, se va derecho
    // Sin esto, la formula del angulo entra en accion SIEMPRE, incluso con
    // el camino despejado: dos VL53L0X fuera de alcance reportan valores
    // grandes que fluctuan por su cuenta, y esa diferencia (que es ruido,
    // no un obstaculo) hacia que el motor de direccion se moviera solo.
    // Con ANGULO_SHIFT=5 bastan 640 mm de diferencia para saturar a 20
    // grados, asi que el efecto era bien visible.
    //
    // El valor por defecto (700 mm) esta justo por encima de
    // D_FRENO_MM + RANGO_FRENADO_MM = 662 mm, que es donde la formula de
    // velocidad ya manda v_max: mas alla de ahi el carro va a fondo y
    // derecho, que es lo que se espera con la via despejada.
    parameter [15:0] D_LIBRE_MM      = 16'd700, // por encima: direccion centrada
    parameter [15:0] HISTERESIS_MM   = 16'd100, // evita que titile en el umbral

    // --- Formula de angulo: theta_ref = (d_der - d_izq) >>> ANGULO_SHIFT, saturado
    parameter               ANGULO_SHIFT      = 5,      // ganancia k = 1/2^ANGULO_SHIFT -- ajustar en pruebas con el carro real
    parameter signed [7:0]  ANGULO_MAX_GRADOS = 8'sd20, // tope de la formula -- igual al LIMITE_GRADOS de eje_delantero_posicion.v (mecanismo nuevo, +-20 grados acordado con Santiago)

    // --- Maniobra de reversa (caso "pegado al obstaculo", ver Restriccion cinematica del CLAUDE.md)
    parameter        CLK_FREQ            = 27_000_000,
    parameter [15:0] D_CRITICA_MM        = 16'd100, // si AMBOS lados miden menos que esto, no hay espacio para girar: retroceder
    parameter [7:0]  VELOCIDAD_RETROCESO = 8'd50,
    parameter        CICLOS_RETROCESO    = CLK_FREQ / 2 // ~500 ms retrocediendo antes de reintentar
)(
    input  wire clk,
    input  wire rst_n,
    input  wire modo_auto,   // 1 = el modo Auto esta activo de verdad (desde modo_selector.v)

    input  wire [15:0] distancia_izq_mm,
    input  wire [15:0] distancia_der_mm,

    output reg signed [7:0] angulo_auto,
    output reg signed [7:0] velocidad_auto
);
    localparam S_AVANZAR    = 1'd0,
               S_RETROCEDER = 1'd1;

    reg        estado   = S_AVANZAR;
    reg [31:0] contador = 0;

    // -----------------------------------------------------------------
    // d_min: la lectura MAS CORTA de las dos es la que manda para frenar
    // -----------------------------------------------------------------
    wire [15:0] d_min = (distancia_izq_mm < distancia_der_mm) ? distancia_izq_mm
                                                               : distancia_der_mm;

    // Unico punto donde sigue habiendo una comparacion binaria -- pero es
    // el disparador de la maniobra de reversa (seguridad fisica), no un
    // sustituto de la formula de velocidad/angulo.
    wire ambos_criticos = (distancia_izq_mm < D_CRITICA_MM) &&
                           (distancia_der_mm < D_CRITICA_MM);

    // -----------------------------------------------------------------
    // FORMULA DE VELOCIDAD: v_ref = v_max * saturar((d_min - d_freno)/RANGO)
    // -----------------------------------------------------------------
    // Paso 1: delta = d_min - d_freno, saturado a [0, RANGO_FRENADO_MM]
    // ANTES de escalar -- asi "saturar()" queda resuelto en un solo paso
    // (0 = "hay que frenar del todo", RANGO_FRENADO_MM = "ya se puede ir a v_max").
    wire signed [16:0] delta_crudo    = $signed({1'b0, d_min}) - $signed({1'b0, D_FRENO_MM});
    wire        [15:0] delta_saturado = (delta_crudo < 0)                       ? 16'd0 :
                                         (delta_crudo > $signed({1'b0, RANGO_FRENADO_MM})) ? RANGO_FRENADO_MM :
                                         delta_crudo[15:0];

    // Paso 2: razon en Q8 (0..256 representa 0.0..1.0). El corrimiento
    // reemplaza la division porque RANGO_FRENADO_MM es potencia de 2.
    wire [23:0] delta_escalado = delta_saturado << 8;
    wire [8:0]  razon_q8       = delta_escalado >> RANGO_SHIFT; // 0..256, cabe en 9 bits

    // Paso 3: v_ref = v_max * razon_q8, luego se "des-escala" (>>8) para
    // volver a la escala real de velocidad_auto.
    wire [16:0] v_ref_escalado = VELOCIDAD_MAX * razon_q8; // max 90*256 = 23040, cabe en 17 bits
    wire [7:0]  v_ref          = v_ref_escalado >> 8;      // 0..VELOCIDAD_MAX

    // -----------------------------------------------------------------
    // FORMULA DE ANGULO: theta_ref = (d_der - d_izq) >>> ANGULO_SHIFT, saturado
    // -----------------------------------------------------------------
    wire signed [16:0] diff_lateral = $signed({1'b0, distancia_der_mm}) - $signed({1'b0, distancia_izq_mm});
    wire signed [16:0] theta_crudo  = diff_lateral >>> ANGULO_SHIFT; // >>> = corrimiento aritmetico, conserva el signo

    wire signed [7:0] theta_saturado = (theta_crudo >  $signed({1'b0, ANGULO_MAX_GRADOS})) ?  ANGULO_MAX_GRADOS :
                                        (theta_crudo < -$signed({1'b0, ANGULO_MAX_GRADOS})) ? -ANGULO_MAX_GRADOS :
                                        theta_crudo[7:0];

    // -----------------------------------------------------------------
    // VIA LIBRE: si no hay nada cerca, la direccion se queda centrada
    // -----------------------------------------------------------------
    // Con histeresis para que no titile en el umbral: entra a esquivar
    // por debajo de (D_LIBRE_MM - HISTERESIS_MM) y solo vuelve a ir
    // derecho por encima de D_LIBRE_MM. Sin la histeresis, una distancia
    // oscilando alrededor del umbral haria que el angulo saltara entre 0
    // y la formula muchas veces por segundo.
    reg via_libre = 1'b1;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            via_libre <= 1'b1;
        else if (via_libre) begin
            if (d_min < (D_LIBRE_MM - HISTERESIS_MM)) via_libre <= 1'b0;
        end else begin
            if (d_min >= D_LIBRE_MM)                  via_libre <= 1'b1;
        end
    end

    // el angulo que de verdad sale: 0 con la via despejada
    wire signed [7:0] theta_final = via_libre ? 8'sd0 : theta_saturado;

    // -----------------------------------------------------------------
    // Registro de salida: aplica las formulas de arriba cada ciclo, salvo
    // durante la maniobra de reversa (unico estado que no es continuo).
    // -----------------------------------------------------------------
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            estado         <= S_AVANZAR;
            contador       <= 0;
            angulo_auto    <= 8'sd0;
            velocidad_auto <= 8'sd0;
        end else if (!modo_auto) begin
            // el modo Auto no esta activo ahora mismo -- se mantiene
            // "listo" en S_AVANZAR para que, apenas se active, arranque
            // evaluando las formulas desde cero, en vez de retomar a la
            // mitad de una reversa vieja de la ultima vez que estuvo activo
            estado         <= S_AVANZAR;
            contador       <= 0;
            angulo_auto    <= 8'sd0;
            velocidad_auto <= 8'sd0;
        end else begin
            case (estado)

                S_AVANZAR: begin
                    if (ambos_criticos) begin
                        // no hay espacio para girar sin chocar: retroceder
                        // primero (ver Restriccion cinematica en CLAUDE.md)
                        contador       <= 0;
                        estado         <= S_RETROCEDER;
                        angulo_auto    <= 8'sd0;
                        velocidad_auto <= -$signed({1'b0, VELOCIDAD_RETROCESO});
                    end else begin
                        // caso normal: las DOS referencias salen de las
                        // formulas continuas, cada ciclo, sin umbrales
                        angulo_auto    <= theta_final;
                        velocidad_auto <= $signed({1'b0, v_ref});
                    end
                end

                S_RETROCEDER: begin
                    angulo_auto    <= 8'sd0;
                    velocidad_auto <= -$signed({1'b0, VELOCIDAD_RETROCESO});
                    if (contador >= CICLOS_RETROCESO - 1) begin
                        contador <= 0;
                        estado   <= S_AVANZAR; // vuelve a evaluar las formulas, no retoma nada viejo
                    end else begin
                        contador <= contador + 1'b1;
                    end
                end

                default: estado <= S_AVANZAR;
            endcase
        end
    end
endmodule
