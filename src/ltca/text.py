"""Outils texte : normalisation, langue, mots, sentiment et biais de marché.

Tout est en Python standard, sans dépendance, pour que le projet tourne
partout (y compris sur un poste sans GPU).
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

# ---------------------------------------------------------------- normalisation

_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF\U0001F900-\U0001F9FF]"
)
_URL_RE = re.compile(r"(https?://|www\.)\S+|\bt\.me/\S+", re.IGNORECASE)
_WORD_RE = re.compile(r"[a-z0-9][a-z0-9'’_-]*", re.IGNORECASE)


def fold(text: str) -> str:
    """Minuscules et sans accents : « Arnaqué ! » -> « arnaque ! ».

    Les emojis sont conservés (ils portent du sens dans un chat de live).
    """
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c)).replace("’", "'")


def emojis(text: str) -> list[str]:
    return _EMOJI_RE.findall(text)


# ---------------------------------------------------------------- mots vides

STOPWORDS_FR = set(
    """a ai aie aient ais ait alors as au aucun aussi autre aux avec avoir bah bon c ca car ce ceci cela celle celui
    ces cet cette ceux chez ci comme comment d dans de des du donc dont elle elles en encore es est et etc ete etre eu
    eux fait faut il ils j je jusqu l la le les leur leurs lui m ma mais me meme mes moi mon n ne ni non nos notre
    nous on ont ou par pas peu peut plus pour pourquoi qu quand que quel quelle qui quoi s sa sans se ses si son sont
    sur t ta te tes toi ton tous tout toute tres tu un une vos votre vous y ya oui ok okay va vais fais faire c'est
    j'ai t'es qu'il qu'on l'or d'un d'une n'est s'il ici la-bas deja trop bien juste vraiment aujourd'hui suis depuis""".split()
)
STOPWORDS_EN = set(
    """a about all am an and any are as at be been but by can could did do does dont for from get got had has have he
    her him his how i i'm if in into is it it's its just me my no not now of on or our out so some than that the
    their them then there they this to too up us was we were what when where which who why will with you your yes
    yeah lol im u ur""".split()
)
STOPWORDS = STOPWORDS_FR | STOPWORDS_EN


_TOKEN_RE = re.compile(r"[^\W_][\w'’-]*", re.UNICODE)
_ELISION_RE = re.compile(r"^(?:l|d|j|qu|n|s|t|c|m)['’]", re.IGNORECASE)


def tokens(text: str, min_len: int = 3) -> list[str]:
    """Mots utiles d'un message : minuscules, accents gardés pour l'affichage,
    sans mots vides, sans liens, sans élision (« l'affiliation » -> « affiliation »)."""
    text = _URL_RE.sub(" ", text.lower().replace("’", "'"))
    out = []
    for w in _TOKEN_RE.findall(text):
        w = _ELISION_RE.sub("", w).strip("'-")
        if len(w) < min_len or fold(w) in STOPWORDS or w.isdigit():
            continue
        out.append(w)
    return out


# ---------------------------------------------------------------- langue

def detect_language(text: str) -> str:
    """Devine fr / en / ? avec la part de mots vides de chaque langue.

    Volontairement simple : un chat de live mélange les langues et les
    messages sont très courts. Renvoie « ? » quand rien ne permet de trancher.
    """
    words = _WORD_RE.findall(fold(text))
    if not words:
        return "?"
    fr = sum(w in STOPWORDS_FR for w in words) + sum(w in _FR_HINTS for w in words)
    en = sum(w in STOPWORDS_EN for w in words) + sum(w in _EN_HINTS for w in words)
    if fr == en:
        return "?"
    return "fr" if fr > en else "en"


_FR_HINTS = {"merci", "arnaque", "perdu", "groupe", "lien", "compte", "gagner", "argent", "cest", "jai", "bravo"}
_EN_HINTS = {"thanks", "scam", "lost", "group", "link", "account", "money", "bro", "guys", "nice", "please"}

# ---------------------------------------------------------------- sentiment
#
# Piège du jargon trading : « short », « sell », « crash », « dump », « bear »
# décrivent la direction du marché, pas l'humeur du spectateur envers le
# créateur. Ces mots sont exclus du sentiment et comptés à part
# (biais de marché).

MARKET_BULLISH = {"long", "buy", "achat", "acheter", "achete", "haussier", "bullish", "bull", "pump", "moon", "🚀", "📈", "calls"}
MARKET_BEARISH = {"short", "sell", "vente", "vendre", "vends", "baissier", "bearish", "bear", "dump", "crash", "📉", "puts"}

POSITIVE = {
    "merci", "bravo", "super", "top", "genial", "excellent", "parfait", "propre", "clair", "utile", "respect", "gg",
    "thanks", "thank", "great", "awesome", "amazing", "love", "best", "nice", "good", "helpful", "legend", "goat",
    "content", "heureux", "gagne", "gain", "profit", "profits", "magnifique", "fort", "chapeau", "meilleur",
    "🔥", "🙏", "💯", "👏", "❤", "😍", "💪", "✅",
}
NEGATIVE = {
    "arnaque", "arnaqueur", "escroc", "scam", "scammer", "menteur", "mensonge", "liar", "voleur", "nul", "nulle",
    "honte", "minable", "pitoyable", "clown", "bouffon", "tocard", "abruti", "connard", "idiot", "debile", "stupid",
    "fake", "faux", "perdu", "perte", "pertes", "lost", "loss", "crame", "liquide", "decu", "deception", "pire",
    "trash", "worst", "bad", "terrible", "horrible", "useless", "inutile", "marre", "charlatan", "fraude", "fraud",
    "🤡", "🖕", "😡", "🤬", "👎", "💩",
}
NEGATIONS = {"pas", "jamais", "plus", "not", "never", "no", "aucun", "rien", "sans"}


def sentiment(text: str) -> float:
    """Score de -1 (très négatif) à +1 (très positif), basé sur un lexique.

    Gère la négation simple (« pas nul » -> légèrement positif) et ignore le
    vocabulaire de direction du marché.
    """
    folded = fold(text)
    words = _WORD_RE.findall(folded) + emojis(text)
    score = 0.0
    hits = 0
    negate = 0
    for w in words:
        if w in NEGATIONS:
            negate = 3
            continue
        if w in MARKET_BULLISH or w in MARKET_BEARISH:
            negate = max(0, negate - 1)
            continue
        val = 1.0 if w in POSITIVE else -1.0 if w in NEGATIVE else 0.0
        if val:
            hits += 1
            score += -0.5 * val if negate else val
        negate = max(0, negate - 1)
    if not hits:
        return 0.0
    # Lissage : un seul mot positif ne donne pas +1.
    return round(math.tanh(score / 1.5), 3)


def sentiment_label(score: float, threshold: float = 0.2) -> str:
    if score >= threshold:
        return "positif"
    if score <= -threshold:
        return "negatif"
    return "neutre"


def market_bias(text: str) -> str:
    """« haussier », « baissier » ou « » selon le vocabulaire de marché."""
    words = set(_WORD_RE.findall(fold(text))) | set(emojis(text))
    bull = len(words & MARKET_BULLISH)
    bear = len(words & MARKET_BEARISH)
    if bull > bear:
        return "haussier"
    if bear > bull:
        return "baissier"
    return ""


def top_words(texts, n: int = 25) -> list[tuple[str, int]]:
    c: Counter[str] = Counter()
    for t in texts:
        c.update(set(tokens(t)))  # un mot compte une fois par message
    return c.most_common(n)
