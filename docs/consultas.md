
# Consultas PromQL

| Objetivo | Consulta | Interpretación |
|---|---|---|
| Disponibilidad | `up{job="ros2_robot"}` | Indica si Prometheus puede recopilar las métricas del monitor. 1 disponible y 0 no disponible. |
| Mensajes acumulados | `ros2_messages_total` | Número acumulado de mensajes recibidos, diferenciados por topic. |
| Frecuencia de comandos (1 min) | `rate(ros2_messages_total{topic="/cmd_vel"}[1m])` | Frecuencia media de comandos recibidos por segundo durante el último minuto. |
| Velocidad lineal y angular | `ros2_linear_velocity_mps` y `ros2_angular_velocity_radps` | Últimas velocidades solicitadas al robot, en m/s y rad/s respectivamente. |
| Comandos inválidos (1 min) | `increase(ros2_invalid_commands_total[1m])` | Incremento estimado de comandos inválidos durante el último minuto. |
| Batería | `ros2_robot_battery_percent` | Último porcentaje válido de batería recibido del controlador. |
| Tiempo desde último comando | `time() - ros2_last_message_timestamp_seconds` | Tiempo transcurrido en segundos desde el último comando registrado en la muestra. |
| Errores | `ros2_robot_errors_total` | Número acumulado de nuevos errores del controlador observados por el monitor. |
| Percentil 95 del callback | `histogram_quantile(0.95, rate(ros2_callback_duration_seconds_bucket[1m]))` | Duración estimada por debajo de la cual se encuentra el 95 % de los callbacks del último minuto. |
| Duración media del callback | `rate(ros2_callback_duration_seconds_sum[1m]) / rate(ros2_callback_duration_seconds_count[1m])` | Duración media de procesamiento de los comandos durante el último minuto, expresada en segundos. |

## Frecuencia publicada y recibida

La frecuencia publicada representa los mensajes enviados por el publicador,
mientras que la frecuencia recibida representa los mensajes que llegan al
monitor. Ambas pueden diferir debido a pérdidas de mensajes, saturación
de las colas o problemas de comunicación.

## Percentil 95 y media

La media representa el tiempo promedio de ejecución de los callbacks.
El percentil 95 permite identificar el umbral de duración por debajo
del cual se encuentra aproximadamente el 95 % de las ejecuciones,
facilitando la detección de problemas de rendimiento que pueden pasar
desapercibidos al consultar únicamente la media.

## Consideraciones

Las consultas con ventanas temporales de un minuto necesitan suficientes
muestras para proporcionar resultados representativos.

Los valores desconocidos se representan mediante NaN, diferenciándolos
de valores iguales a cero. La duración del callback mide el tiempo de
procesamiento del monitor, no la latencia extremo a extremo.
