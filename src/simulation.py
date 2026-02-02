"""Moteur de simulation DCA"""

from dataclasses import dataclass, field
from datetime import date
from dateutil.relativedelta import relativedelta
from typing import Optional
import copy

from .portfolio import Portfolio, InvestmentLine, AccountType
from .returns import ReturnProvider, ReturnData
from .fees import FeeCalculator, OrderType, get_effective_investment


@dataclass
class MonthlySnapshot:
    """État du portefeuille à un instant donné"""
    month: int
    date: date
    total_invested: float
    total_value: float
    total_gain: float
    gain_percent: float
    pea_invested: float
    pea_value: float
    cto_invested: float
    cto_value: float
    monthly_investment: float
    fees_paid: float
    inflation_adjusted_value: float
    lines_detail: dict = field(default_factory=dict)


@dataclass
class SimulationResult:
    """Résultat complet d'une simulation"""
    portfolio: Portfolio
    duration_months: int
    snapshots: list[MonthlySnapshot]
    final_value: float
    total_invested: float
    total_gain: float
    total_fees: float
    annualized_return: float
    inflation_adjusted_final: float


class DCASimulator:
    """Simulateur de stratégie DCA"""

    def __init__(
        self,
        portfolio: Portfolio,
        return_provider: Optional[ReturnProvider] = None,
        fee_calculator: Optional[FeeCalculator] = None,
        include_volatility: bool = False
    ):
        """
        Args:
            portfolio: Portefeuille à simuler
            return_provider: Fournisseur de rendements
            fee_calculator: Calculateur de frais
            include_volatility: Inclure la volatilité dans les rendements
        """
        self.portfolio = copy.deepcopy(portfolio)
        self.return_provider = return_provider or ReturnProvider()
        self.fee_calculator = fee_calculator or FeeCalculator()
        self.include_volatility = include_volatility

        # Cache des rendements par ligne
        self._line_returns: dict[str, ReturnData] = {}

    def _get_line_return(self, line: InvestmentLine) -> ReturnData:
        """Récupère les données de rendement pour une ligne"""
        if line.name not in self._line_returns:
            asset_type = f"{line.asset_type.value}_{line.name.lower().replace(' ', '_')}"
            self._line_returns[line.name] = self.return_provider.get_return(
                isin=line.isin,
                asset_type=asset_type,
                fixed_return=line.fixed_annual_return
            )
        return self._line_returns[line.name]

    def simulate(self, duration_months: Optional[int] = None) -> SimulationResult:
        """
        Exécute la simulation DCA

        Args:
            duration_months: Durée de simulation (utilise les phases DCA si non spécifié)

        Returns:
            SimulationResult avec tous les détails
        """
        if duration_months is None:
            duration_months = self.portfolio.total_dca_months

        if duration_months <= 0:
            raise ValueError("duration_months doit être positif")

        snapshots: list[MonthlySnapshot] = []
        total_fees = 0.0
        current_date = self.portfolio.start_date

        for month in range(1, duration_months + 1):
            # Montant mensuel selon la phase
            monthly_amount = self.portfolio.get_monthly_amount(month)

            # Investir dans chaque ligne
            month_fees = 0.0
            for line in self.portfolio.lines:
                # Montant alloué à cette ligne
                line_amount = monthly_amount * (line.allocation_percent / 100)

                # Vérifier le plafond PEA
                if line.account_type == AccountType.PEA:
                    remaining_pea = self.portfolio.pea_ceiling - self.portfolio.pea_invested
                    if line_amount > remaining_pea:
                        line_amount = max(0, remaining_pea)

                # Appliquer les frais
                effective_amount = get_effective_investment(line_amount, OrderType.SAVINGS_PLAN)
                fee = line_amount - effective_amount
                month_fees += fee

                # Mettre à jour la ligne
                line.total_invested += effective_amount
                line.current_value += effective_amount

            total_fees += month_fees

            # Appliquer les rendements mensuels
            for line in self.portfolio.lines:
                if line.current_value > 0:
                    return_data = self._get_line_return(line)
                    monthly_return = self.return_provider.simulate_monthly_return(
                        return_data,
                        include_volatility=self.include_volatility
                    )
                    line.current_value *= (1 + monthly_return)

            # Calculer la valeur ajustée à l'inflation
            months_elapsed = month
            inflation_factor = (1 + self.portfolio.inflation_rate) ** (months_elapsed / 12)
            inflation_adjusted = self.portfolio.total_value / inflation_factor

            # Créer le snapshot
            snapshot = MonthlySnapshot(
                month=month,
                date=current_date,
                total_invested=self.portfolio.total_invested,
                total_value=self.portfolio.total_value,
                total_gain=self.portfolio.total_gain,
                gain_percent=self.portfolio.total_gain_percent,
                pea_invested=self.portfolio.pea_invested,
                pea_value=self.portfolio.pea_value,
                cto_invested=self.portfolio.cto_invested,
                cto_value=self.portfolio.cto_value,
                monthly_investment=monthly_amount,
                fees_paid=month_fees,
                inflation_adjusted_value=inflation_adjusted,
                lines_detail={
                    line.name: {
                        "invested": line.total_invested,
                        "value": line.current_value,
                        "gain": line.gain,
                        "gain_percent": line.gain_percent
                    }
                    for line in self.portfolio.lines
                }
            )
            snapshots.append(snapshot)

            # Avancer d'un mois
            current_date += relativedelta(months=1)

        # Calculer le rendement annualisé
        final_value = self.portfolio.total_value
        total_invested = self.portfolio.total_invested

        if total_invested > 0 and duration_months > 0:
            # TWRR simplifié (approximation)
            total_return = (final_value / total_invested) - 1
            years = duration_months / 12
            annualized_return = (1 + total_return) ** (1 / years) - 1 if years > 0 else 0
        else:
            annualized_return = 0

        # Valeur ajustée à l'inflation finale
        inflation_factor = (1 + self.portfolio.inflation_rate) ** (duration_months / 12)
        inflation_adjusted_final = final_value / inflation_factor

        return SimulationResult(
            portfolio=self.portfolio,
            duration_months=duration_months,
            snapshots=snapshots,
            final_value=final_value,
            total_invested=total_invested,
            total_gain=final_value - total_invested,
            total_fees=total_fees,
            annualized_return=annualized_return,
            inflation_adjusted_final=inflation_adjusted_final
        )

    def simulate_until_target(
        self,
        target_value: float,
        max_months: int = 600  # 50 ans max
    ) -> SimulationResult:
        """
        Simule jusqu'à atteindre une valeur cible

        Args:
            target_value: Valeur cible du portefeuille
            max_months: Nombre maximum de mois de simulation

        Returns:
            SimulationResult
        """
        snapshots: list[MonthlySnapshot] = []
        total_fees = 0.0
        current_date = self.portfolio.start_date

        for month in range(1, max_months + 1):
            # Montant mensuel
            monthly_amount = self.portfolio.get_monthly_amount(month)

            # Investir
            month_fees = 0.0
            for line in self.portfolio.lines:
                line_amount = monthly_amount * (line.allocation_percent / 100)

                if line.account_type == AccountType.PEA:
                    remaining_pea = self.portfolio.pea_ceiling - self.portfolio.pea_invested
                    if line_amount > remaining_pea:
                        line_amount = max(0, remaining_pea)

                effective_amount = get_effective_investment(line_amount, OrderType.SAVINGS_PLAN)
                fee = line_amount - effective_amount
                month_fees += fee

                line.total_invested += effective_amount
                line.current_value += effective_amount

            total_fees += month_fees

            # Rendements
            for line in self.portfolio.lines:
                if line.current_value > 0:
                    return_data = self._get_line_return(line)
                    monthly_return = self.return_provider.simulate_monthly_return(
                        return_data,
                        include_volatility=self.include_volatility
                    )
                    line.current_value *= (1 + monthly_return)

            # Inflation
            inflation_factor = (1 + self.portfolio.inflation_rate) ** (month / 12)
            inflation_adjusted = self.portfolio.total_value / inflation_factor

            snapshot = MonthlySnapshot(
                month=month,
                date=current_date,
                total_invested=self.portfolio.total_invested,
                total_value=self.portfolio.total_value,
                total_gain=self.portfolio.total_gain,
                gain_percent=self.portfolio.total_gain_percent,
                pea_invested=self.portfolio.pea_invested,
                pea_value=self.portfolio.pea_value,
                cto_invested=self.portfolio.cto_invested,
                cto_value=self.portfolio.cto_value,
                monthly_investment=monthly_amount,
                fees_paid=month_fees,
                inflation_adjusted_value=inflation_adjusted,
                lines_detail={
                    line.name: {
                        "invested": line.total_invested,
                        "value": line.current_value,
                        "gain": line.gain,
                        "gain_percent": line.gain_percent
                    }
                    for line in self.portfolio.lines
                }
            )
            snapshots.append(snapshot)

            # Vérifier si la cible est atteinte
            if self.portfolio.total_value >= target_value:
                break

            current_date += relativedelta(months=1)

        # Résultat final
        final_value = self.portfolio.total_value
        total_invested = self.portfolio.total_invested
        duration_months = len(snapshots)

        if total_invested > 0 and duration_months > 0:
            total_return = (final_value / total_invested) - 1
            years = duration_months / 12
            annualized_return = (1 + total_return) ** (1 / years) - 1 if years > 0 else 0
        else:
            annualized_return = 0

        inflation_factor = (1 + self.portfolio.inflation_rate) ** (duration_months / 12)
        inflation_adjusted_final = final_value / inflation_factor

        return SimulationResult(
            portfolio=self.portfolio,
            duration_months=duration_months,
            snapshots=snapshots,
            final_value=final_value,
            total_invested=total_invested,
            total_gain=final_value - total_invested,
            total_fees=total_fees,
            annualized_return=annualized_return,
            inflation_adjusted_final=inflation_adjusted_final
        )
