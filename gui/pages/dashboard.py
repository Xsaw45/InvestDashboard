"""Page Dashboard avec KPIs, graphiques et tableau"""

from ..qt_compat import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QTableWidget, QTableWidgetItem,
    QFrame, QHeaderView, QSizePolicy, Qt, QColor
)

from ..widgets.summary_card import SummaryCard
from ..widgets.chart_widget import EvolutionChart, AllocationPieChart

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.simulation import SimulationResult
from src.fire_calculator import FIRECalculator
from src.portfolio import AccountType


class DashboardPage(QWidget):
    """Page principale avec dashboard"""

    def __init__(self, main_window):
        super().__init__()

        self.main_window = main_window
        self._setup_ui()

    def _setup_ui(self):
        """Configure l'interface du dashboard"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)

        # Titre
        title = QLabel("Dashboard")
        title.setObjectName("sectionTitle")
        title.setStyleSheet("font-size: 24px; font-weight: bold; border: none;")
        layout.addWidget(title)

        # Cartes KPI
        kpi_layout = QHBoxLayout()
        kpi_layout.setSpacing(15)

        self.card_value = SummaryCard("Valeur Totale", "0 EUR", "")
        self.card_gain = SummaryCard("Plus-value", "0 EUR", "(0%)")
        self.card_fire = SummaryCard("Objectif FIRE", "0%", "")
        self.card_time = SummaryCard("Temps Restant", "- ans", "")

        kpi_layout.addWidget(self.card_value)
        kpi_layout.addWidget(self.card_gain)
        kpi_layout.addWidget(self.card_fire)
        kpi_layout.addWidget(self.card_time)

        layout.addLayout(kpi_layout)

        # Graphiques
        charts_layout = QHBoxLayout()
        charts_layout.setSpacing(15)

        # Graphique evolution
        evolution_frame = QFrame()
        evolution_frame.setObjectName("chartFrame")
        evolution_layout = QVBoxLayout(evolution_frame)
        evolution_layout.setContentsMargins(10, 10, 10, 10)

        self.evolution_chart = EvolutionChart()
        evolution_layout.addWidget(self.evolution_chart)

        charts_layout.addWidget(evolution_frame, 2)

        # Graphique repartition
        pie_frame = QFrame()
        pie_frame.setObjectName("chartFrame")
        pie_layout = QVBoxLayout(pie_frame)
        pie_layout.setContentsMargins(10, 10, 10, 10)

        self.pie_chart = AllocationPieChart()
        pie_layout.addWidget(self.pie_chart)

        charts_layout.addWidget(pie_frame, 1)

        layout.addLayout(charts_layout)

        # Tableau des lignes
        table_frame = QFrame()
        table_frame.setObjectName("chartFrame")
        table_layout = QVBoxLayout(table_frame)
        table_layout.setContentsMargins(15, 15, 15, 15)

        table_title = QLabel("Detail par Ligne")
        table_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #e94560;")
        table_layout.addWidget(table_title)

        self.lines_table = QTableWidget()
        self.lines_table.setColumnCount(5)
        self.lines_table.setHorizontalHeaderLabels([
            "Ligne", "Compte", "Investi", "Valeur", "PV %"
        ])
        self.lines_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.lines_table.setAlternatingRowColors(True)
        self.lines_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.lines_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.lines_table.setMaximumHeight(200)

        table_layout.addWidget(self.lines_table)

        layout.addWidget(table_frame)

        # Boutons d'action
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(15)

        self.btn_simulate = QPushButton("Lancer Simulation")
        self.btn_simulate.setObjectName("primaryButton")
        self.btn_simulate.setMinimumWidth(150)
        self.btn_simulate.clicked.connect(self._on_simulate)

        self.btn_export_excel = QPushButton("Exporter Excel")
        self.btn_export_excel.setMinimumWidth(120)
        self.btn_export_excel.clicked.connect(self.main_window.export_excel)

        self.btn_export_csv = QPushButton("Exporter CSV")
        self.btn_export_csv.setMinimumWidth(120)
        self.btn_export_csv.clicked.connect(self.main_window.export_csv)

        buttons_layout.addWidget(self.btn_simulate)
        buttons_layout.addWidget(self.btn_export_excel)
        buttons_layout.addWidget(self.btn_export_csv)
        buttons_layout.addStretch()

        layout.addLayout(buttons_layout)

    def _on_simulate(self):
        """Lance la simulation"""
        self.btn_simulate.setEnabled(False)
        self.btn_simulate.setText("Simulation...")

        try:
            success = self.main_window.run_simulation()
            if success:
                self.btn_simulate.setText("Simulation OK")
            else:
                self.btn_simulate.setText("Erreur")
        finally:
            self.btn_simulate.setEnabled(True)
            self.btn_simulate.setText("Lancer Simulation")

    def refresh(self):
        """Rafraichit la page avec les donnees actuelles"""
        if self.main_window.simulation_result:
            self.update_results(self.main_window.simulation_result)
        else:
            self._show_empty_state()

    def _show_empty_state(self):
        """Affiche un etat vide"""
        self.card_value.set_data("Valeur Totale", "0 EUR", "Lancez une simulation")
        self.card_gain.set_data("Plus-value", "0 EUR", "(0%)")
        self.card_fire.set_data("Objectif FIRE", "0%", f"Cible: {self.main_window.fire_target:,.0f} EUR/mois")
        self.card_time.set_data("Temps Restant", "- ans", "")

        self.evolution_chart.clear()
        self.pie_chart.clear()
        self.lines_table.setRowCount(0)

    def update_results(self, result: SimulationResult):
        """Met a jour l'affichage avec les resultats de simulation"""
        portfolio = result.portfolio

        # Cartes KPI
        self.card_value.set_data(
            "Valeur Totale",
            f"{result.final_value:,.0f} EUR",
            f"Investi: {result.total_invested:,.0f} EUR"
        )

        gain_pct = (result.total_gain / result.total_invested * 100) if result.total_invested > 0 else 0
        self.card_gain.set_value(
            f"{result.total_gain:+,.0f} EUR",
            is_positive=result.total_gain >= 0
        )
        self.card_gain.set_subtitle(f"({gain_pct:+.1f}%)")

        # FIRE
        fire_calc = FIRECalculator()
        fire_target = fire_calc.calculate_target_from_monthly(self.main_window.fire_target)
        fire_projection = fire_calc.project_fire(result, fire_target)

        self.card_fire.set_data(
            "Objectif FIRE",
            f"{fire_projection.progress_percent:.1f}%",
            f"Cible: {fire_target.required_capital_4_percent:,.0f} EUR"
        )

        if fire_projection.is_fire_achieved:
            self.card_time.set_data("Temps Restant", "ATTEINT!", "Felicitations!")
        elif fire_projection.years_to_fire:
            self.card_time.set_data(
                "Temps Restant",
                f"{fire_projection.years_to_fire:.1f} ans",
                f"Date: {fire_projection.fire_date.strftime('%m/%Y')}" if fire_projection.fire_date else ""
            )
        else:
            self.card_time.set_data("Temps Restant", "> 50 ans", "")

        # Graphique evolution
        months = [s.month for s in result.snapshots]
        values = [s.total_value for s in result.snapshots]
        invested = [s.total_invested for s in result.snapshots]

        self.evolution_chart.plot(months, values, invested)

        # Graphique repartition
        self.pie_chart.plot(portfolio.pea_value, portfolio.cto_value)

        # Tableau des lignes
        self._update_lines_table(portfolio.lines)

    def _update_lines_table(self, lines):
        """Met a jour le tableau des lignes"""
        self.lines_table.setRowCount(len(lines))

        for row, line in enumerate(lines):
            # Nom
            self.lines_table.setItem(row, 0, QTableWidgetItem(line.name))

            # Compte
            account = "PEA" if line.account_type == AccountType.PEA else "CTO"
            account_item = QTableWidgetItem(account)
            if line.account_type == AccountType.PEA:
                account_item.setForeground(QColor("#00d26a"))
            else:
                account_item.setForeground(QColor("#ffd32a"))
            self.lines_table.setItem(row, 1, account_item)

            # Investi
            invested_item = QTableWidgetItem(f"{line.total_invested:,.0f} EUR")
            invested_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.lines_table.setItem(row, 2, invested_item)

            # Valeur
            value_item = QTableWidgetItem(f"{line.current_value:,.0f} EUR")
            value_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.lines_table.setItem(row, 3, value_item)

            # PV %
            pv_item = QTableWidgetItem(f"{line.gain_percent:+.1f}%")
            pv_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            if line.gain_percent >= 0:
                pv_item.setForeground(QColor("#00d26a"))
            else:
                pv_item.setForeground(QColor("#ff4757"))
            self.lines_table.setItem(row, 4, pv_item)
