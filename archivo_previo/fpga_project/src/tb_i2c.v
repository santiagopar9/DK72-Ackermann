`timescale 1ns/1ps
// tb_i2c.v
// Simula tu driver i2c_ads1115 conversando con un ADS1115 de mentira
// (fake_ads1115.v). Al final, joy_x debe quedar en 0x1111 y joy_y en
// 0x2222 -- cada canal con SU propio valor de prueba, para confirmar
// que el driver no mezcla X con Y.

module tb_i2c;

    reg clk = 0;
    reg rst = 1;
    wire sda, scl;
    wire [15:0] joy_x, joy_y;
    wire data_valid;

    pullup(sda); // simula la resistencia pull-up del bus I2C

    always #18.5 clk = ~clk; // ~27MHz

    i2c_ads1115 dut (
        .clk(clk), .rst(rst), .sda(sda), .scl(scl),
        .joy_x(joy_x), .joy_y(joy_y), .data_valid(data_valid)
    );

    fake_ads1115 esclavo (
        .sda(sda), .scl(scl)
    );

    // imprime cada vez que el driver termina una lectura completa
    always @(posedge data_valid) begin
        $display("[maestro] t=%0t data_valid=1 -> joy_x=%h joy_y=%h", $time, joy_x, joy_y);
    end

    initial begin
        $dumpfile("tb_i2c.vcd");
        $dumpvars(0, tb_i2c);

        #100 rst = 0;

        #10_000_000; // 10ms: alcanza para ver los 2 canales completos

        $display("joy_x final = %h  joy_y final = %h", joy_x, joy_y);
        if (joy_x == 16'h1111 && joy_y == 16'h2222)
            $display("EXITO: cada canal llego a su registro correcto");
        else
            $display("REVISAR: joy_x/joy_y no coinciden con lo esperado (revisa el mux de canal)");

        $finish;
    end

endmodule