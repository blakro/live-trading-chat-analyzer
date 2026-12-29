"""Les moteurs optionnels sont testés avec de faux modèles (pas de téléchargement)."""

import sys
import types

from ltca.config import load_taxonomy


def test_zeroshot_adds_labels_the_rules_miss(monkeypatch):
    tax = load_taxonomy()
    target = tax.labels["accusation_arnaque"].description_fr

    def fake_pipeline(task, model):
        assert task == "zero-shot-classification"

        def run(texts, candidate_labels, **kw):
            return [{"labels": [target] + [c for c in candidate_labels if c != target],
                     "scores": [0.9] + [0.1] * (len(candidate_labels) - 1)} for _ in texts]
        return run

    monkeypatch.setitem(sys.modules, "transformers", types.SimpleNamespace(pipeline=fake_pipeline))
    from ltca.classify import ZeroShotClassifier

    preds = ZeroShotClassifier(tax).predict_many(["il nous prend pour des pigeons"], ["spectateur"])
    assert preds[0].labels == ["accusation_arnaque"]
    assert preds[0].evidence["accusation_arnaque"][0].startswith("zero-shot")


def test_detoxify_wrapper(monkeypatch):
    class FakeDetox:
        def __init__(self, name):
            assert name == "multilingual"

        def predict(self, texts):
            return {"toxicity": [0.12345 for _ in texts]}

    monkeypatch.setitem(sys.modules, "detoxify", types.SimpleNamespace(Detoxify=FakeDetox))
    from ltca.classify import ToxicityScorer

    assert ToxicityScorer().score_many(["a", "b"]) == [0.123, 0.123]
