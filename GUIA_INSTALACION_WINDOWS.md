# Instalación y prueba en Windows

## 1. Descargar el proyecto sin Git

En la página del repositorio de GitHub, pulsa **Code → Download ZIP**. Abre el ZIP y extrae toda la carpeta a un lugar como Documentos. No ejecutes el programa desde dentro del ZIP. Comprueba que exista `pesos/yolo26s.pt`.

## 2. Instalar Python

Instala Python 3.12 de 64 bits desde [python.org](https://www.python.org/downloads/). En el instalador, habilita la opción para agregar Python al PATH si aparece. Cierra y vuelve a abrir PowerShell y comprueba:

```powershell
py -3.12 --version
```

## 3. Crear el entorno e instalar dependencias

En el Explorador de archivos, abre la carpeta extraída, escribe `powershell` en la barra de dirección y pulsa Enter. Necesitarás internet para los siguientes pasos:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
```

Si la laptop tiene NVIDIA y su controlador está instalado:

```powershell
.\.venv\Scripts\python -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
```

En una laptop sin NVIDIA, usa en cambio:

```powershell
.\.venv\Scripts\python -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
```

Después instala las demás dependencias y verifica el dispositivo:

```powershell
.\.venv\Scripts\python -m pip install -r requirements_gui.txt
.\.venv\Scripts\python -m pip check
.\.venv\Scripts\python -c "import torch; print('CUDA disponible:', torch.cuda.is_available()); print('Dispositivo:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

Si CUDA aparece como `False`, la aplicación utilizará la CPU. Antes de instalar nuevamente, comprueba el controlador NVIDIA y que hayas elegido la instalación CUDA. Las dependencias solo se instalan una vez por entorno.

## 4. Abrir la aplicación

Conecta la cámara y ejecuta:

```powershell
.\.venv\Scripts\python main.py
```

Selecciona la cámara y pulsa **Inicio**. Si no aparece, cierra otras aplicaciones que la usen y pulsa **Actualizar cámaras**. La cámara puede probarse sin el ESP32. No es necesario activar el entorno virtual manualmente cuando se usa la ruta anterior.

## 5. Probar el ESP32

Primero sigue [la guía del ESP32](GUIA_ESP32_WIFI.md). Con el ESP32 encendido y su red creada, conecta la laptop a esa red. Windows puede avisar que no hay internet; permanece conectado. En la interfaz, usa la sección **Wi-Fi**, IP `192.168.4.1` salvo que el ESP32 muestre otra, puerto `5000`, y pulsa **Conectar**. La interfaz permite modificar la IP.

La sección serial tiene su propio botón. Solo se utiliza una conexión de control a la vez: desconecta la activa antes de cambiar. Para probar indicadores sin la interfaz, ciérrala y ejecuta:

```powershell
.\.venv\Scripts\python prueba_indicadores_wifi.py
```

## 6. Compartir en GitHub sin Git

Crea un repositorio nuevo en GitHub y usa **Add file → Upload files** para subir el contenido de esta carpeta, incluyendo las carpetas `pesos`, `esp32_banda` y `simulacion_arduino`. Comprueba que la carpeta `.venv`, las capturas y `esp32_banda/wifi_config.h` no estén incluidos: el navegador no aplica `.gitignore` automáticamente. No compartas contraseñas.
