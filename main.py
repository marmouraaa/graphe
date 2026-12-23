# main.py
# Point d'entrée — lance l'interface Tkinter (aucune installation externe)
from ui.main_window import MainWindow


def main():
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()