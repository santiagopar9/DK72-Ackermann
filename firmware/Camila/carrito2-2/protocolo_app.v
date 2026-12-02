// protocolo_app.v
// Interpreta los bytes que llegan de uart_rx.v (uno a la vez) segun un
// protocolo simple:
//   - Byte 0xFE  -> activa el modo Auto
//   - Byte 0xFD  -> vuelve a modo Manual
//   - Byte 0xFF  -> marca el INICIO de un frame de setpoint; los
//                   siguientes 2 bytes son angulo y velocidad (con
//                   signo, complemento a 2), en ese orden
//
// Los valores 0xFF/0xFE/0xFD SOLO se interpretan como comandos cuando
// se reciben "sueltos" (esperando el inicio de algo nuevo) -- una vez
// que 0xFF marca el inicio de un frame, los 2 bytes que le siguen se
// toman tal cual como datos, sin importar su valor.
module protocolo_app (
    input  wire clk,
    input  wire rst_n,
    input  wire [7:0] dato,
    input  wire       dato_valido,

    output reg  signed [7:0] angulo_uart,
    output reg  signed [7:0] velocidad_uart,
    output reg               modo_auto
);
    localparam BYTE_INICIO_FRAME = 8'hFF;
    localparam BYTE_MODO_AUTO    = 8'hFE;
    localparam BYTE_MODO_MANUAL  = 8'hFD;

    localparam S_ESPERANDO = 2'd0,
               S_ANGULO    = 2'd1,
               S_VELOCIDAD = 2'd2;

    reg [1:0] estado = S_ESPERANDO;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            estado         <= S_ESPERANDO;
            angulo_uart    <= 8'sd0;
            velocidad_uart <= 8'sd0;
            modo_auto      <= 1'b0;
        end else if (dato_valido) begin
            case (estado)
                S_ESPERANDO: begin
                    if (dato == BYTE_INICIO_FRAME)      estado <= S_ANGULO;
                    else if (dato == BYTE_MODO_AUTO)    modo_auto <= 1'b1;
                    else if (dato == BYTE_MODO_MANUAL)  modo_auto <= 1'b0;
                    // cualquier otro byte suelto se ignora
                end
                S_ANGULO: begin
                    angulo_uart <= dato;
                    estado <= S_VELOCIDAD;
                end
                S_VELOCIDAD: begin
                    velocidad_uart <= dato;
                    estado <= S_ESPERANDO;
                end
                default: estado <= S_ESPERANDO;
            endcase
        end
    end
endmodule
