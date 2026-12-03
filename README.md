# Inspección de botellas con visión artificial

Aplicación de Windows que inspecciona botellas con cámara y un modelo YOLO26s. La interfaz está organizada con modelo, vista y controlador; puede enviar órdenes por Wi-Fi a un ESP32 o por puerto serial a un controlador compatible.

La versión ESP32 controla la banda, los LED y la alarma. No acciona un pistón ni realiza descarte físico. La cámara puede utilizarse sin conectar un controlador.

## Diagrama de conexiones

![Conexiones del ESP32, TB6600, motor e indicadores](diagrama_conexiones.svg)

El diagrama es orientativo; comprueba los pines y las especificaciones de tus componentes antes de conectar las fuentes.

## Preparación en Windows

Para instrucciones completas, incluso si no tienes Git ni experiencia con Python, consulta [Instalación y pruebas](GUIA_INSTALACION_WINDOWS.md). La configuración del ESP32 se explica en [ESP32 por Wi-Fi](GUIA_ESP32_WIFI.md).

Requisitos: Windows, Python 3.12 de 64 bits, acceso a internet durante la instalación y cámara. Si se utilizará una GPU NVIDIA, instala un controlador compatible con CUDA.

Abre PowerShell en esta carpeta y crea el entorno virtual:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
```

Instala **una** de estas variantes de PyTorch y después el resto de dependencias.

Para NVIDIA:

```powershell
.\.venv\Scripts\python -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
```

Para CPU:

```powershell
.\.venv\Scripts\python -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
```

Luego:

```powershell
.\.venv\Scripts\python -m pip install -r requirements_gui.txt
.\.venv\Scripts\python -c "import torch; print('CUDA disponible:', torch.cuda.is_available())"
.\.venv\Scripts\python main.py
```

El modelo entrenado `pesos/yolo26s.pt` es necesario para detectar botellas. La enumeración de cámaras usa DirectShow, por lo que esta distribución está orientada a Windows.

## Archivos principales

| Archivo o carpeta                                    | Función                                     |
| ---------------------------------------------------- | ------------------------------------------- |
| `main.py`, `modelo.py`, `vista.py`, `controlador.py` | Aplicación MVC                              |
| `transporte_wifi.py`                                 | Comunicación TCP                            |
| `pesos/yolo26s.pt`                                   | Modelo entrenado                            |
| `esp32_banda/`                                       | Sketch y ejemplo de configuración del ESP32 |
| `prueba_indicadores_wifi.py`                         | Prueba de LED y zumbador por Wi-Fi          |
| `simulacion_arduino/`                                | Prototipo previo con Arduino Uno            |

La aplicación envía `INICIO`, `INICIAR_BANDA`, `PARO_BANDA`, `BOTELLA_OK`, `BOTELLA_MAL`, `PARO_GENERAL` y, por Wi-Fi, `LATIDO`. El ESP32 no confirma ejecución: la conexión o un comando enviado no garantizan que la banda se haya detenido. El paro por software no sustituye un corte físico independiente.
