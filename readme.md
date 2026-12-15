# Terminal IoT Inteligente de Punto de Consumo (POS) + IA Predictiva

![ESP32-S3](https://img.shields.io/badge/Hardware-ESP32--S3-E7352C?style=for-the-badge&logo=espressif&logoColor=white)
![Python](https://img.shields.io/badge/Backend-FastAPI_%7C_Flask-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Scikit-Learn](https://img.shields.io/badge/IA-Scikit--Learn_%7C_Pandas-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white)
![Database](https://img.shields.io/badge/DB-PostgreSQL_%7C_SQLite-336791?style=for-the-badge&logo=postgresql&logoColor=white)
![Frontend](https://img.shields.io/badge/Web-Chart.js-FF6384?style=for-the-badge&logo=chartdotjs&logoColor=white)

> **Proyecto de Robótica / Control De Movimientos Con RFID Y Modelado Predictivo - ESP32 S3** — Ingeniería Informática  
> **Universidad del Norte (UniNorte)**  
> **Autores:** Alexis Benítez · Carlos Alcaraz · Moisés Zárate

---

## Descripción del Proyecto

Prototipo de terminal IoT inteligente para el control de despacho y punto de venta (POS) en surtidores, diseñado para estaciones de servicio y playas de carga de combustible.
El sistema permite autorizar y registrar cargas al instante acercando una tarjeta o llavero RFID personal. El microcontrolador ESP32-S3 valida la habilitación del playero (operador), sincroniza la operación con marca de tiempo exacta (NTP) y transmite los datos a un servidor central en FastAPI + SQLite, donde se calculan los litros despachados según la tarifa vigente por combustible y un motor de Inteligencia Artificial analiza los patrones de venta para predecir la demanda futura, estimar la autonomía de los tanques y detectar cargas estadísticamente atípicas.

El sistema permite registrar cargas y transacciones al instante acercando una tarjeta o llavero **RFID/NFC**. El microcontrolador **ESP32-S3** valida al usuario, sincroniza la operación con marca de tiempo exacta (**NTP**) y transmite los datos a un servidor central, donde un motor de **Inteligencia Artificial** analiza los patrones de consumo para predecir picos de demanda, horas de mayor afluencia y optimizar suministros o turnos de personal.

---

## Metodología Design Thinking (IDEO)

Para asegurar que la solución técnica responda a necesidades operativas y humanas reales, el proyecto fue diseñado aplicando las **5 fases del Design Thinking**:

### 1. Empatizar 
Analizamos los perfiles principales que interactúan con el sistema en el día a día y las condiciones físicas del entorno:
* **El Playero (Operador de Surtidor):** Sufre demoras en la validación manual de turnos, falta de trazabilidad individual sobre los despachos realizados y dificultad para confirmar visualmente el estado del surtidor en ambientes exteriores con ruido y luz variable. Necesita una autenticación sin fricción y confirmación inmediata.
* **El Administrador de la Estación:** Planifica la reposición de combustibles y el control de turnos basándose en cierres tardíos o planillas manuales, lo que genera demoras para detectar desviaciones entre litros vendidos y recaudación, o riesgo de quiebre de stock en tanques subterráneos.
* **El Entorno Técnico:** Las islas de carga suelen sufrir microcortes de Wi-Fi debido a la distancia con la oficina central y las interferencias metálicas. Un sistema que dependa exclusivamente de conexión continua detiene el registro del surtidor ante cualquier caída temporal de red.

### 2. Definir 
Sintetizamos los hallazgos en dos declaraciones de punto de vista (*Point of View*):
* **POV Usuario (Playero):** "Un operador de surtidor con vehículos en espera necesita validar su credencial y autorizar el despacho en menos de 2 segundos con confirmación visual y auditiva clara, sin depender de registros manuales lentos."
* **POV Negocio (Administrador):** "El gestor operativo necesita transformar registros aislados de despacho en métricas en tiempo real y predicciones accionables de demanda en litros para anticipar compras de combustible, controlar el acceso por tarjeta y detectar anomalías."
* **Retos clave (*How Might We?*):**
 * ¿Cómo agilizar la autenticación física del playero en el surtidor y dar feedback instantáneo sobre tarjetas habilitadas o bloqueadas?
 * ¿Cómo garantizar la continuidad de registro si se cae la conexión Wi-Fi de la estación?
 * ¿Cómo convertir marcas de tiempo (*timestamps*) y montos en litros proyectados y alertas operativas automáticas?


### 3. Idear 
A partir de los retos definidos, diseñamos la propuesta tecnológica:
* **Autenticación sin contacto y multisensorial:** Uso de lector RFID **MFRC522** acompañado de un **Buzzer pasivo**, un **semáforo de 3 LEDs** (Azul para Aceptado, Amarillo para En espera y Rojo para Rechazado) y una **pantalla OLED SSD1306 (128x64 I2C)** con íconos vectoriales (*contactless*, *check* y *cruz*) para confirmar al instante el estado de la operación.
* **Resiliencia con Buffer Offline (`LittleFS`):** Elección del **ESP32-S3** (dual-core y mayor memoria flash) para almacenar los despachos localmente en `/buffer.txt` si cae el Wi-Fi y sincronizarlos automáticamente vía HTTP POST/JSON al recuperar la red, sin bloquear la atención en pista.
* **Telemetría de precisión (NTP):** Sincronización de fecha, hora, minutos y segundos por red (UTC-3) para alimentar series temporales exactas por cada carga realizada.
* **Analítica Predictiva y Detección de Anomalías:** Plataforma web con modelos matemáticos en Python (**Regresión Lineal** y **Z-Score**) para proyectar curvas de demanda en litros y guaraníes, estimar la autonomía restante de los tanques y emitir alertas ante cargas fuera de patrón (ej. despachos con desviación $|Z| \ge 1.5\sigma$).

### 4. Prototipar 
El desarrollo se estructuró en tres capas de validación rápida:
1. **Esquemático y Mapeo de Pines:** Diseño y validación de buses dedicados en el ESP32-S3: SPI (`GPIO 9–13`) para el lector MFRC522, I2C (`GPIO 1–2`) para la pantalla OLED y salidas digitales (`GPIO 4, 5, 6, 17`) para los 3 LEDs y el buzzer.
2. **Prototipo Físico (Hardware y Gabinete):** Montaje en protoboard y encapsulado en carcasa tipo consola integrando el ESP32-S3-DevKitC-1, lector RC522, pantalla OLED SSD1306, 3 LEDs con resistencias de $220\,\Omega$, buzzer pasivo y tarjetas RFID de prueba (habilitadas, bloqueadas y no registradas).
3. **Prototipo de Software e IA:** API REST en Python (**FastAPI**) con base de datos **SQLite** (`robotica.db`), consola web del surtidor (`/surtidor`) para seleccionar combustible y monto, panel operativo interactivo (`/`) con Chart.js y módulo de Machine Learning (`/ml`) para proyección de demanda y anomalías.

### 5. Testear
* **Pruebas de Usabilidad y Control de Acceso (POS):** Evaluación de velocidad de lectura RFID, legibilidad de los íconos vectoriales en pantalla OLED, visibilidad del semáforo de 3 LEDs y claridad de los tonos diferenciados del buzzer, verificando la aprobación de playeros habilitados y el bloqueo seguro de tarjetas inhabilitadas o no registradas.
* **Pruebas de Contingencia (Modo Offline):** Simulación de corte de red Wi-Fi durante ráfagas de lectura para verificar el encolamiento íntegro en la memoria flash interna (`LittleFS`) y su posterior sincronización automática hacia el backend FastAPI al restablecerse la conexión.
* **Validación del Modelo Predictivo:** Simulación de jornadas de despacho con distintos tipos de combustible (Nafta 88, Nafta 93, Nafta 97, Diésel Común y Diésel Aditivado) para contrastar el ajuste de la regresión lineal ($R^2$).

---

## Resumen de Fases y Entregables

| Fase | Objetivo en el Proyecto | Entregable / Evidencia |
| :--- | :--- | :--- |
| **Etapa 1. Empatizar** | Identificar cuellos de botella en cobros rápidos y gestión de stock. | Arquetipos de usuario (Cliente y Administrador) y relevamiento de contexto. |
| **Etapa 2. Definir** | Establecer requerimientos de velocidad, resiliencia offline y analítica. | Definición del problema (POV), alcance y requerimientos funcionales. |
| **Etapa 3. Idear** | Diseñar la arquitectura IoT + Backend + Machine Learning. | Arquitectura con ESP32-S3, NTP, Buffer Flash, API REST y Scikit-Learn. |
| **Etapa 4. Prototipar** | Construir el circuito físico, la API y el dashboard predictivo. | Diseño en Wokwi montaje en protoboard y plataforma web funcional. |
| **Etapa 5. Testear** | Validar cobros en vivo, tolerancia a fallos de red y predicciones IA. | Pruebas de estrés offline, simulación de demanda y demostración en vivo. |

---


## Flujo de Funcionamiento

1. **Espera activa:** La terminal mantiene encendido el **LED Amarillo** y dibuja el ícono *contactless* (`En espera...`) en la pantalla OLED, aguardando la aproximación de una credencial RFID mientras en la web (`/surtidor`) se configura el tipo de combustible y el monto en guaraníes.
2. **Lectura y Sello Temporal:** El playero acerca su tarjeta al lector MFRC522; el ESP32-S3 captura el **UID** y le asigna el *timestamp* exacto vía **NTP**.
3. **Despacho / Contingencia:** Se envía la transacción por Wi-Fi (`HTTP POST /api/transaccion`). Si no hay red disponible, se guarda en el buffer local (`LittleFS`) hasta reconectar.
4. **Respuesta Instantánea (5 segundos):** El backend valida la tarjeta, calcula los litros según la tarifa vigente y devuelve la orden al terminal: si es aprobada, enciende el **LED Azul**, muestra el ícono de *Check* (`Aceptado`) en la OLED y emite un tono agudo (`2000 Hz`); si es rechazada, enciende el **LED Rojo**, muestra una *Cruz* (`Rechazado`) y emite un doble tono grave (`1000 Hz`).
5. **Visualización y Predicción:** El panel web (`/`) actualiza los KPIs, el historial de despachos y los litros vendidos por combustible en tiempo real, mientras el motor de IA (`/ml`) recalcula las proyecciones de demanda, autonomía de tanques y alertas de anomalías.
