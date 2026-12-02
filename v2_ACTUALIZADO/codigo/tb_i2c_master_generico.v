`timescale 1ns/1ps
// tb_i2c_master_generico.v
//
// Testbench del maestro I2C generico (capa 1, el modulo de mas riesgo
// del proyecto por ser compartido por los 5 dispositivos del bus).
// Cubre lo que pide el SKILL.md del proyecto (Paso 4): caso nominal
// (escritura y lectura, 1 y varios bytes), reset a mitad de una
// transaccion, valores limite/saturacion (num_bytes=0 y
// num_bytes=MAX_BYTES), y un modelo de esclavo que responde con
// ACK/NACK real sobre las lineas scl/sda, no simulado por fuera del
// protocolo.
//
// Alcance cubierto por el modelo de esclavo (honesto, no se simula
// absolutamente todo):
// - Lectura de 1 a MAX_BYTES bytes, con ACK/NACK real bit a bit.
// - Escritura de exactamente 1 byte de dato (patron real que usan hoy
//   los drivers del proyecto: fijar/escribir un registro de 1 byte).
//   Escrituras de mas de 1 byte de datos no se ejercitan aqui porque
//   ningun driver del proyecto las usa todavia -- si eso cambia, hay
//   que ampliar la tarea de la esclava.
// - Direccion sin respuesta (dispositivo desconectado): el esclavo se
//   queda totalmente pasivo durante toda la transaccion.
//
// Simplificacion deliberada de este testbench (no es un BFM de bus
// generico): despues de acusar recibo del registro, la esclava mira
// la señal interna `rw_lat` del propio DUT (referencia jerarquica
// `dut.rw_lat`) para saber si debe esperar un RESTART (lectura) o si
// el byte de dato sigue directo (escritura), en vez de inferirlo solo
// de las transiciones electricas de scl/sda. Para un testbench dirigido
// que verifica ESTE modulo puntual es una simplificacion razonable;
// no serviria como modelo de esclavo para verificar un maestro de
// terceros del que no se puede ver el interior.

module tb_i2c_master_generico;

    // ---------------- señales hacia el DUT ----------------
    reg         clk = 0;
    reg         rst_n = 0;
    reg         start = 0;
    reg  [6:0]  slave_addr = 0;
    reg  [7:0]  reg_addr = 0;
    reg         rw = 0;
    reg  [2:0]  num_bytes = 0;
    reg  [31:0] data_in = 0;   // MAX_BYTES*8 = 32 bits, con MAX_BYTES=4

    wire        busy;
    wire        done;
    wire        ack_error;
    wire [31:0] data_out;

    wire        sda;
    wire        scl;

    // pull-up del bus: si nadie maneja sda, queda en 1, igual que un
    // bus I2C real con su resistencia de pull-up.
    pullup (sda);

    i2c_master_generico #(
        .CLK_FREQ (27_000_000),
        .I2C_FREQ (100_000),
        .MAX_BYTES(4)
    ) dut (
        .clk        (clk),
        .rst_n      (rst_n),
        .start      (start),
        .slave_addr (slave_addr),
        .reg_addr   (reg_addr),
        .rw         (rw),
        .num_bytes  (num_bytes),
        .data_in    (data_in),
        .busy       (busy),
        .done       (done),
        .ack_error  (ack_error),
        .data_out   (data_out),
        .sda        (sda),
        .scl        (scl)
    );

    // reloj: el periodo exacto no cambia el comportamiento funcional
    // que se esta verificando, solo el tiempo simulado.
    always #10 clk = ~clk;

    // ---------------- modelo de esclavo I2C ----------------
    reg        slave_oe  = 1'b0;
    reg        slave_sda = 1'b1;
    assign sda = slave_oe ? slave_sda : 1'bz;

    reg [6:0] cfg_slave_addr = 7'h36;   // direccion que el esclavo reconoce
    reg       cfg_nack_addr  = 1'b0;    // 1 = simular dispositivo desconectado
    reg [7:0] cfg_tx0 = 8'h00, cfg_tx1 = 8'h00, cfg_tx2 = 8'h00, cfg_tx3 = 8'h00;

    task esperar_start; begin : t_start
        forever begin
            @(negedge sda);
            if (scl === 1'b1) disable t_start;
        end
    end endtask

    task esperar_stop; begin : t_stop
        forever begin
            @(posedge sda);
            if (scl === 1'b1) disable t_stop;
        end
    end endtask

    task recibir_byte(output [7:0] b);
        integer i;
        begin
            for (i = 7; i >= 0; i = i - 1) begin
                @(posedge scl);
                #1;
                b[i] = sda;
            end
            @(negedge scl);
        end
    endtask

    task enviar_ack; begin
        slave_oe  = 1'b1;
        slave_sda = 1'b0;
        @(posedge scl);
        @(negedge scl);
        slave_oe = 1'b0;
    end endtask

    task esperar_sin_ack; begin
        @(posedge scl);
        @(negedge scl);
    end endtask

    // Envia un byte durante una lectura (la esclava maneja sda bit a
    // bit) y devuelve si el maestro respondio NACK (ultimo byte) o ACK
    // (quiere mas bytes). Debe llamarse ya parada justo despues de un
    // negedge de scl -- es como terminan enviar_ack/recibir_byte, asi
    // que encadenan bien.
    task enviar_byte(input [7:0] b, output nack_recibido);
        integer i;
        begin
            for (i = 7; i >= 0; i = i - 1) begin
                slave_oe  = 1'b1;
                slave_sda = b[i];
                @(posedge scl);
                if (i != 0) @(negedge scl);
            end
            @(negedge scl);
            slave_oe = 1'b0;           // soltar: el ack/nack lo maneja el maestro
            @(posedge scl);
            #1;
            nack_recibido = sda;
            @(negedge scl);
        end
    endtask

    reg [7:0] byte_regaddr;
    reg [7:0] byte_recibido;
    reg [7:0] addr_rw_byte;
    reg [6:0] direccion_recibida;
    reg       nack;
    integer   byte_tx_idx;

    initial begin
        forever begin
            esperar_start();
            recibir_byte(addr_rw_byte);
            direccion_recibida = addr_rw_byte[7:1];
            // la primera direccion que manda el maestro SIEMPRE es de
            // escritura (bit R/W=0), incluso cuando la operacion final
            // es una lectura -- asi arma el protocolo real (primero
            // manda el registro que quiere leer).

            if (!cfg_nack_addr && direccion_recibida == cfg_slave_addr) begin
                enviar_ack();

                recibir_byte(byte_regaddr);
                enviar_ack();

                if (dut.rw_lat == 1'b0) begin
                    // escritura: el byte de dato sigue directo
                    recibir_byte(byte_recibido);
                    enviar_ack();
                    esperar_stop();
                end else begin
                    // lectura: viene un RESTART y una segunda direccion
                    // (esta vez con el bit R=1) antes de los datos.
                    esperar_start();
                    recibir_byte(addr_rw_byte);
                    enviar_ack();
                    byte_tx_idx = 0;
                    nack = 1'b0;
                    while (!nack && byte_tx_idx < 4) begin
                        case (byte_tx_idx)
                            0: enviar_byte(cfg_tx0, nack);
                            1: enviar_byte(cfg_tx1, nack);
                            2: enviar_byte(cfg_tx2, nack);
                            3: enviar_byte(cfg_tx3, nack);
                        endcase
                        byte_tx_idx = byte_tx_idx + 1;
                    end
                    esperar_stop();
                end
            end else begin
                // direccion no reconocida: dispositivo "desconectado",
                // no responde nada el resto de la transaccion. El
                // maestro real sigue mandando bits igual (regaddr,
                // dato) sin que nadie los acuse -- esperar_stop() los
                // deja pasar de largo y solo reacciona a la condicion
                // de STOP real del final.
                esperar_sin_ack();
                esperar_stop();
            end
        end
    end

    // ---------------- secuencia de prueba ----------------
    integer errores = 0;

    task iniciar_transaccion(
        input [6:0] p_addr, input [7:0] p_reg, input p_rw,
        input [2:0] p_num, input [31:0] p_data
    ); begin
        @(posedge clk);
        slave_addr = p_addr;
        reg_addr   = p_reg;
        rw         = p_rw;
        num_bytes  = p_num;
        data_in    = p_data;
        start      = 1'b1;
        @(posedge clk);
        start = 1'b0;
    end endtask

    task esperar_done; begin
        @(posedge done);
    end endtask

    task check(input cond, input [8*96-1:0] nombre); begin
        if (cond) $display("  [OK]   %0s", nombre);
        else begin
            $display("  [FAIL] %0s", nombre);
            errores = errores + 1;
        end
    end endtask

    initial begin
        // reset inicial
        rst_n = 0;
        repeat (5) @(posedge clk);
        rst_n = 1;
        repeat (5) @(posedge clk);

        // ===== Caso 1: escritura simple, 1 byte, direccion correcta =====
        $display("=== Caso 1: escritura simple (AS5600-like, 1 byte) ===");
        cfg_slave_addr = 7'h36;
        cfg_nack_addr  = 1'b0;
        iniciar_transaccion(7'h36, 8'h0C, 1'b0, 3'd1, {24'h0, 8'hA5});
        esperar_done();
        check(ack_error == 1'b0, "ack_error=0 con direccion correcta");
        check(byte_recibido == 8'hA5, "el esclavo recibio el byte de dato correcto (0xA5)");

        // ===== Caso 2: lectura simple, 1 byte =====
        $display("=== Caso 2: lectura simple (1 byte) ===");
        cfg_tx0 = 8'h7B;
        iniciar_transaccion(7'h36, 8'h0E, 1'b1, 3'd1, 32'h0);
        esperar_done();
        check(ack_error == 1'b0, "ack_error=0 en lectura de 1 byte");
        check(data_out[7:0] == 8'h7B, "data_out trae el byte leido (0x7B)");

        // ===== Caso 3: lectura de 2 bytes, verificar orden de empaquetado =====
        $display("=== Caso 3: lectura de 2 bytes (orden de empaquetado) ===");
        cfg_slave_addr = 7'h29; // VL53L0X-like
        cfg_tx0 = 8'hAA; // primer byte leido -> debe caer en data_out[7:0]
        cfg_tx1 = 8'h55; // segundo byte leido -> debe caer en data_out[15:8]
        iniciar_transaccion(7'h29, 8'h1E, 1'b1, 3'd2, 32'h0);
        esperar_done();
        check(ack_error == 1'b0, "ack_error=0 en lectura de 2 bytes");
        check(data_out[7:0]  == 8'hAA, "primer byte leido en data_out[7:0]");
        check(data_out[15:8] == 8'h55, "segundo byte leido en data_out[15:8]");

        // ===== Caso 4: direccion sin respuesta (dispositivo desconectado) =====
        $display("=== Caso 4: direccion sin respuesta (NACK) ===");
        cfg_nack_addr = 1'b1;
        iniciar_transaccion(7'h50, 8'h00, 1'b0, 3'd1, 32'h0);
        esperar_done();
        check(ack_error == 1'b1, "ack_error=1 cuando el esclavo no responde");
        check(busy == 1'b0, "busy vuelve a 0 despues de terminar aunque haya NACK");
        cfg_nack_addr = 1'b0;

        // ===== Caso 5: reset a mitad de una transaccion =====
        $display("=== Caso 5: reset a mitad de una transaccion ===");
        cfg_slave_addr = 7'h36;
        iniciar_transaccion(7'h36, 8'h0C, 1'b0, 3'd1, {24'h0, 8'hFF});
        repeat (150) @(posedge clk); // dejar que avance bien a mitad de la transaccion
        rst_n = 0;
        repeat (5) @(posedge clk);
        check(busy == 1'b0, "busy cae a 0 con reset a mitad de transaccion");
        rst_n = 1;
        repeat (5) @(posedge clk);
        // confirmar que el maestro queda operativo: una transaccion
        // limpia despues del reset debe funcionar igual que el caso 1.
        iniciar_transaccion(7'h36, 8'h0C, 1'b0, 3'd1, {24'h0, 8'h5A});
        esperar_done();
        check(ack_error == 1'b0, "despues del reset, una transaccion nueva funciona bien");
        check(byte_recibido == 8'h5A, "y el dato llega correcto (0x5A)");

        // ===== Caso 6: saturacion, MAX_BYTES (4) en una lectura =====
        $display("=== Caso 6: lectura de MAX_BYTES=4 bytes (saturacion) ===");
        cfg_tx0 = 8'h11; cfg_tx1 = 8'h22; cfg_tx2 = 8'h33; cfg_tx3 = 8'h44;
        iniciar_transaccion(7'h36, 8'h00, 1'b1, 3'd4, 32'h0);
        esperar_done();
        check(ack_error == 1'b0, "ack_error=0 leyendo los 4 bytes maximos");
        check(data_out == 32'h44332211, "los 4 bytes se empaquetaron en el orden correcto");

        // ===== Caso 7: valor limite inferior, num_bytes=0 se trata como 1 =====
        $display("=== Caso 7: num_bytes=0 se trata como 1 byte (valor limite) ===");
        cfg_tx0 = 8'h9C;
        iniciar_transaccion(7'h36, 8'h00, 1'b1, 3'd0, 32'h0);
        esperar_done();
        check(ack_error == 1'b0, "ack_error=0 con num_bytes=0");
        check(data_out[7:0] == 8'h9C, "con num_bytes=0 se lee igual 1 byte (0x9C)");

        $display("");
        if (errores == 0)
            $display(">>> TODOS LOS CASOS PASARON (0 fallos)");
        else
            $display(">>> %0d CASO(S) FALLARON", errores);

        $finish;
    end

endmodule
