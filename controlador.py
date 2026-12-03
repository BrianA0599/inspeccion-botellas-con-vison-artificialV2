from collections import Counter
import queue
import threading
from time import monotonic

import cv2
from transporte_wifi import TransporteWiFi

TIEMPO_EN_CENTRO = 2.0
TIEMPO_REVISION_MS = 5000


class Controlador:
    def __init__(self, modelo, vista):
        self.modelo = modelo
        self.vista = vista
        self.indices_camaras = {}
        self.eventos = queue.Queue()
        self.fotogramas = queue.Queue(maxsize=1)
        self.detener = threading.Event()
        self.hilo = None
        self.cerrando = False
        self.congelado_hasta = 0
        self.mensaje_paro = None
        self.inspeccion_en_curso = False
        self.reanudacion = None
        self.generacion_control = 0
        self.marcha_solicitada = False
        self.latido_id = None
        vista.actualizar_camaras.configure(command=self.actualizar_camaras)
        vista.actualizar_puertos.configure(command=self.actualizar_puertos)
        vista.conectar_wifi.configure(command=lambda: self.conectar("Wi-Fi"))
        vista.conectar_serial.configure(command=lambda: self.conectar("USB serial"))
        vista.inicio.configure(command=self.iniciar)
        vista.paro_general.configure(command=self.paro_general)
        vista.iniciar_banda.configure(command=lambda: self.comando_banda("INICIAR_BANDA"))
        vista.parar_banda.configure(command=lambda: self.comando_banda("PARO_BANDA"))
        vista.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.actualizar_camaras()
        self.actualizar_puertos()
        self.procesar_eventos()

    def actualizar_camaras(self):
        try:
            nombres = self.modelo.obtener_camaras()
            cantidades = Counter(nombres)
            etiquetas = [f"{nombre} ({indice})" if cantidades[nombre] > 1 else nombre
                         for indice, nombre in enumerate(nombres)]
            self.indices_camaras = dict(zip(etiquetas, range(len(nombres))))
            valores = etiquetas or ["Sin cámaras"]
            seleccion = self.vista.camara.get()
            self.vista.camara.configure(values=valores)
            self.vista.camara.set(seleccion if seleccion in valores else valores[0])
            if not nombres:
                self.vista.informar("No se encontraron cámaras disponibles.")
        except Exception as error:
            self.indices_camaras = {}
            self.vista.camara.configure(values=["Sin cámaras"])
            self.vista.camara.set("Sin cámaras")
            self.vista.informar(f"No se pudieron consultar las cámaras: {error}")

    def actualizar_puertos(self):
        try:
            puertos = self.modelo.obtener_puertos()
            valores = puertos or ["Sin puertos"]
            seleccion = self.vista.puerto.get()
            self.vista.puerto.configure(values=valores)
            self.vista.puerto.set(seleccion if seleccion in valores else valores[0])
        except Exception as error:
            self.vista.informar(f"No se pudieron consultar los puertos: {error}")

    def actualizar_controles_conexion(self):
        conectado = self.modelo.puerto is not None
        wifi_activo = conectado and isinstance(self.modelo.puerto, TransporteWiFi)
        serial_activo = conectado and not wifi_activo
        self.vista.conectar_wifi.configure(
            text="Desconectar" if wifi_activo else "Conectar",
            state="disabled" if serial_activo else "normal")
        self.vista.conectar_serial.configure(
            text="Desconectar" if serial_activo else "Conectar",
            state="disabled" if wifi_activo else "normal")
        self.vista.estado_wifi.configure(text="Conectado" if wifi_activo else "Desconectado")
        self.vista.estado_serial.configure(text="Conectado" if serial_activo else "Desconectado")
        self.vista.direccion_wifi.configure(state="disabled" if conectado else "normal")
        self.vista.puerto_wifi.configure(state="disabled" if conectado else "normal")
        self.vista.puerto.configure(state="disabled" if conectado else "readonly")
        self.vista.velocidad.configure(state="disabled" if conectado else "readonly")
        self.vista.actualizar_puertos.configure(state="disabled" if conectado else "normal")
        self.vista.iniciar_banda.configure(state="normal" if conectado else "disabled")
        self.vista.parar_banda.configure(state="normal" if conectado else "disabled")

    def conectar(self, tipo):
        try:
            if self.modelo.puerto is not None:
                wifi_activo = isinstance(self.modelo.puerto, TransporteWiFi)
                if wifi_activo != (tipo == "Wi-Fi"):
                    self.vista.informar("Desconecta primero la conexión activa.")
                    return
                self.detener_latido()
                self.cancelar_reanudacion()
                self.marcha_solicitada = False
                if wifi_activo:
                    try:
                        self.modelo.enviar("PARO_BANDA")
                    except Exception:
                        pass
                self.modelo.desconectar()
                self.actualizar_controles_conexion()
                self.vista.estado.configure(text="Desconectado")
                self.vista.informar(f"{tipo} desconectado.")
                return
            if tipo == "Wi-Fi":
                direccion = self.vista.direccion_wifi.get().strip()
                puerto_tcp = int(self.vista.puerto_wifi.get())
                self.modelo.conectar_wifi(direccion, puerto_tcp)
                texto_estado = f"Wi-Fi: {direccion}:{puerto_tcp}"
                texto_info = "Conectado por Wi-Fi; movimiento no confirmado."
            else:
                puerto = self.vista.puerto.get()
                if puerto == "Sin puertos":
                    self.vista.informar("No hay ningún puerto serial disponible.")
                    return
                velocidad = int(self.vista.velocidad.get())
                self.modelo.conectar(puerto, velocidad)
                texto_estado = f"Conectado: {puerto}"
                texto_info = f"Puerto {puerto} abierto a {velocidad} baudios; comunicación sin confirmar."
            self.actualizar_controles_conexion()
            self.vista.estado.configure(text=texto_estado)
            self.vista.informar(texto_info)
            if isinstance(self.modelo.puerto, TransporteWiFi):
                self.enviar_latido()
        except Exception as error:
            self.vista.informar(f"No se pudo conectar: {error}")

    def detener_latido(self):
        if self.latido_id is not None:
            self.vista.after_cancel(self.latido_id)
            self.latido_id = None

    def enviar_latido(self):
        self.latido_id = None
        if not isinstance(self.modelo.puerto, TransporteWiFi):
            return
        try:
            self.modelo.enviar("LATIDO")
            self.latido_id = self.vista.after(500, self.enviar_latido)
        except Exception as error:
            self.cancelar_reanudacion()
            self.marcha_solicitada = False
            self.modelo.desconectar()
            self.vista.estado.configure(text="Wi-Fi desconectado")
            self.actualizar_controles_conexion()
            self.vista.informar(f"Se perdió la conexión Wi-Fi: {error}")

    def comando_banda(self, comando):
        if comando == "PARO_BANDA":
            self.cancelar_reanudacion()
            self.marcha_solicitada = False
        if comando == "INICIAR_BANDA" and self.inspeccion_en_curso:
            self.vista.informar("Espera a que termine el análisis antes de iniciar la banda.")
            return
        try:
            self.modelo.enviar(comando)
            if comando == "INICIAR_BANDA":
                self.marcha_solicitada = True
            self.vista.informar(f"Enviado: {comando}. Sin confirmación del Arduino.")
        except Exception as error:
            self.vista.informar(f"No se envió {comando}: {error}")

    def cancelar_reanudacion(self):
        self.generacion_control += 1
        if self.reanudacion is not None:
            self.vista.after_cancel(self.reanudacion)
            self.reanudacion = None
            self.inspeccion_en_curso = False

    def reanudar_banda(self, generacion, puerto):
        self.reanudacion = None
        self.inspeccion_en_curso = False
        if (self.cerrando or self.detener.is_set()
                or generacion != self.generacion_control
                or not self.marcha_solicitada
                or self.modelo.puerto is not puerto or not puerto.is_open):
            return
        try:
            self.modelo.enviar("INICIAR_BANDA")
            self.vista.informar("INICIAR_BANDA enviado; sin confirmación del Arduino.")
        except Exception as error:
            self.marcha_solicitada = False
            self.vista.informar(f"No se pudo reanudar la banda: {error}")

    def iniciar(self):
        if self.hilo and self.hilo.is_alive():
            self.vista.informar("La cámara ya está activa.")
            return
        seleccion = self.vista.camara.get()
        if seleccion not in self.indices_camaras:
            self.vista.informar("Selecciona una cámara disponible.")
            return
        indice = self.indices_camaras[seleccion]
        self.detener.clear()
        self.mensaje_paro = None
        self.congelado_hasta = 0
        self.vista.inicio.configure(state="disabled")
        self.vista.informar("Abriendo cámara y cargando modelo YOLO...")
        self.hilo = threading.Thread(target=self.procesar_video, args=(indice,), daemon=True)
        self.hilo.start()

    def procesar_video(self, indice):
        camara = None
        try:
            camara = cv2.VideoCapture(indice, cv2.CAP_DSHOW)
            if not camara.isOpened():
                raise RuntimeError("No se pudo abrir la cámara seleccionada.")
            self.modelo.cargar_detector()
            detectada = False
            primera_imagen = True
            ausentes = 0
            congelado_hasta = 0
            centro_desde = None
            while not self.detener.is_set():
                ok, imagen = camara.read()
                if not ok:
                    raise RuntimeError("No se pudo leer la cámara.")
                if primera_imagen:
                    primera_imagen = False
                    self.eventos.put(("camara_iniciada", self.modelo.descripcion_dispositivo()))
                if monotonic() < congelado_hasta:
                    continue
                anotada, presente, centrada, resumen, codigo = self.modelo.analizar(imagen)
                if self.detener.is_set():
                    break
                if not centrada or detectada:
                    centro_desde = None
                elif centro_desde is None:
                    centro_desde = monotonic()
                if presente:
                    ausentes = 0
                    if centrada and not detectada and monotonic() - centro_desde >= TIEMPO_EN_CENTRO:
                        detectada = True
                        centro_desde = None
                        respuesta = queue.Queue(maxsize=1)
                        self.eventos.put(("solicitar_paro", respuesta))
                        while not self.detener.is_set():
                            try:
                                paro_enviado, generacion, puerto = respuesta.get(timeout=0.1)
                                break
                            except queue.Empty:
                                continue
                        else:
                            break
                        # Seguimos leyendo durante la espera para usar una imagen reciente.
                        hasta = monotonic() + 0.5
                        while not self.detener.is_set() and monotonic() < hasta:
                            ok, imagen = camara.read()
                            if not ok:
                                raise RuntimeError("No se pudo leer la cámara.")
                        if self.detener.is_set():
                            break
                        anotada, _, centrada, resumen, codigo = self.modelo.analizar(imagen)
                        if not centrada:
                            resumen, codigo = "Resultado incierto: botella fuera del centro.", None
                        try:
                            ruta = self.modelo.guardar_foto(imagen)
                            mensaje = resumen
                        except OSError as error:
                            mensaje = f"{resumen}\nError al guardar foto: {error}"
                        congelado_hasta = monotonic() + 5
                        rgb = cv2.cvtColor(anotada, cv2.COLOR_BGR2RGB)
                        self.eventos.put(("congelar", rgb, mensaje, codigo, paro_enviado, generacion, puerto))
                        continue
                elif detectada:
                    ausentes += 1
                    if ausentes >= 5:
                        detectada = False
                rgb = cv2.cvtColor(anotada, cv2.COLOR_BGR2RGB)
                try:
                    self.fotogramas.get_nowait()
                except queue.Empty:
                    pass
                self.fotogramas.put(rgb)
        except Exception as error:
            self.eventos.put(("mensaje", f"Error de cámara o detección: {error}"))
        finally:
            if camara is not None:
                camara.release()
            self.eventos.put(("fin",))

    def procesar_eventos(self):
        try:
            while True:
                tipo, *datos = self.eventos.get_nowait()
                if tipo == "mensaje":
                    if not self.detener.is_set():
                        self.vista.informar(datos[0])
                elif tipo == "camara_iniciada":
                    if not self.detener.is_set():
                        self.vista.informar(f"Buscando botellas... {datos[0]}")
                        if self.modelo.puerto is not None and self.modelo.puerto.is_open:
                            try:
                                self.modelo.enviar("INICIO")
                            except Exception as error:
                                self.vista.estado.configure(text="Error al enviar INICIO")
                                self.vista.informar(f"Cámara activa; no se envió INICIO: {error}")
                elif tipo == "solicitar_paro":
                    respuesta = datos[0]
                    enviado = False
                    if not self.detener.is_set():
                        self.inspeccion_en_curso = True
                        if self.modelo.puerto is not None and self.modelo.puerto.is_open:
                            try:
                                self.modelo.enviar("PARO_BANDA")
                                enviado = True
                                self.vista.informar("PARO_BANDA enviado; sin confirmación del Arduino.")
                            except Exception as error:
                                self.vista.informar(f"No se envió PARO_BANDA: {error}")
                    respuesta.put((enviado, self.generacion_control, self.modelo.puerto))
                elif tipo == "congelar":
                    if not self.detener.is_set():
                        self.congelado_hasta = monotonic() + 5
                        self.vista.mostrar_video(datos[0])
                        mensaje, codigo, paro_enviado, generacion, puerto = datos[1:]
                        ciclo_vigente = (generacion == self.generacion_control
                                         and puerto is not None and self.modelo.puerto is puerto
                                         and puerto.is_open)
                        if paro_enviado and codigo and ciclo_vigente:
                            try:
                                solo_banda = isinstance(puerto, TransporteWiFi)
                                self.modelo.enviar(codigo)
                                aviso = (f"{codigo} enviado; sin confirmación. Sin descarte en modo Wi-Fi."
                                         if solo_banda else f"{codigo} enviado; sin confirmación.")
                                if self.marcha_solicitada:
                                    mensaje += f"\n{aviso} Reanudación en 5 s."
                                    self.reanudacion = self.vista.after(
                                        TIEMPO_REVISION_MS, lambda g=generacion, p=puerto: self.reanudar_banda(g, p))
                                else:
                                    mensaje += f"\n{aviso} Banda sin inicio automático."
                                    self.inspeccion_en_curso = False
                            except Exception as error:
                                mensaje += f"\nNo se envió {codigo}: {error}"
                                self.marcha_solicitada = False
                                self.inspeccion_en_curso = False
                        elif paro_enviado and not ciclo_vigente:
                            mensaje += "\nCiclo cancelado; no se envió el resultado."
                            self.marcha_solicitada = False
                            self.inspeccion_en_curso = False
                        elif self.modelo.puerto is not None and not paro_enviado:
                            mensaje += "\nResultado no enviado: no se envió el paro."
                            self.marcha_solicitada = False
                            self.inspeccion_en_curso = False
                        elif not codigo:
                            mensaje += "\nSin clasificación automática; revisar."
                            self.marcha_solicitada = False
                            self.inspeccion_en_curso = False
                        else:
                            self.marcha_solicitada = False
                            self.inspeccion_en_curso = False
                        self.vista.informar(mensaje)
                    else:
                        self.inspeccion_en_curso = False
                elif tipo == "fin":
                    self.cancelar_reanudacion()
                    self.marcha_solicitada = False
                    self.inspeccion_en_curso = False
                    self.vista.inicio.configure(state="normal")
                    if self.detener.is_set() and self.mensaje_paro:
                        self.vista.limpiar_pantalla()
        except queue.Empty:
            pass
        try:
            fotograma = self.fotogramas.get_nowait()
            if not self.cerrando and not self.detener.is_set() and monotonic() >= self.congelado_hasta:
                self.vista.mostrar_video(fotograma)
        except queue.Empty:
            pass
        if self.cerrando and (not self.hilo or not self.hilo.is_alive()):
            self.vista.destroy()
            return
        self.vista.after(30, self.procesar_eventos)

    def paro_general(self):
        self.cancelar_reanudacion()
        self.marcha_solicitada = False
        self.detener.set()
        self.congelado_hasta = 0
        self.vista.limpiar_pantalla()
        try:
            self.modelo.enviar("PARO_GENERAL")
            self.mensaje_paro = "PARO_GENERAL enviado; paro del ESP32 sin confirmar."
            self.vista.estado.configure(text="Paro enviado (sin confirmar)")
        except Exception as error:
            self.mensaje_paro = f"Cámara detenida o deteniéndose. No se envió PARO_GENERAL: {error}"
            self.vista.estado.configure(text="Paro no enviado")

    def cerrar(self):
        self.cancelar_reanudacion()
        self.marcha_solicitada = False
        self.cerrando = True
        self.detener.set()
        self.detener_latido()
        try:
            if isinstance(self.modelo.puerto, TransporteWiFi):
                try:
                    self.modelo.enviar("PARO_BANDA")
                except Exception:
                    pass
            self.modelo.desconectar()
        except Exception as error:
            self.vista.informar(f"Error al cerrar el puerto: {error}")
