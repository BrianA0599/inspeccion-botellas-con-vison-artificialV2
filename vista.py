import customtkinter as ctk
from PIL import Image


class Vista(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title("Inspección de botellas")
        ancho, alto = 950, 735
        x = max(0, (self.winfo_screenwidth() - ancho) // 2)
        y = max(0, (self.winfo_screenheight() - alto) // 2)
        self.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.minsize(780, 600)
        self.configure(fg_color="#202022")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        superior = ctk.CTkFrame(self, fg_color="transparent")
        superior.grid(row=0, column=0, columnspan=2, sticky="ew", padx=25, pady=(20, 15))
        superior.grid_columnconfigure(0, weight=1)

        camara = ctk.CTkFrame(superior, fg_color="transparent")
        camara.grid(row=0, column=0, sticky="w", pady=(0, 8))
        ctk.CTkLabel(camara, text="Cámara:").pack(side="left", padx=(0, 8))
        self.camara = ctk.CTkComboBox(camara, values=["Sin cámaras"], width=145, state="readonly")
        self.camara.set("Sin cámaras")
        self.camara.pack(side="left", padx=(0, 12))
        self.actualizar_camaras = ctk.CTkButton(camara, text="Actualizar cámaras", width=125)
        self.actualizar_camaras.pack(side="left")

        wifi = ctk.CTkFrame(superior, fg_color="#29292c", corner_radius=6)
        wifi.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        ctk.CTkLabel(wifi, text="Wi-Fi", width=80, anchor="w").pack(side="left", padx=(12, 4), pady=8)
        ctk.CTkLabel(wifi, text="IP:").pack(side="left", padx=(0, 6))
        self.direccion_wifi = ctk.CTkEntry(wifi, width=135)
        self.direccion_wifi.insert(0, "192.168.4.1")
        self.direccion_wifi.pack(side="left", padx=(0, 16))
        ctk.CTkLabel(wifi, text="Puerto TCP:").pack(side="left", padx=(0, 6))
        self.puerto_wifi = ctk.CTkEntry(wifi, width=70)
        self.puerto_wifi.insert(0, "5000")
        self.puerto_wifi.pack(side="left", padx=(0, 16))
        self.conectar_wifi = ctk.CTkButton(wifi, text="Conectar", width=110)
        self.conectar_wifi.pack(side="left", padx=(0, 12))
        self.estado_wifi = ctk.CTkLabel(wifi, text="Desconectado", anchor="w")
        self.estado_wifi.pack(side="left", padx=(0, 10))

        serial = ctk.CTkFrame(superior, fg_color="#29292c", corner_radius=6)
        serial.grid(row=2, column=0, sticky="ew")
        ctk.CTkLabel(serial, text="Serial", width=55, anchor="w").pack(side="left", padx=(12, 4), pady=8)
        ctk.CTkLabel(serial, text="Puerto:").pack(side="left", padx=(0, 6))
        self.puerto = ctk.CTkComboBox(serial, values=["Sin puertos"], width=100, state="readonly")
        self.puerto.set("Sin puertos")
        self.puerto.pack(side="left", padx=(0, 8))
        self.actualizar_puertos = ctk.CTkButton(serial, text="Actualizar", width=90)
        self.actualizar_puertos.pack(side="left", padx=(0, 12))
        ctk.CTkLabel(serial, text="Baudios:").pack(side="left", padx=(0, 6))
        self.velocidad = ctk.CTkComboBox(serial, values=["115200", "9600", "19200", "38400", "57600"], width=100, state="readonly")
        self.velocidad.set("115200")
        self.velocidad.pack(side="left", padx=(0, 12))
        self.conectar_serial = ctk.CTkButton(serial, text="Conectar", width=110)
        self.conectar_serial.pack(side="left", padx=(0, 12))
        self.estado_serial = ctk.CTkLabel(serial, text="Desconectado", anchor="w")
        self.estado_serial.pack(side="left", padx=(0, 10))

        # Estado general para mensajes de paro y errores durante la inspección.
        self.estado = ctk.CTkLabel(superior, text="Desconectado", anchor="w")
        self.estado.grid(row=3, column=0, sticky="w", pady=(4, 0))

        lateral = ctk.CTkFrame(self, fg_color="transparent")
        lateral.grid(row=1, column=0, padx=(25, 12), sticky="n")
        self.inicio = ctk.CTkButton(lateral, text="Inicio", width=115)
        self.iniciar_banda = ctk.CTkButton(lateral, text="Iniciar banda", width=115, state="disabled")
        self.parar_banda = ctk.CTkButton(lateral, text="Parar banda", width=115, state="disabled")
        self.paro_general = ctk.CTkButton(lateral, text="Paro general", width=115)
        for boton in (self.inicio, self.iniciar_banda, self.parar_banda, self.paro_general):
            boton.pack(pady=12)

        centro = ctk.CTkFrame(self, fg_color="transparent")
        centro.grid(row=1, column=1, sticky="nsew", padx=(0, 65), pady=(0, 65))
        centro.grid_columnconfigure(0, weight=1)
        centro.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(centro, text="Cámara", font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0)
        self.video = ctk.CTkLabel(centro, text="", fg_color="#111111", corner_radius=0)
        self.video.grid(row=1, column=0, sticky="nsew")
        self.mensajes = ctk.CTkTextbox(centro, height=60, fg_color="#111111", corner_radius=0, border_width=1)
        self.mensajes.grid(row=2, column=0, sticky="ew", padx=10, pady=(22, 0))
        self.informar("Selecciona una cámara y presiona Inicio.")
        for boton in (self.actualizar_camaras, self.actualizar_puertos, self.conectar_wifi, self.conectar_serial,
                      self.inicio, self.iniciar_banda, self.parar_banda, self.paro_general):
            boton.configure(fg_color="#202022", hover_color="#38383b",
                            border_width=1, border_color="#777777", corner_radius=5)

    def informar(self, mensaje):
        self.mensajes.configure(state="normal")
        self.mensajes.delete("1.0", "end")
        self.mensajes.insert("1.0", mensaje)
        self.mensajes.configure(state="disabled")

    def limpiar_pantalla(self):
        # Un píxel negro sustituye también la imagen interna de CTkLabel.
        negro = Image.new("RGB", (1, 1), "#000000")
        self.imagen_video = ctk.CTkImage(light_image=negro, dark_image=negro, size=(1, 1))
        self.video.configure(image=self.imagen_video, text="", fg_color="#000000")
        self.informar("")

    def mostrar_video(self, fotograma_rgb):
        imagen = Image.fromarray(fotograma_rgb)
        imagen.thumbnail((max(1, self.video.winfo_width()), max(1, self.video.winfo_height())))
        self.imagen_video = ctk.CTkImage(light_image=imagen, dark_image=imagen, size=imagen.size)
        self.video.configure(image=self.imagen_video)
