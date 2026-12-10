"""Podział grupowany i trening; test pozostaje zamknięty do Z6."""
import json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree
import sklearn

ML = Path(__file__).resolve().parent
SEED = 42

def main():
    df = pd.read_csv(ML / 'dane.csv')
    meta = json.loads((ML / 'metadane.json').read_text(encoding='utf-8'))
    cechy, cel = meta['cechy'], meta['etykieta']
    X, y = df[cechy], df[cel]
    grupy = X.groupby(cechy, sort=False).ngroup()
    train, test = next(StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED).split(X, y, grupy))
    assert not set(grupy.iloc[train]) & set(grupy.iloc[test])
    assert set(y.iloc[train]) == set(y.iloc[test]) == set(y)
    podzial = {'seed': SEED, 'metoda': 'StratifiedGroupKFold', 'n_splits': 5, 'fold': 0, 'train_ids': df.iloc[train].sample_id.tolist(), 'test_ids': df.iloc[test].sample_id.tolist()}
    (ML / 'podzial.json').write_text(json.dumps(podzial, indent=2), encoding='utf-8')
    sym = X.select_dtypes(exclude='number').columns.tolist()
    kod = ColumnTransformer([('sym', OneHotEncoder(handle_unknown='ignore'), sym)], remainder='passthrough')
    model = Pipeline([('kod', kod), ('drzewo', DecisionTreeClassifier(criterion='gini', max_depth=6, random_state=SEED))])
    model.fit(X.iloc[train], y.iloc[train])
    drzewo = model.named_steps['drzewo']
    nazwy = model.named_steps['kod'].get_feature_names_out().tolist()
    (ML / 'drzewo.txt').write_text(export_text(drzewo, feature_names=nazwy), encoding='utf-8')
    fig, ax = plt.subplots(figsize=(32, 13))
    plot_tree(drzewo, feature_names=nazwy, class_names=drzewo.classes_.tolist(), filled=True, rounded=True, impurity=False, fontsize=8, ax=ax)
    fig.tight_layout()
    fig.savefig(ML / 'drzewo.png', dpi=180)
    plt.close(fig)
    stat = pd.DataFrame({'przypadki': y.value_counts(), 'unikalne': df.drop_duplicates(cechy)[cel].value_counts(), 'trening': y.iloc[train].value_counts(), 'test': y.iloc[test].value_counts()})
    stat.to_csv(ML / 'liczebnosci.csv')
    wynik = {'glebokosc': int(drzewo.get_depth()), 'liscie': int(drzewo.get_n_leaves()), 'korzen': nazwy[drzewo.tree_.feature[0]], 'prog': float(drzewo.tree_.threshold[0]), 'trening': len(train), 'test': len(test), 'sklearn': sklearn.__version__}
    (ML / 'wyniki.json').write_text(json.dumps(wynik, indent=2), encoding='utf-8')
    print(wynik)

if __name__ == '__main__':
    main()