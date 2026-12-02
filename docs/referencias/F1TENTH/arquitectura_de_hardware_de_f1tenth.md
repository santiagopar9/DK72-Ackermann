# Arquitectura de Hardware de F1TENTH

El vehículo F1TENTH está diseñado sobre una plataforma modular dividida en capas mecánicas, electrónicas y de sensorización.

---

## 1. Plataforma Mecánica (Chasis Base)

* **Modelo Base:** Se utiliza habitualmente un chasis comercial de coche a radiocontrol (RC) de escala $1:10$, como el **Traxxas Slash 4WD** o **Traxxas Rally**.
* **Mecanismo de Dirección:** Utiliza **geometría de dirección Ackermann**, donde las ruedas delanteras giran en ángulos ligeramente diferentes para permitir un giro suave sin deslizamiento lateral excesivo a bajas velocidades.
* **Tracción:** Tracción integral en las cuatro ruedas (4WD) impulsada por un motor eléctrico sin escobillas (*brushless*).

---

## 2. Pila de Componentes Electrónicos

| Componente | Especificación / Modelo Común | Función Principal |
| :--- | :--- | :--- |
| **Computadora de Bordo** | NVIDIA Jetson Orin Nano / Xavier NX / AGX Orin | Procesa algoritmos de IA, percepción, SLAM, planificación y control en tiempo real mediante GPU/CPU. |
| **Controlador de Motor** | VESC (Vedder Electronic Speed Controller) | Regula la velocidad del motor *brushless* (ERPM) y genera impulsos PWM para el servo de dirección. Proporciona odometría de motor. |
| **Sensor de Distancia (LiDAR)** | Hokuyo UST-10LX / RPLiDAR A3 / S2 | Sensor láser 2D de alta frecuencia ($40 \text{ Hz}$) y rango largo ($10 \text{ m} - 30 \text{ m}$) para mapeo y detección de pared. |
| **Sensor Inercial (IMU)** | VectorNav VN-100 / Bosch BNO055 / SparkFun IMU | Mide velocidades angulares y aceleraciones lineales en 3 ejes para estimación de orientación y odometría. |
| **Alimentación** | Batería LiPo $3S$ o $4S$ ($11.1 \text{ V} - 14.8 \text{ V}$) | Proporciona energía de alta descarga al motor y, mediante reguladores DC-DC, a la Jetson y sensores. |
| **Hub USB** | Industrial USB 3.0 Hub (Con alimentación) | Interconecta los periféricos de datos con la computadora NVIDIA Jetson. |

---

## 3. Estructura de Montaje por Capas

El vehículo se construye elevando el chasis mediante placas de acrílico o fibra de carbono cortadas con láser:

```
┌───────────────────────────────────────────────────────────┐
│ [Capa Superior] LiDAR 2D + Antenas Wi-Fi                  │
├───────────────────────────────────────────────────────────┤
│ [Capa Intermedia] NVIDIA Jetson + Hub USB + IMU           │
├───────────────────────────────────────────────────────────┤
│ [Capa Inferior / Chasis RC] VESC + Batería LiPo + Servo   │
└───────────────────────────────────────────────────────────┘
```

1. **Nivel del Chasis RC:** Aloja el motor *brushless*, el servo de dirección, el diferencial, la batería principal y el controlador VESC.
2. **Nivel de Cómputo (Intermedio):** Contiene la placa NVIDIA Jetson, los convertidores de voltaje de DC a DC ($12\text{V} \rightarrow 19\text{V} / 5\text{V}$) y el regulador de energía.
3. **Nivel Sensorial (Superior):** El LiDAR 2D se coloca en el punto más elevado del vehículo para garantizar un campo de visión de $360^\circ$ no obstruido por el resto del auto.

---

## 4. Diagrama de Interconexión Eléctrica y Datos

* **Bus de Datos:**
  * $\text{LiDAR} \xrightarrow{\text{Ethernet / USB}} \text{NVIDIA Jetson}$
  * $\text{IMU} \xrightarrow{\text{USB / Serial}} \text{NVIDIA Jetson}$
  * $\text{VESC} \xrightarrow{\text{USB / CAN}} \text{NVIDIA Jetson}$
* **Control Físico:**
  * $\text{NVIDIA Jetson} \xrightarrow{\text{Comandos de Velocidad / Ángulo}} \text{VESC}$
  * $\text{VESC} \xrightarrow{\text{Fases trifásicas}} \text{Motor Brushless}$
  * $\text{VESC} \xrightarrow{\text{Señal PWM}} \text{Servomotor de Dirección}$