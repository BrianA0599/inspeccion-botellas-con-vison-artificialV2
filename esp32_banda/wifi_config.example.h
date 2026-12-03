#pragma once

// Copia este archivo como wifi_config.h y escribe los nombre y contraseña para la red que creará el ESP32.
// Este ejemplo incluye la contraseña de la red de este ESP32.
#define WIFI_SSID "ESP32_BOTELLAS"
#define WIFI_PASSWORD "12345678"

// No habilites el movimiento hasta verificar el motor, el driver y el cableado.
#define SALIDAS_VERIFICADAS false
#define PIN_PUL 25
#define PIN_DIR 26

// Ajustar según la interfaz eléctrica y el sentido verificado de la banda.
#define PULSO_ACTIVO HIGH
#define DIRECCION_AVANCE HIGH

// Semiperiodo de los pulsos: 5000 µs equivale nominalmente a 100 pulsos/s.
// La velocidad real depende de la configuración de micropasos y la transmisión.
#define SEMIPERIODO_PULSO_US 5000
