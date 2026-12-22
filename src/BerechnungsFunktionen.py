import pandas as pd
import plotly.express as px
#go ist zum Testen da
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from DataFunktionen import setUpGesamtcsv, setUpJahresStatistikcsv, setUpErzeugerProfil
import plotly.express as px



def haeufigkeitsverteilung_EE():

    dfGesamt = setUpGesamtcsv()

    ee_intervallgrenzen = list(range(0, 170, 10))

    dfGesamt["EE_Intervall"] = pd.cut(dfGesamt["EE_Anteil"], bins=ee_intervallgrenzen, include_lowest=True)

    EE_Intervall_Haeufigkeit = dfGesamt["EE_Intervall"].value_counts(sort=False)

    fig = px.bar(
        x=EE_Intervall_Haeufigkeit.index.astype(str),
        y=EE_Intervall_Haeufigkeit.values
    )

    # Diagramm mit einem Titel und Achsenbeschriftungen versehen
    fig.update_layout(
        title="Häufigkeitsverteilung der EE-Anteile (2020-2026)",
        xaxis_title="Anteil erneuerbarer Energien [%]",
        yaxis_title="Anzahl der Viertelstunden"
    )

    fig.show()
    
    
    #kai
def erzeuge_ee_histogramm(df_eingabe):
    fig=px.histogram(
        data_frame=df_eingabe,
        x="EE_Anteil",
        nbins=32,
        title="Häufigkeitsverteilung des erneuerbaren Anteils",
        #labels={"EE_Anteil": "Erneuerbarer Anteil[%]"}
        color_discrete_sequence=["#2ecc71"]
    )
    
    #5% lücke zwischen balken
    fig.update_layout(bargap=0.05, title_font_size=18, hovermode="x unified",
                      xaxis_title="Erneuerbarer Anteil [%]",
                      yaxis_title="Anzahl Viertelstunden",
                      height=700,
                      )
    
    
    #geändert
    #fig.update_layout(
    #    template="plotly_white", #geändert
    #    paper_bgcolor="white", #geändert
    #    plot_bgcolor="white", #geändert
    #    font=dict(color="black"),
    #    xaxis=dict(
    #        tickfont=dict(color="black", size=28),
    #        title_font=dict(color="black", size=28),
    #        gridcolor="#E5E7EB"
    #    ),
    #    yaxis=dict(
    #        tickfont=dict(color="black", size=28),
    #        title_font=dict(color="black", size=28),
    #        gridcolor="#E5E7EB"
    #    ),
        
        
    #    font_color="#111111", #geändert
       
    #)
    
    #rote linie bei 100% deckung
    fig.add_vline(x=100,
                  line_dash="dash",
                  line_color="red",
                  line_width=2,
                  annotation_text="100% Deckung",
                  annotation_position="top right",
                  annotation_font=dict(color="white", size=14), #geändert
                  )
    
    #gelbe linie bei 80% deckung
    fig.add_vline(x=80,
                      line_dash="dash",
                      line_color="yellow",
                      line_width=2,
                      annotation_text="80% Deckung",
                      annotation_position="top right",
                      annotation_font=dict(color="white", size=14), #geändert
                      )
    
    #5% balkenraster sauber ab 0 ausrichten, erste intervalle 0 bis 10 frei lassen
    fig.update_traces(xbins=dict(start=0.0, size=5.0))
    
    #range zwingt x achse, bei 0 bis 155 zu zeigen
    fig.update_xaxes(range=[0, 155], dtick=10)
    
    return fig



#---------- Funktion zum erstellen eines Kreisdiagtramms ----------
#kai
def erzeuge_kreisdiagram_spalten(df_eingabe):
    #erzeugungsspalten auswählen
    spalten_erzeugung=["Biomasse [MWh] Originalauflösungen","Wasserkraft [MWh] Originalauflösungen","Wind Offshore [MWh] Originalauflösungen","Wind Onshore [MWh] Originalauflösungen","Photovoltaik [MWh] Originalauflösungen","Sonstige Erneuerbare [MWh] Originalauflösungen","Kernenergie [MWh] Originalauflösungen","Braunkohle [MWh] Originalauflösungen","Steinkohle [MWh] Originalauflösungen","Erdgas [MWh] Originalauflösungen","Pumpspeicher [MWh] Originalauflösungen_x","Sonstige Konventionelle [MWh] Originalauflösungen",]
    
    #summen über zeitraum berechnen
    df_mix=df_eingabe[spalten_erzeugung].sum().reset_index()
    df_mix.columns=["Energieträger", "Erzeugung MWh"]
    
    #beschriftungen bereinigen?
    df_mix["Energieträger"]=df_mix["Energieträger"].str.replace(" [MWh] Originalauflösungen", "", regex=False)
    
    
    #kreisdiagramm erstellen
    fig=px.pie(
        df_mix,
        names="Energieträger",
        values="Erzeugung MWh",
        title="Gesamter Erzeugungsmix seit 2020",
        hole=0.4, #kreisoptik 0.4
    )
    
    
    #anzeige details
    fig.update_traces(textinfo="percent+label", textposition="outside")
    fig.update_layout(title_font_size=18, showlegend=True,
                      height=900,)
    
    
    return fig
    
    
#---------- Funktion zum erstellen eines gestapelten Flächendiagramms ----------
#kai
def erzeuge_zeitreihen_chart(df_eingabe):
    spalten_erzeugung=["Biomasse [MWh] Originalauflösungen","Wasserkraft [MWh] Originalauflösungen","Wind Offshore [MWh] Originalauflösungen","Wind Onshore [MWh] Originalauflösungen","Photovoltaik [MWh] Originalauflösungen","Sonstige Erneuerbare [MWh] Originalauflösungen","Kernenergie [MWh] Originalauflösungen","Braunkohle [MWh] Originalauflösungen","Steinkohle [MWh] Originalauflösungen","Erdgas [MWh] Originalauflösungen","Pumpspeicher [MWh] Originalauflösungen_x","Sonstige Konventionelle [MWh] Originalauflösungen",]
    #spalten_erzeugung=spalten_erzeugung.str.replace(" [MWh] Originalauflösungen", "", regex=False) funktioniert nicht
    
    fig=px.area(
        data_frame=df_eingabe,
        x="Datum von",
        y=spalten_erzeugung,
        title="Stromerzeugung nach Energieträgern im Zeitverlauf",
    )
    
    #beschriftungen bereinigen, damit nicht "Orginalaufösungen steht"
    fig.for_each_trace(
        lambda trace: trace.update(
            name=trace.name.replace(" [MWh] Originalauflösungen", "")
        )
    )
    
    fig.update_layout(
        hovermode="x unified",
        height=650,
        xaxis_title="Datum/ Uhrzeit",
        yaxis_title="Erzeugung [MWh]",
    )
    
    
    return fig

#Simulation (Marios)
#Zunächst in V1 line plots.  Ich habe vor da nachzubessern. Gerne Feedback!
#Es könnte auch sein, dass ich so eine zeitauflösungsstufe mache wie in Tab 2 von Kai. es sind sonst einfach echt Viele Werte auf einmal
def simuliere_ee_erzeugung(df):
    spalten_erzeugung_simulation={"PV [MWh]" :"gold",
           "Wind Onshore [MWh]" :"blue",
           "Wind Offshore [MWh]" :"lightblue",
           "Biomasse [MWh]" :"green",
           "Wasserkraft [MWh]" :"orange"}
    '''
    df_long=df.melt(
        id_vars=["Viertelstunde (Beginn)"],
        value_vars=spalten_erzeugung_simulation,
        var_name="Quelle",
        value_name="Erzeugung [MWh]"
    )
    
    fig=px.area(
        df_long,
        x="Viertelstunde (Beginn)",
        y="Erzeugung [MWh]",
        color='Quelle',
        title='Simulationsergebnisse Erzeugung durch erneuerbare Energieträger'
    )
    '''
    fig=go.Figure()

    for spalte,farbe in spalten_erzeugung_simulation.items():

        fig.add_trace(go.Scatter(
                x=df["Viertelstunde (Beginn)"],
                y=df[spalte],
                mode='lines',
                name=spalte,
                stackgroup='one',
                line=dict(color=farbe,width=0.5)
                ))

    fig.add_trace(
        go.Scatter(
            x=df["Viertelstunde (Beginn)"],
            y=df["EE_Erzeugung [MWh]"],
            mode='lines',
            name="Gesamterzeugung",
            line=dict(color="red", width=1)
        )
    )

    fig.update_layout(
        hovermode="x unified",
        height=600,
        #title="Simulation Erzeugungen EE",
        xaxis_title="Datum",
        yaxis_title="Erzeugung in [MWh]",
        legend_title="Quelle",
        legend=dict(                #Legende über dem Plot darstellen
                    orientation='h',
                    yanchor='bottom',
                    y=1.02,
                    xanchor='center',
                    x=0.5
                    ),
                    margin=dict(t=120,
                                b=100)
            )

    return fig


def vergleich_fehlmenge_ueberschuss(df):
    #spalten_Fehlmenge_Ueberschuss=["Fehlmenge [MWh]","Ueberschuss [MWh]"]
    fig=go.Figure()

    fig.add_trace(go.Scatter(
                x=df["Viertelstunde (Beginn)"],
                y=df["Fehlmenge [MWh]"],
                mode='lines',
                name='Fehlmenge',
                line=dict(color='red',width=0.5)
                ))

    fig.add_trace(go.Scatter(
                x=df["Viertelstunde (Beginn)"],
                y=df["Ueberschuss [MWh]"],
                mode='lines',
                fill='tozeroy',
                name='Überschuss',
                line=dict(color='green',width=0.5),
                opacity=0.7
            ))
    
    
    '''
    fig=px.area(
        df,
        x="Viertelstunde (Beginn)",
        y=spalten_Fehlmenge_Ueberschuss,
        title='Visualisierung Überschuss/Fehlmenge',
        color_discrete_sequence=['red','green']
    ) '''

    fig.update_layout(
        hovermode="x unified",
        xaxis_title="Datum",
        yaxis_title="Energie in [MWh]",
        legend_title='Beschreibung',
        legend=dict(                #Legende über dem Plot darstellen
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='center',
            x=0.5
        ),
        margin=dict(t=120,
                    b=100)
    )

    return fig


#Vergleich zwischen Erzeugung, Verbrauch und Bilanz. kann man gestapelt darstellen oder so
def erzeugung_verbrauch_vergleich(df):
    fig=go.Figure()
    fig.add_trace(go.Scatter(
        x=df["Viertelstunde (Beginn)"],
        y=df["EE_Erzeugung [MWh]"],
        mode='lines',
        fill='tozeroy',
        name='EE-Erzeugung',
        line=dict(width=0.5),
        opacity=0.7
    ))

    fig.add_trace(go.Scatter(
            x=df["Viertelstunde (Beginn)"],
            y=df["Verbrauch [MWh]"],
            mode='lines',
            fill='tozeroy',
            name='Verbrauch',
            line=dict(width=0.5),
            opacity=0.7
        ))

    fig.add_trace(go.Scatter(
                x=df["Viertelstunde (Beginn)"],
                y=df["Bilanz [MWh]"],
                mode='lines',
                name='Bilanz',
                line=dict(color='red',width=0.5)
            ))

    fig.update_layout(
        hovermode="x unified",
        title="Vergleich Erzeugung und Verbrauch",
        xaxis_title="Datum",
        yaxis_title="Energie in MWh",
        legend_title='Kategorie',
        legend=dict(                #Legende über dem Plot darstellen
                    orientation='h',
                    yanchor='bottom',
                    y=1.02,
                    xanchor='center',
                    x=0.5
                    ),
                    margin=dict(t=120,
                                b=100)

    )

    return fig

#Hier muss restlast noch in seine Eigene Y-Achse gepackt werden, da keine Energie sondern eine Leistung
#def produktionsmenge_vergleich(df):
    fig=px.line(
            df,
            x="Viertelstunde (Beginn)",
            y=["Ueberschuss [MWh]", "Fehlmenge [MWh]"],
            color_discrete_map={
                 "Ueberschuss [MWh]": "green"
            }
    )
    for trace in fig.data:
        trace.opacity=0.5

    fig.update_layout(
        hovermode="x unified",
        title="Aussortieren von Produktionsmengenvergleich",
        xaxis_title="Datum",
        yaxis_title="Energie in MWh"
    
        )
    
    return fig

def verhaeltnis_erzeugung_verbrauch(df):
    fig=px.line(
            df,
            x="Viertelstunde (Beginn)",
            y=["Erzeugung / Verbrauch [%]"],
        )
    fig.update_layout(
        hovermode="x unified",
        title="Verhältnis zwischen Erzeugung und Verbrauch",
        xaxis_title="Datum",
        yaxis_title="Anteil in Prozent",
        legend_title="Verhältnis",
        legend=dict(                #Legende über dem Plot darstellen
                    orientation='h',        
                    yanchor='bottom',        
                    y=1.02,
                    xanchor='center',
                    x=0.5
                    ),
                    margin=dict(t=120,b=100)     
    
        )
    return fig

def plot_verbrauch_referenz(df):

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["Viertelstunde (Beginn)"],
            y=df["Verbrauch [MWh]"],
            mode="lines",
            name="Verbrauch",
            line=dict(color="blue")
        )
    )
    fig.update_layout(
            hovermode="x unified",
            xaxis_title="Datum",
            yaxis_title="Energie in [MWh]"
            )

    return fig





def hellbriesen_graph(df, erzeuger=None):
    """Wie der Dunkelflauten-Plot, mit Einzelkurven und Maximum je Ereignis."""
    from HellbriesenSimulation import ERZEUGUNGSSPALTEN

    if erzeuger is None:
        erzeuger = list(ERZEUGUNGSSPALTEN)
    farben = {"PV": "#d99b00", "Onshore": "#2980b9", "Offshore": "#16a085"}
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True,
        row_heights=[0.75, 0.25], vertical_spacing=0.08,
        subplot_titles=("Erzeugung je Erzeuger", "Hellbrise je Viertelstunde"),
    )
    if df.empty:
        fig.add_annotation(text="Keine Simulationsdaten vorhanden", showarrow=False)
        return fig

    # Positionsindex verhindert Mehrdeutigkeiten bei mehrfachen DataFrame-Indizes.
    df = df.reset_index(drop=True)
    zeit = df["Viertelstunde (Beginn)"]
    if not pd.api.types.is_datetime64_any_dtype(zeit):
        zeit = pd.to_datetime("2000 " + zeit, format="%Y %d.%m. %H:%M")
    zeit_stufen = zeit.tolist() + [zeit.iloc[-1] + pd.Timedelta(minutes=15)]

    for quelle in erzeuger:
        werte = df[ERZEUGUNGSSPALTEN[quelle]]
        aktiv = df[f"Hellbrise {quelle}"].eq(1)
        status_text = aktiv.map({True: "Ja", False: "Nein"}).tolist()
        status_text.append(status_text[-1])
        fig.add_trace(go.Scatter(
            x=zeit_stufen, y=werte.tolist() + [werte.iloc[-1]],
            mode="lines", name=quelle, legendgroup=quelle,
            line=dict(color=farben[quelle], width=1.5, shape="hv"),
            customdata=status_text,
            hovertemplate=("%{x|%d.%m. %H:%M}<br>" + quelle
                           + ": %{y:.2f} MWh<br>Hellbrise: %{customdata}<extra></extra>"),
        ), row=1, col=1)

        # Bei gleichen Maxima wird die erste Viertelstunde des Ereignisses markiert.
        ereignis = aktiv.ne(aktiv.shift()).cumsum()
        peaks = werte[aktiv].groupby(ereignis[aktiv]).idxmax().tolist()
        fig.add_trace(go.Scatter(
            x=zeit.loc[peaks], y=werte.loc[peaks], mode="markers",
            name=f"{quelle}: Ereignis-Maximum", legendgroup=quelle,
            marker=dict(color=farben[quelle], size=8, symbol="diamond"),
            hovertemplate=("%{x|%d.%m. %H:%M}<br>" + quelle
                           + " PeTrueak: %{y:.2f} MWh<extra></extra>"),
        ), row=1, col=1)
        status = aktiv.astype(int).tolist()
        fig.add_trace(go.Scatter(
            x=zeit_stufen, y=status + [status[-1]], mode="lines",
            name=f"Hellbrise {quelle}", legendgroup=quelle, showlegend=False,
            line=dict(color=farben[quelle], width=1, shape="hv"),
            fill="tozeroy", opacity=0.4, customdata=status_text,
            hovertemplate=("%{x|%d.%m. %H:%M}<br>Hellbrise " + quelle
                           + ": %{customdata}<extra></extra>"),
        ), row=2, col=1)

    fig.update_yaxes(title_text="Erzeugung [MWh / Viertelstunde]", rangemode="tozero", row=1, col=1)
    fig.update_yaxes(tickvals=[0, 1], ticktext=["Nein", "Ja"], range=[-0.05, 1.1], row=2, col=1)
    fig.update_xaxes(tickformat="%d.%m.<br>%H:%M", hoverformat="%d.%m. %H:%M")
    fig.update_xaxes(title_text="Viertelstunde (Beginn)", row=2, col=1)
    fig.update_layout(
        title="Hellbriesen und Erzeugung aus PV / Wind",
        hovermode="x unified", height=650,
        legend=dict(orientation="h", y=-0.2, groupclick="togglegroup"),
    )
    return fig


def dunkelflauten_graph(df):
    """Zeigt simulierte PV-/Wind-Erzeugung und Dunkelflauten je Viertelstunde.

    In den Simulationsdaten bedeutet Dunkelflaute == 0 eine aktive Dunkelflaute.
    Die gemeinsame Erzeugung enthält bereits die Dunkelflauten-Anpassung.
    """
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True,
        row_heights=[0.75, 0.25], vertical_spacing=0.08,
        subplot_titles=("PV + Wind", "Dunkelflaute je Viertelstunde"),
    )

    if df.empty:
        fig.add_annotation(text="Keine Simulationsdaten vorhanden", showarrow=False)
        return fig

    zeit = df["Viertelstunde (Beginn)"]
    if not pd.api.types.is_datetime64_any_dtype(zeit):
        # Das Jahresprofil enthält kein Jahr. 2000 erlaubt auch den 29. Februar;
        # angezeigt werden ausschließlich Tag, Monat und Uhrzeit.
        zeit = pd.to_datetime("2000 " + zeit, format="%Y %d.%m. %H:%M")

    # Eine Stufe gilt bis zum Ende der Viertelstunde, auch am Datenende.
    zeit = zeit.tolist() + [zeit.iloc[-1] + pd.Timedelta(minutes=15)]
    erzeugung = df["Wind + PV [MWh]"].tolist()
    aktiv = df["Dunkelflaute"].eq(0).astype(int).tolist()
    status_text = ["Ja" if wert else "Nein" for wert in aktiv]
    status_text.append(status_text[-1])

    fig.add_trace(go.Scatter(
        x=zeit, y=erzeugung + [erzeugung[-1]],
        mode="lines", name="PV + Wind (simuliert)",
        line=dict(color="#2980b9", width=1.5, shape="hv"),
        customdata=status_text,
        hovertemplate=("%{x|%d.%m. %H:%M}<br>PV + Wind: %{y:.2f} MWh"
                       "<br>Dunkelflaute: %{customdata}<extra></extra>"),
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=zeit, y=aktiv + [aktiv[-1]],
        mode="lines", name="Dunkelflaute",
        line=dict(color="#c0392b", width=1, shape="hv"),
        fill="tozeroy", fillcolor="rgba(192, 57, 43, 0.3)",
        customdata=status_text,
        hovertemplate=("%{x|%d.%m. %H:%M}<br>Dunkelflaute: "
                       "%{customdata}<extra></extra>"),
    ), row=2, col=1)

    fig.update_yaxes(title_text="Erzeugung [MWh / Viertelstunde]", rangemode="tozero", row=1, col=1)
    fig.update_yaxes(tickvals=[0, 1], ticktext=["Nein", "Ja"], range=[-0.05, 1.1], row=2, col=1)
    fig.update_xaxes(tickformat="%d.%m.<br>%H:%M", hoverformat="%d.%m. %H:%M")
    fig.update_xaxes(title_text="Viertelstunde (Beginn)", row=2, col=1)
    fig.update_layout(
        title="Dunkelflauten und Erzeugung aus PV + Wind",
        hovermode="x unified", height=650,
        legend=dict(orientation="h", y=-0.2),
    )
    return fig


def plot_installierte_leistung(df_leistungen, ziel_jahr):
    meilensteine= [y for y in [2030,2035,2040,2045]if y <=ziel_jahr]
    spalten = [
        ("PV [GW]", "Photovoltaik", "#f1c40f"),
        ("Wind Onshore [GW]", "Wind Onshore", "#2980b9"),
        ("Wind Offshore [GW]", "Wind Offshore", "#16a085"),
        ("Biomasse [GW]", "Biomasse", "#27ae60"),
        ("Wasserkraft [GW]", "Wasserkraft", "#8e44ad"),
    ]
    fig= go.Figure()

    for spalte, name, farbe in spalten:
        if spalte not in df_leistungen.columns:
            continue

    # Vollständiger Verlauf bis ziel_jahr
        fig.add_trace(
            go.Scatter(
                x=df_leistungen["Jahr"],
                y=df_leistungen[spalte],
                mode="lines+markers",
                name=name,
                line=dict(color=farbe, width=2),
            )
        )

        # Zusätzliche Marker für 2030, 2035, 2040, 2045 (falls <= ziel_jahr)
        df_meilen = df_leistungen[df_leistungen["Jahr"].isin(meilensteine)]
        if not df_meilen.empty:
            fig.add_trace(
                go.Scatter(
                    x=df_meilen["Jahr"],
                    y=df_meilen[spalte],
                    mode="markers+text",
                    name=f"{name} (Meilensteine)",
                    showlegend=False,
                    text=[f"{w:.1f}" for w in df_meilen[spalte]],
                    textposition="top center",
                    marker=dict(
                        color=farbe,
                        size=11,
                        symbol="diamond",
                        line=dict(color="black", width=1.5),
                    ),
                )
            )

    # Vertikale Hilfslinien für die relevanten Meilensteinjahre
    for jahr in meilensteine:
        fig.add_vline(
            x=jahr,
            line_dash="dot",
            line_color="gray",
            opacity=0.6,
        )

    fig.update_layout(
        title=f"Installierte Leistung bis {ziel_jahr} (Meilensteine: {', '.join(map(str, meilensteine)) if meilensteine else 'keine'})",
        xaxis_title="Jahr",
        yaxis_title="Installierte Leistung [GW]",
        hovermode="x unified",
        xaxis=dict(dtick=1),
        height=550,
    )
    return fig

#gleiches prinzip für Verbrauchsdaten
#Leistungen können zur CAPEX Und LCOE berechnung doch nun direkt aus der installierten Leistung berechnet werden.
#das macht mir das leben leichter ich glaube
#awesome
def plot_gesamtbruttoverbrauch(df_verbrauch, ziel_jahr):
    meilensteine= [y for y in [2030,2035,2040,2045]if y <=ziel_jahr]
    spalte = "Gesamtbruttoverbrauch [TWh]"
    farbe = "#e67e22"
    
    fig= go.Figure()

    # Vollständiger Verlauf bis ziel_jahr
    fig.add_trace(
            go.Scatter(
                x=df_verbrauch["Jahr"],
                y=df_verbrauch[spalte],
                mode="lines+markers",
                name="Gesamtbruttoverbrauch",
                line=dict(color=farbe, width=2),
            )
        )
    df_meilen = df_verbrauch[df_verbrauch["Jahr"].isin(meilensteine)]
    if not df_meilen.empty:
            fig.add_trace(
                go.Scatter(
                    x=df_meilen["Jahr"],
                    y=df_meilen[spalte],
                    mode="markers+text",
                    name=f"Meilensteine",
                    showlegend=False,
                    text=[f"{w:.1f}" for w in df_meilen[spalte]],
                    textposition="top center",
                    marker=dict(
                        color=farbe,
                        size=11,
                        symbol="diamond",
                        line=dict(color="black", width=1.5),
                    ),
                )
            )

    # Vertikale Hilfslinien für die relevanten Meilensteinjahre
    for jahr in meilensteine:
        fig.add_vline(
            x=jahr,
            line_dash="dot",
            line_color="gray",
            opacity=0.6,
        )
    meilen_text= ', '.join(map(str, meilensteine)) if meilensteine else 'keine'
    fig.update_layout(
        title=f"Gesamtbruttoverbrauch bis {ziel_jahr} (Meilensteine: {meilen_text})",
        xaxis_title="Jahr",
        yaxis_title="Gesamtbruttoverbrauch [TWh]",
        hovermode="x unified",
        xaxis=dict(dtick=1),
        height=550,
    )
    return fig

def plot_gesamterzeugung(df_gesamterzeugung, ziel_jahr):
    meilensteine= [y for y in [2030,2035,2040,2045]if y <=ziel_jahr]
    spalte = "Gesamterzeugung [TWh]"
    farbe = "#0AAD05"
    
    fig= go.Figure()

    # Vollständiger Verlauf bis ziel_jahr
    fig.add_trace(
            go.Scatter(
                x=df_gesamterzeugung["Jahr"],
                y=df_gesamterzeugung[spalte],
                mode="lines+markers",
                name="Gesamterzeugung",
                line=dict(color=farbe, width=2),
            )
        )
    df_meilen = df_gesamterzeugung[df_gesamterzeugung["Jahr"].isin(meilensteine)]
    if not df_meilen.empty:
            fig.add_trace(
                go.Scatter(
                    x=df_meilen["Jahr"],
                    y=df_meilen[spalte],
                    mode="markers+text",
                    name=f"Meilensteine",
                    showlegend=False,
                    text=[f"{w:.1f}" for w in df_meilen[spalte]],
                    textposition="top center",
                    marker=dict(
                        color=farbe,
                        size=11,
                        symbol="diamond",
                        line=dict(color="black", width=1.5),
                    ),
                )
            )

    # Vertikale Hilfslinien für die relevanten Meilensteinjahre
    for jahr in meilensteine:
        fig.add_vline(
            x=jahr,
            line_dash="dot",
            line_color="gray",
            opacity=0.6,
        )
    meilen_text= ', '.join(map(str, meilensteine)) if meilensteine else 'keine'
    fig.update_layout(
        title=f"Gesamterzeugung bis {ziel_jahr} (Meilensteine: {meilen_text})",
        xaxis_title="Jahr",
        yaxis_title="Gesamterzeugung [TWh]",
        hovermode="x unified",
        xaxis=dict(dtick=1),
        height=550,
    )
    return fig


#Diagramme Speicher

def plot_speicher_fuellstaende(df):
    """Zeigt den prozentualen Füllstand von Kurzzeit- und Langzeitspeicher über das Jahr."""
    fig = go.Figure()

    #Trace 1 Ladezustand Kurzzeitspeicher
    fig.add_trace(go.Scatter(
        x=df["Viertelstunde (Beginn)"],
        y=df["Ladezustand Kurzzeitspeicher [%]"],
        mode="lines",
        name="Kurzzeitspeicher (Batterie) [%]",
        line=dict(color="#2ecc71", width=1)
    ))


    #Trace 2 Ladezustand Pumpspeicher
    fig.add_trace(go.Scatter(
        x=df["Viertelstunde (Beginn)"],
        y=df["Ladezustand Pumpspeicher [%]"],
        mode="lines",
        name="Pumpspeicher (PSW) [%]",
        line=dict(color="#9b59b6", width=1.2)
        ))
    


    #Trace 3 Ladezustand Langzeitspeicher
    fig.add_trace(go.Scatter(
        x=df["Viertelstunde (Beginn)"],
        y=df["Ladezustand Langzeitspeicher [%]"],
        mode="lines",
        name="Langzeitspeicher (H₂) [%]",
        line=dict(color="#2980b9", width=1.5)
    ))

    fig.update_layout(
        title="Speicherfüllstände im Jahresverlauf",
        hovermode="x unified",
        height=450,
        xaxis_title="Datum",
        yaxis_title="Füllstand [%]",
        yaxis=dict(range=[0, 105]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
        margin=dict(t=100, b=60)
    )
    return fig


def plot_fehlmenge_deckung(df):
    """Zeigt gestapelt, wie Fehlmengen durch Batterie, H2 und Reservekraftwerke gedeckt werden."""
    fig = go.Figure()

    spalten = [
        ("Entladen Kurzzeitspeicher [MWh]", "Kurzzeitspeicher (Batterie)", "#2ecc71"),
        ("Entladen Pumpspeicher [MWh]", "Pumpspeicher (PSW)", "#9b59b6"),
        ("Entladen Langzeitspeicher [MWh]", "Langzeitspeicher (H₂)", "#3498db"),
        ("Reservekraftwerke [MWh]", "Reservekraftwerke", "#e67e22"),
        ("Ungedeckte Last [MWh]", "Ungedeckte Last", "#c0392b"),
    ]

    #Ein Mal für alle spalten ein Trace plotten
    for spalte, label, farbe in spalten:
        fig.add_trace(go.Scatter(
            x=df["Viertelstunde (Beginn)"],
            y=df[spalte],
            mode="lines",
            name=label,
            stackgroup="one",
            line=dict(color=farbe, width=0.5)
        ))

    fig.update_layout(
        title="Deckung von Fehlmengen (Speicher, Reserve & Versorgungslücke)",
        hovermode="x unified",
        height=450,
        xaxis_title="Datum",
        yaxis_title="Energie [MWh / Viertelstunde]",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
        margin=dict(t=100, b=60)
    )
    return fig


def plot_abregelung_jahre(df_abregelung, ziel_jahr):
    meilensteine= [y for y in [2030,2035,2040,2045]if y <=ziel_jahr]
    spalte = "Abregelung [TWh]"
    farbe = "#d60910"
    
    fig= go.Figure()

    # Vollständiger Verlauf bis ziel_jahr
    fig.add_trace(
            go.Scatter(
                x=df_abregelung["Jahr"],
                y=df_abregelung[spalte],
                mode="lines+markers",
                name="Abregelung",
                line=dict(color=farbe, width=2),
            )
        )
    df_meilen = df_abregelung[df_abregelung["Jahr"].isin(meilensteine)]
    if not df_meilen.empty:
            fig.add_trace(
                go.Scatter(
                    x=df_meilen["Jahr"],
                    y=df_meilen[spalte],
                    mode="markers+text",
                    name=f"Meilensteine",
                    showlegend=False,
                    text=[f"{w:.1f}" for w in df_meilen[spalte]],
                    textposition="top center",
                    marker=dict(
                        color=farbe,
                        size=11,
                        symbol="diamond",
                        line=dict(color="black", width=1.5),
                    ),
                )
            )

    # Vertikale Hilfslinien für die relevanten Meilensteinjahre
    for jahr in meilensteine:
        fig.add_vline(
            x=jahr,
            line_dash="dot",
            line_color="gray",
            opacity=0.6,
        )
    meilen_text= ', '.join(map(str, meilensteine)) if meilensteine else 'keine'
    fig.update_layout(
        title=f"Abregelung bis {ziel_jahr} (Meilensteine: {meilen_text})",
        xaxis_title="Jahr",
        yaxis_title="Abregelung [TWh]",
        hovermode="x unified",
        xaxis=dict(dtick=1),
        height=550,
    )
    return fig
