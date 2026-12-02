`timescale 1ns/1ps
// tb_control_traccion.v
//
// Testbench del lazo proporcional de traccion. Modulo combinacional,
// igual que control_direccion.v -- mismo estilo de testbench.
//
// Hallazgo real que este testbench deja documentado (no corregido
// aqui -- es una decision de diseno, le toca a Tomas/Santiago
// confirmar si es intencional): a diferencia de control_direccion.v,
// este modulo CALCULA "fuera_de_tolerancia" pero nunca lo usa para
// decidir el duty -- el duty solo se pone en 0 cuando adelante==0 Y
// reversa==0 (setpoint==0). Esto quiere decir que, a diferencia de la
// direccion, la traccion NUNCA tiene una "zona muerta" cerca del
// setpoint mientras se este pidiendo movimiento: si el error es chico
// pero el setpoint no es cero, el duty igual satura al minimo
// (DUTY_MIN) en vez de bajar a 0. El Caso 2 de abajo deja esto
// verificado explicitamente, para que quede como hallazgo confirmado
// y no como sospecha.
//
// Tambien documentado: con WIDTH=8, el error_abs maximo posible (entre
// un setpoint_abs de hasta 128 y una velocidad_real de hasta 255
// sin signo) da un duty_prop maximo de 128>>1=64, muy por debajo de
// DUTY_MAX=255 -- esa rama de saturacion tampoco se puede ejercitar
// con estos parametros, igual que en control_direccion.v.

module tb_control_traccion;

    reg clk = 0;
    always #10 clk = ~clk;

    reg  signed [7:0] velocidad_setpoint = 0;
    reg         [7:0] velocidad_real     = 0;
    wire in1, in2;
    wire [7:0] duty;

    control_traccion #(
        .WIDTH(8), .TOLERANCIA(8'd2), .KP_SHIFT(1),
        .DUTY_MIN(8'd50), .DUTY_MAX(8'd255)
    ) dut (
        .velocidad_setpoint(velocidad_setpoint),
        .velocidad_real(velocidad_real),
        .in1(in1), .in2(in2), .duty(duty)
    );

    integer errores = 0;
    task check(input cond, input [8*110-1:0] nombre); begin
        if (cond) $display("  [OK]   %0s", nombre);
        else begin
            $display("  [FAIL] %0s", nombre);
            errores = errores + 1;
        end
    end endtask

    task aplicar(input signed [7:0] sp, input [7:0] real_); begin
        @(posedge clk);
        velocidad_setpoint = sp;
        velocidad_real     = real_;
        #1;
    end endtask

    initial begin
        $display("=== Caso 1: setpoint=0, el carro debe quedar detenido sin importar la velocidad real ===");
        aplicar(8'sd0, 8'd100);
        check(duty == 8'd0, "duty=0 con setpoint=0 aunque haya velocidad real distinta de 0");
        check(in1 == 1'b0 && in2 == 1'b0, "ningun sentido activo con setpoint=0");

        $display("=== Caso 2: HALLAZGO -- error chico (dentro de tolerancia) NO pone duty en 0 ===");
        aplicar(8'sd50, 8'd49); // error=1, abs=1 <= TOLERANCIA(2) -> fuera_de_tolerancia=0, pero no se usa
        check(duty == 8'd50, "duty satura a DUTY_MIN igual, aunque el error este dentro de tolerancia (ver nota de cabecera)");
        check(in1 == 1'b1 && in2 == 1'b0, "sentido adelante activo");

        $display("=== Caso 3: adelante, error moderado, saturacion al minimo ===");
        aplicar(8'sd50, 8'd20); // error=30, abs=30, duty_prop=30>>1=15 < DUTY_MIN(50)
        check(duty == 8'd50, "duty satura a DUTY_MIN con error moderado");
        check(in1 == 1'b1 && in2 == 1'b0, "sentido adelante");

        $display("=== Caso 4: reversa, zona proporcional sin saturar ===");
        aplicar(-8'sd100, 8'd0); // adelante=0,reversa=1, setpoint_abs=100, error=100, duty_prop=100>>1=50
        check(duty == 8'd50, "duty_prop=50 coincide justo con DUTY_MIN (limite, no satura hacia abajo)");
        check(in1 == 1'b0 && in2 == 1'b1, "sentido reversa activo, no adelante");

        $display("=== Caso 5: borde de complemento a 2, setpoint en el valor mas negativo posible (-128) ===");
        // -128 es el unico valor de 8 bits con signo que no tiene positivo
        // equivalente representable (-(-128) desborda) -- este caso
        // confirma que el modulo lo maneja bien de todas formas, gracias
        // a como Verilog concatena los bits en la cuenta del error.
        aplicar(-8'sd128, 8'd0);
        check(duty == 8'd64, "con setpoint=-128 el error se calcula igual correctamente (duty_prop=128>>1=64)");
        check(in1 == 1'b0 && in2 == 1'b1, "reversa activa, sin desborde raro en el sentido");

        $display("=== Caso 6: saturacion a DUTY_MAX -- documentado como inalcanzable con WIDTH=8 ===");
        $display("  [INFO] con WIDTH=8 el duty_prop maximo posible es 64 (de velocidad_real=0, setpoint=-128).");
        $display("  [INFO] DUTY_MAX=255 nunca se alcanza con estos parametros. Queda como hallazgo, no como fallo.");

        $display("");
        if (errores == 0)
            $display(">>> TODOS LOS CASOS PASARON (0 fallos)");
        else
            $display(">>> %0d CASO(S) FALLARON", errores);

        $finish;
    end

endmodule
