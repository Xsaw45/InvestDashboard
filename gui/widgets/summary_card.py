"""Widget carte KPI pour afficher les metriques cles"""

from ..qt_compat import QFrame, QVBoxLayout, QLabel, Qt


class SummaryCard(QFrame):
    """Carte affichant une metrique avec titre et sous-titre"""

    def __init__(
        self,
        title: str = "",
        value: str = "",
        subtitle: str = "",
        is_positive: bool = None,
        parent=None
    ):
        super().__init__(parent)

        self.setObjectName("summaryCard")
        self.setMinimumHeight(100)

        self._setup_ui()
        self.set_data(title, value, subtitle, is_positive)

    def _setup_ui(self):
        """Configure l'interface de la carte"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(5)

        # Titre
        self.title_label = QLabel()
        self.title_label.setObjectName("cardTitle")
        layout.addWidget(self.title_label)

        # Valeur principale
        self.value_label = QLabel()
        self.value_label.setObjectName("cardValue")
        layout.addWidget(self.value_label)

        # Sous-titre
        self.subtitle_label = QLabel()
        self.subtitle_label.setObjectName("cardSubtitle")
        layout.addWidget(self.subtitle_label)

        layout.addStretch()

    def set_data(
        self,
        title: str,
        value: str,
        subtitle: str = "",
        is_positive: bool = None
    ):
        """Met a jour les donnees de la carte"""
        self.title_label.setText(title.upper())
        self.value_label.setText(value)
        self.subtitle_label.setText(subtitle)

        # Appliquer la couleur positive/negative
        if is_positive is not None:
            color_class = "positive" if is_positive else "negative"
            self.value_label.setProperty("class", color_class)
            # Force le rafraichissement du style
            self.value_label.style().unpolish(self.value_label)
            self.value_label.style().polish(self.value_label)

    def set_title(self, title: str):
        """Change le titre"""
        self.title_label.setText(title.upper())

    def set_value(self, value: str, is_positive: bool = None):
        """Change la valeur"""
        self.value_label.setText(value)
        if is_positive is not None:
            color = "#00d26a" if is_positive else "#ff4757"
            self.value_label.setStyleSheet(f"color: {color};")
        else:
            self.value_label.setStyleSheet("")

    def set_subtitle(self, subtitle: str):
        """Change le sous-titre"""
        self.subtitle_label.setText(subtitle)
