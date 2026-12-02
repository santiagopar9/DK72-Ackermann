# Definición y Fundamentos de F1TENTH

## 1. ¿Qué es F1TENTH?

**F1TENTH** (pronunciado *"F1-Tenth"*) es un ecosistema internacional de código abierto (*open-source*) enfocado en la enseñanza, investigación y competición de vehículos autónomos a escala $1:10$. 

El proyecto combina la robótica móvil, la ingeniería de control, el procesamiento de señales, la visión por computador y el aprendizaje automático (*Machine Learning*) para desarrollar vehículos capaces de conducir de manera autónoma a velocidades superiores a $40 \text{ km/h}$ ($11 \text{ m/s}$) en circuitos cerrados.

```
       [ Ecosistema F1TENTH ]
                 │
  ┌──────────────┼──────────────┐
  ▼              ▼              ▼
Educación   Investigación  Competición
(Cursos)    (Navegación)    (Grand Prix)
```

## 2. Origen e Historia

* **Fundación:** El proyecto nació en la **Universidad de Pensilvania (UPenn)** bajo el liderazgo del equipo del laboratorio de sistemas cibernéticos (*Cyber-Physical Systems Lab*).
* **Motivación:** Reducir las barreras financieras y logísticas asociadas con la investigación en vehículos autónomos a tamaño real ($1:1$). Un auto autónomo real cuesta decenas o cientos de miles de dólares y requiere instalaciones especiales de seguridad, mientras que una plataforma a escala $1:10$ es accesible, segura de estrellar y matemáticamente equivalente en dinamismo a alta velocidad.
* **Comunidad Global:** Actualmente es gestionado por un consorcio de universidades internacionales (UPenn, TU Wien, Clemson, entre otras) y cuenta con docenas de instituciones académicas que adoptan su currículo.

## 3. Principios y Filosofía de Diseño

1. **Escala y Dinámica Significativa:** A pesar de ser a escala $1:10$, las leyes físicas de fricción, transferencia de peso y dinámicas no lineales de los neumáticos aplican igual que en un coche de carreras real.
2. **Código Abierto y Réplica Falsa:** Todas las placas de montaje, esquemáticos de circuito, configuraciones de software y algoritmos son de acceso libre.
3. **Mismo Stack Teórico que la Industria Real:** Utiliza el mismo sistema operativo de robots (**ROS / ROS 2**) y los mismos tipos de sensores (LiDAR, IMU, odometría, cámaras) utilizados por la industria automotriz autónoma (Waymo, Cruise, etc.).

## 4. La Competición F1TENTH Grand Prix

Las competiciones oficiales se celebran en el marco de las conferencias de robótica e inteligencia artificial más prestigiosas del mundo (IROS, ICRA, CPS-IOT Week).

### Modalidades de Carrera
* **Virtual / Simulación:** Los participantes compiten en entornos simulados multijugador enviando sus nodos de control de ROS.
* **Física (En la pista):**
  * *Time Trials (A contrarreloj):* Un solo vehículo en la pista intentando completar vueltas rápidas sin colisionar con las paredes del circuito.
  * *Head-to-Head (Carrera cara a cara):* Dos vehículos autónomos compiten simultáneamente en la misma pista, realizando adelantamientos dinámicos y evitando colisiones entre sí.

## 5. Casos de Uso e Impacto

* **Docencia:** Plataforma para cursos universitarios de pregrado y posgrado en robótica autónoma.
* **Investigación:**
  * Prueba de algoritmos de evasión de obstáculos a alta velocidad.
  * Transferencia de simulación a la realidad (*Sim-to-Real*).
  * Control predictivo basado en modelos (MPC) no lineales.
  * Planificación de trayectorias óptimas de carreras (*racing line optimization*).