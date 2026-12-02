// vl53l0x_bringup.v
// Orquesta el encendido secuencial de los 2 VL53L0X a traves de sus
// pines XSHUT, para que no aparezcan los dos en la misma direccion I2C
// de fabrica (0x29) al mismo tiempo. Orden:
//   1. Ambos XSHUT en bajo (sensores apagados/en reset) al arrancar.
//   2. Se enciende SOLO el izquierdo -> arranca en 0x29 -> se le avisa
//      a su vl53l0x_driver.v que se reasigne a una direccion nueva
//      (0x30, definido en el parametro del driver, no aqui).
//   3. Una vez que el izquierdo confirma ("izquierdo_listo"), se
//      enciende el derecho -> arranca en 0x29, que ya quedo libre.
// A partir de ahi, ambos vl53l0x_driver.v quedan midiendo en bucle.
//
// TIMEOUT (agregado en depuracion): la espera del paso 3 ya no es
// infinita. Si el izquierdo no contesta en 200 ms (desconectado o
// dañado), se sigue igual al paso 4 para que el derecho al menos
// funcione. Antes, con el izquierdo ausente, se quedaba trabado ahi
// para siempre y NINGUNO de los dos sensores llegaba a encenderse.
module vl53l0x_bringup #(
    parameter CLK_FREQ = 27_000_000
)(
    input  wire clk,
    input  wire rst_n,

    input  wire izquierdo_listo,  // desde la instancia izquierda de vl53l0x_driver.v

    output reg  xshut_izquierdo,
    output reg  xshut_derecho,
    output reg  habilitar_izquierdo,
    output reg  habilitar_derecho
);
    // ===================================================================
    // BUG CORREGIDO: EL PULSO DE RESET DURABA 37 NANOSEGUNDOS
    // ===================================================================
    // S_RESET bajaba los dos XSHUT y saltaba al siguiente estado EN EL
    // MISMO CICLO DE RELOJ, y ese estado los volvia a subir. O sea que el
    // pulso de apagado duraba un ciclo: 37 ns. El VL53L0X necesita
    // milisegundos para apagarse de verdad.
    //
    // CONSECUENCIA: los sensores NUNCA se reseteaban. Y como la direccion
    // I2C del VL53L0X es VOLATIL -- solo vuelve a 0x29 cuando el chip se
    // apaga de verdad -- el sensor izquierdo se quedaba pegado en 0x30 de
    // la corrida anterior. El driver le hablaba en 0x29, el sensor no
    // contestaba, y "medicion_valida" nunca subia. Por eso el modo Auto
    // no arrancaba.
    //
    // Tambien explica por que funcionaba despues de desconectar y volver
    // a conectar la alimentacion (ahi si se apaga de verdad) y por que el
    // bitstream de diagnostico si llegaba al paso 157: ese usaba 20 ms.
    localparam integer CICLOS_APAGADO = (CLK_FREQ / 1000) * 20; // XSHUT abajo: reset real

    // Tiempo de arranque de cada VL53L0X tras soltar su XSHUT (el
    // datasheet pide un poco mas de 1.2ms; se usan 10ms de margen, los
    // mismos que usaba el diagnostico que si funciono).
    localparam integer CICLOS_BOOT = (CLK_FREQ / 1000) * 10;

    // Cuanto esperar a que el izquierdo confirme antes de seguir sin el.
    localparam integer CICLOS_TIMEOUT = (CLK_FREQ / 1000) * 200; // 200 ms

    localparam S_RESET      = 3'd0,
               S_BOOT_IZQ   = 3'd1,
               S_ESPERA_IZQ = 3'd2,
               S_BOOT_DER   = 3'd3,
               S_LISTO      = 3'd4;

    reg [2:0]  estado   = S_RESET;
    reg [31:0] contador = 0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            estado   <= S_RESET;
            contador <= 0;
            xshut_izquierdo     <= 1'b0;
            xshut_derecho       <= 1'b0;
            habilitar_izquierdo <= 1'b0;
            habilitar_derecho   <= 1'b0;
        end else begin
            case (estado)
                S_RESET: begin
                    // Los dos apagados y SE ESPERA DE VERDAD. Esta espera
                    // es lo que le devuelve la direccion 0x29 a los dos
                    // sensores; sin ella el izquierdo se queda en 0x30.
                    xshut_izquierdo <= 1'b0;
                    xshut_derecho   <= 1'b0;
                    if (contador >= CICLOS_APAGADO - 1) begin
                        contador <= 0;
                        estado   <= S_BOOT_IZQ;
                    end else begin
                        contador <= contador + 1'b1;
                    end
                end

                S_BOOT_IZQ: begin
                    xshut_izquierdo <= 1'b1; // enciende SOLO el izquierdo; el derecho sigue apagado
                    if (contador >= CICLOS_BOOT - 1) begin
                        contador <= 0;
                        habilitar_izquierdo <= 1'b1;
                        estado <= S_ESPERA_IZQ;
                    end else begin
                        contador <= contador + 1'b1;
                    end
                end

                S_ESPERA_IZQ: begin
                    // espera hasta que el driver izquierdo confirme que ya
                    // se reasigno a su direccion final (0x30) -- pero con
                    // timeout, para no trabarse si el sensor no esta.
                    if (izquierdo_listo || contador >= CICLOS_TIMEOUT - 1) begin
                        contador <= 0;
                        estado   <= S_BOOT_DER;
                    end else begin
                        contador <= contador + 1'b1;
                    end
                end

                S_BOOT_DER: begin
                    xshut_derecho <= 1'b1; // ahora si enciende el derecho -- 0x29 ya esta libre
                    if (contador >= CICLOS_BOOT - 1) begin
                        habilitar_derecho <= 1'b1;
                        estado <= S_LISTO;
                    end else begin
                        contador <= contador + 1'b1;
                    end
                end

                S_LISTO: begin
                    // ambos sensores ya estan operando en bucle continuo
                end

                default: estado <= S_RESET;
            endcase
        end
    end
endmodule
