# Ajouter une phrase ou un drapeau rouge

## 1. Ajouter une phrase à une catégorie existante

Ouvrez `src/ltca/data/labels.toml` et trouvez la catégorie, par exemple `[labels.demande_argent_direct]`. Ajoutez un motif dans `patterns` :

```toml
patterns = [
  # ...
  'envoie[rz]? (par|sur) wave',
]
```

Règles d'écriture :

- **Sans accents, en minuscules** : le texte est « plié » avant la comparaison (`dépôt` devient `depot`).
- **Expressions régulières** compatibles Python **et** JavaScript : `\b`, `(a|b)`, `?`, `.{0,20}`. Pas de `(?<=...)`.
- Entre **apostrophes simples** dans le TOML, pour ne pas doubler les `\`.
- **Prudence** : un motif trop large crée des fausses alertes. `'wave'` seul attraperait « la vague ».

Ajoutez un test dans `tests/test_west_africa.py` (ou un nouveau fichier) :

```python
("dépose 100 000 sur Wave et je trade pour toi", "demande_argent_direct"),
```

## 2. Créer une nouvelle catégorie

```toml
[labels.ma_categorie]
name_fr = "Nom affiché"
name_en = "Displayed name"
group = "commercial"        # commercial, trading, positif, critique ou autre
side = "hote"               # hote, audience ou tous
description_fr = "phrase lue par le modèle zero-shot"
description_en = "sentence read by the zero-shot model"
patterns = ['...']
```

## 3. En faire un drapeau rouge

Dans `src/ltca/risk.py`, ajoutez une entrée à `FLAGS` :

```python
{
    "key": "mon_drapeau", "label": "ma_categorie", "min": 1, "weight": 15,
    "title": "Titre court",
    "plain": "Ce que fait le vendeur, en mots simples.",
    "tip": "Le conseil à donner, en une phrase.",
    "why": "Pourquoi c'est un risque, en deux phrases.",
},
```

- `min` : nombre de messages pour lever le drapeau.
- `weight` : points ajoutés au score (plafonné à 100). Gardez 25 maximum.
- `plain` et `tip` s'affichent sur la page grand public : **mots de tous les jours**, pas de jargon.

## 4. Régénérer et tester

```bash
pytest -q
ltca web -o docs/index.html
ltca demo && ltca demo --scenario sain
```

Le live « sain » doit rester au **vert**. S'il passe à l'orange, votre motif est trop large.
