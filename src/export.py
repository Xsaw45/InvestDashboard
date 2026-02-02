"""Export des résultats - CSV et Excel"""

from pathlib import Path
from typing import Union
import pandas as pd

from .simulation import SimulationResult, MonthlySnapshot
from .fire_calculator import FIREProjection


def simulation_to_dataframe(result: SimulationResult) -> pd.DataFrame:
    """
    Convertit un résultat de simulation en DataFrame

    Args:
        result: Résultat de simulation

    Returns:
        DataFrame avec l'historique mensuel
    """
    data = []
    for snapshot in result.snapshots:
        row = {
            "Mois": snapshot.month,
            "Date": snapshot.date,
            "Investi": snapshot.total_invested,
            "Valeur": snapshot.total_value,
            "Plus-value": snapshot.total_gain,
            "Plus-value %": snapshot.gain_percent,
            "PEA Investi": snapshot.pea_invested,
            "PEA Valeur": snapshot.pea_value,
            "CTO Investi": snapshot.cto_invested,
            "CTO Valeur": snapshot.cto_value,
            "Investissement mensuel": snapshot.monthly_investment,
            "Frais": snapshot.fees_paid,
            "Valeur ajustée inflation": snapshot.inflation_adjusted_value,
        }

        # Ajouter les détails par ligne
        for line_name, line_data in snapshot.lines_detail.items():
            row[f"{line_name} - Investi"] = line_data["invested"]
            row[f"{line_name} - Valeur"] = line_data["value"]
            row[f"{line_name} - PV%"] = line_data["gain_percent"]

        data.append(row)

    return pd.DataFrame(data)


def export_to_csv(result: SimulationResult, filepath: Union[str, Path]) -> Path:
    """
    Exporte une simulation vers CSV

    Args:
        result: Résultat de simulation
        filepath: Chemin du fichier de sortie

    Returns:
        Path du fichier créé
    """
    filepath = Path(filepath)
    df = simulation_to_dataframe(result)
    df.to_csv(filepath, index=False, encoding="utf-8-sig", sep=";", decimal=",")
    return filepath


def export_to_excel(
    result: SimulationResult,
    filepath: Union[str, Path],
    fire_projection: FIREProjection = None
) -> Path:
    """
    Exporte une simulation vers Excel avec mise en forme

    Args:
        result: Résultat de simulation
        filepath: Chemin du fichier de sortie
        fire_projection: Projection FIRE (optionnel)

    Returns:
        Path du fichier créé
    """
    filepath = Path(filepath)

    with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
        # Feuille principale: évolution mensuelle
        df = simulation_to_dataframe(result)
        df.to_excel(writer, sheet_name="Evolution", index=False)

        # Feuille résumé
        summary_data = {
            "Métrique": [
                "Durée (mois)",
                "Durée (années)",
                "Total investi",
                "Valeur finale",
                "Plus-value totale",
                "Plus-value %",
                "Rendement annualisé",
                "Frais totaux",
                "Valeur ajustée inflation",
                "PEA - Investi",
                "PEA - Valeur",
                "CTO - Investi",
                "CTO - Valeur",
            ],
            "Valeur": [
                result.duration_months,
                round(result.duration_months / 12, 1),
                round(result.total_invested, 2),
                round(result.final_value, 2),
                round(result.total_gain, 2),
                round((result.total_gain / result.total_invested * 100) if result.total_invested > 0 else 0, 2),
                round(result.annualized_return * 100, 2),
                round(result.total_fees, 2),
                round(result.inflation_adjusted_final, 2),
                round(result.portfolio.pea_invested, 2),
                round(result.portfolio.pea_value, 2),
                round(result.portfolio.cto_invested, 2),
                round(result.portfolio.cto_value, 2),
            ]
        }
        summary_df = pd.DataFrame(summary_data)
        summary_df.to_excel(writer, sheet_name="Résumé", index=False)

        # Feuille FIRE si disponible
        if fire_projection:
            fire_data = {
                "Métrique": [
                    "Revenu mensuel cible",
                    "Capital requis (4%)",
                    "Capital requis (3%)",
                    "Capital actuel",
                    "Progression %",
                    "Revenu passif actuel",
                    "Mois restants",
                    "Années restantes",
                    "Date FIRE estimée",
                    "FIRE atteint",
                ],
                "Valeur": [
                    round(fire_projection.target.monthly_income, 2),
                    round(fire_projection.target.required_capital_4_percent, 2),
                    round(fire_projection.target.required_capital_3_percent, 2),
                    round(fire_projection.current_value, 2),
                    round(fire_projection.progress_percent, 2),
                    round(fire_projection.monthly_passive_income_now, 2),
                    fire_projection.months_to_fire if fire_projection.months_to_fire else "N/A",
                    round(fire_projection.years_to_fire, 1) if fire_projection.years_to_fire else "N/A",
                    fire_projection.fire_date.strftime("%Y-%m-%d") if fire_projection.fire_date else "N/A",
                    "Oui" if fire_projection.is_fire_achieved else "Non",
                ]
            }
            fire_df = pd.DataFrame(fire_data)
            fire_df.to_excel(writer, sheet_name="Objectif FIRE", index=False)

        # Feuille configuration
        config_data = {
            "Paramètre": [
                "Nom du portefeuille",
                "Date de début",
                "Nombre de lignes",
                "Taux d'inflation",
                "Plafond PEA",
            ],
            "Valeur": [
                result.portfolio.name,
                result.portfolio.start_date.strftime("%Y-%m-%d"),
                len(result.portfolio.lines),
                f"{result.portfolio.inflation_rate * 100}%",
                f"{result.portfolio.pea_ceiling:,.0f}€",
            ]
        }

        # Ajouter les phases DCA
        for i, phase in enumerate(result.portfolio.dca_phases, 1):
            config_data["Paramètre"].append(f"Phase DCA {i}")
            config_data["Valeur"].append(f"{phase.monthly_amount}€/mois × {phase.duration_months} mois")

        # Ajouter les lignes
        for line in result.portfolio.lines:
            config_data["Paramètre"].append(f"Ligne: {line.name}")
            account = "PEA" if line.account_type.value == "pea" else "CTO"
            rendement = f"{line.fixed_annual_return*100:.1f}%" if line.fixed_annual_return else "Auto"
            config_data["Valeur"].append(f"{account} | {line.allocation_percent}% | Rend: {rendement}")

        config_df = pd.DataFrame(config_data)
        config_df.to_excel(writer, sheet_name="Configuration", index=False)

    return filepath


def create_summary_report(
    result: SimulationResult,
    fire_projection: FIREProjection = None
) -> str:
    """
    Crée un rapport texte résumé

    Args:
        result: Résultat de simulation
        fire_projection: Projection FIRE

    Returns:
        Rapport formaté en texte
    """
    lines = []
    lines.append("=" * 60)
    lines.append(f"  RAPPORT DE SIMULATION - {result.portfolio.name}")
    lines.append("=" * 60)
    lines.append("")

    # Résumé général
    lines.append("RÉSUMÉ")
    lines.append("-" * 40)
    lines.append(f"Durée: {result.duration_months} mois ({result.duration_months/12:.1f} ans)")
    lines.append(f"Total investi: {result.total_invested:,.2f}€")
    lines.append(f"Valeur finale: {result.final_value:,.2f}€")
    lines.append(f"Plus-value: {result.total_gain:,.2f}€ ({result.total_gain/result.total_invested*100:.1f}%)")
    lines.append(f"Rendement annualisé: {result.annualized_return*100:.2f}%")
    lines.append(f"Frais totaux: {result.total_fees:,.2f}€")
    lines.append(f"Valeur ajustée inflation: {result.inflation_adjusted_final:,.2f}€")
    lines.append("")

    # Répartition PEA/CTO
    lines.append("RÉPARTITION")
    lines.append("-" * 40)
    lines.append(f"PEA: {result.portfolio.pea_value:,.2f}€ (investi: {result.portfolio.pea_invested:,.2f}€)")
    lines.append(f"CTO: {result.portfolio.cto_value:,.2f}€ (investi: {result.portfolio.cto_invested:,.2f}€)")
    lines.append("")

    # Détail par ligne
    lines.append("DÉTAIL PAR LIGNE")
    lines.append("-" * 40)
    for line in result.portfolio.lines:
        pv_pct = line.gain_percent
        lines.append(f"{line.name}: {line.current_value:,.2f}€ (PV: {pv_pct:+.1f}%)")
    lines.append("")

    # Objectif FIRE
    if fire_projection:
        lines.append("OBJECTIF FIRE")
        lines.append("-" * 40)
        lines.append(f"Revenu cible: {fire_projection.target.monthly_income:,.0f}€/mois")
        lines.append(f"Capital requis: {fire_projection.target.required_capital_4_percent:,.0f}€")
        lines.append(f"Progression: {fire_projection.progress_percent:.1f}%")
        lines.append(f"Revenu passif actuel: {fire_projection.monthly_passive_income_now:,.0f}€/mois")

        if fire_projection.is_fire_achieved:
            lines.append("✓ OBJECTIF FIRE ATTEINT!")
        elif fire_projection.years_to_fire:
            lines.append(f"Temps restant: {fire_projection.years_to_fire:.1f} ans")
            lines.append(f"Date estimée: {fire_projection.fire_date.strftime('%B %Y')}")

    lines.append("")
    lines.append("=" * 60)

    return "\n".join(lines)
