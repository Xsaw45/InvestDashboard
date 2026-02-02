"""Interface CLI pour InvestCal - Simulateur de portefeuille Trade Republic"""

from datetime import date
from pathlib import Path
from typing import Optional

import typer
import yaml
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

try:
    import plotext as plt
    PLOTEXT_AVAILABLE = True
except ImportError:
    PLOTEXT_AVAILABLE = False

from .portfolio import Portfolio, InvestmentLine, DCAPhase, AccountType, AssetType
from .simulation import DCASimulator
from .returns import ReturnProvider
from .fire_calculator import FIRECalculator, FIRETarget
from .export import export_to_csv, export_to_excel, create_summary_report
from .taxation import TaxCalculator, TaxRegime

app = typer.Typer(
    name="investcal",
    help="Simulateur de portefeuille Trade Republic (PEA + CTO)",
    add_completion=False
)
console = Console()


def load_portfolio_from_yaml(filepath: Path) -> Portfolio:
    """Charge un portefeuille depuis un fichier YAML"""
    with open(filepath, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    portfolio = Portfolio(
        name=config.get("name", "Mon Portefeuille"),
        start_date=date.fromisoformat(config.get("start_date", date.today().isoformat())),
        inflation_rate=config.get("inflation_rate", 0.02)
    )

    # Ajouter les phases DCA
    for phase in config.get("dca_phases", []):
        portfolio.add_dca_phase(DCAPhase(
            monthly_amount=phase["monthly_amount"],
            duration_months=phase["duration_months"]
        ))

    # Ajouter les lignes
    lines = []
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
        lines.append(line)

    portfolio.lines = lines
    return portfolio


def create_default_portfolio() -> Portfolio:
    """Crée un portefeuille par défaut (exemple de l'utilisateur)"""
    portfolio = Portfolio(
        name="Portefeuille Trade Republic",
        start_date=date.today(),
        inflation_rate=0.02
    )

    # Phases DCA de l'utilisateur
    portfolio.add_dca_phase(DCAPhase(monthly_amount=500, duration_months=13))
    portfolio.add_dca_phase(DCAPhase(monthly_amount=800, duration_months=27))

    # Lignes par défaut
    portfolio.lines = [
        InvestmentLine(
            name="ETF World",
            isin="IE00B4L5Y983",
            account_type=AccountType.PEA,
            asset_type=AssetType.ETF,
            allocation_percent=70,
            fixed_annual_return=0.08
        ),
        InvestmentLine(
            name="ETF Emerging",
            isin="IE00B4L5YC18",
            account_type=AccountType.PEA,
            asset_type=AssetType.ETF,
            allocation_percent=20,
            fixed_annual_return=0.07
        ),
        InvestmentLine(
            name="ETF Obligataire",
            isin="LU1437018838",
            account_type=AccountType.CTO,
            asset_type=AssetType.BOND,
            allocation_percent=10,
            fixed_annual_return=0.03
        ),
    ]

    return portfolio


def display_simulation_results(result, fire_projection=None):
    """Affiche les résultats de simulation avec Rich"""

    # Panel principal
    console.print(Panel.fit(
        f"[bold blue]{result.portfolio.name}[/bold blue]\n"
        f"Simulation de {result.duration_months} mois ({result.duration_months/12:.1f} ans)",
        title="Résultat de Simulation"
    ))

    # Table résumé
    table = Table(title="Résumé Financier")
    table.add_column("Métrique", style="cyan")
    table.add_column("Valeur", justify="right", style="green")

    table.add_row("Total investi", f"{result.total_invested:,.2f}€")
    table.add_row("Valeur finale", f"[bold]{result.final_value:,.2f}€[/bold]")
    table.add_row("Plus-value", f"{result.total_gain:,.2f}€ ({result.total_gain/result.total_invested*100:.1f}%)")
    table.add_row("Rendement annualisé", f"{result.annualized_return*100:.2f}%")
    table.add_row("Frais totaux", f"{result.total_fees:,.2f}€")
    table.add_row("Valeur (ajustée inflation)", f"{result.inflation_adjusted_final:,.2f}€")

    console.print(table)

    # Table PEA/CTO
    table2 = Table(title="Répartition PEA / CTO")
    table2.add_column("Compte", style="cyan")
    table2.add_column("Investi", justify="right")
    table2.add_column("Valeur", justify="right", style="green")
    table2.add_column("Plus-value", justify="right")

    pea_gain = result.portfolio.pea_value - result.portfolio.pea_invested
    cto_gain = result.portfolio.cto_value - result.portfolio.cto_invested

    table2.add_row(
        "PEA",
        f"{result.portfolio.pea_invested:,.2f}€",
        f"{result.portfolio.pea_value:,.2f}€",
        f"{pea_gain:+,.2f}€"
    )
    table2.add_row(
        "CTO",
        f"{result.portfolio.cto_invested:,.2f}€",
        f"{result.portfolio.cto_value:,.2f}€",
        f"{cto_gain:+,.2f}€"
    )

    console.print(table2)

    # Table par ligne
    table3 = Table(title="Détail par Ligne")
    table3.add_column("Ligne", style="cyan")
    table3.add_column("Compte")
    table3.add_column("Investi", justify="right")
    table3.add_column("Valeur", justify="right", style="green")
    table3.add_column("PV %", justify="right")

    for line in result.portfolio.lines:
        account = "[blue]PEA[/blue]" if line.account_type == AccountType.PEA else "[yellow]CTO[/yellow]"
        pv_style = "green" if line.gain_percent >= 0 else "red"
        table3.add_row(
            line.name,
            account,
            f"{line.total_invested:,.2f}€",
            f"{line.current_value:,.2f}€",
            f"[{pv_style}]{line.gain_percent:+.1f}%[/{pv_style}]"
        )

    console.print(table3)

    # Objectif FIRE
    if fire_projection:
        console.print()
        fire_color = "green" if fire_projection.is_fire_achieved else "yellow"
        status = "ATTEINT!" if fire_projection.is_fire_achieved else f"{fire_projection.progress_percent:.1f}%"

        fire_table = Table(title="Objectif FIRE")
        fire_table.add_column("Métrique", style="cyan")
        fire_table.add_column("Valeur", justify="right")

        fire_table.add_row("Revenu mensuel cible", f"{fire_projection.target.monthly_income:,.0f}€")
        fire_table.add_row("Capital requis (4%)", f"{fire_projection.target.required_capital_4_percent:,.0f}€")
        fire_table.add_row("Progression", f"[{fire_color}]{status}[/{fire_color}]")
        fire_table.add_row("Revenu passif actuel", f"{fire_projection.monthly_passive_income_now:,.0f}€/mois")

        if not fire_projection.is_fire_achieved and fire_projection.years_to_fire:
            fire_table.add_row("Temps restant", f"{fire_projection.years_to_fire:.1f} ans")
            fire_table.add_row("Date estimée", fire_projection.fire_date.strftime("%B %Y"))

        console.print(fire_table)


def display_graph(result):
    """Affiche un graphique de l'évolution du portefeuille"""
    if not PLOTEXT_AVAILABLE:
        console.print("[yellow]plotext n'est pas installé. Installez-le pour voir les graphiques: pip install plotext[/yellow]")
        return

    months = [s.month for s in result.snapshots]
    values = [s.total_value for s in result.snapshots]
    invested = [s.total_invested for s in result.snapshots]

    plt.clear_figure()
    plt.plot(months, values, label="Valeur totale")
    plt.plot(months, invested, label="Total investi")
    plt.title("Évolution du portefeuille")
    plt.xlabel("Mois")
    plt.ylabel("Euros")
    plt.theme("dark")
    plt.show()


@app.command()
def simulate(
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Fichier de configuration YAML"),
    duration: Optional[int] = typer.Option(None, "--duration", "-d", help="Durée en mois (écrase la config)"),
    target_income: Optional[float] = typer.Option(None, "--target", "-t", help="Revenu mensuel cible (FIRE)"),
    graph: bool = typer.Option(False, "--graph", "-g", help="Afficher le graphique"),
    export_csv: Optional[Path] = typer.Option(None, "--csv", help="Exporter vers CSV"),
    export_xlsx: Optional[Path] = typer.Option(None, "--excel", "-e", help="Exporter vers Excel"),
    real_data: bool = typer.Option(False, "--real-data", "-r", help="Utiliser les données Yahoo Finance"),
    volatility: bool = typer.Option(False, "--volatility", "-v", help="Inclure la volatilité")
):
    """
    Lance une simulation DCA avec les paramètres spécifiés.
    """
    console.print("[bold]InvestCal - Simulateur de Portefeuille[/bold]\n")

    # Charger le portefeuille
    if config and config.exists():
        console.print(f"Chargement de la configuration: {config}")
        portfolio = load_portfolio_from_yaml(config)
    else:
        console.print("Utilisation du portefeuille par défaut")
        portfolio = create_default_portfolio()

    # Afficher la configuration
    console.print(f"\n[cyan]Portefeuille:[/cyan] {portfolio.name}")
    console.print(f"[cyan]Date de début:[/cyan] {portfolio.start_date}")
    console.print(f"[cyan]Lignes:[/cyan] {len(portfolio.lines)}")

    for phase in portfolio.dca_phases:
        console.print(f"[cyan]Phase DCA:[/cyan] {phase.monthly_amount}€/mois × {phase.duration_months} mois")

    # Créer le simulateur
    return_provider = ReturnProvider(use_real_data=real_data)
    simulator = DCASimulator(
        portfolio=portfolio,
        return_provider=return_provider,
        include_volatility=volatility
    )

    # Lancer la simulation
    console.print("[cyan]Simulation en cours...[/cyan]")
    sim_duration = duration if duration else portfolio.total_dca_months
    result = simulator.simulate(duration_months=sim_duration)
    console.print("[green]Simulation terminee![/green]")

    # Calcul FIRE si demandé
    fire_projection = None
    if target_income:
        fire_calc = FIRECalculator()
        fire_target = fire_calc.calculate_target_from_monthly(target_income)
        fire_projection = fire_calc.project_fire(result, fire_target)

    # Afficher les résultats
    console.print()
    display_simulation_results(result, fire_projection)

    # Graphique
    if graph:
        console.print()
        display_graph(result)

    # Exports
    if export_csv:
        path = export_to_csv(result, export_csv)
        console.print(f"\n[green]Exporté vers CSV:[/green] {path}")

    if export_xlsx:
        path = export_to_excel(result, export_xlsx, fire_projection)
        console.print(f"\n[green]Exporté vers Excel:[/green] {path}")


@app.command()
def fire(
    capital: float = typer.Argument(..., help="Capital actuel"),
    target: float = typer.Option(2000, "--target", "-t", help="Revenu mensuel cible"),
    pea_ratio: float = typer.Option(0.8, "--pea-ratio", "-p", help="Ratio du capital en PEA (0-1)"),
    pea_years: int = typer.Option(5, "--pea-years", "-y", help="Années de détention du PEA")
):
    """
    Calcule les projections FIRE pour un capital donné.
    """
    console.print("[bold]Calculateur FIRE[/bold]\n")

    fire_calc = FIRECalculator()
    tax_calc = TaxCalculator()

    # Objectif
    fire_target = fire_calc.calculate_target_from_monthly(target)

    # Table objectif
    table = Table(title="Objectif FIRE")
    table.add_column("Métrique", style="cyan")
    table.add_column("Valeur", justify="right", style="green")

    table.add_row("Revenu mensuel cible", f"{fire_target.monthly_income:,.0f}€")
    table.add_row("Revenu annuel cible", f"{fire_target.annual_income:,.0f}€")
    table.add_row("Capital requis (4%)", f"{fire_target.required_capital_4_percent:,.0f}€")
    table.add_row("Capital requis (3%)", f"{fire_target.required_capital_3_percent:,.0f}€")

    console.print(table)

    # Situation actuelle
    progress = (capital / fire_target.required_capital_4_percent) * 100
    monthly_income = fire_calc.calculate_monthly_income(capital)

    # Revenus nets
    net_income = fire_calc.calculate_net_monthly_income(
        capital, pea_ratio, pea_years, TaxRegime.PFU
    )

    table2 = Table(title="Situation Actuelle")
    table2.add_column("Métrique", style="cyan")
    table2.add_column("Valeur", justify="right")

    table2.add_row("Capital actuel", f"{capital:,.0f}€")
    table2.add_row("Progression FIRE", f"{progress:.1f}%")
    table2.add_row("Revenu passif brut (4%)", f"{monthly_income:,.0f}€/mois")
    table2.add_row("Revenu passif net", f"[green]{net_income['net_monthly']:,.0f}€/mois[/green]")
    table2.add_row("Taux d'imposition effectif", f"{net_income['effective_tax_rate']*100:.1f}%")

    console.print(table2)

    # Scénarios
    scenarios = fire_calc.analyze_fire_scenarios(capital, pea_ratio, pea_years)

    table3 = Table(title="Scénarios de Retrait")
    table3.add_column("Scénario", style="cyan")
    table3.add_column("Taux", justify="center")
    table3.add_column("Brut/mois", justify="right")
    table3.add_column("Net/mois", justify="right", style="green")

    for name, data in scenarios.items():
        label = name.replace("_", " ").title()
        table3.add_row(
            label,
            f"{data['withdrawal_rate']*100:.0f}%",
            f"{data['gross_monthly']:,.0f}€",
            f"{data['net_monthly']:,.0f}€"
        )

    console.print(table3)


@app.command()
def wizard():
    """
    Assistant interactif pour créer une configuration de portefeuille.
    """
    console.print("[bold]Assistant de Configuration InvestCal[/bold]\n")

    # Nom du portefeuille
    name = typer.prompt("Nom du portefeuille", default="Mon Portefeuille TR")

    # Phases DCA
    console.print("\n[cyan]Configuration des phases DCA[/cyan]")
    phases = []

    while True:
        monthly = typer.prompt("Montant mensuel (€)", type=float)
        duration = typer.prompt("Durée (mois)", type=int)
        phases.append({"monthly_amount": monthly, "duration_months": duration})

        if not typer.confirm("Ajouter une autre phase ?", default=False):
            break

    # Lignes d'investissement
    console.print("\n[cyan]Configuration des lignes d'investissement[/cyan]")
    lines = []

    while True:
        line_name = typer.prompt("Nom de la ligne (ex: ETF World)")
        isin = typer.prompt("ISIN (optionnel)", default="")
        account = typer.prompt("Type de compte (pea/cto)", default="pea")
        allocation = typer.prompt("Allocation (%)", type=float)
        fixed_return = typer.prompt("Rendement annuel fixe (ex: 0.08 pour 8%)", type=float, default=0.08)

        lines.append({
            "name": line_name,
            "isin": isin if isin else None,
            "account_type": account,
            "asset_type": "etf",
            "allocation_percent": allocation,
            "fixed_annual_return": fixed_return
        })

        if not typer.confirm("Ajouter une autre ligne ?", default=False):
            break

    # Vérifier que les allocations totalisent 100%
    total_alloc = sum(l["allocation_percent"] for l in lines)
    if abs(total_alloc - 100) > 0.01:
        console.print(f"[yellow]Attention: les allocations totalisent {total_alloc}% (devrait être 100%)[/yellow]")

    # Objectif FIRE
    target_income = typer.prompt("Revenu mensuel cible FIRE (€)", type=float, default=2000)

    # Générer le YAML
    config = {
        "name": name,
        "start_date": date.today().isoformat(),
        "inflation_rate": 0.02,
        "dca_phases": phases,
        "lines": lines,
        "fire_target": target_income
    }

    # Sauvegarder
    output_path = Path("config") / "my_portfolio.yaml"
    output_path.parent.mkdir(exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False)

    console.print(f"\n[green]Configuration sauvegardée dans {output_path}[/green]")
    console.print(f"\nPour lancer la simulation: python -m src.main simulate -c {output_path}")


@app.command()
def tax(
    pea_gain: float = typer.Option(0, "--pea-gain", help="Plus-value PEA"),
    cto_gain: float = typer.Option(0, "--cto-gain", help="Plus-value CTO"),
    pea_years: int = typer.Option(5, "--pea-years", "-y", help="Années de détention PEA"),
    dividends: float = typer.Option(0, "--dividends", "-d", help="Dividendes CTO")
):
    """
    Calcule l'imposition sur les plus-values.
    """
    console.print("[bold]Calculateur de Fiscalité[/bold]\n")

    tax_calc = TaxCalculator()
    result = tax_calc.calculate_withdrawal_tax(
        pea_gain=pea_gain,
        cto_gain=cto_gain,
        pea_years=pea_years,
        cto_dividends=dividends
    )

    table = Table(title="Détail de l'Imposition")
    table.add_column("Source", style="cyan")
    table.add_column("Brut", justify="right")
    table.add_column("Impôt", justify="right", style="red")
    table.add_column("Net", justify="right", style="green")
    table.add_column("Régime")

    if pea_gain > 0:
        table.add_row(
            "PEA (PV)",
            f"{result['pea']['gross_gain']:,.2f}€",
            f"{result['pea']['tax_amount']:,.2f}€",
            f"{result['pea']['net_gain']:,.2f}€",
            result['pea']['regime']
        )

    if cto_gain > 0:
        table.add_row(
            "CTO (PV)",
            f"{result['cto_capital_gains']['gross_gain']:,.2f}€",
            f"{result['cto_capital_gains']['tax_amount']:,.2f}€",
            f"{result['cto_capital_gains']['net_gain']:,.2f}€",
            result['cto_capital_gains']['regime']
        )

    if dividends > 0:
        table.add_row(
            "CTO (Div)",
            f"{result['cto_dividends']['gross_dividend']:,.2f}€",
            f"{result['cto_dividends']['tax_amount']:,.2f}€",
            f"{result['cto_dividends']['net_dividend']:,.2f}€",
            result['cto_dividends']['regime']
        )

    table.add_row(
        "[bold]TOTAL[/bold]",
        f"[bold]{result['total']['gross']:,.2f}€[/bold]",
        f"[bold red]{result['total']['tax']:,.2f}€[/bold red]",
        f"[bold green]{result['total']['net']:,.2f}€[/bold green]",
        f"Taux effectif: {result['total']['effective_rate']*100:.1f}%"
    )

    console.print(table)


if __name__ == "__main__":
    app()
