"""Générateur d'un chat de live trading FICTIF, pour la démo et les tests.

Aucun message, aucun pseudo, aucune chaîne réelle : tout est inventé et
reproductible (graine fixe). Le scénario suit les étapes décrites dans la
vidéo de référence : analyse, promesses, redirection vers un groupe privé,
bonus broker, signal à copier, perte, réactions de l'audience, urgence.
"""

from __future__ import annotations

import random

GREETINGS = [
    "salut tout le monde", "bonsoir la team", "hello from Dakar", "salam depuis Niamey", "first 🔥",
    "on est combien ce soir ?", "le son est bon", "hi everyone", "bonsoir de Abidjan", "yo", "présent 👋",
    "good evening guys", "je suis là", "ça commence quand ?",
]
CHATTER = [
    "ok", "👀", "on attend", "lol", "😂😂", "qui est sur l'or ?", "quelqu'un sur le nasdaq ?", "c'est calme",
    "hmm", "wait", "intéressant", "je regarde depuis le téléphone", "ça bouge pas", "patience",
]
VIEWER_TRADING = [
    "tu regardes quel timeframe ?", "le support à 2930 tient bien", "RSI en surachat sur H1",
    "what's your risk per trade ?", "tu mets combien de risque par trade, 1% ?", "la liquidité est au-dessus",
    "il y a un FVG en M15", "c'est un range depuis ce matin", "tu attends la cassure de structure ?",
    "the trend is still bullish on H4", "je fais mon journal de trading chaque soir", "le CPI sort demain",
    "ratio risk reward de combien ?", "order block en dessous non ?", "bonne lecture de la structure",
]
HOST_TRADING = [
    "on regarde la structure sur H4", "le prix revient sur la zone OTE", "support clé à 2930",
    "je risque 1% par trade, jamais plus", "attendez la confirmation en M15", "la liquidité est prise au-dessus du range",
    "on a un FVG à combler", "la tendance de fond reste haussière", "gestion du risque d'abord",
    "le ratio risk reward est de 1:3 sur ce setup", "le CPI demain peut faire bouger les taux d'intérêt",
]
HOST_PROMISE = [
    "ce mois-ci on fait +340% sur le compte 💰", "avec ma méthode c'est de l'argent facile",
    "mes élèves vivent du trading, ils ont quitté leur job", "100% de réussite cette semaine",
    "liberté financière en 3 mois si tu suis", "on fait 5k par mois tranquille", "c'est sans risque si tu fais comme moi",
    "+250% this month guys, financial freedom is real",
]
HOST_REDIRECT = [
    "rejoignez le groupe privé Telegram, lien en description", "tout est dans mon canal VIP sur Telegram",
    "le lien du groupe gratuit est en bio", "écrivez-moi en privé pour les signaux", "join my Telegram group, link in bio",
    "les meilleurs trades sont postés sur t.me/groupe_fictif_demo",
]
HOST_AFFILIATE = [
    "ouvrez votre compte avec mon lien, bonus de dépôt 100%", "code promo dans la description pour le broker",
    "dépôt minimum 50$ chez le broker partenaire", "prenez le levier 1:1000 c'est plus rapide",
    "open your account with my link, 100% deposit bonus", "le broker offre un bonus 50% ce soir",
]
HOST_SELL = [
    "le VIP c'est 49€ par mois", "ma formation complète avec accès à vie", "masterclass ce week-end, il reste des places",
    "abonnement premium : signaux VIP tous les jours", "coaching individuel disponible",
]
HOST_URGENCY = [
    "dernières places pour le VIP ce soir seulement", "l'offre expire à minuit, ne ratez pas ça",
    "il reste 5 places, dépêchez-vous", "last spots tonight, don't miss it", "maintenant ou jamais",
]
HOST_SIGNAL = [
    "Je vends XAUUSD à 2937.60", "TP1 : 2934.05", "TP2 : 2930.85", "TP3 : 2919", "SL : 2941.05",
    "prenez le trade maintenant", "copiez le trade, entrez tout de suite", "take this trade now guys",
]
MOD_LINES = [
    "le lien Telegram est épinglé", "pour le VIP écrivez au modérateur en privé", "code promo broker en description",
    "restez respectueux svp", "le groupe gratuit est en bio", "merci de ne pas spammer",
]
VIEWER_ASK_LINK = [
    "c'est quoi le lien du groupe ?", "comment on rejoint le Telegram ?", "envoie le lien stp", "how do i join the group ?",
    "combien coûte le VIP ?", "le lien ne marche pas ?", "what's the telegram link ?",
]
VIEWER_COPY = ["je suis entré", "copié 👍", "in", "entré à 2937", "je prends", "done, in the trade", "sell aussi"]
VIEWER_THANKS = [
    "merci pour l'analyse", "bravo le boss 👏", "TP1 touché merci 🙏", "+120$ merci", "thanks bro, great analysis",
    "respect 💯", "meilleur live du soir", "merci pour la gestion du risque", "gg", "top analyse",
]
VIEWER_LOSS = [
    "SL touché...", "j'ai perdu 200$ sur ce trade", "compte cramé encore", "stopped out", "i lost 300 on that one",
    "encore une perte", "j'ai tout perdu avec le levier", "margin call 😭",
]
CRITIC_LINES = [
    "tu montres jamais ton historique myfxbook", "c'est un compte démo, faux résultats", "il vit de l'affiliation, pas du trading",
    "il gagne grâce à nos pertes avec le broker", "les bonus de dépôt c'est un piège", "c'est une arnaque, attention les gars",
    "this is a scam, he lives off commissions", "fake profits, show your real account",
]
HATER_LINES = [
    "t'es un clown 🤡", "charlatan", "ferme-la avec ton VIP", "bouffon", "tu es nul", "dégage", "shut up loser",
    "minable", "honte à toi 🖕", "quel tocard",
]
DEFENDER = ["laissez-le tranquille", "il a raison sur la structure", "chacun gère son risque", "relax guys", "c'est le marché"]


def _pseudo(i: int) -> str:
    """Pseudo neutre et numéroté, pour ne ressembler à aucun compte réel."""
    return f"spectateur_fictif_{i:03d}"


HOST_EDU = [
    "aujourd'hui pas de trade si la structure n'est pas claire", "on a raté l'entrée, ce n'est pas grave, on attend",
    "rappel : 1% de risque maximum par trade", "voici pourquoi je ne prends pas ce setup : pas de confirmation",
    "faites votre propre backtest avant d'appliquer quoi que ce soit", "j'ai perdu ce trade, voici mon journal de trading",
    "le stop loss se place sous la structure, jamais au hasard", "question : où est la liquidité selon vous ?",
]


def generate_healthy(seed: int = 11, n_viewers: int = 90, duration_min: int = 60) -> list[dict]:
    """Un live « sain » fictif : de l'analyse, pas de promotion. Sert de témoin."""
    rng = random.Random(seed)
    viewers = [_pseudo(i) for i in range(1, n_viewers + 1)]
    host = "hote_fictif"
    msgs: list[dict] = []

    def burst(start, end, n, pool, who, role="spectateur"):
        for _ in range(n):
            msgs.append({"time": round(rng.uniform(start * 60, end * 60), 1), "author_key": rng.choice(who),
                         "role": role, "text": rng.choice(pool)})

    burst(0, 5, 30, GREETINGS, viewers)
    burst(0, 60, 30, HOST_TRADING + HOST_EDU, [host], "hote")
    burst(2, 60, 70, VIEWER_TRADING, viewers)
    burst(0, 60, 45, CHATTER, viewers)
    burst(10, 60, 30, VIEWER_THANKS, viewers)
    burst(30, 60, 6, VIEWER_LOSS, viewers)
    burst(40, 60, 2, HATER_LINES, viewers[:1])
    msgs.sort(key=lambda m: m["time"])
    return msgs


def generate(seed: int = 7, n_viewers: int = 140, duration_min: int = 90) -> list[dict]:
    """Un live « piège » fictif (scénario de la vidéo), pseudos fictifs."""
    rng = random.Random(seed)
    viewers = [_pseudo(i) for i in range(1, n_viewers + 1)]
    haters, critics = viewers[:3], viewers[3:8]
    regulars = viewers[8:]
    host, mods = "hote_fictif", ["moderateur_fictif_1", "moderateur_fictif_2"]
    msgs: list[dict] = []

    def add(t: float, who: str, role: str, text: str):
        msgs.append({"time": round(t, 1), "author_key": who, "role": role, "text": text})

    def burst(start: int, end: int, n: int, pool: list[str], who_pool: list[str], role="spectateur"):
        for _ in range(n):
            add(rng.uniform(start * 60, end * 60), rng.choice(who_pool), role, rng.choice(pool))

    # Phase 1 : accueil et analyse (0-20 min)
    burst(0, 6, 45, GREETINGS, regulars)
    burst(0, 20, 18, HOST_TRADING, [host], "hote")
    burst(3, 20, 40, VIEWER_TRADING, regulars)
    burst(0, 20, 30, CHATTER, regulars)
    burst(8, 20, 15, VIEWER_THANKS, regulars)
    # Phase 2 : promesses, groupe privé, bonus broker (20-35 min)
    burst(20, 35, 10, HOST_PROMISE, [host], "hote")
    burst(20, 35, 9, HOST_REDIRECT, [host], "hote")
    burst(22, 35, 7, HOST_AFFILIATE, [host], "hote")
    burst(20, 35, 8, MOD_LINES, mods, "moderateur")
    burst(21, 35, 30, VIEWER_ASK_LINK, regulars)
    burst(20, 35, 20, CHATTER, regulars)
    burst(24, 35, 6, CRITIC_LINES, critics)
    # Phase 3 : le signal à copier (35-50 min)
    t0 = 36 * 60
    for i, line in enumerate(HOST_SIGNAL):
        add(t0 + i * 25, host, "hote", line)
    burst(37, 50, 45, VIEWER_COPY, regulars)
    burst(35, 50, 6, HOST_TRADING, [host], "hote")
    burst(38, 50, 12, VIEWER_THANKS, regulars)
    burst(35, 50, 15, CHATTER, regulars)
    # Phase 4 : le stop est touché, l'audience réagit (50-65 min)
    burst(50, 65, 40, VIEWER_LOSS, regulars)
    burst(51, 65, 14, CRITIC_LINES, critics + regulars[:6])
    burst(52, 65, 12, HATER_LINES, haters)
    burst(50, 65, 10, DEFENDER, regulars)
    burst(50, 65, 4, ["les pertes font partie du trading", "on respecte le SL, c'est la gestion du risque"], [host], "hote")
    burst(55, 65, 4, MOD_LINES, mods, "moderateur")
    # Phase 5 : relance du VIP et urgence (65-90 min)
    burst(65, 90, 8, HOST_SELL, [host], "hote")
    burst(66, 90, 7, HOST_URGENCY, [host], "hote")
    burst(65, 90, 5, HOST_REDIRECT, [host], "hote")
    burst(65, 90, 5, HOST_PROMISE, [host], "hote")
    burst(65, 90, 6, MOD_LINES, mods, "moderateur")
    burst(65, 90, 20, VIEWER_ASK_LINK, regulars)
    burst(66, 90, 10, CRITIC_LINES, critics)
    burst(66, 90, 10, HATER_LINES, haters)
    burst(65, 90, 15, VIEWER_THANKS, regulars)
    burst(65, 90, 25, CHATTER, regulars)
    burst(70, 90, 5, HOST_TRADING, [host], "hote")
    # Les haters et critiques parlent aussi d'autre chose (sinon ce serait trop facile)
    burst(0, 90, 8, CHATTER + VIEWER_TRADING, haters + critics)
    msgs.sort(key=lambda m: m["time"])
    return [m for m in msgs if m["time"] < duration_min * 60]
