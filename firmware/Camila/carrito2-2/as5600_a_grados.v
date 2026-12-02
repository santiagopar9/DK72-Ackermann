// as5600_a_grados.v
// Convierte el angulo crudo del AS5600 (0-4095, proporcional a 0-360
// grados) a un valor CON SIGNO en grados, centrado en la posicion recta
// de la direccion (negativo = izquierda, positivo = derecha) -- el
// formato que esperan control_direccion.v y eje_delantero_posicion.v.
//
// CALIBRAR: CENTRO_CRUDO es el valor que entrega el AS5600 cuando la
// direccion esta perfectamente centrada (ruedas derechas). Se mide una
// vez armado el mecanismo: centrar la direccion a mano, leer
// angulo_crudo, y poner ese numero aqui.
//
// La conversion 360/4096 = 45/512 exactamente (fraccion simple, sin
// error de redondeo), por eso se usa esa multiplicacion + corrimiento
// en vez de una division directa por 4096.
//
// Esta resta simple SOLO es valida porque el recorrido mecanico real es
// chico (~18 grados a cada lado) y el AS5600 nunca da la vuelta completa
// durante la operacion normal -- si el mecanismo permitiera vueltas
// completas, haria falta manejar el "salto" de 4095 a 0.
module as5600_a_grados #(
    parameter [11:0] CENTRO_CRUDO = 12'd2048 // CALIBRAR con la direccion centrada a mano
)(
    input  wire [11:0] angulo_crudo,
    output wire signed [7:0] angulo_grados
);
    wire signed [12:0] diff      = $signed({1'b0, angulo_crudo}) - $signed({1'b0, CENTRO_CRUDO});
    wire signed [20:0] producto  = diff * 21'sd45;
    wire signed [20:0] grados_amplio = producto >>> 9; // /512 => *45/512 = *360/4096 exacto

    assign angulo_grados = (grados_amplio > 21'sd127)  ? 8'sd127  :
                            (grados_amplio < -21'sd128) ? -8'sd128 :
                            grados_amplio[7:0];
endmodule
