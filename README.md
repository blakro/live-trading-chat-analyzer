# Live Trading Chat Analyzer (ltca)

**Un outil libre pour repérer les pièges dans les lives de trading, sur TikTok, YouTube ou ailleurs.**

**Essayez-le tout de suite, sans rien installer : [blakro.github.io/live-trading-chat-analyzer](https://blakro.github.io/live-trading-chat-analyzer/)**

Vous tombez sur un live où quelqu'un montre des gains énormes et vous invite dans son groupe Telegram ? Collez le chat dans `ltca`. Vous obtenez un **rapport de protection** :

- un **score de risque sur 100** (peu de signaux, prudence, risque élevé) ;
- les **drapeaux rouges** trouvés, chacun **expliqué en clair**, avec les messages qui les ont levés ;
- des **conseils** simples avant de déposer ou de payer quoi que ce soit.

Pour les analystes, `ltca` sort aussi un **tableau de bord** complet : chronologie, catégories, mots fréquents, comptes hostiles (pseudos **hachés**).

> Le score donne des **signaux à vérifier**, jamais un verdict. Voir [Éthique et limites](#éthique-et-limites).

---

## 1. Sans rien installer : la page web, pour tout le monde

`docs/index.html` est une page autonome, pensée pour **n'importe qui**, de 7 à 77 ans, sur téléphone. Ouvrez-la dans un navigateur, ou activez GitHub Pages sur le dossier `docs/`.

**Trois étapes, des gros boutons, des mots simples :**

1. **Copiez** les messages du live.
2. **Collez-les** dans la case.
3. Appuyez sur **Vérifier**.

Le résultat est un **feu tricolore** :

| Feu | Ce que la page dit |
|---|---|
| **Rouge, « Danger »** | Beaucoup de signes d'arnaque. Ne déposez pas d'argent et ne donnez rien. |
| **Orange, « Attention »** | Des signes inquiétants. Prenez le temps de vérifier avant de payer. |
| **Vert, « Pas de signe d'alerte »** | Rien d'inquiétant dans ces messages. Restez prudent quand même. |
| **Gris, « Pas assez de messages »** | Trop peu de messages pour juger : regardez encore 20 à 30 minutes. |

Sous le feu : **ce que nous avons vu** (« Il vous envoie vers un groupe Telegram ») et **2 ou 3 conseils** simples. Le score sur 100, les catégories et la commande Python sont rangés dans **« Détails pour les curieux »**.

**Rien n'est envoyé** : l'analyse tourne dans le navigateur. Le moteur JavaScript reprend les mêmes règles que la version Python, et un test vérifie qu'ils donnent le même score et le même feu.

### Pas à pas

1. **Copier le lien du live**
   - **TikTok** : dans le live, touchez la flèche **Partager**, puis **Copier le lien**.
   - **YouTube** : sous le live, touchez **Partager**, puis **Copier le lien**.
2. **Coller le lien** dans le champ « Lien du live » de la page. Pour TikTok, la page reconnaît le compte de l'hôte et prépare la commande de l'outil Python.
3. **Récupérer les messages**
   - **Sur ordinateur** (le plus simple) : ouvrez le live dans un navigateur, sélectionnez les messages du chat, copiez, collez dans la page.
   - **Sur téléphone** : notez les phrases de l'hôte qui vous font douter, une par ligne, en commençant par `HOTE:`.
   - **Automatique** : l'outil Python lit le chat à partir du lien (voir plus bas).
4. Touchez **Analyser** et lisez chaque drapeau rouge.

**Pourquoi la page ne lit pas le live toute seule ?** Une page web ne peut pas se connecter à TikTok ou YouTube depuis votre navigateur. La lecture automatique passe par l'outil Python.

Les menus de TikTok et de YouTube changent selon les versions de l'application.

### Combien de temps regarder ?

**Au moins 150 messages et 20 à 30 minutes de live, les deux.** En dessous de 50 messages, le score n'est pas fiable, et la page le dit.

Pourquoi les deux ? La promotion arrive souvent **tard** : dans le live fictif « piège », elle commence après 20 minutes. Sur un live très animé, 150 messages passent en quelques minutes, avant même que l'hôte parle de son groupe.

Mesure sur le live fictif « piège », avec une fenêtre qui glisse sur tout le chat :

| Messages analysés | Fenêtres qui voient au moins « Prudence » | Fenêtres en « Risque élevé » |
|---|---|---|
| 50 | 60 % | 45 % |
| 100 | 78 % | 63 % |
| **150** | **99 %** | 86 % |
| 200 | 100 % | 100 % |

Le live « sain » reste à 0 quelle que soit la fenêtre. Ces seuils viennent de chats **inventés** : sur de vrais lives, ils restent à confirmer.

## 2. En ligne de commande

```bash
git clone https://github.com/blakro/live-trading-chat-analyzer.git
cd live-trading-chat-analyzer
pip install -e ".[dev]"          # le cœur n'a aucune dépendance (Python 3.11+)

ltca demo                        # live fictif « piège »  -> examples/output/
ltca demo --scenario sain        # live fictif « sain »   -> examples/output-sain/
```

### Toutes plateformes : le copier-coller

```bash
ltca paste chat.txt --host compte_fictif -o out/
pbpaste | ltca paste - -o out/   # ou directement depuis le presse-papiers
```

Formats acceptés, une ligne par message : `12:34 pseudo: message`, `pseudo: message`, `message`, `HOTE: message`, `MODO: message`. Sans heure, l'ordre des lignes sert de chronologie.

### TikTok (live en cours)

```bash
pip install -e ".[tiktok]"
ltca collect @compte_fictif -o data/raw/chat.jsonl --minutes 30
ltca analyze data/raw/chat.jsonl -o out/
```

**À savoir avant d'utiliser TikTok :**

- **TikTok n'a pas d'API publique** pour le chat des lives. `ltca` utilise [TikTokLive](https://github.com/isaackogan/TikTokLive) (licence MIT), une bibliothèque **non officielle** qui imite le site web de TikTok.
- Elle passe par un **serveur de signature** tiers et peut **casser** quand TikTok change son site.
- Les **conditions d'utilisation de TikTok** encadrent strictement la collecte automatisée. Usage **personnel ou de recherche** seulement, **à vos risques**. Votre compte n'est pas utilisé, mais votre adresse IP peut être limitée.
- On ne peut lire que les **lives en cours** : TikTok ne garde pas le chat des lives terminés.
- Le **copier-coller** reste l'option la plus sûre.

### YouTube (live ou rediffusion)

```bash
pip install -e ".[collect]"
ltca collect "https://www.youtube.com/watch?v=VIDEO_ID" -o data/raw/chat.jsonl
ltca analyze data/raw/chat.jsonl -o out/ --title "Live du 27 décembre"
```

YouTube garde le chat des rediffusions. La collecte utilise [chat-downloader](https://github.com/xenova/chat-downloader) (MIT), elle aussi non officielle.

### Avec les modèles d'IA (option)

```bash
pip install -e ".[ml]"
ltca analyze chat.jsonl -o out/ --backend zeroshot --toxicity detoxify
```

## 3. Le score de risque

Chaque drapeau rouge ajoute des points (9 drapeaux). Le score est plafonné à 100.

| Drapeau rouge | Points | Pourquoi c'est un risque |
|---|---|---|
| **Demande d'argent ou de votre compte** (mobile money, frais de retrait, « je gère ton compte ») | 25 | Un vrai courtier ne demande jamais d'envoyer de l'argent sur un numéro Orange Money, Wave ou MTN. |
| **Promesses de gains faciles** | 20 | Personne ne peut garantir des gains. Les gros pourcentages en live sont rarement vérifiables. |
| **Lien de broker ou bonus de dépôt** | 20 | L'affilié peut toucher une commission sur votre dépôt ou votre volume, même quand vous perdez. Les bonus bloquent souvent les retraits. |
| **Pression pour agir vite** | 15 | « Dernières places », « ce soir seulement » : la pression empêche de réfléchir. |
| **Redirection vers un groupe privé** (2 fois ou plus) | 15 | Ce qui se passe sur Telegram ou en VIP échappe au regard public. |
| **Vente de signaux, VIP ou formation** | 10 | Une partie du revenu vient des spectateurs, pas forcément du trading. |
| **Appels à copier des positions** (2 fois ou plus) | 10 | Copier sans comprendre, c'est confier son argent à quelqu'un qui ne perd rien. |
| **Plus de promotion que d'analyse** (indice ≥ 60) | 10 | L'hôte parle plus de ses offres que du marché. |
| **Des spectateurs donnent l'alerte** (≥ 10 % des messages) | 10 | D'autres accusent d'arnaque ou racontent des pertes. |

| Score | Niveau |
|---|---|
| 0 à 24 | **Peu de signaux** (ce n'est pas une garantie) |
| 25 à 54 | **Prudence** |
| 55 à 100 | **Risque élevé** |

Si l'hôte n'est pas indiqué, les signaux de **tous** les messages comptent : un compte qui spamme un lien Telegram dans le chat est aussi un risque.

### Deux lives fictifs pour comparer

| | Live « piège » | Live « sain » |
|---|---|---|
| Messages | 532 | 213 |
| **Score de risque** | **100 / 100**, risque élevé | **0 / 100**, peu de signaux |
| Drapeaux rouges | 8 sur 9 | aucun |
| Indice de promotion de l'hôte | 69 / 100 | 0 / 100 |
| Demandes du lien du groupe | 50 | 0 |
| Haters potentiels | 3 (les 3 comptes insultants du scénario) | 1 |

Ces chats sont **inventés** (`src/ltca/synthetic.py`) : ils montrent le fonctionnement, pas une réalité.

## 4. Méthode

### Une grille tirée d'une enquête

Les catégories suivent la grille de la vidéo **« J'ai enquêté sur les LIVES de Trading (C'est pire que ce que tu crois) »** de *Benjamin Deleuze - Trading* (27 décembre 2026) :

| Chapitre de la vidéo | Catégorie `ltca` | Côté |
|---|---|---|
| La promesse de l'argent facile | `promesse_gain_facile` | hôte |
| L'envers du décor (groupes privés) | `redirection_groupe_prive` | hôte |
| Combien leur rapportez-vous ? (affiliation, commissions, bonus de dépôt) | `affiliation_broker_bonus`, `vente_signaux_formation` | hôte |
| Comment ils vous manipulent (copie de positions, urgence) | `incitation_copie`, `urgence_pression` | hôte |
| L'effet sur l'audience | `question_lien_groupe`, `temoignage_perte`, `remerciement_gain` | audience |
| Le trading est-il une arnaque ? | `accusation_arnaque`, `hostilite_createur` | audience |
| Le contrepoint : du vrai trading | `discussion_trading` | tous |

Les motifs FR/EN, dont des **formulations d'Afrique de l'Ouest** (FCFA, Orange Money, Wave, MTN, WhatsApp, « double ton argent », frais de retrait), sont dans [`src/ltca/data/labels.toml`](src/ltca/data/labels.toml). Vous pouvez fournir les vôtres avec `--labels`. Détails : [docs/methodologie.md](docs/methodologie.md).

### Le pipeline

1. **Sources** : YouTube, TikTok, copier-coller, CSV ou JSONL.
2. **Rôles** : hôte, modérateurs et spectateurs (badges, pseudo de l'hôte ou préfixe `HOTE:`).
3. **Catégories** multi-étiquettes : **règles** explicables par défaut, **zero-shot** multilingue en option (`MoritzLaurer/mDeBERTa-v3-base-mnli-xnli`).
4. **Toxicité** : lexique d'insultes, ou [Detoxify](https://github.com/unitaryai/detoxify) `multilingual`.
5. **Sentiment** FR/EN. Piège du jargon : « short », « sell », « crash », 🚀 décrivent le marché, pas l'humeur. Ils sont comptés à part en **biais de marché**.
6. **Profils d'auteurs** : **hater potentiel** (insultes répétées) séparé du **critique récurrent** (accusations sans insultes, qui peut être une alerte légitime).
7. **Score de risque** et **rapport**.

### Ce que produit une analyse

| Fichier | Contenu |
|---|---|
| `dashboard.html` | rapport de protection et tableau de bord, un seul fichier lisible hors ligne |
| `summary.json` | score, drapeaux, indicateurs, chronologie, mots fréquents |
| `messages.csv` | un message par ligne, auteur haché, texte expurgé, catégories, sentiment |
| `authors.csv` | un profil par auteur haché |

## 5. Vie privée

Un pseudo est une **donnée personnelle** (RGPD).

- **Hachage salé** : chaque auteur devient `u_3f9a1c2b7d`. Sel **aléatoire par défaut** ; fixez `LTCA_SALT` seulement pour suivre des comptes d'un live à l'autre, **en privé**.
- **Expurgation** : mentions, e-mails, numéros de téléphone et liens d'invitation sont masqués. Le domaine reste (`[lien t.me]`), car c'est lui qui porte le signal.
- **Fichiers collectés** : ils contiennent les vrais pseudos. Ils restent **privés** et sont ignorés par git (`data/raw/`, `chat*.jsonl`).
- **La page web** n'envoie rien et ne garde rien.

## Éthique et limites

- **Signaux, pas verdicts.** Vendre une formation n'est pas une arnaque. Une critique n'est pas de la haine.
- **Ne publiez jamais** un rapport qui désigne un créateur réel comme arnaqueur, ni un spectateur réel comme hater.
- **Un score faible ne prouve rien** : un escroc prudent peut éviter les mots que la grille cherche.
- **Motifs** : ils ratent l'ironie, les fautes et l'argot. Le zero-shot aide, sans tout régler.
- **Langues** : français et anglais. Le wolof, le haoussa ou le nouchi passent en « autre ».
- **Chat filtré** : les messages supprimés par les modérateurs manquent, souvent les critiques.
- **Corrélation** : une vague de critiques après un stop touché ne prouve pas que le signal était malhonnête.

## Structure du projet

```
src/ltca/
  cli.py          # commandes : demo, paste, collect, analyze, report, web
  collect.py      # YouTube, TikTok, copier-coller, JSONL, JSON, CSV
  config.py       # chargement de labels.toml
  classify.py     # règles, zero-shot, toxicité
  text.py         # normalisation, langue, mots, sentiment, biais de marché
  privacy.py      # hachage salé, expurgation
  analyze.py      # pipeline, profils, indicateurs
  risk.py         # score de risque, drapeaux rouges, conseils
  report.py       # rapport et tableau de bord HTML
  web.py          # page web de vérification (moteur JavaScript)
  synthetic.py    # lives fictifs pour la démo et les tests
  data/labels.toml
docs/index.html   # la page web grand public, prête pour GitHub Pages
tests/            # 80 tests, dont la parité Python / JavaScript
examples/         # chats fictifs et sorties des démos
```

## Contribuer

Une phrase d'arnaque que l'outil rate ? Une fausse alerte ? Une langue à ajouter ? Lisez [CONTRIBUTING.md](CONTRIBUTING.md) et le guide [ajouter un drapeau](docs/ajouter-un-drapeau.md). Testez une phrase en une ligne :

```bash
ltca check "dépose 100 000 sur Wave et je trade pour toi"
```

## Crédits

- Grille de lecture : enquête vidéo de **Benjamin Deleuze - Trading**, « J'ai enquêté sur les LIVES de Trading (C'est pire que ce que tu crois) », décembre 2026. Ce projet n'est ni affilié ni validé par l'auteur de la vidéo.
- Briques libres : chat-downloader (MIT), TikTokLive (MIT), Detoxify (Apache-2.0), 🤗 transformers (Apache-2.0).

Licence **MIT**. Auteur : Mohamed Assane, data analyst, Niamey.

---

## English summary

**ltca** helps viewers spot traps in **trading livestreams** on TikTok, YouTube or any platform (French and English). Try it online: [blakro.github.io/live-trading-chat-analyzer](https://blakro.github.io/live-trading-chat-analyzer/). Paste the chat and get a **viewer protection report**: a **risk score out of 100**, the **red flags** found (direct money requests via mobile money, easy-money promises, broker affiliate links and deposit bonuses, urgency, private Telegram/VIP redirection, signal or course selling, copy-trade calls, more promotion than analysis, audience warnings), each explained in plain words, plus practical advice. The taxonomy is based on Benjamin Deleuze's video investigation of trading livestreams (Dec 2026).

- **No install**: `docs/index.html` runs the same rules in the browser; nothing is sent anywhere.
- **CLI**: paste mode for any platform, TikTok live collection (unofficial TikTokLive library, use at your own risk), YouTube via chat-downloader.
- **Zero-dependency core** (Python 3.11+), optional multilingual zero-shot and Detoxify.
- **Privacy by default**: salted hashed author IDs, redacted text, raw chats git-ignored.
- **Contributions welcome**: see [CONTRIBUTING.md](CONTRIBUTING.md), especially scam phrasings in other West African languages.

```bash
pip install -e ".[dev]" && ltca demo && ltca web -o docs/index.html
```

Results are **signals, not verdicts**. Never publish outputs that label a real creator as a scammer or a real viewer as a hater.
