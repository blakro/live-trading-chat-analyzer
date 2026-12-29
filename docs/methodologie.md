# Méthodologie

## 1. D'où vient la grille

La vidéo « J'ai enquêté sur les LIVES de Trading (C'est pire que ce que tu crois) » (Benjamin Deleuze - Trading, 27/12/2026) décrit, à partir d'extraits de lives, de témoignages de spectateurs et des conditions générales de courtiers :

- les **promesses de gains faciles** et de **performances exceptionnelles** ;
- les **groupes de signaux gratuits** et la **redirection vers des groupes privés Telegram** ;
- l'incitation à **copier les prises de position** (entrée, TP1/TP2/TP3, SL) ;
- l'**affiliation** en trading, les **commissions sur les volumes tradés** et les **bonus de dépôt**, avec les **conflits d'intérêts** qui en découlent ;
- les **techniques de manipulation** et un **système difficile à arrêter**.

`ltca` transforme ces observations en catégories que l'on peut **compter dans un chat**. La vidéo décrit ce que fait l'hôte ; le chat montre aussi la **réponse de l'audience**. D'où deux côtés.

## 2. Les 12 catégories

| Clé | Famille | Côté | Exemple (fictif) |
|---|---|---|---|
| `promesse_gain_facile` | commercial | hôte | « ce mois-ci on fait +340 % » |
| `redirection_groupe_prive` | commercial | hôte | « rejoignez le groupe privé Telegram » |
| `affiliation_broker_bonus` | commercial | hôte | « ouvrez votre compte avec mon lien, bonus 100 % » |
| `vente_signaux_formation` | commercial | hôte | « le VIP c'est 49 € par mois » |
| `incitation_copie` | commercial | hôte | « Je vends XAUUSD à 2937.60 · TP1 2934.05 » |
| `urgence_pression` | commercial | hôte | « dernières places ce soir seulement » |
| `question_lien_groupe` | commercial | audience | « c'est quoi le lien du groupe ? » |
| `accusation_arnaque` | critique | audience | « il vit de l'affiliation, pas du trading » |
| `hostilite_createur` | critique | audience | « t'es un clown » |
| `temoignage_perte` | critique | audience | « SL touché, j'ai perdu 200 $ » |
| `remerciement_gain` | positif | audience | « TP1 touché merci » |
| `discussion_trading` | trading | tous | « le support à 2930 tient, RSI en surachat » |

Un message peut avoir **plusieurs catégories**.

## 3. Deux règles de bon sens

1. **Un spectateur qui parle d'une pratique ne la pratique pas.** Si un message de l'audience accuse, insulte ou demande le lien, les catégories « côté hôte » sont retirées. « Ce bonus de dépôt c'est une arnaque » est une accusation, pas de l'affiliation.
2. **Quand l'hôte « demande le lien »**, c'est une redirection.

## 4. Critique ou haine ?

| | Hater potentiel | Critique récurrent |
|---|---|---|
| Ce qu'il écrit | insultes, attaques personnelles | accusations d'arnaque, questions sur les résultats |
| Seuil | ≥ 2 messages hostiles et ≥ 30 % de ses messages | ≥ 2 accusations, aucune insulte retenue |
| Lecture | modération | **alerte possible**, à écouter |

L'hôte et les modérateurs sont exclus de ces deux signaux.

## 5. Sentiment et jargon

Les modèles de sentiment génériques se trompent sur le trading : « short », « sell », « dump », « crash », « bear » sont négatifs en langue courante, mais neutres envers le créateur. `ltca` les retire du sentiment et les compte en **biais de marché** (haussier / baissier).

## 6. Évaluer sur vos données

1. Lancez `ltca analyze` sur un live.
2. Tirez 200 lignes de `messages.csv` au hasard et étiquetez-les à la main.
3. Mesurez précision et rappel par catégorie.
4. Ajoutez des motifs dans votre `labels.toml`, ou passez au zero-shot, puis recommencez.

## 7. Du chat au score de risque

Le rapport de protection traduit les catégories en **8 drapeaux rouges** (voir `src/ltca/risk.py`). Chaque drapeau a un seuil, un poids et une explication en langage simple. Le score additionne les poids des drapeaux levés, plafonné à 100 :

- **0 à 24** : peu de signaux (ce n'est pas une garantie) ;
- **25 à 54** : prudence ;
- **55 à 100** : risque élevé.

Les poids sont un **choix éditorial**, pas une mesure statistique : les drapeaux liés à l'argent du spectateur (promesses, affiliation et bonus) pèsent le plus. Ajustez-les dans `risk.py` pour votre contexte.

Le live fictif « sain » (`ltca demo --scenario sain`) sert de **témoin** : il doit rester sous 25. Un test le vérifie.

## 8. Combien de messages faut-il ?

On fait glisser une fenêtre de N messages sur tout le live fictif « piège » (pas de 5 messages) et on calcule le score de chaque fenêtre :

| N | ≥ 25 (au moins « Prudence ») | ≥ 55 (« Risque élevé ») | Score minimum |
|---|---|---|---|
| 50 | 60 % | 45 % | 0 |
| 100 | 78 % | 63 % | 0 |
| 150 | 99 % | 86 % | 0 |
| 200 | 100 % | 100 % | 65 |

La seule fenêtre de 150 messages qui reste à 0 est la toute première : elle s'arrête avant que la promotion commence (minute 20). D'où la règle affichée : **au moins 150 messages et 20 à 30 minutes**. Le rapport indique la fiabilité : moins de 50 messages, « trop peu » ; 50 à 149, « moyenne » ; 150 et plus, « assez ». Seuils à confirmer sur de vrais lives annotés.
