"""Frais Trade Republic"""

from dataclasses import dataclass
from enum import Enum


class OrderType(Enum):
    """Type d'ordre"""
    MANUAL = "manual"  # Ordre manuel
    SAVINGS_PLAN = "savings_plan"  # Plan d'épargne programmé


@dataclass
class TradeRepublicFees:
    """Structure des frais Trade Republic"""
    # Frais par ordre
    manual_order_fee: float = 1.0  # 1€ par ordre manuel
    savings_plan_fee: float = 0.0  # Gratuit pour les plans d'épargne

    # Frais de garde
    custody_fee: float = 0.0  # Pas de frais de garde

    # Spread estimé (coût implicite)
    estimated_spread: float = 0.002  # 0.2% estimé

    # Frais de change (si applicable)
    fx_fee: float = 0.0  # Pas de frais de change explicite (inclus dans le spread)


class FeeCalculator:
    """Calculateur de frais Trade Republic"""

    def __init__(self, fees: TradeRepublicFees = None):
        self.fees = fees or TradeRepublicFees()

    def calculate_order_fee(self, order_type: OrderType, amount: float) -> dict:
        """
        Calcule les frais pour un ordre

        Args:
            order_type: Type d'ordre (manuel ou plan d'épargne)
            amount: Montant de l'ordre

        Returns:
            dict avec détails des frais
        """
        if order_type == OrderType.SAVINGS_PLAN:
            explicit_fee = self.fees.savings_plan_fee
            fee_description = "Plan d'épargne (gratuit)"
        else:
            explicit_fee = self.fees.manual_order_fee
            fee_description = f"Ordre manuel ({self.fees.manual_order_fee}€)"

        # Spread estimé (coût implicite)
        spread_cost = amount * self.fees.estimated_spread

        return {
            "order_amount": amount,
            "explicit_fee": explicit_fee,
            "spread_cost": spread_cost,
            "total_cost": explicit_fee + spread_cost,
            "effective_amount": amount - spread_cost,
            "description": fee_description
        }

    def calculate_monthly_fees(
        self,
        monthly_amount: float,
        num_lines: int,
        order_type: OrderType = OrderType.SAVINGS_PLAN
    ) -> dict:
        """
        Calcule les frais mensuels totaux

        Args:
            monthly_amount: Montant investi mensuellement
            num_lines: Nombre de lignes d'investissement
            order_type: Type d'ordre utilisé

        Returns:
            dict avec détails des frais mensuels
        """
        # Pour un plan d'épargne, un seul "ordre" couvre toutes les lignes
        if order_type == OrderType.SAVINGS_PLAN:
            explicit_fee = self.fees.savings_plan_fee
        else:
            explicit_fee = self.fees.manual_order_fee * num_lines

        spread_cost = monthly_amount * self.fees.estimated_spread
        custody_fee = self.fees.custody_fee

        return {
            "monthly_amount": monthly_amount,
            "num_lines": num_lines,
            "explicit_fees": explicit_fee,
            "spread_cost": spread_cost,
            "custody_fee": custody_fee,
            "total_monthly_fees": explicit_fee + spread_cost + custody_fee,
            "fee_percentage": (explicit_fee + spread_cost + custody_fee) / monthly_amount * 100
        }

    def calculate_annual_fees(
        self,
        annual_amount: float,
        num_lines: int,
        portfolio_value: float = 0.0,
        order_type: OrderType = OrderType.SAVINGS_PLAN
    ) -> dict:
        """
        Calcule les frais annuels totaux

        Args:
            annual_amount: Montant investi annuellement
            num_lines: Nombre de lignes d'investissement
            portfolio_value: Valeur du portefeuille (pour frais de garde)
            order_type: Type d'ordre utilisé

        Returns:
            dict avec détails des frais annuels
        """
        monthly = self.calculate_monthly_fees(
            annual_amount / 12,
            num_lines,
            order_type
        )

        return {
            "annual_amount": annual_amount,
            "num_lines": num_lines,
            "explicit_fees": monthly["explicit_fees"] * 12,
            "spread_cost": monthly["spread_cost"] * 12,
            "custody_fee": monthly["custody_fee"] * 12,
            "total_annual_fees": monthly["total_monthly_fees"] * 12,
            "fee_percentage": monthly["fee_percentage"]
        }


def get_effective_investment(amount: float, order_type: OrderType = OrderType.SAVINGS_PLAN) -> float:
    """
    Retourne le montant effectivement investi après frais

    Args:
        amount: Montant brut
        order_type: Type d'ordre

    Returns:
        Montant net après frais et spread
    """
    calculator = FeeCalculator()
    result = calculator.calculate_order_fee(order_type, amount)
    return result["effective_amount"]
