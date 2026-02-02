"""Fenetre principale de l'application InvestCal"""

from pathlib import Path
from datetime import date

from .qt_compat import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QStackedWidget, QPushButton, QLabel, QFrame,
    QMessageBox, QFileDialog, Qt
)

import yaml

# Import des modules metier
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.portfolio import Portfolio, InvestmentLine, DCAPhase, AccountType, AssetType
from src.simulation import DCASimulator, SimulationResult
from src.fire_calculator import FIRECalculator
from src.returns import ReturnProvider
from src.export import export_to_excel, export_to_csv

from .pages.dashboard import DashboardPage
from .pages.config_page import ConfigPage


class MainWindow(QMainWindow):
    """Fenetre principale avec navigation entre pages"""

    def __init__(self):
        super().__init__()

        self.setWindowTitle("InvestCal - Simulateur Trade Republic")
        self.setMinimumSize(1200, 800)

        # Donnees partagees
        self.portfolio: Portfolio = self._create_default_portfolio()
        self.simulation_result: SimulationResult = None
        self.fire_target: float = 2000.0

        # Setup UI
        self._setup_ui()
        self._connect_signals()

    def _create_default_portfolio(self) -> Portfolio:
        """Cree un portefeuille par defaut"""
        portfolio = Portfolio(
            name="Portefeuille Trade Republic",
            start_date=date.today(),
            inflation_rate=0.02
        )

        portfolio.dca_phases = [
            DCAPhase(monthly_amount=500, duration_months=13),
            DCAPhase(monthly_amount=800, duration_months=27),
        ]

        portfolio.lines = [
            InvestmentLine(
                name="ETF MSCI World",
                isin="IE00B4L5Y983",
                account_type=AccountType.PEA,
                asset_type=AssetType.ETF,
                allocation_percent=70,
                fixed_annual_return=0.08
            ),
            InvestmentLine(
                name="ETF Emerging Markets",
                isin="IE00B4L5YC18",
                account_type=AccountType.PEA,
                asset_type=AssetType.ETF,
                allocation_percent=20,
                fixed_annual_return=0.07
            ),
            InvestmentLine(
                name="ETF Obligations",
                isin="LU1437018838",
                account_type=AccountType.CTO,
                asset_type=AssetType.BOND,
                allocation_percent=10,
                fixed_annual_return=0.03
            ),
        ]

        return portfolio

    def _setup_ui(self):
        """Configure l'interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar navigation
        sidebar = self._create_sidebar()
        main_layout.addWidget(sidebar)

        # Zone de contenu avec pages
        self.stack = QStackedWidget()

        self.dashboard_page = DashboardPage(self)
        self.config_page = ConfigPage(self)

        self.stack.addWidget(self.dashboard_page)
        self.stack.addWidget(self.config_page)

        main_layout.addWidget(self.stack, 1)

    def _create_sidebar(self) -> QFrame:
        """Cree la barre laterale de navigation"""
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(200)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(10, 20, 10, 20)
        layout.setSpacing(10)

        # Logo/Titre
        title = QLabel("InvestCal")
        title.setObjectName("sidebarTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        layout.addSpacing(30)

        # Boutons de navigation
        self.btn_dashboard = QPushButton("Dashboard")
        self.btn_dashboard.setObjectName("navButton")
        self.btn_dashboard.setCheckable(True)
        self.btn_dashboard.setChecked(True)
        layout.addWidget(self.btn_dashboard)

        self.btn_config = QPushButton("Configuration")
        self.btn_config.setObjectName("navButton")
        self.btn_config.setCheckable(True)
        layout.addWidget(self.btn_config)

        layout.addStretch()

        # Version
        version_label = QLabel("v1.0.0")
        version_label.setObjectName("versionLabel")
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version_label)

        return sidebar

    def _connect_signals(self):
        """Connecte les signaux"""
        self.btn_dashboard.clicked.connect(lambda: self._navigate_to(0))
        self.btn_config.clicked.connect(lambda: self._navigate_to(1))

    def _navigate_to(self, index: int):
        """Change de page"""
        self.stack.setCurrentIndex(index)

        # Mettre a jour les boutons
        self.btn_dashboard.setChecked(index == 0)
        self.btn_config.setChecked(index == 1)

        # Rafraichir le dashboard si on y revient
        if index == 0:
            self.dashboard_page.refresh()

    def run_simulation(self):
        """Lance la simulation avec le portefeuille actuel"""
        try:
            return_provider = ReturnProvider(use_real_data=False)
            simulator = DCASimulator(
                portfolio=self.portfolio,
                return_provider=return_provider,
                include_volatility=False
            )

            duration = self.portfolio.total_dca_months
            self.simulation_result = simulator.simulate(duration_months=duration)

            # Mettre a jour le dashboard
            self.dashboard_page.update_results(self.simulation_result)

            return True

        except Exception as e:
            QMessageBox.critical(
                self,
                "Erreur de simulation",
                f"Une erreur s'est produite:\n{str(e)}"
            )
            return False

    def export_excel(self):
        """Exporte les resultats vers Excel"""
        if not self.simulation_result:
            QMessageBox.warning(
                self,
                "Aucune simulation",
                "Lancez d'abord une simulation avant d'exporter."
            )
            return

        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Exporter vers Excel",
            "simulation_investcal.xlsx",
            "Excel Files (*.xlsx)"
        )

        if filepath:
            try:
                # Calcul FIRE
                fire_calc = FIRECalculator()
                fire_target = fire_calc.calculate_target_from_monthly(self.fire_target)
                fire_projection = fire_calc.project_fire(self.simulation_result, fire_target)

                export_to_excel(self.simulation_result, filepath, fire_projection)

                QMessageBox.information(
                    self,
                    "Export reussi",
                    f"Fichier exporte:\n{filepath}"
                )
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Erreur d'export",
                    f"Impossible d'exporter:\n{str(e)}"
                )

    def export_csv(self):
        """Exporte les resultats vers CSV"""
        if not self.simulation_result:
            QMessageBox.warning(
                self,
                "Aucune simulation",
                "Lancez d'abord une simulation avant d'exporter."
            )
            return

        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Exporter vers CSV",
            "simulation_investcal.csv",
            "CSV Files (*.csv)"
        )

        if filepath:
            try:
                export_to_csv(self.simulation_result, filepath)
                QMessageBox.information(
                    self,
                    "Export reussi",
                    f"Fichier exporte:\n{filepath}"
                )
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Erreur d'export",
                    f"Impossible d'exporter:\n{str(e)}"
                )

    def load_config(self, filepath: str):
        """Charge une configuration depuis un fichier YAML"""
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)

            portfolio = Portfolio(
                name=config.get("name", "Mon Portefeuille"),
                start_date=date.fromisoformat(config.get("start_date", date.today().isoformat())),
                inflation_rate=config.get("inflation_rate", 0.02)
            )

            for phase in config.get("dca_phases", []):
                portfolio.dca_phases.append(DCAPhase(
                    monthly_amount=phase["monthly_amount"],
                    duration_months=phase["duration_months"]
                ))

            for line_config in config.get("lines", []):
                line = InvestmentLine(
                    name=line_config["name"],
                    isin=line_config.get("isin"),
                    account_type=AccountType(line_config.get("account_type", "pea")),
                    asset_type=AssetType(line_config.get("asset_type", "etf")),
                    allocation_percent=line_config["allocation_percent"],
                    fixed_annual_return=line_config.get("fixed_annual_return"),
                    use_real_data=line_config.get("use_real_data", False)
                )
                portfolio.lines.append(line)

            self.portfolio = portfolio
            self.fire_target = config.get("fire_target", 2000)
            self.simulation_result = None

            return True

        except Exception as e:
            QMessageBox.critical(
                self,
                "Erreur de chargement",
                f"Impossible de charger la configuration:\n{str(e)}"
            )
            return False

    def save_config(self, filepath: str):
        """Sauvegarde la configuration vers un fichier YAML"""
        try:
            config = {
                "name": self.portfolio.name,
                "start_date": self.portfolio.start_date.isoformat(),
                "inflation_rate": self.portfolio.inflation_rate,
                "dca_phases": [
                    {
                        "monthly_amount": phase.monthly_amount,
                        "duration_months": phase.duration_months
                    }
                    for phase in self.portfolio.dca_phases
                ],
                "lines": [
                    {
                        "name": line.name,
                        "isin": line.isin,
                        "account_type": line.account_type.value,
                        "asset_type": line.asset_type.value,
                        "allocation_percent": line.allocation_percent,
                        "fixed_annual_return": line.fixed_annual_return,
                        "use_real_data": line.use_real_data
                    }
                    for line in self.portfolio.lines
                ],
                "fire_target": self.fire_target
            }

            with open(filepath, "w", encoding="utf-8") as f:
                yaml.dump(config, f, allow_unicode=True, default_flow_style=False)

            return True

        except Exception as e:
            QMessageBox.critical(
                self,
                "Erreur de sauvegarde",
                f"Impossible de sauvegarder:\n{str(e)}"
            )
            return False
