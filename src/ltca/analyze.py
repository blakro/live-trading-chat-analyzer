"""Pipeline d'analyse : messages -> étiquettes, sentiment, profils, indicateurs.

Sorties (toutes pseudonymisées) :

* `messages.csv` : un message par ligne, auteur haché, texte expurgé ;
* `authors.csv`  : un profil par auteur haché (hostilité, critiques...) ;
* `summary.json` : indicateurs, chronologie et mots fréquents, lus par le
  tableau de bord.
"""

from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from .classify import RuleClassifier, RuleToxicity
from .config import GROUP_ORDER, Taxonomy, load_taxonomy
from .privacy import Pseudonymizer, redact
from .risk import compute_risk
from .text import detect_language, market_bias, sentiment, sentiment_label, top_words

EMITTER_ROLES = ("hote", "moderateur")
COMMERCIAL_CORE = (
    "promesse_gain_facile", "redirection_groupe_prive", "affiliation_broker_bonus",
    "vente_signaux_formation", "urgence_pression", "demande_argent_direct",
)


@dataclass
class Settings:
    bucket_minutes: int = 5
    hater_min_hostile: int = 2          # au moins 2 messages hostiles...
    hater_min_ratio: float = 0.3        # ... et 30 % de ses messages
    critic_min_accusations: int = 2     # critique récurrent : 2 accusations ou plus
    top_n_words: int = 25
    top_n_authors: int = 15
    stream_title: str = "Live analysé"
    extra: dict = field(default_factory=dict)


def primary_group(labels: list[str], taxonomy: Taxonomy) -> str:
    """Famille principale d'un message, pour la chronologie.

    Priorité : critique > commercial > positif > trading > autre. Une
    accusation d'arnaque compte avant un « merci » dans le même message.
    """
    groups = {taxonomy.labels[k].group for k in labels if k in taxonomy.labels}
    for g in ("critique", "commercial", "positif", "trading"):
        if g in groups:
            return g
    return "autre"


def analyze(messages: list[dict], taxonomy: Taxonomy | None = None, classifier=None, toxicity=None,
            pseudonymizer: Pseudonymizer | None = None, settings: Settings | None = None) -> dict:
    taxonomy = taxonomy or load_taxonomy()
    classifier = classifier or RuleClassifier(taxonomy)
    toxicity = toxicity or RuleToxicity()
    pseudo = pseudonymizer or Pseudonymizer()
    s = settings or Settings()

    texts = [m["text"] for m in messages]
    roles = [m.get("role", "spectateur") for m in messages]
    preds = classifier.predict_many(texts, roles)
    tox = toxicity.score_many(texts)

    records = []
    for m, p, t in zip(messages, preds, tox):
        score = sentiment(m["text"])
        records.append({
            "time": round(float(m["time"]), 1),
            "minute": int(m["time"] // 60),
            "author": pseudo(m["author_key"]),
            "role": m.get("role", "spectateur"),
            "lang": detect_language(m["text"]),
            "text": redact(m["text"]),
            "labels": p.labels,
            "group": primary_group(p.labels, taxonomy),
            "sentiment": score,
            "sentiment_label": sentiment_label(score),
            "toxicity": t,
            "market_bias": market_bias(m["text"]),
        })

    authors = profile_authors(records, s)
    summary = summarize(records, authors, taxonomy, s)
    summary["risk"] = compute_risk(summary)
    summary["engines"] = {"classifier": getattr(classifier, "name", "?"), "toxicity": getattr(toxicity, "name", "?")}
    return {"messages": records, "authors": authors, "summary": summary}


def profile_authors(records: list[dict], s: Settings) -> list[dict]:
    """Un profil par auteur haché. Les comptes de l'hôte et des modérateurs
    sont exclus de la détection de haters."""
    by_author: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        by_author[r["author"]].append(r)
    out = []
    for author, rows in by_author.items():
        role = Counter(r["role"] for r in rows).most_common(1)[0][0]
        n = len(rows)
        hostile = sum("hostilite_createur" in r["labels"] for r in rows)
        accus = sum("accusation_arnaque" in r["labels"] for r in rows)
        losses = sum("temoignage_perte" in r["labels"] for r in rows)
        positive = sum(r["sentiment_label"] == "positif" for r in rows)
        negative = sum(r["sentiment_label"] == "negatif" for r in rows)
        tox_mean = sum(r["toxicity"] for r in rows) / n
        # Score d'hostilité : les insultes pèsent le plus, une accusation
        # compte moitié (elle peut être une alerte légitime), et on tient
        # compte de la régularité (racine du nombre de messages).
        raw = 1.0 * hostile + 0.5 * accus + 0.5 * tox_mean * n
        hostility = round(raw / math.sqrt(n), 3) if n else 0.0
        emitter = role in EMITTER_ROLES
        is_hater = (not emitter and hostile >= s.hater_min_hostile and hostile / n >= s.hater_min_ratio)
        is_critic = (not emitter and not is_hater and accus >= s.critic_min_accusations)
        out.append({
            "author": author, "role": role, "messages": n, "hostile": hostile, "scam_accusations": accus,
            "loss_testimonies": losses, "positive": positive, "negative": negative,
            "toxicity_mean": round(tox_mean, 3), "hostility_score": hostility,
            "flag": "hater_potentiel" if is_hater else "critique_recurrent" if is_critic else "",
            "first_minute": min(r["minute"] for r in rows), "last_minute": max(r["minute"] for r in rows),
        })
    out.sort(key=lambda a: (-a["hostility_score"], -a["messages"]))
    return out


def summarize(records: list[dict], authors: list[dict], taxonomy: Taxonomy, s: Settings) -> dict:
    emit = [r for r in records if r["role"] in EMITTER_ROLES]
    aud = [r for r in records if r["role"] not in EMITTER_ROLES]

    def label_counts(rows):
        c = Counter(k for r in rows for k in r["labels"])
        return {k: c.get(k, 0) for k in taxonomy.labels}

    # Indice de signaux commerciaux, côté hôte et modérateurs :
    # part des messages « commerciaux » parmi ceux qui sont soit commerciaux,
    # soit de la vraie discussion de trading. 0 = que du trading, 100 = que de la promo.
    emit_comm = sum(any(k in COMMERCIAL_CORE or k == "incitation_copie" for k in r["labels"]) for r in emit)
    emit_trade = sum("discussion_trading" in r["labels"] and not any(k in COMMERCIAL_CORE for k in r["labels"]) for r in emit)
    commercial_index = round(100 * emit_comm / (emit_comm + emit_trade), 1) if (emit_comm + emit_trade) else None

    # Indice d'alerte de l'audience : part des messages de spectateurs qui
    # accusent d'arnaque ou racontent une perte.
    aud_alert = sum(any(k in ("accusation_arnaque", "temoignage_perte") for k in r["labels"]) for r in aud)
    audience_alert = round(100 * aud_alert / len(aud), 1) if aud else None

    funnel = sum("question_lien_groupe" in r["labels"] for r in aud)

    # Chronologie par tranche de `bucket_minutes`.
    b = max(1, s.bucket_minutes)
    last = max((r["minute"] for r in records), default=0)
    buckets = list(range(0, last // b + 1))
    timeline = {g: [0] * len(buckets) for g in GROUP_ORDER}
    for r in records:
        timeline[r["group"]][r["minute"] // b] += 1

    words_by_label = {}
    for k in taxonomy.labels:
        texts = [r["text"] for r in records if k in r["labels"]]
        if texts:
            words_by_label[k] = top_words(texts, s.top_n_words)

    examples = {}
    for k in taxonomy.labels:
        ex = [r for r in records if k in r["labels"]]
        ex.sort(key=lambda r: (r["role"] not in EMITTER_ROLES, r["time"]))
        if ex:
            examples[k] = [{"time": r["time"], "role": r["role"], "text": r["text"]} for r in ex[:4]]

    sent = Counter(r["sentiment_label"] for r in records)
    sent_aud = Counter(r["sentiment_label"] for r in aud)
    flagged = [a for a in authors if a["flag"]]
    return {
        "title": s.stream_title,
        "n_messages": len(records),
        "n_authors": len(authors),
        "n_emitter_messages": len(emit),
        "n_audience_messages": len(aud),
        "duration_minutes": last + 1 if records else 0,
        "languages": dict(Counter(r["lang"] for r in records).most_common()),
        "sentiment": {k: sent.get(k, 0) for k in ("negatif", "neutre", "positif")},
        "sentiment_audience": {k: sent_aud.get(k, 0) for k in ("negatif", "neutre", "positif")},
        "market_bias": dict(Counter(r["market_bias"] or "aucun" for r in records)),
        "labels_emitter": label_counts(emit),
        "labels_audience": label_counts(aud),
        "commercial_index": commercial_index,
        "audience_alert_index": audience_alert,
        "link_requests": funnel,
        "n_haters": sum(a["flag"] == "hater_potentiel" for a in authors),
        "n_critics": sum(a["flag"] == "critique_recurrent" for a in authors),
        "top_authors": [a for a in authors if a["role"] not in EMITTER_ROLES][: s.top_n_authors],
        "flagged_authors": flagged,
        "timeline": {"bucket_minutes": b, "starts": [i * b for i in buckets], "series": timeline},
        "words_overall": top_words([r["text"] for r in aud], s.top_n_words),
        "words_by_label": words_by_label,
        "examples": examples,
        "label_names": {k: lab.name_fr for k, lab in taxonomy.labels.items()},
        "label_groups": {k: lab.group for k, lab in taxonomy.labels.items()},
        "group_names": {g: taxonomy.group_name(g) for g in GROUP_ORDER},
        "settings": {"hater_min_hostile": s.hater_min_hostile, "hater_min_ratio": s.hater_min_ratio,
                     "critic_min_accusations": s.critic_min_accusations},
    }


def write_outputs(result: dict, out_dir: str | Path) -> dict[str, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = {"messages": out / "messages.csv", "authors": out / "authors.csv", "summary": out / "summary.json"}
    cols = ["time", "minute", "author", "role", "lang", "group", "labels", "sentiment", "sentiment_label",
            "toxicity", "market_bias", "text"]
    with paths["messages"].open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in result["messages"]:
            w.writerow({**{c: r[c] for c in cols}, "labels": "|".join(r["labels"])})
    with paths["authors"].open("w", encoding="utf-8", newline="") as f:
        rows = result["authors"]
        if rows:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    paths["summary"].write_text(json.dumps(result["summary"], ensure_ascii=False, indent=2), encoding="utf-8")
    return paths
