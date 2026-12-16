# ============================================================
# VerbrauchsSimulation.py
#
# Simulation des deutschen Stromverbrauchs
#
# Bestandteile:
#   - Basisstromverbrauch
#   - Wärmepumpen
#   - Elektromobilität (BEV-Pkw)
#
# Alle Verbrauchswerte werden viertelstundengenau
# in MWh berechnet.
#
# ============================================================

import pandas as pd

from pathlib import Path
from functools import lru_cache


# ============================================================
# 1. Grundeinstellungen / Ausgangswerte
# ============================================================

BASIS_JAHR = 2026

# Gesamtstromverbrauch 2026 [TWh]
# BDEW/ZSW: vorläufiger Bruttostromverbrauch 2026
# Achtung: Bruttostromverbrauch != SMARD-Netzlast
GESAMTVERBRAUCH_START_TWH = 524.1

# Wärmepumpenbestand Ende 2025 / Anfang 2026
# Quelle: Bundesverband Wärmepumpe (BWP)
WP_BESTAND_START = 1_900_000

# Batterieelektrische Pkw am 01.01.2026
# Quelle: Kraftfahrt-Bundesamt (KBA)
# Keine Lkw, Busse oder Plug-in-Hybride
EM_BESTAND_START = 2_034_260


# ============================================================
# 2. Dateipfade
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH_WP = (
    BASE_DIR
    / "data"
    / "bereinigt"
    / "WP_Gesamtprofil.csv"
)

DATA_PATH_EM = (
    BASE_DIR
    / "data"
    / "bereinigt"
    / "EM_Gesamtprofil.csv"
)


# ============================================================
# 3. Verbrauchsprofile laden
# ============================================================

@lru_cache(maxsize=1)
def lade_verbrauchsprofile():

    # Wärmepumpenprofil
    dfWP = pd.read_csv(
        DATA_PATH_WP,
        sep=";",
        decimal=",",
        encoding="utf-8-sig"
    )

    # Elektromobilitätsprofile
    dfEM = pd.read_csv(
        DATA_PATH_EM,
        sep=";",
        decimal=",",
        encoding="utf-8-sig"
    )

    return dfWP, dfEM


# ============================================================
# 4. Lineare Entwicklung
# ============================================================

def lineare_entwicklung(
    startWert,
    zielWert,
    jahr,
    zielJahr
):

    if zielJahr <= BASIS_JAHR:
        raise ValueError(
            "Das Zieljahr muss größer als 2026 sein."
        )

    if not BASIS_JAHR <= jahr <= zielJahr:
        raise ValueError(
            "Simulationsjahr liegt außerhalb "
            "des Simulationszeitraums."
        )

    steigung = (
        (zielWert - startWert)
        / (zielJahr - BASIS_JAHR)
    )

    aktuellerWert = (
        startWert
        + (jahr - BASIS_JAHR) * steigung
    )

    return aktuellerWert


# ============================================================
# 5. Hauptfunktion: Verbrauch simulieren
# ============================================================

def simuliere_verbrauch(
    df,
    jahr,
    zielJahr,
    verbrauchsReferenzJahr,

    # Gesamtstromverbrauch im Zieljahr [TWh]
    gesamtVerbrauchZiel_TWh,

    # Wärmepumpen
    wpBestandZiel,
    wpVerbrauch_kWh,

    # Elektromobilität
    emBestandZiel,
    emVerbrauch_kWh,

    # Gewichtung der EM-Lastprofile [%]
    gewichtImmediate,
    gewichtBalanced,
    gewichtHome,
    gewichtNight
):

    """
    Simuliert den Stromverbrauch für ein Simulationsjahr.

    Der Nutzer gibt den GESAMTVERBRAUCH inklusive
    Wärmepumpen und Elektromobilität vor.

    Intern werden WP und EM vom Gesamtverbrauch
    abgezogen, um den Basisverbrauch zu bestimmen.

    Anschließend werden alle drei Verbrauchsarten
    mit ihren jeweiligen Lastprofilen verteilt.

    Der übergebene DataFrame wird ergänzt und
    anschließend zurückgegeben.

    Einheit der Verbrauchsspalten: MWh
    """

    # --------------------------------------------------------
    # 1. Eingaben überprüfen
    # --------------------------------------------------------

    gewichte = [
        gewichtImmediate,
        gewichtBalanced,
        gewichtHome,
        gewichtNight
    ]

    if any(w < 0 or w > 100 for w in gewichte):
        raise ValueError(
            "EM-Gewichtungen müssen zwischen "
            "0 und 100 Prozent liegen."
        )

    if abs(sum(gewichte) - 100) > 0.000001:
        raise ValueError(
            "Die Gewichtungen der vier EM-Profile "
            "müssen zusammen 100 Prozent ergeben."
        )

    eingaben = [
        gesamtVerbrauchZiel_TWh,
        wpBestandZiel,
        wpVerbrauch_kWh,
        emBestandZiel,
        emVerbrauch_kWh
    ]

    if any(wert < 0 for wert in eingaben):
        raise ValueError(
            "Bestände und Verbrauchswerte "
            "dürfen nicht negativ sein."
        )

    # --------------------------------------------------------
    # 2. Lastprofile laden
    # --------------------------------------------------------

    dfWP, dfEM = lade_verbrauchsprofile()

    if not (
        len(df) == len(dfWP) == len(dfEM) == 35040
    ):
        raise ValueError(
            "Alle Profile müssen genau "
            "35.040 Viertelstunden enthalten."
        )

    # --------------------------------------------------------
    # 3. Zeitachsen überprüfen
    # --------------------------------------------------------

    zeitBasis = (
        df["Viertelstunde (Beginn)"]
        .astype(str)
        .str.strip()
        .reset_index(drop=True)
    )

    zeitWP = (
        dfWP["Kalenderzeit_UTC"]
        .astype(str)
        .str.strip()
        .reset_index(drop=True)
    )

    zeitEM = (
        dfEM["Kalenderzeit"]
        .astype(str)
        .str.strip()
        .reset_index(drop=True)
    )

    if not (
        zeitBasis.equals(zeitWP)
        and zeitBasis.equals(zeitEM)
    ):
        raise ValueError(
            "Die Zeitachsen der Verbrauchsprofile "
            "stimmen nicht überein."
        )

    # --------------------------------------------------------
    # 4. Gesamtstromverbrauch entwickeln
    # --------------------------------------------------------

    gesamtVerbrauch_TWh = lineare_entwicklung(
        GESAMTVERBRAUCH_START_TWH,
        gesamtVerbrauchZiel_TWh,
        jahr,
        zielJahr
    )

    # --------------------------------------------------------
    # 5. Wärmepumpenbestand entwickeln
    # --------------------------------------------------------

    wpBestand = lineare_entwicklung(
        WP_BESTAND_START,
        wpBestandZiel,
        jahr,
        zielJahr
    )

    # Jährlicher WP-Stromverbrauch [TWh]
    # 1 TWh = 1.000.000.000 kWh

    wpVerbrauch_TWh = (
        wpBestand * wpVerbrauch_kWh
    ) / 1_000_000_000

    # --------------------------------------------------------
    # 6. Elektromobilitätsbestand entwickeln
    # --------------------------------------------------------

    emBestand = lineare_entwicklung(
        EM_BESTAND_START,
        emBestandZiel,
        jahr,
        zielJahr
    )

    # Jährlicher EM-Stromverbrauch [TWh]

    emVerbrauch_TWh = (
        emBestand * emVerbrauch_kWh
    ) / 1_000_000_000

    # --------------------------------------------------------
    # 7. Basisstromverbrauch berechnen
    # --------------------------------------------------------

    # Der Gesamtverbrauch enthält bereits
    # Wärmepumpen und Elektromobilität.

    basisVerbrauch_TWh = (
        gesamtVerbrauch_TWh
        - wpVerbrauch_TWh
        - emVerbrauch_TWh
    )

    # Plausibilitätsprüfung
    if basisVerbrauch_TWh < 0:
        raise ValueError(
            f"Negativer Basisverbrauch im Jahr {jahr}. "
            "Der Gesamtverbrauch ist kleiner als "
            "der WP- und EM-Verbrauch zusammen."
        )

    # --------------------------------------------------------
    # 8. EM-Lastprofile gewichten
    # --------------------------------------------------------

    emProfil = (
        dfEM["EM_Immediate_Anteil_Prozent"]
        * gewichtImmediate / 100

        + dfEM["EM_Balanced_Anteil_Prozent"]
        * gewichtBalanced / 100

        + dfEM["EM_Home_Anteil_Prozent"]
        * gewichtHome / 100

        + dfEM["EM_Night_Anteil_Prozent"]
        * gewichtNight / 100
    )

    # --------------------------------------------------------
    # 9. Basis- und Wärmepumpenprofil auswählen
    # --------------------------------------------------------

    basisProfilSpalte = (
        f"Verbrauch {verbrauchsReferenzJahr}"
    )

    if basisProfilSpalte not in df.columns:
        raise ValueError(
            f"Verbrauchsprofil '{basisProfilSpalte}' "
            "nicht vorhanden."
        )

    basisProfil = df[basisProfilSpalte]

    wpProfil = dfWP["WP_Anteil_Prozent"]

    # --------------------------------------------------------
    # 10. Profilwerte validieren
    # --------------------------------------------------------

    profile = {
        "Basisverbrauch": basisProfil,
        "Wärmepumpen": wpProfil,
        "Elektromobilität": emProfil
    }

    for name, profil in profile.items():

        if profil.isna().any():
            raise ValueError(
                f"Profil '{name}' enthält fehlende Werte."
            )

        if (profil < 0).any():
            raise ValueError(
                f"Profil '{name}' enthält negative Werte."
            )

        if abs(profil.sum() - 100) > 0.001:
            raise ValueError(
                f"Profil '{name}' ist nicht "
                "auf 100 Prozent normiert."
            )

    # --------------------------------------------------------
    # 11. Profile auf Viertelstunden verteilen
    # --------------------------------------------------------

    # 1 TWh = 1.000.000 MWh
    #
    # Die Profile enthalten Prozentwerte.
    # Deshalb wird jeweils durch 100 geteilt.

    # Verwendung von NumPy-Arrays verhindert
    # unerwünschte Indexausrichtung in Pandas.

    basisProfil = basisProfil.to_numpy()
    wpProfil = wpProfil.to_numpy()
    emProfil = emProfil.to_numpy()

    # --------------------------------------------------------
    # 12. Basisverbrauch berechnen
    # --------------------------------------------------------

    df["Basisverbrauch [MWh]"] = (
        basisVerbrauch_TWh
        * 1_000_000
        * basisProfil / 100
    )

    # --------------------------------------------------------
    # 13. Wärmepumpenverbrauch berechnen
    # --------------------------------------------------------

    df["WP Verbrauch [MWh]"] = (
        wpVerbrauch_TWh
        * 1_000_000
        * wpProfil / 100
    )

    # --------------------------------------------------------
    # 14. Elektromobilitätsverbrauch berechnen
    # --------------------------------------------------------

    df["EM Verbrauch [MWh]"] = (
        emVerbrauch_TWh
        * 1_000_000
        * emProfil / 100
    )

    # --------------------------------------------------------
    # 15. Gesamtverbrauch berechnen
    # --------------------------------------------------------

    df["Verbrauch [MWh]"] = (
        df["Basisverbrauch [MWh]"]
        + df["WP Verbrauch [MWh]"]
        + df["EM Verbrauch [MWh]"]
    )

    # --------------------------------------------------------
    # 16. Zusätzliche Informationen speichern
    # --------------------------------------------------------

    df["WP Bestand"] = wpBestand

    df["EM Bestand"] = emBestand

    df["Basisverbrauch [TWh/Jahr]"] = (
        basisVerbrauch_TWh
    )

    df["WP Verbrauch [TWh/Jahr]"] = (
        wpVerbrauch_TWh
    )

    df["EM Verbrauch [TWh/Jahr]"] = (
        emVerbrauch_TWh
    )

    df["Gesamtverbrauch [TWh/Jahr]"] = (
        gesamtVerbrauch_TWh
    )

    # --------------------------------------------------------
    # 17. Validierung des Gesamtverbrauchs
    # --------------------------------------------------------

    berechneterVerbrauch_TWh = (
        df["Verbrauch [MWh]"].sum()
        / 1_000_000
    )

    # Vergleich mit vorgegebenem Jahresverbrauch

    if abs(
        berechneterVerbrauch_TWh
        - gesamtVerbrauch_TWh
    ) > 0.001:

        raise ValueError(
            "Der berechnete Jahresverbrauch "
            "stimmt nicht mit dem vorgegebenen "
            "Gesamtverbrauch überein."
        )

    # --------------------------------------------------------
    # 18. DataFrame zurückgeben
    # --------------------------------------------------------

    return df