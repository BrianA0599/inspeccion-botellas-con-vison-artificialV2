from controlador import Controlador
from modelo import Modelo
from vista import Vista


def main():
    vista = Vista()
    controlador = Controlador(Modelo(), vista)
    vista.mainloop()


if __name__ == "__main__":
    main()
