"""Gestion des rendements - Fixes et données réelles Yahoo Finance"""

from dataclasses import dataclass
from typing import Optional
import numpy as np

try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False


@dataclass
class ReturnData:
    """Données de rendement pour un actif"""
    annual_return: float  # Rendement annuel moyen
    volatility: float  # Écart-type annuel
    source: str  # "fixed" ou "yfinance"
    ticker: Optional[str] = None
    period_years: Optional[int] = None


# Rendements fixes par défaut (moyennes historiques approximatives)
DEFAULT_RETURNS = {
    "etf_world": ReturnData(
        annual_return=0.08,
        volatility=0.15,
        source="fixed"
    ),
    "etf_sp500": ReturnData(
        annual_return=0.10,
        volatility=0.16,
        source="fixed"
    ),
    "etf_emerging": ReturnData(
        annual_return=0.07,
        volatility=0.20,
        source="fixed"
    ),
    "etf_europe": ReturnData(
        annual_return=0.06,
        volatility=0.14,
        source="fixed"
    ),
    "etf_bond": ReturnData(
        annual_return=0.03,
        volatility=0.05,
        source="fixed"
    ),
    "etf_bond_aggregate": ReturnData(
        annual_return=0.04,
        volatility=0.06,
        source="fixed"
    ),
    "stock_dividend": ReturnData(
        annual_return=0.07,
        volatility=0.18,
        source="fixed"
    ),
    "stock_growth": ReturnData(
        annual_return=0.12,
        volatility=0.25,
        source="fixed"
    ),
}

# Mapping ISIN vers ticker Yahoo Finance (ETF populaires)
ISIN_TO_TICKER = {
    # ETF World
    "IE00B4L5Y983": "IWDA.AS",  # iShares Core MSCI World
    "LU1681043599": "CW8.PA",   # Amundi MSCI World
    "IE00BK5BQT80": "VWCE.DE",  # Vanguard FTSE All-World

    # ETF S&P 500
    "IE00B5BMR087": "CSPX.PA",  # iShares Core S&P 500
    "LU0496786574": "500.PA",   # Amundi S&P 500
    "IE00BFMXXD54": "VUAA.AS",  # Vanguard S&P 500

    # ETF Emerging Markets
    "IE00B4L5YC18": "EIMI.AS",  # iShares Core MSCI EM
    "LU1681045370": "AEEM.PA",  # Amundi MSCI Emerging Markets

    # ETF Europe
    "IE00B4K48X80": "IMAE.AS",  # iShares Core MSCI Europe
    "LU1681042609": "CEU.PA",   # Amundi MSCI Europe

    # ETF Obligataires
    "IE00B4WXJJ64": "EUNA.DE",  # iShares Core Euro Govt Bond
    "LU1437018838": "AGGH.PA",  # iShares Core Global Aggregate Bond
}


class ReturnProvider:
    """Fournisseur de données de rendement"""

    def __init__(self, use_real_data: bool = False, lookback_years: int = 10):
        """
        Args:
            use_real_data: Utiliser les données Yahoo Finance si disponible
            lookback_years: Nombre d'années pour le calcul historique
        """
        self.use_real_data = use_real_data and YFINANCE_AVAILABLE
        self.lookback_years = lookback_years
        self._cache: dict[str, ReturnData] = {}

    def get_return(
        self,
        isin: Optional[str] = None,
        ticker: Optional[str] = None,
        asset_type: str = "etf_world",
        fixed_return: Optional[float] = None
    ) -> ReturnData:
        """
        Obtient les données de rendement pour un actif

        Args:
            isin: Code ISIN de l'actif
            ticker: Ticker Yahoo Finance
            asset_type: Type d'actif pour rendement par défaut
            fixed_return: Rendement fixe personnalisé

        Returns:
            ReturnData avec rendement et volatilité
        """
        # Si rendement fixe fourni, l'utiliser directement
        if fixed_return is not None:
            return ReturnData(
                annual_return=fixed_return,
                volatility=0.15,  # Volatilité par défaut
                source="fixed_custom"
            )

        # Essayer les données réelles si activé
        if self.use_real_data:
            # Trouver le ticker
            resolved_ticker = ticker
            if not resolved_ticker and isin:
                resolved_ticker = ISIN_TO_TICKER.get(isin)

            if resolved_ticker:
                # Vérifier le cache
                if resolved_ticker in self._cache:
                    return self._cache[resolved_ticker]

                # Récupérer les données Yahoo Finance
                data = self._fetch_yahoo_data(resolved_ticker)
                if data:
                    self._cache[resolved_ticker] = data
                    return data

        # Fallback sur rendement fixe par défaut
        if asset_type in DEFAULT_RETURNS:
            return DEFAULT_RETURNS[asset_type]

        # Dernier recours: ETF World par défaut
        return DEFAULT_RETURNS["etf_world"]

    def _fetch_yahoo_data(self, ticker: str) -> Optional[ReturnData]:
        """
        Récupère les données historiques de Yahoo Finance

        Args:
            ticker: Ticker Yahoo Finance

        Returns:
            ReturnData ou None si échec
        """
        if not YFINANCE_AVAILABLE:
            return None

        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period=f"{self.lookback_years}y")

            if hist.empty or len(hist) < 252:  # Au moins 1 an de données
                return None

            # Calcul des rendements quotidiens
            returns = hist['Close'].pct_change().dropna()

            # Rendement annualisé
            total_return = (hist['Close'].iloc[-1] / hist['Close'].iloc[0]) - 1
            years = len(hist) / 252
            annual_return = (1 + total_return) ** (1 / years) - 1

            # Volatilité annualisée
            volatility = returns.std() * np.sqrt(252)

            return ReturnData(
                annual_return=annual_return,
                volatility=volatility,
                source="yfinance",
                ticker=ticker,
                period_years=int(years)
            )

        except Exception:
            return None

    def get_monthly_return(self, annual_return: float) -> float:
        """Convertit un rendement annuel en rendement mensuel"""
        return (1 + annual_return) ** (1 / 12) - 1

    def simulate_monthly_return(
        self,
        return_data: ReturnData,
        include_volatility: bool = False
    ) -> float:
        """
        Simule un rendement mensuel

        Args:
            return_data: Données de rendement
            include_volatility: Inclure la volatilité (aléatoire)

        Returns:
            Rendement mensuel simulé
        """
        monthly_return = self.get_monthly_return(return_data.annual_return)

        if include_volatility and return_data.volatility > 0:
            monthly_vol = return_data.volatility / np.sqrt(12)
            monthly_return = np.random.normal(monthly_return, monthly_vol)

        return monthly_return


def get_default_return(asset_type: str) -> float:
    """Retourne le rendement annuel par défaut pour un type d'actif"""
    if asset_type in DEFAULT_RETURNS:
        return DEFAULT_RETURNS[asset_type].annual_return
    return 0.08  # 8% par défaut
