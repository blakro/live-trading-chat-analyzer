"""Collecte et chargement des messages de chat.

Quatre entrées possibles :

* **YouTube** : URL d'un live ou d'une rediffusion, lue avec `chat-downloader`
  (MIT) — `pip install 'ltca[collect]'` ;
* **TikTok** : un live EN COURS, lu avec `TikTokLive` (MIT, non officielle) —
  `pip install 'ltca[tiktok]'`. TikTok ne garde pas le chat des lives terminés ;
* **copier-coller** (toutes plateformes) : un fichier .txt ou le presse-papiers,
  une ligne par message, au format « pseudo: message » ou juste « message » ;
* un fichier déjà exporté : JSONL / JSON (format chat-downloader ou format
  simple) ou CSV avec les colonnes `time, author, role, text`.

Toutes les entrées sont converties dans le même format interne :

    {"time": secondes depuis le début, "author_key": identifiant brut,
     "role": "hote" | "moderateur" | "membre" | "spectateur", "text": "..."}

`author_key` reste en mémoire et n'est jamais écrit tel quel dans les sorties.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Iterable, Iterator

ROLES = ("hote", "moderateur", "membre", "spectateur")

_ROLE_ALIASES = {
    "owner": "hote", "streamer": "hote", "host": "hote", "hote": "hote", "createur": "hote",
    "moderator": "moderateur", "mod": "moderateur", "moderateur": "moderateur",
    "member": "membre", "membre": "membre", "verified": "spectateur",
    "viewer": "spectateur", "spectateur": "spectateur", "": "spectateur",
}


def normalize_role(value: str | None) -> str:
    return _ROLE_ALIASES.get((value or "").strip().lower(), "spectateur")


def _role_from_badges(badges: list[dict] | None) -> str:
    titles = " ".join((b.get("title") or "").lower() for b in (badges or []))
    if "owner" in titles or "propriétaire" in titles:
        return "hote"
    if "moderator" in titles or "modérateur" in titles:
        return "moderateur"
    if "member" in titles or "membre" in titles:
        return "membre"
    return "spectateur"


def from_chat_downloader(item: dict, start_time: float | None = None) -> dict | None:
    """Convertit un message `chat-downloader` (objet dict) au format interne."""
    text = item.get("message")
    if not text:
        return None  # super chats sans texte, événements système...
    author = item.get("author") or {}
    t = item.get("time_in_seconds")
    if t is None and item.get("timestamp") is not None and start_time is not None:
        t = item["timestamp"] / 1e6 - start_time
    return {
        "time": float(t or 0.0),
        "author_key": str(author.get("id") or author.get("name") or "inconnu"),
        "role": _role_from_badges(author.get("badges")),
        "text": str(text),
    }


def _from_simple(item: dict) -> dict | None:
    text = item.get("text") or item.get("message")
    if not text:
        return None
    return {
        "time": float(item.get("time") or item.get("time_in_seconds") or 0.0),
        "author_key": str(item.get("author_key") or item.get("author_id") or item.get("author") or "inconnu"),
        "role": normalize_role(item.get("role")),
        "text": str(text),
    }


def _convert(item: dict) -> dict | None:
    if isinstance(item.get("author"), dict) or "message" in item and "text" not in item:
        return from_chat_downloader(item)
    return _from_simple(item)


def load_messages(path: str | Path) -> list[dict]:
    """Charge un fichier JSONL, JSON ou CSV et renvoie des messages internes."""
    path = Path(path)
    suffix = path.suffix.lower()
    rows: Iterable[dict]
    if suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
    elif suffix == ".txt":
        return parse_pasted(path.read_text(encoding="utf-8"))
    elif suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data if isinstance(data, list) else data.get("messages", [])
    else:  # .jsonl et tout le reste
        with path.open(encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
    out = [m for m in (_convert(r) for r in rows) if m]
    out.sort(key=lambda m: m["time"])
    return out


def collect_youtube(url: str, max_messages: int | None = None) -> Iterator[dict]:
    """Lit le chat d'un live (en cours ou rediffusé) avec chat-downloader.

    Respectez les conditions d'utilisation de YouTube : usage personnel,
    pédagogique ou de recherche, sans republier les pseudos.
    """
    try:
        from chat_downloader import ChatDownloader  # type: ignore
    except ImportError as exc:  # pragma: no cover - dépend de l'installation
        raise SystemExit(
            "La collecte YouTube a besoin de chat-downloader : pip install 'ltca[collect]'"
        ) from exc
    chat = ChatDownloader().get_chat(url, message_groups=["messages"], max_messages=max_messages)
    for item in chat:
        msg = from_chat_downloader(item)
        if msg:
            yield msg


def save_jsonl(messages: Iterable[dict], path: str | Path) -> int:
    """Enregistre les messages bruts (fichier PRIVÉ : il contient les pseudos)."""
    n = 0
    with Path(path).open("w", encoding="utf-8") as f:
        for m in messages:
            f.write(json.dumps(m, ensure_ascii=False) + "\n")
            n += 1
    return n


# ---------------------------------------------------------------- copier-coller

_TS_RE = re.compile(r"^\s*\[?(\d{1,2}:\d{2}(?::\d{2})?)\]?\s*[-–]?\s*")  # 12:34 ou [01:02:03]
_PASTE_RE = re.compile(
    r"^\s*(?:(?P<author>[^:\n]{1,40}?)\s*:\s+)?"                            # pseudo :
    r"(?P<text>.+?)\s*$"
)
_HOST_TAG = re.compile(r"^\s*\[?(hote|hôte|host|streamer|live)\]?\s*[-:]\s*", re.IGNORECASE)
_MOD_TAG = re.compile(r"^\s*\[?(modo|mod|moderateur|modérateur|moderator)\]?\s*[-:]\s*", re.IGNORECASE)


def _ts_to_seconds(ts: str) -> float:
    parts = [int(p) for p in ts.split(":")]
    if len(parts) == 2:  # mm:ss
        return parts[0] * 60 + parts[1]
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def parse_pasted(text: str, hosts: Iterable[str] = (), mods: Iterable[str] = (),
                 seconds_per_line: float = 10.0) -> list[dict]:
    """Transforme un texte copié-collé en messages.

    Formats acceptés, une ligne par message :
      « 12:34 pseudo: message », « pseudo: message », « message »,
      « HOTE: message » (l'hôte), « MODO: message » (un modérateur).
    Sans heure, l'ordre des lignes sert de chronologie (10 s par ligne).
    Sans pseudo, chaque ligne compte comme un auteur différent.
    `hosts` et `mods` : pseudos à marquer comme hôte ou modérateur.
    """
    hosts = {h.strip().lstrip("@").lower() for h in hosts if h.strip()}
    mods = {m.strip().lstrip("@").lower() for m in mods if m.strip()}
    out = []
    for i, line in enumerate(text.splitlines()):
        if not line.strip():
            continue
        role = "spectateur"
        ts_match = _TS_RE.match(line)
        ts_text = ts_match.group(1) if ts_match else None
        line = line[ts_match.end():] if ts_match else line
        if _HOST_TAG.match(line):
            role, line = "hote", _HOST_TAG.sub("", line, count=1)
        elif _MOD_TAG.match(line):
            role, line = "moderateur", _MOD_TAG.sub("", line, count=1)
        m = _PASTE_RE.match(line)
        if not m or not m.group("text"):
            continue
        author = (m.group("author") or "").strip().lstrip("@")
        # « TP1: 2934 » ou « SL: 2941 » ne sont pas des pseudos.
        if author and (re.fullmatch(r"(tp ?\d|sl|entree|entrée|entry|tp)", author, re.IGNORECASE) or " " in author.strip() and len(author) > 25):
            author, text_part = "", line.strip()
        else:
            text_part = m.group("text")
        key = author.lower()
        if key in hosts:
            role = "hote"
        elif key in mods:
            role = "moderateur"
        if role == "hote" and not author:
            author = "hote"
        ts = _ts_to_seconds(ts_text) if ts_text else None
        out.append({"time": ts, "author_key": author or f"ligne_{i + 1}", "role": role, "text": text_part})
    # Chronologie : les heures données (relatives à la première), sinon l'ordre des lignes.
    stamps = [x["time"] for x in out if x["time"] is not None]
    if stamps:
        first, last = min(stamps), min(stamps)
        for x in out:
            last = x["time"] if x["time"] is not None else last
            x["time"] = float(last - first)
    else:
        for n, x in enumerate(out):
            x["time"] = n * seconds_per_line
    return out


# ---------------------------------------------------------------- TikTok

def from_tiktok_comment(event, host_unique_id: str = "") -> dict | None:
    """Convertit un `CommentEvent` de TikTokLive au format interne."""
    text = getattr(event, "comment", None)
    if not text:
        return None
    user = getattr(event, "user", None)
    uid = str(getattr(user, "unique_id", "") or getattr(user, "id", "") or getattr(user, "nickname", "") or "inconnu")
    role = "spectateur"
    if host_unique_id and uid.lstrip("@").lower() == host_unique_id.lstrip("@").lower():
        role = "hote"
    elif getattr(user, "is_moderator", False) or getattr(getattr(user, "user_identity", None), "is_moderator_of_anchor", False):
        role = "moderateur"
    elif getattr(getattr(user, "user_identity", None), "is_subscriber_of_anchor", False):
        role = "membre"
    return {"time": 0.0, "author_key": uid, "role": role, "text": str(text)}


def collect_tiktok(unique_id: str, max_messages: int | None = 2000, max_minutes: float = 60) -> list[dict]:
    """Écoute le chat d'un live TikTok EN COURS (bibliothèque non officielle).

    TikTok n'offre pas d'API publique pour le chat des lives et encadre
    strictement la collecte automatisée : usage personnel ou de recherche,
    à vos risques. Le mode copier-coller reste l'option la plus sûre.
    """
    try:
        from TikTokLive import TikTokLiveClient  # type: ignore
        from TikTokLive.events import CommentEvent  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("La collecte TikTok a besoin de TikTokLive : pip install 'ltca[tiktok]'") from exc
    import asyncio
    import time

    host = unique_id.split("tiktok.com/")[-1].split("/")[0].lstrip("@")
    client = TikTokLiveClient(unique_id="@" + host)
    messages: list[dict] = []
    start = time.monotonic()

    async def on_comment(event: CommentEvent) -> None:  # pragma: no cover - réseau
        msg = from_tiktok_comment(event, host)
        if msg:
            msg["time"] = round(time.monotonic() - start, 1)
            messages.append(msg)
        if (max_messages and len(messages) >= max_messages) or time.monotonic() - start > max_minutes * 60:
            await client.disconnect()

    client.add_listener(CommentEvent, on_comment)
    try:  # pragma: no cover - réseau
        client.run()
    except KeyboardInterrupt:  # pragma: no cover
        pass
    return messages


def detect_platform(source: str) -> str:
    s = source.lower()
    if "tiktok.com" in s or s.startswith("@"):
        return "tiktok"
    if "youtube.com" in s or "youtu.be" in s:
        return "youtube"
    return "youtube"
