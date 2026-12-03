"""Prueba de indicadores con el sketch esp32_banda, sin comandos de motor."""
import socket
import threading

PUERTO = 5000
OPCIONES = {
    "1": ("INICIO", "Verde intermitente durante 5 s"),
    "2": ("BOTELLA_OK", "Verde durante 5 s"),
    "3": ("BOTELLA_MAL", "Rojo y zumbador durante 5 s"),
    "4": ("PARO_GENERAL", "Rojo durante 5 s; alarma apagada"),
}


def main():
    ip = input("Dirección IP del ESP32: ").strip()
    try:
        conexion = socket.create_connection((ip, PUERTO), timeout=3)
    except OSError as error:
        print(f"No se pudo conectar: {error}")
        return

    conexion.settimeout(3)
    terminado = threading.Event()
    mutex = threading.Lock()

    def enviar(comando):
        with mutex:
            conexion.sendall((comando + "\n").encode("ascii"))

    def latidos():
        while not terminado.wait(0.5):
            try:
                enviar("LATIDO")
            except OSError:
                terminado.set()
                print("\nSe perdió la conexión. Presiona Enter para salir.")
                return

    hilo = threading.Thread(target=latidos, daemon=True)
    hilo.start()
    print("Conexión TCP abierta; el ESP32 no confirma los comandos.")
    try:
        while not terminado.is_set():
            print("\n1: Verde intermitente  2: Botella OK  3: Botella MAL")
            print("4: Paro general        0: Salir")
            opcion = input("Selecciona: ").strip()
            if opcion == "0":
                break
            if opcion not in OPCIONES:
                print("Opción no válida.")
                continue
            comando, descripcion = OPCIONES[opcion]
            enviar(comando)
            print(f"Enviado {comando}: {descripcion}. Observa los componentes.")
    except (OSError, EOFError, KeyboardInterrupt) as error:
        print(f"\nPrueba terminada: {error}")
    finally:
        terminado.set()
        hilo.join(timeout=1)
        conexion.close()


if __name__ == "__main__":
    main()
