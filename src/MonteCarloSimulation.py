# Darys Eier

import pandas as pd
import numpy as np

from Simulation import simuliere_ee, berechne_kennzahlen
from Speicher import simuliere_speicher_zeitraum


KRITERIEN = ["KlimazielErreicht", "VersorgungGesichert", "Erfolgreich"]


# ---------- Master-Seeds für die einzelnen Durchläufe erzeugen ----------
def generiereMasterSeeds(anzahl, seed=None):

    if not isinstance(anzahl, (int, np.integer)) or anzahl < 1:
        raise ValueError("Anzahl muss eine positive ganze Zahl sein.")

    # Bei gleichem Seed erhalten wir wieder dieselbe Liste für den Szenarienvergleich.
    hauptSeed = np.random.SeedSequence(seed)
    zufallsSeeds = hauptSeed.spawn(int(anzahl))
    masterSeeds = []

    for zufallsSeed in zufallsSeeds:

        # Simulation.py erwartet den Master-Seed als Zahl.
        masterSeed = zufallsSeed.generate_state(1, dtype=np.uint64)[0]
        masterSeeds.append(int(masterSeed))

    return masterSeeds


# ---------- Anzahl und Dauer der Ereignisse berechnen ----------
def berechneEreignisse(statusArray, ereignis):

    anzahl = 0
    gesamtDauer = 0
    bisherigeDauer = 0
    laengsteDauer = 0

    # Aufeinanderfolgende Viertelstunden zählen als ein Ereignis.
    for ereignisAktiv in statusArray:

        if ereignisAktiv:

            if bisherigeDauer == 0:
                anzahl += 1

            bisherigeDauer += 1
            gesamtDauer += 1

            if bisherigeDauer > laengsteDauer:
                laengsteDauer = bisherigeDauer

        else:
            bisherigeDauer = 0

    # Umrechnung von Viertelstunden in Stunden
    return {
        f"{ereignis} Anzahl": anzahl,
        f"{ereignis} Dauer [h]": gesamtDauer / 4,
        f"{ereignis} längste Dauer [h]": laengsteDauer / 4
    }


# ---------- Klimaziel und Versorgungssicherheit überprüfen ----------
def bewerteJahr(jahr, eeAnteil, ungedeckteViertelstunden, reserveAktiv):

    versorgungGesichert = bool(ungedeckteViertelstunden == 0)

    # Für die Zwischenjahre ist kein EE-Ziel festgelegt.
    klimazielErreicht = None
    erfolgreich = None

    if jahr == 2030:
        klimazielErreicht = bool(eeAnteil >= 80)

    elif jahr == 2045:
        # Reservekraftwerke werden aktuell mit Erdgas betrieben.
        klimazielErreicht = bool(eeAnteil >= 100 and not reserveAktiv)

    if klimazielErreicht is not None:
        erfolgreich = klimazielErreicht and versorgungGesichert

    return {
        "KlimazielErreicht": klimazielErreicht,
        "VersorgungGesichert": versorgungGesichert,
        "Erfolgreich": erfolgreich
    }


# ---------- Viertelstundenwerte aus dem Jahresprofil auslesen ----------
def leseJahreswerte(dfSimulation, spalte, jahr):

    jahreswerte = dfSimulation[spalte].to_numpy(dtype=float)

    # Fehlende Werte könnten sonst z.B. eine Versorgungslücke verdecken.
    if len(jahreswerte) == 0 or not np.isfinite(jahreswerte).all():
        raise ValueError(f"{jahr}: Fehlende oder ungültige Daten in {spalte}")

    return jahreswerte


# ---------- Jahreskennzahlen nach der Speichersimulation berechnen ----------
def berechneJahreskennzahlen(df, jahr):

    # Die vier Grundkennzahlen werden bereits in Simulation.py berechnet.
    for spalte in ["Verbrauch [MWh]", "EE_Erzeugung [MWh]", "Direkt genutzt [MWh]"]:
        leseJahreswerte(df, spalte, jahr)

    if df["Verbrauch [MWh]"].sum() <= 0:
        raise ValueError("Jahresverbrauch muss positiv sein.")

    kennzahlen = berechne_kennzahlen(df)
    eeAnteil = kennzahlen["Jahresanteil [%]"]

    ueberschuss = leseJahreswerte(df, "Ueberschuss ohne Speicher [MWh]", jahr)
    fehlmenge = leseJahreswerte(df, "Fehlmenge ohne Speicher [MWh]", jahr)
    abregelung = leseJahreswerte(df, "Abregelung [MWh]", jahr)

    # Versorgung nach Einsatz der Speicher und Reservekraftwerke
    ungedeckteLast = leseJahreswerte(df, "Ungedeckte Last [MWh]", jahr)
    reserve = leseJahreswerte(df, "Reservekraftwerke [MWh]", jahr)
    co2Emissionen = leseJahreswerte(df, "CO2 Emissionen [t]", jahr)

    versorgungsluecke = ungedeckteLast > 0
    reserveAktiv = reserve > 0
    ungedeckteViertelstunden = int(versorgungsluecke.sum())
    ungedeckteEnergie = ungedeckteLast[versorgungsluecke].sum()

    # MWh je Viertelstunde / 0.25 h / 1000 = GW
    maxUngedeckteLeistung = ungedeckteLast[versorgungsluecke].max(initial=0) / 250
    maxReservebedarf = leseJahreswerte(df, "Restlast [GW]", jahr).max()

    jahresKennzahlen = {
        "Jahr": jahr,
        "Verbrauch [TWh]": kennzahlen["Jahresverbrauch [TWh]"],
        "EE-Erzeugung [TWh]": kennzahlen["Jahreserzeugung [TWh]"],
        "EE-Anteil bilanziell [%]": eeAnteil,
        "Direkter Deckungsgrad [%]": kennzahlen["Direkter Deckungsgrad [%]"],
        "Überschuss vor Speicherung [TWh]": ueberschuss.sum() / 1_000_000,
        "Fehlmenge vor Speicherung [TWh]": fehlmenge.sum() / 1_000_000,
        "Abregelung oder Export [TWh]": abregelung.sum() / 1_000_000,
        "Ungedeckte Energie [GWh]": ungedeckteEnergie / 1000,
        "Ungedeckte Viertelstunden": ungedeckteViertelstunden,
        "Ungedeckte Spitzenleistung [GW]": maxUngedeckteLeistung,
        "Maximaler Reservebedarf [GW]": maxReservebedarf,
        "Reserveerzeugung [TWh]": reserve.sum() / 1_000_000,
        "Reservebetrieb [h]": reserveAktiv.sum() / 4,
        "CO2 Reserve [Mt]": co2Emissionen.sum() / 1_000_000
    }

    # Jahreserzeugung der einzelnen Erzeuger
    for erzeuger in ["PV", "Wind Onshore", "Wind Offshore", "Biomasse", "Wasserkraft"]:

        erzeugung = leseJahreswerte(df, f"{erzeuger} [MWh]", jahr)
        jahresKennzahlen[f"{erzeuger} [TWh]"] = erzeugung.sum() / 1_000_000

    # Speicher.py liefert Entladung und Füllstände für beide Speicher.
    for speicherTyp in ["Kurzzeitspeicher", "Pumpspeicher", "Langzeitspeicher"]:

        entladung = leseJahreswerte(df, f"Entladen {speicherTyp} [MWh]", jahr)
        ladezustand = leseJahreswerte(df, f"Ladezustand {speicherTyp} [MWh]", jahr)
        ladezustandProzent = leseJahreswerte(df, f"Ladezustand {speicherTyp} [%]", jahr)

        jahresKennzahlen[f"{speicherTyp} entladen [TWh]"] = entladung.sum() / 1_000_000
        jahresKennzahlen[f"{speicherTyp} Minimum [%]"] = ladezustandProzent.min()
        jahresKennzahlen[f"{speicherTyp} Jahresende [GWh]"] = ladezustand[-1] / 1000

    # Dunkelflaute ist bei 0 aktiv, Hellbrise bei 1.
    dunkelStatus = leseJahreswerte(df, "Dunkelflaute", jahr) == 0
    jahresKennzahlen.update(berechneEreignisse(versorgungsluecke, "Versorgungslücke"))
    jahresKennzahlen.update(berechneEreignisse(dunkelStatus, "Dunkelflaute"))

    # Für jeden Erzeuger die zugehörige Statusspalte aus HellbriesenSimulation.py auswerten.
    for erzeuger in ["PV", "Onshore", "Offshore"]:

        spalte = f"Hellbrise {erzeuger}"
        hellbriesenStatus = leseJahreswerte(df, spalte, jahr) == 1
        jahresKennzahlen.update(berechneEreignisse(hellbriesenStatus, spalte))

    bewertung = bewerteJahr(
        jahr, eeAnteil, ungedeckteViertelstunden, reserveAktiv.any()
    )
    jahresKennzahlen.update(bewertung)

    return jahresKennzahlen


# ---------- CAPEX und OPEX direkt aus Kosten.py übernehmen ----------
def berechneJahreskosten(dfSimulationen, speicher, kostenVariante):

    import Kosten

    if kostenVariante not in ["hoch", "niedrig"]:
        raise ValueError("Kostenvariante muss hoch oder niedrig sein.")

    kostenFunktionen = {
        "PV": Kosten.berechne_pv_kosten_aus_simulation,
        "Wind Onshore": Kosten.berechne_wonshore_kosten_aus_simulation,
        "Wind Offshore": Kosten.berechne_woffshore_kosten_aus_simulation,
        "Biomasse": Kosten.berechne_biomasse_kosten_aus_simulation,
        "Wasserkraft": Kosten.berechne_wasserkraft_kosten_aus_simulation,
        "Batteriespeicher": Kosten.berechne_batteriespeicher_kosten_aus_simulation,
        "GuD-H2": Kosten.berechne_gud_h2_kosten_aus_simulation,
        "Reservekraftwerke": Kosten.berechne_reservekraftwerk_kosten_aus_simulation
    }

    dfJahreskosten = pd.DataFrame(index=sorted(dfSimulationen.keys()))

    for technologie, berechneKosten in kostenFunktionen.items():

        if technologie == "GuD-H2":
            dfKosten = berechneKosten(
                dfSimulationen,
                variante=kostenVariante,
                eta_entladen_prozent=speicher.get("n_lang_entladen_prozent")
            )
        else:
            dfKosten = berechneKosten(dfSimulationen, variante=kostenVariante)

        dfKosten = dfKosten.set_index("Jahr")

        # Bestandskosten und jährliche Betriebskosten getrennt lassen.
        for spalte in ["CAPEX gesamt [Mio. EUR]", "OPEX gesamt/a [Mio. EUR]"]:
            dfJahreskosten[f"{technologie} {spalte}"] = dfKosten[spalte]

    return dfJahreskosten


# ---------- Ergebnisse aller Durchläufe je Szenario und Jahr auswerten ----------
def berechneStatistik(dfMonteCarlo):

    jahresGruppen = dfMonteCarlo.groupby(["Szenario", "Jahr"])
    dfStatistik = jahresGruppen.size().to_frame("Durchläufe")

    # True entspricht 1 und False entspricht 0.
    # Der Mittelwert gibt somit den Anteil der erfolgreichen Durchläufe an.
    for kriterium in KRITERIEN:
        dfStatistik[f"{kriterium} [%]"] = jahresGruppen[kriterium].mean() * 100

    # Nur die berechneten Kennzahlen statistisch auswerten.
    kennzahlen = []
    for spalte in dfMonteCarlo.select_dtypes(include="number").columns:

        if spalte in ["Jahr", "Durchlauf", "MasterSeed"] or spalte in KRITERIEN:
            continue

        kennzahlen.append(spalte)

    jahreswerte = jahresGruppen[kennzahlen]
    dfMittelwert = jahreswerte.mean().add_suffix(" Mittelwert")
    dfP5 = jahreswerte.quantile(0.05).add_suffix(" P5")
    dfMedian = jahreswerte.quantile(0.50).add_suffix(" Median")
    dfP95 = jahreswerte.quantile(0.95).add_suffix(" P95")

    dfStatistik = pd.concat(
        [dfStatistik, dfMittelwert, dfP5, dfMedian, dfP95],
        axis=1
    )

    return dfStatistik.reset_index()


# ---------- Monte-Carlo-Simulation durchführen ----------
def simuliereMonteCarlo(
    simulation,
    speicher,
    anzahl=10,
    *,
    szenario="A",
    seed=None,
    masterSeeds=None,
    kostenVariante=None,
    fortschritt=None
):
    """simulation und speicher enthalten die Eingabeparameter der beiden Simulationen.

    masterSeeds ersetzt die automatische Seed-Auswahl. Optional übernimmt
    kostenVariante="hoch" oder "niedrig" die Kosten der gewählten Variante
    für alle Technologien. Rückgabe: dfMonteCarlo, dfStatistik.
    """

    # Eingaben kopieren, damit die ursprünglichen Einstellungen erhalten bleiben.
    simulation = dict(simulation)
    speicher = dict(speicher)
    zielJahr = simulation["zielJahr"]

    if zielJahr < 2027 or speicher.get("zielJahr", zielJahr) != zielJahr:
        raise ValueError("Gemeinsames Zieljahr ab 2027 erforderlich.")

    # Seed und Zieljahr werden beim Aufruf separat übergeben.
    simulation.pop("seed", None)
    speicher.pop("zielJahr", None)

    if masterSeeds is None:
        masterSeeds = generiereMasterSeeds(anzahl, seed)
    else:
        masterSeeds = [int(masterSeed) for masterSeed in masterSeeds]

    anzahlDurchlaeufe = len(masterSeeds)
    if anzahlDurchlaeufe == 0 or len(set(masterSeeds)) != anzahlDurchlaeufe or min(masterSeeds) < 0:
        raise ValueError("Die Liste braucht eindeutige, nichtnegative Master-Seeds.")

    ergebnisse = []

    for durchlauf, masterSeed in enumerate(masterSeeds, start=1):

        # Erzeugung und Verbrauch von 2027 bis zum Zieljahr berechnen.
        dfSimulationen = simuliere_ee(**simulation, seed=masterSeed)

        # Anschließend Speicher und Reservekraftwerke berücksichtigen.
        dfSimulationen = simuliere_speicher_zeitraum(
            ergebnis_dict=dfSimulationen,
            zielJahr=zielJahr,
            **speicher
        )

        if kostenVariante is not None:
            dfJahreskosten = berechneJahreskosten(dfSimulationen, speicher, kostenVariante)

        for jahr in range(2027, zielJahr + 1):

            dfSimulation = dfSimulationen[jahr]

            # Master-Seed als Text speichern, damit keine Stellen verloren gehen.
            jahresErgebnis = {
                "Szenario": szenario,
                "Durchlauf": durchlauf,
                "MasterSeed": str(masterSeed)
            }

            jahresErgebnis.update(berechneJahreskennzahlen(dfSimulation, jahr))

            if kostenVariante is not None:
                jahresErgebnis.update(dfJahreskosten.loc[jahr].to_dict())

            ergebnisse.append(jahresErgebnis)

        # Nur die Jahresergebnisse für den nächsten Durchlauf behalten.
        del dfSimulation, dfSimulationen

        if fortschritt is not None:
            fortschritt(durchlauf, anzahlDurchlaeufe)

    dfMonteCarlo = pd.DataFrame(ergebnisse)

    # Für Jahre ohne Klimaziel bleibt die Bewertung leer.
    for kriterium in KRITERIEN:
        dfMonteCarlo[kriterium] = dfMonteCarlo[kriterium].astype("boolean")

    dfStatistik = berechneStatistik(dfMonteCarlo)

    return dfMonteCarlo, dfStatistik
