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
    // Tiempo de arranque de cada VL53L0X tras soltar su XSHUT (el
    // datasheet pide un poco mas de 1.2ms; se usan 2ms de margen).
    localparam integer CICLOS_BOOT = (CLK_FREQ / 1000) * 2;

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
                    xshut_izquierdo <= 1'b0;
                    xshut_derecho   <= 1'b0;
                    contador <= 0;
                    estado   <= S_BOOT_IZQ;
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
                    // espera hasta que el driver izquierdo confirme que
                    // ya se reasigno a su direccion final (0x30)
                    if (izquierdo_listo) begin
                        contador <= 0;
                        estado <= S_BOOT_DER;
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
