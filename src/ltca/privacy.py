"""Protection des données personnelles.

Un pseudo YouTube est une donnée personnelle (RGPD, et conditions d'utilisation
de YouTube). Le projet suit trois règles :

1. Les pseudos bruts ne sortent jamais de la mémoire : chaque auteur reçoit un
   identifiant haché et salé (« u_3f9a1c2b7d »).
2. Le sel est aléatoire par défaut, donc deux analyses ne peuvent pas être
   reliées entre elles. On peut fixer un sel (variable LTCA_SALT) pour suivre
   les mêmes comptes d'un live à l'autre, en privé.
3. Le texte publié est expurgé : mentions @pseudo, e-mails, numéros de
   téléphone et liens complets sont masqués.
"""

from __future__ import annotations

import hashlib
import os
import re
import secrets
from urllib.parse import urlsplit

_MENTION_RE = re.compile(r"@[\w.\-]{2,}", re.UNICODE)
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PHONE_RE = re.compile(r"(?<!\d)(\+?\d[\d .\-]{7,}\d)(?!\d)")
_LINK_RE = re.compile(r"(?:https?://|www\.)\S+|\b(?:[a-z0-9-]+\.)+(?:me|com|io|gg|net|org|ly|co)/\S*", re.IGNORECASE)


def make_salt() -> str:
    return os.environ.get("LTCA_SALT") or secrets.token_hex(16)


class Pseudonymizer:
    """Transforme un identifiant d'auteur en code stable pour une analyse."""

    def __init__(self, salt: str | None = None, length: int = 10):
        self.salt = salt if salt is not None else make_salt()
        self.length = length

    def __call__(self, author_key: str) -> str:
        digest = hashlib.sha256(f"{self.salt}|{author_key}".encode("utf-8")).hexdigest()
        return "u_" + digest[: self.length]


def redact(text: str) -> str:
    """Masque e-mails, téléphones, mentions et chemins de liens.

    Le domaine d'un lien est gardé (« [lien t.me] ») car c'est lui qui porte le
    signal (Telegram, broker...), mais pas l'invitation complète.
    """
    text = _EMAIL_RE.sub("[email]", text)
    text = _MENTION_RE.sub("@membre", text)

    def _link(m: re.Match) -> str:
        raw = m.group(0)
        host = urlsplit(raw if "://" in raw else "http://" + raw).hostname or "?"
        return f"[lien {host.removeprefix('www.')}]"

    text = _LINK_RE.sub(_link, text)
    text = _PHONE_RE.sub("[tel]", text)
    return text
