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

"""
    Funktionen Inhaltsverzeichnis oder so
    Kostenberechnungen in Reihenfolge
    -PV
    -Wind Offshore
    -Wind Onshore
    -Biomasse
    -Wasserkraft
    -Wasserstoff/GuD/Langzeitspeicher

    Was noch folgt, sobald ich DATEN HABE ;)
    -Reservekraftwerke
    -Batteriespeicher/ Kurzzeitspeicher


    Ich habe mir die Parameter von Wolf rausgeschrieben, die für jeweils niedrig und hoch Szenarien existieren
    Damit Berechne ich die Investitions- CAPEX,  BEtriebskosten OPEX und die Stromentstehungskosten LCOE
    OPEX sollen über die Jahre vermeintlich gleich bleiben
    CAPEX beziehe ich in der Simulation jeweils auf die Werte des Vorjahres. der Basis CAPEX Wert ist aber aus 2024
    und die Basis leistung ist die aus 2026 aus simulation.py -> Ich kann das natürlich auch anpassen

    """
PV_PARAMS = {
    "lebensdauer_a": 30,
    "wacc_real": 0.035,
    "capex_2024_eur_kw": {"niedrig": 808.0, "mittel": 1047.0, "hoch": 1286.0}, #Basiswert
    "opex_fix_eur_kw_a": 17.8,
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

    capex_vorjahr=PV_PARAMS["capex_2024_eur_kw"][variante]
    leistung_vorjahr_gw= (
        basis_leistung_gw
        if basis_leistung_gw is not None
        else PV_PARAMS["basis_leistung_pv_gw"]
    )
    #capex_basis = PV_PARAMS["capex_2024_eur_kw"][variante]

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())
    #if basis_leistung_gw is None:
    #    basis_leistung_gw = PV_PARAMS["basis_leistung_pv_gw"]

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        leistung_gw = float(df_jahr["PV [GW]"].iloc[0]) 
        erzeugung_mwh = float(df_jahr["PV [MWh]"].sum())

        # Volllaststunden [kWh/(kW*a)] aus simulierter PV-Erzeugung und PV-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        # Spezifische CAPEX [EUR/kW] anhand der simulierten PV-Leistung
        if leistung_vorjahr_gw > 0 and leistung_gw > 0:
            capex_spez = capex_vorjahr * ((leistung_gw / leistung_vorjahr_gw) ** lernkurve)
        else:
            capex_spez = capex_vorjahr

        # Gesamtkosten [Mio. EUR] für die simulierte PV-Leistung
        zubau_gw= max(0.0,leistung_gw-leistung_vorjahr_gw)
        zubau_kw=zubau_gw*1_000_000.0
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0
        opex_gesamt_mio_eur = (PV_PARAMS["opex_fix_eur_kw_a"] * leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            ((capex_spez + PV_PARAMS["opex_fix_eur_kw_a"] * af + PV_PARAMS["opex_var_eur_kwh"] * vlh * ef) / nenner) * 100.0 #Umrechnung auf ct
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

        #Aktuelle Vorjahreswerte abspeichern
        capex_vorjahr=capex_spez
        leistung_vorjahr_gw=leistung_gw
    return pd.DataFrame(rows)

#Wind Offshore Berechnung

WOFFSHORE_PARAMS={
    "lebensdauer_a": 25,
    "wacc_real": 0.06,
    "capex_2024_eur_kw": {"niedrig": 2200.0,"mittel": 2800.0, "hoch": 3400.0}, #Basiswert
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

    capex_vorjahr=WOFFSHORE_PARAMS["capex_2024_eur_kw"][variante]
    leistung_vorjahr_gw= (
        basis_leistung_gw
        if basis_leistung_gw is not None
        else WOFFSHORE_PARAMS["basis_leistung_offshore_gw"]
    )
    #capex_basis = WOFFSHORE_PARAMS["capex_2024_eur_kw"][variante]

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())
    #if basis_leistung_gw is None:
    #    basis_leistung_gw = WOFFSHORE_PARAMS["basis_leistung_offshore_gw"]

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        leistung_gw = float(df_jahr["Wind Offshore [GW]"].iloc[0]) 
        erzeugung_mwh = float(df_jahr["Wind Offshore [MWh]"].sum())

        # Volllaststunden [kWh/(kW*a)] aus simulierter Erzeugung und Wind Onshore-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        # Spezifische CAPEX [EUR/kW] anhand der simulierten Wind Offshore-Leistung
        if leistung_vorjahr_gw > 0 and leistung_gw > 0:
            capex_spez = capex_vorjahr * ((leistung_gw / leistung_vorjahr_gw) ** lernkurve)
        else:
            capex_spez = capex_vorjahr

        # Gesamtkosten [Mio. EUR] für die simulierte Leistung
        zubau_gw= max(0.0,leistung_gw-leistung_vorjahr_gw)
        zubau_kw=zubau_gw*1_000_000.0
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0
        opex_gesamt_mio_eur = ((WOFFSHORE_PARAMS["opex_fix_eur_kw_a"]+WOFFSHORE_PARAMS["opex_var_eur_kwh"] * vlh) * leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            ((capex_spez + (WOFFSHORE_PARAMS["opex_fix_eur_kw_a"] * af)+ (WOFFSHORE_PARAMS["opex_var_eur_kwh"] * vlh* ef)) / nenner) * 100.0 #Umrechnung auf ct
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

        #Aktuelle Vorjahreswerte abspeichern
        capex_vorjahr=capex_spez
        leistung_vorjahr_gw=leistung_gw
    return pd.DataFrame(rows)

#Wind Onshore Kostenberechnung
WONSHORE_PARAMS={
    "lebensdauer_a": 25,
    "wacc_real": 0.039,
    "capex_2024_eur_kw": {"niedrig": 1300.0, "mittel": 1600.0, "hoch": 1900.0}, #Basiswert
    "opex_fix_eur_kw_a": 32.0,
    "opex_var_eur_kwh": 0.007,
    "ertragszuwachs_a": 0.005, #Wird nicht verwendet, da wir vlh in Simulation berechnen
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

    #capex_basis = WONSHORE_PARAMS["capex_2024_eur_kw"][variante]
    capex_vorjahr=WONSHORE_PARAMS["capex_2024_eur_kw"][variante]
    leistung_vorjahr_gw= (
            basis_leistung_gw
            if basis_leistung_gw is not None
            else WONSHORE_PARAMS["basis_leistung_onshore_gw"]
        )

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())
    #if basis_leistung_gw is None:
    #    basis_leistung_gw = WONSHORE_PARAMS["basis_leistung_onshore_gw"]

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        leistung_gw = float(df_jahr["Wind Onshore [GW]"].iloc[0]) 
        erzeugung_mwh = float(df_jahr["Wind Onshore [MWh]"].sum())

        # Volllaststunden [kWh/(kW*a)] aus simulierter Erzeugung und Wind Onshore-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        # Spezifische CAPEX [EUR/kW] anhand der simulierten Wind Onshore-Leistung
        if leistung_vorjahr_gw > 0 and leistung_gw > 0:
            capex_spez = capex_vorjahr * ((leistung_gw / leistung_vorjahr_gw) ** lernkurve)
        else:
            capex_spez = capex_vorjahr

        # Gesamtkosten [Mio. EUR] für die simulierte Leistung
        zubau_gw= max(0.0,leistung_gw-leistung_vorjahr_gw)
        zubau_kw=zubau_gw*1_000_000.0
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0
        opex_gesamt_mio_eur = ((WONSHORE_PARAMS["opex_fix_eur_kw_a"]+WONSHORE_PARAMS["opex_var_eur_kwh"] * vlh) * leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            ((capex_spez + WONSHORE_PARAMS["opex_fix_eur_kw_a"] * af+ WONSHORE_PARAMS["opex_var_eur_kwh"] * vlh * ef) / nenner) * 100.0 #Umrechnung auf ct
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

        #Aktuelle Vorjahreswerte abspeichern
        capex_vorjahr=capex_spez
        leistung_vorjahr_gw=leistung_gw
    return pd.DataFrame(rows)

BIOMASSE_PARAMS={
    "lebensdauer_a": 25,
    "wacc_real": 0.042,
    "capex_2024_eur_kw": {"niedrig": 2894.0, "mittel": 4341.0, "hoch": 5788.0}, #Basiswert
    "opex_fix_eur_kw_a": {"niedrig": 115.8, "mittel": 173.6, "hoch": 231.5}, 
    "opex_var_eur_kwh": 0.004,
    "wirkungsgrad_el": 0.4,
    "substrat_stuetzjahre": [2024,2030,2035,2040,2045],
    "substratpreis_eur_mwh_th": [87.5, 99.6, 103.3, 106.7, 110.2],
    "ertragszuwachs_a": 0.0,
    "degradation": 0.0,
    "lernrate": 0.05, #Lernrate  neu hinzugekommen
    "basis_leistung_biomasse_gw": 9.04,    
    }

def _barwertfaktoren_biomasse():
    lebensdauer = BIOMASSE_PARAMS["lebensdauer_a"]
    wacc = BIOMASSE_PARAMS["wacc_real"]
    degradation = BIOMASSE_PARAMS["degradation"]

    af = (1.0 - (1.0 + wacc) ** (-lebensdauer)) / wacc #Excel Annuitätenfaktor: (1-(1+WACCreal)^-Lebensdauer)/WACCreal
    q = (1.0 - degradation) / (1.0 + wacc) #Hilfsfunktion
    ef = (1.0 / (1.0 + wacc)) * (1.0 - q**lebensdauer) / (1.0 - q) #Excel Energie-Barwertfaktor: (1/(1+WACCreal))*(1-((1-Degration)/(1+WACCreal))^lebensdauer)/(1-(1-Degration)/(1+WACCreal))
    lernkurve = math.log(1.0 - BIOMASSE_PARAMS["lernrate"]) / math.log(2.0) #Keine Lernkurve enthalten

    return af, ef, lernkurve #Zur Berechnung zurückgeben

def berechne_biomasse_kosten_aus_simulation(
ergebnis_dict: dict,
    variante: str = "niedrig",
    basis_leistung_gw: float | None = None,
) -> pd.DataFrame:
    
    """Berechnet VLH, CAPEX, OPEX und LCOE ausschließlich aus den Simulationsdaten."""
    af, ef, lernkurve = _barwertfaktoren_biomasse()

    #capex_basis = BIOMASSE_PARAMS["capex_2024_eur_kw"][variante]
    capex_vorjahr=BIOMASSE_PARAMS["capex_2024_eur_kw"][variante]
    leistung_vorjahr_gw= (
            basis_leistung_gw
            if basis_leistung_gw is not None
            else BIOMASSE_PARAMS["basis_leistung_biomasse_gw"]
            )

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())
    #if basis_leistung_gw is None:
    #    basis_leistung_gw = BIOMASSE_PARAMS["basis_leistung_biomasse_gw"]

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        leistung_gw = float(df_jahr["Biomasse [GW]"].iloc[0]) 
        erzeugung_mwh = float(df_jahr["Biomasse [MWh]"].sum())

        # Volllaststunden [kWh/(kW*a)] aus simulierter Erzeugung und Wind Onshore-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        # Spezifische CAPEX [EUR/kW] anhand der simulierten Wind Onshore-Leistung
        #Stand jetzt Basis CAPEX 2024 aus Wolfs Datei. Basis Leistung aus 2026. Möglichkeit Vorjahr erfolgt noch
        if leistung_vorjahr_gw > 0 and leistung_gw > 0:
            capex_spez = capex_vorjahr * ((leistung_gw / leistung_vorjahr_gw) ** lernkurve)
            #stand jz CAPEX2024*(Leistung xjahr/Leistung 2026)^lernkurve
        else:
            capex_spez = capex_vorjahr

        substrat_eur_mwh_th=float(
            np.interp(
                jahr,
                BIOMASSE_PARAMS["substrat_stuetzjahre"],
                BIOMASSE_PARAMS["substratpreis_eur_mwh_th"]
            )
        )

        substrat_eur_kwh_th = substrat_eur_mwh_th / 1_000.0
        eta_el = BIOMASSE_PARAMS["wirkungsgrad_el"]
        substrat_eur_kwh_el = (substrat_eur_kwh_th / eta_el) if eta_el > 0 else 0.0

        opex_var_gesamt_eur_kwh = BIOMASSE_PARAMS["opex_var_eur_kwh"] + substrat_eur_kwh_el

        # Gesamtkosten [Mio. EUR] für die simulierte Leistung
        zubau_gw= max(0.0,leistung_gw-leistung_vorjahr_gw)
        zubau_kw=zubau_gw*1_000_000.0
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0
        opex_gesamt_mio_eur = ((BIOMASSE_PARAMS["opex_fix_eur_kw_a"][variante]+opex_var_gesamt_eur_kwh*vlh) * leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            ((capex_spez + BIOMASSE_PARAMS["opex_fix_eur_kw_a"][variante] * af+ opex_var_gesamt_eur_kwh * vlh* ef) / nenner) * 100.0 #Umrechnung auf ct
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

        capex_vorjahr=capex_spez
        leistung_vorjahr_gw=leistung_gw
    return pd.DataFrame(rows)



WASSERKRAFT_PARAMS={
    "lebensdauer_a": 20,
    "wacc_real": 0.04, #ergänzt
    "capex_2024_eur_kw": {"niedrig": 3000.0, "mittel": 5000.0, "hoch": 7000.0}, #Basiswert
    "opex_fix_eur_kw_a": {"niedrig": 45.0, "mittel": 127.5, "hoch": 210.0}, 
    "opex_var_eur_kwh": 0.0, #FEHLT
    "ertragszuwachs_a": 0.0, #FEHLT
    "degradation": 0.005,
    "lernrate": 0, #LERNRATE FEHLT DER WERT, da es keine Lernkurve gibt
    "basis_leistung_wasserkraft_gw": 5.32,    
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

    #capex_basis = WASSERKRAFT_PARAMS["capex_2024_eur_kw"][variante]
    capex_vorjahr=WASSERKRAFT_PARAMS["capex_2024_eur_kw"][variante]
    leistung_vorjahr_gw= (
            basis_leistung_gw
            if basis_leistung_gw is not None
            else WASSERKRAFT_PARAMS["basis_leistung_wasserkraft_gw"]
            )

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())
    #if basis_leistung_gw is None:
    #    basis_leistung_gw = WASSERKRAFT_PARAMS["basis_leistung_wasserkraft_gw"]

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        leistung_gw = float(df_jahr["Wasserkraft [GW]"].iloc[0]) 
        erzeugung_mwh = float(df_jahr["Wasserkraft [MWh]"].sum())

        # Volllaststunden [kWh/(kW*a)] aus simulierter Erzeugung und Wind Onshore-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        if leistung_vorjahr_gw > 0 and leistung_gw > 0:
            capex_spez = capex_vorjahr * ((leistung_gw / leistung_vorjahr_gw) ** lernkurve)
        else:
            capex_spez = capex_vorjahr

        # Gesamtkosten [Mio. EUR] für die simulierte Leistung
        zubau_gw= max(0.0,leistung_gw-leistung_vorjahr_gw)
        zubau_kw=zubau_gw*1_000_000.0
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0 #GesamtCAPEX  nun NUR auf die im Jahr installierte Leistung
        #OPEX auf die Gesamte installationsleistung
        opex_gesamt_mio_eur = ((WASSERKRAFT_PARAMS["opex_fix_eur_kw_a"][variante]+WASSERKRAFT_PARAMS["opex_var_eur_kwh"]) * leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            ((capex_spez + WASSERKRAFT_PARAMS["opex_fix_eur_kw_a"][variante] * af+ WASSERKRAFT_PARAMS["opex_var_eur_kwh"] * vlh * ef) / nenner) * 100.0 #Umrechnung auf ct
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

        capex_vorjahr=capex_spez
        leistung_vorjahr_gw=leistung_gw
    return pd.DataFrame(rows)


#--------------------------------------------------------------------------------

BATTERIESPEICHER_PARAMS={
    "lebensdauer_a": 15,
    "wacc_real": 0.07, #Fehlt in neuer Version
    "capex_2024_eur_kw": {"niedrig": 431.0, "mittel": 577, "hoch": 722.0}, #Basiswert
    "opex_fix_eur_kw_a": {"niedrig": 13.50, "mittel": 18.75, "hoch": 24.0}, #Fehlt in neuer Version v9
    "opex_var_eur_kwh": 0.0,
    "ertragszuwachs_a": 0.0,
    "degradation": 0.0,
    "lernrate": 0, #LERNRATE FEHLT DER WERT, da es keine Lernkurve gibt
    "basis_leistung_batteriespeicher_gw": 15.0,    #Entspricht Speicher.py
    }

def _barwertfaktoren_batteriespeicher():
    lebensdauer = BATTERIESPEICHER_PARAMS["lebensdauer_a"]
    wacc = BATTERIESPEICHER_PARAMS["wacc_real"]
    degradation = BATTERIESPEICHER_PARAMS["degradation"]

    af = (1.0 - (1.0 + wacc) ** (-lebensdauer)) / wacc #Excel Annuitätenfaktor: (1-(1+WACCreal)^-Lebensdauer)/WACCreal
    q = (1.0 - degradation) / (1.0 + wacc) #Hilfsfunktion
    ef = (1.0 / (1.0 + wacc)) * (1.0 - q**lebensdauer) / (1.0 - q) #Excel Energie-Barwertfaktor: (1/(1+WACCreal))*(1-((1-Degration)/(1+WACCreal))^lebensdauer)/(1-(1-Degration)/(1+WACCreal))
    lernkurve = 0 #Keine Lernkurve enthalten

    return af, ef, lernkurve #Zur Berechnung zurückgeben

def berechne_batteriespeicher_kosten_aus_simulation(
ergebnis_dict: dict,
    variante: str = "niedrig",
    ziel_entladen_gw: float | None = None,
    eta_kurz_prozent: float | None=None,
) -> pd.DataFrame:
    
    #Berechnet VLH, CAPEX, OPEX und LCOE ausschließlich aus den Simulationsdaten.
    af, ef, lernkurve = _barwertfaktoren_batteriespeicher()

    #capex_basis = WASSERSTOFF_PARAMS["capex_2024_eur_kw"][variante]
    capex_vorjahr=BATTERIESPEICHER_PARAMS["capex_2024_eur_kw"][variante]
    basis_gw = BATTERIESPEICHER_PARAMS["basis_leistung_batteriespeicher_gw"]
    leistung_vorjahr_gw=basis_gw

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())

    jahre= [j for j, _ in sortierte_jahre]
    start_jahr=2026
    end_jahr= max(jahre) if jahre else 2035
    gesamt_schritte= max(1,end_jahr - start_jahr)

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        if "Batteriespeicher [GW]" in df_jahr.columns:
            leistung_gw = float(df_jahr["Batteriespeicher [GW]"].iloc[0]) 
        elif ziel_entladen_gw is not None:
            faktor= min(1.0, max(0.0,(jahr-start_jahr) / gesamt_schritte))
            leistung_gw = basis_gw + (ziel_entladen_gw - basis_gw) * faktor

        else:
            leistung_gw= 0.0

        erzeugung_mwh = float(df_jahr["Entladen Kurzzeitspeicher [MWh]"].sum())

        #Wirkungsgrad für jedes Jahr
        #eta_el= float(eta_kurz_prozent)/100.0 #Es wird der Simulationseingabewert für Wirkungsgrad verwendet

        opex_var_gesamt_eur_kwh = BATTERIESPEICHER_PARAMS["opex_var_eur_kwh"]

        # Volllaststunden [kWh/(kW*a)] aus simulierter Erzeugung und Wind Onshore-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        #capex_spez = capex_vorjahr * ((leistung_gw / leistung_vorjahr_gw) ** lernkurve)
        capex_spez = capex_vorjahr

        # Gesamtkosten [Mio. EUR] für die simulierte Leistung
        zuwachs_gw=max(0.0,leistung_gw-leistung_vorjahr_gw)
        zuwachs_kw=zuwachs_gw*1_000_000
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0
        opex_gesamt_mio_eur = (
            (BATTERIESPEICHER_PARAMS["opex_fix_eur_kw_a"][variante] + opex_var_gesamt_eur_kwh * vlh) *leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            (
                (capex_spez 
                 + BATTERIESPEICHER_PARAMS["opex_fix_eur_kw_a"][variante] * af
                 + opex_var_gesamt_eur_kwh * vlh * ef) / nenner) * 100.0 #Umrechnung auf ct
            if nenner > 0 else float("nan")
        )

        rows.append({
            "Jahr": jahr,
            "Batteriespeicher Leistung [GW]": round(leistung_gw, 2),
            "Batteriespeicher Erzeugung [TWh]": round(erzeugung_mwh / 1_000_000.0, 2),
            "Volllaststunden [h/a]": round(vlh, 1),
            "CAPEX spez. [EUR/kW]": round(capex_spez, 2),
            "CAPEX gesamt [Mio. EUR]": round(capex_gesamt_mio_eur, 2),
            "OPEX gesamt/a [Mio. EUR]": round(opex_gesamt_mio_eur, 2),
            "LCOE [ct/kWh]": round(lcoe_ct_kwh, 2),
        })
        leistung_vorjahr_gw=leistung_gw
    return pd.DataFrame(rows)


LANGZEIT_H2_PARAMS={
    "lebensdauer_a": 30,
    "wacc_real": 0.069,
    "capex_2024_eur_kw": {"niedrig": 1100.0, "mittel": 1750.0, "hoch": 2400.0}, #Basiswert
    "opex_fix_eur_kw_a": 25.0, 
    "opex_var_eur_kwh": 0.005, #Brennstoff und wirkungsgrade folgen
    "ertragszuwachs_a": 0.0,
    "wasserstoff_stuetzjahre": [2024,2030,2035,2040,2045],
    "wasserstoffpreis_eur_mwh": [150.0, 150.0, 129.0, 111.0, 100.0],
    "eta_stuetzjahre": [2024,2035,2045],    
    "wirkungsgrad_el": [0.60, 0.61, 0.62],
    "degradation": 0.0,
    "lernrate": 0, #LERNRATE FEHLT DER WERT, da es keine Lernkurve gibt
    "basis_leistung_wasserstoff_gw": 0.0,    #Entspricht Speicher.py
    }

def _barwertfaktoren_gud_h2():
    lebensdauer = LANGZEIT_H2_PARAMS["lebensdauer_a"]
    wacc = LANGZEIT_H2_PARAMS["wacc_real"]
    degradation = LANGZEIT_H2_PARAMS["degradation"]

    af = (1.0 - (1.0 + wacc) ** (-lebensdauer)) / wacc #Excel Annuitätenfaktor: (1-(1+WACCreal)^-Lebensdauer)/WACCreal
    q = (1.0 - degradation) / (1.0 + wacc) #Hilfsfunktion
    ef = (1.0 / (1.0 + wacc)) * (1.0 - q**lebensdauer) / (1.0 - q) #Excel Energie-Barwertfaktor: (1/(1+WACCreal))*(1-((1-Degration)/(1+WACCreal))^lebensdauer)/(1-(1-Degration)/(1+WACCreal))
    lernkurve = 0 #Keine Lernkurve enthalten

    return af, ef, lernkurve #Zur Berechnung zurückgeben

def berechne_gud_h2_kosten_aus_simulation(
ergebnis_dict: dict,
    variante: str = "niedrig",
    ziel_entladen_gw: float | None = None,
    eta_entladen_prozent: float | None=None,
) -> pd.DataFrame:
    
    #Berechnet VLH, CAPEX, OPEX und LCOE ausschließlich aus den Simulationsdaten.
    af, ef, lernkurve = _barwertfaktoren_gud_h2()

    #capex_basis = WASSERSTOFF_PARAMS["capex_2024_eur_kw"][variante]
    capex_vorjahr=LANGZEIT_H2_PARAMS["capex_2024_eur_kw"][variante]
    basis_gw = LANGZEIT_H2_PARAMS["basis_leistung_wasserstoff_gw"]
    leistung_vorjahr_gw=basis_gw

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())

    jahre= [j for j, _ in sortierte_jahre]
    start_jahr=2026
    end_jahr= max(jahre) if jahre else 2035
    gesamt_schritte= max(1,end_jahr - start_jahr)

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        if "H2 Entladen [GW]" in df_jahr.columns:
            leistung_gw = float(df_jahr["H2 Entladen [GW]"].iloc[0]) 
        elif ziel_entladen_gw is not None:
            faktor= min(1.0, max(0.0,(jahr-start_jahr) / gesamt_schritte))
            leistung_gw = basis_gw + (ziel_entladen_gw - basis_gw) * faktor

        else:
            leistung_gw= 0.0

        erzeugung_mwh = float(df_jahr["Entladen Langzeitspeicher [MWh]"].sum())

        #Wasserstoffpreis berechnen aus Wolfs Tabelle für jeweiliges jahr berechnen
        h2_preis_eur_mwh= float(
            np.interp(
                jahr, 
                LANGZEIT_H2_PARAMS["wasserstoff_stuetzjahre"], 
                LANGZEIT_H2_PARAMS["wasserstoffpreis_eur_mwh"])
        )

        #Wirkungsgrad für jedes Jahr
        if eta_entladen_prozent is not None and eta_entladen_prozent > 0:
            eta_el= float(eta_entladen_prozent)/100.0 #Es wird der Simulationseingabewert für Wirkungsgrad verwendet
        else:
            eta_el=float(
                np.interp(
                    jahr, 
                    LANGZEIT_H2_PARAMS["eta_stuetzjahre"], 
                    LANGZEIT_H2_PARAMS["wirkungsgrad_el"])
        )

        # Brennstoffkosten pro erzeugter kWh Strom: (EUR/MWh / 1000) / eta_el
        brennstoff_eur_kwh_el = (h2_preis_eur_mwh / 1_000.0) / eta_el if eta_el > 0 else 0.0
        opex_var_gesamt_eur_kwh = LANGZEIT_H2_PARAMS["opex_var_eur_kwh"] + brennstoff_eur_kwh_el

        # Volllaststunden [kWh/(kW*a)] aus simulierter Erzeugung und Wind Onshore-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        #capex_spez = capex_vorjahr * ((leistung_gw / leistung_vorjahr_gw) ** lernkurve)
        capex_spez = capex_vorjahr

        # Gesamtkosten [Mio. EUR] für die simulierte Leistung
        zuwachs_gw=max(0.0,leistung_gw-leistung_vorjahr_gw)
        zuwachs_kw=zuwachs_gw*1_000_000.0
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0
        opex_gesamt_mio_eur = (
            (LANGZEIT_H2_PARAMS["opex_fix_eur_kw_a"]+opex_var_gesamt_eur_kwh * vlh) *leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            (
                (capex_spez 
                 + LANGZEIT_H2_PARAMS["opex_fix_eur_kw_a"] * af
                 + opex_var_gesamt_eur_kwh * vlh * ef) / nenner) * 100.0 #Umrechnung auf ct
            if nenner > 0 else float("nan")
        )

        rows.append({
            "Jahr": jahr,
            "GuD-H2 Leistung [GW]": round(leistung_gw, 2),
            "GuD-H2 Erzeugung [TWh]": round(erzeugung_mwh / 1_000_000.0, 2),
            "Volllaststunden [h/a]": round(vlh, 1),
            "CAPEX spez. [EUR/kW]": round(capex_spez, 2),
            "CAPEX gesamt [Mio. EUR]": round(capex_gesamt_mio_eur, 2),
            "OPEX gesamt/a [Mio. EUR]": round(opex_gesamt_mio_eur, 2),
            "LCOE [ct/kWh]": round(lcoe_ct_kwh, 2),
        })
        leistung_vorjahr_gw=leistung_gw
    return pd.DataFrame(rows)



RESERVEKRAFTWERKE_PARAMS={
    "lebensdauer_a": 30,
    "wacc_real": 0.064,
    "capex_2024_eur_kw": {"niedrig": 900, "mittel": 1100.0, "hoch": 1300.0}, #Basiswert
    "opex_fix_eur_kw_a": 20.0, 
    "opex_var_eur_kwh": 0.005,
    "ertragszuwachs_a": 0.0,
    "degradation": 0.0,
    "lernrate": 0, #LERNRATE FEHLT DER WERT, da es keine Lernkurve gibt
    "basis_leistung_reservekraftwerk_gw": 35.0,    #Entspricht Speicher.py
    }

def _barwertfaktoren_reservekraftwerke():
    lebensdauer = RESERVEKRAFTWERKE_PARAMS["lebensdauer_a"]
    wacc = RESERVEKRAFTWERKE_PARAMS["wacc_real"]
    degradation = RESERVEKRAFTWERKE_PARAMS["degradation"]

    af = (1.0 - (1.0 + wacc) ** (-lebensdauer)) / wacc #Excel Annuitätenfaktor: (1-(1+WACCreal)^-Lebensdauer)/WACCreal
    q = (1.0 - degradation) / (1.0 + wacc) #Hilfsfunktion
    ef = (1.0 / (1.0 + wacc)) * (1.0 - q**lebensdauer) / (1.0 - q) #Excel Energie-Barwertfaktor: (1/(1+WACCreal))*(1-((1-Degration)/(1+WACCreal))^lebensdauer)/(1-(1-Degration)/(1+WACCreal))
    lernkurve = 0 #Keine Lernkurve enthalten

    return af, ef, lernkurve #Zur Berechnung zurückgeben

def berechne_reservekraftwerk_kosten_aus_simulation(
ergebnis_dict: dict,
    variante: str = "niedrig",
    ziel_entladen_gw: float | None = None,
    eta_reserve_prozent: float | None=None,
) -> pd.DataFrame:
    
    #Berechnet VLH, CAPEX, OPEX und LCOE ausschließlich aus den Simulationsdaten.
    af, ef, lernkurve = _barwertfaktoren_reservekraftwerke()

    #capex_basis = WASSERSTOFF_PARAMS["capex_2024_eur_kw"][variante]
    capex_vorjahr=RESERVEKRAFTWERKE_PARAMS["capex_2024_eur_kw"][variante]
    basis_gw = RESERVEKRAFTWERKE_PARAMS["basis_leistung_reservekraftwerk_gw"]
    leistung_vorjahr_gw=basis_gw

    #gefüllte Jahre aus der Simulation übergeben
    sortierte_jahre = sorted(ergebnis_dict.items())

    jahre= [j for j, _ in sortierte_jahre]
    start_jahr=2026
    end_jahr= max(jahre) if jahre else 2035
    gesamt_schritte= max(1,end_jahr - start_jahr)

    rows = []

    for jahr, df_jahr in sortierte_jahre:
        if "Reservekraftwerk [GW]" in df_jahr.columns:
            leistung_gw = float(df_jahr["Reservekraftwerk [GW]"].iloc[0]) 
        elif ziel_entladen_gw is not None:
            faktor= min(1.0, max(0.0,(jahr-start_jahr) / gesamt_schritte))
            leistung_gw = basis_gw + (ziel_entladen_gw - basis_gw) * faktor

        else:
            leistung_gw= 0.0

        erzeugung_mwh = float(df_jahr["Reservekraftwerke [MWh]"].sum())

        #Wirkungsgrad für jedes Jahr
        #eta_el= float(eta_reserve_prozent)/100.0 #Es wird der Simulationseingabewert für Wirkungsgrad verwendet

        opex_var_gesamt_eur_kwh = RESERVEKRAFTWERKE_PARAMS["opex_var_eur_kwh"]

        # Volllaststunden [kWh/(kW*a)] aus simulierter Erzeugung und Wind Onshore-Leistung
        vlh = (erzeugung_mwh / (leistung_gw*1_000.0)) if leistung_gw > 0 else 0.0

        #capex_spez = capex_vorjahr * ((leistung_gw / leistung_vorjahr_gw) ** lernkurve)
        capex_spez = capex_vorjahr

        # Gesamtkosten [Mio. EUR] für die simulierte Leistung
        zuwachs_gw=max(0.0,leistung_gw-leistung_vorjahr_gw)
        zuwachs_kw=zuwachs_gw*1_000_000
        leistung_kw = leistung_gw * 1_000_000.0
        capex_gesamt_mio_eur = (capex_spez * leistung_kw) / 1_000_000.0
        opex_gesamt_mio_eur = (
            (RESERVEKRAFTWERKE_PARAMS["opex_fix_eur_kw_a"] + opex_var_gesamt_eur_kwh * vlh) *leistung_kw) / 1_000_000.0

        # LCOE [ct/kWh]
        nenner = vlh * ef
        lcoe_ct_kwh = (
            (
                (capex_spez 
                 + RESERVEKRAFTWERKE_PARAMS["opex_fix_eur_kw_a"] * af
                 + opex_var_gesamt_eur_kwh * vlh * ef) / nenner) * 100.0 #Umrechnung auf ct
            if nenner > 0 else float("nan")
        )

        rows.append({
            "Jahr": jahr,
            "Reservekraftwerk Leistung [GW]": round(leistung_gw, 2),
            "Reservekraftwerk Erzeugung [TWh]": round(erzeugung_mwh / 1_000_000.0, 2),
            "Volllaststunden [h/a]": round(vlh, 1),
            "CAPEX spez. [EUR/kW]": round(capex_spez, 2),
            "CAPEX gesamt [Mio. EUR]": round(capex_gesamt_mio_eur, 2),
            "OPEX gesamt/a [Mio. EUR]": round(opex_gesamt_mio_eur, 2),
            "LCOE [ct/kWh]": round(lcoe_ct_kwh, 2),
        })
        leistung_vorjahr_gw=leistung_gw
    return pd.DataFrame(rows)
   
