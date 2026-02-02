"""Interface graphique InvestCal avec CustomTkinter"""

import sys
from pathlib import Path
from datetime import date
from typing import Optional

import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
import tkinter as tk

import yaml

# Matplotlib pour les graphiques
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

# Import des modules metier
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.portfolio import Portfolio, InvestmentLine, DCAPhase, AccountType, AssetType
from src.simulation import DCASimulator, SimulationResult
from src.fire_calculator import FIRECalculator
from src.returns import ReturnProvider
from src.export import export_to_excel, export_to_csv

# Configuration CustomTkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Couleurs
COLORS = {
    'bg': '#1a1a2e',
    'card': '#16213e',
    'accent': '#e94560',
    'text': '#eaeaea',
    'positive': '#00d26a',
    'negative': '#ff4757',
    'pea': '#00d26a',
    'cto': '#ffd32a',
}


class SummaryCard(ctk.CTkFrame):
    """Carte KPI"""

    def __init__(self, master, title="", value="", subtitle="", **kwargs):
        super().__init__(master, fg_color=COLORS['card'], corner_radius=12, **kwargs)

        self.title_label = ctk.CTkLabel(
            self, text=title.upper(),
            font=ctk.CTkFont(size=11),
            text_color="#888"
        )
        self.title_label.pack(anchor="w", padx=15, pady=(15, 5))

        self.value_label = ctk.CTkLabel(
            self, text=value,
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=COLORS['text']
        )
        self.value_label.pack(anchor="w", padx=15)

        self.subtitle_label = ctk.CTkLabel(
            self, text=subtitle,
            font=ctk.CTkFont(size=11),
            text_color="#888"
        )
        self.subtitle_label.pack(anchor="w", padx=15, pady=(0, 15))

    def set_value(self, value: str, color: str = None):
        self.value_label.configure(text=value)
        if color:
            self.value_label.configure(text_color=color)

    def set_subtitle(self, text: str):
        self.subtitle_label.configure(text=text)


class DashboardFrame(ctk.CTkFrame):
    """Page Dashboard"""

    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._setup_ui()

    def _setup_ui(self):
        # Titre
        title = ctk.CTkLabel(
            self, text="Dashboard",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title.pack(anchor="w", pady=(0, 20))

        # Cartes KPI
        cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        cards_frame.pack(fill="x", pady=(0, 20))

        for i in range(4):
            cards_frame.grid_columnconfigure(i, weight=1)

        self.card_value = SummaryCard(cards_frame, "Valeur Totale", "0 EUR")
        self.card_value.grid(row=0, column=0, padx=(0, 10), sticky="nsew")

        self.card_gain = SummaryCard(cards_frame, "Plus-value", "0 EUR", "(0%)")
        self.card_gain.grid(row=0, column=1, padx=10, sticky="nsew")

        self.card_fire = SummaryCard(cards_frame, "Objectif FIRE", "0%")
        self.card_fire.grid(row=0, column=2, padx=10, sticky="nsew")

        self.card_time = SummaryCard(cards_frame, "Temps Restant", "- ans")
        self.card_time.grid(row=0, column=3, padx=(10, 0), sticky="nsew")

        # Graphiques
        charts_frame = ctk.CTkFrame(self, fg_color="transparent")
        charts_frame.pack(fill="both", expand=True, pady=(0, 20))
        charts_frame.grid_columnconfigure(0, weight=2)
        charts_frame.grid_columnconfigure(1, weight=1)
        charts_frame.grid_rowconfigure(0, weight=1)

        # Graphique evolution
        self.evolution_frame = ctk.CTkFrame(charts_frame, fg_color=COLORS['card'], corner_radius=12)
        self.evolution_frame.grid(row=0, column=0, padx=(0, 10), sticky="nsew")

        self.fig_evolution = Figure(figsize=(6, 3), facecolor=COLORS['card'])
        self.ax_evolution = self.fig_evolution.add_subplot(111)
        self.canvas_evolution = FigureCanvasTkAgg(self.fig_evolution, self.evolution_frame)
        self.canvas_evolution.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)

        # Graphique repartition
        self.pie_frame = ctk.CTkFrame(charts_frame, fg_color=COLORS['card'], corner_radius=12)
        self.pie_frame.grid(row=0, column=1, padx=(10, 0), sticky="nsew")

        self.fig_pie = Figure(figsize=(3, 3), facecolor=COLORS['card'])
        self.ax_pie = self.fig_pie.add_subplot(111)
        self.canvas_pie = FigureCanvasTkAgg(self.fig_pie, self.pie_frame)
        self.canvas_pie.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)

        # Tableau des lignes
        table_frame = ctk.CTkFrame(self, fg_color=COLORS['card'], corner_radius=12)
        table_frame.pack(fill="x", pady=(0, 20))

        table_title = ctk.CTkLabel(
            table_frame, text="Detail par Ligne",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS['accent']
        )
        table_title.pack(anchor="w", padx=15, pady=(15, 10))

        # Treeview pour le tableau
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview",
                        background=COLORS['card'],
                        foreground=COLORS['text'],
                        fieldbackground=COLORS['card'],
                        borderwidth=0)
        style.configure("Treeview.Heading",
                        background=COLORS['bg'],
                        foreground="#888",
                        borderwidth=0)
        style.map("Treeview", background=[("selected", COLORS['accent'])])

        columns = ("ligne", "compte", "investi", "valeur", "pv")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=4)

        self.tree.heading("ligne", text="Ligne")
        self.tree.heading("compte", text="Compte")
        self.tree.heading("investi", text="Investi")
        self.tree.heading("valeur", text="Valeur")
        self.tree.heading("pv", text="PV %")

        self.tree.column("ligne", width=200)
        self.tree.column("compte", width=80, anchor="center")
        self.tree.column("investi", width=120, anchor="e")
        self.tree.column("valeur", width=120, anchor="e")
        self.tree.column("pv", width=80, anchor="e")

        self.tree.pack(fill="x", padx=15, pady=(0, 15))

        # Boutons
        buttons_frame = ctk.CTkFrame(self, fg_color="transparent")
        buttons_frame.pack(fill="x")

        self.btn_simulate = ctk.CTkButton(
            buttons_frame, text="Lancer Simulation",
            fg_color=COLORS['accent'],
            hover_color="#ff6b81",
            command=self._on_simulate
        )
        self.btn_simulate.pack(side="left", padx=(0, 10))

        btn_excel = ctk.CTkButton(
            buttons_frame, text="Exporter Excel",
            fg_color="#0f3460",
            hover_color="#1a4980",
            command=self.app.export_excel
        )
        btn_excel.pack(side="left", padx=10)

        btn_csv = ctk.CTkButton(
            buttons_frame, text="Exporter CSV",
            fg_color="#0f3460",
            hover_color="#1a4980",
            command=self.app.export_csv
        )
        btn_csv.pack(side="left", padx=10)

    def _on_simulate(self):
        self.btn_simulate.configure(state="disabled", text="Simulation...")
        self.update()

        try:
            self.app.run_simulation()
        finally:
            self.btn_simulate.configure(state="normal", text="Lancer Simulation")

    def update_results(self, result: SimulationResult):
        """Met a jour l'affichage"""
        portfolio = result.portfolio

        # Cartes
        self.card_value.set_value(f"{result.final_value:,.0f} EUR")
        self.card_value.set_subtitle(f"Investi: {result.total_invested:,.0f} EUR")

        gain_pct = (result.total_gain / result.total_invested * 100) if result.total_invested > 0 else 0
        color = COLORS['positive'] if result.total_gain >= 0 else COLORS['negative']
        self.card_gain.set_value(f"{result.total_gain:+,.0f} EUR", color)
        self.card_gain.set_subtitle(f"({gain_pct:+.1f}%)")

        # FIRE
        fire_calc = FIRECalculator()
        fire_target = fire_calc.calculate_target_from_monthly(self.app.fire_target)
        fire_projection = fire_calc.project_fire(result, fire_target)

        self.card_fire.set_value(f"{fire_projection.progress_percent:.1f}%")
        self.card_fire.set_subtitle(f"Cible: {fire_target.required_capital_4_percent:,.0f} EUR")

        if fire_projection.is_fire_achieved:
            self.card_time.set_value("ATTEINT!", COLORS['positive'])
        elif fire_projection.years_to_fire:
            self.card_time.set_value(f"{fire_projection.years_to_fire:.1f} ans")
            if fire_projection.fire_date:
                self.card_time.set_subtitle(f"Date: {fire_projection.fire_date.strftime('%m/%Y')}")

        # Graphique evolution
        self._plot_evolution(result)

        # Graphique pie
        self._plot_pie(portfolio)

        # Tableau
        self._update_table(portfolio.lines)

    def _plot_evolution(self, result: SimulationResult):
        self.ax_evolution.clear()
        self.ax_evolution.set_facecolor(COLORS['card'])

        months = [s.month for s in result.snapshots]
        values = [s.total_value for s in result.snapshots]
        invested = [s.total_invested for s in result.snapshots]

        self.ax_evolution.plot(months, values, color=COLORS['accent'], linewidth=2, label='Valeur')
        self.ax_evolution.plot(months, invested, color=COLORS['positive'], linewidth=2, linestyle='--', label='Investi')

        self.ax_evolution.fill_between(months, invested, values,
                                       where=[v >= i for v, i in zip(values, invested)],
                                       alpha=0.2, color=COLORS['positive'])

        self.ax_evolution.set_xlabel('Mois', color=COLORS['text'], fontsize=9)
        self.ax_evolution.set_ylabel('EUR', color=COLORS['text'], fontsize=9)
        self.ax_evolution.tick_params(colors=COLORS['text'], labelsize=8)
        self.ax_evolution.legend(loc='upper left', fontsize=8, facecolor=COLORS['card'],
                                 edgecolor=COLORS['card'], labelcolor=COLORS['text'])
        self.ax_evolution.grid(True, alpha=0.2, color='#444')

        self.fig_evolution.tight_layout()
        self.canvas_evolution.draw()

    def _plot_pie(self, portfolio: Portfolio):
        self.ax_pie.clear()
        self.ax_pie.set_facecolor(COLORS['card'])

        pea = portfolio.pea_value
        cto = portfolio.cto_value

        if pea == 0 and cto == 0:
            self.ax_pie.text(0.5, 0.5, 'Aucune donnee', ha='center', va='center',
                             color=COLORS['text'], fontsize=10)
            self.ax_pie.axis('off')
        else:
            values = []
            labels = []
            colors = []
            if pea > 0:
                values.append(pea)
                labels.append('PEA')
                colors.append(COLORS['pea'])
            if cto > 0:
                values.append(cto)
                labels.append('CTO')
                colors.append(COLORS['cto'])

            wedges, texts, autotexts = self.ax_pie.pie(
                values, labels=labels, colors=colors,
                autopct='%1.1f%%', startangle=90,
                textprops={'color': COLORS['text'], 'fontsize': 9}
            )
            for t in autotexts:
                t.set_color('#1a1a2e')
                t.set_fontweight('bold')

        self.fig_pie.tight_layout()
        self.canvas_pie.draw()

    def _update_table(self, lines):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for line in lines:
            account = "PEA" if line.account_type == AccountType.PEA else "CTO"
            pv = f"{line.gain_percent:+.1f}%"
            self.tree.insert("", "end", values=(
                line.name,
                account,
                f"{line.total_invested:,.0f} EUR",
                f"{line.current_value:,.0f} EUR",
                pv
            ))


class ConfigFrame(ctk.CTkScrollableFrame):
    """Page Configuration"""

    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._setup_ui()
        self._load_from_portfolio()

    def _setup_ui(self):
        # Titre
        title = ctk.CTkLabel(
            self, text="Configuration du Portefeuille",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title.pack(anchor="w", pady=(0, 20))

        # Informations generales
        general_frame = ctk.CTkFrame(self, fg_color=COLORS['card'], corner_radius=12)
        general_frame.pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(general_frame, text="Informations Generales",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=COLORS['accent']).pack(anchor="w", padx=15, pady=(15, 10))

        row1 = ctk.CTkFrame(general_frame, fg_color="transparent")
        row1.pack(fill="x", padx=15, pady=5)

        ctk.CTkLabel(row1, text="Nom:").pack(side="left")
        self.name_entry = ctk.CTkEntry(row1, width=300)
        self.name_entry.pack(side="left", padx=(10, 30))

        ctk.CTkLabel(row1, text="Inflation (%):").pack(side="left")
        self.inflation_entry = ctk.CTkEntry(row1, width=80)
        self.inflation_entry.pack(side="left", padx=(10, 30))

        ctk.CTkLabel(row1, text="Objectif FIRE (EUR/mois):").pack(side="left")
        self.fire_entry = ctk.CTkEntry(row1, width=100)
        self.fire_entry.pack(side="left", padx=(10, 0))

        # Options Yahoo Finance
        row2 = ctk.CTkFrame(general_frame, fg_color="transparent")
        row2.pack(fill="x", padx=15, pady=(10, 15))

        self.use_yahoo_var = ctk.BooleanVar(value=False)
        self.yahoo_checkbox = ctk.CTkCheckBox(
            row2, text="Utiliser donnees Yahoo Finance (rendements reels)",
            variable=self.use_yahoo_var,
            fg_color=COLORS['accent'],
            hover_color="#ff6b81"
        )
        self.yahoo_checkbox.pack(side="left")

        self.yahoo_status_label = ctk.CTkLabel(
            row2, text="", font=ctk.CTkFont(size=11), text_color="#888"
        )
        self.yahoo_status_label.pack(side="left", padx=(20, 0))

        # Phases DCA
        dca_frame = ctk.CTkFrame(self, fg_color=COLORS['card'], corner_radius=12)
        dca_frame.pack(fill="x", pady=(0, 20), padx=15)

        ctk.CTkLabel(dca_frame, text="Phases DCA",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=COLORS['accent']).pack(anchor="w", padx=15, pady=(15, 10))

        self.dca_container = ctk.CTkFrame(dca_frame, fg_color="transparent")
        self.dca_container.pack(fill="x", padx=15)

        self.dca_rows = []

        btn_add_dca = ctk.CTkButton(dca_frame, text="+ Ajouter Phase",
                                    fg_color="#0f3460", hover_color="#1a4980",
                                    command=self._add_dca_row)
        btn_add_dca.pack(anchor="w", padx=15, pady=15)

        # Lignes d'investissement
        lines_frame = ctk.CTkFrame(self, fg_color=COLORS['card'], corner_radius=12)
        lines_frame.pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(lines_frame, text="Lignes d'Investissement",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=COLORS['accent']).pack(anchor="w", padx=15, pady=(15, 10))

        # Header row
        header_frame = ctk.CTkFrame(lines_frame, fg_color="transparent")
        header_frame.pack(fill="x", padx=15)

        header_font = ctk.CTkFont(size=10)
        header_color = "#888"
        ctk.CTkLabel(header_frame, text="Nom", width=140, font=header_font,
                     text_color=header_color).pack(side="left", padx=(0, 5))
        ctk.CTkLabel(header_frame, text="ISIN", width=110, font=header_font,
                     text_color=header_color).pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="Compte", width=65, font=header_font,
                     text_color=header_color).pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="Type", width=65, font=header_font,
                     text_color=header_color).pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="Alloc%", width=50, font=header_font,
                     text_color=header_color).pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="Rend%", width=55, font=header_font,
                     text_color=header_color).pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="Source", width=70, font=header_font,
                     text_color=header_color).pack(side="left", padx=5)

        self.lines_container = ctk.CTkFrame(lines_frame, fg_color="transparent")
        self.lines_container.pack(fill="x", padx=15)

        self.line_rows = []

        # Total allocation
        self.alloc_label = ctk.CTkLabel(lines_frame, text="Total: 0%",
                                        font=ctk.CTkFont(weight="bold"))
        self.alloc_label.pack(anchor="e", padx=15, pady=5)

        # Boutons lignes
        lines_btn_frame = ctk.CTkFrame(lines_frame, fg_color="transparent")
        lines_btn_frame.pack(fill="x", padx=15, pady=15)

        btn_add_line = ctk.CTkButton(lines_btn_frame, text="+ Ajouter Ligne",
                                     fg_color="#0f3460", hover_color="#1a4980",
                                     command=self._add_line_row)
        btn_add_line.pack(side="left")

        self.btn_fetch_returns = ctk.CTkButton(
            lines_btn_frame, text="Recuperer Rendements Yahoo",
            fg_color=COLORS['positive'], hover_color="#00b359",
            command=self._fetch_yahoo_returns
        )
        self.btn_fetch_returns.pack(side="left", padx=(15, 0))

        # Boutons
        buttons_frame = ctk.CTkFrame(self, fg_color="transparent")
        buttons_frame.pack(fill="x", pady=20)

        btn_save = ctk.CTkButton(buttons_frame, text="Sauvegarder",
                                 fg_color=COLORS['accent'], hover_color="#ff6b81",
                                 command=self._save_config)
        btn_save.pack(side="left", padx=(0, 10))

        btn_load = ctk.CTkButton(buttons_frame, text="Charger Config",
                                 fg_color="#0f3460", hover_color="#1a4980",
                                 command=self._load_config)
        btn_load.pack(side="left", padx=10)

        btn_apply = ctk.CTkButton(buttons_frame, text="Appliquer",
                                  fg_color=COLORS['accent'], hover_color="#ff6b81",
                                  command=self._apply_changes)
        btn_apply.pack(side="right")

    def _add_dca_row(self, amount=500, duration=12, unit="mois"):
        row_frame = ctk.CTkFrame(self.dca_container, fg_color="transparent")
        row_frame.pack(fill="x", pady=2)

        ctk.CTkLabel(row_frame, text="Montant:").pack(side="left")
        amount_entry = ctk.CTkEntry(row_frame, width=100)
        amount_entry.insert(0, str(int(amount)))
        amount_entry.pack(side="left", padx=(5, 15))

        ctk.CTkLabel(row_frame, text="EUR/mois  Duree:").pack(side="left")
        duration_entry = ctk.CTkEntry(row_frame, width=60)
        # Afficher la valeur convertie selon l'unite
        display_val = duration if unit == "mois" else duration // 12
        duration_entry.insert(0, str(int(display_val)))
        duration_entry.pack(side="left", padx=(5, 5))

        # ComboBox pour choisir mois ou annees
        unit_combo = ctk.CTkComboBox(row_frame, values=["mois", "annees"], width=80)
        unit_combo.set(unit)
        unit_combo.pack(side="left", padx=(0, 15))

        btn_remove = ctk.CTkButton(row_frame, text="X", width=30, fg_color="#ff4757",
                                   command=lambda: self._remove_dca_row(row_frame))
        btn_remove.pack(side="right")

        self.dca_rows.append((row_frame, amount_entry, duration_entry, unit_combo))

    def _remove_dca_row(self, row_frame):
        for i, (frame, _, _, _) in enumerate(self.dca_rows):
            if frame == row_frame:
                self.dca_rows.pop(i)
                frame.destroy()
                break

    def _add_line_row(self, name="Nouvelle Ligne", isin="", account="pea",
                      asset="etf", alloc=0, ret=8.0, source="fixe"):
        row_frame = ctk.CTkFrame(self.lines_container, fg_color="transparent")
        row_frame.pack(fill="x", pady=2)

        name_entry = ctk.CTkEntry(row_frame, width=140, placeholder_text="Nom")
        name_entry.insert(0, name)
        name_entry.pack(side="left", padx=(0, 5))

        isin_entry = ctk.CTkEntry(row_frame, width=110, placeholder_text="ISIN")
        isin_entry.insert(0, isin)
        isin_entry.pack(side="left", padx=5)

        account_combo = ctk.CTkComboBox(row_frame, values=["pea", "cto"], width=65)
        account_combo.set(account)
        account_combo.pack(side="left", padx=5)

        type_combo = ctk.CTkComboBox(row_frame, values=["etf", "stock", "bond"], width=65)
        type_combo.set(asset)
        type_combo.pack(side="left", padx=5)

        alloc_entry = ctk.CTkEntry(row_frame, width=50, placeholder_text="%")
        alloc_entry.insert(0, str(alloc))
        alloc_entry.pack(side="left", padx=5)
        alloc_entry.bind("<KeyRelease>", lambda e: self._update_alloc_total())

        ret_entry = ctk.CTkEntry(row_frame, width=55, placeholder_text="Rend%")
        ret_entry.insert(0, str(ret))
        ret_entry.pack(side="left", padx=5)

        # Label indicateur source (fixe ou Yahoo)
        source_color = COLORS['positive'] if "yahoo" in source.lower() else "#888"
        source_label = ctk.CTkLabel(row_frame, text=source, width=70,
                                    font=ctk.CTkFont(size=10),
                                    text_color=source_color)
        source_label.pack(side="left", padx=5)

        btn_remove = ctk.CTkButton(row_frame, text="X", width=30, fg_color="#ff4757",
                                   command=lambda: self._remove_line_row(row_frame))
        btn_remove.pack(side="right")

        self.line_rows.append((row_frame, name_entry, isin_entry, account_combo,
                               type_combo, alloc_entry, ret_entry, source_label))
        self._update_alloc_total()

    def _remove_line_row(self, row_frame):
        for i, row in enumerate(self.line_rows):
            if row[0] == row_frame:
                self.line_rows.pop(i)
                row_frame.destroy()
                break
        self._update_alloc_total()

    def _update_alloc_total(self):
        total = 0
        for row in self.line_rows:
            try:
                total += float(row[5].get() or 0)
            except ValueError:
                pass

        color = COLORS['positive'] if abs(total - 100) < 0.1 else COLORS['negative']
        self.alloc_label.configure(text=f"Total: {total:.1f}%", text_color=color)

    def _fetch_yahoo_returns(self):
        """Recupere les rendements reels depuis Yahoo Finance pour chaque ligne avec ISIN"""
        from src.returns import ReturnProvider, ISIN_TO_TICKER, YFINANCE_AVAILABLE

        if not YFINANCE_AVAILABLE:
            messagebox.showerror("yfinance non disponible",
                                 "La bibliotheque yfinance n'est pas installee.\n"
                                 "Executez: pip install yfinance")
            return

        self.btn_fetch_returns.configure(state="disabled", text="Chargement...")
        self.update()

        provider = ReturnProvider(use_real_data=True, lookback_years=10)
        fetched_count = 0
        not_found = []

        for row in self.line_rows:
            # row = (frame, name_entry, isin_entry, account_combo, type_combo, alloc_entry, ret_entry, source_label)
            isin = row[2].get().strip()
            name = row[1].get()

            if isin:
                ticker = ISIN_TO_TICKER.get(isin)
                if ticker:
                    return_data = provider.get_return(isin=isin)

                    if return_data.source == "yfinance":
                        # Mettre a jour le champ rendement
                        ret_entry = row[6]
                        ret_entry.delete(0, "end")
                        ret_entry.insert(0, f"{return_data.annual_return * 100:.2f}")

                        # Mettre a jour le label source si present
                        if len(row) > 7 and row[7]:
                            row[7].configure(
                                text=f"Yahoo ({return_data.period_years}a)",
                                text_color=COLORS['positive']
                            )
                        fetched_count += 1
                    else:
                        not_found.append(f"{name} ({isin})")
                else:
                    not_found.append(f"{name} ({isin}) - ISIN inconnu")

        self.btn_fetch_returns.configure(state="normal", text="Recuperer Rendements Yahoo")

        # Message de resultat
        msg = f"{fetched_count} rendement(s) recupere(s) depuis Yahoo Finance."
        if not_found:
            msg += f"\n\nNon trouves ({len(not_found)}):\n" + "\n".join(not_found[:5])
            if len(not_found) > 5:
                msg += f"\n... et {len(not_found) - 5} autres"

        self.yahoo_status_label.configure(
            text=f"{fetched_count} ligne(s) mise(s) a jour",
            text_color=COLORS['positive'] if fetched_count > 0 else COLORS['negative']
        )

        if fetched_count > 0:
            messagebox.showinfo("Rendements recuperes", msg)
        else:
            messagebox.showwarning("Aucun rendement", msg)

    def _load_from_portfolio(self):
        portfolio = self.app.portfolio

        self.name_entry.delete(0, "end")
        self.name_entry.insert(0, portfolio.name)

        self.inflation_entry.delete(0, "end")
        self.inflation_entry.insert(0, str(portfolio.inflation_rate * 100))

        self.fire_entry.delete(0, "end")
        self.fire_entry.insert(0, str(int(self.app.fire_target)))

        # Clear existing rows
        for row in self.dca_rows:
            row[0].destroy()
        self.dca_rows.clear()

        for row in self.line_rows:
            row[0].destroy()
        self.line_rows.clear()

        # Add phases
        for phase in portfolio.dca_phases:
            # Si divisible par 12 et >= 12, afficher en annees
            if phase.duration_months >= 12 and phase.duration_months % 12 == 0:
                self._add_dca_row(phase.monthly_amount, phase.duration_months, "annees")
            else:
                self._add_dca_row(phase.monthly_amount, phase.duration_months, "mois")

        # Add lines
        for line in portfolio.lines:
            self._add_line_row(
                line.name,
                line.isin or "",
                line.account_type.value,
                line.asset_type.value,
                line.allocation_percent,
                (line.fixed_annual_return or 0.08) * 100,
                "fixe"
            )

    def _apply_changes(self):
        # Validate allocation
        total = 0
        for row in self.line_rows:
            try:
                total += float(row[5].get() or 0)
            except ValueError:
                pass

        if abs(total - 100) > 0.1:
            messagebox.showwarning("Allocation invalide",
                                   f"Les allocations doivent totaliser 100%.\nActuellement: {total:.1f}%")
            return

        # Build portfolio
        try:
            portfolio = Portfolio(
                name=self.name_entry.get(),
                start_date=date.today(),
                inflation_rate=float(self.inflation_entry.get() or 2) / 100
            )

            for row in self.dca_rows:
                amount = float(row[1].get() or 0)
                duration = int(row[2].get() or 1)
                unit = row[3].get()  # "mois" ou "annees"

                # Convertir en mois si l'unite est "annees"
                if unit == "annees":
                    duration = duration * 12

                portfolio.dca_phases.append(DCAPhase(
                    monthly_amount=amount,
                    duration_months=duration
                ))

            for row in self.line_rows:
                line = InvestmentLine(
                    name=row[1].get(),
                    isin=row[2].get() or None,
                    account_type=AccountType(row[3].get()),
                    asset_type=AssetType(row[4].get()),
                    allocation_percent=float(row[5].get() or 0),
                    fixed_annual_return=float(row[6].get() or 8) / 100
                )
                portfolio.lines.append(line)

            self.app.portfolio = portfolio
            self.app.fire_target = float(self.fire_entry.get() or 2000)
            self.app.simulation_result = None

            messagebox.showinfo("Configuration appliquee",
                                "Les modifications ont ete appliquees.\nLancez une nouvelle simulation.")

        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {str(e)}")

    def _save_config(self):
        self._apply_changes()

        filepath = filedialog.asksaveasfilename(
            defaultextension=".yaml",
            filetypes=[("YAML Files", "*.yaml *.yml")]
        )

        if filepath:
            self.app.save_config(filepath)

    def _load_config(self):
        filepath = filedialog.askopenfilename(
            filetypes=[("YAML Files", "*.yaml *.yml")]
        )

        if filepath:
            if self.app.load_config(filepath):
                self._load_from_portfolio()


class InvestCalApp(ctk.CTk):
    """Application principale"""

    def __init__(self):
        super().__init__()

        self.title("InvestCal - Simulateur Trade Republic")
        self.geometry("1400x900")
        self.minsize(1200, 700)

        # Donnees
        self.portfolio = self._create_default_portfolio()
        self.simulation_result: Optional[SimulationResult] = None
        self.fire_target = 2000.0

        self._setup_ui()

    def _create_default_portfolio(self) -> Portfolio:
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
        # Sidebar
        sidebar = ctk.CTkFrame(self, width=200, fg_color=COLORS['card'], corner_radius=0)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Logo
        logo = ctk.CTkLabel(sidebar, text="InvestCal",
                            font=ctk.CTkFont(size=24, weight="bold"),
                            text_color=COLORS['accent'])
        logo.pack(pady=(30, 40))

        # Navigation
        self.btn_dashboard = ctk.CTkButton(
            sidebar, text="Dashboard", width=160,
            fg_color=COLORS['accent'], hover_color="#ff6b81",
            command=lambda: self._show_page("dashboard")
        )
        self.btn_dashboard.pack(pady=5)

        self.btn_config = ctk.CTkButton(
            sidebar, text="Configuration", width=160,
            fg_color="transparent", hover_color="#0f3460",
            command=lambda: self._show_page("config")
        )
        self.btn_config.pack(pady=5)

        # Version
        version = ctk.CTkLabel(sidebar, text="v1.0.0", text_color="#666")
        version.pack(side="bottom", pady=20)

        # Content area
        self.content = ctk.CTkFrame(self, fg_color=COLORS['bg'])
        self.content.pack(side="right", fill="both", expand=True, padx=20, pady=20)

        # Pages
        self.dashboard = DashboardFrame(self.content, self)
        self.config_page = ConfigFrame(self.content, self)

        self.current_page = None
        self._show_page("dashboard")

    def _show_page(self, page: str):
        if self.current_page:
            self.current_page.pack_forget()

        if page == "dashboard":
            self.dashboard.pack(fill="both", expand=True)
            self.current_page = self.dashboard
            self.btn_dashboard.configure(fg_color=COLORS['accent'])
            self.btn_config.configure(fg_color="transparent")
        else:
            self.config_page.pack(fill="both", expand=True)
            self.current_page = self.config_page
            self.btn_config.configure(fg_color=COLORS['accent'])
            self.btn_dashboard.configure(fg_color="transparent")

    def run_simulation(self):
        try:
            # Utiliser Yahoo Finance si option activee dans config
            use_real_data = self.config_page.use_yahoo_var.get()

            return_provider = ReturnProvider(
                use_real_data=use_real_data,
                lookback_years=10
            )
            simulator = DCASimulator(
                portfolio=self.portfolio,
                return_provider=return_provider,
                include_volatility=False
            )

            duration = self.portfolio.total_dca_months
            self.simulation_result = simulator.simulate(duration_months=duration)
            self.dashboard.update_results(self.simulation_result)

            # Indiquer la source utilisee
            source_text = "Yahoo Finance" if use_real_data else "Rendements fixes"
            self.config_page.yahoo_status_label.configure(
                text=f"Simulation: {source_text}",
                text_color=COLORS['positive'] if use_real_data else "#888"
            )

            return True

        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur de simulation:\n{str(e)}")
            return False

    def export_excel(self):
        if not self.simulation_result:
            messagebox.showwarning("Aucune simulation",
                                   "Lancez d'abord une simulation.")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel Files", "*.xlsx")]
        )

        if filepath:
            try:
                fire_calc = FIRECalculator()
                fire_target = fire_calc.calculate_target_from_monthly(self.fire_target)
                fire_projection = fire_calc.project_fire(self.simulation_result, fire_target)

                export_to_excel(self.simulation_result, filepath, fire_projection)
                messagebox.showinfo("Export reussi", f"Fichier exporte:\n{filepath}")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur d'export:\n{str(e)}")

    def export_csv(self):
        if not self.simulation_result:
            messagebox.showwarning("Aucune simulation",
                                   "Lancez d'abord une simulation.")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")]
        )

        if filepath:
            try:
                export_to_csv(self.simulation_result, filepath)
                messagebox.showinfo("Export reussi", f"Fichier exporte:\n{filepath}")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur d'export:\n{str(e)}")

    def load_config(self, filepath: str) -> bool:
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
            messagebox.showerror("Erreur", f"Erreur de chargement:\n{str(e)}")
            return False

    def save_config(self, filepath: str) -> bool:
        try:
            config = {
                "name": self.portfolio.name,
                "start_date": self.portfolio.start_date.isoformat(),
                "inflation_rate": self.portfolio.inflation_rate,
                "dca_phases": [
                    {"monthly_amount": p.monthly_amount, "duration_months": p.duration_months}
                    for p in self.portfolio.dca_phases
                ],
                "lines": [
                    {
                        "name": l.name,
                        "isin": l.isin,
                        "account_type": l.account_type.value,
                        "asset_type": l.asset_type.value,
                        "allocation_percent": l.allocation_percent,
                        "fixed_annual_return": l.fixed_annual_return,
                    }
                    for l in self.portfolio.lines
                ],
                "fire_target": self.fire_target
            }

            with open(filepath, "w", encoding="utf-8") as f:
                yaml.dump(config, f, allow_unicode=True, default_flow_style=False)

            messagebox.showinfo("Sauvegarde reussie", f"Configuration sauvegardee:\n{filepath}")
            return True

        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur de sauvegarde:\n{str(e)}")
            return False


def main():
    app = InvestCalApp()
    app.mainloop()


if __name__ == "__main__":
    main()
