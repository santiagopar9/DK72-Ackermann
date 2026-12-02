// eje_delantero_posicion.v (actualizado — Segundo Corte)
// Reemplaza los finales de carrera fisicos del Corte 1 por una
// comparacion del angulo REAL (leido del AS5600, ya convertido a
// grados) contra un limite de software. Antes esto leia 2 microswitches
// (limite_izq/limite_der); ahora es pura logica combinacional sobre un
// numero, sin depender de ningun sensor de contacto.
//
// "puede_izq"/"puede_der" son señales de SEGURIDAD, no de control: se
// usan en top.v como compuerta AND sobre la salida de
// control_direccion.v, para que el lazo de control nunca pueda seguir
// empujando el motor mas alla del limite mecanico real, sin importar
// que tan grande sea el setpoint pedido:
//
//   assign in3_delantero = ctrl_dir_in1 & puede_izq;
//   assign in4_delantero = ctrl_dir_in2 & puede_der;
module eje_delantero_posicion #(
    parameter signed [7:0] LIMITE_GRADOS = 8'sd20 // recorrido mecanico real es ~20 grados a cada lado
)(
    input  wire signed [7:0] angulo_real, // viene de as5600_driver.v, ya en grados
    output wire               puede_izq,
    output wire               puede_der
);
    // puede_izq: todavia NO llego al limite izquierdo (angulo negativo)
    // puede_der: todavia NO llego al limite derecho (angulo positivo)
    assign puede_izq = (angulo_real > -LIMITE_GRADOS);
    assign puede_der = (angulo_real <  LIMITE_GRADOS);
endmodule
