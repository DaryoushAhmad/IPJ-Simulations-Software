"""
Modul: BerichtExport.py
Autor: Gemini (KI-generiertes Modul, erstellt für das Projekt IPJ-Simulations-Software)
Beschreibung:
    Kapselt die vollständige Erstellung und den Download eines eigenständigen,
    interaktiven HTML-Simulationsberichts (inkl. PDF-Drucklayout) mit allen
    Kennzahlen, Szenarioparametern, Kostentabellen und Plotly-Diagrammen.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from html import escape
import re
from typing import Any, Callable, Mapping

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from BerechnungsFunktionen import (
    dunkelflauten_graph,
    erzeugung_verbrauch_vergleich,
    hellbriesen_graph,
    plot_abregelung_jahre,
    plot_fehlmenge_deckung,
    plot_gesamtbruttoverbrauch,
    plot_gesamterzeugung,
    plot_installierte_leistung,
    plot_speicher_fuellstaende,
    plot_verbrauch_referenz,
    simuliere_ee_erzeugung,
    vergleich_fehlmenge_ueberschuss,
    verhaeltnis_erzeugung_verbrauch,
)

__author__ = "Gemini (AI Assistant)"
__generated_by__ = "Gemini"


COST_TECHNOLOGY_REGISTRY: tuple[tuple[str, str, str], ...] = (
    ("Photovoltaik", "df_pv_kosten", "variante_pv"),
    ("Wind Offshore", "df_offshore_kosten", "variante_offshore"),
    ("Wind Onshore", "df_onshore_kosten", "variante_onshore"),
    ("Biomasse", "df_biomasse_kosten", "variante_biomasse"),
    ("Wasserkraft", "df_wasserkraft_kosten", "variante_wasserkraft"),
    ("Batteriespeicher", "df_batteriespeicher_kosten", "variante_batterie"),
    ("Langzeitspeicher (GuD-H2)", "df_gud_h2_kosten", "variante_gud_h2"),
    ("Reservekraftwerke", "df_reservekraftwerk_kosten", "variante_reservekraftwerk"),
)


@dataclass(frozen=True)
class YearKPIs:
    """Aggregierte Systemkennzahlen für ein einzelnes Simulationsjahr."""

    jahr: int
    verbrauch_twh: float
    ee_erzeugung_twh: float
    ee_anteil_prozent: float
    deckungsgrad_prozent: float
    ungedeckt_twh: float
    reserve_twh: float
    co2_mio_t: float
    abregelung_twh: float
    restlast_mittel_gw: float
    restlast_max_gw: float
    vorladen_h2_twh: float
    vorladen_reserve_twh: float


@dataclass(frozen=True)
class ReportSectionFigure:
    """Container für ein einzelnes Berichtsdiagramm inkl. Metadaten."""

    title: str
    caption: str
    figure: go.Figure | None = None
    error_message: str | None = None


class SimulationReportBuilder:
    """
    Erzeugt aus dem Streamlit-Session-State einen geschlossenen HTML-Bericht.
    Plotly.js wird exakt einmal eingebettet, sodass der Bericht vollständig
    offline im Browser funktioniert und sauber als PDF gedruckt werden kann.
    """

    def __init__(self, state: Mapping[str, Any], focus_year: int) -> None:
        self._state = state
        self._simulations: dict[int, pd.DataFrame] = state["df_simulationen"]
        if focus_year not in self._simulations:
            raise KeyError(f"Jahr {focus_year} ist nicht in den Simulationsergebnissen enthalten.")
        self._focus_year = focus_year
        self._target_year: int = int(state.get("ziel_jahr", max(self._simulations.keys())))
        self._scenario: dict[str, Any] = dict(state.get("letztes_szenario", {}))
        self._created_at = datetime.now().strftime("%d.%m.%Y %H:%M")

    # ------------------------------------------------------------------
    # Öffentliche Schnittstelle
    # ------------------------------------------------------------------

    def build_html(self) -> str:
        """Kompiliert alle Berichtssektionen zu einem einzelnen HTML-Dokument."""
        df_focus = self._simulations[self._focus_year]
        focus_kpis = self._compute_year_kpis(self._focus_year, df_focus)
        multi_year_df = self._build_multi_year_overview()
        cost_summary_df = self._build_cost_summary(self._focus_year)
        figures = self._collect_all_figures(df_focus)

        scenario_name = str(self._scenario.get("name") or "Unbenanntes Szenario").strip()
        scenario_desc = str(self._scenario.get("beschreibung") or "Keine Beschreibung hinterlegt.").strip()
        seed_info = str(self._scenario.get("seed") or "unbekannt")
        ref_year = str(self._state.get("letztes_verbrauchsReferenzJahr") or "unbekannt")

        sections_html = [
            self._render_header(scenario_name, scenario_desc, seed_info, ref_year),
            self._render_kpi_section(focus_kpis),
            self._render_multi_year_section(multi_year_df),
            self._render_cost_section(cost_summary_df),
            self._render_parameters_section(),
            self._render_figures_section(figures),
            self._render_footer(),
        ]
        return self._wrap_document(title=f"Simulationsbericht – {scenario_name} ({self._focus_year})", body="".join(sections_html))

    def suggested_filename(self) -> str:
        """Erzeugt einen dateisystemtauglichen Dateinamen für den Export."""
        raw_name = str(self._scenario.get("name") or "simulationsbericht").strip()
        slug = re.sub(r"[^A-Za-z0-9_\-]+", "_", raw_name).strip("_") or "simulationsbericht"
        return f"{slug}_{self._focus_year}_bericht.html"

    # ------------------------------------------------------------------
    # Datenaggregation
    # ------------------------------------------------------------------

    @staticmethod
    def _compute_year_kpis(jahr: int, df: pd.DataFrame) -> YearKPIs:
        verbrauch_twh = float(df["Verbrauch [MWh]"].sum()) / 1_000_000.0
        ungedeckt_twh = float(df["Ungedeckte Last [MWh]"].sum()) / 1_000_000.0

        ee_cols = ("PV [MWh]", "Wind Onshore [MWh]", "Wind Offshore [MWh]", "Biomasse [MWh]", "Wasserkraft [MWh]")
        ee_erzeugung_twh = sum(float(df[col].sum()) for col in ee_cols if col in df.columns) / 1_000_000.0

        deckungsgrad = (1.0 - ungedeckt_twh / verbrauch_twh) * 100.0 if verbrauch_twh > 0 else 0.0
        ee_anteil = (ee_erzeugung_twh / verbrauch_twh) * 100.0 if verbrauch_twh > 0 else 0.0

        reserve_twh = float(df["Reservekraftwerke [MWh]"].sum()) / 1_000_000.0
        co2_mio_t = float(df["CO2 Emissionen [t]"].sum()) / 1_000_000.0
        abregelung_twh = float(df["Abregelung [MWh]"].sum()) / 1_000_000.0
        restlast_mittel = float(df["Restlast [GW]"].mean()) if "Restlast [GW]" in df.columns else 0.0
        restlast_max = float(df["Restlast [GW]"].max()) if "Restlast [GW]" in df.columns else 0.0

        vorladen_h2 = (
            float(df["Vorladen Batterie (H2) [MWh]"].sum()) / 1_000_000.0
            if "Vorladen Batterie (H2) [MWh]" in df.columns
            else 0.0
        )
        vorladen_res = (
            float(df["Vorladen Batterie (Reserve) [MWh]"].sum()) / 1_000_000.0
            if "Vorladen Batterie (Reserve) [MWh]" in df.columns
            else 0.0
        )

        return YearKPIs(
            jahr=jahr,
            verbrauch_twh=verbrauch_twh,
            ee_erzeugung_twh=ee_erzeugung_twh,
            ee_anteil_prozent=ee_anteil,
            deckungsgrad_prozent=deckungsgrad,
            ungedeckt_twh=ungedeckt_twh,
            reserve_twh=reserve_twh,
            co2_mio_t=co2_mio_t,
            abregelung_twh=abregelung_twh,
            restlast_mittel_gw=restlast_mittel,
            restlast_max_gw=restlast_max,
            vorladen_h2_twh=vorladen_h2,
            vorladen_reserve_twh=vorladen_res,
        )

    def _build_multi_year_overview(self) -> pd.DataFrame:
        rows: list[dict[str, Any]] = []
        for year in sorted(self._simulations.keys()):
            kpi = self._compute_year_kpis(year, self._simulations[year])
            rows.append(
                {
                    "Jahr": kpi.jahr,
                    "Verbrauch [TWh]": kpi.verbrauch_twh,
                    "EE-Erzeugung [TWh]": kpi.ee_erzeugung_twh,
                    "EE-Anteil [%]": kpi.ee_anteil_prozent,
                    "Deckungsgrad [%]": kpi.deckungsgrad_prozent,
                    "Ungedeckt [TWh]": kpi.ungedeckt_twh,
                    "Reserve Gas [TWh]": kpi.reserve_twh,
                    "CO2 [Mio. t]": kpi.co2_mio_t,
                    "Abregelung [TWh]": kpi.abregelung_twh,
                    "Vorladen H2 [TWh]": kpi.vorladen_h2_twh,
                    "Vorladen Reserve [TWh]": kpi.vorladen_reserve_twh,
                }
            )
        return pd.DataFrame(rows)

    def _build_cost_summary(self, year: int) -> pd.DataFrame:
        rows: list[dict[str, Any]] = []
        for label, state_key, variant_key in COST_TECHNOLOGY_REGISTRY:
            df_cost = self._state.get(state_key)
            if not isinstance(df_cost, pd.DataFrame) or df_cost.empty:
                continue
            match = df_cost[df_cost["Jahr"] == year]
            if match.empty:
                continue
            row = match.iloc[0]
            rows.append(
                {
                    "Technologie": label,
                    "Kostenszenario": self._state.get(variant_key, "niedrig"),
                    "CAPEX spez. [EUR/kW]": float(row["CAPEX spez. [EUR/kW]"]),
                    "CAPEX gesamt [Mio. EUR]": float(row["CAPEX gesamt [Mio. EUR]"]),
                    "OPEX gesamt/a [Mio. EUR]": float(row["OPEX gesamt/a [Mio. EUR]"]),
                    "LCOE [ct/kWh]": float(row["LCOE [ct/kWh]"]),
                }
            )

        if not rows:
            return pd.DataFrame()

        df_summary = pd.DataFrame(rows)
        total_row = pd.DataFrame(
            [
                {
                    "Technologie": "Summe",
                    "Kostenszenario": "–",
                    "CAPEX spez. [EUR/kW]": float("nan"),
                    "CAPEX gesamt [Mio. EUR]": df_summary["CAPEX gesamt [Mio. EUR]"].sum(),
                    "OPEX gesamt/a [Mio. EUR]": df_summary["OPEX gesamt/a [Mio. EUR]"].sum(),
                    "LCOE [ct/kWh]": float("nan"),
                }
            ]
        )
        return pd.concat([df_summary, total_row], ignore_index=True)

    # ------------------------------------------------------------------
    # Diagramm-Sammlung
    # ------------------------------------------------------------------

    @staticmethod
    def _safe_figure(
        title: str,
        caption: str,
        builder: Callable[[], go.Figure],
    ) -> ReportSectionFigure:
        try:
            fig = builder()
            fig.update_layout(autosize=True)
            return ReportSectionFigure(title=title, caption=caption, figure=fig)
        except Exception as exc:  # pragma: no cover - Schutz gegen Plot-Abbrüche
            return ReportSectionFigure(title=title, caption=caption, error_message=str(exc))

    def _collect_all_figures(self, df_focus: pd.DataFrame) -> list[ReportSectionFigure]:
        figures: list[ReportSectionFigure] = []

        # 1. Mehrjahres-Entwicklungen
        if isinstance(self._state.get("df_leistungen"), pd.DataFrame):
            figures.append(
                self._safe_figure(
                    "Entwicklung der installierten Leistung",
                    f"Ausbaupfad 2027 bis {self._target_year}.",
                    lambda: plot_installierte_leistung(self._state["df_leistungen"], self._target_year),
                )
            )
        if isinstance(self._state.get("df_verbrauch"), pd.DataFrame):
            figures.append(
                self._safe_figure(
                    "Entwicklung des Gesamtbruttoverbrauchs",
                    f"Verbrauchsentwicklung bis {self._target_year}.",
                    lambda: plot_gesamtbruttoverbrauch(self._state["df_verbrauch"], self._target_year),
                )
            )
        if isinstance(self._state.get("df_gesamterzeugung"), pd.DataFrame):
            figures.append(
                self._safe_figure(
                    "Entwicklung der Gesamterzeugung",
                    "Gesamterzeugung aus PV, Wind On-/Offshore, Biomasse und Wasserkraft [TWh].",
                    lambda: plot_gesamterzeugung(self._state["df_gesamterzeugung"], self._target_year),
                )
            )
        if isinstance(self._state.get("df_abregelung"), pd.DataFrame):
            figures.append(
                self._safe_figure(
                    "Abregelung / Export pro simuliertes Jahr",
                    "Nicht speicherbare EE-Überschüsse im Zeitverlauf.",
                    lambda: plot_abregelung_jahre(self._state["df_abregelung"], self._target_year),
                )
            )

        # 2. Detaildiagramme für das ausgewählte Fokusjahr
        yr = self._focus_year
        figures.extend(
            [
                self._safe_figure(
                    f"Dunkelflauten und PV-/Wind-Erzeugung ({yr})",
                    "Markierte Dunkelflauten-Viertelstunden inkl. angepasster Erzeugung.",
                    lambda: dunkelflauten_graph(df_focus),
                ),
                self._safe_figure(
                    f"Simulation der Erzeugungen ({yr})",
                    "Zeitlicher Verlauf der einzelnen Erzeugungstechnologien [MWh].",
                    lambda: simuliere_ee_erzeugung(df_focus),
                ),
                self._safe_figure(
                    f"Vergleich Erzeugung und Verbrauch ({yr})",
                    "Gegenüberstellung von EE-Erzeugung und Strombedarf.",
                    lambda: erzeugung_verbrauch_vergleich(df_focus),
                ),
                self._safe_figure(
                    f"Vergleich Fehlmenge und Überschuss ({yr})",
                    "Bilanzierung der Defizit- und Überschussphasen.",
                    lambda: vergleich_fehlmenge_ueberschuss(df_focus),
                ),
                self._safe_figure(
                    f"Erzeuger-Verbraucher-Verhältnis ({yr})",
                    "Verlauf des Deckungsverhältnisses über das Jahr.",
                    lambda: verhaeltnis_erzeugung_verbrauch(df_focus),
                ),
                self._safe_figure(
                    f"Verbrauch: Referenzjahr vs. Auswahljahr ({yr})",
                    "Skaliertes Verbrauchsprofil inklusive Wärmepumpen und Elektromobilität.",
                    lambda: plot_verbrauch_referenz(df_focus),
                ),
                self._safe_figure(
                    f"Speicherfüllstände ({yr})",
                    "Verlauf von Kurzzeitspeicher, Pumpspeicher und H2-Langzeitspeicher.",
                    lambda: plot_speicher_fuellstaende(df_focus),
                ),
                self._safe_figure(
                    f"Deckung der Fehlmenge ({yr})",
                    "Beiträge von Speichern, Reservekraftwerken und ggf. ungedeckter Last.",
                    lambda: plot_fehlmenge_deckung(df_focus),
                ),
            ]
        )

        # Hellbrisen nur einfügen, wenn die Spalten vorhanden sind
        erzeuger = ["PV", "Onshore", "Offshore"]
        if all(f"Hellbrise {e}" in df_focus.columns for e in erzeuger):
            figures.insert(
                5,
                self._safe_figure(
                    f"Hellbriesen und Erzeuger-Peaks ({yr})",
                    "Erzeugungsmaxima während simulierter Hellbrisen-Ereignisse.",
                    lambda: hellbriesen_graph(df_focus, erzeuger),
                ),
            )

        return figures

    # ------------------------------------------------------------------
    # HTML-Rendering
    # ------------------------------------------------------------------

    def _render_header(self, name: str, desc: str, seed: str, ref_year: str) -> str:
        return f"""
        <header class="report-header">
            <div class="header-top">
                <div>
                    <span class="badge">IPJ-Simulations-Software · Auswertungsbericht</span>
                    <h1>{escape(name)}</h1>
                    <p class="subtitle">{escape(desc)}</p>
                </div>
                <div class="header-actions no-print">
                    <button class="print-btn" onclick="window.print()">Als PDF drucken / speichern</button>
                </div>
            </div>
            <div class="meta-bar">
                <span><strong>Auswertungsjahr:</strong> {self._focus_year}</span>
                <span><strong>Zieljahr:</strong> {self._target_year}</span>
                <span><strong>Master-Seed:</strong> {escape(seed)}</span>
                <span><strong>Verbrauchsreferenz:</strong> {escape(ref_year)}</span>
                <span><strong>Erstellt am:</strong> {escape(self._created_at)}</span>
            </div>
        </header>
        """

    def _render_kpi_section(self, kpi: YearKPIs) -> str:
        cards = [
            ("EE-Anteil Erzeugung", f"{kpi.ee_anteil_prozent:.2f} %"),
            ("Deckungsgrad Verbrauch", f"{kpi.deckungsgrad_prozent:.2f} %"),
            ("Gesamtverbrauch", f"{kpi.verbrauch_twh:.2f} TWh"),
            ("Ungedeckte Last", f"{kpi.ungedeckt_twh:.2f} TWh"),
            ("Reservekraftwerk Gas", f"{kpi.reserve_twh:.2f} TWh"),
            ("CO₂-Emissionen (Betrieb)", f"{kpi.co2_mio_t:.2f} Mio. t"),
            ("Abregelung / Export", f"{kpi.abregelung_twh:.2f} TWh"),
            ("Mittlere / Max. Restlast", f"{kpi.restlast_mittel_gw:.1f} / {kpi.restlast_max_gw:.1f} GW"),
            ("Peak-Shaving Vorladen (H₂)", f"{kpi.vorladen_h2_twh:.3f} TWh"),
            ("Peak-Shaving Vorladen (Reserve)", f"{kpi.vorladen_reserve_twh:.3f} TWh"),
        ]
        card_html = "".join(
            f'<div class="kpi-card"><div class="kpi-label">{escape(label)}</div>'
            f'<div class="kpi-value">{escape(val)}</div></div>'
            for label, val in cards
        )
        return f"""
        <section class="report-section">
            <h2>1. Systembilanz ({kpi.jahr})</h2>
            <div class="kpi-grid">{card_html}</div>
        </section>
        """

    def _render_multi_year_section(self, df: pd.DataFrame) -> str:
        table_html = self._dataframe_to_html(df)
        return f"""
        <section class="report-section">
            <h2>2. Jahresübersicht (2027 – {self._target_year})</h2>
            <div class="table-wrap">{table_html}</div>
        </section>
        """

    def _render_cost_section(self, df: pd.DataFrame) -> str:
        if df.empty:
            content = "<p class='muted'>Keine Kostendaten für das gewählte Jahr im Session-State vorhanden.</p>"
        else:
            content = f"<div class='table-wrap'>{self._dataframe_to_html(df)}</div>"
        return f"""
        <section class="report-section">
            <h2>3. Kostenübersicht ({self._focus_year})</h2>
            {content}
        </section>
        """

    def _render_parameters_section(self) -> str:
        if not self._scenario:
            return """
            <section class="report-section">
                <h2>4. Szenarioparameter</h2>
                <p class="muted">Keine detaillierten Eingabeparameter im Session-State hinterlegt.</p>
            </section>
            """

        blocks: list[str] = []
        for heading, key in (("Erzeugung & Verbrauch", "simulation"), ("Speicher & Reserve", "speicher"), ("Kostenszenarien", "kosten")):
            params = self._scenario.get(key)
            if not isinstance(params, Mapping) or not params:
                continue
            df_params = pd.DataFrame(
                [{"Parameter": str(k), "Wert": self._format_scalar(v)} for k, v in params.items()]
            )
            blocks.append(
                f"<div class='param-block'><h3>{escape(heading)}</h3>{self._dataframe_to_html(df_params)}</div>"
            )

        return f"""
        <section class="report-section">
            <h2>4. Konfigurierte Szenarioparameter</h2>
            <div class="param-grid">{''.join(blocks)}</div>
        </section>
        """

    def _render_figures_section(self, figures: list[ReportSectionFigure]) -> str:
        plotly_embedded = False
        rendered_blocks: list[str] = []

        for idx, item in enumerate(figures, start=1):
            if item.figure is not None:
                include_js: bool | str = True if not plotly_embedded else False
                plotly_embedded = True
                chart_html = item.figure.to_html(
                    full_html=False,
                    include_plotlyjs=include_js,
                    config={"responsive": True, "displaylogo": False},
                )
            else:
                chart_html = (
                    f"<div class='error-box'>Diagramm konnte nicht erzeugt werden: "
                    f"{escape(item.error_message or 'Unbekannter Fehler')}</div>"
                )

            rendered_blocks.append(
                f"""
                <article class="chart-card">
                    <h3>5.{idx} {escape(item.title)}</h3>
                    <p class="chart-caption">{escape(item.caption)}</p>
                    <div class="chart-body">{chart_html}</div>
                </article>
                """
            )

        return f"""
        <section class="report-section">
            <h2>5. Diagramme &amp; Zeitreihen</h2>
            {''.join(rendered_blocks)}
        </section>
        """

    def _render_footer(self) -> str:
        return f"""
        <footer class="report-footer">
            <span>Erstellt mit <code>BerichtExport.py</code> (KI-generiertes Modul von {escape(__generated_by__)})</span>
            <span>Zeitstempel: {escape(self._created_at)}</span>
        </footer>
        """

    @classmethod
    def _dataframe_to_html(cls, df: pd.DataFrame) -> str:
        headers = "".join(f"<th>{escape(str(col))}</th>" for col in df.columns)
        body_rows: list[str] = []
        for _, row in df.iterrows():
            is_sum = str(row.iloc[0]).strip().lower() == "summe"
            row_cls = ' class="sum-row"' if is_sum else ""
            cells = "".join(f"<td>{escape(cls._format_scalar(val))}</td>" for val in row)
            body_rows.append(f"<tr{row_cls}>{cells}</tr>")
        return f"<table><thead><tr>{headers}</tr></thead><tbody>{''.join(body_rows)}</tbody></table>"

    @staticmethod
    def _format_scalar(value: Any) -> str:
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return "–"
        if isinstance(value, bool):
            return "Ja" if value else "Nein"
        if isinstance(value, int):
            return f"{value}"
        if isinstance(value, float):
            return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return str(value)

    @staticmethod
    def _wrap_document(title: str, body: str) -> str:
        return f"""<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{escape(title)}</title>
    <style>
        :root {{
            --bg: #f6f8fb;
            --surface: #ffffff;
            --text: #1b2430;
            --muted: #5c6b7a;
            --border: #dfe5ee;
            --accent: #0f62fe;
        }}
        * {{ box-sizing: border-box; }}
        body {{
            margin: 0;
            padding: 32px 24px 64px;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: var(--bg);
            color: var(--text);
            line-height: 1.5;
        }}
        .container {{ max-width: 1280px; margin: 0 auto; }}
        .report-header {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 24px 28px;
            margin-bottom: 24px;
        }}
        .header-top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; }}
        .badge {{
            display: inline-block;
            font-size: 12px;
            font-weight: 600;
            color: var(--accent);
            background: #e8f0ff;
            padding: 4px 10px;
            border-radius: 999px;
            margin-bottom: 8px;
        }}
        h1 {{ margin: 4px 0 8px; font-size: 28px; }}
        h2 {{ margin: 0 0 16px; font-size: 20px; border-bottom: 2px solid var(--border); padding-bottom: 8px; }}
        h3 {{ margin: 0 0 6px; font-size: 16px; }}
        .subtitle {{ margin: 0; color: var(--muted); }}
        .meta-bar {{
            display: flex;
            flex-wrap: wrap;
            gap: 12px 24px;
            margin-top: 18px;
            padding-top: 14px;
            border-top: 1px solid var(--border);
            font-size: 13px;
            color: var(--muted);
        }}
        .print-btn {{
            background: var(--accent);
            color: #fff;
            border: none;
            border-radius: 8px;
            padding: 10px 16px;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
        }}
        .print-btn:hover {{ opacity: 0.92; }}
        .report-section {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 24px 28px;
            margin-bottom: 24px;
        }}
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
            gap: 14px;
        }}
        .kpi-card {{
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 14px 16px;
            background: #fafcff;
        }}
        .kpi-label {{ font-size: 12px; color: var(--muted); margin-bottom: 4px; }}
        .kpi-value {{ font-size: 22px; font-weight: 700; }}
        .table-wrap {{ overflow-x: auto; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
        th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; white-space: nowrap; }}
        th {{ background: #f1f4f9; font-weight: 600; }}
        tr.sum-row td {{ font-weight: 700; background: #eef3fb; border-top: 2px solid #b8c7dc; }}
        .param-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 20px; }}
        .chart-card {{
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 16px 18px;
            margin-bottom: 20px;
            break-inside: avoid;
        }}
        .chart-caption {{ margin: 0 0 12px; font-size: 13px; color: var(--muted); }}
        .error-box {{
            padding: 12px 14px;
            border-radius: 8px;
            background: #fff2f0;
            border: 1px solid #ffccc7;
            color: #a8071a;
            font-size: 13px;
        }}
        .muted {{ color: var(--muted); font-size: 14px; }}
        .report-footer {{
            display: flex;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 12px;
            font-size: 12px;
            color: var(--muted);
            padding: 8px 4px;
        }}
        @media print {{
            body {{ background: #ffffff; padding: 0; }}
            .no-print {{ display: none !important; }}
            .report-header, .report-section, .chart-card {{ border: none; box-shadow: none; break-inside: avoid; }}
        }}
    </style>
</head>
<body>
    <main class="container">{body}</main>
</body>
</html>
"""


def zeige_bericht_export_ui(ausgewaehltes_jahr: int) -> None:
    """
    Rendert den kompletten Berichts-Exportbereich in Streamlit (Button zur
    Erzeugung auf Abruf + Download-Button), damit die Diagramme nicht bei jedem
    Rerun unnötig neu serialisiert werden.
    """
    if "df_simulationen" not in st.session_state:
        return

    with st.container(border=True):
        col_info, col_action = st.columns([3, 1])
        with col_info:
            st.markdown(f"**Simulationsbericht exportieren ({ausgewaehltes_jahr})**")
            st.caption(
                "Bündelt KPIs, Jahresübersicht, Kosten, Parameter und alle interaktiven Diagramme "
                "in einer eigenständigen HTML-Datei (inkl. PDF-Druckfunktion). Modul generiert von Gemini."
            )
        with col_action:
            erstellen = st.button(
                "Bericht erstellen",
                key=f"btn_bericht_erstellen_{ausgewaehltes_jahr}",
                use_container_width=True,
            )

        cache_key = f"bericht_html_cache_{ausgewaehltes_jahr}"
        if erstellen:
            with st.spinner("Erstelle vollständigen Simulationsbericht mit allen Diagrammen..."):
                builder = SimulationReportBuilder(st.session_state, focus_year=ausgewaehltes_jahr)
                st.session_state[cache_key] = (
                    builder.build_html(),
                    builder.suggested_filename(),
                )

        if cache_key in st.session_state:
            html_content, filename = st.session_state[cache_key]
            st.download_button(
                label=f"Bericht herunterladen ({filename})",
                data=html_content.encode("utf-8"),
                file_name=filename,
                mime="text/html",
                key=f"dl_bericht_{ausgewaehltes_jahr}",
            )