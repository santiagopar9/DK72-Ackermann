// pulsos_a_grados.v
// Convierte el conteo acumulado de un encoder de cuadratura
// (quad_decoder.v) en grados de rotacion del eje que se esta midiendo
// (la rueda, o la palanca de direccion -- segun donde este montado el
// encoder que se conecte a este modulo).
//
// IMPORTANTE -- CALIBRACION MANUAL, NO ADIVINAR:
// PULSOS_POR_VUELTA no se calcula desde el numero de la etiqueta del
// motor (ese "9 pulsos/vuelta" es del eje del MOTOR, antes de la caja
// reductora, y ademas quad_decoder.v ya multiplica x4 la resolucion por
// decodificacion en cuadratura -- mezclar esos dos factores sin saber la
// relacion de reduccion exacta da un resultado incorrecto).
//
// Para calibrar CADA motor (traccion y direccion pueden dar valores
// distintos si tienen reducciones distintas):
//   1. Girar A MANO el eje de salida (la rueda, o la palanca) EXACTAMENTE
//      una vuelta completa (360 grados).
//   2. Anotar cuanto quedo el contador de quad_decoder.v antes y despues
//      de esa vuelta (la diferencia entre esos dos numeros).
//   3. Ese numero ES tu PULSOS_POR_VUELTA real para ese motor -- se pone
//      directo en el parametro de abajo, sin necesitar la relacion de
//      reduccion ni el dato de la etiqueta.
module pulsos_a_grados #(
    parameter PULSOS_POR_VUELTA = 36  // <-- CALIBRAR: valor de ejemplo, reemplazar por el medido a mano
)(
    input  wire signed [15:0] conteo,   // viene de quad_decoder.v (con signo)
    output wire signed [15:0] grados    // angulo resultante, con signo
);
    // grados = conteo * 360 / PULSOS_POR_VUELTA
    // Se multiplica primero y se divide despues (en ese orden) para no
    // perder precision con numeros pequeños de conteo.
    wire signed [31:0] producto = conteo * 32'sd360;
    assign grados = producto / PULSOS_POR_VUELTA;

    // Nota de sintesis: la division con "/" entre un numero que no es
    // potencia de 2 genera un divisor combinacional que puede ser lento o
    // pesado en recursos. Como este calculo no hace falta hacerlo cada
    // ciclo de reloj (el angulo no cambia tan rapido), si el sintetizador
    // se queja o consume demasiada logica, se puede registrar el
    // resultado y actualizarlo solo cada cierto numero de ciclos, o
    // reemplazar la division por una aproximacion con corrimientos de
    // bits una vez que se conozca el PULSOS_POR_VUELTA real medido.
endmodule
