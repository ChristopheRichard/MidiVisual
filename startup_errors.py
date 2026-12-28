import ctypes
import sys


def afficher_erreur_demarrage(message, titre):
    if sys.platform == "win32":
        ctypes.windll.user32.MessageBoxW(None, message, titre, 0x10)
    else:
        print(message, file=sys.stderr)
