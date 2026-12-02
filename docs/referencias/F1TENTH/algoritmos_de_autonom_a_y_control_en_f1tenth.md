# Algoritmos de Autonomía y Control en F1TENTH

El control autónomo en F1TENTH abarca desde algoritmos reactivos simples hasta técnicas avanzadas de optimización y control predictivo.

---

## 1. Algoritmos Reactivos (Sin Mapa Previo)

Estos algoritmos toman decisiones en tiempo real utilizando directamente las lecturas del sensor LiDAR sin requerir un mapa preconstruido de la pista.

### A. Wall Following (Seguimiento de Pared)
El vehículo intenta mantener una distancia constante $D_{\text{deseada}}$ respecto a la pared izquierda o derecha de la pista.

* **Ecuación del Error:**
  $$e(t) = D_{\text{deseada}} - D_{\text{estimada}}$$
* **Controlador PID:**
  $$\delta(t) = K_p e(t) + K_i \int_{0}^{t} e(\tau) d\tau + K_d \frac{de(t)}{dt}$$
  Donde $\delta(t)$ es el ángulo de dirección calculado para corregir la trayectoria.

### B. Follow the Gap (Seguimiento de Huecos)
Diseñado específicamente para navegación y esquive de obstáculos a alta velocidad.

1. **Eliminación de Puntos Cercanos:** Se eliminan los puntos del LiDAR que detecten obstáculos dentro de un radio de seguridad alrededor del vehículo.
2. **Búsqueda del Hueco Máximo:** Identifica la secuencia contigua más larga de lecturas libres de obstáculos en el barrido del LiDAR.
3. **Punto Objetivo:** Apunta la dirección del auto hacia el centro de dicho hueco.

---

## 2. Localización y Mapeo (SLAM)

Para navegar a altas velocidades o planificar rutas óptimas, el vehículo crea primero un mapa de la pista.

* **SLAM (Simultaneous Localization and Mapping):** Algoritmos como **Cartographer** o **SLAM Toolbox** utilizan las lecturas `/scan` y la odometría para generar una cuadrícula de ocupación 2D (*Occupancy Grid Map*).
* **AMCL (Adaptive Monte Carlo Localization):** Un filtro de partículas que estima la posición del vehículo $(x, y, \theta)$ dentro del mapa previamente generado.

---

## 3. Planificación y Seguimiento de Trayectorias

### A. Línea de Carrera Óptima (Racing Line Optimization)
Mediante algoritmos de optimización se calcula el camino que minimiza el tiempo de vuelta o maximiza el radio de curvatura, permitiendo mantener la velocidad máxima posible en las curvas.

### B. Algoritmo Pure Pursuit (Persecución Pura)
Algoritmo de control geométrico que calcula la curvatura necesaria para alcanzar un punto objetivo (*lookahead point*) situado a una distancia $L_f$ sobre la trayectoria deseada.

```
       Vehículo (x,y)
          ┌───┐             L_f (Distancia de mirada)
          │   │ ─────────────────────────────────► (Punto Objetivo)
          └───┘ \                                 /
                 \   Ángulo de curvatura α       /
                  └─────────────────────────────┘
```

* **Cálculo del Ángulo de Dirección ($\delta$):**
  $$\delta = \arctan\left(\frac{2 \cdot L \cdot \sin(\alpha)}{L_f}\right)$$
  Donde:
  * $L$: Distancia entre ejes del vehículo (*wheelbase*).
  * $\alpha$: Ángulo entre la orientación actual del auto y la línea recta hacia el punto objetivo.
  * $L_f$: Distancia de prospección (*lookahead distance*).

### C. Control Predictivo basado en Modelos (MPC)
Para competir al límite de la adherencia física, se utilizan formulaciones de **MPC (Model Predictive Control)** que resuelven en cada paso de tiempo un problema de optimización sujeto a un modelo dinámico de neumáticos (como el *Pacejka Magic Formula*):

$$\min_{u} \sum_{k=0}^{N} \left( \|x_k - x_{\text{ref}, k}\|^2_Q + \|u_k\|^2_R \right)$$

Sujeto a las restricciones físicas de aceleración máxima, fricción lateral de las ruedas y ángulo de giro del servo.