# Darys Eier

import pandas as pd
import numpy as np
from pathlib import Path
import streamlit as st

# Pfade festlegen
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH_START = BASE_DIR / "data" / "bereinigt" / "Hellbriesen_start.csv"
DATA_PATH_P_WEITER = BASE_DIR / "data" / "bereinigt" / "Hellbriesen_p_weiter.csv"

# Referenzwerte: Mittelwert der Jahresmaxima 2020–2025 in Prozent
# Modellannahme: Peak-Bereich von 90 % des Referenzwerts bis zum Referenzwert.
REFERENZ_MAXIMA = {
    "PV": 53,
    "Onshore": 76.117,
    "Offshore": 89.578
}

ERZEUGUNGSSPALTEN = {
    "PV": "PV [MWh]",
    "Onshore": "Wind Onshore [MWh]",
    "Offshore": "Wind Offshore [MWh]"
}


# ---------- Wahrscheinlichkeitsdaten einlesen ----------
@st.cache_data(show_spinner=False)
def ladeWahrscheinlichkeitsDaten():

    df_P_Start = pd.read_csv(DATA_PATH_START)
    df_P_Weiter = pd.read_csv(
        DATA_PATH_P_WEITER,
        sep=";",
        decimal=",",
        encoding="utf-8-sig",
        float_precision="round_trip"
    )

    return df_P_Start, df_P_Weiter


# ---------- Hellbriesenstatus berechnen ----------
def berechneHellbriesenStatus(
    dfErzeugung, dfPStart, dfPWeiter, zufallsGenerator, erzeuger
):

    dfErzeugung = dfErzeugung.copy()

    # Startwahrscheinlichkeiten: bei Wind sind alle Uhrzeiten
    # innerhalb eines Monats identisch.
    spalte = f"p_start_{erzeuger.lower()}"
    pStart = dfPStart.set_index(["monat", "uhrzeit"])[spalte].to_dict()

    # Fortsetzungswahrscheinlichkeiten für den jeweiligen Erzeuger
    dfWeiterErzeuger = dfPWeiter[dfPWeiter["erzeuger"] == erzeuger]
    pWeiter = dfWeiterErzeuger.set_index(
        ["monat", "dauer_viertelstunden"]
    )["p_weiter"].to_dict()

    # Listen für die Ergebnisse
    hellbriesenStatus = []
    wahrscheinlichkeiten = []
    zufallsZahlen = []

    # Anfangszustand
    hellbriseAktiv = False
    bisherigeDauer = 0
    startMonat = 0

    # Dunkelflaute hat Vorrang (0 = Dunkelflaute aktiv).
    dunkelStatus = dfErzeugung["Dunkelflaute"].to_numpy()

    # PV-Profil in Prozent: vereinfachter Schutz vor nächtlichen Peaks.
    if erzeuger == "PV":
        pvProfil = dfErzeugung["PV"].to_numpy()

    for i, zeitpunkt in enumerate(dfErzeugung["Viertelstunde (Beginn)"]):

        # Datumsformat im Jahresprofil: 01.01. 00:00
        if isinstance(zeitpunkt, str):
            monat = int(zeitpunkt.split(".")[1])
            uhrzeit = zeitpunkt.split()[-1][:5]
        else:
            monat = zeitpunkt.month
            uhrzeit = zeitpunkt.strftime("%H:%M")

        # Keine Hellbrise bei Dunkelflaute oder praktisch fehlender PV.
        if dunkelStatus[i] == 0 or (
            erzeuger == "PV" and pvProfil[i] < 1.0
        ):
            status = 0
            hellbriseAktiv = False
            bisherigeDauer = 0
            startMonat = 0
            wahrscheinlichkeit = 0.0
            zufallsZahl = np.nan  # kein Zufallsentscheid notwendig

        elif hellbriseAktiv:

            wahrscheinlichkeit = pWeiter.get((startMonat, bisherigeDauer), 0.0)
            zufallsZahl = zufallsGenerator.random()

            if zufallsZahl < wahrscheinlichkeit:
                status = 1
                bisherigeDauer += 1
            else:
                status = 0
                hellbriseAktiv = False
                bisherigeDauer = 0
                startMonat = 0

        else:

            wahrscheinlichkeit = pStart[(monat, uhrzeit)]
            zufallsZahl = zufallsGenerator.random()

            if zufallsZahl < wahrscheinlichkeit:
                status = 1
                hellbriseAktiv = True
                bisherigeDauer = 1
                startMonat = monat
            else:
                status = 0

        hellbriesenStatus.append(status)
        wahrscheinlichkeiten.append(wahrscheinlichkeit)
        zufallsZahlen.append(zufallsZahl)

    dfErzeugung[f"Hellbrise {erzeuger}"] = hellbriesenStatus
    dfErzeugung[f"Verwendete Wahrscheinlichkeit {erzeuger}"] = wahrscheinlichkeiten
    dfErzeugung[f"Zufällige Zahl {erzeuger}"] = zufallsZahlen

    return dfErzeugung


# ---------- Erzeugung während Hellbriesen randomisieren ----------
def randomisiereErzeugung(
    dfErzeugung, installierteLeistung, zufallsGenerator, erzeuger,
    maxAenderung=1.0
):

    dfErzeugung = dfErzeugung.copy()

    # Auslastungsgrenzen in Prozent
    maxAuslastung = REFERENZ_MAXIMA[erzeuger]
    minAuslastung = 0.9 * maxAuslastung

    statusArray = dfErzeugung[f"Hellbrise {erzeuger}"].to_numpy()
    spalte = ERZEUGUNGSSPALTEN[erzeuger]
    erzeugung = dfErzeugung[spalte].to_numpy(dtype=float, copy=True)

    auslastung = 0.0
    vorherigeHellbrise = False

    for i in range(len(dfErzeugung)):

        if statusArray[i] == 1:

            if not vorherigeHellbrise:
                # Zufällige Anfangsauslastung innerhalb der Peak-Grenzen
                auslastung = zufallsGenerator.uniform(minAuslastung, maxAuslastung)
            else:
                # Maximal +/- maxAenderung Prozentpunkte pro Viertelstunde
                aenderung = zufallsGenerator.uniform(-maxAenderung, maxAenderung)
                auslastung = np.clip(
                    auslastung + aenderung, minAuslastung, maxAuslastung
                )

            # Prozent * GW * 1000 MW/GW * 0,25 h / 100 = MWh
            erzeugung[i] = auslastung * installierteLeistung * 2.5
            vorherigeHellbrise = True
        else:
            vorherigeHellbrise = False

    dfErzeugung[spalte] = erzeugung

    return dfErzeugung


# ---------- Hauptfunktion Hellbriesensimulation ----------
def simuliereHellbriesen(
    dfErzeugung, leistung_pv, leistung_onshore, leistung_offshore,
    maxAenderung=1.0, seed=42
):

    zufallsGenerator = np.random.default_rng(seed)
    dfPStart, dfPWeiter = ladeWahrscheinlichkeitsDaten()

    installierteLeistungen = {
        "PV": leistung_pv,
        "Onshore": leistung_onshore,
        "Offshore": leistung_offshore
    }

    # Status für alle Erzeuger berechnen
    for erzeuger in installierteLeistungen:
        dfErzeugung = berechneHellbriesenStatus(
            dfErzeugung, dfPStart, dfPWeiter, zufallsGenerator, erzeuger
        )

    # Anschließend die Erzeugung für alle Erzeuger verändern
    for erzeuger, leistung in installierteLeistungen.items():
        dfErzeugung = randomisiereErzeugung(
            dfErzeugung, leistung, zufallsGenerator, erzeuger, maxAenderung
        )

    return dfErzeugung
