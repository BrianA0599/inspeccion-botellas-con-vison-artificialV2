#include <WiFi.h>

// Debe crearse localmente a partir de wifi_config.example.h.
#include "wifi_config.h"

const uint16_t PUERTO_TCP = 5000;
const unsigned long LIMITE_LATIDO_MS = 2500;
const unsigned long REINTENTO_WIFI_MS = 5000;
WiFiServer servidor(PUERTO_TCP);
WiFiClient cliente;

bool servidorIniciado = false;
bool marcha = false;
bool pulsoEnNivelActivo = false;
bool latidoRecibido = false;
bool clienteAsignado = false;
unsigned long ultimoLatido = 0;
unsigned long ultimoCambioPulso = 0;
unsigned long ultimoReintento = 0;
char comando[40];
size_t longitudComando = 0;
bool lineaExcedida = false;

// Verificar que estos GPIO estén disponibles en la placa concreta.
const int PIN_LED_VERDE = 18;
const int PIN_LED_ROJO = 19;
const int PIN_ZUMBADOR = 23;
const unsigned long DURACION_INDICADOR_MS = 5000;
enum Indicacion { APAGADA, INICIO_CAMARA, RESULTADO_OK, RESULTADO_MAL, PARO_TOTAL };
Indicacion indicacion = APAGADA;
unsigned long inicioIndicacion = 0;

void indicar(Indicacion nueva) {
  noTone(PIN_ZUMBADOR);
  digitalWrite(PIN_LED_VERDE, LOW);
  digitalWrite(PIN_LED_ROJO, LOW);
  indicacion = nueva;
  inicioIndicacion = millis();
  if (nueva == RESULTADO_OK || nueva == INICIO_CAMARA) digitalWrite(PIN_LED_VERDE, HIGH);
  if (nueva == RESULTADO_MAL || nueva == PARO_TOTAL) digitalWrite(PIN_LED_ROJO, HIGH);
  if (nueva == RESULTADO_MAL) tone(PIN_ZUMBADOR, 2000);
}

void actualizarIndicacion() {
  if (indicacion == APAGADA) return;
  unsigned long transcurrido = millis() - inicioIndicacion;
  if (transcurrido >= DURACION_INDICADOR_MS) {
    indicar(APAGADA);
  } else if (indicacion == INICIO_CAMARA) {
    digitalWrite(PIN_LED_VERDE, (transcurrido / 500) % 2 == 0 ? HIGH : LOW);
  }
}

bool salidasConfiguradas() {
  return SALIDAS_VERIFICADAS && PIN_PUL >= 0 && PIN_DIR >= 0 &&
         PIN_PUL != PIN_DIR && SEMIPERIODO_PULSO_US >= 10;
}

void pararBanda() {
  marcha = false;
  pulsoEnNivelActivo = false;
  if (salidasConfiguradas()) digitalWrite(PIN_PUL, PULSO_ACTIVO == HIGH ? LOW : HIGH);
}

void procesarComando(const char *texto) {
  if (strcmp(texto, "LATIDO") == 0) {
    ultimoLatido = millis();
    latidoRecibido = true;
  } else if (strcmp(texto, "PARO_GENERAL") == 0) {
    pararBanda();
    indicar(PARO_TOTAL);
  } else if (strcmp(texto, "PARO_BANDA") == 0) {
    pararBanda();
  } else if (strcmp(texto, "INICIO") == 0) {
    indicar(INICIO_CAMARA);
  } else if (strcmp(texto, "BOTELLA_OK") == 0) {
    indicar(RESULTADO_OK);
  } else if (strcmp(texto, "BOTELLA_MAL") == 0) {
    indicar(RESULTADO_MAL);
  } else if (strcmp(texto, "INICIAR_BANDA") == 0) {
    if (salidasConfiguradas() && latidoRecibido &&
        (unsigned long)(millis() - ultimoLatido) < LIMITE_LATIDO_MS) {
      digitalWrite(PIN_DIR, DIRECCION_AVANCE);
      // Espacio para que la dirección se establezca antes del primer pulso.
      ultimoCambioPulso = micros();
      marcha = true;
    }
  }
}

void leerCliente() {
  // Limita el trabajo de red por vuelta para no retrasar el reloj de paro.
  unsigned int procesados = 0;
  while (cliente.connected() && cliente.available() > 0 && procesados++ < 128) {
    char c = (char)cliente.read();
    if (c == '\r') continue;
    if (c == '\n') {
      if (!lineaExcedida && longitudComando > 0) {
        comando[longitudComando] = '\0';
        procesarComando(comando);
      }
      longitudComando = 0;
      lineaExcedida = false;
    } else if (!lineaExcedida) {
      if (longitudComando < sizeof(comando) - 1) comando[longitudComando++] = c;
      else lineaExcedida = true;
    }
  }
}

void setup() {
  Serial.begin(115200);  // Solo diagnóstico local por USB; sin respuestas a Python.
  pinMode(PIN_LED_VERDE, OUTPUT);
  pinMode(PIN_LED_ROJO, OUTPUT);
  pinMode(PIN_ZUMBADOR, OUTPUT);
  indicar(APAGADA);
  if (salidasConfiguradas()) {
    // Preparar el nivel inactivo antes de activar las salidas.
    digitalWrite(PIN_PUL, PULSO_ACTIVO == HIGH ? LOW : HIGH);
    digitalWrite(PIN_DIR, DIRECCION_AVANCE);
    pinMode(PIN_PUL, OUTPUT);
    pinMode(PIN_DIR, OUTPUT);
    pararBanda();
    digitalWrite(PIN_DIR, DIRECCION_AVANCE);
  } else {
    Serial.println("Movimiento bloqueado: verifica wifi_config.h.");
  }
  WiFi.mode(WIFI_AP);
  Serial.println("Iniciando red Wi-Fi del ESP32...");
}

void loop() {
  unsigned long ahora = millis();
  actualizarIndicacion();
  if (!servidorIniciado) {
    pararBanda();
    if ((unsigned long)(ahora - ultimoReintento) < REINTENTO_WIFI_MS && ultimoReintento != 0) return;
    ultimoReintento = ahora;
    if (strlen(WIFI_PASSWORD) < 8 || strlen(WIFI_PASSWORD) > 63) {
      Serial.println("Error: contraseña Wi-Fi debe tener entre 8 y 63 caracteres.");
      return;
    }
    if (!WiFi.softAP(WIFI_SSID, WIFI_PASSWORD, 1, false, 1)) {
      Serial.println("No se pudo crear la red; se reintentará.");
      return;
    }
    servidor.begin();
    servidorIniciado = true;
    Serial.print("Red Wi-Fi: ");
    Serial.println(WIFI_SSID);
    Serial.print("IP del ESP32: ");
    Serial.println(WiFi.softAPIP());
    Serial.println("Puerto TCP: 5000");
  }

  if (clienteAsignado && !cliente.connected()) {
    pararBanda();
    cliente.stop();
    clienteAsignado = false;
    latidoRecibido = false;
    longitudComando = 0;
    lineaExcedida = false;
  }
  if (!clienteAsignado) {
    WiFiClient nuevo = servidor.available();
    if (nuevo) {
      cliente = nuevo;
      clienteAsignado = true;
      pararBanda();
      latidoRecibido = false;
      longitudComando = 0;
      lineaExcedida = false;
    }
  }
  if (clienteAsignado) leerCliente();
  if (marcha && (!cliente.connected() || !latidoRecibido ||
                 (unsigned long)(millis() - ultimoLatido) >= LIMITE_LATIDO_MS)) {
    pararBanda();
  }
  if (marcha && (unsigned long)(micros() - ultimoCambioPulso) >= SEMIPERIODO_PULSO_US) {
    ultimoCambioPulso = micros();
    pulsoEnNivelActivo = !pulsoEnNivelActivo;
    digitalWrite(PIN_PUL, pulsoEnNivelActivo ? PULSO_ACTIVO : (PULSO_ACTIVO == HIGH ? LOW : HIGH));
  }
}
