# Contribuer à ltca

Merci de vouloir améliorer l'outil ! Il sert à protéger des gens, souvent peu à l'aise avec le trading. Chaque phrase d'arnaque ajoutée peut éviter une perte.

## Les contributions les plus utiles

1. **Une phrase d'arnaque que l'outil rate** (faux négatif) : ouvrez une issue « Phrase d'arnaque manquée ».
2. **Un message honnête que l'outil signale à tort** (faux positif) : issue « Fausse alerte ».
3. **Une nouvelle langue ou un argot** : wolof, haoussa, nouchi, pidgin, lingala, arabe...
4. **Un nouveau drapeau rouge** : voir [docs/ajouter-un-drapeau.md](docs/ajouter-un-drapeau.md).

## Règles de vie privée (obligatoires)

- **Jamais de vrais pseudos**, numéros de téléphone, liens d'invitation ou captures d'écran avec des noms.
- **Réécrivez les exemples** avec vos mots et des valeurs fictives (`+227 00 00 00 00`, `@compte_fictif`).
- **Ne nommez pas** un créateur réel comme arnaqueur. L'outil donne des signaux, pas des verdicts.
- Les chats collectés (`data/raw/`, `chat*.jsonl`) ne doivent **jamais** être commités.

## Installer et tester

```bash
git clone https://github.com/blakro/live-trading-chat-analyzer.git
cd live-trading-chat-analyzer
pip install -e ".[dev]"
pytest -q                     # Node.js en plus pour les tests de la page web
ltca check "investis 50 000 FCFA et gagne 500 000"
```

Après un changement dans `labels.toml` ou `risk.py`, régénérez la page web :

```bash
ltca web -o docs/index.html
```

Un test vérifie que la page et Python donnent le même résultat.

## Proposer une modification

1. Créez une branche : `git checkout -b ajout-phrases-wolof`.
2. Ajoutez **au moins un test** par phrase (dans `tests/`), et un test « ne doit pas déclencher » si le motif est large.
3. Lancez `pytest -q` et `ltca web -o docs/index.html`.
4. Ouvrez une pull request en expliquant **d'où vient la formulation** (sans nom ni lien).

Style : Python 3.11+, bibliothèque standard pour le cœur, docstrings en français, phrases courtes.

---

# Contributing (English)

Thanks for helping! This tool protects people who are often new to trading.

- **Most useful**: scam phrasings the tool misses, false alarms, new languages or slang, new red flags ([guide](docs/ajouter-un-drapeau.md)).
- **Privacy is mandatory**: no real usernames, phone numbers, invite links or screenshots with names. Rewrite examples with fictional values. Never name a real creator as a scammer.
- **Setup**: `pip install -e ".[dev]" && pytest -q` (Node.js is needed for the web page parity tests). After editing `labels.toml` or `risk.py`, run `ltca web -o docs/index.html`.
- **Pull requests**: one branch per change, at least one test per new phrase plus a "must not match" test for broad patterns.
