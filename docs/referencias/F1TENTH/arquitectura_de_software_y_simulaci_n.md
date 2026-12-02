# Arquitectura de Software y Simulación

El software de F1TENTH se apoya en los estándares de la industria robótica, principalmente en **ROS 2 (Robot Operating System)** y entornos de simulación física en tiempo real.

---

## 1. Middleware y Sistema Operativo (ROS 2)

El sistema opera bajo Ubuntu Linux (versiones 20.04 / 22.04 LTS) ejecutando **ROS 2** (Humble, Iron o Jazzy).

### Árbol de Transformaciones Espaciales (TF Tree)
Para que los algoritmos de navegación conozcan la posición exacta de cada componente, se define la siguiente jerarquía de marcos de referencia (*frames*):

$$\text{map} \longrightarrow \text{odom} \longrightarrow \text{base\_link} \longrightarrow \text{laser}$$

* **`map`:** Marco global del circuito (fijo en el espacio).
* **`odom`:** Odometría acumulada estimada mediante sensores locales (VESC e IMU).
* **`base_link`:** Centro geométrico del vehículo F1TENTH.
* **`laser`:** Posición del haz de luz del sensor LiDAR 2D relativo a `base_link`.

---

## 2. Nodos Principales de ROS 2

```
  [ /scan ] ──► ( Nodo de SLAM / Localización ) ──► [ /tf (map->odom) ]
                       │
                       ▼
                 ( Planificador / Controlador )
                       │
                       ▼
            [ /drive (AckermannDriveStamped) ]
                       │
                       ▼
             ( Nodo VESC Driver ) ──► [ Motor & Servo ]
```

1. **`vesc_driver`:** Se encarga de comunicarse mediante protocolo serie con el hardware del VESC. Traduce comandos de velocidad y ángulo a comandos físicos.
2. **`vesc_ackermann`:** Transforma mensajes de ROS del tipo `AckermannDriveStamped` a giros del motor y del servo.
3. **`urg_node` / `rplidar_node`:** Drivers que leen las ráfagas de datos del LiDAR y publican un mensaje del tipo `sensor_msgs/msg/LaserScan` en el tópico `/scan`.

---

## 3. Entornos de Simulación

El desarrollo de software en F1TENTH comienza habitualmente en simulación antes de desplegar en el auto físico.

### F1TENTH Gym (Python / OpenAI Gym Environment)
* Entorno 2D ligero basado en dinámicas de vehículos simplificadas (Modelo Cinemático/Dinámico de Coche).
* Permite entrenar agentes de **Aprendizaje por Refuerzo (Reinforcement Learning)** a velocidades de ejecución cientos de veces más rápidas que el tiempo real.

### Gazebo / Ignition Robotics
* Simulación 3D completa con físicas de contacto, fricción de neumáticos, masa, inercia y renderizado de LiDAR 3D/2D.
* Utilizado para validar el comportamiento del stack completo de ROS 2 antes de la prueba en pista.

---

## 4. Tópicos Clave en el Bus de Mensajes

| Nombre del Tópico | Tipo de Mensaje | Descripción |
| :--- | :--- | :--- |
| `/scan` | `sensor_msgs/msg/LaserScan` | Lectura de distancias y ángulos del escáner LiDAR. |
| `/odom` | `nav_msgs/msg/Odometry` | Posición y velocidad estimada del vehículo. |
| `/drive` | `ackermann_msgs/msg/AckermannDriveStamped` | Comandos enviados para controlar dirección ($\delta$) y velocidad ($v$). |
| `/imu/data` | `sensor_msgs/msg/Imu` | Lecturas de la aceleración lineal y velocidad angular. |