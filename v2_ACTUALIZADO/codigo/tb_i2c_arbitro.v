`timescale 1ns/1ps
// tb_i2c_arbitro.v
//
// Testbench de i2c_arbitro.v: verifica que reparte el (unico) maestro
// I2C generico entre los 5 clientes en el orden fijo documentado
// (ADS1115 -> AS5600 -> VL53L0X izq -> VL53L0X der -> OLED -> repite),
// que solo arranca una transaccion nueva cuando el maestro esta libre,
// que el "done"/"ack_error" de cada turno le llega SOLO al cliente que
// le tocaba (los otros 4 no se mueven), y que un reset a mitad de un
// turno deja al arbitro listo para arrancar limpio de nuevo.
//
// Para aislar al arbitro de verdad (si esto fallara por culpa del
// maestro real, no se sabria cual de los dos esta mal), el maestro
// generico se reemplaza por un maestro FALSO (fake_master, mas abajo):
// un modelo de comportamiento simple que, cada vez que ve "m_start",
// espera una cantidad de ciclos configurable y despues responde con
// "m_done" y un dato/ack_error que el propio test define de antemano.
// Esto SOLO verifica el reparto de turnos y el cableado de señales del
// arbitro -- la verificacion del protocolo I2C real (bits, ACK/NACK
// sobre el bus) ya la cubre tb_i2c_master_generico.v por separado.

module tb_i2c_arbitro;

    reg clk = 0;
    reg rst_n = 0;
    always #10 clk = ~clk;

    // ---- 5 clientes: cada uno pide una transaccion con una direccion
    // distinta, para poder confirmar por la direccion que le llego al
    // maestro falso CUAL cliente es el que realmente tiene el turno.
    reg [6:0] ads_addr    = 7'h48; reg [7:0] ads_reg    = 8'h00; reg ads_rw    = 1'b0; reg [2:0] ads_n    = 3'd1; reg [31:0] ads_din    = 0;
    reg [6:0] as5600_addr = 7'h36; reg [7:0] as5600_reg = 8'h0E; reg as5600_rw = 1'b1; reg [2:0] as5600_n = 3'd2; reg [31:0] as5600_din = 0;
    reg [6:0] vlI_addr    = 7'h30; reg [7:0] vlI_reg    = 8'h1E; reg vlI_rw    = 1'b1; reg [2:0] vlI_n    = 3'd2; reg [31:0] vlI_din    = 0;
    reg [6:0] vlD_addr    = 7'h29; reg [7:0] vlD_reg    = 8'h1E; reg vlD_rw    = 1'b1; reg [2:0] vlD_n    = 3'd2; reg [31:0] vlD_din    = 0;
    reg [6:0] oled_addr   = 7'h3C; reg [7:0] oled_reg   = 8'h00; reg oled_rw   = 1'b0; reg [2:0] oled_n   = 3'd1; reg [31:0] oled_din   = 0;

    wire ads_done, as5600_done, vlI_done, vlD_done, oled_done;
    wire ads_ack_error, as5600_ack_error, vlI_ack_error, vlD_ack_error, oled_ack_error;
    wire [31:0] data_out;

    wire        m_start;
    wire [6:0]  m_slave_addr;
    wire [7:0]  m_reg_addr;
    wire        m_rw;
    wire [2:0]  m_num_bytes;
    wire [31:0] m_data_in;
    reg         m_busy = 0;
    reg         m_done = 0;
    reg         m_ack_error = 0;
    reg  [31:0] m_data_out = 0;

    i2c_arbitro #( .MAX_BYTES(4) ) dut (
        .clk(clk), .rst_n(rst_n),
        .ads_slave_addr(ads_addr), .ads_reg_addr(ads_reg), .ads_rw(ads_rw), .ads_num_bytes(ads_n), .ads_data_in(ads_din), .ads_done(ads_done), .ads_ack_error(ads_ack_error),
        .as5600_slave_addr(as5600_addr), .as5600_reg_addr(as5600_reg), .as5600_rw(as5600_rw), .as5600_num_bytes(as5600_n), .as5600_data_in(as5600_din), .as5600_done(as5600_done), .as5600_ack_error(as5600_ack_error),
        .vlI_slave_addr(vlI_addr), .vlI_reg_addr(vlI_reg), .vlI_rw(vlI_rw), .vlI_num_bytes(vlI_n), .vlI_data_in(vlI_din), .vlI_done(vlI_done), .vlI_ack_error(vlI_ack_error),
        .vlD_slave_addr(vlD_addr), .vlD_reg_addr(vlD_reg), .vlD_rw(vlD_rw), .vlD_num_bytes(vlD_n), .vlD_data_in(vlD_din), .vlD_done(vlD_done), .vlD_ack_error(vlD_ack_error),
        .oled_slave_addr(oled_addr), .oled_reg_addr(oled_reg), .oled_rw(oled_rw), .oled_num_bytes(oled_n), .oled_data_in(oled_din), .oled_done(oled_done), .oled_ack_error(oled_ack_error),
        .data_out(data_out),
        .m_start(m_start), .m_slave_addr(m_slave_addr), .m_reg_addr(m_reg_addr), .m_rw(m_rw), .m_num_bytes(m_num_bytes), .m_data_in(m_data_in),
        .m_busy(m_busy), .m_done(m_done), .m_ack_error(m_ack_error), .m_data_out(m_data_out)
    );

    // ---- maestro falso ----
    // Cada transaccion simulada "tarda" FAKE_LATENCIA ciclos de reloj y
    // responde con ack_error/data_out segun lo que haya cargado el test
    // en cfg_resp_ack_error / cfg_resp_data (asi cada turno puede llevar
    // una respuesta distinta).
    //
    // Implementado como UNA sola FSM sincrona (un solo always, un solo
    // dueño de m_busy/m_done) a proposito: una primera version de este
    // modelo usaba un proceso separado con "forever @(posedge m_start)
    // ... espera ... responde", y quedaba colgado de verdad bajo reset
    // a mitad de turno -- exactamente el mismo tipo de bug que tenia
    // originalmente i2c_master_generico.v con start/tick (ver su propio
    // comentario de start_pending): un wait por flanco puede perderse
    // si el proceso esta ocupado justo cuando el pulso llega. Una FSM
    // sincrona que mira sus entradas en TODOS los ciclos, no solo
    // cuando esta "escuchando", no tiene ese problema.
    localparam integer FAKE_LATENCIA = 5;
    reg        cfg_resp_ack_error = 1'b0;
    reg [31:0] cfg_resp_data      = 32'h0;

    reg        fake_ocupado = 1'b0;
    reg [7:0]  fake_cnt     = 8'd0;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            m_busy       <= 1'b0;
            m_done       <= 1'b0;
            fake_ocupado <= 1'b0;
            fake_cnt     <= 8'd0;
        end else begin
            m_done <= 1'b0;
            if (!fake_ocupado) begin
                if (m_start) begin
                    fake_ocupado <= 1'b1;
                    m_busy       <= 1'b1;
                    fake_cnt     <= 8'd0;
                end
            end else begin
                if (fake_cnt >= FAKE_LATENCIA - 1) begin
                    m_ack_error  <= cfg_resp_ack_error;
                    m_data_out   <= cfg_resp_data;
                    m_done       <= 1'b1;
                    m_busy       <= 1'b0;
                    fake_ocupado <= 1'b0;
                end else begin
                    fake_cnt <= fake_cnt + 1'b1;
                end
            end
        end
    end

    // Guardia de tiempo: si algo se cuelga esperando un evento que
    // nunca llega, que la simulacion termine sola en vez de colgar el
    // proceso para siempre.
    initial begin
        #200000;
        $display(">>> TIMEOUT: la simulacion no termino sola, algo se quedo esperando un evento que nunca llego.");
        $finish;
    end

    // ---------------- secuencia de prueba ----------------
    integer errores = 0;
    task check(input cond, input [8*96-1:0] nombre); begin
        if (cond) $display("  [OK]   %0s", nombre);
        else begin
            $display("  [FAIL] %0s", nombre);
            errores = errores + 1;
        end
    end endtask

    // Espera a que termine UN turno completo y devuelve cual de los 5
    // "_done" de salida se encendio, mas la direccion que el arbitro le
    // paso al maestro falso en ese turno.
    //
    // Importante: se espera por el "_done" de SALIDA del arbitro (hacia
    // el cliente), no por el "m_done" que llega del maestro -- el
    // arbitro propaga m_done->{cliente}_done con un ciclo de reloj de
    // diferencia (nonblocking assignment, normal en logica sincrona).
    // Esperar m_done directamente leia los "_done" de salida un ciclo
    // antes de que el propio arbitro los hubiera puesto en 1.
    task esperar_turno(output [2:0] cliente, output [6:0] addr_vista); begin
        @(posedge ads_done or posedge as5600_done or posedge vlI_done
          or posedge vlD_done or posedge oled_done);
        addr_vista = m_slave_addr;
        cliente = 3'd7; // invalido por defecto, si no se prende ninguno
        if (ads_done)    cliente = 3'd0;
        if (as5600_done) cliente = 3'd1;
        if (vlI_done)    cliente = 3'd2;
        if (vlD_done)    cliente = 3'd3;
        if (oled_done)   cliente = 3'd4;
    end endtask

    reg [2:0] cliente_visto;
    reg [6:0] addr_vista;

    initial begin
        rst_n = 0;
        repeat (5) @(posedge clk);
        rst_n = 1;
        repeat (5) @(posedge clk);

        $display("=== Caso 1: orden de turnos round-robin, una vuelta completa ===");
        cfg_resp_ack_error = 1'b0;
        cfg_resp_data = 32'hCAFEBABE;

        esperar_turno(cliente_visto, addr_vista);
        check(cliente_visto == 3'd0 && addr_vista == ads_addr, "turno 1 = ADS1115 (cliente 0), direccion correcta");

        esperar_turno(cliente_visto, addr_vista);
        check(cliente_visto == 3'd1 && addr_vista == as5600_addr, "turno 2 = AS5600 (cliente 1), direccion correcta");

        esperar_turno(cliente_visto, addr_vista);
        check(cliente_visto == 3'd2 && addr_vista == vlI_addr, "turno 3 = VL53L0X izquierdo (cliente 2), direccion correcta");

        esperar_turno(cliente_visto, addr_vista);
        check(cliente_visto == 3'd3 && addr_vista == vlD_addr, "turno 4 = VL53L0X derecho (cliente 3), direccion correcta");

        esperar_turno(cliente_visto, addr_vista);
        check(cliente_visto == 3'd4 && addr_vista == oled_addr, "turno 5 = OLED (cliente 4), direccion correcta");

        esperar_turno(cliente_visto, addr_vista);
        check(cliente_visto == 3'd0 && addr_vista == ads_addr, "turno 6 vuelve a ADS1115: el round-robin repite bien");

        $display("=== Caso 2: data_out y ack_error llegan solo al cliente del turno ===");
        // ahora mismo deberia estar a punto de arrancar el turno de
        // AS5600 (cliente 1) otra vez, 2do turno de esta segunda vuelta
        cfg_resp_ack_error = 1'b1;
        cfg_resp_data = 32'hDEADBEEF;
        esperar_turno(cliente_visto, addr_vista);
        check(cliente_visto == 3'd1, "turno siguiente es AS5600, como corresponde");
        check(as5600_ack_error == 1'b1, "el ack_error de ESTE turno llego al cliente correcto (AS5600)");
        check(data_out == 32'hDEADBEEF, "el data_out compartido trae el dato de este turno");
        check(ads_done === 1'b0 && vlI_done === 1'b0 && vlD_done === 1'b0 && oled_done === 1'b0,
              "ningun otro cliente vio su propio 'done' encenderse este turno");

        $display("=== Caso 3: no arranca un turno nuevo si el maestro esta ocupado ===");
        // mientras el maestro falso esta en medio de su latencia
        // (m_busy=1), el arbitro no debe mandar otro m_start.
        @(posedge m_start);
        // justo despues de ver m_start, el arbitro pasa a S_TRANSACCION
        // y no debe volver a pulsar m_start hasta el proximo m_done.
        fork : vigilar
            begin
                @(posedge m_start);
                check(1'b0, "NO deberia haber un m_start nuevo antes del m_done del turno anterior");
                disable vigilar;
            end
            begin
                @(posedge m_done);
                check(1'b1, "el arbitro espero correctamente a que el maestro estuviera libre");
                disable vigilar;
            end
        join

        $display("=== Caso 4: reset a mitad de un turno ===");
        @(posedge m_start); // dejar que arranque un turno cualquiera
        repeat (2) @(posedge clk); // y cortarlo a la mitad de la latencia falsa
        rst_n = 0;
        repeat (3) @(posedge clk);
        check(ads_done === 1'b0 && as5600_done === 1'b0 && vlI_done === 1'b0 && vlD_done === 1'b0 && oled_done === 1'b0,
              "ningun 'done' queda pegado en 1 tras el reset a mitad de turno");
        rst_n = 1;
        repeat (3) @(posedge clk);
        cfg_resp_ack_error = 1'b0;
        cfg_resp_data = 32'h11223344;
        esperar_turno(cliente_visto, addr_vista);
        check(cliente_visto == 3'd0 && addr_vista == ads_addr,
              "despues del reset, el arbitro vuelve a arrancar limpio desde el cliente 0 (ADS1115)");

        $display("");
        if (errores == 0)
            $display(">>> TODOS LOS CASOS PASARON (0 fallos)");
        else
            $display(">>> %0d CASO(S) FALLARON", errores);

        $finish;
    end

endmodule
