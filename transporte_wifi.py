"""Transporte TCP con comandos ASCII terminados en salto de línea."""
import select
import socket


class TransporteWiFi:
    def __init__(self, conexion):
        self.conexion = conexion
        self.is_open = True

    @classmethod
    def conectar(cls, direccion, puerto):
        direccion = direccion.strip()
        if not direccion or not 1 <= puerto <= 65535:
            raise ValueError("Indica una dirección y un puerto entre 1 y 65535.")
        conexion = socket.create_connection((direccion, puerto), timeout=1.5)
        conexion.settimeout(0.4)
        return cls(conexion)

    def write(self, datos):
        if not self.is_open:
            raise ConnectionError("La conexión Wi-Fi está cerrada.")
        try:
            legibles, _, errores = select.select([self.conexion], [], [self.conexion], 0)
            if errores or (legibles and self.conexion.recv(1, socket.MSG_PEEK) == b""):
                raise ConnectionError("El ESP32 cerró la conexión.")
            self.conexion.sendall(datos)
            return len(datos)
        except OSError:
            self.close()
            raise

    def close(self):
        if self.is_open:
            self.is_open = False
            self.conexion.close()
