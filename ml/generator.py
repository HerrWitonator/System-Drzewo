"""Generowanie etykiet przez istniejący silnik regułowy."""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ML = Path(__file__).resolve().parent
sys.path.insert(0, str(ML.parent / 'se'))
from silnik import wczytaj_baze, wnioskuj_w_przod
SEED, N = 42, 3000

def zapisz(nazwa, dane):
    (ML / nazwa).write_text(json.dumps(dane, ensure_ascii=False, indent=2), encoding='utf-8')

def main():
    baza = wczytaj_baze(ML.parent / 'wiedza' / 'moja_dziedzina.json')
    A = baza['atrybuty']
    wejscia = [n for n in A if A[n]['typ'] != 'wniosek']
    cel = baza['cel']
    rng = np.random.default_rng(SEED)
    wiersze, luki = [], []
    for i in range(1, N + 1):
        x = {}
        for n in wejscia:
            if A[n]['typ'] == 'liczba':
                lo, hi = A[n]['zakres']
                x[n] = int(rng.integers(lo, hi + 1))
            else:
                x[n] = str(rng.choice(A[n]['wartosci']))
        fakty, slad = wnioskuj_w_przod(baza, x)
        if fakty.get(cel) is None:
            luki.append({'sample_id': i, **x})
            continue
        wiersze.append({'sample_id': i, **x, cel: fakty[cel], 'label_source': 'rule_engine'})
    df = pd.DataFrame(wiersze)
    licz = df.drop_duplicates(wejscia)[cel].value_counts().reindex(A[cel]['wartosci'], fill_value=0)
    if licz.min() < 10:
        raise ValueError('Za mało unikalnych przypadków w klasie')
    df.to_csv(ML / 'dane.csv', index=False)
    zapisz('luki.json', luki)
    zapisz('metadane.json', {'seed': SEED, 'N': N, 'probkowanie': 'niezależne jednostajne, ze zwracaniem; budżet całkowity', 'wiersze': len(df), 'unikalne': len(df.drop_duplicates(wejscia)), 'luki': len(luki), 'szum': 0, 'cechy': wejscia, 'etykieta': cel, 'unikalne_na_klase': licz.to_dict()})
    slownik = ['sample_id: identyfikator losowania (1–3000)']
    for n in wejscia:
        slownik.append(f"{n}: {A[n]['pytanie']} | {A[n]['typ']} | {A[n].get('zakres', A[n].get('wartosci'))} | cecha X")
    slownik += [f'{cel}: etykieta y | '+', '.join(A[cel]['wartosci']), 'label_source: metadane | rule_engine']
    (ML / 'slownik_danych.txt').write_text('\n'.join(slownik)+'\n', encoding='utf-8')
    print(len(df), 'wierszy;', len(luki), 'luk')

if __name__ == '__main__':
    main()