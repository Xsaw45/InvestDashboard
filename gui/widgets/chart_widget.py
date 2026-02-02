"""Widgets graphiques utilisant matplotlib"""

from typing import Optional
import numpy as np

from ..qt_compat import QWidget, QVBoxLayout, QSizePolicy, Qt

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt


# Configuration du style matplotlib pour le theme sombre
plt.style.use('dark_background')
COLORS = {
    'background': '#16213e',
    'text': '#eaeaea',
    'grid': '#0f3460',
    'primary': '#e94560',
    'secondary': '#00d26a',
    'accent': '#ffd32a',
    'pea': '#00d26a',
    'cto': '#ffd32a',
}


class BaseChart(QWidget):
    """Widget de base pour les graphiques matplotlib"""

    def __init__(self, parent=None, figsize=(6, 4)):
        super().__init__(parent)

        self.figure = Figure(figsize=figsize, facecolor=COLORS['background'])
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setStyleSheet(f"background-color: {COLORS['background']};")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def clear(self):
        """Efface le graphique"""
        self.figure.clear()

    def refresh(self):
        """Rafraichit le canvas"""
        self.canvas.draw()


class EvolutionChart(BaseChart):
    """Graphique d'evolution du portefeuille dans le temps"""

    def __init__(self, parent=None):
        super().__init__(parent, figsize=(8, 4))

    def plot(
        self,
        months: list,
        values: list,
        invested: list,
        title: str = "Evolution du Portefeuille"
    ):
        """
        Trace l'evolution du portefeuille

        Args:
            months: Liste des mois
            values: Liste des valeurs totales
            invested: Liste des montants investis
            title: Titre du graphique
        """
        self.clear()

        ax = self.figure.add_subplot(111)
        ax.set_facecolor(COLORS['background'])

        # Tracer les courbes
        ax.plot(
            months, values,
            color=COLORS['primary'],
            linewidth=2,
            label='Valeur totale'
        )
        ax.plot(
            months, invested,
            color=COLORS['secondary'],
            linewidth=2,
            linestyle='--',
            label='Total investi'
        )

        # Zone entre les deux courbes (plus-value)
        ax.fill_between(
            months, invested, values,
            where=[v >= i for v, i in zip(values, invested)],
            alpha=0.2,
            color=COLORS['secondary'],
            interpolate=True
        )
        ax.fill_between(
            months, invested, values,
            where=[v < i for v, i in zip(values, invested)],
            alpha=0.2,
            color='#ff4757',
            interpolate=True
        )

        # Configuration des axes
        ax.set_xlabel('Mois', color=COLORS['text'], fontsize=10)
        ax.set_ylabel('EUR', color=COLORS['text'], fontsize=10)
        ax.set_title(title, color=COLORS['text'], fontsize=12, fontweight='bold', pad=15)

        # Grille
        ax.grid(True, alpha=0.3, color=COLORS['grid'])
        ax.tick_params(colors=COLORS['text'])

        # Legende
        ax.legend(
            loc='upper left',
            facecolor=COLORS['background'],
            edgecolor=COLORS['grid'],
            labelcolor=COLORS['text']
        )

        # Formater les valeurs en milliers
        ax.yaxis.set_major_formatter(
            plt.FuncFormatter(lambda x, p: f'{x/1000:.0f}k' if x >= 1000 else f'{x:.0f}')
        )

        self.figure.tight_layout()
        self.refresh()


class AllocationPieChart(BaseChart):
    """Graphique camembert de repartition PEA/CTO"""

    def __init__(self, parent=None):
        super().__init__(parent, figsize=(4, 4))

    def plot(
        self,
        pea_value: float,
        cto_value: float,
        title: str = "Repartition"
    ):
        """
        Trace la repartition PEA/CTO

        Args:
            pea_value: Valeur du PEA
            cto_value: Valeur du CTO
            title: Titre du graphique
        """
        self.clear()

        ax = self.figure.add_subplot(111)
        ax.set_facecolor(COLORS['background'])

        if pea_value == 0 and cto_value == 0:
            ax.text(
                0.5, 0.5, 'Aucune donnee',
                ha='center', va='center',
                color=COLORS['text'],
                fontsize=12
            )
            ax.axis('off')
            self.refresh()
            return

        values = [pea_value, cto_value]
        labels = ['PEA', 'CTO']
        colors = [COLORS['pea'], COLORS['cto']]

        # Filtrer les valeurs nulles
        filtered = [(v, l, c) for v, l, c in zip(values, labels, colors) if v > 0]
        if not filtered:
            return

        values, labels, colors = zip(*filtered)

        # Creer le camembert
        wedges, texts, autotexts = ax.pie(
            values,
            labels=labels,
            colors=colors,
            autopct='%1.1f%%',
            startangle=90,
            explode=[0.02] * len(values),
            textprops={'color': COLORS['text'], 'fontsize': 11}
        )

        # Style des pourcentages
        for autotext in autotexts:
            autotext.set_color('#1a1a2e')
            autotext.set_fontweight('bold')

        ax.set_title(title, color=COLORS['text'], fontsize=12, fontweight='bold', pad=10)

        self.figure.tight_layout()
        self.refresh()


class LineAllocationChart(BaseChart):
    """Graphique en barres horizontales pour la repartition par ligne"""

    def __init__(self, parent=None):
        super().__init__(parent, figsize=(6, 3))

    def plot(
        self,
        lines: list[dict],
        title: str = "Repartition par Ligne"
    ):
        """
        Trace la repartition par ligne d'investissement

        Args:
            lines: Liste de dicts avec 'name', 'value', 'account_type'
            title: Titre du graphique
        """
        self.clear()

        ax = self.figure.add_subplot(111)
        ax.set_facecolor(COLORS['background'])

        if not lines:
            ax.text(
                0.5, 0.5, 'Aucune donnee',
                ha='center', va='center',
                color=COLORS['text']
            )
            ax.axis('off')
            self.refresh()
            return

        names = [l['name'] for l in lines]
        values = [l['value'] for l in lines]
        colors = [COLORS['pea'] if l.get('account_type') == 'pea' else COLORS['cto'] for l in lines]

        y_pos = np.arange(len(names))

        bars = ax.barh(y_pos, values, color=colors, height=0.6)

        ax.set_yticks(y_pos)
        ax.set_yticklabels(names, color=COLORS['text'])
        ax.set_xlabel('EUR', color=COLORS['text'])
        ax.set_title(title, color=COLORS['text'], fontsize=12, fontweight='bold')

        ax.tick_params(colors=COLORS['text'])
        ax.grid(True, axis='x', alpha=0.3, color=COLORS['grid'])

        # Ajouter les valeurs sur les barres
        for bar, value in zip(bars, values):
            width = bar.get_width()
            ax.text(
                width + max(values) * 0.02,
                bar.get_y() + bar.get_height() / 2,
                f'{value:,.0f}',
                va='center',
                color=COLORS['text'],
                fontsize=9
            )

        ax.set_xlim(0, max(values) * 1.2)

        self.figure.tight_layout()
        self.refresh()
