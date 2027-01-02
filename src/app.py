# hauptdatei für die UI
#kai

# ausführen:       1.         app.py in integrierten Terminal öffnen!
#                  2.         python -m streamlit run app.py



# anforderungen -übersichtlichtkeit für schnelle einblicke
#               -fachliche tiefe
#               -interaktive flüssige simulationen,


#todo:pathlib? sodass pfasd immer gleich
#               app.py fertigstellen
#               was essen nicht vergessen

#imports
import secrets
import json

import streamlit as st
import pandas as pd
#import gc#garbage collector zum reinigen des RAM speichers

from DataFunktionen import setUpGesamtcsv, setUpJahresStatistikcsv
from MonteCarloSimulation import simuliereMonteCarlo
from Simulation import simuliere_ee, berechne_kennzahlen
from Speicher import simuliere_speicher_zeitraum
from BerichtExport import zeige_bericht_export_ui

from BerechnungsFunktionen import (
    erzeuge_ee_histogramm,
    erzeuge_kreisdiagram_spalten,
    erzeuge_zeitreihen_chart,
    simuliere_ee_erzeugung,
    erzeugung_verbrauch_vergleich,
    #produktionsmenge_vergleich,
    verhaeltnis_erzeugung_verbrauch,
    dunkelflauten_graph,
    hellbriesen_graph,
    vergleich_fehlmenge_ueberschuss,
    plot_verbrauch_referenz,
    plot_installierte_leistung,
    plot_gesamtbruttoverbrauch,
    plot_gesamterzeugung,
    plot_speicher_fuellstaende,
    plot_fehlmenge_deckung,
    plot_abregelung_jahre
)

from Kosten import(
     berechne_pv_kosten_aus_simulation,
     berechne_wonshore_kosten_aus_simulation,
     berechne_woffshore_kosten_aus_simulation,
     berechne_biomasse_kosten_aus_simulation,
     berechne_wasserkraft_kosten_aus_simulation,
     berechne_batteriespeicher_kosten_aus_simulation,
     berechne_gud_h2_kosten_aus_simulation,
     berechne_reservekraftwerk_kosten_aus_simulation,
     
)

#grundeinstellungen festlegen
st.set_page_config("Simulationssoftware","⚡" , "wide")

#titel
st.sidebar.title("Energiesystem-Simulator")





#auswahlmenü
auswahl_nav=st.sidebar.radio("Navigation", ["Dashboard", "Zeitreihen-Analyse", "Szenario-Konfiguration", "Simulationsdiagramme", "Erklärungen"])

#---------- dashboard ----------
if(auswahl_nav=="Dashboard"):
    #dashboard aufgerufen
    st.title("Dashboard")
    st.write("Willkommen zu deinem Dashboard")
    
    dfGesamt = setUpGesamtcsv() #daten laden
    
    #werte berechnen min, max, mittelwert aus daten in prozent
    mittel_ee=dfGesamt["EE_Anteil"].mean()
    max_ee=dfGesamt["EE_Anteil"].max()
    min_ee=dfGesamt["EE_Anteil"].min()
    
    #layout in 3 spalten aufteilen
    col1, col2, col3 =st.columns(3)
    
    #kpi karten in spalten anzeigen
    col1.metric(label="durchschn. EE-Anteil", value=f"{mittel_ee:.1f}%")
    col2.metric(label="max EE-Anteil", value=f"{max_ee:.1f}%")
    col3.metric(label="min EE-Anteil", value=f"{min_ee:.1f}%")
    
    #diagramm häufigkeitsverteilung des ee anteils einbauen
    fig_histogramm=erzeuge_ee_histogramm(dfGesamt)
    st.plotly_chart(fig_histogramm, width='stretch')
    
    #kreisdiagramm einbauen
    fig_kreisdiagramm=erzeuge_kreisdiagram_spalten(dfGesamt)
    st.plotly_chart(fig_kreisdiagramm, width='stretch')
    
    
    
    
    

    
#---------- tab2 ----------
elif(auswahl_nav=="Zeitreihen-Analyse"):
    
    dfGesamt = setUpGesamtcsv() #daten laden
    
    #min und max werte für aus spalte bestimmen und in Datumsobjekte umwandeln
    min_datum=dfGesamt["Datum von"].dt.date.min()
    max_datum=dfGesamt["Datum von"].dt.date.max()

    gewaelter_zeitraum=st.sidebar.date_input(
        "Zeitraum wählen",
        value=(max_datum - pd.Timedelta(days=7), max_datum),
        min_value=min_datum,
        max_value=max_datum,
    )

    if len(gewaelter_zeitraum)==2:
        start_date, end_date=gewaelter_zeitraum
        df_gefiltert_datum=dfGesamt[(dfGesamt["Datum von"].dt.date >= start_date)
                            &(dfGesamt["Datum von"].dt.date <=end_date)
                            ]
    else:
        df_gefiltert_datum=dfGesamt

    fig_zeitreihe=erzeuge_zeitreihen_chart(df_gefiltert_datum)
    st.plotly_chart(fig_zeitreihe, width='stretch')





#---------- tab3 simulation ----------
elif(auswahl_nav=="Szenario-Konfiguration"):
    #st.title("3. coming soon...")
    
    #eingabe und infos des zu erstellenden szenario
    st.header("Szenario-Konfigurator")
    #st.subheader("Szenario erstellen(noch nicht lauffähig)")

    # szenarien importieren/exportieren----------------------------------------------------------------------------
    datei = st.file_uploader("Szenario laden (.json)", type=["json"])
    if datei is not None and st.session_state.get("letzte_json_id") != datei.file_id:
        try:
            daten = json.load(datei)
            st.session_state["szenario_name"] = daten.get("name", "")
            st.session_state["szenario_beschreibung"] = daten.get("beschreibung", "")
            st.session_state["seed_text"] = daten.get("seed", "145")
            if "modus" in daten:
                st.session_state["simulationsmodus"] = daten["modus"]
                st.session_state["letzter_modus"] = daten["modus"]
            if "anzahl" in daten:
                st.session_state["anzahl"] = int(daten["anzahl"])
            for bereich in ("simulation", "speicher", "kosten"):
                for k, v in daten.get(bereich, {}).items():
                    st.session_state[k] = v
            st.session_state["letzte_json_id"] = datei.file_id
            st.success(f"Geladen: {daten.get('name', 'Szenario')}")
        except Exception as e:
            st.error(f"Fehler beim Lesen der JSON-Datei: {e}")

    #-----------------------------------------------------------------------------------------------------

    modi = ["Einzelsimulation", "Monte-Carlo-Simulation"]
    modus = st.radio(
        "Simulationsmodus", modi, horizontal=True, key="simulationsmodus",
        index=modi.index(st.session_state.get("letzter_modus", modi[0])),
    )
    st.session_state["letzter_modus"] = modus
    monte_carlo = modus == "Monte-Carlo-Simulation"

    with st.form("simulation_form"):
        szenario_name = st.text_input(
            "Szenarioname", placeholder="z. B. Ausbauziel 2030", key="szenario_name",
        )
        if monte_carlo:
            anzahl = st.number_input("Anzahl der Durchläufe", min_value=1, value=10, step=1, key="anzahl")
            seed_text = st.text_input("Monte-Carlo-Seed (optional)", placeholder="Leer lassen für Zufall", key="seed_text")
        else:
            szenario_beschreibung = st.text_area(
                "Szenario-Beschreibung", placeholder="Kurze Beschreibung des Szenarios …", key="szenario_beschreibung",
            )
            seed_text = st.text_input(
                "Master-Seed", value="145", placeholder="Leer lassen für Zufall",
                help="Wetterjahre: 145 durchschnittlich, 2767 viele Dunkelflauten, "
                     "1734 wenige Dunkelflauten und viele Hellbriesen.",
                key="seed_text",
            )

        #---------- box erzeugung ----------
        with st.container(border=True):
            st.subheader("Erzeugung im Zieljahr")
            col_links, col_rechts = st.columns(2)
            
            with col_links:
                leistung_pv = st.number_input(
                    "Photovoltaik-Leistung [GW]",
                    min_value=0.0,
                    value=396.25,
                    step=10.0,
                    key="leistung_pv",
                )

                leistung_onshore = st.number_input(
                    "Wind-Onshore-Leistung [GW]",
                    min_value=0.0,
                    value=169.5,
                    step=10.0,
                    key="leistung_onshore",
                )

                leistung_offshore = st.number_input(
                    "Wind-Offshore-Leistung [GW]",
                    min_value=0.0,
                    value=64.3,
                    step=10.0,
                    key="leistung_offshore",
                )

            with col_rechts:
                leistung_biomasse = st.number_input(
                    "Biomasse-Leistung [GW]",
                    min_value=0.0,
                    value=2.0,
                    step=1.0,
                    key="leistung_biomasse",
                )

                leistung_wasserkraft = st.number_input(
                    "Wasserkraft-Leistung [GW]",
                    min_value=0.0,
                    value=6.0,
                    step=1.0,
                    key="leistung_wasserkraft",
                )
                
                zielJahr = st.number_input(
                    "Zieljahr der Simulation",
                    min_value=2027,
                    max_value=2050,
                    value=2045,
                    step=1,
                    key="zielJahr",
                )
                
        #---------- box verbrauch ----------
        with st.container(border=True):
            st.subheader("Verbrauch im Zieljahr")
            col_links, col_rechts = st.columns(2)
        
            with col_links:
                verbrauchsReferenzJahr = st.selectbox(
                    "Referenz Jahr Verbrauch",
                    options=["2020", "2021", "2022", "2023", "2024", "2025"],
                    index=5,
                    key="verbrauchsReferenzJahr",
                )

                st.markdown("**Wärmepumpen**")
                wpBestandZiel = st.number_input(
                    "WP-Bestand im Zieljahr [Stück]",
                    min_value=0,
                    value=11_250_000,
                    step=100_000,
                    key="wpBestandZiel",
                )
                wpVerbrauch_kWh = st.number_input(
                    "Stromverbrauch je WP [kWh/Jahr]",
                    min_value=0.0,
                    value=3000.0,
                    step=100.0,
                    key="wpVerbrauch_kWh",
                )
            
            with col_rechts:
                gesamtVerbrauchIn_TWh = st.number_input(
                    "Gesamtverbrauch in [TWh]",
                    min_value=0.1,
                    value=1000.0,
                    step=10.0,
                    key="gesamtVerbrauchIn_TWh",
                )

                st.markdown("**Elektromobilität (BEV-Pkw)**")
                emBestandZiel = st.number_input(
                    "E-Auto-Bestand im Zieljahr [Stück]",
                    min_value=0,
                    value=28_900_000,
                    step=500_000,
                    key="emBestandZiel",
                )
                emVerbrauch_kWh = st.number_input(
                    "Stromverbrauch je E-Auto [kWh/Jahr]",
                    min_value=0.0,
                    value=1750.0,
                    step=100.0,
                    key="emVerbrauch_kWh",
                )

            st.markdown("**Gewichtung Ladeprofile Elektromobilität [%]**")
            col_links, col_rechts = st.columns(2)

            #ladeprofile
            with col_links:
                gewichtImmediate = st.number_input(
                    "Immediate (Sofortladen) [%]",
                    min_value=0.0,
                    max_value=100.0,
                    value=25.0,
                    step=5.0,
                    key="gewichtImmediate",
                )
                gewichtHome = st.number_input(
                    "Home (Zuhause) [%]",
                    min_value=0.0,
                    max_value=100.0,
                    value=25.0,
                    step=5.0,
                    key="gewichtHome",
                )

            with col_rechts:
                gewichtBalanced = st.number_input(
                    "Balanced (Ausgeglichen) [%]",
                    min_value=0.0,
                    max_value=100.0,
                    value=25.0,
                    step=5.0,
                    key="gewichtBalanced",
                )
                gewichtNight = st.number_input(
                    "Night (Nachtladen) [%]",
                    min_value=0.0,
                    max_value=100.0,
                    value=25.0,
                    step=5.0,
                    key="gewichtNight",
                )
                
                
 # ---------- box speicher und reserve ----------
        with st.container(border=True):
            st.subheader("Speicher & Reserve im Zieljahr")
            col_links, col_mitte = st.columns(2)

            with col_links:
                st.markdown("**Kurzzeitspeicher (Batteriespeicher)**")
                speicher_kurz_kapazitaet_gwh = st.number_input(
                    "Kapazität Kurzzeitspeicher [GWh]",
                    min_value=0.0,
                    value=480.0,
                    step=5.0,
                    key="kurz_c_gwh",
                )
                speicher_kurz_leistung_gw = st.number_input(
                    "Lade-/Entladeleistung [GW]",
                    min_value=0.0,
                    value=102.0,
                    step=5.0,
                    key="kurz_p_gw",
                )
                st.markdown("**Pumpspeicher (Bestand)**")
                psw_c_gwh = st.number_input(
                    "Kapazität Pumpspeicher [GWh]",
                    min_value=0.0,
                    value=40.0,
                    step=1.0,
                    key="psw_c_gwh",
                )
                psw_p_gw = st.number_input(
                    "Leistung Pumpspeicher [GW]",
                    min_value=0.0,
                    value=10.1,
                    step=0.5,
                    key="psw_p_gw",
                )
                st.caption("Bestand am deutschen Netz, wird sich voraussichtlich nicht großartig ändern")

            with col_mitte:
                st.markdown("**Langzeitspeicher (H2) & Reservekraftwerke**")
                speicher_lang_kapazitaet_twh = st.number_input(
                    "Kapazität Langzeitspeicher [TWh]",
                    min_value=0.0,
                    value=80.0,
                    step=5.0,
                    key="lang_c_twh",
                )
                speicher_lang_laden_gw = st.number_input(
                    "Elektrolyseur-Leistung (Laden) [GW]",
                    min_value=0.0,
                    value=37.0,
                    step=1.0,
                    key="lang_laden_p_gw",
                )
                speicher_lang_entladen_gw = st.number_input(
                    "Rückverstromung (Entladen) [GW]",
                    min_value=0.0,
                    value=38.0,
                    step=1.0,
                    key="lang_entladen_p_gw",
                )
                reserve_leistung_gw = st.number_input(
                    "Reservekraftwerke [GW]",
                    min_value=0.0,
                    value=58.5,
                    step=1.0,
                    key="reserve_p_gw",
                )
                
                

            #wirkungsgrade ausklappen
            with st.expander("Wirkungsgrade & CO2-Faktor (optional)"):
                col_links, col_mitte, col_rechts = st.columns(3)
                with col_links:
                    n_kurz_ges = st.number_input(
                        "Wirkungsgrad Kurzzeit [%]",
                        min_value=0.01,
                        max_value=100.0,
                        value=88.0,
                        step=1.0,
                        key="n_kurz_ges_prozent",
                    )
                    start_kurz_prozent=st.number_input(
                        "Startfüllstand Kurzzeitspeicher 2027 [%]",
                        min_value=0.0,
                        max_value=100.0,
                        value=0.0,
                        step=5.0,
                        key="start_kurz_prozent",
                    )
                    vorladen_aktiv = st.checkbox(
                        "Batterie bedarfsgerecht vorladen (Lastspitzenkappung)",
                        value=True,
                        key="vorladen_aktiv",
                        help="Lädt die Batterie per Just-in-Time-Rückwärtsrechnung nur vor drohenden Versorgungslücken vor (bis 2044 H2 + Reserve, ab 2045 nur H2).",
                    )
                    lookahead_stunden = st.number_input(
                        "Prognosehorizont Vorladen [h]",
                        min_value=1,
                        max_value=168,
                        value=48,
                        step=6,
                        key="lookahead_stunden",
                    )
                    
                    
                    
                    
                with col_mitte:
                    n_lang_laden = st.number_input(
                        "Wirkungsgrad H2-Laden [%]",
                        min_value=0.01,
                        max_value=100.0,
                        value=68.4,
                        step=1.0,
                        key="n_lang_laden_prozent",
                    )
                    n_lang_entladen = st.number_input(
                        "Wirkungsgrad H2-Entladen [%]",
                        min_value=0.01,
                        max_value=100.0,
                        value=62.0,
                        step=1.0,
                        key="n_lang_entladen_prozent",
                    )
                    start_lang_prozent=st.number_input(
                        "Startfüllstand H2-Speicher 2027 [%]",
                        min_value=0.0,
                        max_value=100.0,
                        value=0.0,
                        step=5.0,
                        key="start_lang_prozent",
                    )
                    min_lang_prozent = st.number_input(
                        "Mindestfüllstand H2-Speicher (Kissengas) [%]",
                        min_value=0.0,
                        max_value=100.0,
                        value=30.0,
                        step=5.0,
                        key="min_lang_prozent",
                    )
                    
                    
                    
                    
                    
                with col_rechts:
                    n_reserve = st.number_input(
                        "Wirkungsgrad Reserve [%]",
                        min_value=0.01,
                        max_value=100.0,
                        value=62.0,
                        step=1.0,
                        key="n_reserve_prozent",
                    )
                    co2_faktor_g_kwh = st.number_input(
                        "CO2-Faktor Reserve von Erdgas [g/kWh]",
                        min_value=0.01,
                        value=380.0,
                        step=10.0,
                        key="co2_faktor_g_kwh",
                    )

                st.divider()
                st.markdown("**Pumpspeicher (PSW) optional**")
                col_links, col_rechts = st.columns(2)
                with col_links:
                    n_psw_ges = st.number_input(
                        "Wirkungsgrad Pumpspeicher [%]",
                        value=78.0,
                        min_value=0.01,
                        max_value=100.0,
                        step=1.0,
                        key="n_psw_ges_prozent",
                    )

                with col_rechts:
                    start_psw_prozent = st.number_input(
                        "Startfüllstand Pumpspeicher [%]",
                        min_value=0.0,
                        max_value=100.0,
                        value=0.0,
                        step=5.0,
                        key="start_psw_prozent",
                    )
                
                #-----------------------
                

        if monte_carlo:
            kosten_variante = st.selectbox(
                "Kostenszenario für alle Technologien", ["Ohne Kosten", "niedrig", "mittel", "hoch"], key="kosten_variante",
            )
        else:
            with st.container(border=True):
                st.subheader("Kostenszenarien")

                col1, col2, col3, col4 =st.columns(4)
                with col1:
                    st.markdown("Photovoltaik")
                    variante_pv = st.select_slider(
                        "Kostenszenario wählen:",
                        options=["niedrig", "mittel","hoch"],
                        value="niedrig",
                        key="slider_kosten_pv",
                    )

                with col2:
                    st.markdown("Wind Onshore")
                    variante_onshore = st.select_slider(
                        "Kostenszenario wählen:",
                        options=["niedrig", "mittel", "hoch"],
                        value="niedrig",
                        key="slider_kosten_onshore",
                    )

                with col3:
                    st.markdown("Wind Offshore")
                    variante_offshore = st.select_slider(
                        "Kostenszenario wählen:",
                        options=["niedrig", "mittel", "hoch"],
                        value="niedrig",
                        key="slider_kosten_offshore",
                    )

                with col4:
                    st.markdown("Biomasse")
                    variante_biomasse = st.select_slider(
                        "Kostenszenario wählen:",
                        options=["niedrig", "mittel", "hoch"],
                        value="niedrig",
                        key="slider_kosten_biomasse",
                    )

                col5, col6, col7, col8 = st.columns(4)

                with col5:
                    st.markdown("Wasserkraft")
                    variante_wasserkraft = st.select_slider(
                        "Kostenszenario wählen:",
                        options=["niedrig", "mittel", "hoch"],
                        value="niedrig",
                        key="slider_kosten_wasserkraft",
                    )

                with col6:
                    st.markdown("Batteriespeicher")
                    variante_batterie=st.select_slider(
                        "Kostenszenario wählen:",
                        options=["niedrig", "mittel", "hoch"],
                        value="niedrig",
                        key="slider_kosten_batteriespeicher",

                    )
                with col7:
                    st.markdown("Langzeitspeicher $H_2$")
                    variante_gud_h2 = st.select_slider(
                        "Kostenszenario wählen:",
                        options=["niedrig", "mittel", "hoch"],
                        value="niedrig",
                        key="slider_kosten_gud_h2",
                    )

                with col8:
                    st.markdown("Reservekraftwerke (Gas)")
                    variante_reservekraftwerk = st.select_slider(
                        "Kostenszenario wählen:",
                        options=["niedrig", "mittel", "hoch"],
                        value="niedrig",
                        key="slider_kosten_reservekraftwerk",
                    )

        simulation_starten = st.form_submit_button("Simulation starten")

    if simulation_starten:
        seed_text = seed_text.strip()
        try:
            seed = int(seed_text) if seed_text else secrets.randbits(64)
            if seed_text and not seed_text.isdecimal():
                raise ValueError
        except ValueError:
            st.error("Bitte eine nichtnegative ganze Zahl als Seed eingeben oder das Feld leer lassen.")
            st.stop()

        simulation = dict(
            leistung_pv=leistung_pv,
            leistung_onshore=leistung_onshore,
            leistung_offshore=leistung_offshore,
            leistung_biomasse=leistung_biomasse,
            leistung_wasserkraft=leistung_wasserkraft,
            verbrauchsReferenzJahr=verbrauchsReferenzJahr,
            gesamtVerbrauchIn_TWh=gesamtVerbrauchIn_TWh,
            zielJahr=zielJahr,
            wpBestandZiel=wpBestandZiel,
            wpVerbrauch_kWh=wpVerbrauch_kWh,
            emBestandZiel=emBestandZiel,
            emVerbrauch_kWh=emVerbrauch_kWh,
            gewichtImmediate=gewichtImmediate,
            gewichtBalanced=gewichtBalanced,
            gewichtHome=gewichtHome,
            gewichtNight=gewichtNight,
        )

        speicher = dict(
            zielJahr=zielJahr,
            kurz_c_gwh=speicher_kurz_kapazitaet_gwh,
            kurz_p_gw=speicher_kurz_leistung_gw,
            psw_c_gwh=psw_c_gwh,
            psw_p_gw=psw_p_gw,
            start_psw_prozent=start_psw_prozent,
            n_psw_ges_prozent=n_psw_ges,
            lang_c_twh=speicher_lang_kapazitaet_twh,
            lang_laden_p_gw=speicher_lang_laden_gw,
            lang_entladen_p_gw=speicher_lang_entladen_gw,
            reserve_p_gw=reserve_leistung_gw,
            n_kurz_ges_prozent=n_kurz_ges,
            n_lang_laden_prozent=n_lang_laden,
            n_lang_entladen_prozent=n_lang_entladen,
            n_reserve_prozent=n_reserve,
            co2_faktor_g_kwh=co2_faktor_g_kwh,
            start_kurz_prozent=start_kurz_prozent,
            start_lang_prozent=start_lang_prozent,
            min_lang_prozent=min_lang_prozent,
            vorladen_aktiv=vorladen_aktiv,
            lookahead_stunden=lookahead_stunden,
        )

#szenario speichern/laden------------------------------------
        if monte_carlo:
            kosten = {"kosten_variante": kosten_variante}
        else:
            kosten = {
                "slider_kosten_pv": variante_pv,
                "slider_kosten_onshore": variante_onshore,
                "slider_kosten_offshore": variante_offshore,
                "slider_kosten_biomasse": variante_biomasse,
                "slider_kosten_wasserkraft": variante_wasserkraft,
                "slider_kosten_batteriespeicher": variante_batterie,
                "slider_kosten_gud_h2": variante_gud_h2,
                "slider_kosten_reservekraftwerk": variante_reservekraftwerk,
            }

        st.session_state["letztes_szenario"] = {
            "name": szenario_name,
            "beschreibung": st.session_state.get("szenario_beschreibung", ""),
            "modus": modus,
            "anzahl": int(anzahl) if monte_carlo else int(st.session_state.get("anzahl", 10)),
            "seed": str(seed),
            "simulation": simulation,
            "speicher": speicher,
            "kosten": kosten,
        }

    if "letztes_szenario" in st.session_state:
        dateiname = (st.session_state["letztes_szenario"]["name"] or "szenario").strip().replace(" ", "_")
        st.download_button(
            label="Szenario speichern (.json)",
            data=json.dumps(st.session_state["letztes_szenario"], indent=2, ensure_ascii=False),
            file_name=f"{dateiname}.json",
            mime="application/json",
        )
#------------------------------------------------------------

    if monte_carlo:
        if simulation_starten:
            balken = st.progress(0, text=f"0 von {anzahl} Durchläufen abgeschlossen")

            def zeige_fortschritt(fertig, gesamt):
                balken.progress(fertig / gesamt, text=f"{fertig} von {gesamt} Durchläufen abgeschlossen")

            try:
                dfMonteCarlo, dfStatistik = simuliereMonteCarlo(
                    simulation, speicher, anzahl=anzahl,
                    szenario=szenario_name.strip() or "A",
                    seed=seed,
                    kostenVariante=None if kosten_variante == "Ohne Kosten" else kosten_variante,
                    fortschritt=zeige_fortschritt,
                )
            except ValueError as e:
                balken.empty()
                st.error(f"Ungültige Eingabe: {e}")
                st.stop()

            st.session_state["df_monte_carlo"] = dfMonteCarlo
            st.session_state["df_statistik"] = dfStatistik
            st.session_state["monte_carlo_seed"] = seed

        if "df_statistik" in st.session_state:
            st.subheader("Monte-Carlo-Statistik")
            st.caption(f"Monte-Carlo-Seed: {st.session_state['monte_carlo_seed']} · Eine Zeile pro Szenario und Jahr")
            st.dataframe(st.session_state["df_statistik"], hide_index=True, width="stretch")

    elif simulation_starten:
        try:
            with st.spinner(f"Simuliere Jahre 2027 bis {zielJahr}..."):
                ergebnis_dict = simuliere_ee(**simulation, seed=seed)
                ergebnis_dict = simuliere_speicher_zeitraum(ergebnis_dict=ergebnis_dict, **speicher)

#-------------Kostenberechnung basteln mit Werten + Szenario auswahl + Speichern in Zwischenspeicher-----

                df_pv_kosten = berechne_pv_kosten_aus_simulation(
                     ergebnis_dict=ergebnis_dict,
                     variante=variante_pv,
                )
                st.session_state["df_pv_kosten"]= df_pv_kosten

                df_onshore_kosten = berechne_wonshore_kosten_aus_simulation(
                        ergebnis_dict=ergebnis_dict,
                        variante=variante_onshore,
                        )
                st.session_state["df_onshore_kosten"]= df_onshore_kosten 

                df_offshore_kosten = berechne_woffshore_kosten_aus_simulation(
                     ergebnis_dict=ergebnis_dict,
                     variante=variante_offshore,
                )            
                st.session_state["df_offshore_kosten"]=df_offshore_kosten

                df_biomasse_kosten= berechne_biomasse_kosten_aus_simulation(
                     ergebnis_dict=ergebnis_dict,
                     variante=variante_biomasse,
                )
                st.session_state["df_biomasse_kosten"]=df_biomasse_kosten

                df_wasserkraft_kosten= berechne_wasserkraft_kosten_aus_simulation(
                     ergebnis_dict=ergebnis_dict,
                     variante=variante_wasserkraft,
                )
                st.session_state["df_wasserkraft_kosten"]=df_wasserkraft_kosten

                df_batteriespeicher_kosten= berechne_batteriespeicher_kosten_aus_simulation(
                    ergebnis_dict=ergebnis_dict,
                    variante=variante_batterie,
                    ziel_entladen_gw=speicher_kurz_leistung_gw,
                    eta_kurz_prozent=n_kurz_ges, #Für Studienpfad hier None
                )
                st.session_state["df_batteriespeicher_kosten"]=df_batteriespeicher_kosten

                df_gud_h2_kosten= berechne_gud_h2_kosten_aus_simulation(
                    ergebnis_dict=ergebnis_dict,
                    variante=variante_gud_h2,
                    ziel_entladen_gw=speicher_lang_entladen_gw,
                    eta_entladen_prozent=n_lang_entladen, #Für Studienpfad hier None
                )
                st.session_state["df_gud_h2_kosten"]=df_gud_h2_kosten


                df_reservekraftwerk_kosten= berechne_reservekraftwerk_kosten_aus_simulation(
                    ergebnis_dict=ergebnis_dict,
                    variante=variante_reservekraftwerk,
                    ziel_entladen_gw=reserve_leistung_gw,
                    eta_reserve_prozent=n_reserve, #Für Studienpfad hier None
                )
                st.session_state["df_reservekraftwerk_kosten"]=df_reservekraftwerk_kosten
                
                
            #Zwischenspeichern der Leistungswerte je Jahr    
            df_leistungen = pd.DataFrame([
                 {
                      "Jahr": jahr,
                      "PV [GW]": df_jahr["PV [GW]"].iloc[0],
                      "Wind Onshore [GW]": df_jahr["Wind Onshore [GW]"].iloc[0],
                      "Wind Offshore [GW]": df_jahr["Wind Offshore [GW]"].iloc[0],
                      "Biomasse [GW]": df_jahr["Biomasse [GW]"].iloc[0],
                      "Wasserkraft [GW]": df_jahr["Wasserkraft [GW]"].iloc[0],
                      }
                      #in dict gespeichert für leichteren Zugriff
                      for jahr, df_jahr in ergebnis_dict.items()
                      ])
            
            df_verbrauch = pd.DataFrame([
                 {
                 "Jahr": jahr,
                 "Gesamtbruttoverbrauch [TWh]": df_jahr["Verbrauch [MWh]"].sum() /1_000_000,
                 }
                 for jahr, df_jahr in ergebnis_dict.items()
                 ])
            
            df_gesamterzeugung= pd.DataFrame([
                 {
                      "Jahr": jahr,
                      "Gesamterzeugung [TWh]": df_jahr["EE_Erzeugung [MWh]"].sum() /1_000_000,
                 }
                 for jahr, df_jahr in ergebnis_dict.items()
            ])

            df_abregelung= pd.DataFrame([
                {
                    "Jahr": jahr,
                    "Abregelung [TWh]": df_jahr["Abregelung [MWh]"].sum()/1_000_000,
                }
                for jahr, df_jahr in ergebnis_dict.items()
            ])


            st.session_state["df_gesamterzeugung"]=df_gesamterzeugung
            st.session_state["df_verbrauch"]=df_verbrauch
            st.session_state["df_leistungen"] = df_leistungen
            st.session_state["ziel_jahr"] = zielJahr
            st.session_state["df_abregelung"]=df_abregelung


            #st.session_state["df_simulationen"]=ergebnis_dict
            #st.session_state["szenario_name"]=szenario_name
            #st.session_state["szenario_beschreibung"]=szenario_beschreibung
            
            #anzeige vom buttonklick entkoppeln ?
            #später hinzufügen------
            st.session_state["letztes_verbrauchsReferenzJahr"] = verbrauchsReferenzJahr
            st.session_state["df_simulationen"] = ergebnis_dict
            st.success(f"Simulation bis {zielJahr} abgeschlossen! Master-Seed: {seed}")

            #Kostenszenarieneinstellungen speichern
            st.session_state["variante_pv"] = variante_pv
            st.session_state["variante_onshore"] = variante_onshore
            st.session_state["variante_offshore"] = variante_offshore
            st.session_state["variante_biomasse"] = variante_biomasse
            st.session_state["variante_wasserkraft"] = variante_wasserkraft
            st.session_state["variante_reservekraftwerk"]= variante_reservekraftwerk
            st.session_state["variante_gud_h2"]=variante_gud_h2
            st.session_state["variante_batterie"]=variante_batterie
            st.session_state["eta_kurz_prozent"]=n_kurz_ges #wirkungsgrad für Batteriespeicher
            st.session_state["eta_entladen_prozent"]= n_lang_entladen #Wirkungsgrad für Langzeitspeicher
            st.session_state["eta_reserve_prozent"]=n_reserve
        
            # Nur das Zieljahr direkt anzeigen
            df_ziel = ergebnis_dict[zielJahr]

            # st.write("H2-Speicher Eingabewerte:", {
            #     "Kapazität [TWh]": speicher_lang_kapazitaet_twh,
            #     "Ladeleistung (Elektrolyseur) [GW]": speicher_lang_laden_gw,
            #     "Entladeleistung (Rückverstromung) [GW]": speicher_lang_entladen_gw,
            #  "Startfüllstand [%]": start_lang_prozent,
            #  })
            # df_h2_check = pd.DataFrame([
            #      {
            #         "Jahr": jahr,
            #         "Ueberschuss vor Speicher [TWh]": round(df_jahr["Ueberschuss ohne Speicher [MWh]"].sum() / 1_000_000, 2),
            #          "Fehlmenge vor Speicher [TWh]": round(df_jahr["Fehlmenge ohne Speicher [MWh]"].sum() / 1_000_000, 2),
            #          "Max. Fuellstand H2 [TWh]": round(df_jahr["Ladezustand Langzeitspeicher [MWh]"].max() / 1_000_000, 3),
            #           "Fuellstand Jahresende [TWh]": round(df_jahr["Ladezustand Langzeitspeicher [MWh]"].iloc[-1] / 1_000_000, 3),
            #       "Entladen H2 [TWh]": round(df_jahr["Entladen Langzeitspeicher [MWh]"].sum() / 1_000_000, 3),
            #       }
            #       for jahr, df_jahr in sorted(ergebnis_dict.items())
            #      ])
            # st.dataframe(df_h2_check)


            st.dataframe(df_ziel.head(100), width='stretch')
        
        except ValueError as e:
            st.error(f"Ungültige Eingabe: {e}")

  
        
       
    
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            
            



#--------Tab 4 Diagramme-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
#Marios, Kai, Dary


elif(auswahl_nav=="Simulationsdiagramme"):
    st.header("Ergebnisse der letzten Einzelsimulation")

    if "df_simulationen" in st.session_state:
            df_simulationen_dict = st.session_state["df_simulationen"]
            verfuegbare_jahre = sorted(df_simulationen_dict.keys())

            ausgewaehltes_jahr = st.selectbox(
                "Simuliertes Jahr für Diagramme wählen",
                options=verfuegbare_jahre,
                index=len(verfuegbare_jahre) - 1,
                key="jahr_diagramme",
            )
            df_simulationen = df_simulationen_dict[ausgewaehltes_jahr]

            # --- KPI-Karten direkt nach oben gesetzt ---
            st.subheader("Systembilanz")
            gesamt_verbrauch_twh = df_simulationen["Verbrauch [MWh]"].sum() / 1_000_000
            ungedeckt_twh = df_simulationen["Ungedeckte Last [MWh]"].sum() / 1_000_000
            deckungsgrad_gesamt = (
                (1 - ungedeckt_twh / gesamt_verbrauch_twh) * 100
                if gesamt_verbrauch_twh > 0.0
                else 0.0
            )
            ee_erzeugung_twh = (
                df_simulationen["PV [MWh]"]
                + df_simulationen["Wind Onshore [MWh]"]
                + df_simulationen["Wind Offshore [MWh]"]
                + df_simulationen["Biomasse [MWh]"]
                + df_simulationen["Wasserkraft [MWh]"]
                #+ df_simulationen["Entladen Kurzzeitspeicher [MWh]"] #entfernt um doppelzählung zu stoppen
                #+ df_simulationen["Entladen Langzeitspeicher [MWh]"] #entfernt um doppelzählung zu stoppen
            ).sum() / 1_000_000
            deckungsgrad_ohne_speicher = (
                (ee_erzeugung_twh / gesamt_verbrauch_twh) * 100
                if gesamt_verbrauch_twh > 0.0
                else 0.0
            )
            reserve_twh = df_simulationen["Reservekraftwerke [MWh]"].sum() / 1_000_000
            co2_mio_t = df_simulationen["CO2 Emissionen [t]"].sum() / 1_000_000
            abregelung_twh = df_simulationen["Abregelung [MWh]"].sum() / 1_000_000

            kpi1, kpi2, kpi3, kpi4, kpi5, kpi6 = st.columns(6)
            kpi1.metric("EE-Anteil Erzeugung", f"{deckungsgrad_ohne_speicher:.2f} %")
            kpi2.metric("Deckungsgrad Stromverbrauch", f"{deckungsgrad_gesamt:.2f} %")
            kpi3.metric("Ungedeckter Stromverbrauch", f"{ungedeckt_twh:.2f} TWh")
            kpi4.metric("Reservekraftwerk Gas", f"{reserve_twh:.2f} TWh")
            kpi5.metric("CO2-Emissionen Reservekraftwerke (Betrieb)", f"{co2_mio_t:.2f} Mio. t")
            kpi6.metric("Abregelung / Export", f"{abregelung_twh:.2f} TWh")
            st.divider()
            zeige_bericht_export_ui(ausgewaehltes_jahr)

#-----------------Kostenberechnung (Marios)-------------------------------
    with st.expander("Gesamte Kostentabelle für die Simulationsjahre"):
        if "df_pv_kosten" in st.session_state:
            variante_anzeige=st.session_state.get("variante_pv", "niedrig")
            st.subheader(f"Photovoltaik-Kosten & Volllaststunden (Simulation, Szenario: {variante_anzeige})")
            st.caption("Basisberechnung mit Studienwerten, Kostenberechnung mit berechneten Simulationswerten.")
            st.dataframe(
                st.session_state["df_pv_kosten"],
                width="stretch",
                hide_index=True,
                column_config={
                    "Jahr": st.column_config.NumberColumn("Jahr", format="%d"),
                    "PV Leistung [GW]": st.column_config.NumberColumn("PV Leistung [GW]", format="%.2f"),
                    "PV Erzeugung [TWh]": st.column_config.NumberColumn("PV Erzeugung [TWh]", format="%.2f"),
                    "Volllaststunden [h/a]": st.column_config.NumberColumn("Volllaststunden [h/a]", format="%.1f"),
                    "CAPEX spez. [EUR/kW]": st.column_config.NumberColumn("CAPEX spez. [EUR/kW]", format="%.2f"),
                    "CAPEX gesamt [Mio. EUR]": st.column_config.NumberColumn("CAPEX gesamt [Mio. EUR]", format="%.2f"),
                    "OPEX gesamt/a [Mio. EUR]": st.column_config.NumberColumn("OPEX gesamt/a [Mio. EUR]", format="%.2f"),
                    "LCOE [ct/kWh]": st.column_config.NumberColumn("LCOE [ct/kWh]", format="%.2f"),
                },
            )

        if "df_onshore_kosten" in st.session_state:
            variante_anzeige=st.session_state.get("variante_onshore", "niedrig")
            st.subheader(f"Wind Onshore-Kosten & Volllaststunden (Simulation, Szenario: {variante_anzeige})")
            st.caption("Basisberechnung mit Studienwerten, Kostenberechnung mit berechneten Simulationswerten.")
            st.dataframe(
                st.session_state["df_onshore_kosten"],
                width="stretch",
                hide_index=True,
                column_config={
                    "Jahr": st.column_config.NumberColumn("Jahr", format="%d"),
                    "Onshore Leistung [GW]": st.column_config.NumberColumn("Onshore Leistung [GW]", format="%.2f"),
                    "Onshore Erzeugung [TWh]": st.column_config.NumberColumn("Onshore Erzeugung [TWh]", format="%.2f"),
                    "Volllaststunden [h/a]": st.column_config.NumberColumn("Volllaststunden [h/a]", format="%.1f"),
                    "CAPEX spez. [EUR/kW]": st.column_config.NumberColumn("CAPEX spez. [EUR/kW]", format="%.2f"),
                    "CAPEX gesamt [Mio. EUR]": st.column_config.NumberColumn("CAPEX gesamt [Mio. EUR]", format="%.2f"),
                    "OPEX gesamt/a [Mio. EUR]": st.column_config.NumberColumn("OPEX gesamt/a [Mio. EUR]", format="%.2f"),
                    "LCOE [ct/kWh]": st.column_config.NumberColumn("LCOE [ct/kWh]", format="%.2f"),
                },
            )

        if "df_offshore_kosten" in st.session_state:
            variante_anzeige=st.session_state.get("variante_offshore", "niedrig")
            st.subheader(f"Wind Offshore-Kosten & Volllaststunden (Simulation, Szenario: {variante_anzeige})")
            st.caption("Basisberechnung mit Studienwerten, Kostenberechnung mit berechneten Simulationswerten.")
            st.dataframe(
                st.session_state["df_offshore_kosten"],
                width="stretch",
                hide_index=True,
                column_config={
                    "Jahr": st.column_config.NumberColumn("Jahr", format="%d"),
                    "Offshore Leistung [GW]": st.column_config.NumberColumn("Offshore Leistung [GW]", format="%.2f"),
                    "Offshore Erzeugung [TWh]": st.column_config.NumberColumn("Offshore Erzeugung [TWh]", format="%.2f"),
                    "Volllaststunden [h/a]": st.column_config.NumberColumn("Volllaststunden [h/a]", format="%.1f"),
                    "CAPEX spez. [EUR/kW]": st.column_config.NumberColumn("CAPEX spez. [EUR/kW]", format="%.2f"),
                    "CAPEX gesamt [Mio. EUR]": st.column_config.NumberColumn("CAPEX gesamt [Mio. EUR]", format="%.2f"),
                    "OPEX gesamt/a [Mio. EUR]": st.column_config.NumberColumn("OPEX gesamt/a [Mio. EUR]", format="%.2f"),
                    "LCOE [ct/kWh]": st.column_config.NumberColumn("LCOE [ct/kWh]", format="%.2f"),
                },
            )

        if "df_biomasse_kosten" in st.session_state:
            variante_anzeige=st.session_state.get("variante_biomasse", "niedrig")
            st.subheader(f"Biomasse-Kosten & Volllaststunden (Simulation, Szenario: {variante_anzeige})")
            st.caption("Basisberechnung mit Studienwerten, Kostenberechnung mit berechneten Simulationswerten." \
            "Substratpreise und Entwicklung aus Studienwerten in OPEX berücksichtigt.")
            st.dataframe(
                st.session_state["df_biomasse_kosten"],
                width="stretch",
                hide_index=True,
                column_config={
                    "Jahr": st.column_config.NumberColumn("Jahr", format="%d"),
                    "Biomasse Leistung [GW]": st.column_config.NumberColumn("Biomasse Leistung [GW]", format="%.2f"),
                    "Biomasse Erzeugung [TWh]": st.column_config.NumberColumn("Biomasse Erzeugung [TWh]", format="%.2f"),
                    "Volllaststunden [h/a]": st.column_config.NumberColumn("Volllaststunden [h/a]", format="%.1f"),
                    "CAPEX spez. [EUR/kW]": st.column_config.NumberColumn("CAPEX spez. [EUR/kW]", format="%.2f"),
                    "CAPEX gesamt [Mio. EUR]": st.column_config.NumberColumn("CAPEX gesamt [Mio. EUR]", format="%.2f"),
                    "OPEX gesamt/a [Mio. EUR]": st.column_config.NumberColumn("OPEX gesamt/a [Mio. EUR]", format="%.2f"),
                    "LCOE [ct/kWh]": st.column_config.NumberColumn("LCOE [ct/kWh]", format="%.2f"),

                },
            )

        if "df_wasserkraft_kosten" in st.session_state:
            variante_anzeige=st.session_state.get("variante_wasserkraft", "niedrig")
            st.subheader(f"Wasserkraft-Kosten & Volllaststunden (Simulation, Szenario: {variante_anzeige})")
            st.caption("Aufgrund fehlender Daten, Annahme WACC= $5%$ und OPEX_var= 0 EUR/kWh")
            st.dataframe(
                st.session_state["df_wasserkraft_kosten"],
                width="stretch",
                hide_index=True,
                column_config={
                    "Jahr": st.column_config.NumberColumn("Jahr", format="%d"),
                    "Wasserkraft Leistung [GW]": st.column_config.NumberColumn("Wasserkraft Leistung [GW]", format="%.2f"),
                    "Wasserkraft Erzeugung [TWh]": st.column_config.NumberColumn("Wasserkraft Erzeugung [TWh]", format="%.2f"),
                    "Volllaststunden [h/a]": st.column_config.NumberColumn("Volllaststunden [h/a]", format="%.1f"),
                    "CAPEX spez. [EUR/kW]": st.column_config.NumberColumn("CAPEX spez. [EUR/kW]", format="%.2f"),
                    "CAPEX gesamt [Mio. EUR]": st.column_config.NumberColumn("CAPEX gesamt [Mio. EUR]", format="%.2f"),
                    "OPEX gesamt/a [Mio. EUR]": st.column_config.NumberColumn("OPEX gesamt/a [Mio. EUR]", format="%.2f"),
                    "LCOE [ct/kWh]": st.column_config.NumberColumn("LCOE [ct/kWh]", format="%.2f"),
                },
            )

        if "df_batteriespeicher_kosten" in st.session_state:
            variante_anzeige=st.session_state.get("variante_batterie", "niedrig")
            test=st.session_state.get("eta_kurz_prozent")
            st.subheader(f"Kurzzeitspeicher: Batteriespeicher & Volllaststunden (Simulation, Szenario: {variante_anzeige}, $\eta$={test})")
            st.caption("Berechnung mit Studienwerten und Wirkungsgrad aus Simulation. LCOE fällt so hoch aus," \
            "da die Langzeitspeicherung in der Simulation nur wenige Vollaststunden hat." \
            "Bei Erhöhter erzeugung und Speicherung sinkt LCOE.")
            st.dataframe(
                st.session_state["df_batteriespeicher_kosten"],
                width="stretch",
                hide_index=True,
                column_config={
                    "Jahr": st.column_config.NumberColumn("Jahr", format="%d"),
                    "Batteriespeicher Leistung [GW]": st.column_config.NumberColumn("Batteriespeicher Leistung [GW]", format="%.2f"),
                    "Batteriespeicher Erzeugung [TWh]": st.column_config.NumberColumn("Batteriespeicher Erzeugung [TWh]", format="%.2f"),
                    "Volllaststunden [h/a]": st.column_config.NumberColumn("Volllaststunden [h/a]", format="%.1f"),
                    "CAPEX spez. [EUR/kW]": st.column_config.NumberColumn("CAPEX spez. [EUR/kW]", format="%.2f"),
                    "CAPEX gesamt [Mio. EUR]": st.column_config.NumberColumn("CAPEX gesamt [Mio. EUR]", format="%.2f"),
                    "OPEX gesamt/a [Mio. EUR]": st.column_config.NumberColumn("OPEX gesamt/a [Mio. EUR]", format="%.2f"),
                    "LCOE [ct/kWh]": st.column_config.NumberColumn("LCOE [ct/kWh]", format="%.2f"),
                },
            )

        if "df_gud_h2_kosten" in st.session_state:
            variante_anzeige=st.session_state.get("variante_gud_h2", "niedrig")
            test=st.session_state.get("eta_entladen_prozent")
            st.subheader(f"Langzeitspeicher: Wasserstoff-Kosten & Volllaststunden (Simulation, Szenario: {variante_anzeige}, $\eta$={test})")
            st.caption("Berechnung mit Studienwerten und Wirkungsgrad aus Simulation. LCOE fällt so hoch aus," \
            "da die Langzeitspeicherung in der Simulation nur wenige Vollaststunden hat." \
            "Bei Erhöhter erzeugung und Speicherung sinkt LCOE.")
            st.dataframe(
                st.session_state["df_gud_h2_kosten"],
                width="stretch",
                hide_index=True,
                column_config={
                    "Jahr": st.column_config.NumberColumn("Jahr", format="%d"),
                    "GuD-H2 Leistung [GW]": st.column_config.NumberColumn("GuD-H2 Leistung [GW]", format="%.2f"),
                    "GuD-H2 Erzeugung [TWh]": st.column_config.NumberColumn("GuD-H2 Erzeugung [TWh]", format="%.2f"),
                    "Volllaststunden [h/a]": st.column_config.NumberColumn("Volllaststunden [h/a]", format="%.1f"),
                    "CAPEX spez. [EUR/kW]": st.column_config.NumberColumn("CAPEX spez. [EUR/kW]", format="%.2f"),
                    "CAPEX gesamt [Mio. EUR]": st.column_config.NumberColumn("CAPEX gesamt [Mio. EUR]", format="%.2f"),
                    "OPEX gesamt/a [Mio. EUR]": st.column_config.NumberColumn("OPEX gesamt/a [Mio. EUR]", format="%.2f"),
                    "LCOE [ct/kWh]": st.column_config.NumberColumn("LCOE [ct/kWh]", format="%.2f"),
                },
            )

        if "df_reservekraftwerk_kosten" in st.session_state:
            variante_anzeige=st.session_state.get("variante_reservekraftwerk", "niedrig")
            test=st.session_state.get("eta_reserve_prozent")
            st.subheader(f"Reservekraftwerke: Kosten & Volllaststunden (Simulation, Szenario: {variante_anzeige}, $\eta$={test})")
            st.caption("Berechnung mit Studienwerten und Wirkungsgrad aus Simulation. LCOE fällt so hoch aus," \
            "da die Langzeitspeicherung in der Simulation nur wenige Vollaststunden hat." \
            "Bei Erhöhter erzeugung und Speicherung sinkt LCOE.")
            st.dataframe(
                st.session_state["df_reservekraftwerk_kosten"],
                width="stretch",
                hide_index=True,
                column_config={
                    "Jahr": st.column_config.NumberColumn("Jahr", format="%d"),
                    "Reservekraftwerk Leistung [GW]": st.column_config.NumberColumn("Reservekraftwerk Leistung [GW]", format="%.2f"),
                    "Reservekraftwerk Erzeugung [TWh]": st.column_config.NumberColumn("Reservekraftwerk Erzeugung [TWh]", format="%.2f"),
                    "Volllaststunden [h/a]": st.column_config.NumberColumn("Volllaststunden [h/a]", format="%.1f"),
                    "CAPEX spez. [EUR/kW]": st.column_config.NumberColumn("CAPEX spez. [EUR/kW]", format="%.2f"),
                    "CAPEX gesamt [Mio. EUR]": st.column_config.NumberColumn("CAPEX gesamt [Mio. EUR]", format="%.2f"),
                    "OPEX gesamt/a [Mio. EUR]": st.column_config.NumberColumn("OPEX gesamt/a [Mio. EUR]", format="%.2f"),
                    "LCOE [ct/kWh]": st.column_config.NumberColumn("LCOE [ct/kWh]", format="%.2f"),
                },
            )

    #Kosten nur für das ausgewählte Jahr anzeigen
    if "ziel_jahr" in st.session_state:
        ziel_jahr_anzeige= st.session_state["ziel_jahr"]

        technologien_kosten=[
            ("Photovoltaik", "df_pv_kosten", "variante_pv"),
            ("Wind Offshore", "df_offshore_kosten", "variante_offshore"),
            ("Wind Onshore", "df_onshore_kosten", "variante_onshore"),
            ("Biomasse", "df_biomasse_kosten", "variante_biomasse"),
            ("Wasserkraft", "df_wasserkraft_kosten", "variante_wasserkraft"),
            ("Batteriespeicher", "df_batteriespeicher_kosten", "variante_batterie"),
            ("Langzeitspeicher (GuD-H2)", "df_gud_h2_kosten", "variante_gud_h2"),
            ("Reservekraftwerke", "df_reservekraftwerk_kosten", "variante_reservekraftwerk"),
        ]

        zieljahr_kosten_zeilen= []
        for label, state_key, variante_key in technologien_kosten:
            df_k= st.session_state.get(state_key) #hole den Key
            if df_k is not None and not df_k.empty: #Wenn nicht none oder leer ist dann haste nen treffer!!!
                treffer= df_k[df_k["Jahr"]==ziel_jahr_anzeige] #Treffer wenn Jahr in schleife dem Zieljahr entspricht
                if not treffer.empty:

                    zeile=treffer.iloc[0] #wenn nicht empty dann füge alles zusammen
                    szenario_wert=st.session_state.get(variante_key, "niedrig" )
                    zieljahr_kosten_zeilen.append({
                        "Technologie": label,
                        "Kostenszenario": szenario_wert,
                        "CAPEX spez. [EUR/kW]": zeile["CAPEX spez. [EUR/kW]"],
                        "CAPEX gesamt [Mio. EUR]": zeile["CAPEX gesamt [Mio. EUR]"],
                        "OPEX gesamt/a [Mio. EUR]": zeile["OPEX gesamt/a [Mio. EUR]"],
                        "LCOE [ct/kWh]": zeile["LCOE [ct/kWh]"],                        
                        })

        if zieljahr_kosten_zeilen:
            df_kosten_zieljahr= pd.DataFrame(zieljahr_kosten_zeilen)
            summenzeile= pd.DataFrame([{
                "Technologie":"Summe",
                "Kostenszenario": "-",
                "CAPEX spez. [EUR/kW]": float("nan"),
                "CAPEX gesamt [Mio. EUR]": df_kosten_zieljahr["CAPEX gesamt [Mio. EUR]"].sum(),
                "OPEX gesamt/a [Mio. EUR]": df_kosten_zieljahr["OPEX gesamt/a [Mio. EUR]"].sum(),
                "LCOE [ct/kWh]": float("nan"),
                }]
            )

            df_kosten_mit_summe=pd.concat([df_kosten_zieljahr,summenzeile], ignore_index=True)
            st.dataframe(df_kosten_mit_summe, width="stretch",hide_index=True)
    #--------------Installierte Leistung (Marios)-------------------------
    #sofern zwischengespeicherte Daten vorliegen:
    if "df_leistungen" in st.session_state:
         st.subheader("Entwicklung der installierten Leistung")
         fig_leistung = plot_installierte_leistung( #Übergabe der Leistungen und des Zieljahrs für Meilensteinanzeige
              st.session_state["df_leistungen"],
              st.session_state["ziel_jahr"],
              )
         st.plotly_chart(fig_leistung, width="stretch")

    #-----------------------------------------

    #--------------Gesamtbruttoverbrauch (Marios)-------------------------
    #sofern zwischengespeicherte Daten vorliegen:
    if "df_verbrauch" in st.session_state:
         st.subheader("Entwicklung des Gesamtbruttoverbrauchs")
         fig_gesamtverbrauch = plot_gesamtbruttoverbrauch( #Übergabe der Leistungen und des Zieljahrs für Meilensteinanzeige
              st.session_state["df_verbrauch"],
              st.session_state["ziel_jahr"],
              )
         st.plotly_chart(fig_gesamtverbrauch, width="stretch")

    #-----------------------------------------

    #--------------Gesamterzeugung (Marios)-------------------------
        #sofern zwischengespeicherte Daten vorliegen:
    if "df_gesamterzeugung" in st.session_state:
        st.subheader("Entwicklung der Gesamterzeugung")
        st.caption(
             "Gesamterzeugung aus PV, Wind On- und Offshore, Biomasse und Wasserkraft in TWh"
        )
        fig_gesamterzeugung = plot_gesamterzeugung( #Übergabe der Leistungen und des Zieljahrs für Meilensteinanzeige
             st.session_state["df_gesamterzeugung"],
             st.session_state["ziel_jahr"],
        )
        st.plotly_chart(fig_gesamterzeugung, width="stretch")
    
        #-----------------------------------------

    
    if "df_simulationen" in st.session_state:
        df_simulationen = st.session_state["df_simulationen"]
        verfuegbare_jahre=sorted(df_simulationen.keys())
        #st.write(df_simulationen.columns)
        #st.write(len(df_simulationen))
        

        ausgewaehltes_jahr=st.selectbox(
            "Simuliertes Jahr für Diagramme wählen",
            options=verfuegbare_jahre,
            index=len(verfuegbare_jahre) - 1,
            key="jahr_diagramme_unten",
        )
        df_simulationen=df_simulationen[ausgewaehltes_jahr]

        
        #========================================von dary===================================================

        st.subheader("Dunkelflauten und PV-/Wind-Erzeugung")
        st.caption(
            "Rot markierte Viertelstunden zeigen eine Dunkelflaute (Ja). "
            "PV + Wind enthält die Anpassung durch die Dunkelflautensimulation. "
            "Zum Vergrößern einen Zeitraum im Diagramm aufziehen; "
            "ein Doppelklick setzt den Zoom zurück."
        )
        st.plotly_chart(dunkelflauten_graph(df_simulationen), width='stretch')
        st.subheader("Hellbriesen und Erzeuger-Peaks")
        erzeuger_auswahl = st.multiselect(
            "Erzeuger für den Hellbriesen-Plot",
            options=["PV", "Onshore", "Offshore"],
            default=["PV", "Onshore", "Offshore"],
        )
        st.caption(
            "Oben: Erzeugung und markiertes Maximum je Hellbrisen-Ereignis. "
            "Unten: Hellbrise aktiv (Ja/Nein). Für eine Einzelansicht nur einen "
            "Erzeuger auswählen. Zum Vergrößern einen Zeitraum aufziehen; "
            "ein Doppelklick setzt den Zoom zurück."
        )
        if not erzeuger_auswahl:
            st.info("Bitte mindestens einen Erzeuger auswählen.")
        elif all(f"Hellbrise {e}" in df_simulationen for e in erzeuger_auswahl):
            st.plotly_chart(
                hellbriesen_graph(df_simulationen, erzeuger_auswahl), width='stretch'
            )
        else:
            st.info("Bitte die Simulation erneut starten, um Hellbriesen anzuzeigen.")
        #===========================================================================================


        
        #hier ausgabe der Erzeugungen Wind,PV, Wasser usw.z.Zt als Line. wird noch geändert
        fig=simuliere_ee_erzeugung(df_simulationen)
        st.subheader("Simulation der Erzeugungen in MWh")
        st.plotly_chart(fig, width='stretch')

        #hier Ausgabe Erzeugung, Verbrauch und Bilanz. z.Zt als bar. später als Überlagerung
        # #sorry kai, aber ich muss hier mal reingrätschen
        fig1=erzeugung_verbrauch_vergleich(df_simulationen)
        fig2=vergleich_fehlmenge_ueberschuss(df_simulationen)
        st.subheader("Simulation und Vergleich von Erzeugung und Verbrauch")

        #Maximale und mittlere Restlast ausgeben
        max_restlast = df_simulationen["Restlast [GW]"].max()
        mittel_restlast = df_simulationen["Restlast [GW]"].mean()
        col1, col2 = st.columns(2)
        
        with col1:
                st.metric("Mittlere Restlast",f"{mittel_restlast:.1f} GW")
        
        with col2:
                st.metric("Maximale Restlast",f"{max_restlast:.1f} GW")

        #Ausgabe von zwei Plots auf einer höhe
        col1, col2=st.columns(2)
        with col1:
                st.plotly_chart(fig1,width='stretch')

        with col2: 
                st.plotly_chart(fig2,width='stretch')

        #hier Ausgabe von Überschuss und Fehlmenge und Restlast
        #fig=produktionsmenge_vergleich(df_simulationen)
        #st.subheader("Übersicht Überschuss, Fehlmenge und Restlast")
        #st.plotly_chart(fig,width='stretch')


        #Erzeugung/Verbrauch alleine als line
        fig=verhaeltnis_erzeugung_verbrauch(df_simulationen)
        st.subheader("Übersicht Erzeuger-Verbraucherverhältnis")
        st.plotly_chart(fig,width='stretch')

        #Erzeugung/Verbrauch alleine als line
        st.info(f"Verwendetes Verbrauchsprofil: {st.session_state['letztes_verbrauchsReferenzJahr']}")

        st.subheader("Vergleich Verbrauch Referenzjahr und Auswahljahr")
        fig=plot_verbrauch_referenz(df_simulationen)
        st.plotly_chart(fig,width='stretch')


        # ==================== Speicher, Reserve & Systembilanz ====================
        st.subheader(f"Speicher & Reserve ({ausgewaehltes_jahr})")

        col_sp1, col_sp2 = st.columns(2)
        with col_sp1:
            st.plotly_chart(plot_speicher_fuellstaende(df_simulationen), width='stretch')
        with col_sp2:
            st.plotly_chart(plot_fehlmenge_deckung(df_simulationen), width='stretch')

        st.divider()


        if "df_abregelung" in st.session_state:
            st.subheader("Abregelung/Export pro simuliertes Jahr")
            fig_abregelung= plot_abregelung_jahre(
                st.session_state["df_abregelung"],
                st.session_state["ziel_jahr"])
            st.plotly_chart(fig_abregelung, width='stretch')





    else:
        st.warning("Erst Simulation durchführen")
    

    










    










    
    # #2 spalten erstellen für version und autor
    # col_links, col_rechts=st.columns(2)
    # with col_links:
    #     szenario_version=st.text_input(
    #         "Szenario-Version", value="(erforderlich)"
    #     )
    # with col_rechts:
    #     szenario_autor=st.text_input(
    #         "Szenario-Autor", value="(erforderlich)"
    #     )
    # st.divider()


# #abschnitt last(verbrauch) pro sektor ----------
#     st.subheader("Last(verbrauch)-pro Sektor")
#     st.write("Haushalte(Standardlastprofil)")
    
    
#     szenario_lastprofil_haushalt_basis=st.text_input(
#             "Lastprofil für Haushalt_Basis", value=""
#         )
    
    
    # #2 spalten erstellen für verbrauch hausalte 2030 und 2045
    # col_links, col_rechts=st.columns(2)
    # with col_links:
    #     szenario_eingabe_verbrauch_haushalt_2030=st.number_input(
    #         "Verbrauch Haushalte[TWh] 2030", value=120
    #     )
    # with col_rechts:
    #     szenario_eingabe_verbrauch_haushalt_2045=st.number_input(
    #         "Verbrauch Haushalte[TWh] 2045", value=120
    #     )
        
        
        
        
 




#---------- wärmepumpem ----------
    #st.divider()
    #st.subheader("neue Parameter")
    
    #2030
    #st.write("Jahr 2030")
    
    #2 spalten erstellen für verbrauch installierte wp(stück) + wärmebedarf
    #col_links, col_rechts=st.columns(2)
    #with col_links:
     #   szenario_eingabe_installierte_wp_2030=st.number_input(
      #      "Installierte WP(Stück)", value=3000000
       # )
           
    #with col_rechts:
     #   szenario_waermebedarf_wp_in_kwprojahr_2030=st.number_input(
      #      "Wärmebedarf/Wp[kWh/Jahr]", value=51000
       # )
        
        
    #2 spalten erstellen für cop und wetterdaten
    #col_links, col_rechts=st.columns(2)
    #with col_links:
    #    szenario_eingabe_cop_2030=st.number_input(
    #        "COP Ø 2030", value=3.40
    #    )
        
    #with col_rechts:
    #    szenario_eingabe_wetterdaten_2030=st.number_input(
     #       "Wetterdaten"
     #   )
        
        
        
        
        
        
        
#---------------------------für die simulation----------------------------------

        
  




#----------------------------------------















#---------- tab5 ----------

elif(auswahl_nav=="Erklärungen"):
    
    st.title("4. coming soon...")
    
    st.write("Mein code funktioniert nicht: Ich weiß nicht warum")
    st.write("Mein code funktioniert: ich weiß absolut nicht warum")
    
    st.write("")
    st.write("Hardware: Das Teil am Computer, auf das man einschlagen kann, wenn die Software nicht funktioniert")
    st.write("Software: Das Teil, das man nicht sehen kann, aber dafür bezahlt")
    
    st.write("")
    st.write("Der Unterschied zwischen Windows und einem U-Boot? Wenn man ein Fenster öffnet, sterben beim U-Boot weniger Menschen")

    st.write("")
    st.write("Theoriewissen ist, wenn man etwas weiß, aber nicht umsetzt. "
            "Praxiswissen ist, wenn man etwas umsetzen kann, ohne die Hintergründe zu verstehen. " \
            "In diesen heiligen Hallen der Informatik findet man beides nicht: " \
            "Wir wissen nicht was wir machen und auch nicht was passiert =D")

#kpi karten