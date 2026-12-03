from datetime import datetime
from pathlib import Path
from uuid import uuid4

import cv2
import serial
import torch
from pygrabber.dshow_graph import FilterGraph
from serial.tools import list_ports
from ultralytics import YOLO
from transporte_wifi import TransporteWiFi

BAUDIOS = 115200
RAIZ = Path(__file__).resolve().parent
PESOS = RAIZ / "pesos" / "yolo26s.pt"


class Modelo:
    def __init__(self):
        self.puerto = None
        self.detector = None
        self.dispositivo = "0" if torch.cuda.is_available() else "cpu"

    def descripcion_dispositivo(self):
        if self.dispositivo == "0":
            return f"GPU: {torch.cuda.get_device_name(0)}"
        return "CPU (CUDA no disponible)"

    @staticmethod
    def obtener_camaras():
        return FilterGraph().get_input_devices()

    @staticmethod
    def obtener_puertos():
        return [puerto.device for puerto in list_ports.comports()]

    def conectar(self, nombre, velocidad=BAUDIOS):
        self.puerto = serial.Serial(nombre, baudrate=velocidad, timeout=1, write_timeout=1)

    def conectar_wifi(self, direccion, puerto):
        self.puerto = TransporteWiFi.conectar(direccion, puerto)

    def enviar(self, comando):
        if self.puerto is None or not self.puerto.is_open:
            raise RuntimeError("El puerto serial no está conectado.")
        datos = (comando + "\n").encode("ascii")
        if self.puerto.write(datos) != len(datos):
            raise OSError("El comando serial se envió de forma incompleta.")

    def cargar_detector(self):
        if self.detector is None:
            if not PESOS.is_file():
                raise FileNotFoundError(f"No se encontró el modelo: {PESOS}")
            self.detector = YOLO(str(PESOS))

    def analizar(self, fotograma):
        resultado = self.detector.predict(fotograma, device=self.dispositivo, verbose=False)[0]
        detecciones = [(resultado.names[int(c)], tuple(map(float, xyxy)))
                       for c, xyxy in zip(resultado.boxes.cls, resultado.boxes.xyxy)]
        botellas = [(clase, caja) for clase, caja in detecciones
                    if clase in {"botella", "botella_danada"}]
        alto, ancho = fotograma.shape[:2]
        centradas = [(clase, caja) for clase, caja in botellas
                     if ancho * 0.4 <= (caja[0] + caja[2]) / 2 <= ancho * 0.6
                     and alto * 0.35 <= (caja[1] + caja[3]) / 2 <= alto * 0.65]
        resumen, codigo = self.resumir(detecciones, botellas) if centradas else ("", None)
        imagen = resultado.plot()
        cv2.rectangle(imagen, (int(ancho * 0.4), int(alto * 0.35)),
                      (int(ancho * 0.6), int(alto * 0.65)), (255, 200, 0), 2)
        return imagen, bool(botellas), bool(centradas), resumen, codigo

    @staticmethod
    def resumir(detecciones, botellas):
        if len(botellas) != 1:
            return "Resultado incierto: se necesita una sola botella visible.", None
        x1, y1, x2, y2 = botellas[0][1]
        margen_x, margen_y = (x2 - x1) * 0.1, (y2 - y1) * 0.1
        clases = {clase for clase, caja in detecciones
                  if x1 - margen_x <= (caja[0] + caja[2]) / 2 <= x2 + margen_x
                  and y1 - margen_y <= (caja[1] + caja[3]) / 2 <= y2 + margen_y}
        defectos = []
        if "botella_danada" in clases:
            defectos.append("Botella dañada")
        if "tapa_incorrecta" in clases:
            defectos.append("Tapa incorrecta")
        if "etiqueta_incorrecta" in clases:
            defectos.append("Etiqueta incorrecta")
        if defectos:
            return "Posibles defectos:\n" + "\n".join("- " + d for d in defectos), "BOTELLA_MAL"
        if {"botella", "tapa_correcta", "etiqueta_correcta"} <= clases:
            return "Botella bien (sin defectos detectados).", "BOTELLA_OK"
        faltan = []
        if "tapa_correcta" not in clases:
            faltan.append("tapa")
        if "etiqueta_correcta" not in clases:
            faltan.append("etiqueta")
        return "Resultado incierto: revisar " + " y ".join(faltan) + ".", None

    @staticmethod
    def guardar_foto(fotograma):
        carpeta = RAIZ / "capturas"
        carpeta.mkdir(exist_ok=True)
        fecha = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        ruta = carpeta / f"botella_{fecha}_{uuid4().hex[:6]}.jpg"
        if not cv2.imwrite(str(ruta), fotograma):
            raise OSError(f"No se pudo guardar la imagen en {ruta}")
        return ruta

    def desconectar(self):
        if self.puerto is not None:
            try:
                self.puerto.close()
            finally:
                self.puerto = None
