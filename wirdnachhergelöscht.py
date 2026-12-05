import numpy as np
import pandas as pd


def simuliere_speicher_jahr(
    df_sim,
    kurz_kapazitaet_gwh,
    kurz_leistung_gw,
    lang_kapazitaet_twh,
    lang_laden_gw,
    lang_entladen_gw,
    reserve_leistung_gw,
    eta_kurz_ges=85.0,
    eta_lang_laden=68.4,
    eta_lang_entladen=62.0,
    co2_faktor=380.0,
    start_kurz_mwh=0.0,
    start_lang_mwh=0.0,
):
    df = df_sim.copy()
    n = len(df)

    # Spalten als einfache Arrays holen (damit die Schleife schnell läuft)
    ueberschuss = df["Ueberschuss [MWh]"].to_numpy()
    fehlmenge = df["Fehlmenge [MWh]"].to_numpy()

    # Alles auf MWh pro 15 Minuten umrechnen (GW * 1000 * 0.25h = GW * 250)
    cap_kurz = kurz_kapazitaet_gwh * 1000
    max_kurz_step = kurz_leistung_gw * 250

    cap_lang = lang_kapazitaet_twh * 1000000
    max_lang_laden = lang_laden_gw * 250
    max_lang_entladen = lang_entladen_gw * 250

    max_reserve = reserve_leistung_gw * 250

    # Wirkungsgrade als Faktor (0 bis 1)
    eta_kurz_ein = np.sqrt(eta_kurz_ges / 100)
    eta_kurz_aus = eta_kurz_ein
    eta_lang_ein = eta_lang_laden / 100
    eta_lang_aus = eta_lang_entladen / 100

    # Leere Arrays für die Ergebnisse
    soc_kurz = np.zeros(n)
    soc_lang = np.zeros(n)
    reserve = np.zeros(n)
    abregelung = np.zeros(n)
    ungedeckt = np.zeros(n)

    aktuell_kurz = min(start_kurz_mwh, cap_kurz)
    aktuell_lang = min(start_lang_mwh, cap_lang)

    for i in range(n):
        u = ueberschuss[i]
        f = fehlmenge[i]

        if u > 0:
            # HIER KOMMT DEIN CODE FÜR ÜBERSCHUSS REIN:
            # 1. Kurzzeitspeicher laden -> Restüberschuss berechnen
            # 2. Langzeitspeicher (H2) laden -> Restüberschuss berechnen
            # 3. Rest in abregelung[i] speichern
            pass

        elif f > 0:
            # HIER KOMMT DEIN CODE FÜR FEHLMENGE REIN:
            # 1. Kurzzeitspeicher entladen -> Restfehlmenge berechnen
            # 2. Langzeitspeicher (H2) entladen -> Restfehlmenge berechnen
            # 3. Reservekraftwerke einsetzen -> Rest in ungedeckte_last[i]
            pass

        soc_kurz[i] = aktuell_kurz
        soc_lang[i] = aktuell_lang

    # Neue Spalten ans DataFrame hängen
    df["SoC Kurzzeit [MWh]"] = soc_kurz
    df["SoC Langzeit [MWh]"] = soc_lang
    df["Reservekraftwerke [MWh]"] = reserve
    df["Abregelung [MWh]"] = abregelung
    df["Ungedeckte Last [MWh]"] = ungedeckte
    df["CO2 Emissionen [t]"] = (reserve * 1000 * co2_faktor) / 1000000

    return df


def simuliere_speicher_zeitraum(
    ergebnis_dict,
    zielJahr,
    kurz_kapazitaet_gwh,
    kurz_leistung_gw,
    lang_kapazitaet_twh,
    lang_laden_gw,
    lang_entladen_gw,
    reserve_leistung_gw,
    eta_kurz_ges=85.0,
    eta_lang_laden=68.4,
    eta_lang_entladen=62.0,
    co2_faktor=380.0,
):
    ergebnis_neu = {}
    gesamt_schritte = max(1, zielJahr - 2026)

    start_kurz = 0.0
    start_lang = (lang_kapazitaet_twh * 1000000) * 0.25  # 25 % Startfüllstand H2

    for jahr in sorted(ergebnis_dict.keys()):
        faktor = min(1.0, (jahr - 2026) / gesamt_schritte)

        # Linearer Ausbau von 0 auf Zielwert (genau wie in Simulation.py)
        df_jahr = simuliere_speicher_jahr(
            df_sim=ergebnis_dict[jahr],
            kurz_kapazitaet_gwh=kurz_kapazitaet_gwh * faktor,
            kurz_leistung_gw=kurz_leistung_gw * faktor,
            lang_kapazitaet_twh=lang_kapazitaet_twh * faktor,
            lang_laden_gw=lang_laden_gw * faktor,
            lang_entladen_gw=lang_entladen_gw * faktor,
            reserve_leistung_gw=reserve_leistung_gw * faktor,
            eta_kurz_ges=eta_kurz_ges,
            eta_lang_laden=eta_lang_laden,
            eta_lang_entladen=eta_lang_entladen,
            co2_faktor=co2_faktor,
            start_kurz_mwh=start_kurz,
            start_lang_mwh=start_lang,
        )

        # Füllstand vom 31.12. ins nächste Jahr mitnehmen
        start_kurz = df_jahr["SoC Kurzzeit [MWh]"].iloc[-1]
        start_lang = df_jahr["SoC Langzeit [MWh]"].iloc[-1]

        ergebnis_neu[jahr] = df_jahr

    return ergebnis_neu