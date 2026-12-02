# Código v1 (Corte 1, 21 de agosto de 2026)

Copia fiel de la carpeta `009carrito` del repositorio. Control ON/OFF por bandas, joystick físico con ADS1115 y finales de carrera. Sirve como historia; el firmware vigente está en `01_Codigo_Verilog_v2_final`.

## Advertencias sobre esta copia

1. **`eje_delantero_sentido.v` contiene un módulo llamado `eje_delantero_posicion`**, con la lógica sin invertir de los finales de carrera. El módulo `eje_delantero_sentido` que instancia `top.v` y que prueba `tb_eje_delantero_sentido.v` no aparece en ninguna parte de la carpeta. Por eso esta copia no compila tal cual. El código real de ese módulo lo tiene Camila.
2. **`eje_delantero_posicion.v`** sí define `eje_delantero_posicion`, pero invierte los finales de carrera (`puede = ~limite`), al contrario del comentario del otro archivo. Los dos archivos se contradicen.
3. Archivos que no se repiten aquí porque son iguales o equivalentes a los de v2: `pwm.v` (idéntico), `quad_decoder.v` (idéntico, 2942 bytes) y `build.ps1` (la versión v1 solo compila los módulos del Corte 1).
4. El `.cst` v1 declara `rst_n` y los LEDs como `LVCMOS33`. Es incorrecto: están en el Banco 3, que es de 1.8 V. En v2 se corrigió a `LVCMOS18`.

## Módulos del Corte 1 (los 7 del informe IEEE)

`eje_trasero_sentido`, `eje_trasero_velocidad` (2 bits, 4 niveles discretos), `eje_delantero_posicion`, `eje_delantero_sentido`, `i2c_ads1115`, `joystick_decoder` (bandas fijas) y `pwm`.

Los de velocidad por niveles y el decodificador por bandas son el patrón ON/OFF que el docente prohibió para el Corte 2.
