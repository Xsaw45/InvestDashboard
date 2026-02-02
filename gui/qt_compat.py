"""Module de compatibilite PyQt6/PySide6"""

import sys

# Essayer PySide6 d'abord (meilleure compatibilite sur Windows)
try:
    from PySide6.QtWidgets import *
    from PySide6.QtCore import *
    from PySide6.QtGui import *
    QT_LIB = "PySide6"
except ImportError:
    try:
        from PyQt6.QtWidgets import *
        from PyQt6.QtCore import *
        from PyQt6.QtGui import *
        QT_LIB = "PyQt6"
    except ImportError:
        raise ImportError("Ni PySide6 ni PyQt6 n'est installe. Installez l'un des deux: pip install PySide6")
