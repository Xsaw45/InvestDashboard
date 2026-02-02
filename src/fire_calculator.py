"""Calculateur FIRE (Financial Independence, Retire Early)"""

from dataclasses import dataclass
from datetime import date
from typing import Optional

from .simulation import SimulationResult
from .taxation import TaxCalculator, TaxRegime


@dataclass
class FIRETarget:
    """Objectif FIRE"""
    monthly_income: float  # Revenu mensuel souhaité
    annual_income: float  # Revenu annuel souhaité
    required_capital_4_percent: float  # Capital requis (règle des 4%)
    required_capital_3_percent: float  # Capital requis (règle des 3% - conservateur)
    withdrawal_rate: float  # Taux de retrait utilisé


@dataclass
class FIREProjection:
    """Projection FIRE basée sur une simulation"""
    target: FIRETarget
    current_value: float
    months_to_fire: Optional[int]
    years_to_fire: Optional[float]
    fire_date: Optional[date]
    progress_percent: float
    monthly_passive_income_now: float  # Revenu passif actuel (4%)
    is_fire_achieved: bool


class FIRECalculator:
    """Calculateur d'indépendance financière"""

    def __init__(
        self,
        withdrawal_rate: float = 0.04,  # Règle des 4%
        inflation_rate: float = 0.02,
        tax_calculator: Optional[TaxCalculator] = None
    ):
        """
        Args:
            withdrawal_rate: Taux de retrait annuel (0.04 = 4%)
            inflation_rate: Taux d'inflation pour ajustements
            tax_calculator: Calculateur de taxes (optionnel)
        """
        self.withdrawal_rate = withdrawal_rate
        self.inflation_rate = inflation_rate
        self.tax_calculator = tax_calculator or TaxCalculator()

    def calculate_target_from_monthly(self, monthly_income: float) -> FIRETarget:
        """
        Calcule le capital nécessaire pour un revenu mensuel cible

        Args:
            monthly_income: Revenu mensuel souhaité (net d'impôts)

        Returns:
            FIRETarget avec les détails
        """
        annual_income = monthly_income * 12

        # Règle des 4%: Capital = Revenu annuel / 0.04 = Revenu × 25
        capital_4_percent = annual_income / 0.04

        # Règle des 3% (plus conservateur): Capital = Revenu × 33.33
        capital_3_percent = annual_income / 0.03

        return FIRETarget(
            monthly_income=monthly_income,
            annual_income=annual_income,
            required_capital_4_percent=capital_4_percent,
            required_capital_3_percent=capital_3_percent,
            withdrawal_rate=self.withdrawal_rate
        )

    def calculate_target_from_annual(self, annual_income: float) -> FIRETarget:
        """
        Calcule le capital nécessaire pour un revenu annuel cible

        Args:
            annual_income: Revenu annuel souhaité

        Returns:
            FIRETarget avec les détails
        """
        return self.calculate_target_from_monthly(annual_income / 12)

    def calculate_monthly_income(self, capital: float) -> float:
        """
        Calcule le revenu mensuel possible avec un capital donné

        Args:
            capital: Capital disponible

        Returns:
            Revenu mensuel (règle des 4%)
        """
        annual_income = capital * self.withdrawal_rate
        return annual_income / 12

    def calculate_net_monthly_income(
        self,
        capital: float,
        pea_ratio: float,
        pea_years: int,
        cto_regime: TaxRegime = TaxRegime.PFU
    ) -> dict:
        """
        Calcule le revenu mensuel net après impôts

        Args:
            capital: Capital total
            pea_ratio: Ratio du capital en PEA (0-1)
            pea_years: Années de détention du PEA
            cto_regime: Régime fiscal du CTO

        Returns:
            dict avec revenus brut et net
        """
        annual_withdrawal = capital * self.withdrawal_rate

        # Répartition PEA / CTO
        pea_value = capital * pea_ratio
        cto_value = capital * (1 - pea_ratio)

        pea_withdrawal = annual_withdrawal * pea_ratio
        cto_withdrawal = annual_withdrawal * (1 - pea_ratio)

        # Estimation des plus-values (hypothèse: 50% de gains)
        gain_ratio = 0.5
        pea_gain = pea_withdrawal * gain_ratio
        cto_gain = cto_withdrawal * gain_ratio

        # Calcul des taxes
        self.tax_calculator.cto.regime = cto_regime
        tax_result = self.tax_calculator.calculate_withdrawal_tax(
            pea_gain=pea_gain,
            cto_gain=cto_gain,
            pea_years=pea_years
        )

        net_annual = annual_withdrawal - tax_result["total"]["tax"]
        net_monthly = net_annual / 12

        return {
            "gross_annual": annual_withdrawal,
            "gross_monthly": annual_withdrawal / 12,
            "tax_amount": tax_result["total"]["tax"],
            "effective_tax_rate": tax_result["total"]["effective_rate"],
            "net_annual": net_annual,
            "net_monthly": net_monthly,
            "pea_tax_regime": tax_result["pea"]["regime"],
            "cto_tax_regime": tax_result["cto_capital_gains"]["regime"]
        }

    def project_fire(
        self,
        simulation_result: SimulationResult,
        target: FIRETarget
    ) -> FIREProjection:
        """
        Projette l'atteinte de l'objectif FIRE

        Args:
            simulation_result: Résultat de simulation
            target: Objectif FIRE

        Returns:
            FIREProjection avec la projection
        """
        current_value = simulation_result.final_value
        required_capital = target.required_capital_4_percent

        # Progression actuelle
        progress = (current_value / required_capital) * 100 if required_capital > 0 else 0

        # Revenu passif actuel
        monthly_income_now = self.calculate_monthly_income(current_value)

        # FIRE atteint ?
        is_achieved = current_value >= required_capital

        if is_achieved:
            return FIREProjection(
                target=target,
                current_value=current_value,
                months_to_fire=0,
                years_to_fire=0,
                fire_date=simulation_result.snapshots[-1].date if simulation_result.snapshots else None,
                progress_percent=progress,
                monthly_passive_income_now=monthly_income_now,
                is_fire_achieved=True
            )

        # Estimer le temps restant
        # Utiliser le rendement annualisé de la simulation
        annual_return = simulation_result.annualized_return
        if annual_return <= 0:
            annual_return = 0.07  # Fallback 7%

        # Montant mensuel d'investissement (dernier de la simulation)
        if simulation_result.portfolio.dca_phases:
            monthly_contrib = simulation_result.portfolio.dca_phases[-1].monthly_amount
        else:
            monthly_contrib = 0

        # Calcul itératif du temps nécessaire
        months_needed = self._estimate_months_to_target(
            current_value=current_value,
            target_value=required_capital,
            monthly_contribution=monthly_contrib,
            annual_return=annual_return,
            max_months=600  # 50 ans max
        )

        if months_needed is None:
            return FIREProjection(
                target=target,
                current_value=current_value,
                months_to_fire=None,
                years_to_fire=None,
                fire_date=None,
                progress_percent=progress,
                monthly_passive_income_now=monthly_income_now,
                is_fire_achieved=False
            )

        # Date estimée
        last_date = simulation_result.snapshots[-1].date if simulation_result.snapshots else date.today()
        from dateutil.relativedelta import relativedelta
        fire_date = last_date + relativedelta(months=months_needed)

        return FIREProjection(
            target=target,
            current_value=current_value,
            months_to_fire=months_needed,
            years_to_fire=months_needed / 12,
            fire_date=fire_date,
            progress_percent=progress,
            monthly_passive_income_now=monthly_income_now,
            is_fire_achieved=False
        )

    def _estimate_months_to_target(
        self,
        current_value: float,
        target_value: float,
        monthly_contribution: float,
        annual_return: float,
        max_months: int = 600
    ) -> Optional[int]:
        """
        Estime le nombre de mois pour atteindre une cible

        Args:
            current_value: Valeur actuelle
            target_value: Valeur cible
            monthly_contribution: Contribution mensuelle
            annual_return: Rendement annuel
            max_months: Maximum de mois à calculer

        Returns:
            Nombre de mois ou None si impossible
        """
        monthly_return = (1 + annual_return) ** (1 / 12) - 1
        value = current_value

        for month in range(1, max_months + 1):
            value = value * (1 + monthly_return) + monthly_contribution
            if value >= target_value:
                return month

        return None

    def analyze_fire_scenarios(
        self,
        capital: float,
        pea_ratio: float,
        pea_years: int
    ) -> dict:
        """
        Analyse différents scénarios FIRE

        Args:
            capital: Capital disponible
            pea_ratio: Ratio en PEA
            pea_years: Années de détention PEA

        Returns:
            dict avec différents scénarios
        """
        scenarios = {}

        # Scénario 4%
        income_4 = self.calculate_net_monthly_income(
            capital, pea_ratio, pea_years, TaxRegime.PFU
        )
        scenarios["rule_4_percent"] = {
            "withdrawal_rate": 0.04,
            "gross_monthly": income_4["gross_monthly"],
            "net_monthly": income_4["net_monthly"],
            "sustainable_years": 30  # Théoriquement perpétuel
        }

        # Scénario 3% (conservateur)
        self.withdrawal_rate = 0.03
        income_3 = self.calculate_net_monthly_income(
            capital, pea_ratio, pea_years, TaxRegime.PFU
        )
        scenarios["rule_3_percent"] = {
            "withdrawal_rate": 0.03,
            "gross_monthly": income_3["gross_monthly"],
            "net_monthly": income_3["net_monthly"],
            "sustainable_years": 50  # Très conservateur
        }

        # Scénario 5% (agressif)
        self.withdrawal_rate = 0.05
        income_5 = self.calculate_net_monthly_income(
            capital, pea_ratio, pea_years, TaxRegime.PFU
        )
        scenarios["rule_5_percent"] = {
            "withdrawal_rate": 0.05,
            "gross_monthly": income_5["gross_monthly"],
            "net_monthly": income_5["net_monthly"],
            "sustainable_years": 20  # Risque d'épuisement
        }

        # Reset
        self.withdrawal_rate = 0.04

        return scenarios
