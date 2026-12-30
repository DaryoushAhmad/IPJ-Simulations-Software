#kai
#speicherlogikichkomme
#holtmichhierrausundzwarschnell


#zusammenhänge mit: dunkelflautensimulation dary


#informationen: p ist leistung(teilweise auch Fläche über Leistung bei Zeit, bisschen durcheinandergeraten), c ist kapazität, kurz-kurzzeitsspeicher, lang-langzeitspeicher, reserve-reservekraftwerke
#ichliebeleerezeilen:)

#falls wer was ändert: bitte leerzeichen zwischen rechenzeichen machen;) (außer bei einfachen dingen, aber nicht vergessen bei komplexer algorithmik!)

import numpy as np
import pandas as pd






#ausgangsbasis 2026, startwerte
#von diesen werten wird bis zum gewählten zierljahr linear hochskaliert
START_2026={
    "kurz_c_gwh": 20.0, #leistung prüfen
    "kurz_p_gw": 15.0,  #leistung prüfen
    "psw_c_gwh": 40.0,
    "psw_p_gw": 10.1,
    "lang_c_twh": 0.0,
    "lang_laden_p_gw": 0.0,
    "lang_entladen_p_gw": 0.0,
    "reserve_p_gw": 35.0,   ##wert prüfen
}



#gibt df zurück
def simuliere_speicher_jahr(
    df_simulation: pd.DataFrame,
    kurz_c_gwh: float,
    kurz_p_gw: float,
    lang_c_twh: float,
    lang_laden_p_gw: float,
    lang_entladen_p_gw: float,
    reserve_p_gw: float,

    psw_c_gwh: float = 40.0,
    psw_p_gw: float = 10.1,
    n_psw_ges_prozent: float = 78.0,

    n_kurz_ges_prozent: float = 85.0,
    n_lang_laden_prozent: float = 68.4,
    n_lang_entladen_prozent: float = 62.0,
    n_reserve_prozent: float = 62.0,

    co2_faktor_g_kwh: float = 380.0,

    start_kurz_mwh: float = 0.0,
    start_lang_mwh: float = 0.0,
    start_psw_mwh: float = 0.0,
    min_lang_prozent: float = 30.0,
):
    """
    Simuliert kurzzeitspeicher, H2 langeitspeicher und reservekraftwerke im 15min takt für ein jahr.
    stufe 1: kurzzeitspeicher(batterie)
    Stufe 2: Pumpspeicherkraftwerke (psw)
    stufe 3: langzeitspeicher
    stufe 4: reserverkraftwerke
    """


    #kopie anlegen vom ursprünglichen df aus simulation.py
    df=df_simulation.copy()
    n=len(df) #anzahl viertelstunden des jahres

    #eingangsdaten aus simulation.py als numpy array speichern, viel schneller als eigene schleife, sind in MWh!
    ueberschuss = df["Ueberschuss [MWh]"].to_numpy(dtype=np.float64)
    fehlmenge = df["Fehlmenge [MWh]"].to_numpy(dtype=np.float64)



    #einheiten umrechnen in viertelstunden, alles in MWh umrechnen (GW * 1000 * 0.25h = GW * 250)
    kurz_c_mwh = kurz_c_gwh*1000 #in mwh umrechnen
    kurz_p_mwh = kurz_p_gw*250 #in mw und in viertelstunde umrechnen, max. MWh je viertelstunde

    psw_c_mwh = psw_c_gwh * 1000
    psw_p_mwh = psw_p_gw * 250

    lang_c_mwh = lang_c_twh*1000000   #in MWh
    lang_laden_p_mwh = lang_laden_p_gw*250 #in mw in viertelstunde
    lang_entladen_p_mwh = lang_entladen_p_gw*250 #in mwh je viertelstunde

    reserve_p_mwh= reserve_p_gw*250 #in mw in viertelstunde






    #wirkungsgrade als faktor umrechnen von 0 bis 1
    n_kurz_laden_entladen = np.sqrt(n_kurz_ges_prozent/100)
    n_psw_laden_entladen = np.sqrt(n_psw_ges_prozent/100)
    n_lang_laden = n_lang_laden_prozent/100
    n_lang_entladen = n_lang_entladen_prozent/100
    n_reserve = n_reserve_prozent/100

    #leere arrays für ergebnisse erstellen
    ladezustand_kurz=np.zeros(n)
    ladezustand_psw = np.zeros(n)
    ladezustand_lang=np.zeros(n)
    entladen_kurz=np.zeros(n)
    entladen_psw = np.zeros(n)
    entladen_lang=np.zeros(n)      
    reserve=np.zeros(n)
    abregelung_oder_export=np.zeros(n)
    ungedeckt=np.zeros(n)

    #laufvariablen für aktuellen füllstand, füllstand kann nicht größer als kapazität sein; fehlerhandling
    kurz_fuellstand_aktuell = min(start_kurz_mwh, kurz_c_mwh) #nehmen den aktuellen füllstand
    psw_fuellstand_aktuell = min(start_psw_mwh, psw_c_mwh)
    lang_fuellstand_aktuell = min(start_lang_mwh, lang_c_mwh)
    min_lang_mwh = lang_c_mwh * (min_lang_prozent / 100)



#zeitschritt schleife über alle viertelstunden des jahres
    for i in range(n):
        ueberschuss_mwh = ueberschuss[i]
        fehlmenge_mwh = fehlmenge[i]

        #fall 1: überschuss vorhanden,  EE erzeugung > verbrauch
        if(ueberschuss_mwh > 0):
            #1. kurzzeitspeicher laden
            kurz_freier_platz_mwh = kurz_c_mwh - kurz_fuellstand_aktuell #restkapazität die noch in den speicher passt = kapazität-füllstand
            kurz_strombedarf_bis_voll_mwh = kurz_freier_platz_mwh / n_kurz_laden_entladen #wir brauchen mehr strom, als speicher laden kann, da verluste von ca 15%, kurz_strombedarf_voll_mwh ist strommenge, die speicher auf 100% bringt inkl verluste

            kurz_netz_aufnahme_mwh = min(ueberschuss_mwh, kurz_p_mwh, kurz_strombedarf_bis_voll_mwh) #entscheiden was aktuell bottleneck ist
            kurz_fuellstand_aktuell = kurz_fuellstand_aktuell + kurz_netz_aufnahme_mwh * n_kurz_laden_entladen #speicher laden inkl verluste
            ueberschuss_rest_mwh = ueberschuss_mwh - kurz_netz_aufnahme_mwh #überschutz des netzes berechnen, wird in H gespeichert

            #2. pumpspeicher laden
            psw_freier_platz_mwh = psw_c_mwh - psw_fuellstand_aktuell
            psw_strombedarf_bis_voll_mwh = psw_freier_platz_mwh / n_psw_laden_entladen
            psw_netz_aufnahme_mwh = min(ueberschuss_rest_mwh, psw_p_mwh, psw_strombedarf_bis_voll_mwh)
            psw_fuellstand_aktuell = psw_fuellstand_aktuell + psw_netz_aufnahme_mwh * n_psw_laden_entladen
            ueberschuss_rest_mwh = ueberschuss_rest_mwh - psw_netz_aufnahme_mwh





            #3. langzeitspeicher mit restlichen überschuss laden
            lang_freier_platz_mwh = lang_c_mwh - lang_fuellstand_aktuell #restkapazität die noch in den speicher passt
            lang_strombedarf_bis_voll_mwh = lang_freier_platz_mwh / n_lang_laden #strommenge, die speicher aus netz bräuchte, um voll zu laden inkl. verluste

            lang_netz_aufnahme_mwh = min(ueberschuss_rest_mwh, lang_laden_p_mwh, lang_strombedarf_bis_voll_mwh) #entscheiden was aktuell bottleneck ist, durch was ladung begrenzt ist
            lang_fuellstand_aktuell = lang_fuellstand_aktuell + (lang_netz_aufnahme_mwh * n_lang_laden) #speicher laden inkl verluste
            ueberschuss_rest_mwh = ueberschuss_rest_mwh - lang_netz_aufnahme_mwh #überschuss nach H2


            abregelung_oder_export[i] = ueberschuss_rest_mwh


        elif(fehlmenge_mwh>0):
            #zu wenig strom zur verfügung, speicherleistung benötigt, verbrauch > EE erzeugung

            #1. kurzzeitspeicher entladen
            kurz_verfuegbar_netz_mwh = kurz_fuellstand_aktuell * n_kurz_laden_entladen #strommenge, die speicher ans netz abgeben kann inkl verluste
            kurz_netz_abgabe_mwh = min(fehlmenge_mwh, kurz_p_mwh, kurz_verfuegbar_netz_mwh) #entscheiden was aktuell bottleneck ist, wodurch die ladeleistung begrenzt ist

            kurz_fuellstand_aktuell = kurz_fuellstand_aktuell - kurz_netz_abgabe_mwh / n_kurz_laden_entladen #speicher entladen inkl verluste
            fehlmenge_rest_mwh = fehlmenge_mwh - kurz_netz_abgabe_mwh #restliche fehlmenge nach kurzzeitspeicher, es muss langzeitspeicher genutzt werden

            entladen_kurz[i]=kurz_netz_abgabe_mwh


            #2. pumpspeicher entladen
            psw_verfuegbar_netz_mwh = psw_fuellstand_aktuell * n_psw_laden_entladen
            psw_netz_abgabe_mwh = min(fehlmenge_rest_mwh, psw_p_mwh, psw_verfuegbar_netz_mwh)
            psw_fuellstand_aktuell = psw_fuellstand_aktuell - psw_netz_abgabe_mwh / n_psw_laden_entladen
            fehlmenge_rest_mwh = fehlmenge_rest_mwh - psw_netz_abgabe_mwh
            entladen_psw[i] = psw_netz_abgabe_mwh


            #3. langzeitspeicher mit restlicher fehlmenge entladen
            lang_verfuegbar_mwh = max(0.0, lang_fuellstand_aktuell - min_lang_mwh) #alles über kissengas grenze ist nutzbar
            lang_verfuegbar_netz_mwh = lang_verfuegbar_mwh * n_lang_entladen #strommenge, die langzeitspeicher ans netz abgeben kann inkl verluste
            lang_netz_abgabe_mwh = min(fehlmenge_rest_mwh, lang_entladen_p_mwh, lang_verfuegbar_netz_mwh) #entscheiden was aktuell bottleneck ist

            lang_fuellstand_aktuell = lang_fuellstand_aktuell - lang_netz_abgabe_mwh / n_lang_entladen #speicher entladen inkl verluste
            fehlmenge_rest_mwh = fehlmenge_rest_mwh - lang_netz_abgabe_mwh #restliche fehlmenge nach H2, brauchen reservekraftwerke oder import

            entladen_lang[i]=lang_netz_abgabe_mwh


            #3. reservekraftwerke einsetzen und versorgungslücke speichern
            reserve_netz_abgabe_mwh = min(fehlmenge_rest_mwh, reserve_p_mwh) #
            reserve[i] = reserve_netz_abgabe_mwh
            ungedeckt[i] = fehlmenge_rest_mwh - reserve_netz_abgabe_mwh

        #aktuelle füllstände speichern
        ladezustand_kurz[i] = kurz_fuellstand_aktuell
        ladezustand_psw[i] = psw_fuellstand_aktuell
        ladezustand_lang[i] = lang_fuellstand_aktuell



    #ergebnisse in df speichern
    df["Ladezustand Kurzzeitspeicher [MWh]"] = ladezustand_kurz
    if kurz_c_mwh > 0:  #überprüfen, ob speicherkapazität > 0 eingegeben wurde, falls man szenario ohne speicher durchspielen möchte
        df["Ladezustand Kurzzeitspeicher [%]"] = (ladezustand_kurz / kurz_c_mwh) * 100
    else:
        df["Ladezustand Kurzzeitspeicher [%]"] = 0.0



    df["Ladezustand Pumpspeicher [MWh]"] = ladezustand_psw
    if psw_c_mwh > 0:  #überprüfen, ob speicherkapazität > 0 eingegeben wurde, falls man szenario ohne speicher durchspielen möchte
        df["Ladezustand Pumpspeicher [%]"] = (ladezustand_psw / psw_c_mwh) * 100
    else:
        df["Ladezustand Pumpspeicher [%]"] = 0.0
    


    df["Ladezustand Langzeitspeicher [MWh]"] = ladezustand_lang
    if lang_c_mwh > 0:
        df["Ladezustand Langzeitspeicher [%]"] = (ladezustand_lang / lang_c_mwh) * 100
    else:
        df["Ladezustand Langzeitspeicher [%]"] = 0.0


    #als eigene spalten im df speichern
    df["Reservekraftwerke [MWh]"] = reserve
    df["Brennstoff Reserve [MWh]"] = reserve / n_reserve
    df["Abregelung [MWh]"] = abregelung_oder_export
    df["Ungedeckte Last [MWh]"] = ungedeckt
    df["CO2 Emissionen [t]"] = (reserve * 1000 * co2_faktor_g_kwh) / 1000000
    df["Entladen Kurzzeitspeicher [MWh]"]=entladen_kurz
    df["Entladen Pumpspeicher [MWh]"] = entladen_psw
    df["Entladen Langzeitspeicher [MWh]"]=entladen_lang

    #backup spalten mit darys originalwerten, mögl. als referenzen oder beispiele für später
    df["Ueberschuss ohne Speicher [MWh]"] = ueberschuss
    df["Fehlmenge ohne Speicher [MWh]"] = fehlmenge
    df["Restlast ohne Speicher [GW]"] = df["Restlast [GW]"]


    # #darys spalten aktualisieren und überschreiben
    # #gesamte strombereitstellung im netz EE + ausspeisung von batterie + ausspeisung H2 + reserve
    # df["EE_Erzeugung [MWh]"] = (
    #     df["EE_Erzeugung [MWh]"].to_numpy()
    #     + entladen_kurz
    #     + entladen_lang
    #     + reserve
    # )

    # #verbleibender überschuss, was nicht mehr in speicher passt -> abregelung/export)
    # df["Ueberschuss [MWh]"] = abregelung_oder_export

    # #verbleibende fehlmenge, was selbst speicher und reserve nicht decken konnten
    # df["Fehlmenge [MWh]"] = ungedeckt

    # #neue bilanz (positiv = überschuss, negativ = versorgungslücke)
    # df["Bilanz [MWh]"] = abregelung_oder_export - ungedeckt

    # #tatsächlich gedeckter verbrauch im netz
    # df["Direkt genutzt [MWh]"] = df["Verbrauch [MWh]"] - ungedeckt

    # #prozentuale werte neu berechnen
    # df["Erzeugung / Verbrauch [%]"] = df["EE_Erzeugung [MWh]"] / df["Verbrauch [MWh]"] * 100
    # df["Direkte Deckung [%]"] = df["Direkt genutzt [MWh]"] / df["Verbrauch [MWh]"] * 100

    # #verbleibende restlast nach speichern (muss durch reserve gedeckt werden bzw bleibt ungedeckt)
    # df["Restlast [GW]"] = (reserve + ungedeckt) / 250



    # verbleibender überschuss, was nicht mehr in speicher passt -> abregelung/export
    df["Ueberschuss [MWh]"] = abregelung_oder_export

    # verbleibende fehlmenge, was selbst speicher und reserve nicht decken konnten
    df["Fehlmenge [MWh]"] = ungedeckt

    # neue bilanz (positiv = überschuss, negativ = versorgungslücke)
    df["Bilanz [MWh]"] = abregelung_oder_export - ungedeckt

    # Gesamtdeckung inkl. Speicher & Reserve als eigene Spalte
    df["Gesamtdeckung [%]"] = (
        (df["Verbrauch [MWh]"] - ungedeckt) / df["Verbrauch [MWh]"] * 100
    )

    # verbleibende restlast nach speichern (muss durch reserve gedeckt werden bzw bleibt ungedeckt)
    df["Restlast [GW]"] = (reserve + ungedeckt) / 250


    return df






#gibt dictonary zurück
def simuliere_speicher_zeitraum(
    ergebnis_dict: dict,
    zielJahr: int,
    kurz_c_gwh: float,
    kurz_p_gw: float,
    lang_c_twh: float,
    lang_laden_p_gw: float,
    lang_entladen_p_gw: float,
    reserve_p_gw: float,

    psw_c_gwh: float = 40.0,
    psw_p_gw: float = 10.1,
    n_psw_ges_prozent: float = 78.0,

    n_kurz_ges_prozent: float = 85.0,
    n_lang_laden_prozent: float = 68.4,
    n_lang_entladen_prozent: float = 62.0,
    n_reserve_prozent: float = 62.0,
    co2_faktor_g_kwh: float = 380.0,

    start_kurz_prozent: float = 0.0, #startwert für speicher in %
    start_psw_prozent: float = 0.0,  
    start_lang_prozent: float = 0.0, #startwert für speicher in %

    min_lang_prozent=30.0, #h2 speicher nur auf maximal 30% entladen
):
    
    #rechnet alle jahre von 2027 bis zieljahr durch, skaliert von START_2026 hoch und übergibt den füllstand vom 31.12 ans nächste jahr
    

    ergebnis_neu={} #neues dictionary für die fertigen dfs inkl speicherergebnisse anlegen
    gesamt_schritte=zielJahr-2026 #anzahl der jahre zum hochskalieren



    #laufvariablen für jahresstart in MWh
    start_kurz=0.0
    start_psw=0.0
    start_lang=0.0



    


    #alle simulierten jahre chronologisch sortiert durchgehen
    for jahr in sorted(ergebnis_dict.keys()):
        faktor=min(1.0, (jahr-2026)/gesamt_schritte) #ausbaufaktor fürs aktuelle jahr berechnen


        #linear hochskalieren von START_2026 bis zielwert: startwert + (zielwert - startwert) * faktor, zubau erfolgt zum 01.01., zum jahreswechsel

        #prinzip    ->  aktueller_jahreswert = startwert_2026 + (zielwert - startwert_2026) * faktor, also wenn startwert=20, zielwert=100, jahre=4, erstes jahr=40, 2.j.=60, 3.j.=80, 4.j.=100
        #linear hochskalierte jahreswerte
        kurz_c_jahr = START_2026["kurz_c_gwh"] + (kurz_c_gwh - START_2026["kurz_c_gwh"]) * faktor
        kurz_p_jahr = START_2026["kurz_p_gw"] + (kurz_p_gw - START_2026["kurz_p_gw"]) * faktor
        lang_c_jahr = START_2026["lang_c_twh"] + (lang_c_twh - START_2026["lang_c_twh"]) * faktor
        lang_laden_jahr = START_2026["lang_laden_p_gw"] + (lang_laden_p_gw - START_2026["lang_laden_p_gw"]) * faktor
        lang_entladen_jahr = START_2026["lang_entladen_p_gw"] + (lang_entladen_p_gw - START_2026["lang_entladen_p_gw"]) * faktor

        reserve_jahr = START_2026["reserve_p_gw"] + (reserve_p_gw - START_2026["reserve_p_gw"]) * faktor




        #nur im allerersten simulationsjahr optionale vorfüllung, damit im ersten winter direkt H2 bereitsteht------------------------------- wichtig, in UI wert hinterlegen in optional -------------------------------------
        if jahr == min(ergebnis_dict.keys()):
            start_kurz = (kurz_c_jahr * 1000) * (start_kurz_prozent / 100) #GWh * 1.000 = MWh
            start_psw = (psw_c_gwh * 1000) * (start_psw_prozent / 100)
            start_lang = (lang_c_jahr * 1000000) * (start_lang_prozent / 100) #TWh * 1.000.000 = MWh


        df_jahr = simuliere_speicher_jahr( #erste funktion aufrufen für konkretes jahr und ins df speichern
            df_simulation=ergebnis_dict[jahr],
            kurz_c_gwh=kurz_c_jahr,
            kurz_p_gw=kurz_p_jahr,
            lang_c_twh=lang_c_jahr,
            lang_laden_p_gw=lang_laden_jahr,
            lang_entladen_p_gw=lang_entladen_jahr,
            reserve_p_gw=reserve_jahr,
            psw_c_gwh=psw_c_gwh,
            psw_p_gw=psw_p_gw,
            n_psw_ges_prozent=n_psw_ges_prozent,
            n_kurz_ges_prozent=n_kurz_ges_prozent,
            n_lang_laden_prozent=n_lang_laden_prozent,
            n_lang_entladen_prozent=n_lang_entladen_prozent,
            n_reserve_prozent=n_reserve_prozent,
            co2_faktor_g_kwh=co2_faktor_g_kwh,
            start_kurz_mwh=start_kurz,
            start_psw_mwh=start_psw,
            start_lang_mwh=start_lang,
            min_lang_prozent=min_lang_prozent,
        )


        #füllstand vom 31.12. ins nächste jahr mitnehmen
        start_kurz = df_jahr["Ladezustand Kurzzeitspeicher [MWh]"].iloc[-1] #iloc greift auf letzte zeile des dfs zu, also letzte 15min eines jahres
        start_psw = df_jahr["Ladezustand Pumpspeicher [MWh]"].iloc[-1]
        start_lang = df_jahr["Ladezustand Langzeitspeicher [MWh]"].iloc[-1]


        

        #Für Kostenberechnung Rückverstromungsleistung
        df_jahr["H2 Entladen [GW]"]= lang_entladen_jahr
        df_jahr["Batteriespeicher [GW]"] =kurz_p_jahr
        df_jahr["Pumpspeicher [GW]"] = psw_p_gw
        df_jahr["Reservekraftwerk [GW]"]=reserve_jahr

        #dataframe mit jahresschlüssel abspeichern
        ergebnis_neu[jahr] = df_jahr

    return ergebnis_neu


















































