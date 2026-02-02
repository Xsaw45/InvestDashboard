"""Page de configuration du portefeuille"""

from datetime import date
from pathlib import Path

from ..qt_compat import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QLineEdit, QDoubleSpinBox,
    QSpinBox, QDateEdit, QTableWidget, QTableWidgetItem,
    QComboBox, QFrame, QHeaderView, QMessageBox,
    QFileDialog, QGroupBox, QScrollArea, Qt, QDate, QColor
)

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.portfolio import Portfolio, InvestmentLine, DCAPhase, AccountType, AssetType


class ConfigPage(QWidget):
    """Page de configuration du portefeuille"""

    def __init__(self, main_window):
        super().__init__()

        self.main_window = main_window
        self._setup_ui()
        self._load_from_portfolio()

    def _setup_ui(self):
        """Configure l'interface"""
        # Scroll area pour le contenu
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)

        # Titre
        title = QLabel("Configuration du Portefeuille")
        title.setObjectName("sectionTitle")
        title.setStyleSheet("font-size: 24px; font-weight: bold; border: none;")
        layout.addWidget(title)

        # Section informations generales
        general_group = QGroupBox("Informations Generales")
        general_layout = QGridLayout(general_group)
        general_layout.setSpacing(15)

        general_layout.addWidget(QLabel("Nom:"), 0, 0)
        self.name_edit = QLineEdit()
        self.name_edit.setMinimumWidth(300)
        general_layout.addWidget(self.name_edit, 0, 1)

        general_layout.addWidget(QLabel("Date de debut:"), 0, 2)
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd/MM/yyyy")
        general_layout.addWidget(self.date_edit, 0, 3)

        general_layout.addWidget(QLabel("Inflation (%):"), 1, 0)
        self.inflation_spin = QDoubleSpinBox()
        self.inflation_spin.setRange(0, 20)
        self.inflation_spin.setDecimals(1)
        self.inflation_spin.setSingleStep(0.1)
        self.inflation_spin.setSuffix(" %")
        general_layout.addWidget(self.inflation_spin, 1, 1)

        general_layout.addWidget(QLabel("Objectif FIRE (EUR/mois):"), 1, 2)
        self.fire_target_spin = QDoubleSpinBox()
        self.fire_target_spin.setRange(0, 100000)
        self.fire_target_spin.setDecimals(0)
        self.fire_target_spin.setSingleStep(100)
        self.fire_target_spin.setSuffix(" EUR")
        general_layout.addWidget(self.fire_target_spin, 1, 3)

        layout.addWidget(general_group)

        # Section phases DCA
        dca_group = QGroupBox("Phases DCA")
        dca_layout = QVBoxLayout(dca_group)

        self.dca_table = QTableWidget()
        self.dca_table.setColumnCount(3)
        self.dca_table.setHorizontalHeaderLabels(["Montant mensuel (EUR)", "Duree (mois)", ""])
        self.dca_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.dca_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.dca_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.dca_table.setColumnWidth(2, 80)
        self.dca_table.setMaximumHeight(150)
        dca_layout.addWidget(self.dca_table)

        btn_add_phase = QPushButton("+ Ajouter Phase")
        btn_add_phase.clicked.connect(self._add_dca_phase)
        dca_layout.addWidget(btn_add_phase)

        layout.addWidget(dca_group)

        # Section lignes d'investissement
        lines_group = QGroupBox("Lignes d'Investissement")
        lines_layout = QVBoxLayout(lines_group)

        self.lines_table = QTableWidget()
        self.lines_table.setColumnCount(7)
        self.lines_table.setHorizontalHeaderLabels([
            "Nom", "ISIN", "Compte", "Type", "Allocation (%)", "Rendement (%)", ""
        ])
        header = self.lines_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        self.lines_table.setColumnWidth(2, 80)
        self.lines_table.setColumnWidth(3, 80)
        self.lines_table.setColumnWidth(4, 100)
        self.lines_table.setColumnWidth(5, 100)
        self.lines_table.setColumnWidth(6, 80)
        self.lines_table.setMinimumHeight(200)
        lines_layout.addWidget(self.lines_table)

        # Total allocation
        alloc_layout = QHBoxLayout()
        alloc_layout.addStretch()
        self.alloc_label = QLabel("Total: 0%")
        self.alloc_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        alloc_layout.addWidget(self.alloc_label)
        lines_layout.addLayout(alloc_layout)

        btn_add_line = QPushButton("+ Ajouter Ligne")
        btn_add_line.clicked.connect(self._add_investment_line)
        lines_layout.addWidget(btn_add_line)

        layout.addWidget(lines_group)

        # Boutons d'action
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(15)

        btn_save = QPushButton("Sauvegarder")
        btn_save.setObjectName("primaryButton")
        btn_save.clicked.connect(self._save_config)

        btn_load = QPushButton("Charger Config")
        btn_load.clicked.connect(self._load_config)

        btn_reset = QPushButton("Reinitialiser")
        btn_reset.clicked.connect(self._reset_config)

        btn_apply = QPushButton("Appliquer")
        btn_apply.setObjectName("primaryButton")
        btn_apply.clicked.connect(self._apply_changes)

        buttons_layout.addWidget(btn_save)
        buttons_layout.addWidget(btn_load)
        buttons_layout.addWidget(btn_reset)
        buttons_layout.addStretch()
        buttons_layout.addWidget(btn_apply)

        layout.addLayout(buttons_layout)
        layout.addStretch()

        scroll.setWidget(content)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

    def _load_from_portfolio(self):
        """Charge les donnees depuis le portefeuille"""
        portfolio = self.main_window.portfolio

        self.name_edit.setText(portfolio.name)
        self.date_edit.setDate(QDate(
            portfolio.start_date.year,
            portfolio.start_date.month,
            portfolio.start_date.day
        ))
        self.inflation_spin.setValue(portfolio.inflation_rate * 100)
        self.fire_target_spin.setValue(self.main_window.fire_target)

        # Phases DCA
        self.dca_table.setRowCount(0)
        for phase in portfolio.dca_phases:
            self._add_dca_phase_row(phase.monthly_amount, phase.duration_months)

        # Lignes
        self.lines_table.setRowCount(0)
        for line in portfolio.lines:
            self._add_line_row(
                line.name,
                line.isin or "",
                line.account_type.value,
                line.asset_type.value,
                line.allocation_percent,
                (line.fixed_annual_return or 0.08) * 100
            )

        self._update_allocation_total()

    def _add_dca_phase(self):
        """Ajoute une nouvelle phase DCA"""
        self._add_dca_phase_row(500, 12)

    def _add_dca_phase_row(self, amount: float, duration: int):
        """Ajoute une ligne au tableau DCA"""
        row = self.dca_table.rowCount()
        self.dca_table.insertRow(row)

        amount_spin = QDoubleSpinBox()
        amount_spin.setRange(0, 100000)
        amount_spin.setDecimals(0)
        amount_spin.setValue(amount)
        amount_spin.setSuffix(" EUR")
        self.dca_table.setCellWidget(row, 0, amount_spin)

        duration_spin = QSpinBox()
        duration_spin.setRange(1, 600)
        duration_spin.setValue(duration)
        self.dca_table.setCellWidget(row, 1, duration_spin)

        btn_remove = QPushButton("X")
        btn_remove.setFixedWidth(60)
        btn_remove.clicked.connect(lambda: self._remove_dca_row(row))
        self.dca_table.setCellWidget(row, 2, btn_remove)

    def _remove_dca_row(self, row: int):
        """Supprime une ligne DCA"""
        if self.dca_table.rowCount() > 1:
            self.dca_table.removeRow(row)
            # Rebinder les boutons
            for i in range(self.dca_table.rowCount()):
                btn = self.dca_table.cellWidget(i, 2)
                if btn:
                    btn.clicked.disconnect()
                    btn.clicked.connect(lambda checked, r=i: self._remove_dca_row(r))

    def _add_investment_line(self):
        """Ajoute une nouvelle ligne d'investissement"""
        self._add_line_row("Nouvelle Ligne", "", "pea", "etf", 0, 8.0)
        self._update_allocation_total()

    def _add_line_row(
        self,
        name: str,
        isin: str,
        account: str,
        asset_type: str,
        allocation: float,
        annual_return: float
    ):
        """Ajoute une ligne au tableau des investissements"""
        row = self.lines_table.rowCount()
        self.lines_table.insertRow(row)

        # Nom
        name_edit = QLineEdit(name)
        self.lines_table.setCellWidget(row, 0, name_edit)

        # ISIN
        isin_edit = QLineEdit(isin)
        self.lines_table.setCellWidget(row, 1, isin_edit)

        # Compte
        account_combo = QComboBox()
        account_combo.addItems(["pea", "cto"])
        account_combo.setCurrentText(account)
        self.lines_table.setCellWidget(row, 2, account_combo)

        # Type
        type_combo = QComboBox()
        type_combo.addItems(["etf", "stock", "bond"])
        type_combo.setCurrentText(asset_type)
        self.lines_table.setCellWidget(row, 3, type_combo)

        # Allocation
        alloc_spin = QDoubleSpinBox()
        alloc_spin.setRange(0, 100)
        alloc_spin.setDecimals(1)
        alloc_spin.setValue(allocation)
        alloc_spin.setSuffix(" %")
        alloc_spin.valueChanged.connect(self._update_allocation_total)
        self.lines_table.setCellWidget(row, 4, alloc_spin)

        # Rendement
        return_spin = QDoubleSpinBox()
        return_spin.setRange(-50, 100)
        return_spin.setDecimals(1)
        return_spin.setValue(annual_return)
        return_spin.setSuffix(" %")
        self.lines_table.setCellWidget(row, 5, return_spin)

        # Bouton supprimer
        btn_remove = QPushButton("X")
        btn_remove.setFixedWidth(60)
        btn_remove.clicked.connect(lambda: self._remove_line_row(row))
        self.lines_table.setCellWidget(row, 6, btn_remove)

    def _remove_line_row(self, row: int):
        """Supprime une ligne d'investissement"""
        if self.lines_table.rowCount() > 1:
            self.lines_table.removeRow(row)
            # Rebinder les boutons
            for i in range(self.lines_table.rowCount()):
                btn = self.lines_table.cellWidget(i, 6)
                if btn:
                    btn.clicked.disconnect()
                    btn.clicked.connect(lambda checked, r=i: self._remove_line_row(r))
            self._update_allocation_total()

    def _update_allocation_total(self):
        """Met a jour l'affichage du total des allocations"""
        total = 0
        for row in range(self.lines_table.rowCount()):
            spin = self.lines_table.cellWidget(row, 4)
            if spin:
                total += spin.value()

        color = "#00d26a" if abs(total - 100) < 0.1 else "#ff4757"
        self.alloc_label.setText(f"Total: {total:.1f}%")
        self.alloc_label.setStyleSheet(f"font-weight: bold; font-size: 14px; color: {color};")

    def _apply_changes(self):
        """Applique les modifications au portefeuille"""
        # Valider l'allocation
        total = 0
        for row in range(self.lines_table.rowCount()):
            spin = self.lines_table.cellWidget(row, 4)
            if spin:
                total += spin.value()

        if abs(total - 100) > 0.1:
            QMessageBox.warning(
                self,
                "Allocation invalide",
                f"Les allocations doivent totaliser 100%.\nActuellement: {total:.1f}%"
            )
            return

        # Construire le nouveau portefeuille
        qdate = self.date_edit.date()
        portfolio = Portfolio(
            name=self.name_edit.text(),
            start_date=date(qdate.year(), qdate.month(), qdate.day()),
            inflation_rate=self.inflation_spin.value() / 100
        )

        # Phases DCA
        for row in range(self.dca_table.rowCount()):
            amount_spin = self.dca_table.cellWidget(row, 0)
            duration_spin = self.dca_table.cellWidget(row, 1)
            if amount_spin and duration_spin:
                portfolio.dca_phases.append(DCAPhase(
                    monthly_amount=amount_spin.value(),
                    duration_months=duration_spin.value()
                ))

        # Lignes
        for row in range(self.lines_table.rowCount()):
            name_edit = self.lines_table.cellWidget(row, 0)
            isin_edit = self.lines_table.cellWidget(row, 1)
            account_combo = self.lines_table.cellWidget(row, 2)
            type_combo = self.lines_table.cellWidget(row, 3)
            alloc_spin = self.lines_table.cellWidget(row, 4)
            return_spin = self.lines_table.cellWidget(row, 5)

            if all([name_edit, account_combo, type_combo, alloc_spin, return_spin]):
                line = InvestmentLine(
                    name=name_edit.text(),
                    isin=isin_edit.text() if isin_edit.text() else None,
                    account_type=AccountType(account_combo.currentText()),
                    asset_type=AssetType(type_combo.currentText()),
                    allocation_percent=alloc_spin.value(),
                    fixed_annual_return=return_spin.value() / 100
                )
                portfolio.lines.append(line)

        # Appliquer
        self.main_window.portfolio = portfolio
        self.main_window.fire_target = self.fire_target_spin.value()
        self.main_window.simulation_result = None

        QMessageBox.information(
            self,
            "Configuration appliquee",
            "Les modifications ont ete appliquees.\nLancez une nouvelle simulation."
        )

    def _save_config(self):
        """Sauvegarde la configuration vers un fichier"""
        self._apply_changes()

        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Sauvegarder Configuration",
            "portfolio_config.yaml",
            "YAML Files (*.yaml *.yml)"
        )

        if filepath:
            if self.main_window.save_config(filepath):
                QMessageBox.information(
                    self,
                    "Sauvegarde reussie",
                    f"Configuration sauvegardee:\n{filepath}"
                )

    def _load_config(self):
        """Charge une configuration depuis un fichier"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Charger Configuration",
            "",
            "YAML Files (*.yaml *.yml)"
        )

        if filepath:
            if self.main_window.load_config(filepath):
                self._load_from_portfolio()
                QMessageBox.information(
                    self,
                    "Chargement reussi",
                    f"Configuration chargee:\n{filepath}"
                )

    def _reset_config(self):
        """Reinitialise avec la config par defaut"""
        reply = QMessageBox.question(
            self,
            "Reinitialiser",
            "Voulez-vous reinitialiser avec la configuration par defaut?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            self.main_window.portfolio = self.main_window._create_default_portfolio()
            self.main_window.fire_target = 2000
            self.main_window.simulation_result = None
            self._load_from_portfolio()
