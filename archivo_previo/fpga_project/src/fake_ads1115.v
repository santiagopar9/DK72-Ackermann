`timescale 1ns/1ps
// fake_ads1115.v
// Modelo de comportamiento de un ADS1115 "falso" para simular i2c_ads1115.v.
// Reacciona al protocolo I2C (START/STOP, ACK/NACK) igual que el chip real.
// Responde con un valor DISTINTO segun el canal que el maestro configuro
// (fake_x / fake_y), para que la simulacion compruebe que joy_x y joy_y
// no se mezclan entre si.

module fake_ads1115 (
    input  wire scl,
    inout  wire sda
);

    localparam [6:0] MY_ADDR    = 7'h48;
    localparam [7:0] REG_CONFIG = 8'h01;
    localparam [7:0] REG_CONV   = 8'h00;

    localparam [15:0] fake_x = 16'h1111; // valor de prueba, canal X
    localparam [15:0] fake_y = 16'h2222; // valor de prueba, canal Y

    reg sda_oe  = 1'b0;
    reg sda_out = 1'b1;
    assign sda = sda_oe ? sda_out : 1'bz;

    reg [7:0]  got_addr;
    reg [7:0]  got_reg;
    reg [7:0]  got_cfg_msb;
    reg [7:0]  got_cfg_lsb;
    reg [15:0] fake_reading; // lo que realmente se manda en esta lectura

    // ---- recibir un byte (el maestro lo esta escribiendo) ----
    task recv_byte(output [7:0] data);
        integer k;
        begin
            data = 8'h00;
            for (k = 0; k < 8; k = k + 1) begin
                @(posedge scl);
                data = {data[6:0], sda};
            end
        end
    endtask

    // ---- confirmar (ACK = 0) el byte que se acaba de recibir ----
    task send_ack;
        begin
            @(negedge scl);
            sda_oe  = 1'b1;
            sda_out = 1'b0;
            @(posedge scl);
            sda_oe  = 1'b0; // soltar la linea justo aqui, sin esperar otro negedge:
                             // si send_ack es seguido por send_byte (ambas usan
                             // negedge scl), un @(negedge scl) extra aqui se "come"
                             // un pulso completo de SCL antes de que send_byte
                             // arranque, corriendo todos los bits leidos un lugar.
        end
    endtask

    // ---- enviar un byte y leer el ACK/NACK que manda el maestro ----
    task send_byte(input [7:0] data, output master_nack);
        integer k;
        begin
            for (k = 7; k >= 0; k = k - 1) begin
                @(negedge scl);
                sda_oe  = 1'b1;
                sda_out = data[k];
            end
            @(negedge scl);
            sda_oe = 1'b0; // soltar para leer el ACK/NACK del maestro
            @(posedge scl);
            master_nack = sda; // se sale justo aqui, sin esperar otro negedge:
                                // esta tarea se llama dos veces seguidas (MSB
                                // luego LSB) sin nada mas en medio -- el mismo
                                // negedge de mas que corregimos en send_ack
                                // aqui se come el pulso entre los dos bytes.
        end
    endtask

    reg [7:0] byte_in;
    reg       nack_dummy;

    always begin
        @(negedge sda);                 // posible START
        if (scl === 1'b1) begin         // START real (SDA cae con SCL en alto)

            recv_byte(byte_in);         // direccion (7 bits) + R/W (1 bit)
            got_addr = byte_in;

            if (byte_in[7:1] == MY_ADDR) begin
                send_ack;

                if (byte_in[0] == 1'b0) begin
                    // ---------- ESCRITURA ----------
                    recv_byte(byte_in);          // puntero de registro
                    got_reg = byte_in;
                    send_ack;

                    if (got_reg == REG_CONFIG) begin
                        recv_byte(byte_in); got_cfg_msb = byte_in; send_ack;
                        recv_byte(byte_in); got_cfg_lsb = byte_in; send_ack;
                        $display("[esclavo] t=%0t config recibida: addr=%02h reg=%02h cfg=%02h%02h",
                                  $time, got_addr, got_reg, got_cfg_msb, got_cfg_lsb);
                    end else begin
                        $display("[esclavo] t=%0t apuntando a registro: %02h", $time, got_reg);
                    end
                    // si got_reg == REG_CONV, no vienen mas bytes: el maestro
                    // hace un RESTART enseguida para leer.

                end else begin
                    // ---------- LECTURA ----------
                    fake_reading = got_cfg_msb[4] ? fake_y : fake_x;
                    send_byte(fake_reading[15:8], nack_dummy);
                    send_byte(fake_reading[7:0],  nack_dummy);
                    $display("[esclavo] t=%0t envie lectura falsa: %04h (canal %s)",
                              $time, fake_reading, got_cfg_msb[4] ? "Y" : "X");
                end
            end
            // direccion distinta a la nuestra -> no ACK, vuelve a esperar START
        end
    end

endmodule