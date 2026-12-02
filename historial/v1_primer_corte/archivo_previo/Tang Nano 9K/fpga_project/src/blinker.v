module blinker (
    input clk,             // Reloj de 27 MHz (Pin 52)
    output reg [5:0] led   // 6 LEDs de la Tang Nano 9K
);

    reg [24:0] counter = 0;

    always @(posedge clk) begin
        counter <= counter + 1'b1;
        led <= {6{counter[24]}}; // Parpadean los 6 LEDs juntos al mismo tiempo
    end

endmodule