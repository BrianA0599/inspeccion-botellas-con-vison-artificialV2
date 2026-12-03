# ESP32: red Wi-Fi y pruebas

El ESP32 crea una red Wi-Fi local de 2,4 GHz. La computadora se conecta a ella y envía comandos TCP al puerto 5000; no hace falta router. La red no proporciona internet. El sketch admite un cliente de control a la vez y no envía confirmaciones a Python.

## Preparar el programa

1. En `esp32_banda`, copia `wifi_config.example.h` como `wifi_config.h`.
2. El ejemplo incluye el nombre y la contraseña de esta red. Puedes cambiarlos en `wifi_config.h`; la contraseña debe tener de 8 a 63 caracteres.
3. Mantén `SALIDAS_VERIFICADAS false` para comprobar primero Wi-Fi e indicadores; el motor no generará pulsos.
4. En Arduino IDE instala el soporte para ESP32, selecciona tu placa y su puerto, y carga `esp32_banda.ino`. Abre el monitor serie a 115200 baudios para leer el nombre de red y la IP.
5. Conecta la laptop a esa red y usa la sección Wi-Fi de la aplicación. La IP habitual es `192.168.4.1` y el puerto es `5000`; usa la IP que muestre el ESP32 si es distinta.

## Indicadores

El sketch usa GPIO18 para LED verde, GPIO19 para LED rojo y GPIO23 para zumbador pasivo. Cada LED necesita una resistencia en serie, por ejemplo de 330 Ω. Comprueba que el zumbador sea compatible con el GPIO o utiliza una etapa de manejo adecuada.

- `INICIO`: verde intermitente por 5 segundos.
- `BOTELLA_OK`: verde por 5 segundos.
- `BOTELLA_MAL`: rojo y zumbador por 5 segundos.
- `PARO_GENERAL`: para pulsos, silencia el zumbador y enciende rojo 5 segundos.

Para probarlos sin mover el motor, mantén desconectada la alimentación del driver y ejecuta `prueba_indicadores_wifi.py`. Cierra la aplicación principal primero para liberar la conexión.

## Banda y driver

La configuración propuesta usa GPIO25 → PUL+, GPIO26 → DIR+, y GND del ESP32 → PUL− y DIR−. Comprueba que tu versión del TB6600 admita las señales y la corriente de entrada, y consulta su manual para ENA. La fuente del driver se conecta a sus terminales VCC y GND respetando la polaridad; nunca conectes 12 V a un GPIO. Cablea el motor y ajusta los DIP con las fuentes apagadas.

Tras verificar el cableado, pines, fuente y motor, cambia `SALIDAS_VERIFICADAS` a `true` en tu copia local y vuelve a cargar el sketch. Prueba primero sin carga y con un corte físico de alimentación accesible. El ESP32 deja de generar pulsos al recibir paro o tras perder el latido 2,5 s, pero esto no confirma que el motor se haya detenido ni sustituye un paro físico.

Alimentar el ESP32 por USB y por 5 V externo simultáneamente puede dañar algunas placas: consulta la documentación de tu placa y usa una sola fuente si no se especifica compatibilidad.
