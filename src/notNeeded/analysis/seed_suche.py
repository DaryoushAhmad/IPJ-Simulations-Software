"""Vergleicht Wetterstatus fuer Seeds 0..4999 mit den Originalfunktionen.

Aufruf: python -B analysis/seed_suche.py
Ranking: Hellbrisen-Stunden (Vereinigung der drei Erzeuger) minus
Dunkelflauten-Stunden. Mitte: naechster Wert zum Median dieses Rankings.
Beide Wettermodelle erhalten denselben Seed, wie zwei getrennte Aufrufe.
Die Erzeugungsrandomisierung beeinflusst keinen Wetterstatus; die drei
ausgewaehlten Seeds werden zusaetzlich mit beiden kompletten Modellen geprueft.
"""
import os
import sys
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import numpy as np
import pandas as pd
import DunkelflautenSimulation as dark
import HellbriesenSimulation as bright


def init():
    global profile, ds, dw, hs, hw
    profile = pd.read_csv(ROOT / 'data/bereinigt/EE_Jahresprofil_2020-2025.csv',
                          sep=';', decimal=',', thousands='.')
    ds, dw = dark.ladeWahrscheinlichkeitsDaten()
    hs, hw = bright.ladeWahrscheinlichkeitsDaten()


def metrics(df, seed):
    d = df['Dunkelflaute'].eq(0).to_numpy()
    h = df[[f'Hellbrise {e}' for e in bright.ERZEUGUNGSSPALTEN]].eq(1).any(axis=1).to_numpy()
    def events(a):
        return int(np.count_nonzero(a & ~np.r_[False, a[:-1]]))
    return dict(seed=int(seed), dunkel_stunden=float(d.sum()/4),
                hell_stunden=float(h.sum()/4), dunkel_ereignisse=events(d),
                hell_ereignisse=events(h), score_stunden=float((h.sum()-d.sum())/4))


def run(seed):
    df = dark.berechneDunkelflautenStatus(profile, ds, dw, np.random.default_rng(seed))
    rng = np.random.default_rng(seed)
    for e in bright.ERZEUGUNGSSPALTEN:
        df = bright.berechneHellbriesenStatus(df, hs, hw, rng, e)
    return metrics(df, seed)


def verify(seed):
    df = profile.copy()
    powers = [133.3, 72.29, 11.69]
    for source, output, power in zip(['PV', 'Wind Onshore', 'Wind Offshore'],
                                   bright.ERZEUGUNGSSPALTEN.values(), powers):
        df[output] = df[source] * power * 2.5
    df['Wind + PV [MWh]'] = df[list(bright.ERZEUGUNGSSPALTEN.values())].sum(axis=1)
    for source in ['PV', 'Wind Onshore', 'Wind Offshore']:
        df[f'Anteil {source}'] = df[f'{source} [MWh]'] / df['Wind + PV [MWh]']
    df = dark.simuliereDunkelflauten(df, sum(powers), seed=seed)
    df = bright.simuliereHellbriesen(df, *powers, seed=seed)
    return metrics(df, seed)


if __name__ == '__main__':
    rows = []
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 1), initializer=init) as pool:
        for i, row in enumerate(pool.map(run, range(5000), chunksize=10), 1):
            rows.append(row)
            if i % 250 == 0:
                print(f'{i}/5000 abgeschlossen', flush=True)
    results = pd.DataFrame(rows)
    results.to_csv(ROOT / 'analysis/seed_ergebnisse.csv', index=False)
    median = results.score_stunden.median()
    indices = [results.score_stunden.idxmin(),
               (results.score_stunden-median).abs().idxmin(),
               results.score_stunden.idxmax()]
    init()
    selected = {}
    for label, idx in zip(['schlecht', 'mittel', 'gut'], indices):
        row = rows[idx]
        assert verify(row['seed']) == row, (label, row)
        selected[label] = row
    report = dict(seeds_getestet=5000, viertelstunden=len(profile),
                  median_score_stunden=float(median),
                  mittelwerte=results[['dunkel_stunden', 'hell_stunden']].mean().to_dict(),
                  auswahl=selected, vollsimulation_verifiziert=True)
    (ROOT / 'analysis/seed_auswahl.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2), flush=True)
