"""Classification des messages.

Trois moteurs, du plus simple au plus lourd :

* `RuleClassifier` (par défaut) : motifs FR/EN de `labels.toml`. Rapide,
  transparent (on sait quel motif a déclenché l'étiquette), sans dépendance.
* `ZeroShotClassifier` (option `--backend zeroshot`) : modèle multilingue
  `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` via 🤗 transformers. Il lit la
  description de chaque catégorie et trouve des messages que les motifs ratent.
* `ToxicityScorer` (option `--toxicity detoxify`) : Detoxify « multilingual »,
  qui comprend le français.

Les deux modèles sont optionnels : `pip install 'ltca[ml]'`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .config import Taxonomy
from .text import fold

_INSULT_HINT = re.compile(
    r"connard|abruti|idiot|imbecile|debile|clown|tocard|bouffon|minable|pitoyable|ta gueule|ferme[- ]la|degage|"
    r"loser|stupid|moron|stfu|shut up|charlatan|escroc|arnaqueur|menteur|voleur|scammer|🤡|🖕|🤬"
)


@dataclass
class Prediction:
    labels: list[str]
    evidence: dict[str, list[str]]


class RuleClassifier:
    """Étiquetage multi-label par motifs. Un message peut avoir 0, 1 ou n étiquettes."""

    name = "regles"

    def __init__(self, taxonomy: Taxonomy):
        self.taxonomy = taxonomy

    def predict(self, text: str, role: str = "spectateur") -> Prediction:
        folded = fold(text)
        evidence = {}
        for key, lab in self.taxonomy.labels.items():
            hits = lab.matches(folded)
            if hits:
                evidence[key] = hits
        labels = list(evidence)
        # Une demande du lien vient de l'audience ; chez l'hôte c'est déjà
        # une redirection. On évite ainsi de compter deux fois.
        if role in ("hote", "moderateur") and "question_lien_groupe" in labels:
            labels.remove("question_lien_groupe")
            if "redirection_groupe_prive" not in labels:
                labels.append("redirection_groupe_prive")
        # Côté audience, un message qui demande le lien, accuse ou insulte
        # PARLE des pratiques commerciales, il ne les pratique pas.
        elif role not in ("hote", "moderateur") and {"question_lien_groupe", "accusation_arnaque",
                                                      "hostilite_createur"} & set(labels):
            labels = [k for k in labels if self.taxonomy.labels[k].side != "hote"]
        return Prediction(labels=labels, evidence=evidence)

    def predict_many(self, texts: list[str], roles: list[str]) -> list[Prediction]:
        return [self.predict(t, r) for t, r in zip(texts, roles)]


class ZeroShotClassifier:
    """Complète les règles avec un modèle zero-shot multilingue (optionnel)."""

    name = "zeroshot"

    def __init__(self, taxonomy: Taxonomy, model: str = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli",
                 threshold: float = 0.75, batch_size: int = 16):
        try:
            from transformers import pipeline  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise SystemExit("Le moteur zero-shot a besoin de transformers : pip install 'ltca[ml]'") from exc
        self.taxonomy = taxonomy
        self.rules = RuleClassifier(taxonomy)
        self.threshold = threshold
        self.batch_size = batch_size
        self.keys = list(taxonomy.labels)
        self.hypotheses = [taxonomy.labels[k].description_fr for k in self.keys]
        self.pipe = pipeline("zero-shot-classification", model=model)

    def predict_many(self, texts: list[str], roles: list[str]) -> list[Prediction]:
        base = self.rules.predict_many(texts, roles)
        outputs = self.pipe(texts, candidate_labels=self.hypotheses, multi_label=True,
                            hypothesis_template="Ce message est une {}.", batch_size=self.batch_size)
        if isinstance(outputs, dict):
            outputs = [outputs]
        for pred, out in zip(base, outputs):
            for hyp, score in zip(out["labels"], out["scores"]):
                if score >= self.threshold:
                    key = self.keys[self.hypotheses.index(hyp)]
                    if key not in pred.labels:
                        pred.labels.append(key)
                        pred.evidence[key] = [f"zero-shot {score:.2f}"]
        return base


class RuleToxicity:
    """Toxicité approchée : 0 (rien) à 1 (plusieurs insultes)."""

    name = "regles"

    def score_many(self, texts: list[str]) -> list[float]:
        return [min(1.0, 0.5 * len(_INSULT_HINT.findall(fold(t)))) for t in texts]


class ToxicityScorer:
    """Toxicité avec Detoxify « multilingual » (optionnel)."""

    name = "detoxify"

    def __init__(self, model: str = "multilingual"):
        try:
            from detoxify import Detoxify  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise SystemExit("Detoxify n'est pas installé : pip install 'ltca[ml]'") from exc
        self.model = Detoxify(model)

    def score_many(self, texts: list[str]) -> list[float]:
        res = self.model.predict(texts)
        return [round(float(x), 3) for x in res["toxicity"]]
