#Marios Datenlage von Wolf
#Kostenanalyse 
#Zusammenhänge: Simulation.py von Dary zur Berehnung der jährl. Kosten
#Zu betrachten: CAPEX, OPEX, LCOE jährlich und insgesamt von
#PV, Wind, Biomasse, Wasserkraft, Langzeit- , Kurzzeitspeicher

import numpy as np
import pandas as pd
import math

import math
#Parameter für PV aus Datei umgesetzt für das hoch und niedrig-szenario
PV_PARAMS = {
    "lebensdauer_a": 30,
    "wacc_real": 0.0342,
    "capex_2024_eur_kw": {"niedrig": 875.0, "hoch": 1550.0}, #Basiswert
    "opex_fix_eur_kw_a": 19.0,
    "ertragszuwachs_a": 0.0,
    "opex_var_eur_kwh": 0.0,
    "degradation": 0.0025,
    "lernrate": 0.15,
    "basis_leistung_pv_gw": 133.3,  # Anfangsleistung aus Simulation.py (2026)
}


def _barwertfaktoren_pv():
    lebensdauer = PV_PARAMS["lebensdauer_a"]
    wacc = PV_PARAMS["wacc_real"]
    degradation = PV_PARAMS["degradation"]

    af = (1.0 - (1.0 + wacc) ** (-lebensdauer)) / wacc #Excel Annuitätenfaktor: (1-(1+WACCreal)^-Lebensdauer)/WACCreal
    q = (1.0 - degradation) / (1.0 + wacc) #Hilfsfunktion
    ef = (1.0 / (1.0 + wacc)) * (1.0 - q**lebensdauer) / (1.0 - q) #Excel Energie-Barwertfaktor: (1/(1+WACCreal))*(1-((1-Degration)/(1+WACCreal))^lebensdauer)/(1-(1-Degration)/(1+WACCreal))
    lernkurve = math.log(1.0 - PV_PARAMS["lernrate"]) / math.log(2.0) #Lernkurve LN(1-Lernrate)/LN(2)

    return af, ef, lernkurve #Zur Berechnung zurückgeben


def berechne_pv_kosten_aus_simulation(
    ergebnis_dict: dict,
    variante: str = "niedrig",
    basis_leistung_gw: float | None = None,
) -> pd.DataFrame:
    
    """Berechnet VLH, CAPEX, OPEX und LCOE für PV ausschließlich aus den Simulationsdaten."""
    af, ef, lernkurve = _barwertfaktoren_pv()

    capex_basis = PV_PARAMS["capex_2024_eur_kw"][variante]

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())
    if basis_leistung_gw is None:
        basis_leistung_gw = PV_PARAMS["basis_leistung_pv_gw"]

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        leistung_gw = float(df_jahr["PV [GW]"].iloc[0]) 
        erzeugung_mwh = float(df_jahr["PV [MWh]"].sum())

        # Volllaststunden [kWh/(kW*a)] aus simulierter PV-Erzeugung und PV-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        # Spezifische CAPEX [EUR/kW] anhand der simulierten PV-Leistung
        #Stand jetzt Basis CAPEX 2024 aus Wolfs Datei. Basis Leistung aus 2026. Möglichkeit Vorjahr erfolgt noch
        if basis_leistung_gw > 0 and leistung_gw > 0:
            capex_spez = capex_basis * ((leistung_gw / basis_leistung_gw) ** lernkurve)
            #stand jz CAPEX2024*(Leistung xjahr/Leistung 2026)^lernkurve
        else:
            capex_spez = capex_basis

        # Gesamtkosten [Mio. EUR] für die simulierte PV-Leistung
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0
        opex_gesamt_mio_eur = (PV_PARAMS["opex_fix_eur_kw_a"] * leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            ((capex_spez + PV_PARAMS["opex_fix_eur_kw_a"] * af) / nenner) * 100.0 #Umrechnung auf ct
            if nenner > 0 else float("nan")
        )

        rows.append({
            "Jahr": jahr,
            "PV Leistung [GW]": round(leistung_gw, 2),
            "PV Erzeugung [TWh]": round(erzeugung_mwh / 1_000_000.0, 2),
            "Volllaststunden [h/a]": round(vlh, 1),
            "CAPEX spez. [EUR/kW]": round(capex_spez, 2),
            "CAPEX gesamt [Mio. EUR]": round(capex_gesamt_mio_eur, 2),
            "OPEX gesamt/a [Mio. EUR]": round(opex_gesamt_mio_eur, 2),
            "LCOE [ct/kWh]": round(lcoe_ct_kwh, 2),
        })
    return pd.DataFrame(rows)

#Wind Offshore Berechnung

WOFFSHORE_PARAMS={
    "lebensdauer_a": 25,
    "wacc_real": 0.06,
    "capex_2024_eur_kw": {"niedrig": 2200.0, "hoch": 3400.0}, #Basiswert
    "opex_fix_eur_kw_a": 39.0,
    "opex_var_eur_kwh": 0.008,
    "ertragszuwachs_a": 0.0,
    "degradation": 0.0,
    "lernrate": 0.07,
    "basis_leistung_offshore_gw": 11.69,  # Anfangsleistung aus Simulation.py (2026)
}

def _barwertfaktoren_offshore():
    lebensdauer = WOFFSHORE_PARAMS["lebensdauer_a"]
    wacc = WOFFSHORE_PARAMS["wacc_real"]
    degradation = WOFFSHORE_PARAMS["degradation"]

    af = (1.0 - (1.0 + wacc) ** (-lebensdauer)) / wacc #Excel Annuitätenfaktor: (1-(1+WACCreal)^-Lebensdauer)/WACCreal
    q = (1.0 - degradation) / (1.0 + wacc) #Hilfsfunktion
    ef = (1.0 / (1.0 + wacc)) * (1.0 - q**lebensdauer) / (1.0 - q) #Excel Energie-Barwertfaktor: (1/(1+WACCreal))*(1-((1-Degration)/(1+WACCreal))^lebensdauer)/(1-(1-Degration)/(1+WACCreal))
    lernkurve = math.log(1.0 - WOFFSHORE_PARAMS["lernrate"]) / math.log(2.0) #Lernkurve LN(1-Lernrate)/LN(2)

    return af, ef, lernkurve #Zur Berechnung zurückgeben


def berechne_woffshore_kosten_aus_simulation(
    ergebnis_dict: dict,
    variante: str = "niedrig",
    basis_leistung_gw: float | None = None,
) -> pd.DataFrame:
    
    """Berechnet VLH, CAPEX, OPEX und LCOE ausschließlich aus den Simulationsdaten."""
    af, ef, lernkurve = _barwertfaktoren_offshore()

    capex_basis = WOFFSHORE_PARAMS["capex_2024_eur_kw"][variante]

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())
    if basis_leistung_gw is None:
        basis_leistung_gw = WOFFSHORE_PARAMS["basis_leistung_offshore_gw"]

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        leistung_gw = float(df_jahr["Wind Offshore [GW]"].iloc[0]) 
        erzeugung_mwh = float(df_jahr["Wind Offshore [MWh]"].sum())

        # Volllaststunden [kWh/(kW*a)] aus simulierter Erzeugung und Wind Onshore-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        # Spezifische CAPEX [EUR/kW] anhand der simulierten Wind Onshore-Leistung
        #Stand jetzt Basis CAPEX 2024 aus Wolfs Datei. Basis Leistung aus 2026. Möglichkeit Vorjahr erfolgt noch
        if basis_leistung_gw > 0 and leistung_gw > 0:
            capex_spez = capex_basis * ((leistung_gw / basis_leistung_gw) ** lernkurve)
            #stand jz CAPEX2024*(Leistung xjahr/Leistung 2026)^lernkurve
        else:
            capex_spez = capex_basis

        # Gesamtkosten [Mio. EUR] für die simulierte Leistung
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0
        opex_gesamt_mio_eur = ((WOFFSHORE_PARAMS["opex_fix_eur_kw_a"]+WOFFSHORE_PARAMS["opex_var_eur_kwh"]) * leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            ((capex_spez + WOFFSHORE_PARAMS["opex_fix_eur_kw_a"] * af+ WOFFSHORE_PARAMS["opex_var_eur_kwh"] * ef) / nenner) * 100.0 #Umrechnung auf ct
            if nenner > 0 else float("nan")
        )

        rows.append({
            "Jahr": jahr,
            "Wind Offshore Leistung [GW]": round(leistung_gw, 2),
            "Wind Offshore Erzeugung [TWh]": round(erzeugung_mwh / 1_000_000.0, 2),
            "Volllaststunden [h/a]": round(vlh, 1),
            "CAPEX spez. [EUR/kW]": round(capex_spez, 2),
            "CAPEX gesamt [Mio. EUR]": round(capex_gesamt_mio_eur, 2),
            "OPEX gesamt/a [Mio. EUR]": round(opex_gesamt_mio_eur, 2),
            "LCOE [ct/kWh]": round(lcoe_ct_kwh, 2),
        })
    return pd.DataFrame(rows)

#Wind Onshore Kostenberechnung
WONSHORE_PARAMS={
    "lebensdauer_a": 25,
    "wacc_real": 0.039,
    "capex_2024_eur_kw": {"niedrig": 1300.0, "hoch": 1900.0}, #Basiswert
    "opex_fix_eur_kw_a": 32.0,
    "opex_var_eur_kwh": 0.007,
    "ertragszuwachs_a": 0.5,
    "degradation": 0.0,
    "lernrate": 0.05,
    "basis_leistung_onshore_gw": 72.29,  # Anfangsleistung aus Simulation.py (2026)
}

def _barwertfaktoren_onshore():
    lebensdauer = WONSHORE_PARAMS["lebensdauer_a"]
    wacc = WONSHORE_PARAMS["wacc_real"]
    degradation = WONSHORE_PARAMS["degradation"]

    af = (1.0 - (1.0 + wacc) ** (-lebensdauer)) / wacc #Excel Annuitätenfaktor: (1-(1+WACCreal)^-Lebensdauer)/WACCreal
    q = (1.0 - degradation) / (1.0 + wacc) #Hilfsfunktion
    ef = (1.0 / (1.0 + wacc)) * (1.0 - q**lebensdauer) / (1.0 - q) #Excel Energie-Barwertfaktor: (1/(1+WACCreal))*(1-((1-Degration)/(1+WACCreal))^lebensdauer)/(1-(1-Degration)/(1+WACCreal))
    lernkurve = math.log(1.0 - WONSHORE_PARAMS["lernrate"]) / math.log(2.0) #Lernkurve LN(1-Lernrate)/LN(2)

    return af, ef, lernkurve #Zur Berechnung zurückgeben


def berechne_wonshore_kosten_aus_simulation(
    ergebnis_dict: dict,
    variante: str = "niedrig",
    basis_leistung_gw: float | None = None,
) -> pd.DataFrame:
    
    """Berechnet VLH, CAPEX, OPEX und LCOE ausschließlich aus den Simulationsdaten."""
    af, ef, lernkurve = _barwertfaktoren_onshore()

    capex_basis = WONSHORE_PARAMS["capex_2024_eur_kw"][variante]

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())
    if basis_leistung_gw is None:
        basis_leistung_gw = WONSHORE_PARAMS["basis_leistung_onshore_gw"]

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        leistung_gw = float(df_jahr["Wind Onshore [GW]"].iloc[0]) 
        erzeugung_mwh = float(df_jahr["Wind Onshore [MWh]"].sum())

        # Volllaststunden [kWh/(kW*a)] aus simulierter Erzeugung und Wind Onshore-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        # Spezifische CAPEX [EUR/kW] anhand der simulierten Wind Onshore-Leistung
        #Stand jetzt Basis CAPEX 2024 aus Wolfs Datei. Basis Leistung aus 2026. Möglichkeit Vorjahr erfolgt noch
        if basis_leistung_gw > 0 and leistung_gw > 0:
            capex_spez = capex_basis * ((leistung_gw / basis_leistung_gw) ** lernkurve)
            #stand jz CAPEX2024*(Leistung xjahr/Leistung 2026)^lernkurve
        else:
            capex_spez = capex_basis

        # Gesamtkosten [Mio. EUR] für die simulierte Leistung
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0
        opex_gesamt_mio_eur = ((WONSHORE_PARAMS["opex_fix_eur_kw_a"]+WONSHORE_PARAMS["opex_var_eur_kwh"]) * leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            ((capex_spez + WONSHORE_PARAMS["opex_fix_eur_kw_a"] * af+ WONSHORE_PARAMS["opex_var_eur_kwh"] * ef) / nenner) * 100.0 #Umrechnung auf ct
            if nenner > 0 else float("nan")
        )

        rows.append({
            "Jahr": jahr,
            "Wind Onshore Leistung [GW]": round(leistung_gw, 2),
            "Wind Onshore Erzeugung [TWh]": round(erzeugung_mwh / 1_000_000.0, 2),
            "Volllaststunden [h/a]": round(vlh, 1),
            "CAPEX spez. [EUR/kW]": round(capex_spez, 2),
            "CAPEX gesamt [Mio. EUR]": round(capex_gesamt_mio_eur, 2),
            "OPEX gesamt/a [Mio. EUR]": round(opex_gesamt_mio_eur, 2),
            "LCOE [ct/kWh]": round(lcoe_ct_kwh, 2),
        })
    return pd.DataFrame(rows)

BIOMASSE_PARAMS={
    "lebensdauer_a": 25,
    "wacc_real": 0.042,
    "capex_2024_eur_kw": {"niedrig": 2894.0, "hoch": 5788.0}, #Basiswert
    "opex_fix_eur_kw_a": {"niedrig": 115.8, "hoch": 231.5}, 
    "opex_var_eur_kwh": 0.004,
    "ertragszuwachs_a": 0.0,
    "degradation": 0.0,
    "lernrate": 0, #LERNRATE FEHLT DER WERT, da es keine Lernkurve gibt
    "basis_leistung_biomasse_gw": 9.04,    
    }

def _barwertfaktoren_biomasse():
    lebensdauer = BIOMASSE_PARAMS["lebensdauer_a"]
    wacc = BIOMASSE_PARAMS["wacc_real"]
    degradation = BIOMASSE_PARAMS["degradation"]

    af = (1.0 - (1.0 + wacc) ** (-lebensdauer)) / wacc #Excel Annuitätenfaktor: (1-(1+WACCreal)^-Lebensdauer)/WACCreal
    q = (1.0 - degradation) / (1.0 + wacc) #Hilfsfunktion
    ef = (1.0 / (1.0 + wacc)) * (1.0 - q**lebensdauer) / (1.0 - q) #Excel Energie-Barwertfaktor: (1/(1+WACCreal))*(1-((1-Degration)/(1+WACCreal))^lebensdauer)/(1-(1-Degration)/(1+WACCreal))
    lernkurve = 0 #Keine Lernkurve enthalten

    return af, ef, lernkurve #Zur Berechnung zurückgeben

def berechne_biomasse_kosten_aus_simulation(
ergebnis_dict: dict,
    variante: str = "niedrig",
    basis_leistung_gw: float | None = None,
) -> pd.DataFrame:
    
    """Berechnet VLH, CAPEX, OPEX und LCOE ausschließlich aus den Simulationsdaten."""
    af, ef, lernkurve = _barwertfaktoren_biomasse()

    capex_basis = BIOMASSE_PARAMS["capex_2024_eur_kw"][variante]

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())
    if basis_leistung_gw is None:
        basis_leistung_gw = BIOMASSE_PARAMS["basis_leistung_biomasse_gw"]

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        leistung_gw = float(df_jahr["Biomasse [GW]"].iloc[0]) 
        erzeugung_mwh = float(df_jahr["Biomasse [MWh]"].sum())

        # Volllaststunden [kWh/(kW*a)] aus simulierter Erzeugung und Wind Onshore-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        # Spezifische CAPEX [EUR/kW] anhand der simulierten Wind Onshore-Leistung
        #Stand jetzt Basis CAPEX 2024 aus Wolfs Datei. Basis Leistung aus 2026. Möglichkeit Vorjahr erfolgt noch
        if basis_leistung_gw > 0 and leistung_gw > 0:
            capex_spez = capex_basis * ((leistung_gw / basis_leistung_gw) ** lernkurve)
            #stand jz CAPEX2024*(Leistung xjahr/Leistung 2026)^lernkurve
        else:
            capex_spez = capex_basis

        # Gesamtkosten [Mio. EUR] für die simulierte Leistung
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0
        opex_gesamt_mio_eur = ((BIOMASSE_PARAMS["opex_fix_eur_kw_a"][variante]+BIOMASSE_PARAMS["opex_var_eur_kwh"]) * leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            ((capex_spez + BIOMASSE_PARAMS["opex_fix_eur_kw_a"][variante] * af+ BIOMASSE_PARAMS["opex_var_eur_kwh"] * ef) / nenner) * 100.0 #Umrechnung auf ct
            if nenner > 0 else float("nan")
        )

        rows.append({
            "Jahr": jahr,
            "Biomasse Leistung [GW]": round(leistung_gw, 2),
            "Biomasse Erzeugung [TWh]": round(erzeugung_mwh / 1_000_000.0, 2),
            "Volllaststunden [h/a]": round(vlh, 1),
            "CAPEX spez. [EUR/kW]": round(capex_spez, 2),
            "CAPEX gesamt [Mio. EUR]": round(capex_gesamt_mio_eur, 2),
            "OPEX gesamt/a [Mio. EUR]": round(opex_gesamt_mio_eur, 2),
            "LCOE [ct/kWh]": round(lcoe_ct_kwh, 2),
        })
    return pd.DataFrame(rows)



WASSERKRAFT_PARAMS={
    "lebensdauer_a": 20,
    "wacc_real": 0.05, #FEHLT
    "capex_2024_eur_kw": {"niedrig": 3000.0, "hoch": 7000.0}, #Basiswert
    "opex_fix_eur_kw_a": {"niedrig": 45.0, "hoch": 210.0}, 
    "opex_var_eur_kwh": 0.005, #FEHLT
    "ertragszuwachs_a": 0.0, #FEHLT
    "degradation": 0.005,
    "lernrate": 0, #LERNRATE FEHLT DER WERT, da es keine Lernkurve gibt
    "basis_leistung_wasserkraft_gw": 5.32,    #NACHTRAGEN
    }

def _barwertfaktoren_wasserkraft():
    lebensdauer = WASSERKRAFT_PARAMS["lebensdauer_a"]
    wacc = WASSERKRAFT_PARAMS["wacc_real"]
    degradation = WASSERKRAFT_PARAMS["degradation"]

    af = (1.0 - (1.0 + wacc) ** (-lebensdauer)) / wacc #Excel Annuitätenfaktor: (1-(1+WACCreal)^-Lebensdauer)/WACCreal
    q = (1.0 - degradation) / (1.0 + wacc) #Hilfsfunktion
    ef = (1.0 / (1.0 + wacc)) * (1.0 - q**lebensdauer) / (1.0 - q) #Excel Energie-Barwertfaktor: (1/(1+WACCreal))*(1-((1-Degration)/(1+WACCreal))^lebensdauer)/(1-(1-Degration)/(1+WACCreal))
    lernkurve = 0 #Keine Lernkurve enthalten

    return af, ef, lernkurve #Zur Berechnung zurückgeben

def berechne_wasserkraft_kosten_aus_simulation(
ergebnis_dict: dict,
    variante: str = "niedrig",
    basis_leistung_gw: float | None = None,
) -> pd.DataFrame:
    
    """Berechnet VLH, CAPEX, OPEX und LCOE ausschließlich aus den Simulationsdaten."""
    af, ef, lernkurve = _barwertfaktoren_wasserkraft()

    capex_basis = WASSERKRAFT_PARAMS["capex_2024_eur_kw"][variante]

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())
    if basis_leistung_gw is None:
        basis_leistung_gw = WASSERKRAFT_PARAMS["basis_leistung_wasserkraft_gw"]

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        leistung_gw = float(df_jahr["Wasserkraft [GW]"].iloc[0]) 
        erzeugung_mwh = float(df_jahr["Wasserkraft [MWh]"].sum())

        # Volllaststunden [kWh/(kW*a)] aus simulierter Erzeugung und Wind Onshore-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        # Spezifische CAPEX [EUR/kW] anhand der simulierten Wind Onshore-Leistung
        #Stand jetzt Basis CAPEX 2024 aus Wolfs Datei. Basis Leistung aus 2026. Möglichkeit Vorjahr erfolgt noch
        if basis_leistung_gw > 0 and leistung_gw > 0:
            capex_spez = capex_basis * ((leistung_gw / basis_leistung_gw) ** lernkurve)
            #stand jz CAPEX2024*(Leistung xjahr/Leistung 2026)^lernkurve
        else:
            capex_spez = capex_basis

        # Gesamtkosten [Mio. EUR] für die simulierte Leistung
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0
        opex_gesamt_mio_eur = ((WASSERKRAFT_PARAMS["opex_fix_eur_kw_a"][variante]+WASSERKRAFT_PARAMS["opex_var_eur_kwh"]) * leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            ((capex_spez + WASSERKRAFT_PARAMS["opex_fix_eur_kw_a"][variante] * af+ WASSERKRAFT_PARAMS["opex_var_eur_kwh"] * ef) / nenner) * 100.0 #Umrechnung auf ct
            if nenner > 0 else float("nan")
        )

        rows.append({
            "Jahr": jahr,
            "Wasserkraft Leistung [GW]": round(leistung_gw, 2),
            "Wasserkraft Erzeugung [TWh]": round(erzeugung_mwh / 1_000_000.0, 2),
            "Volllaststunden [h/a]": round(vlh, 1),
            "CAPEX spez. [EUR/kW]": round(capex_spez, 2),
            "CAPEX gesamt [Mio. EUR]": round(capex_gesamt_mio_eur, 2),
            "OPEX gesamt/a [Mio. EUR]": round(opex_gesamt_mio_eur, 2),
            "LCOE [ct/kWh]": round(lcoe_ct_kwh, 2),
        })
    return pd.DataFrame(rows)


#--------------------------------------------------------------------------------
# NOCH NICHT UMSETZUNGSFÄHIG DA ICH KAIS ALGORITHMIK NOCH NACHVOLLZIEHEN MUSS
"""
WASSERSTOFF_PARAMS={
    "lebensdauer_a": 30,
    "wacc_real": 0.069,
    "capex_2024_eur_kw": {"niedrig": 1100.0, "hoch": 2400.0}, #Basiswert
    "opex_fix_eur_kw_a": 25.0, 
    "opex_var_eur_kwh": 0.005,
    "ertragszuwachs_a": 0.0,
    "degradation": 0.0,
    "lernrate": 0, #LERNRATE FEHLT DER WERT, da es keine Lernkurve gibt
    "basis_leistung_wasserstoff_gw": 1,    #NACHTRAGEN
    }

def _barwertfaktoren_wasserkraft():
    lebensdauer = WASSERSTOFF_PARAMS["lebensdauer_a"]
    wacc = WASSERSTOFF_PARAMS["wacc_real"]
    degradation = WASSERSTOFF_PARAMS["degradation"]

    af = (1.0 - (1.0 + wacc) ** (-lebensdauer)) / wacc #Excel Annuitätenfaktor: (1-(1+WACCreal)^-Lebensdauer)/WACCreal
    q = (1.0 - degradation) / (1.0 + wacc) #Hilfsfunktion
    ef = (1.0 / (1.0 + wacc)) * (1.0 - q**lebensdauer) / (1.0 - q) #Excel Energie-Barwertfaktor: (1/(1+WACCreal))*(1-((1-Degration)/(1+WACCreal))^lebensdauer)/(1-(1-Degration)/(1+WACCreal))
    lernkurve = 1 #Keine Lernkurve enthalten

    return af, ef, lernkurve #Zur Berechnung zurückgeben

def berechne_wasserkraft_kosten_aus_simulation(
ergebnis_dict: dict,
    variante: str = "niedrig",
    basis_leistung_gw: float | None = None,
) -> pd.DataFrame:
    
    #Berechnet VLH, CAPEX, OPEX und LCOE ausschließlich aus den Simulationsdaten.
    af, ef, lernkurve = _barwertfaktoren_wasserkraft()

    capex_basis = WASSERSTOFF_PARAMS["capex_2024_eur_kw"][variante]

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())
    if basis_leistung_gw is None:
        basis_leistung_gw = WASSERSTOFF_PARAMS["basis_leistung_wasserstoff_gw"]

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        leistung_gw = float(df_jahr["Wasserstoff [GW]"].iloc[0]) 
        erzeugung_mwh = float(df_jahr["Wasserstoff [MWh]"].sum())

        # Volllaststunden [kWh/(kW*a)] aus simulierter Erzeugung und Wind Onshore-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        # Spezifische CAPEX [EUR/kW] anhand der simulierten Wind Onshore-Leistung
        #Stand jetzt Basis CAPEX 2024 aus Wolfs Datei. Basis Leistung aus 2026. Möglichkeit Vorjahr erfolgt noch
        if basis_leistung_gw > 0 and leistung_gw > 0:
            capex_spez = capex_basis * ((leistung_gw / basis_leistung_gw) ** lernkurve)
            #stand jz CAPEX2024*(Leistung xjahr/Leistung 2026)^lernkurve
        else:
            capex_spez = capex_basis

        # Gesamtkosten [Mio. EUR] für die simulierte Leistung
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0
        opex_gesamt_mio_eur = ((WASSERSTOFF_PARAMS["opex_fix_eur_kw_a"]+WASSERSTOFF_PARAMS["opex_var_eur_kwh"]) * leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            ((capex_spez + WASSERSTOFF_PARAMS["opex_fix_eur_kw_a"] * af+ WASSERSTOFF_PARAMS["opex_var_eur_kwh"] * ef) / nenner) * 100.0 #Umrechnung auf ct
            if nenner > 0 else float("nan")
        )

        rows.append({
            "Jahr": jahr,
            "Wasserstoff Leistung [GW]": round(leistung_gw, 2),
            "Wasserstoff Erzeugung [TWh]": round(erzeugung_mwh / 1_000_000.0, 2),
            "Volllaststunden [h/a]": round(vlh, 1),
            "CAPEX spez. [EUR/kW]": round(capex_spez, 2),
            "CAPEX gesamt [Mio. EUR]": round(capex_gesamt_mio_eur, 2),
            "OPEX gesamt/a [Mio. EUR]": round(opex_gesamt_mio_eur, 2),
            "LCOE [ct/kWh]": round(lcoe_ct_kwh, 2),
        })
    return pd.DataFrame(rows)
    """
