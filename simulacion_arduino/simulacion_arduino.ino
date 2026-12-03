#include <Servo.h>

// Simulación con Arduino Uno, 28BYJ-48 de 5 V y ULN2003.
// Recibe comandos seriales desde la interfaz o el monitor serial.
const byte MOTOR_PINS[] = {2, 3, 4, 5};  // IN1, IN2, IN3, IN4 del ULN2003
const byte PIN_SERVO = 9;
const byte LED_VERDE = 10;
const byte LED_ROJO = 11;
const byte PIN_BUZZER = 8;
const byte ANGULO_REPOSO = 0;
const byte ANGULO_DESVIO = 45;
const unsigned long INTERVALO_PASO_MS = 4;
const unsigned long TIEMPO_DESVIO_MS = 1000;
const byte SECUENCIA[8][4] = {
  {1, 0, 0, 0}, {1, 1, 0, 0}, {0, 1, 0, 0}, {0, 1, 1, 0},
  {0, 0, 1, 0}, {0, 0, 1, 1}, {0, 0, 0, 1}, {1, 0, 0, 1}
};

Servo desviador;
bool bandaActiva = false;
bool desviando = false;
bool parpadeando = false;
bool avisoParo = false;
byte fase = 0;
unsigned long ultimoPaso = 0;
unsigned long inicioDesvio = 0;
unsigned long inicioParpadeo = 0;
unsigned long inicioAvisoParo = 0;
char entrada[32];
byte longitud = 0;
bool entradaExcedida = false;

void pararMotor() {
  bandaActiva = false;
  for (byte i = 0; i < 4; ++i) digitalWrite(MOTOR_PINS[i], LOW);
}

void estadoSeguro() {
  pararMotor();
  desviando = false;
  parpadeando = false;
  avisoParo = false;
  desviador.write(ANGULO_REPOSO);
  digitalWrite(LED_VERDE, LOW);
  digitalWrite(LED_ROJO, LOW);
  noTone(PIN_BUZZER);
  digitalWrite(PIN_BUZZER, LOW);
}

void ejecutar(const char *comando) {
  if (strcmp(comando, "INICIO") == 0) {
    avisoParo = false;
    digitalWrite(LED_ROJO, LOW);
    parpadeando = true;
    inicioParpadeo = millis();
    digitalWrite(LED_VERDE, HIGH);
  } else if (strcmp(comando, "INICIAR_BANDA") == 0) {
    if (desviando) {
      return;
    }
    avisoParo = false;
    digitalWrite(LED_ROJO, LOW);
    bandaActiva = true;
  } else if (strcmp(comando, "PARO_BANDA") == 0) {
    pararMotor();
  } else if (strcmp(comando, "BOTELLA_OK") == 0) {
    if (bandaActiva || desviando) {
      return;
    }
    avisoParo = false;
    parpadeando = false;
    digitalWrite(LED_ROJO, LOW);
    digitalWrite(LED_VERDE, HIGH);
    desviador.write(ANGULO_REPOSO);
  } else if (strcmp(comando, "BOTELLA_MAL") == 0) {
    if (bandaActiva || desviando) {
      return;
    }
    avisoParo = false;
    parpadeando = false;
    digitalWrite(LED_VERDE, LOW);
    digitalWrite(LED_ROJO, HIGH);
    desviador.write(ANGULO_DESVIO);
    inicioDesvio = millis();
    desviando = true;
    // Un buzzer pasivo requiere una señal de frecuencia.
    tone(PIN_BUZZER, 2000, 250);
  } else if (strcmp(comando, "PARO_GENERAL") == 0) {
    estadoSeguro();
    digitalWrite(LED_ROJO, HIGH);
    inicioAvisoParo = millis();
    avisoParo = true;
  }
}

void recibirSerial() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      if (!entradaExcedida && longitud > 0) {
        entrada[longitud] = '\0';
        ejecutar(entrada);
      }
      longitud = 0;
      entradaExcedida = false;
    } else if (!entradaExcedida) {
      if (longitud < sizeof(entrada) - 1) entrada[longitud++] = c;
      else entradaExcedida = true;
    }
  }
}

void setup() {
  for (byte i = 0; i < 4; ++i) pinMode(MOTOR_PINS[i], OUTPUT);
  pinMode(LED_VERDE, OUTPUT);
  pinMode(LED_ROJO, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  desviador.attach(PIN_SERVO);
  estadoSeguro();
  Serial.begin(115200);
}

void loop() {
  recibirSerial();
  unsigned long ahora = millis();
  if (avisoParo && (unsigned long)(ahora - inicioAvisoParo) >= 5000) {
    digitalWrite(LED_ROJO, LOW);
    avisoParo = false;
  }
  if (parpadeando) {
    unsigned long transcurrido = ahora - inicioParpadeo;
    if (transcurrido >= 5000) {
      parpadeando = false;
      digitalWrite(LED_VERDE, LOW);
    } else {
      digitalWrite(LED_VERDE, (transcurrido / 500) % 2 == 0 ? HIGH : LOW);
    }
  }
  if (bandaActiva && (unsigned long)(ahora - ultimoPaso) >= INTERVALO_PASO_MS) {
    ultimoPaso = ahora;
    for (byte i = 0; i < 4; ++i) digitalWrite(MOTOR_PINS[i], SECUENCIA[fase][i]);
    fase = (fase + 1) % 8;
  }
  if (desviando && (unsigned long)(ahora - inicioDesvio) >= TIEMPO_DESVIO_MS) {
    desviador.write(ANGULO_REPOSO);
    desviando = false;
  }
}
