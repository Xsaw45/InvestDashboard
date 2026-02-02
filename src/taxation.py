"""Calculs de fiscalité française - PEA et Compte-Titres"""

from dataclasses import dataclass
from enum import Enum


class TaxRegime(Enum):
    """Régime fiscal pour le CTO"""
    PFU = "pfu"  # Prélèvement Forfaitaire Unique (flat tax 30%)
    BAREME = "bareme"  # Barème progressif de l'IR


@dataclass
class TaxRates:
    """Taux d'imposition français"""
    # Prélèvements sociaux
    PRELEVEMENTS_SOCIAUX: float = 0.172  # 17.2%

    # Flat tax (PFU)
    IR_PFU: float = 0.128  # 12.8% IR
    PFU_TOTAL: float = 0.30  # 30% total (12.8% + 17.2%)

    # Abattement dividendes (barème progressif)
    ABATTEMENT_DIVIDENDES: float = 0.40  # 40%


class PEATaxCalculator:
    """Calculateur de fiscalité PEA"""

    def __init__(self):
        self.rates = TaxRates()

    def calculate_tax(self, gain: float, years_held: int) -> dict:
        """
        Calcule l'impôt sur les plus-values PEA

        Args:
            gain: Plus-value réalisée
            years_held: Nombre d'années de détention du PEA

        Returns:
            dict avec détails de l'imposition
        """
        if gain <= 0:
            return {
                "gross_gain": gain,
                "tax_rate": 0.0,
                "tax_amount": 0.0,
                "net_gain": gain,
                "regime": "Pas d'imposition (pas de gain)"
            }

        if years_held < 5:
            # Avant 5 ans: Flat tax 30%
            tax_rate = self.rates.PFU_TOTAL
            tax_amount = gain * tax_rate
            regime = "PFU 30% (PEA < 5 ans)"
        else:
            # Après 5 ans: Prélèvements sociaux uniquement (17.2%)
            tax_rate = self.rates.PRELEVEMENTS_SOCIAUX
            tax_amount = gain * tax_rate
            regime = "PS 17.2% (PEA >= 5 ans)"

        return {
            "gross_gain": gain,
            "tax_rate": tax_rate,
            "tax_amount": tax_amount,
            "net_gain": gain - tax_amount,
            "regime": regime
        }


class CTOTaxCalculator:
    """Calculateur de fiscalité Compte-Titres Ordinaire"""

    def __init__(self, regime: TaxRegime = TaxRegime.PFU, marginal_rate: float = 0.30):
        """
        Args:
            regime: PFU ou barème progressif
            marginal_rate: Taux marginal d'imposition (pour barème progressif)
        """
        self.rates = TaxRates()
        self.regime = regime
        self.marginal_rate = marginal_rate

    def calculate_capital_gains_tax(self, gain: float) -> dict:
        """
        Calcule l'impôt sur les plus-values CTO

        Args:
            gain: Plus-value réalisée

        Returns:
            dict avec détails de l'imposition
        """
        if gain <= 0:
            return {
                "gross_gain": gain,
                "tax_rate": 0.0,
                "tax_amount": 0.0,
                "net_gain": gain,
                "regime": "Pas d'imposition (pas de gain)"
            }

        if self.regime == TaxRegime.PFU:
            # Flat tax 30%
            tax_rate = self.rates.PFU_TOTAL
            tax_amount = gain * tax_rate
            regime_desc = "PFU 30%"
        else:
            # Barème progressif + PS
            tax_rate = self.marginal_rate + self.rates.PRELEVEMENTS_SOCIAUX
            tax_amount = gain * tax_rate
            regime_desc = f"Barème {self.marginal_rate*100:.0f}% + PS 17.2%"

        return {
            "gross_gain": gain,
            "tax_rate": tax_rate,
            "tax_amount": tax_amount,
            "net_gain": gain - tax_amount,
            "regime": regime_desc
        }

    def calculate_dividend_tax(self, dividend: float) -> dict:
        """
        Calcule l'impôt sur les dividendes CTO

        Args:
            dividend: Montant des dividendes

        Returns:
            dict avec détails de l'imposition
        """
        if dividend <= 0:
            return {
                "gross_dividend": dividend,
                "tax_rate": 0.0,
                "tax_amount": 0.0,
                "net_dividend": dividend,
                "regime": "Pas d'imposition (pas de dividende)"
            }

        if self.regime == TaxRegime.PFU:
            # Flat tax 30%
            tax_rate = self.rates.PFU_TOTAL
            tax_amount = dividend * tax_rate
            regime_desc = "PFU 30%"
        else:
            # Barème progressif avec abattement 40% + PS sur montant brut
            taxable_amount = dividend * (1 - self.rates.ABATTEMENT_DIVIDENDES)
            ir_amount = taxable_amount * self.marginal_rate
            ps_amount = dividend * self.rates.PRELEVEMENTS_SOCIAUX
            tax_amount = ir_amount + ps_amount
            tax_rate = tax_amount / dividend
            regime_desc = f"Barème {self.marginal_rate*100:.0f}% (abat. 40%) + PS 17.2%"

        return {
            "gross_dividend": dividend,
            "tax_rate": tax_rate,
            "tax_amount": tax_amount,
            "net_dividend": dividend - tax_amount,
            "regime": regime_desc
        }


class TaxCalculator:
    """Calculateur unifié de fiscalité"""

    def __init__(self, cto_regime: TaxRegime = TaxRegime.PFU, marginal_rate: float = 0.30):
        self.pea = PEATaxCalculator()
        self.cto = CTOTaxCalculator(regime=cto_regime, marginal_rate=marginal_rate)

    def calculate_withdrawal_tax(
        self,
        pea_gain: float,
        cto_gain: float,
        pea_years: int,
        cto_dividends: float = 0.0
    ) -> dict:
        """
        Calcule l'impôt total sur un retrait combiné PEA + CTO

        Args:
            pea_gain: Plus-value PEA
            cto_gain: Plus-value CTO
            pea_years: Années de détention du PEA
            cto_dividends: Dividendes CTO

        Returns:
            dict avec détails complets de l'imposition
        """
        pea_tax = self.pea.calculate_tax(pea_gain, pea_years)
        cto_pv_tax = self.cto.calculate_capital_gains_tax(cto_gain)
        cto_div_tax = self.cto.calculate_dividend_tax(cto_dividends)

        total_gross = pea_gain + cto_gain + cto_dividends
        total_tax = pea_tax["tax_amount"] + cto_pv_tax["tax_amount"] + cto_div_tax["tax_amount"]
        total_net = total_gross - total_tax

        return {
            "pea": pea_tax,
            "cto_capital_gains": cto_pv_tax,
            "cto_dividends": cto_div_tax,
            "total": {
                "gross": total_gross,
                "tax": total_tax,
                "net": total_net,
                "effective_rate": total_tax / total_gross if total_gross > 0 else 0.0
            }
        }


# Barèmes IR 2024 (pour info)
IR_BRACKETS_2024 = [
    (11_294, 0.00),      # 0% jusqu'à 11 294€
    (28_797, 0.11),      # 11% de 11 294€ à 28 797€
    (82_341, 0.30),      # 30% de 28 797€ à 82 341€
    (177_106, 0.41),     # 41% de 82 341€ à 177 106€
    (float('inf'), 0.45) # 45% au-delà
]
