"""Application principale pour InvestCal"""

import sys
from pathlib import Path

from .qt_compat import QApplication, Qt, QFont

from .main_window import MainWindow


def load_stylesheet(app) -> None:
    """Charge le theme sombre"""
    style_path = Path(__file__).parent / "styles" / "dark_theme.qss"
    if style_path.exists():
        with open(style_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())


def main() -> int:
    """Point d'entree de l'application"""
    app = QApplication(sys.argv)
    app.setApplicationName("InvestCal")
    app.setOrganizationName("InvestCal")

    # Police par defaut
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    # Charger le theme
    load_stylesheet(app)

    # Creer et afficher la fenetre principale
    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
