`timescale 1ns/1ps
// tb_control_direccion.v
//
// Testbench del lazo proporcional de direccion. El modulo es puramente
// combinacional (sin clk/rst_n), asi que el testbench solo aplica
// estimulos y espera un tiempo chico antes de revisar -- no hace falta
// reloj para el DUT en si, pero se usa igual para separar los casos de
// forma prolija en la forma de onda si alguien la quiere mirar despues.
//
// Hallazgo que deja documentado este testbench (no corregido aqui, es
// una decision de diseño que le toca a Tomas/Santiago, no a un
// testbench): con WIDTH=8 (el valor por defecto que usa el proyecto),
// el error maximo representable entre dos angulos de 8 bits con signo
// es 255 (de +127 a -128), lo que da un duty_prop maximo de 255>>2=63.
// Como DUTY_MAX=180 nunca se alcanza matematicamente con estos
// parametros, la rama de saturacion superior del modulo es codigo
// inalcanzable mientras WIDTH siga en 8 -- no es un bug de este modulo,
// pero si cambia WIDTH o KP_SHIFT conviene revisar este testbench.

module tb_control_direccion;

    reg clk = 0;
    always #10 clk = ~clk;

    reg  signed [7:0] angulo_setpoint = 0;
    reg  signed [7:0] angulo_real     = 0;
    wire in1, in2;
    wire [7:0] duty;

    control_direccion #(
        .WIDTH(8), .TOLERANCIA(8'd2), .KP_SHIFT(2),
        .DUTY_MIN(8'd60), .DUTY_MAX(8'd180)
    ) dut (
        .angulo_setpoint(angulo_setpoint),
        .angulo_real(angulo_real),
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

    task aplicar(input signed [7:0] sp, input signed [7:0] real_); begin
        @(posedge clk);
        angulo_setpoint = sp;
        angulo_real     = real_;
        #1; // dejar que el always @(*) combinacional se estabilice
    end endtask

    initial begin
        $display("=== Caso 1: error = 0, el carro ya esta en el angulo pedido ===");
        aplicar(8'sd10, 8'sd10);
        check(duty == 8'd0, "duty=0 cuando setpoint==real");
        check(in1 == 1'b0 && in2 == 1'b0, "ningun sentido activo cuando ya esta en el angulo");

        $display("=== Caso 2: error chico, dentro de la tolerancia (no debe moverse) ===");
        aplicar(8'sd10, 8'sd12); // error = -2, abs=2, TOLERANCIA=2 -> NO es "fuera" (estrictamente mayor)
        check(duty == 8'd0, "duty=0 con error_abs == TOLERANCIA exacta (no estrictamente mayor)");
        check(in1 == 1'b0 && in2 == 1'b0, "sin sentido activo todavia, esta en la zona muerta");

        $display("=== Caso 3: error justo arriba de la tolerancia, hacia un lado ===");
        aplicar(8'sd10, 8'sd13); // error = -3, abs=3 > 2 -> fuera de tolerancia, real>setpoint
        check(duty == 8'd60, "duty satura al minimo (DUTY_MIN) con error chico fuera de tolerancia");
        check(in1 == 1'b1 && in2 == 1'b0, "real > setpoint -> in1 (un sentido)");

        $display("=== Caso 4: mismo caso pero del otro lado (real < setpoint) ===");
        aplicar(8'sd13, 8'sd10); // error = +3, abs=3 > 2
        check(duty == 8'd60, "duty satura al minimo tambien del otro lado");
        check(in1 == 1'b0 && in2 == 1'b1, "real < setpoint -> in2 (el otro sentido)");

        $display("=== Caso 5: zona proporcional, sin saturar (ni arriba ni abajo) ===");
        aplicar(8'sd127, -8'sd128); // error = 255 (el maximo representable con WIDTH=8)
        check(duty == 8'd63, "duty_prop = 255>>2 = 63, cae dentro de [DUTY_MIN,DUTY_MAX] sin saturar");
        check(in2 == 1'b1 && in1 == 1'b0, "sentido correcto con el error maximo positivo");

        $display("=== Caso 6: saturacion a DUTY_MAX -- documentado como inalcanzable con WIDTH=8 ===");
        $display("  [INFO] con WIDTH=8 el error_abs maximo posible es 255 -> duty_prop maximo = 63.");
        $display("  [INFO] DUTY_MAX=180 nunca se alcanza con estos parametros; no se puede ejercitar");
        $display("  [INFO] esta rama sin cambiar WIDTH o KP_SHIFT. Queda como hallazgo, no como fallo.");

        $display("");
        if (errores == 0)
            $display(">>> TODOS LOS CASOS PASARON (0 fallos)");
        else
            $display(">>> %0d CASO(S) FALLARON", errores);

        $finish;
    end

endmodule
