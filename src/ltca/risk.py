"""Rapport de protection du spectateur : score de risque et drapeaux rouges.

Chaque drapeau est une règle simple et expliquée, tirée de la grille de la
vidéo de référence. Le score additionne le poids des drapeaux levés (max 100).

Ce score dit « soyez prudent », jamais « c'est une arnaque ».
"""

from __future__ import annotations

FLAGS = [
    {
        "key": "argent_direct", "plain": "Il demande d'envoyer de l'argent par mobile money, de payer des frais, ou de lui confier votre compte.",
        "tip": "N'envoyez jamais d'argent à une personne et ne donnez jamais vos codes.",
        "label": "demande_argent_direct", "min": 1, "weight": 25,
        "title": "Demande d'argent ou de votre compte",
        "why": "Un vrai courtier ne demande jamais d'envoyer de l'argent sur un numéro Orange Money, Wave ou MTN, ni de payer des « frais de retrait ». Donner ses codes ou son compte, c'est perdre le contrôle de son argent.",
    },
    {
        "key": "gain_facile", "plain": "Il promet de gagner beaucoup d'argent, facilement.", "tip": "Personne ne peut promettre des gains. C'est un signe d'alerte classique.", "label": "promesse_gain_facile", "min": 1, "weight": 20,
        "title": "Promesses de gains faciles",
        "why": "Personne ne peut garantir des gains. Les gros pourcentages montrés en live sont rarement vérifiables : compte démo, meilleurs jours choisis, pertes cachées.",
    },
    {
        "key": "affiliation", "plain": 'Il vous pousse à ouvrir un compte chez un courtier, ou promet un bonus.', "tip": "Il peut gagner de l'argent même quand vous perdez. N'ouvrez pas de compte avec son lien.", "label": "affiliation_broker_bonus", "min": 1, "weight": 20,
        "title": "Lien de broker ou bonus de dépôt",
        "why": "Avec l'affiliation, le créateur peut toucher une commission sur votre dépôt ou sur votre volume de trading, même quand vous perdez. Un bonus de dépôt bloque souvent les retraits.",
    },
    {
        "key": "urgence", "plain": 'Il vous presse : « dernières places », « ce soir seulement ».', "tip": "Ne décidez jamais dans l'urgence. Attendez au moins un jour.", "label": "urgence_pression", "min": 1, "weight": 15,
        "title": "Pression pour agir vite",
        "why": "« Dernières places », « ce soir seulement » : la pression empêche de réfléchir. Une offre honnête peut attendre demain.",
    },
    {
        "key": "groupe_prive", "plain": 'Il vous envoie vers un groupe Telegram, WhatsApp ou VIP.', "tip": "Ne rejoignez pas un groupe privé qui promet de vous faire gagner de l'argent.", "label": "redirection_groupe_prive", "min": 2, "weight": 15,
        "title": "Redirection vers un groupe privé",
        "why": "Le live sert d'entrée vers Telegram, WhatsApp ou un VIP. Ce qui s'y passe échappe au regard public, et le gratuit devient souvent payant.",
    },
    {
        "key": "vente", "plain": 'Il vend un abonnement, des signaux ou une formation.', "tip": 'Ne payez rien sans preuves vérifiées de ses résultats.', "label": "vente_signaux_formation", "min": 1, "weight": 10,
        "title": "Vente de signaux, VIP ou formation",
        "why": "Ce n'est pas interdit. Mais cela veut dire qu'une partie du revenu vient des spectateurs, pas forcément du trading.",
    },
    {
        "key": "copie", "plain": 'Il vous demande de copier ses achats et ses ventes.', "tip": 'Ne copiez jamais une opération que vous ne comprenez pas.', "label": "incitation_copie", "min": 2, "weight": 10,
        "title": "Appels à copier des positions",
        "why": "Copier un trade sans comprendre le plan, c'est confier son argent à quelqu'un qui ne perd rien si ça tourne mal.",
    },
    {
        "key": "peu_analyse", "plain": 'Il parle plus de ses offres que du marché.', "tip": 'Un vrai professionnel explique ses choix et ses risques.', "index": "commercial_index", "min": 60, "weight": 10,
        "title": "Plus de promotion que d'analyse",
        "why": "L'hôte parle plus de ses offres que du marché. Un live de trading devrait surtout expliquer des décisions et leurs risques.",
    },
    {
        "key": "alerte_audience", "plain": "D'autres spectateurs disent avoir été trompés ou avoir perdu de l'argent.", "tip": 'Écoutez ces avertissements avant de décider.', "index": "audience_alert_index", "min": 10, "weight": 10,
        "title": "Des spectateurs donnent l'alerte",
        "why": "D'autres spectateurs accusent d'arnaque ou racontent des pertes. Lisez leurs messages avant de décider.",
    },
]

LEVELS = [
    (55, "eleve", "Risque élevé", "Beaucoup de signaux d'alerte. Ne déposez rien et ne payez rien sans vérifier par vous-même."),
    (25, "modere", "Prudence", "Plusieurs signaux d'alerte. Prenez le temps de vérifier avant d'agir."),
    (0, "faible", "Peu de signaux", "Peu de signaux d'alerte dans ce chat. Cela ne prouve pas que tout va bien."),
]

# Combien de messages faut-il ? Mesuré sur le live fictif « piège » (voir
# docs/methodologie.md), en faisant glisser une fenêtre sur tout le chat :
#   50 messages  -> 60 % des fenêtres voient au moins « Prudence » ;
#   150 messages -> 99 % (seule la fenêtre d'avant la promotion reste à 0) ;
#   200 messages -> 100 % des fenêtres en « Risque élevé ».
# Le live « sain » reste à 0 quelle que soit la fenêtre. Mais le moment compte
# autant que le nombre : la promotion arrive souvent tard dans le live.
MIN_MESSAGES_RELIABLE = 150
MIN_MESSAGES_PARTIAL = 50

RELIABILITY = {
    "faible": ("Trop peu de messages",
               "Moins de 50 messages : le score n'est pas fiable. Continuez à regarder et recollez le chat."),
    "moyenne": ("Fiabilité moyenne",
                "Entre 50 et 150 messages : le score peut encore changer. Visez au moins 150 messages et 20 à 30 minutes de live."),
    "bonne": ("Assez de messages",
              "150 messages ou plus : le score est assez stable sur ce que vous avez vu, surtout si l'extrait couvre 20 à 30 minutes."),
}

# Verdict en mots simples, pour la page grand public.
VERDICTS = {
    "eleve": ("rouge", "Danger", "Ce live montre beaucoup de signes d'arnaque. Ne déposez pas d'argent et ne donnez rien."),
    "modere": ("orange", "Attention", "Ce live montre des signes inquiétants. Prenez le temps de vérifier avant de payer quoi que ce soit."),
    "faible": ("vert", "Pas de signe d'alerte", "Nous n'avons rien vu d'inquiétant dans ces messages. Restez prudent quand même."),
    "incertain": ("gris", "Pas assez de messages", "Nous ne pouvons pas encore juger. Regardez le live 20 à 30 minutes de plus, puis recommencez."),
}

ADVICE = [
    "**Vérifiez le broker** auprès d'un régulateur (FCA, CySEC, ASIC, AMF) avant tout dépôt.",
    "**Refusez les bonus de dépôt** tant que vous n'avez pas lu les conditions de retrait.",
    "**Demandez un historique vérifié** (relevés, Myfxbook), pas des captures d'écran.",
    "**Ne copiez pas un trade** que vous ne savez pas expliquer, avec son stop.",
    "**Ne payez rien sous pression.** Une vraie offre peut attendre 24 heures.",
    "**Ne donnez jamais** vos codes, mots de passe ou accès à votre compte.",
    "**N'envoyez jamais d'argent** sur un numéro mobile money pour « investir » ou pour « débloquer un retrait ».",
]


def compute_risk(summary: dict) -> dict:
    """Calcule le score à partir d'un `summary` produit par `analyze()`.

    Si le chat n'indique pas qui est l'hôte (copier-coller sans rôles), les
    signaux commerciaux de TOUS les messages comptent : un compte qui pousse un
    lien Telegram dans le chat est aussi un risque pour le spectateur.
    """
    emit = summary.get("labels_emitter", {})
    roles_known = summary.get("n_emitter_messages", 0) > 0
    if roles_known:
        counts = emit
    else:
        aud = summary.get("labels_audience", {})
        counts = {k: emit.get(k, 0) + aud.get(k, 0) for k in set(emit) | set(aud)}
    flags = []
    for f in FLAGS:
        if "label" in f:
            value = counts.get(f["label"], 0)
        else:
            value = summary.get(f["index"])
            if value is None or (f["index"] == "commercial_index" and not roles_known):
                continue
        if value >= f["min"]:
            flags.append({"key": f["key"], "title": f["title"], "why": f["why"], "weight": f["weight"],
                          "value": value, "label": f.get("label")})
    score = min(100, sum(f["weight"] for f in flags))
    for threshold, level, name, text in LEVELS:
        if score >= threshold:
            break
    rel = reliability(summary.get("n_messages", 0))
    # Peu de messages et rien trouvé : on ne rassure pas, on dit « pas assez ».
    vkey = "incertain" if rel["key"] == "faible" and score < 25 else level
    color, vtitle, vtext = VERDICTS[vkey]
    return {"score": score, "level": level, "level_name": name, "level_text": text, "flags": flags,
            "roles_known": roles_known, "advice": ADVICE, "reliability": rel,
            "verdict": {"key": vkey, "color": color, "title": vtitle, "text": vtext}}


def reliability(n_messages: int) -> dict:
    """Fiabilité du score selon le nombre de messages analysés.

    Un score faible sur un extrait court ne veut rien dire : dans le live
    fictif « piège », la promotion ne commence qu'après 20 minutes.
    """
    key = "bonne" if n_messages >= MIN_MESSAGES_RELIABLE else "moyenne" if n_messages >= MIN_MESSAGES_PARTIAL else "faible"
    name, text = RELIABILITY[key]
    return {"key": key, "name": name, "text": text, "n_messages": n_messages}
