# Simulación con Arduino Uno

Este sketch permite probar los componentes desde el Monitor Serial o la GUI. La GUI envía comandos de banda y resultados; el Arduino no envía confirmaciones.

## Alimentación

El 28BYJ-48 mostrado es de **5 V**. No conectes los 12 V directamente al motor, al ULN2003 ni al SG90. Comprueba el voltaje con un multímetro y la capacidad de corriente de la fuente de 5 V antes de conectar motores; el módulo de protoboard de la foto no tiene capacidad confirmada. Una fuente regulada adecuada de 5 V es preferible para alimentar ambos motores. Apaga la alimentación para hacer conexiones.

El Arduino se conecta a la computadora por USB. La fuente de 5 V alimenta el ULN2003 y el servo, y su negativo se conecta al GND del Arduino. No unas el positivo de la fuente externa al pin 5V del Arduino mientras esté alimentado por USB. Comprueba polaridad y las etiquetas de tu placa.

## Conexiones de señal

| Arduino Uno | Componente |
|---|---|
| D2, D3, D4, D5 | IN1, IN2, IN3, IN4 del ULN2003, respectivamente |
| D9 | Señal del SG90 (normalmente naranja) |
| D10 | Ánodo del LED verde mediante una resistencia de 220–330 Ω |
| D11 | Ánodo del LED rojo mediante una resistencia de 220–330 Ω |
| D8 | Señal del buzzer pasivo, solo después de comprobar su tensión y corriente |
| GND | Negativo de la fuente, GND del ULN2003, GND del servo y cátodos de LED |

Conecta el motor a su conector de cinco vías del ULN2003. La alimentación del ULN2003 y el cable positivo del SG90 van a 5 V regulados; el cable negativo del SG90 normalmente es marrón y el positivo rojo. Verifica los colores de tu unidad. El buzzer es pasivo, pero su corriente y tensión nominal aún no se conocen: comprueba su ficha o referencia antes de conectarlo directamente. Si requiere más corriente de la que admite un pin, necesita una etapa de manejo adecuada.

## Prueba manual

Abre `simulacion_arduino.ino` en Arduino IDE, selecciona Arduino Uno y su puerto y carga el programa. Abre el Monitor Serial a **115200 baudios**, con terminación **Nueva línea**. El Uno puede reiniciarse al abrirlo; espera unos dos segundos antes de enviar comandos. El Arduino no envía respuestas; observa los componentes para comprobar cada acción.

Prueba los comandos uno por uno:

| Enviar | Acción |
|---|---|
| INICIO | LED verde parpadea durante 5 segundos |
| INICIAR_BANDA | Gira el motor |
| PARO_BANDA | Detiene y desenergiza las bobinas |
| BOTELLA_OK | Enciende LED verde; banda detenida |
| BOTELLA_MAL | LED rojo, tono breve y movimiento del servo; banda detenida |
| PARO_GENERAL | Detiene motor, vuelve servo a reposo y enciende el LED rojo durante 5 segundos |

El ángulo del servo empieza en 0° y mueve a 45°; pruébalo sin el brazo mecánico conectado. Tras un segundo, el sketch ordena al servo volver a reposo. No verifica su posición física ni detecta que la botella haya sido desviada.

En la GUI, al detectar una botella centrada durante dos segundos se envía PARO_BANDA, se espera 0,5 segundos y se analiza otra imagen. Si la clasificación es válida, se envía y el operador había iniciado la banda, la GUI espera cinco segundos y envía INICIAR_BANDA; en el rechazo, el servo recibe la orden de volver a reposo durante ese tiempo. En la aceptación, el servo permanece en reposo. Si la banda no se había iniciado manualmente, no se reanuda. Si el resultado es incierto o falla el envío del paro o resultado, no se programa el arranque. El paro manual, el paro general, la desconexión y el cierre cancelan una reanudación pendiente.

Una escritura serial correcta no confirma su recepción ni la ejecución física: el Arduino no envía confirmaciones. Hay que comprobar con el mecanismo real que la banda se detiene, el servo tiene tiempo de regresar, el desvío ocurre en la posición correcta y las imágenes son recientes. La siguiente inspección se rearma después de cinco cuadros sin detección de botella; se requiere separación entre botellas.
