"""Gestion du portefeuille - Classes Portfolio, Line, Account"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from datetime import date


class AccountType(Enum):
    """Type de compte d'investissement"""
    PEA = "pea"
    CTO = "cto"  # Compte-Titres Ordinaire


class AssetType(Enum):
    """Type d'actif"""
    ETF = "etf"
    STOCK = "stock"
    BOND = "bond"


@dataclass
class InvestmentLine:
    """Ligne d'investissement dans le portefeuille"""
    name: str
    isin: Optional[str]
    account_type: AccountType
    asset_type: AssetType
    allocation_percent: float  # % de l'investissement mensuel alloué à cette ligne
    fixed_annual_return: Optional[float] = None  # Rendement annuel fixe (ex: 0.08 = 8%)
    use_real_data: bool = False  # Utiliser les données Yahoo Finance

    # État actuel
    shares: float = 0.0
    total_invested: float = 0.0
    current_value: float = 0.0

    def __post_init__(self):
        if self.allocation_percent < 0 or self.allocation_percent > 100:
            raise ValueError("allocation_percent doit être entre 0 et 100")
        if self.fixed_annual_return is not None and self.fixed_annual_return < -1:
            raise ValueError("fixed_annual_return ne peut pas être inférieur à -100%")

    @property
    def gain(self) -> float:
        """Plus-value latente"""
        return self.current_value - self.total_invested

    @property
    def gain_percent(self) -> float:
        """Plus-value en pourcentage"""
        if self.total_invested == 0:
            return 0.0
        return (self.gain / self.total_invested) * 100


@dataclass
class DCAPhase:
    """Phase de DCA avec montant et durée"""
    monthly_amount: float
    duration_months: int

    def __post_init__(self):
        if self.monthly_amount < 0:
            raise ValueError("monthly_amount doit être positif")
        if self.duration_months < 1:
            raise ValueError("duration_months doit être au moins 1")


@dataclass
class Portfolio:
    """Portefeuille complet avec PEA et CTO"""
    name: str
    start_date: date
    lines: list[InvestmentLine] = field(default_factory=list)
    dca_phases: list[DCAPhase] = field(default_factory=list)
    inflation_rate: float = 0.02  # 2% par défaut

    # Plafond PEA
    pea_ceiling: float = 150_000.0

    def __post_init__(self):
        self._validate_allocations()

    def _validate_allocations(self):
        """Vérifie que les allocations totalisent 100%"""
        if not self.lines:
            return
        total = sum(line.allocation_percent for line in self.lines)
        if abs(total - 100.0) > 0.01:
            raise ValueError(f"Les allocations doivent totaliser 100%, actuellement: {total}%")

    def add_line(self, line: InvestmentLine):
        """Ajoute une ligne d'investissement"""
        self.lines.append(line)
        self._validate_allocations()

    def add_dca_phase(self, phase: DCAPhase):
        """Ajoute une phase de DCA"""
        self.dca_phases.append(phase)

    @property
    def total_invested(self) -> float:
        """Total investi dans le portefeuille"""
        return sum(line.total_invested for line in self.lines)

    @property
    def total_value(self) -> float:
        """Valeur totale du portefeuille"""
        return sum(line.current_value for line in self.lines)

    @property
    def total_gain(self) -> float:
        """Plus-value totale"""
        return self.total_value - self.total_invested

    @property
    def total_gain_percent(self) -> float:
        """Plus-value totale en pourcentage"""
        if self.total_invested == 0:
            return 0.0
        return (self.total_gain / self.total_invested) * 100

    @property
    def pea_invested(self) -> float:
        """Total investi dans le PEA"""
        return sum(
            line.total_invested
            for line in self.lines
            if line.account_type == AccountType.PEA
        )

    @property
    def pea_value(self) -> float:
        """Valeur totale du PEA"""
        return sum(
            line.current_value
            for line in self.lines
            if line.account_type == AccountType.PEA
        )

    @property
    def cto_invested(self) -> float:
        """Total investi dans le CTO"""
        return sum(
            line.total_invested
            for line in self.lines
            if line.account_type == AccountType.CTO
        )

    @property
    def cto_value(self) -> float:
        """Valeur totale du CTO"""
        return sum(
            line.current_value
            for line in self.lines
            if line.account_type == AccountType.CTO
        )

    @property
    def pea_remaining_capacity(self) -> float:
        """Capacité restante sur le PEA (plafond - versements)"""
        return max(0, self.pea_ceiling - self.pea_invested)

    @property
    def total_dca_months(self) -> int:
        """Nombre total de mois de DCA"""
        return sum(phase.duration_months for phase in self.dca_phases)

    @property
    def total_dca_amount(self) -> float:
        """Montant total prévu pour le DCA"""
        return sum(
            phase.monthly_amount * phase.duration_months
            for phase in self.dca_phases
        )

    def get_monthly_amount(self, month: int) -> float:
        """Retourne le montant à investir pour un mois donné (1-indexed)"""
        if month < 1:
            raise ValueError("month doit être >= 1")

        current_month = 0
        for phase in self.dca_phases:
            if month <= current_month + phase.duration_months:
                return phase.monthly_amount
            current_month += phase.duration_months

        # Au-delà des phases définies, retourne le montant de la dernière phase
        if self.dca_phases:
            return self.dca_phases[-1].monthly_amount
        return 0.0

    def get_pea_lines(self) -> list[InvestmentLine]:
        """Retourne les lignes du PEA"""
        return [l for l in self.lines if l.account_type == AccountType.PEA]

    def get_cto_lines(self) -> list[InvestmentLine]:
        """Retourne les lignes du CTO"""
        return [l for l in self.lines if l.account_type == AccountType.CTO]
