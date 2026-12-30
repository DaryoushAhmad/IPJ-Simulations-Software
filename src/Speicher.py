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
#von diesen werten wird bis zum gewählten zieljahr linear hochskaliert
START_2026 = {
    "kurz_c_gwh": 20.0, #leistung prüfen
    "kurz_p_gw": 15.0,  #leistung prüfen
    "psw_c_gwh": 40.0,
    "psw_p_gw": 10.1,
    "lang_c_twh": 0.0,
    "lang_laden_p_gw": 0.0,
    "lang_entladen_p_gw": 0.0,
    "reserve_p_gw": 35.0,   ##wert prüfen
}











#hilfsfunktion 1: rechnet die normale kaskade für ein jahr durch (mit oder ohne vorladen)
def simuliere_kaskade(
    ueberschuss,
    fehlmenge,
    kurz_c_mwh,
    kurz_p_mwh,
    psw_c_mwh,
    psw_p_mwh,
    lang_c_mwh,
    lang_laden_p_mwh,
    lang_entladen_p_mwh,
    reserve_p_mwh,
    n_kurz_laden_entladen,
    n_psw_laden_entladen,
    n_lang_laden,
    n_lang_entladen,
    start_kurz_mwh,
    start_psw_mwh,
    start_lang_mwh,
    min_lang_mwh,
    sperre_kurz_mwh=None,
    vorlade_ziel_mwh=None,
    vorladen_mit_reserve=True,
):
    n = len(ueberschuss)

    #leere arrays für ergebnisse erstellen
    ladezustand_kurz = np.zeros(n)
    ladezustand_psw = np.zeros(n)
    ladezustand_lang = np.zeros(n)
    entladen_kurz = np.zeros(n)
    entladen_psw = np.zeros(n)
    entladen_lang = np.zeros(n)
    reserve = np.zeros(n)
    abregelung_oder_export = np.zeros(n)
    ungedeckt = np.zeros(n)
    vorladen_h2 = np.zeros(n)
    vorladen_reserve = np.zeros(n)

    #laufvariablen für aktuellen füllstand, füllstand kann nicht größer als kapazität sein; fehlerhandling
    kurz_fuellstand_aktuell = min(start_kurz_mwh, kurz_c_mwh)
    psw_fuellstand_aktuell = min(start_psw_mwh, psw_c_mwh)
    lang_fuellstand_aktuell = min(start_lang_mwh, lang_c_mwh)


    #zeitschritt schleife über alle viertelstunden des jahres
    for i in range(n):
        ueberschuss_mwh = ueberschuss[i]
        fehlmenge_mwh = fehlmenge[i]
        kurz_netz_aufnahme_mwh = 0.0

        #fall 1: überschuss vorhanden, EE erzeugung > verbrauch
        if ueberschuss_mwh > 0:
            #1. kurzzeitspeicher laden
            kurz_freier_platz_mwh = kurz_c_mwh - kurz_fuellstand_aktuell
            kurz_strombedarf_bis_voll_mwh = kurz_freier_platz_mwh / n_kurz_laden_entladen

            kurz_netz_aufnahme_mwh = min(ueberschuss_mwh, kurz_p_mwh, kurz_strombedarf_bis_voll_mwh)
            kurz_fuellstand_aktuell = kurz_fuellstand_aktuell + (kurz_netz_aufnahme_mwh * n_kurz_laden_entladen)
            ueberschuss_rest_mwh = ueberschuss_mwh - kurz_netz_aufnahme_mwh

            #2. pumpspeicher laden
            psw_freier_platz_mwh = psw_c_mwh - psw_fuellstand_aktuell
            psw_strombedarf_bis_voll_mwh = psw_freier_platz_mwh / n_psw_laden_entladen
            psw_netz_aufnahme_mwh = min(ueberschuss_rest_mwh, psw_p_mwh, psw_strombedarf_bis_voll_mwh)
            psw_fuellstand_aktuell = psw_fuellstand_aktuell + (psw_netz_aufnahme_mwh * n_psw_laden_entladen)
            ueberschuss_rest_mwh = ueberschuss_rest_mwh - psw_netz_aufnahme_mwh

            #3. langzeitspeicher mit restlichem überschuss laden
            lang_freier_platz_mwh = lang_c_mwh - lang_fuellstand_aktuell
            lang_strombedarf_bis_voll_mwh = lang_freier_platz_mwh / n_lang_laden

            lang_netz_aufnahme_mwh = min(ueberschuss_rest_mwh, lang_laden_p_mwh, lang_strombedarf_bis_voll_mwh)
            lang_fuellstand_aktuell = lang_fuellstand_aktuell + (lang_netz_aufnahme_mwh * n_lang_laden)
            ueberschuss_rest_mwh = ueberschuss_rest_mwh - lang_netz_aufnahme_mwh

            abregelung_oder_export[i] = ueberschuss_rest_mwh




        elif fehlmenge_mwh > 0:
            #zu wenig strom zur verfügung, speicherleistung benötigt, verbrauch > EE erzeugung

            #1 kurzzeitspeicher entladen (nur oberhalb der entladesperre, damit vorgeladener puffer nicht sofort wieder rausgeht)
            if sperre_kurz_mwh is not None:
                aktuelle_sperre_mwh = sperre_kurz_mwh[i]
            else:
                aktuelle_sperre_mwh = 0.0

            kurz_verfuegbar_mwh = max(0.0, kurz_fuellstand_aktuell - aktuelle_sperre_mwh)
            kurz_verfuegbar_netz_mwh = kurz_verfuegbar_mwh * n_kurz_laden_entladen
            kurz_netz_abgabe_mwh = min(fehlmenge_mwh, kurz_p_mwh, kurz_verfuegbar_netz_mwh)

            kurz_fuellstand_aktuell = max(0.0, kurz_fuellstand_aktuell - (kurz_netz_abgabe_mwh / n_kurz_laden_entladen))
            fehlmenge_rest_mwh = fehlmenge_mwh - kurz_netz_abgabe_mwh


            #2 pumpspeicher entladen
            psw_verfuegbar_netz_mwh = psw_fuellstand_aktuell * n_psw_laden_entladen
            psw_netz_abgabe_mwh = min(fehlmenge_rest_mwh, psw_p_mwh, psw_verfuegbar_netz_mwh)
            psw_fuellstand_aktuell = max(0.0, psw_fuellstand_aktuell - (psw_netz_abgabe_mwh / n_psw_laden_entladen))
            fehlmenge_rest_mwh = fehlmenge_rest_mwh - psw_netz_abgabe_mwh
            entladen_psw[i] = psw_netz_abgabe_mwh


            #3 langzeitspeicher mit restlicher fehlmenge entladen
            lang_verfuegbar_mwh = max(0.0, lang_fuellstand_aktuell - min_lang_mwh) #alles über kissengas grenze ist nutzbar
            lang_verfuegbar_netz_mwh = lang_verfuegbar_mwh * n_lang_entladen
            lang_netz_abgabe_mwh = min(fehlmenge_rest_mwh, lang_entladen_p_mwh, lang_verfuegbar_netz_mwh)

            lang_fuellstand_aktuell = max(0.0, lang_fuellstand_aktuell - (lang_netz_abgabe_mwh / n_lang_entladen))
            fehlmenge_rest_mwh = fehlmenge_rest_mwh - lang_netz_abgabe_mwh
            entladen_lang[i] = lang_netz_abgabe_mwh


            #4a reservekraftwerke einsetzen
            reserve_netz_abgabe_mwh = min(fehlmenge_rest_mwh, reserve_p_mwh)
            reserve[i] = reserve_netz_abgabe_mwh
            ungedeckt_rest_mwh = fehlmenge_rest_mwh - reserve_netz_abgabe_mwh


            #4b peak-entladung: wenn trotz reserve noch last fehlt, wird die entladesperre der batterie aufgehoben
            kurz_peak_abgabe_mwh = 0.0
            if ungedeckt_rest_mwh > 0 and kurz_fuellstand_aktuell > 0:
                kurz_p_rest_mwh = max(0.0, kurz_p_mwh - kurz_netz_abgabe_mwh)
                kurz_peak_verfuegbar_netz_mwh = kurz_fuellstand_aktuell * n_kurz_laden_entladen
                kurz_peak_abgabe_mwh = min(ungedeckt_rest_mwh, kurz_p_rest_mwh, kurz_peak_verfuegbar_netz_mwh)

                kurz_fuellstand_aktuell = max(0.0, kurz_fuellstand_aktuell - (kurz_peak_abgabe_mwh / n_kurz_laden_entladen))
                ungedeckt_rest_mwh = ungedeckt_rest_mwh - kurz_peak_abgabe_mwh

            entladen_kurz[i] = kurz_netz_abgabe_mwh + kurz_peak_abgabe_mwh
            ungedeckt[i] = ungedeckt_rest_mwh


        #4c just-in-time vorladen für kommende spitzen (nur im 2. durchlauf aktiv)
        if vorlade_ziel_mwh is not None and vorlade_ziel_mwh[i] > 0:
            ziel_mwh = min(vorlade_ziel_mwh[i], kurz_c_mwh)

            #nur vorladen, wenn die batterie gerade nicht entlädt, keine lücke aktiv ist und noch unter dem ziel liegt
            if entladen_kurz[i] == 0 and ungedeckt[i] == 0 and kurz_fuellstand_aktuell < (ziel_mwh - 0.000001):
                kurz_p_frei_mwh = max(0.0, kurz_p_mwh - kurz_netz_aufnahme_mwh)
                kurz_bedarf_netz_mwh = (ziel_mwh - kurz_fuellstand_aktuell) / n_kurz_laden_entladen

                #priorität 1 (nach EE-überschuss): freie H2-rückverstromung nutzen (100 % EE)
                if kurz_p_frei_mwh > 0 and kurz_bedarf_netz_mwh > 0:
                    lang_p_frei_mwh = max(0.0, lang_entladen_p_mwh - entladen_lang[i])
                    lang_verfuegbar_mwh = max(0.0, lang_fuellstand_aktuell - min_lang_mwh)
                    lang_verfuegbar_netz_mwh = lang_verfuegbar_mwh * n_lang_entladen

                    vorladen_h2_mwh = min(kurz_p_frei_mwh, kurz_bedarf_netz_mwh, lang_p_frei_mwh, lang_verfuegbar_netz_mwh)
                    if vorladen_h2_mwh > 0:
                        kurz_fuellstand_aktuell = min(kurz_c_mwh, kurz_fuellstand_aktuell + (vorladen_h2_mwh * n_kurz_laden_entladen))
                        lang_fuellstand_aktuell = max(0.0, lang_fuellstand_aktuell - (vorladen_h2_mwh / n_lang_entladen))
                        entladen_lang[i] = entladen_lang[i] + vorladen_h2_mwh
                        vorladen_h2[i] = vorladen_h2_mwh

                        kurz_p_frei_mwh = kurz_p_frei_mwh - vorladen_h2_mwh
                        kurz_bedarf_netz_mwh = max(0.0, (ziel_mwh - kurz_fuellstand_aktuell) / n_kurz_laden_entladen)

                #priorität 2: freie erdgas-reserve nutzen (nur bis 2044 erlaubt, ab 2045 gesperrt)
                if vorladen_mit_reserve and kurz_p_frei_mwh > 0 and kurz_bedarf_netz_mwh > 0:
                    reserve_frei_mwh = max(0.0, reserve_p_mwh - reserve[i])
                    vorladen_res_mwh = min(kurz_p_frei_mwh, kurz_bedarf_netz_mwh, reserve_frei_mwh)

                    if vorladen_res_mwh > 0:
                        kurz_fuellstand_aktuell = min(kurz_c_mwh, kurz_fuellstand_aktuell + (vorladen_res_mwh * n_kurz_laden_entladen))
                        reserve[i] = reserve[i] + vorladen_res_mwh
                        vorladen_reserve[i] = vorladen_res_mwh







        #aktuelle füllstände speichern
        ladezustand_kurz[i] = kurz_fuellstand_aktuell
        ladezustand_psw[i] = psw_fuellstand_aktuell
        ladezustand_lang[i] = lang_fuellstand_aktuell


    return (
        ladezustand_kurz,
        ladezustand_psw,
        ladezustand_lang,
        entladen_kurz,
        entladen_psw,
        entladen_lang,
        reserve,
        abregelung_oder_export,
        ungedeckt,
        vorladen_h2,
        vorladen_reserve,
    )









#hilfsfunktion 2 -> rechnet rückwärts aus, wann genau wie viel energie in der batterie bereitstehen muss (just-in-time)
def berechne_vorlade_puffer(
    ueberschuss,
    fehlmenge,
    entladen_kurz_pass1,
    entladen_psw_pass1,
    ladezustand_lang_pass1,
    ungedeckt_pass1,
    kurz_c_mwh,
    kurz_p_mwh,
    lang_entladen_p_mwh,
    reserve_p_mwh,
    n_kurz_laden_entladen,
    n_lang_entladen,
    min_lang_mwh,
    lookahead_stunden,
    vorladen_mit_reserve,
):
    n = len(ungedeckt_pass1)
    sperre_kurz_mwh = np.zeros(n)
    vorlade_ziel_mwh = np.zeros(n)

    max_vorlauf_schritte = int(lookahead_stunden * 4) #stunden in viertelstunden umrechnen
    bedarf_ende_mwh = 0.0
    schritte_seit_luecke = max_vorlauf_schritte + 1


    #rückwärts von hinten nach vorne durch das jahr gehen
    for i in range(n - 1, -1, -1):

        #fall A: im 1. durchlauf gab es hier eine echte versorgungslücke
        if ungedeckt_pass1[i] > 0:
            schritte_seit_luecke = 0

            #wie viel kann die batterie in dieser spitze zusätzlich liefern?
            kurz_p_frei_mwh = max(0.0, kurz_p_mwh - entladen_kurz_pass1[i])
            zusatz_netz_mwh = min(ungedeckt_pass1[i], kurz_p_frei_mwh)

            #benötigte energie IM speicher (inkl. entladeverlust) aufaddieren, aber maximal bis speicherkapazität
            bedarf_start_mwh = min(
                kurz_c_mwh,
                bedarf_ende_mwh + (zusatz_netz_mwh / n_kurz_laden_entladen)
            )

            #während der spitze wird nicht vorgeladen, sondern der puffer für die peak-entladung geschützt
            sperre_kurz_mwh[i] = bedarf_start_mwh
            vorlade_ziel_mwh[i] = 0.0
            bedarf_ende_mwh = bedarf_start_mwh


        #fall B: keine lücke, aber wir brauchen für eine spätere spitze noch energie in der batterie
        elif bedarf_ende_mwh > 0:
            schritte_seit_luecke = schritte_seit_luecke + 1

            #wenn der prognosehorizont (z. b. 48 h) erreicht ist, nicht noch weiter zurückplanen
            if schritte_seit_luecke > max_vorlauf_schritte:
                bedarf_ende_mwh = 0.0
                continue

            #bis zum ende dieser viertelstunde muss bedarf_ende_mwh in der batterie sein
            sperre_kurz_mwh[i] = bedarf_ende_mwh
            vorlade_ziel_mwh[i] = bedarf_ende_mwh

            #abschätzen, wie viel freie ladeleistung in dieser viertelstunde zur verfügung steht
            rest_last_mwh = max(0.0, fehlmenge[i] - entladen_psw_pass1[i])

            lang_verfuegbar_mwh = max(0.0, ladezustand_lang_pass1[i] - min_lang_mwh)
            h2_moeglich_mwh = min(lang_entladen_p_mwh, lang_verfuegbar_mwh * n_lang_entladen)

            h2_fuer_last_mwh = min(rest_last_mwh, h2_moeglich_mwh)
            h2_frei_mwh = h2_moeglich_mwh - h2_fuer_last_mwh
            rest_nach_h2_mwh = rest_last_mwh - h2_fuer_last_mwh

            reserve_fuer_last_mwh = min(rest_nach_h2_mwh, reserve_p_mwh)
            if vorladen_mit_reserve:
                reserve_frei_mwh = reserve_p_mwh - reserve_fuer_last_mwh
            else:
                reserve_frei_mwh = 0.0

            #so viel kann in dieser viertelstunde maximal nachgeladen werden (EE-überschuss + freies H2 + freie reserve)
            freie_leistung_netz_mwh = ueberschuss[i] + h2_frei_mwh + reserve_frei_mwh
            moegliche_ladung_netz_mwh = min(kurz_p_mwh, freie_leistung_netz_mwh)
            moegliche_ladung_speicher_mwh = moegliche_ladung_netz_mwh * n_kurz_laden_entladen

            #so viel muss vor dieser viertelstunde noch im speicher übrig bleiben -> sinkt bis auf 0
            bedarf_ende_mwh = max(0.0, bedarf_ende_mwh - moegliche_ladung_speicher_mwh)


    return sperre_kurz_mwh, vorlade_ziel_mwh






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

    vorladen_aktiv: bool = False,
    lookahead_stunden: int = 48,
    vorladen_mit_reserve: bool = True,
):
    
    #Simuliert kurzzeitspeicher, pumpspeicher, H2 langzeitspeicher und reservekraftwerke im 15min takt für ein jahr.
    #stufe 1: kurzzeitspeicher (batterie)
    #stufe 2: pumpspeicherkraftwerke (psw)
    #stufe 3: langzeitspeicher (H2)
    #stufe 4: reservekraftwerke (+ optionales Two-Pass just-in-time vorladen mit entladesperre)
    


    #kopie anlegen vom ursprünglichen df aus simulation.py
    df = df_simulation.copy()

    #eingangsdaten aus simulation.py als numpy array speichern, viel schneller als eigene schleife, sind in MWh!
    ueberschuss = df["Ueberschuss [MWh]"].to_numpy(dtype=np.float64)
    fehlmenge = df["Fehlmenge [MWh]"].to_numpy(dtype=np.float64)


    #einheiten umrechnen in viertelstunden, alles in MWh umrechnen (GW * 1000 * 0.25h = GW * 250)
    kurz_c_mwh = kurz_c_gwh * 1000 #in mwh umrechnen
    kurz_p_mwh = kurz_p_gw * 250 #in mw und in viertelstunde umrechnen, max. MWh je viertelstunde

    psw_c_mwh = psw_c_gwh * 1000
    psw_p_mwh = psw_p_gw * 250

    lang_c_mwh = lang_c_twh * 1000000   #in MWh
    lang_laden_p_mwh = lang_laden_p_gw * 250 #in mw in viertelstunde
    lang_entladen_p_mwh = lang_entladen_p_gw * 250 #in mwh je viertelstunde

    reserve_p_mwh = reserve_p_gw * 250 #in mw in viertelstunde


    #wirkungsgrade als faktor umrechnen von 0 bis 1
    n_kurz_laden_entladen = np.sqrt(n_kurz_ges_prozent / 100)
    n_psw_laden_entladen = np.sqrt(n_psw_ges_prozent / 100)
    n_lang_laden = n_lang_laden_prozent / 100
    n_lang_entladen = n_lang_entladen_prozent / 100
    n_reserve = n_reserve_prozent / 100

    min_lang_mwh = lang_c_mwh * (min_lang_prozent / 100)


    #durchlauf 1: normalbetrieb ohne vorladen
    ergebnisse = simuliere_kaskade(
        ueberschuss=ueberschuss,
        fehlmenge=fehlmenge,
        kurz_c_mwh=kurz_c_mwh,
        kurz_p_mwh=kurz_p_mwh,
        psw_c_mwh=psw_c_mwh,
        psw_p_mwh=psw_p_mwh,
        lang_c_mwh=lang_c_mwh,
        lang_laden_p_mwh=lang_laden_p_mwh,
        lang_entladen_p_mwh=lang_entladen_p_mwh,
        reserve_p_mwh=reserve_p_mwh,
        n_kurz_laden_entladen=n_kurz_laden_entladen,
        n_psw_laden_entladen=n_psw_laden_entladen,
        n_lang_laden=n_lang_laden,
        n_lang_entladen=n_lang_entladen,
        start_kurz_mwh=start_kurz_mwh,
        start_psw_mwh=start_psw_mwh,
        start_lang_mwh=start_lang_mwh,
        min_lang_mwh=min_lang_mwh,
    )

    ladezustand_lang_pass1 = ergebnisse[2]
    entladen_kurz_pass1 = ergebnisse[3]
    entladen_psw_pass1 = ergebnisse[4]
    ungedeckt_pass1 = ergebnisse[8]


    #durchlauf 2: nur starten, wenn vorladen aktiv ist UND wirklich ungedeckte last entstanden ist
    if (
        vorladen_aktiv
        and lookahead_stunden > 0
        and kurz_c_mwh > 0
        and kurz_p_mwh > 0
        and ungedeckt_pass1.sum() > 0
    ):
        sperre_kurz_mwh, vorlade_ziel_mwh = berechne_vorlade_puffer(
            ueberschuss=ueberschuss,
            fehlmenge=fehlmenge,
            entladen_kurz_pass1=entladen_kurz_pass1,
            entladen_psw_pass1=entladen_psw_pass1,
            ladezustand_lang_pass1=ladezustand_lang_pass1,
            ungedeckt_pass1=ungedeckt_pass1,
            kurz_c_mwh=kurz_c_mwh,
            kurz_p_mwh=kurz_p_mwh,
            lang_entladen_p_mwh=lang_entladen_p_mwh,
            reserve_p_mwh=reserve_p_mwh,
            n_kurz_laden_entladen=n_kurz_laden_entladen,
            n_lang_entladen=n_lang_entladen,
            min_lang_mwh=min_lang_mwh,
            lookahead_stunden=lookahead_stunden,
            vorladen_mit_reserve=vorladen_mit_reserve,
        )

        ergebnisse = simuliere_kaskade(
            ueberschuss=ueberschuss,
            fehlmenge=fehlmenge,
            kurz_c_mwh=kurz_c_mwh,
            kurz_p_mwh=kurz_p_mwh,
            psw_c_mwh=psw_c_mwh,
            psw_p_mwh=psw_p_mwh,
            lang_c_mwh=lang_c_mwh,
            lang_laden_p_mwh=lang_laden_p_mwh,
            lang_entladen_p_mwh=lang_entladen_p_mwh,
            reserve_p_mwh=reserve_p_mwh,
            n_kurz_laden_entladen=n_kurz_laden_entladen,
            n_psw_laden_entladen=n_psw_laden_entladen,
            n_lang_laden=n_lang_laden,
            n_lang_entladen=n_lang_entladen,
            start_kurz_mwh=start_kurz_mwh,
            start_psw_mwh=start_psw_mwh,
            start_lang_mwh=start_lang_mwh,
            min_lang_mwh=min_lang_mwh,
            sperre_kurz_mwh=sperre_kurz_mwh,
            vorlade_ziel_mwh=vorlade_ziel_mwh,
            vorladen_mit_reserve=vorladen_mit_reserve,
        )


    (
        ladezustand_kurz,
        ladezustand_psw,
        ladezustand_lang,
        entladen_kurz,
        entladen_psw,
        entladen_lang,
        reserve,
        abregelung_oder_export,
        ungedeckt,
        vorladen_h2,
        vorladen_reserve,
    ) = ergebnisse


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
    df["Entladen Kurzzeitspeicher [MWh]"] = entladen_kurz
    df["Entladen Pumpspeicher [MWh]"] = entladen_psw
    df["Entladen Langzeitspeicher [MWh]"] = entladen_lang
    df["Vorladen Batterie (H2) [MWh]"] = vorladen_h2
    df["Vorladen Batterie (Reserve) [MWh]"] = vorladen_reserve
    df["Vorladen Batterie [MWh]"] = vorladen_h2 + vorladen_reserve

    #backup spalten mit darys originalwerten, mögl. als referenzen oder beispiele für später
    df["Ueberschuss ohne Speicher [MWh]"] = ueberschuss
    df["Fehlmenge ohne Speicher [MWh]"] = fehlmenge
    df["Restlast ohne Speicher [GW]"] = df["Restlast [GW]"]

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

    min_lang_prozent: float = 30.0, #h2 speicher nur auf maximal 30% entladen
    vorladen_aktiv: bool = False,
    lookahead_stunden: int = 48,
):

    #rechnet alle jahre von 2027 bis zieljahr durch, skaliert von START_2026 hoch und übergibt den füllstand vom 31.12 ans nächste jahr

    ergebnis_neu = {} #neues dictionary für die fertigen dfs inkl speicherergebnisse anlegen
    gesamt_schritte = zielJahr - 2026 #anzahl der jahre zum hochskalieren

    #laufvariablen für jahresstart in MWh
    start_kurz = 0.0
    start_psw = 0.0
    start_lang = 0.0


    #alle simulierten jahre chronologisch sortiert durchgehen
    for jahr in sorted(ergebnis_dict.keys()):
        faktor = min(1.0, (jahr - 2026) / gesamt_schritte) #ausbaufaktor fürs aktuelle jahr berechnen


        #linear hochskalieren von START_2026 bis zielwert: startwert + (zielwert - startwert) * faktor, zubau erfolgt zum 01.01., zum jahreswechsel
        kurz_c_jahr = START_2026["kurz_c_gwh"] + (kurz_c_gwh - START_2026["kurz_c_gwh"]) * faktor
        kurz_p_jahr = START_2026["kurz_p_gw"] + (kurz_p_gw - START_2026["kurz_p_gw"]) * faktor
        lang_c_jahr = START_2026["lang_c_twh"] + (lang_c_twh - START_2026["lang_c_twh"]) * faktor
        lang_laden_jahr = START_2026["lang_laden_p_gw"] + (lang_laden_p_gw - START_2026["lang_laden_p_gw"]) * faktor
        lang_entladen_jahr = START_2026["lang_entladen_p_gw"] + (lang_entladen_p_gw - START_2026["lang_entladen_p_gw"]) * faktor

        reserve_jahr = START_2026["reserve_p_gw"] + (reserve_p_gw - START_2026["reserve_p_gw"]) * faktor


        #nur im allerersten simulationsjahr optionale vorfüllung, damit im ersten winter direkt H2 bereitsteht
        if jahr == min(ergebnis_dict.keys()):
            start_kurz = (kurz_c_jahr * 1000) * (start_kurz_prozent / 100) #GWh * 1.000 = MWh
            start_psw = (psw_c_gwh * 1000) * (start_psw_prozent / 100)
            start_lang = (lang_c_jahr * 1000000) * (start_lang_prozent / 100) #TWh * 1.000.000 = MWh


        #ab 2045 darf keine erdgas-reserve mehr zum vorladen genutzt werden (100 % EE)
        reserve_vorladen_erlaubt = jahr < 2045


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
            vorladen_aktiv=vorladen_aktiv,
            lookahead_stunden=lookahead_stunden,
            vorladen_mit_reserve=reserve_vorladen_erlaubt,
        )


        #füllstand vom 31.12. ins nächste jahr mitnehmen
        start_kurz = df_jahr["Ladezustand Kurzzeitspeicher [MWh]"].iloc[-1] #iloc greift auf letzte zeile des dfs zu, also letzte 15min eines jahres
        start_psw = df_jahr["Ladezustand Pumpspeicher [MWh]"].iloc[-1]
        start_lang = df_jahr["Ladezustand Langzeitspeicher [MWh]"].iloc[-1]


        #Für Kostenberechnung Rückverstromungsleistung
        df_jahr["H2 Entladen [GW]"] = lang_entladen_jahr
        df_jahr["Batteriespeicher [GW]"] = kurz_p_jahr
        df_jahr["Pumpspeicher [GW]"] = psw_p_gw
        df_jahr["Reservekraftwerk [GW]"] = reserve_jahr

        #dataframe mit jahresschlüssel abspeichern
        ergebnis_neu[jahr] = df_jahr

    return ergebnis_neu