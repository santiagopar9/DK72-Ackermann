// telemetria_tx.v  -- VERSION 2 (sin pantalla OLED)
// =========================================================================
// Manda cada 200 ms una linea de TEXTO por uart_tx.v con el estado del
// carro. Al eliminarse la pantalla OLED, esta linea es la UNICA ventana
// que queda para ver que esta pasando adentro, asi que ahora carga
// tambien los tres indicadores de estado que antes daba la pantalla.
//
// FORMATO (19 caracteres, incluido CR LF):
//
//     T+012,045,M,1,0,0<CR><LF>
//      |    |   | | | |
//      |    |   | | | └── VL53L0X DERECHO midiendo      (1 = si)
//      |    |   | | └──── VL53L0X IZQUIERDO midiendo    (1 = si)
//      |    |   | └────── AS5600 listo y calibrado      (1 = si)
//      |    |   └──────── modo: M = manual, A = automatico
//      |    └──────────── velocidad real (pulsos del encoder por ventana)
//      └───────────────── angulo real del AS5600, con signo, en grados
//
// =========================================================================
// COMO SE LEE -- cada bandera explica una falla concreta
// =========================================================================
//
//   La 1a bandera (AS5600) en 0
//       -> El motor de DIRECCION no se va a mover, por diseño.
//          top.v lo bloquea con "direccion_habilitada = en & direccion_lista":
//          sin angulo confiable, moverlo seria a ciegas contra el tope.
//          Si esta en 0, el problema es el AS5600 o el bus I2C, NO el motor.
//
//   La 2a o la 3a (los VL53L0X) en 0
//       -> El modo AUTOMATICO no va a entrar aunque mandes 0xFE.
//          top.v exige los dos midiendo: "auto_permitido = modo_auto &
//          vlI_valida & vlD_valida".
//
//   Las tres en 1
//       -> Todo el I2C esta sano. Si algo no funciona, esta en otro lado.
//
//   NO LLEGA NINGUNA LINEA
//       -> El problema esta antes de la telemetria: el HC-06, el cruce
//          TX/RX, o el emparejamiento. Ver la nota de abajo.
//
// =========================================================================
// COMO VERIFICARLA SIN LA APP
// =========================================================================
// Emparejar el celular con el HC-06 (clave 1234 o 0000), abrir cualquier
// terminal Bluetooth (por ejemplo "Serial Bluetooth Terminal") y conectar.
// Las lineas deben aparecer solas, cinco por segundo.
//
//   Si se ven en el terminal pero no en tu app  -> el problema es la app.
//   Si no se ven en el terminal                 -> el problema es la FPGA,
//                                                  el HC-06 o el cableado.
//
// Eso parte el problema en dos mitades y dice en cual esta, que es
// justamente lo que no se podia saber con el formato binario anterior.
//
// El cruce TX/RX es el error mas comun: el TX del HC-06 va al RX de la
// FPGA (pin 35) y el RX del HC-06 al TX de la FPGA (pin 40).
// =========================================================================
module telemetria_tx #(
    parameter CLK_FREQ     = 27_000_000,
    parameter INTERVALO_MS = 200
)(
    input  wire clk,
    input  wire rst_n,

    input  wire signed [7:0] velocidad_real,
    input  wire signed [7:0] angulo_real,
    input  wire              modo_auto,

    // --- indicadores de estado (nuevos en la version 2) ---
    input  wire              direccion_lista,  // el AS5600 contesta y ya calibro
    input  wire              vl_izq_valida,    // el VL53L0X izquierdo mide
    input  wire              vl_der_valida,    // el VL53L0X derecho mide

    output reg  [7:0] dato,
    output reg        enviar,
    input  wire       ocupado   // de uart_tx.v
);
    localparam integer CICLOS_INTERVALO = (CLK_FREQ / 1000) * INTERVALO_MS;

    // indices 0..18 -> 19 caracteres en total
    localparam integer ULTIMO_CHAR = 18;

    // binario -> BCD de 3 digitos (double dabble), para valores 0..255
    function [11:0] bin_a_bcd(input [7:0] v);
        integer i;
        reg [19:0] s;
        begin
            s = {12'd0, v};
            for (i = 0; i < 8; i = i + 1) begin
                if (s[11:8]  >= 4'd5) s[11:8]  = s[11:8]  + 4'd3;
                if (s[15:12] >= 4'd5) s[15:12] = s[15:12] + 4'd3;
                if (s[19:16] >= 4'd5) s[19:16] = s[19:16] + 4'd3;
                s = s << 1;
            end
            bin_a_bcd = s[19:8];
        end
    endfunction

    wire [7:0]  ang_mag = angulo_real[7]    ? (-angulo_real)    : angulo_real;
    wire [7:0]  vel_mag = velocidad_real[7] ? (-velocidad_real) : velocidad_real;
    wire [11:0] bcd_ang = bin_a_bcd(ang_mag);
    wire [11:0] bcd_vel = bin_a_bcd(vel_mag);

    // caracter numero "idx" de la linea
    function [7:0] char_de(input [4:0] idx);
        begin
            case (idx)
                5'd0:  char_de = "T";
                5'd1:  char_de = angulo_real[7] ? "-" : "+";
                5'd2:  char_de = "0" + bcd_ang[11:8];
                5'd3:  char_de = "0" + bcd_ang[7:4];
                5'd4:  char_de = "0" + bcd_ang[3:0];
                5'd5:  char_de = ",";
                5'd6:  char_de = "0" + bcd_vel[11:8];
                5'd7:  char_de = "0" + bcd_vel[7:4];
                5'd8:  char_de = "0" + bcd_vel[3:0];
                5'd9:  char_de = ",";
                5'd10: char_de = modo_auto ? "A" : "M";
                5'd11: char_de = ",";
                5'd12: char_de = direccion_lista ? "1" : "0";
                5'd13: char_de = ",";
                5'd14: char_de = vl_izq_valida  ? "1" : "0";
                5'd15: char_de = ",";
                5'd16: char_de = vl_der_valida  ? "1" : "0";
                5'd17: char_de = 8'h0D;   // CR
                5'd18: char_de = 8'h0A;   // LF
                default: char_de = 8'h0A;
            endcase
        end
    endfunction

    localparam S_ESPERA      = 3'd0,
               S_LANZAR      = 3'd1,
               S_ESPERA_BUSY = 3'd2,
               S_ESPERA_FIN  = 3'd3;

    reg [2:0]  estado   = S_ESPERA;
    reg [31:0] contador = 0;
    reg [4:0]  idx      = 0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            estado <= S_ESPERA; contador <= 0; idx <= 0; enviar <= 1'b0;
        end else begin
            enviar <= 1'b0;

            case (estado)
                S_ESPERA: begin
                    if (contador >= CICLOS_INTERVALO - 1) begin
                        contador <= 0;
                        idx      <= 0;
                        estado   <= S_LANZAR;
                    end else begin
                        contador <= contador + 1'b1;
                    end
                end

                S_LANZAR: begin
                    if (!ocupado) begin
                        dato   <= char_de(idx);
                        enviar <= 1'b1;
                        estado <= S_ESPERA_BUSY;
                    end
                end

                // Esperar a que el uart CONFIRME que arranco, en vez de
                // asumirlo. Mismo patron que arreglo la condicion de
                // carrera del arbitro I2C.
                S_ESPERA_BUSY: begin
                    if (ocupado) estado <= S_ESPERA_FIN;
                end

                S_ESPERA_FIN: begin
                    if (!ocupado) begin
                        if (idx == ULTIMO_CHAR[4:0]) begin
                            estado <= S_ESPERA;
                        end else begin
                            idx    <= idx + 1'b1;
                            estado <= S_LANZAR;
                        end
                    end
                end

                default: estado <= S_ESPERA;
            endcase
        end
    end
endmodule
